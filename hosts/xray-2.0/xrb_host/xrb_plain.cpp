// XRB host for X-Ray 2.0, plain Win32 side: protocol (hosts/common), render window, frame capture, OGF models.
// No X-Ray 2.0 headers here (see xrb_plain.h).
//
// Frame capture: the renderer is not changed and its device is internal to xray_engine_pc.dll, so the host hooks
// IDXGISwapChain::Present (vtable of the DXGI swap chain class, shared by all swap chains of the process). When the
// engine presents into the bridge window, the hook copies the back buffer to a staging texture on the render
// thread (the thread that owns the immediate context) right before the real Present.

#define WIN32_LEAN_AND_MEAN
#include "../../common/xrb_server.h"
#include "../../common/xrb_json.h"
#include "../../common/xrb_frame_shm.h"
#include <d3d11.h>
#include <dxgi.h>
#include <math.h>
#include <stdio.h>
#include <vector>
#include <string>
#include <map>
#include "xrb_plain.h"
#include "xrb_ogf.h"

#pragma comment(lib, "d3d11.lib")
#pragma comment(lib, "dxgi.lib")
#pragma comment(lib, "user32.lib")

#define XRB_ENGINE_NAME		"xray-2.0"

// ---------------------------------------------------------------------------------------------------------------
// Present hook

