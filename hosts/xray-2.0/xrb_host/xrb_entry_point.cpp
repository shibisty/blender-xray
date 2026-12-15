// XRB host for X-Ray 2.0: process entry and the engine user module.
//
// Same start-up as stalker2_pc (stalker2_pc_entry_point.cpp, stalker2_pc_application.cpp), with the bridge world in
// place of the game module (game_module_proxy.cpp, game_entry_point.cpp). The engine itself is xray_engine_pc.dll,
// unchanged.
#include "pch.h"
#include <xray/engine/api.h>
#include <xray/engine/engine_user.h>
#include "xrb_world.h"
#include "xrb_plain.h"

#include <xray/os_preinclude.h>
#undef NOUSER
#undef NOMSG
#undef NOWINMESSAGES
#include <xray/os_include.h>

#pragma comment( lib, "delayimp.lib" )

namespace xrb {

xray::memory::doug_lea_allocator_type*	g_allocator	= 0;

} // namespace xrb

namespace {

xray::uninitialized_reference< xray::memory::doug_lea_allocator_type >	s_allocator;
xray::uninitialized_reference< xrb::world >								s_world;

class module_proxy : public xray::engine_user::module_proxy {
private:
	virtual	xray::engine_user::world*	create_world		(
			xray::engine_user::engine& engine,
			xray::render::world& render_world,
			xray::sound::world& sound,
			xray::network::world& network
		)
	{
		XRAY_UNREFERENCED_PARAMETERS	( &sound, &network );
		s_allocator->user_current_thread_id	( );
		XRAY_CONSTRUCT_REFERENCE		( s_world, xrb::world )	( engine, render_world );
		return							&*s_world;
	}

	virtual	void						destroy_world		( xray::engine_user::world*& world )
	{
		R_ASSERT						( &*s_world == world );
		XRAY_DESTROY_REFERENCE			( s_world );
		world							= 0;
	}

	virtual	void						register_memory_allocators	( )
	{
		// the render world takes this allocator too (engine_world::create_render)
		XRAY_CONSTRUCT_REFERENCE		( s_allocator, xray::memory::doug_lea_allocator_type );
		s_allocator->do_register		( 256*Mb, "xrb" );
		xrb::g_allocator				= &*s_allocator;
	}

	virtual	xray::memory::doug_lea_allocator_type& allocator	( )
	{
		R_ASSERT						( xrb::g_allocator );
		return							*xrb::g_allocator;
	}
}; // class module_proxy

module_proxy	s_proxy;
int				s_exit_code	= 0;
char			s_engine_command_line[4096];

// The engine parses its command line strictly (-key or -key=value, unknown keys end the process), while the addon
// passes "-xrb_port 5555"-style keys. The engine gets the executable, -windowed and the value of -xrb_engine.
void make_engine_command_line	( )
{
	char exe[MAX_PATH];
	GetModuleFileNameA			( 0, exe, sizeof(exe) );
	char extra[2048]			= "";
	xrb_plain_command_line		( "xrb_engine", extra, sizeof(extra) );
	_snprintf					( s_engine_command_line, sizeof(s_engine_command_line) - 1, "\"%s\" -windowed %s", exe, extra );
	s_engine_command_line[sizeof(s_engine_command_line) - 1] = 0;
}

struct guard {
	guard						( )
	{
		make_engine_command_line	( );
		xrb_plain_create_window		( xrb_plain_command_line( "xrb_show", 0, 0 ) );
		xray::engine::preinitialize	( s_proxy, s_engine_command_line, "xrb", __DATE__ );
		xray::engine::initialize	( );
	}

	~guard						( )
	{
		xray::engine::finalize		( );
	}
}; // struct guard

void main_protected				( pvoid )
{
	guard						guard;
	xray::engine::execute		( );
	s_exit_code					= xray::engine::get_exit_code( );
}

} // namespace

int __stdcall WinMain			( HINSTANCE instance, HINSTANCE previous_instance, pstr command_line, int show_command )
{
	XRAY_UNREFERENCED_PARAMETERS	( instance, previous_instance, command_line, show_command );
	xray::debug::protected_call	( &main_protected, 0 );
	return						s_exit_code;
}
