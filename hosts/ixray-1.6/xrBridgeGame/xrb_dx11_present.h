// R4 (DX11) frame capture for the IX-Ray host.
//
// In IX-Ray r1.3.5 the R4 staging texture for async screenshots (t_ss_async, r4_rendertarget.cpp) is created as
// DXGI_FORMAT_R8G8B8A8_SNORM, while the swap chain is B8G8R8A8_UNORM. CopyResource between different format groups is
// invalid and D3D11 silently drops it, so ScreenshotAsyncEnd on R4 always returns a black frame. We don't modify
// renderer code (museum rule), so the bridge takes the frame itself, as on lost-alpha-dc: the IDXGISwapChain::Present
// slot in the DXGI vtable is replaced, and when a capture is requested the back buffer is copied (ID3D11Texture2D ->
// staging) right before the original Present. In Release dxRenderDeviceRender::End presents after the frame is drawn,
// so this is exactly the picture on screen.
//
// The vtable is taken from the engine's own swap chain (Device.GetSwapchain()). If the hook doesn't fire, the bridge
// reports an error for the frame instead of hanging.
//
// Output: CMemoryWriter {u32 w, u32 h, pixels B,G,R,X top-down, no padding}, as ScreenshotAsyncEnd.
#pragma once

#include <d3d11.h>
#include <dxgi.h>

namespace xrb_dx11
{
	typedef HRESULT (STDMETHODCALLTYPE* PresentFn)(IDXGISwapChain*, UINT, UINT);

	static PresentFn		s_orig		= 0;
	static void**			s_slot		= 0;
	static bool				s_tried		= false;
	static bool				s_want		= false;	// capture at the next Present
	static bool				s_taken		= false;	// captured since arm()
	static CMemoryWriter*	s_out		= 0;
	static ID3D11Texture2D*	s_staging	= 0;
	static D3D11_TEXTURE2D_DESC s_sdesc;

	static void copy_back_buffer(IDXGISwapChain* sc)
	{
		ID3D11Texture2D* bb = 0;
		if (FAILED(sc->GetBuffer(0, __uuidof(ID3D11Texture2D), (void**)&bb)) || !bb) return;
		D3D11_TEXTURE2D_DESC d; bb->GetDesc(&d);
		bool bgra = (d.Format == DXGI_FORMAT_B8G8R8A8_UNORM || d.Format == DXGI_FORMAT_B8G8R8A8_UNORM_SRGB);
		bool rgba = (d.Format == DXGI_FORMAT_R8G8B8A8_UNORM || d.Format == DXGI_FORMAT_R8G8B8A8_UNORM_SRGB);
		ID3D11Device* dev = 0; bb->GetDevice(&dev);
		ID3D11DeviceContext* ctx = 0; if (dev) dev->GetImmediateContext(&ctx);
		if (ctx && (bgra || rgba) && d.SampleDesc.Count == 1)
		{
			if (s_staging && (s_sdesc.Width != d.Width || s_sdesc.Height != d.Height || s_sdesc.Format != d.Format))
				{ s_staging->Release(); s_staging = 0; }
			if (!s_staging)
			{
				s_sdesc					= d;
				s_sdesc.MipLevels		= 1;
				s_sdesc.ArraySize		= 1;
				s_sdesc.Usage			= D3D11_USAGE_STAGING;
				s_sdesc.BindFlags		= 0;
				s_sdesc.CPUAccessFlags	= D3D11_CPU_ACCESS_READ;
				s_sdesc.MiscFlags		= 0;
				if (FAILED(dev->CreateTexture2D(&s_sdesc, 0, &s_staging))) s_staging = 0;
			}
			if (s_staging)
			{
				ctx->CopyResource(s_staging, bb);
				D3D11_MAPPED_SUBRESOURCE m;
				if (SUCCEEDED(ctx->Map(s_staging, 0, D3D11_MAP_READ, 0, &m)))
				{
					u32 w = d.Width, h = d.Height;
					s_out->clear();
					s_out->w_u32(w);
					s_out->w_u32(h);
					xr_vector<u32> row(w);
					for (u32 y = 0; y < h; ++y)
					{
						const u32* src = (const u32*)((const u8*)m.pData + y * m.RowPitch);
						for (u32 x = 0; x < w; ++x)
						{
							u32 p = src[x];		// in memory: B,G,R,A (bgra) or R,G,B,A (rgba)
							row[x] = bgra ? (p | 0xff000000u)
										  : (0xff000000u | ((p & 0xffu) << 16) | (p & 0xff00u) | ((p >> 16) & 0xffu));
						}
						s_out->w(&row[0], w * 4);
					}
					ctx->Unmap(s_staging, 0);
					s_taken = true;
				}
			}
		}
		if (ctx) ctx->Release();
		if (dev) dev->Release();
		bb->Release();
	}

	static HRESULT STDMETHODCALLTYPE hook_present(IDXGISwapChain* sc, UINT sync, UINT flags)
	{
		if (s_want && s_out) { s_want = false; copy_back_buffer(sc); }
		return s_orig(sc, sync, flags);
	}

	// Install once; true if the Present slot has been replaced.
	static bool install()
	{
		if (s_tried) return s_orig != 0;
		s_tried = true;
		IDXGISwapChain* sc = (IDXGISwapChain*)Device.GetSwapchain();
		if (!sc) { s_tried = false; Msg("! [xrb] R4 capture: no swap chain"); return false; }
		void** vtbl = *(void***)sc;
		void** slot = &vtbl[8];		// IUnknown 0-2, IDXGIObject 3-6, IDXGIDeviceSubObject 7, IDXGISwapChain::Present 8
		DWORD old;
		if (VirtualProtect(slot, sizeof(void*), PAGE_EXECUTE_READWRITE, &old))
		{
			s_orig = (PresentFn)*slot;
			s_slot = slot;
			*slot = (void*)&hook_present;
			VirtualProtect(slot, sizeof(void*), old, &old);
		}
		if (s_orig) Msg("* [xrb] R4 capture: IDXGISwapChain::Present hooked");
		return s_orig != 0;
	}

	// Restore the slot (the hook lives in this DLL) and release the staging texture.
	static void uninstall()
	{
		if (s_slot && s_orig)
		{
			DWORD old;
			if (VirtualProtect(s_slot, sizeof(void*), PAGE_EXECUTE_READWRITE, &old))
			{
				if (*s_slot == (void*)&hook_present) *s_slot = (void*)s_orig;
				VirtualProtect(s_slot, sizeof(void*), old, &old);
			}
		}
		if (s_staging) { s_staging->Release(); s_staging = 0; }
		s_want = false; s_out = 0;
	}

	static void arm(CMemoryWriter* out)	{ s_out = out; s_taken = false; s_want = true; }
	static void disarm()				{ s_want = false; }
	static bool taken()					{ return s_taken; }
}