namespace {

typedef HRESULT (STDMETHODCALLTYPE* present_fn)( IDXGISwapChain*, UINT, UINT );

struct capture_state
{
	HWND					hwnd;
	volatile LONG			presents;		// presents into hwnd
	volatile LONG			target;			// grab at presents >= target; 0: nothing requested
	volatile LONG			ready;			// 1: rgba holds a grabbed frame
	unsigned				w, h;
	std::vector<unsigned char>	rgba;		// top-down, R G B A
	char					error[128];
};

capture_state	g_capture;
present_fn		g_present;
HWND			g_window;
bool			g_window_shown;

void grab_back_buffer( IDXGISwapChain* swap_chain )
{
	g_capture.error[0]			= 0;
	ID3D11Texture2D* back		= 0;
	if ( FAILED( swap_chain->GetBuffer( 0, __uuidof(ID3D11Texture2D), (void**)&back ) ) ) {
		strcpy( g_capture.error, "GetBuffer failed" );
		return;
	}
	D3D11_TEXTURE2D_DESC desc;
	back->GetDesc				( &desc );
	ID3D11Device* device		= 0;
	back->GetDevice				( &device );
	ID3D11DeviceContext* context = 0;
	device->GetImmediateContext	( &context );

	D3D11_TEXTURE2D_DESC staging_desc = desc;
	staging_desc.MipLevels		= 1;
	staging_desc.ArraySize		= 1;
	staging_desc.SampleDesc.Count = 1;
	staging_desc.SampleDesc.Quality = 0;
	staging_desc.Usage			= D3D11_USAGE_STAGING;
	staging_desc.BindFlags		= 0;
	staging_desc.CPUAccessFlags	= D3D11_CPU_ACCESS_READ;
	staging_desc.MiscFlags		= 0;
	ID3D11Texture2D* staging	= 0;
	ID3D11Texture2D* resolved	= 0;
	if ( SUCCEEDED( device->CreateTexture2D( &staging_desc, 0, &staging ) ) ) {
		if ( desc.SampleDesc.Count > 1 ) {
			D3D11_TEXTURE2D_DESC rd	= staging_desc;
			rd.Usage			= D3D11_USAGE_DEFAULT;
			rd.CPUAccessFlags	= 0;
			if ( SUCCEEDED( device->CreateTexture2D( &rd, 0, &resolved ) ) ) {
				context->ResolveSubresource	( resolved, 0, back, 0, desc.Format );
				context->CopyResource		( staging, resolved );
			}
		}
		else
			context->CopyResource	( staging, back );

		D3D11_MAPPED_SUBRESOURCE mapped;
		if ( SUCCEEDED( context->Map( staging, 0, D3D11_MAP_READ, 0, &mapped ) ) ) {
			bool const bgra		= desc.Format == DXGI_FORMAT_B8G8R8A8_UNORM || desc.Format == DXGI_FORMAT_B8G8R8A8_UNORM_SRGB ||
								  desc.Format == DXGI_FORMAT_B8G8R8X8_UNORM;
			g_capture.w			= desc.Width;
			g_capture.h			= desc.Height;
			g_capture.rgba.resize( size_t(desc.Width) * desc.Height * 4 );
			for ( unsigned y = 0; y < desc.Height; ++y ) {
				unsigned char const* src	= (unsigned char const*)mapped.pData + size_t(y) * mapped.RowPitch;
				unsigned char* dst			= &g_capture.rgba[ size_t(y) * desc.Width * 4 ];
				if ( !bgra )
					memcpy		( dst, src, desc.Width * 4 );
				else
					for ( unsigned x = 0; x < desc.Width; ++x, src += 4, dst += 4 ) {
						dst[0] = src[2]; dst[1] = src[1]; dst[2] = src[0]; dst[3] = src[3];
					}
			}
			context->Unmap		( staging, 0 );
		}
		else
			strcpy				( g_capture.error, "Map failed" );
	}
	else
		strcpy					( g_capture.error, "CreateTexture2D (staging) failed" );

	if ( resolved ) resolved->Release( );
	if ( staging ) staging->Release( );
	context->Release			( );
	device->Release				( );
	back->Release				( );
}

HRESULT STDMETHODCALLTYPE hooked_present( IDXGISwapChain* swap_chain, UINT sync_interval, UINT flags )
{
	DXGI_SWAP_CHAIN_DESC desc;
	if ( g_capture.hwnd && SUCCEEDED( swap_chain->GetDesc( &desc ) ) && desc.OutputWindow == g_capture.hwnd ) {
		LONG const n			= InterlockedIncrement( &g_capture.presents );
		LONG const target		= g_capture.target;
		if ( target && n >= target && !g_capture.ready ) {
			grab_back_buffer	( swap_chain );
			InterlockedExchange	( &g_capture.target, 0 );
			InterlockedExchange	( &g_capture.ready, 1 );
		}
		sync_interval			= 0;		// the bridge window is not a display: no vsync wait
	}
	return g_present			( swap_chain, sync_interval, flags );
}

bool install_present_hook( char* error, size_t error_size )
{
	if ( g_present )
		return					true;
	HWND const window			= CreateWindowExA( 0, "STATIC", "xrb_dxgi_probe", WS_POPUP, 0, 0, 16, 16, 0, 0, GetModuleHandleA(0), 0 );
	DXGI_SWAP_CHAIN_DESC desc;
	memset						( &desc, 0, sizeof(desc) );
	desc.BufferCount			= 1;
	desc.BufferDesc.Width		= 16;
	desc.BufferDesc.Height		= 16;
	desc.BufferDesc.Format		= DXGI_FORMAT_R8G8B8A8_UNORM;
	desc.BufferUsage			= DXGI_USAGE_RENDER_TARGET_OUTPUT;
	desc.OutputWindow			= window;
	desc.SampleDesc.Count		= 1;
	desc.Windowed				= TRUE;
	desc.SwapEffect				= DXGI_SWAP_EFFECT_DISCARD;
	IDXGISwapChain* swap_chain	= 0;
	ID3D11Device* device		= 0;
	ID3D11DeviceContext* context = 0;
	HRESULT hr					= D3D11CreateDeviceAndSwapChain( 0, D3D_DRIVER_TYPE_HARDWARE, 0, 0, 0, 0, D3D11_SDK_VERSION, &desc, &swap_chain, &device, 0, &context );
	if ( FAILED(hr) )
		hr						= D3D11CreateDeviceAndSwapChain( 0, D3D_DRIVER_TYPE_WARP, 0, 0, 0, 0, D3D11_SDK_VERSION, &desc, &swap_chain, &device, 0, &context );
	if ( FAILED(hr) ) {
		_snprintf				( error, error_size, "D3D11CreateDeviceAndSwapChain failed: 0x%08lx", (unsigned long)hr );
		DestroyWindow			( window );
		return					false;
	}
	void** const vtable			= *(void***)swap_chain;
	DWORD old_protect;
	VirtualProtect				( &vtable[8], sizeof(void*), PAGE_EXECUTE_READWRITE, &old_protect );
	g_present					= (present_fn)vtable[8];			// IDXGISwapChain::Present
	vtable[8]					= (void*)&hooked_present;
	VirtualProtect				( &vtable[8], sizeof(void*), old_protect, &old_protect );
	FlushInstructionCache		( GetCurrentProcess(), &vtable[8], sizeof(void*) );
	context->Release			( );
	device->Release				( );
	swap_chain->Release			( );
	DestroyWindow				( window );
	return						true;
}

// ---------------------------------------------------------------------------------------------------------------
// render window

LRESULT CALLBACK window_procedure( HWND window, UINT message, WPARAM wparam, LPARAM lparam )
{
	if ( message == WM_CLOSE )
		return					0;		// closed only by quit
	return						DefWindowProcA( window, message, wparam, lparam );
}

DWORD window_style( bool show )
{
	return						show ? ( WS_OVERLAPPEDWINDOW & ~( WS_THICKFRAME | WS_MAXIMIZEBOX ) ) : WS_POPUP;
}

HWND create_window( unsigned w, unsigned h, bool show )
{
	WNDCLASSA wc;
	memset						( &wc, 0, sizeof(wc) );
	wc.lpfnWndProc				= &window_procedure;
	wc.hInstance				= GetModuleHandleA( 0 );
	wc.hCursor					= LoadCursor( 0, IDC_ARROW );
	wc.hbrBackground			= (HBRUSH)GetStockObject( BLACK_BRUSH );
	wc.lpszClassName			= "xrb_render_window";
	RegisterClassA				( &wc );
	RECT r						= { 0, 0, (LONG)w, (LONG)h };
	AdjustWindowRect			( &r, window_style( show ), FALSE );
	HWND const window			= CreateWindowExA( show ? 0 : WS_EX_TOOLWINDOW, wc.lpszClassName, "X-Ray 2.0 - XRB host",
									window_style( show ), 40, 40, r.right - r.left, r.bottom - r.top, 0, 0, wc.hInstance, 0 );
	if ( window && show )
		ShowWindow				( window, SW_SHOWNOACTIVATE );
	return						window;
}

float srgb_to_linear( float v )
{
	return						( v <= 0.04045f ) ? v / 12.92f : powf( ( v + 0.055f ) / 1.055f, 2.4f );
}

} // namespace


