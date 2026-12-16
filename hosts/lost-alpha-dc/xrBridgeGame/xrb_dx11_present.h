// R4 (DX11) frame capture for the Lost Alpha DC host.
//
// In the DC renderer R4's CRenderTarget::DoAsyncScreenshot (r4_rendertarget_phase_combine.cpp) was copied from R3: it
// asks the DX11 swap chain for __uuidof(ID3D10Texture2D). The DX11 swap chain does not return that interface, the
// pointer stays uninitialized and CopyResource fails inside d3d11.dll (E_INVALIDARG -> BugTrap). So ScreenshotAsyncBegin
// can't be used on R4. We don't modify renderer code (museum rule), so the bridge takes the frame itself: the
// IDXGISwapChain::Present slot in the DXGI vtable is replaced, and when a capture is requested the back buffer is
// copied (ID3D11Texture2D -> staging) right before the original Present. End() presents after the frame is drawn,
// so this is exactly the picture on screen.
//
// The vtable comes from a temporary swap chain made the same way as the engine's (D3D11, windowed, SEQUENTIAL with 2
// buffers, as at r3_backbuffers_count = 2 by default): it is the same DXGI class, so it shares the vtable. If the hook
// doesn't fire, the bridge reports an error for the frame instead of hanging.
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

		typedef HRESULT (WINAPI* CreateFn)(IDXGIAdapter*, D3D_DRIVER_TYPE, HMODULE, UINT, const D3D_FEATURE_LEVEL*, UINT,
										   UINT, const DXGI_SWAP_CHAIN_DESC*, IDXGISwapChain**, ID3D11Device**,
										   D3D_FEATURE_LEVEL*, ID3D11DeviceContext**);
		HMODULE d3d11 = LoadLibraryA("d3d11.dll");
		CreateFn create = d3d11 ? (CreateFn)GetProcAddress(d3d11, "D3D11CreateDeviceAndSwapChain") : 0;
		if (!create) { Msg("! [xrb] R4 capture: no D3D11CreateDeviceAndSwapChain"); return false; }

		WNDCLASSA wc; ZeroMemory(&wc, sizeof(wc));
		wc.lpfnWndProc = DefWindowProcA; wc.hInstance = GetModuleHandleA(0); wc.lpszClassName = "xrb_dx11_probe";
		RegisterClassA(&wc);
		HWND wnd = CreateWindowA(wc.lpszClassName, "", WS_OVERLAPPED, 0, 0, 16, 16, 0, 0, wc.hInstance, 0);

		DXGI_SWAP_CHAIN_DESC sd; ZeroMemory(&sd, sizeof(sd));
		sd.BufferCount				= 2;
		sd.BufferDesc.Width			= 16;
		sd.BufferDesc.Height		= 16;
		sd.BufferDesc.Format		= DXGI_FORMAT_R8G8B8A8_UNORM;
		sd.BufferUsage				= DXGI_USAGE_RENDER_TARGET_OUTPUT;
		sd.OutputWindow				= wnd;
		sd.SampleDesc.Count			= 1;
		sd.Windowed					= TRUE;
		sd.SwapEffect				= DXGI_SWAP_EFFECT_SEQUENTIAL;
		D3D_FEATURE_LEVEL fl = D3D_FEATURE_LEVEL_11_0, got;
		IDXGISwapChain* sc = 0; ID3D11Device* dev = 0; ID3D11DeviceContext* ctx = 0;
		HRESULT hr = wnd ? create(0, D3D_DRIVER_TYPE_HARDWARE, 0, 0, &fl, 1, D3D11_SDK_VERSION, &sd, &sc, &dev, &got, &ctx) : E_FAIL;
		if (SUCCEEDED(hr) && sc)
		{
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
		}
		else Msg("! [xrb] R4 capture: probe swap chain failed (0x%08x)", (u32)hr);
		if (ctx) ctx->Release();
		if (sc) sc->Release();
		if (dev) dev->Release();
		if (wnd) DestroyWindow(wnd);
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
