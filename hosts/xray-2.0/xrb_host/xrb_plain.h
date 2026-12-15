// XRB host for X-Ray 2.0: interface between the engine side and the plain Win32 side.
//
// The engine side (xrb_world.cpp, xrb_module.cpp, xrb_entry_point.cpp) includes X-Ray 2.0 headers, which redefine
// malloc/free and route memory through engine allocators. The plain side (xrb_plain.cpp) holds what is shared
// with the other hosts (hosts/common: TCP server, JSON, frame shared memory) plus Win32 window, D3D11 Present hook
// and OGF -> model conversion, all on the CRT. Only plain types cross this header.
#pragma once

struct xrb_camera
{
	float			pos[3];
	float			dir[3];
	float			up[3];
	float			fov;			// vertical, degrees
	float			znear;
	float			zfar;
};

struct xrb_sun
{
	bool			off;			// back to the default sun
	float			dir[3];			// where the light goes (X-Ray space)
	float			color[3];
};

struct xrb_light
{
	bool			spot;			// point otherwise
	float			pos[3];
	float			dir[3];			// spot axis (X-Ray space)
	float			color[3];		// linear, may exceed 1
	float			range;			// metres
	float			cone;			// full spot angle, radians
	bool			shadow;
};

// what the plain side asks of the engine (implemented by the bridge world, called on the engine logic thread)
struct xrb_engine_side
{
	virtual bool		scene_ready		( ) = 0;
	virtual unsigned	frame_id		( ) = 0;
	virtual void		set_camera		( xrb_camera const& camera ) = 0;
	virtual void		set_frame_size	( unsigned w, unsigned h ) = 0;		// render window client size
	virtual void		set_sun			( xrb_sun const& sun ) = 0;
	virtual void		light_put		( unsigned lid, xrb_light const& light ) = 0;
	virtual void		light_remove	( unsigned lid ) = 0;
	// package written by the plain side: <package_dir>\{models,materials,textures} are mounted at
	// resources/{models,materials,textures}/xrb/<package>; the object is resources/models/xrb/<package>/o.model
	virtual bool		object_put		( unsigned oid, float const* xform, char const* package_dir, char const* package ) = 0;
	virtual void		object_xform	( unsigned oid, float const* xform ) = 0;
	virtual void		object_remove	( unsigned oid ) = 0;
	virtual void		scene_clear		( ) = 0;
	virtual unsigned	objects			( ) = 0;
	virtual unsigned	objects_loading	( ) = 0;
	virtual void		quit			( ) = 0;
	virtual void		log				( char const* text ) = 0;
};

struct xrb_plain;

// creates the render window on the calling thread: call it on the main thread before the engine starts. The renderer
// resizes its swap chain to the window client size on the render (main) thread (res_render_output::resize), and
// DXGI talks to the window synchronously there, so the window must belong to that thread.
void		xrb_plain_create_window	( bool show_window );

// port: TCP port (0: no server); resources_dir: physical resources folder (packages go to <resources_dir>\xrb);
// gamedata_dir: where the addon writes textures (<gamedata_dir>\textures\<name>.dds)
xrb_plain*	xrb_plain_create		( unsigned short port, char const* resources_dir, char const* gamedata_dir, bool show_window );
void		xrb_plain_destroy		( xrb_plain* plain );
void*		xrb_plain_window		( xrb_plain* plain );			// HWND the engine renders into
void		xrb_plain_resize		( xrb_plain* plain, unsigned w, unsigned h );
void		xrb_plain_tick			( xrb_plain* plain, xrb_engine_side& engine );
bool		xrb_plain_command_line	( char const* key, char* value, unsigned value_size );

// Win32 helpers for the engine side (X-Ray 2.0 headers configure windows.h without SW_*, file attributes etc.)
void		xrb_hide_window			( void* window );
// the engine ticks the logic (and the bridge) only while its main window is active (engine_world_win.cpp, WM_ACTIVATE):
// the bridge runs in the background, so deactivation of the hidden main window is dropped
void		xrb_keep_active			( void* engine_main_window );
void		xrb_client_size			( void* window, unsigned& w, unsigned& h );
void		xrb_full_path			( char const* path, char* out, unsigned out_size );
bool		xrb_is_directory		( char const* path );