// ---------------------------------------------------------------------------------------------------------------
// packages: what one object.put adds to the engine resources (see xrb_plain.h, object_put)

namespace {

bool read_file( std::string const& path, std::string& out )
{
	FILE* const f			= fopen( path.c_str(), "rb" );
	if ( !f )
		return				false;
	char buffer[65536];
	size_t n;
	out.clear				( );
	while ( ( n = fread( buffer, 1, sizeof(buffer), f ) ) > 0 )
		out.append			( buffer, n );
	fclose					( f );
	return					true;
}

// uncompressed 32-bit DDS as the addon writes it (write_dds_bgra: B G R A, top-down)
bool read_dds_bgra( std::string const& path, unsigned& w, unsigned& h, std::vector<unsigned char>& bgra )
{
	std::string data;
	if ( !read_file( path, data ) || data.size() < 128 || memcmp( data.data(), "DDS ", 4 ) )
		return				false;
	unsigned header[31];
	memcpy					( header, data.data() + 4, sizeof(header) );
	h						= header[2];
	w						= header[3];
	unsigned const pf_flags	= header[19];
	unsigned const bits		= header[21];
	if ( !( pf_flags & 0x40 ) || bits != 32 || !w || !h || data.size() < 128 + size_t(w) * h * 4 )
		return				false;		// compressed or not 32-bit: not what the addon writes
	unsigned const rmask = header[22], gmask = header[23], bmask = header[24], amask = header[25];
	bgra.resize				( size_t(w) * h * 4 );
	unsigned char const* src	= (unsigned char const*)data.data() + 128;
	if ( rmask == 0x00ff0000 && gmask == 0x0000ff00 && bmask == 0x000000ff ) {
		memcpy				( &bgra[0], src, bgra.size() );
		if ( !( pf_flags & 0x1 ) || !amask )
			for ( size_t i = 3; i < bgra.size(); i += 4 ) bgra[i] = 255;
	}
	else if ( rmask == 0x000000ff && gmask == 0x0000ff00 && bmask == 0x00ff0000 ) {
		for ( size_t i = 0; i < bgra.size(); i += 4 ) {
			bgra[i] = src[i + 2]; bgra[i + 1] = src[i + 1]; bgra[i + 2] = src[i]; bgra[i + 3] = amask ? src[i + 3] : 255;
		}
	}
	else
		return				false;
	return					true;
}

bool write_tga_bgra( std::string const& path, unsigned w, unsigned h, unsigned char const* bgra )
{
	unsigned char header[18];
	memset					( header, 0, sizeof(header) );
	header[2]				= 2;						// uncompressed true color
	header[12] = (unsigned char)( w & 0xff ); header[13] = (unsigned char)( w >> 8 );
	header[14] = (unsigned char)( h & 0xff ); header[15] = (unsigned char)( h >> 8 );
	header[16]				= 32;
	header[17]				= 0x28;						// 8 alpha bits, top-left origin
	std::string data( (char const*)header, sizeof(header) );
	data.append				( (char const*)bgra, size_t(w) * h * 4 );
	return					xrb_write_file( path, data.data(), data.size() );
}

// value = "..." of the property block "<name> = {" in a material text
bool replace_property_value( std::string& text, char const* name, std::string const& value )
{
	std::string const key	= std::string( "\t" ) + name + " = {";
	size_t const at			= text.find( key );
	if ( at == std::string::npos )
		return				false;
	size_t const v			= text.find( "value = ", at );
	size_t const end		= v == std::string::npos ? v : text.find( ",\r\n", v );
	size_t const end_lf		= v == std::string::npos ? v : text.find( ",\n", v );
	size_t const e			= end < end_lf ? end : end_lf;
	if ( v == std::string::npos || e == std::string::npos )
		return				false;
	text.replace			( v + 8, e - v - 8, value );
	return					true;
}

} // namespace
// ---------------------------------------------------------------------------------------------------------------

struct xrb_plain
{
	xrb_server				server;
	xrb_frame_shm			shm;
	HWND					window;
	bool					show;
	unsigned				w, h;			// current client size of the window
	std::string				packages_dir;		// <resources>\xrb
	std::string				gamedata_dir;
	std::string				material_template;	// materials/default.material
	unsigned				package_count;
	std::map<std::string, std::string>	textures;	// addon texture name -> "xrb/<package>/tN"
	std::map<std::string, std::string>	materials;	// texture path -> "xrb/<package>/mN"
	std::string				level;				// last `stage` name (status.level)
	unsigned				loads;				// `stage` requests served (status.loads)
	bool					quit;

	struct frame_request
	{
		bool				active;
		int					id;
		unsigned			w, h;
		bool				linear;
		DWORD				t_start;
		DWORD				t_last_progress;
		LONG				last_presents;
		DWORD				t_last_log;
		LONG				settle;				// presents to wait once the scene is loaded
	}						frame;

	void					reply			( xrb_json_writer& w ) { server.send_line( w.line() ); }
	void					reply_ok		( int id ) { if ( id < 0 ) return; xrb_json_writer w; w.i( "id", id ).b( "ok", true ); reply( w ); }
	void					reply_error		( xrb_engine_side& engine, int id, char const* text );
	void					dispatch		( xrb_server::message* m, xrb_engine_side& engine );
	void					frame_start		( xrb_engine_side& engine, int id, unsigned w, unsigned h, unsigned settle, bool linear );
	void					frame_poll		( xrb_engine_side& engine );
	bool					object_put		( xrb_engine_side& engine, unsigned oid, float const* xform,
											  void const* ogf, unsigned ogf_size, std::string& error );
};

void xrb_plain::reply_error( xrb_engine_side& engine, int id, char const* text )
{
	char line[512];
	_snprintf					( line, sizeof(line) - 1, "[xrb] error: %s", text );
	line[sizeof(line) - 1]		= 0;
	engine.log					( line );
	if ( id < 0 )
		return;
	xrb_json_writer w;
	w.i( "id", id ).b( "ok", false ).s( "error", text );
	reply						( w );
}

static void read3( xrb_json const& j, char const* key, float* out, float x, float y, float z )
{
	out[0] = x; out[1] = y; out[2] = z;
	j.arr						( key, out, 3 );
}

void xrb_plain::frame_start( xrb_engine_side& engine, int id, unsigned w, unsigned h, unsigned settle, bool linear )
{
	if ( w < 16 ) w = 16;
	if ( h < 16 ) h = 16;
	if ( w > 8192 ) w = 8192;
	if ( h > 8192 ) h = 8192;
	unsigned extra				= 2;			// logic -> render thread latency: camera of this tick reaches Present later
	if ( w != this->w || h != this->h ) {
		xrb_plain_resize		( this, w, h );
		engine.set_frame_size	( w, h );		// the engine re-creates its output for the new client size
		extra					+= 4;
	}
	frame.active				= true;
	frame.id					= id;
	frame.w						= w;
	frame.h						= h;
	frame.linear				= linear;
	frame.t_start				= GetTickCount( );
	frame.t_last_progress		= frame.t_start;
	frame.last_presents			= g_capture.presents;
	frame.t_last_log			= 0;
	frame.settle				= LONG( settle + extra );
	InterlockedExchange			( &g_capture.ready, 0 );
	InterlockedExchange			( &g_capture.target, g_capture.presents + LONG( settle + extra ) );
}

void xrb_plain::frame_poll( xrb_engine_side& engine )
{
	if ( !frame.active )
		return;
	DWORD const now				= GetTickCount( );
	// models load asynchronously (mount, cook, texture conversion): a frame asked right after object.put
	// waits for them (as the other hosts, which load in object.put), up to 2 minutes
	if ( engine.objects_loading( ) && now - frame.t_start < 120000 ) {
		InterlockedExchange		( &g_capture.ready, 0 );
		InterlockedExchange		( &g_capture.target, g_capture.presents + frame.settle );
		frame.last_presents		= g_capture.presents;
		frame.t_last_progress	= now;
		return;
	}
	if ( g_capture.presents != frame.last_presents ) {
		frame.last_presents		= g_capture.presents;
		frame.t_last_progress	= now;
	}
	if ( !g_capture.ready ) {
		if ( now - frame.t_last_progress > 10000 ) {
			frame.active		= false;
			InterlockedExchange	( &g_capture.target, 0 );
			reply_error			( engine, frame.id, "the engine does not present frames" );
		}
		return;
	}
	frame.active				= false;
	InterlockedExchange			( &g_capture.ready, 0 );
	if ( g_capture.error[0] ) {
		reply_error				( engine, frame.id, g_capture.error );
		return;
	}
	if ( g_capture.w != frame.w || g_capture.h != frame.h ) {
		// output not re-created yet: try again on the next presents
		if ( now - frame.t_start > 3000 && ( now - frame.t_start ) / 1000 != ( frame.t_last_log ) ) {
			frame.t_last_log	= ( now - frame.t_start ) / 1000;
			char line[256];
			_snprintf			( line, sizeof(line) - 1, "[xrb] frame %ux%u: captured %ux%u, presents %ld",
								  frame.w, frame.h, g_capture.w, g_capture.h, g_capture.presents );
			line[sizeof(line) - 1] = 0;
			engine.log			( line );
		}
		frame.active			= true;
		InterlockedExchange		( &g_capture.target, g_capture.presents + 2 );
		return;
	}

	float lut[256];
	for ( int i = 0; i < 256; ++i )
		lut[i]					= frame.linear ? srgb_to_linear( i / 255.f ) : i / 255.f;

	unsigned const W = g_capture.w, H = g_capture.h;
	float* dst					= shm.begin( W, H );
	if ( !dst ) {
		reply_error				( engine, frame.id, "shared memory" );
		return;
	}
	for ( unsigned y = 0; y < H; ++y ) {
		unsigned char const* row	= &g_capture.rgba[ size_t( H - 1 - y ) * W * 4 ];		// bottom-up
		float* o				= dst + size_t(y) * W * 4;
		for ( unsigned x = 0; x < W; ++x, row += 4, o += 4 ) {
			o[0] = lut[row[0]]; o[1] = lut[row[1]]; o[2] = lut[row[2]]; o[3] = 1.f;
		}
	}
	float const ms				= float( GetTickCount() - frame.t_start );
	unsigned const buf			= shm.end( ms );
	xrb_json_writer w;
	w.i( "id", frame.id ).b( "ok", true ).s( "shm", shm.name() ).i( "buf", int(buf) ).i( "w", int(W) ).i( "h", int(H) )
	 .i( "seq", int( shm.seq() ) ).n( "ms", ms ).i( "frame", int( engine.frame_id() ) );
	reply						( w );
}

void xrb_plain::dispatch( xrb_server::message* m, xrb_engine_side& engine )
{
	xrb_json j;
	if ( !j.parse( m->json ) ) { reply_error( engine, -1, "bad json" ); return; }
	char const* cmd				= j.str( "cmd" );
	int const id				= j.has( "id" ) ? int( j.num( "id" ) ) : -1;

	if ( !strcmp( cmd, "hello" ) ) {
		xrb_json_writer w;
		w.i( "id", id ).b( "ok", true ).s( "engine", XRB_ENGINE_NAME ).i( "proto", XRB_PROTO_VERSION )
		 .s( "renderer", "dx11" ).s( "level", "" );
		w.begin_arr( "levels" ).end_arr( );
		w.begin_arr( "weathers" ).end_arr( );
		reply					( w );
	}
	else if ( !strcmp( cmd, "status" ) ) {
		bool const ready		= engine.scene_ready( ) && !engine.objects_loading( );
		xrb_json_writer w;
		w.i( "id", id ).b( "ok", true ).s( "level", level.c_str() ).b( "level_ready", ready ).i( "frame", int( engine.frame_id() ) )
		 .i( "w", int(this->w) ).i( "h", int(this->h) ).i( "objects", int( engine.objects() ) ).i( "loads", int( loads ) )
		 .i( "loading", int( engine.objects_loading() ) );
		reply					( w );
	}
	else if ( !strcmp( cmd, "stage" ) ) {
		// no levels in this host: the scene is always the Blender scene; the name is kept for the client,
		// which waits for status.level == the staged level (and a new `loads` count after a rescan)
		level					= j.str( "level", "" );
		++loads;
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "env" ) || !strcmp( cmd, "reset" ) ) {
		reply_ok				( id );		// no weathers / device reset in this host
	}
	else if ( !strcmp( cmd, "camera" ) ) {
		xrb_camera c;
		read3					( j, "pos", c.pos, 0, 2, -10 );
		read3					( j, "dir", c.dir, 0, 0, 1 );
		read3					( j, "up", c.up, 0, 1, 0 );
		c.fov					= float( j.num( "fov", 60 ) );
		c.znear					= float( j.num( "near", 0.2 ) );
		c.zfar					= float( j.num( "far", 1000 ) );
		engine.set_camera		( c );
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "frame" ) ) {
		if ( frame.active ) { reply_error( engine, id, "frame already requested" ); return; }
		if ( !engine.scene_ready() ) { reply_error( engine, id, "scene is not ready" ); return; }
		frame_start				( engine, id, unsigned( j.num( "w", 640 ) ), unsigned( j.num( "h", 480 ) ),
								  unsigned( j.num( "settle", 1 ) ), j.num( "linear", 0 ) != 0 );
	}
	else if ( !strcmp( cmd, "sun" ) ) {
		xrb_sun s;
		s.off					= j.num( "off", 0 ) != 0;
		read3					( j, "dir", s.dir, -0.3f, -1, 0.4f );
		read3					( j, "color", s.color, 1, 1, 1 );
		engine.set_sun			( s );
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "object.put" ) ) {
		float xform[16]			= { 1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1 };
		j.arr					( "xform", xform, 16 );
		if ( !m->data || !m->data_size ) { reply_error( engine, id, "object.put: no OGF data" ); return; }
		std::string error;
		if ( !object_put( engine, unsigned( j.num( "oid" ) ), xform, m->data, m->data_size, error ) ) {
			reply_error			( engine, id, ( "object.put: " + error ).c_str() );
			return;
		}
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "object.xform" ) ) {
		float xform[16]			= { 1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1 };
		j.arr					( "xform", xform, 16 );
		engine.object_xform		( unsigned( j.num( "oid" ) ), xform );
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "object.remove" ) ) {
		engine.object_remove	( unsigned( j.num( "oid" ) ) );
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "scene.clear" ) ) {
		engine.scene_clear		( );
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "light.put" ) ) {
		xrb_light l;
		l.spot					= !strcmp( j.str( "type", "point" ), "spot" );
		read3					( j, "pos", l.pos, 0, 0, 0 );
		read3					( j, "dir", l.dir, 0, -1, 0 );
		read3					( j, "color", l.color, 1, 1, 1 );
		l.range					= float( j.num( "range", 10 ) );
		l.cone					= float( j.num( "cone", 3.14159265 / 3 ) );
		l.shadow				= j.num( "shadow", 1 ) != 0;
		engine.light_put		( unsigned( j.num( "lid" ) ), l );
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "light.remove" ) ) {
		engine.light_remove		( unsigned( j.num( "lid" ) ) );
		reply_ok				( id );
	}
	else if ( !strcmp( cmd, "console" ) || !strcmp( cmd, "cvar" ) ) {
		xrb_json_writer w;
		w.i( "id", id ).b( "ok", true ).b( "known", false );
		reply					( w );
	}
	else if ( !strcmp( cmd, "quit" ) ) {
		reply_ok				( id );
		quit					= true;
	}
	else {
		char text[160];
		_snprintf				( text, sizeof(text) - 1, "unknown command: %s", cmd );
		text[sizeof(text) - 1]	= 0;
		reply_error				( engine, id, text );
	}
}

bool xrb_plain::object_put( xrb_engine_side& engine, unsigned oid, float const* xform, void const* ogf, unsigned ogf_size, std::string& error )
{
	std::vector<xrb_ogf_surface> surfaces;
	if ( !xrb_ogf_surfaces( ogf, ogf_size, surfaces, error ) )
		return				false;

	char package[32];
	sprintf					( package, "p%u", ++package_count );
	std::string const dir	= packages_dir + "\\" + package;
	xrb_remove_tree			( dir );
	unsigned texture_count = 0, material_count = 0;

	for ( size_t i = 0; i < surfaces.size(); ++i ) {
		xrb_ogf_surface& s	= surfaces[i];
		// texture: the addon's DDS -> TGA + options (converted by the engine on first use)
		std::string texture	= "editor/default";
		std::map<std::string, std::string>::const_iterator t = textures.find( s.texture );
		if ( t != textures.end() )
			texture			= t->second;
		else if ( !s.texture.empty() ) {
			unsigned w, h;
			std::vector<unsigned char> bgra;
			std::string const dds = gamedata_dir + "\\textures\\" + s.texture + ".dds";
			if ( read_dds_bgra( dds, w, h, bgra ) ) {
				char name[32];
				sprintf		( name, "t%u", texture_count++ );
				std::string const tex_dir = dir + "\\textures";
				xrb_make_dirs	( tex_dir );
				static char const options[] =
					"options = {\r\n\tformat = \"UNCOMPRESSED\",\r\n\thas_mip_levels = 1,\r\n\tsrgb = 1,\r\n"
					"\ttexture_dimension = 1,\r\n\tver = \"1.2\",\r\n} -- options\r\n\r\n";
				if ( write_tga_bgra( tex_dir + "\\" + name + ".tga", w, h, &bgra[0] ) &&
					 xrb_write_file( tex_dir + "\\" + name + ".options", options, sizeof(options) - 1 ) ) {
					texture	= std::string( "xrb/" ) + package + "/" + name;
					textures[ s.texture ] = texture;
				}
			}
			else {
				char line[512];
				_snprintf	( line, sizeof(line) - 1, "[xrb] texture not found or not 32-bit: %s", dds.c_str() );
				line[sizeof(line) - 1] = 0;
				engine.log	( line );
			}
		}
		// material: default.material with this diffuse texture
		std::map<std::string, std::string>::const_iterator m = materials.find( texture );
		if ( m != materials.end() ) {
			s.material		= m->second;
			continue;
		}
		if ( material_template.empty() ) {
			s.material		= "default";
			continue;
		}
		std::string text	= material_template;
		replace_property_value	( text, "texture_diffuse", "\"" + texture + "\"" );
		replace_property_value	( text, "description", "\"xrb: " + texture + "\"" );
		replace_property_value	( text, "constant_diffuse", "float4( 1, 1, 1, 1 )" );
		// the template's normal map is the editor's bevelled panel (textures/editor/default_nmap): Blender meshes
		// come without normal maps, so the bridge material shades with the vertex normals
		replace_property_value	( text, "use_nmap", "false" );
		char name[32];
		sprintf				( name, "m%u", material_count++ );
		std::string const mat_dir = dir + "\\materials";
		xrb_make_dirs		( mat_dir );
		if ( !xrb_write_file( mat_dir + "\\" + name + ".material", text.data(), text.size() ) ) { error = "cannot write material"; return false; }
		s.material			= std::string( "xrb/" ) + package + "/" + name;
		materials[ texture ] = s.material;
	}

	if ( !xrb_ogf_to_model( ogf, ogf_size, surfaces, dir + "\\models\\o.model", error ) )
		return				false;
	if ( !engine.object_put( oid, xform, dir.c_str(), package ) ) {
		error				= "the engine refused the model";
		return				false;
	}
	return					true;
}

// ---------------------------------------------------------------------------------------------------------------

xrb_plain* xrb_plain_create( unsigned short port, char const* resources_dir, char const* gamedata_dir, bool show_window )
{
	xrb_plain* const p			= new xrb_plain;
	p->window					= 0;
	p->show						= show_window;
	p->w						= 640;
	p->h						= 480;
	p->packages_dir				= std::string( resources_dir ) + "\\xrb";
	p->gamedata_dir				= gamedata_dir;
	p->package_count			= 0;
	// packages and their converted files from the previous run
	xrb_remove_tree				( p->packages_dir );
	xrb_remove_tree				( std::string( resources_dir ) + "\\platforms\\pc_dx11\\models\\xrb" );
	xrb_remove_tree				( std::string( resources_dir ) + "\\platforms\\pc_dx11\\textures\\xrb" );
	xrb_remove_tree				( std::string( resources_dir ) + "\\platforms\\pc_dx11\\materials\\xrb" );
	xrb_make_dirs				( p->packages_dir );
	read_file					( std::string( resources_dir ) + "\\sources\\materials\\default.material", p->material_template );
	p->quit						= false;
	p->loads					= 1;
	memset						( &p->frame, 0, sizeof(p->frame) );
	char shm_prefix[64];
	_snprintf					( shm_prefix, sizeof(shm_prefix) - 1, "xrb_%u", unsigned(port) );
	shm_prefix[sizeof(shm_prefix) - 1] = 0;
	p->shm.set_prefix			( shm_prefix );

	char error[256]				= "";
	if ( !install_present_hook( error, sizeof(error) ) )
		OutputDebugStringA		( error );
	if ( !g_window )
		xrb_plain_create_window	( show_window );
	p->window					= g_window;
	p->show						= g_window_shown;
	g_capture.hwnd				= p->window;
	if ( port )
		p->server.start			( port );
	return						p;
}

void xrb_plain_destroy( xrb_plain* p )
{
	if ( !p )
		return;
	g_capture.hwnd				= 0;
	p->server.stop				( );
	delete						p;		// the window belongs to the main thread and goes with the process
}

void* xrb_plain_window( xrb_plain* p )
{
	return						p ? p->window : 0;
}

void xrb_plain_resize( xrb_plain* p, unsigned w, unsigned h )
{
	if ( !p || !p->window )
		return;
	p->w						= w;
	p->h						= h;
	RECT r						= { 0, 0, (LONG)w, (LONG)h };
	AdjustWindowRect			( &r, window_style( p->show ), FALSE );
	// asynchronous: the window belongs to the main thread, which may be waiting for this (logic) thread
	SetWindowPos				( p->window, 0, 0, 0, r.right - r.left, r.bottom - r.top,
								  SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS );
}

void xrb_plain_create_window( bool show_window )
{
	g_window_shown				= show_window;
	g_window					= create_window( 640, 480, show_window );
}

void xrb_plain_tick( xrb_plain* p, xrb_engine_side& engine )
{
	for ( unsigned n = 0; n < 256 && !p->quit; ++n ) {
		xrb_server::message* m	= p->server.pop( );
		if ( !m )
			break;
		p->dispatch				( m, engine );
		xrb_server::free_message( m );
	}
	p->frame_poll				( engine );
	if ( p->quit ) {
		p->quit					= false;
		engine.quit				( );
	}
}

bool xrb_plain_command_line( char const* key, char* value, unsigned value_size )
{
	// own parser: the engine wants -key=value, the addon passes "-key value" (see xrb_entry_point.cpp)
	char const* line			= GetCommandLineA( );
	size_t const key_length		= strlen( key );
	for ( char const* p = strstr( line, key ); p; p = strstr( p + 1, key ) ) {
		if ( p == line || p[-1] != '-' || ( p[key_length] && p[key_length] != ' ' && p[key_length] != '=' && p[key_length] != '\t' ) )
			continue;
		char const* v			= p + key_length;
		while ( *v == ' ' || *v == '=' || *v == '\t' ) ++v;
		unsigned n				= 0;
		if ( *v == '"' ) {
			++v;
			while ( v[n] && v[n] != '"' && n + 1 < value_size ) ++n;
		}
		else
			while ( v[n] && v[n] != ' ' && v[n] != '\t' && n + 1 < value_size ) ++n;
		if ( value && value_size ) {
			memcpy				( value, v, n );
			value[n]			= 0;
		}
		return					true;
	}
	return						false;
}

void xrb_hide_window( void* window )
{
	if ( window && IsWindowVisible( (HWND)window ) )
		ShowWindow				( (HWND)window, SW_HIDE );
}

void xrb_client_size( void* window, unsigned& w, unsigned& h )
{
	RECT r						= { 0, 0, 0, 0 };
	GetClientRect				( (HWND)window, &r );
	w							= unsigned( r.right - r.left );
	h							= unsigned( r.bottom - r.top );
}

void xrb_full_path( char const* path, char* out, unsigned out_size )
{
	if ( !GetFullPathNameA( path, out_size, out, 0 ) && out_size ) {
		strncpy					( out, path, out_size - 1 );
		out[out_size - 1]		= 0;
	}
}

bool xrb_is_directory( char const* path )
{
	DWORD const attributes		= GetFileAttributesA( path );
	return						attributes != INVALID_FILE_ATTRIBUTES && ( attributes & FILE_ATTRIBUTE_DIRECTORY );
}

static WNDPROC	s_engine_window_procedure;

static LRESULT CALLBACK keep_active_procedure( HWND window, UINT message, WPARAM wparam, LPARAM lparam )
{
	if ( message == WM_ACTIVATE && ( LOWORD( wparam ) == WA_INACTIVE || HIWORD( wparam ) ) )
		return					0;
	if ( message == WM_ACTIVATEAPP && !wparam )
		return					0;
	return						CallWindowProcA( s_engine_window_procedure, window, message, wparam, lparam );
}

void xrb_keep_active( void* engine_main_window )
{
	HWND const window			= (HWND)engine_main_window;
	if ( !window || s_engine_window_procedure )
		return;
	s_engine_window_procedure	= (WNDPROC)SetWindowLongPtrA( window, GWLP_WNDPROC, (LONG_PTR)&keep_active_procedure );
	PostMessageA				( window, WM_ACTIVATE, WA_ACTIVE, 0 );		// in case it was deactivated already
}
