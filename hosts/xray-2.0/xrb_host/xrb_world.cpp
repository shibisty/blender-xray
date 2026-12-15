// XRB host for X-Ray 2.0: the engine user world that replaces the game (see game.cpp: query_scene, tick).
//
// The bridge world owns one scene, one scene view and one output window on the bridge window (xrb_plain.cpp).
// Objects come as packages written by the plain side: <package_dir>\{models,materials,textures} are mounted into the
// virtual file system at resources/{models,materials,textures}/xrb/<package> and the model is queried as
// resources/models/xrb/<package>/o.model/render (static_render_model_instance_class: render part only, no collision).
#include "pch.h"
#include "xrb_world.h"
#include <xray/render/world.h>
#include <xray/render/facade/game_renderer.h>
#include <xray/render/facade/scene_renderer.h>
#include <xray/render/facade/common_types.h>
#include <xray/render/facade/light_props.h>
#include <xray/render/facade/model.h>

using xrb::world;
using xray::math::float3;
using xray::math::float4;
using xray::math::float4x4;

namespace {

u32 const sun_light_id		= 1;
u32 const first_light_id	= 100;		// + slot in m_lights

float3 normalized( float3 const& v, float3 const& fallback )
{
	float const length		= xray::math::sqrt( v.x*v.x + v.y*v.y + v.z*v.z );
	return					length > 1e-6f ? v / length : fallback;
}

float4x4 to_float4x4( float const* m )
{
	// row-major, rows are i, j, k (axes) and c (translation), as the addon sends X-Ray matrices
	float4x4 result;
	result.i				= float4( m[0], m[1], m[2], m[3] );
	result.j				= float4( m[4], m[5], m[6], m[7] );
	result.k				= float4( m[8], m[9], m[10], m[11] );
	result.c				= float4( m[12], m[13], m[14], m[15] );
	return					result;
}

} // namespace

world::world				( xray::engine_user::engine& engine, xray::render::world& render_world ) :
	m_engine				( engine ),
	m_render_world			( render_world ),
	m_renderer				( render_world.game_renderer() ),
	m_plain					( 0 ),
	m_mount_count			( 0 ),
	m_frame_id				( 0 ),
	m_output_w				( 0 ),
	m_output_h				( 0 ),
	m_wanted_w				( 0 ),
	m_wanted_h				( 0 ),
	m_object_revision		( 0 ),
	m_sun_added				( false ),
	m_sun_dirty				( false ),
	m_quit					( false ),
	m_exit_pending			( false )
{
	for ( u32 i = 0; i < max_objects; ++i ) {
		m_objects[i].used		= false;
		m_objects[i].in_scene	= false;
		m_objects[i].loading	= false;
		m_objects[i].pending_add	= false;
		m_objects[i].revision	= 0;
		m_objects[i].pending_mounts	= 0;
	}
	for ( u32 i = 0; i < max_lights; ++i ) {
		m_lights[i].used	= false;
		m_lights[i].added	= false;
		m_lights[i].dirty	= false;
	}

	m_viewport.left			= 0.f;
	m_viewport.top			= 0.f;
	m_viewport.right		= 1.f;
	m_viewport.bottom		= 1.f;

	xrb_camera camera		= { { 0, 2, -10 }, { 0, 0, 1 }, { 0, 1, 0 }, 60.f, 0.2f, 1000.f };
	m_camera				= camera;
	xrb_sun sun				= { true, { -0.3f, -1.f, 0.4f }, { 1.f, 1.f, 1.f } };
	m_sun					= sun;

	char port_text[32]		= "";
	unsigned short port		= 0;
	if ( xrb_plain_command_line( "xrb_port", port_text, sizeof(port_text) ) )
		port				= (unsigned short)atoi( port_text );

	char resources[512];
	xrb_full_path			( m_engine.get_resources_path(), resources, sizeof(resources) );
	char gamedata[512];
	if ( !xrb_plain_command_line( "xrb_gamedata", gamedata, sizeof(gamedata) ) ) {
		strings::copy		( gamedata, resources );
		strings::append		( gamedata, sizeof(gamedata), "\\xrb_gamedata" );
	}
	bool const show			= xrb_plain_command_line( "xrb_show", 0, 0 );
	m_plain					= xrb_plain_create( port, resources, gamedata, show );
	LOG_INFO				( "xrb: port %d, resources %s, gamedata %s", int(port), resources, gamedata );

	unsigned w, h;
	xrb_client_size			( xrb_plain_window( m_plain ), w, h );
	m_wanted_w				= w;
	m_wanted_h				= h;

	xrb_keep_active			( m_engine.get_main_window_handle( ) );
	query_scene				( );
}

world::~world				( )
{
	// no render commands here: the render channel is closed when the engine destroys the world
	for ( u32 i = 0; i < max_objects; ++i )
		m_objects[i].model	= 0;
	m_output_window			= 0;
	m_scene_view			= 0;
	m_scene					= 0;
	for ( u32 i = 0; i < m_mount_count; ++i )
		m_mounts[i]			= 0;
	xrb_plain_destroy		( m_plain );
}

void world::query_scene		( )
{
	xray::render::editor_renderer_configuration	configuration;
	configuration.m_create_terrain			= false;
	configuration.m_create_particle_world	= false;

	xray::resources::user_data_variant scene_data;
	scene_data.set			( configuration );

	xray::resources::user_data_variant window_data;
	HWND window				= (HWND)xrb_plain_window( m_plain );
	window_data.set			( window );
	xray::resources::user_data_variant const* data[] = { &scene_data, 0, &window_data };

	xray::const_buffer		buffer( "", 1 );
	xray::resources::creation_request requests[] = {
		xray::resources::creation_request( "xrb_scene", buffer, xray::resources::scene_class ),
		xray::resources::creation_request( "xrb_scene_view", buffer, xray::resources::scene_view_class ),
		xray::resources::creation_request( "xrb_output_window", buffer, xray::resources::render_output_window_class )
	};
	m_output_w				= m_wanted_w;
	m_output_h				= m_wanted_h;
	xray::resources::query_create_resources( requests, boost::bind( &world::on_scene_created, this, _1 ), xrb::g_allocator, data );
}

void world::on_scene_created	( xray::resources::queries_result& data )
{
	R_ASSERT				( data.is_successful(), "xrb: cannot create the scene" );
	m_scene					= static_cast_resource_ptr< xray::render::scene_ptr >( data[0].get_unmanaged_resource() );
	m_scene_view			= static_cast_resource_ptr< xray::render::scene_view_ptr >( data[1].get_unmanaged_resource() );
	m_output_window			= static_cast_resource_ptr< xray::render::render_output_window_ptr >( data[2].get_unmanaged_resource() );
	m_sun_dirty				= true;		// render commands go from tick only: the render channel is not ready here
	LOG_INFO				( "xrb: scene is ready" );
}

void world::tick			( u32 current_frame_id )
{
	m_frame_id				= current_frame_id;

	xrb_hide_window			( m_engine.get_main_window_handle( ) );		// the bridge renders into its own window

	if ( m_exit_pending ) {			// the scene was emptied by the previous frame
		m_exit_pending		= false;
		m_engine.exit		( 0 );
	}

	xrb_plain_tick			( m_plain, *this );
	if ( m_quit ) {
		// the scene is released after the world, and ~scene does not survive lights still registered in it
		// (light::destroy_impl, loose_oct_tree::erase): empty it here, while render commands can be issued
		m_quit				= false;
		for ( u32 i = 0; i < max_objects; ++i )
			if ( m_objects[i].used )
				detach		( m_objects[i] );
		if ( m_sun_added && m_scene )
			m_renderer.scene().remove_light	( m_scene, sun_light_id );
		m_sun_added			= false;
		remove_lights		( );
		m_sun_dirty			= false;
		m_exit_pending		= true;
	}

	if ( !m_scene ) {
		m_renderer.end_frame	( );
		return;
	}

	if ( m_sun_dirty && !m_exit_pending )
		apply_sun			( );
	if ( !m_exit_pending )
		apply_lights		( );
	for ( u32 i = 0; i < max_objects; ++i ) {
		object& o			= m_objects[i];
		if ( o.used && o.pending_add && o.model ) {
			m_renderer.scene().add_model	( m_scene, o.model, o.transform );
			o.in_scene		= true;
			o.pending_add	= false;
		}
	}

	float const aspect		= m_output_h ? float(m_output_w) / float(m_output_h) : 1.f;
	float3 const position( m_camera.pos[0], m_camera.pos[1], m_camera.pos[2] );
	float3 const direction	= normalized( float3( m_camera.dir[0], m_camera.dir[1], m_camera.dir[2] ), float3( 0, 0, 1 ) );
	float3 up				= normalized( float3( m_camera.up[0], m_camera.up[1], m_camera.up[2] ), float3( 0, 1, 0 ) );
	if ( xray::math::abs( up | direction ) > 0.999f )
		up					= xray::math::abs( direction.y ) < 0.9f ? float3( 0, 1, 0 ) : float3( 0, 0, 1 );
	m_view					= xray::math::create_camera_direction( position, direction, up );
	m_projection			= xray::math::create_perspective_projection( m_camera.fov * xray::math::pi / 180.f, aspect,
								m_camera.znear, m_camera.zfar );
	m_renderer.scene().set_view_matrix		( m_scene_view, m_view );
	m_renderer.scene().set_projection_matrix( m_scene_view, m_projection );

	m_renderer.draw_scene	( m_scene, m_scene_view, m_output_window, m_viewport );
	m_renderer.end_frame	( );
}

void world::apply_sun		( )
{
	if ( !m_scene )
		return;
	float3 const direction	= normalized( m_sun.off ? float3( -0.3f, -1.f, 0.4f ) : float3( m_sun.dir[0], m_sun.dir[1], m_sun.dir[2] ), float3( 0, -1, 0 ) );
	float3 const color		= m_sun.off ? float3( 1.f, 1.f, 1.f ) : float3( m_sun.color[0], m_sun.color[1], m_sun.color[2] );
	float const intensity	= xray::math::max( xray::math::max( color.x, color.y ), xray::math::max( color.z, 1e-3f ) );
	float3 const right		= normalized( float3( 0, 1, 0 ) ^ direction, float3( 1, 0, 0 ) );

	xray::render::light_props props;
	xray::memory::zero		( &props, sizeof(props) );
	props.transform.i		= float4( right, 0.f );
	props.transform.j		= float4( direction ^ right, 0.f );
	props.transform.k		= float4( direction, 0.f );
	props.transform.c		= float4( 0.f, 500.f, 0.f, 1.f );
	props.type				= xray::render::light_type_parallel;
	props.color				= xray::math::color( u32( 255.f * color.x / intensity ), u32( 255.f * color.y / intensity ),
								u32( 255.f * color.z / intensity ), 255u ).m_value;
	props.intensity			= intensity;
	props.range				= 10000.f;
	props.attenuation_power	= 2.f;
	props.diffuse_influence_factor	= 1.f;
	props.specular_influence_factor	= 1.f;
	props.lighting_model	= 1;
	props.sun_shadow_map_size	= 2048;
	props.num_sun_cascades	= 4;
	props.local_light_z_bias	= 0.0001f;
	props.does_cast_shadows	= true;
	for ( u32 i = 0; i < 6; ++i )
		props.shadow_distribution_sides[i] = true;

	m_sun_dirty				= false;
	if ( m_sun_added )
		m_renderer.scene().update_light	( m_scene, sun_light_id, props );
	else
		m_renderer.scene().add_light	( m_scene, sun_light_id, props );
	m_sun_added				= true;
}

// ---------------------------------------------------------------------------------------------------------------
// objects

world::object* world::find_object	( unsigned oid )
{
	for ( u32 i = 0; i < max_objects; ++i )
		if ( m_objects[i].used && m_objects[i].oid == oid )
			return			&m_objects[i];
	return					0;
}

void world::detach			( object& o )
{
	if ( o.in_scene && m_scene )
		m_renderer.scene().remove_model	( m_scene, o.model );
	o.in_scene				= false;
	o.pending_add			= false;
	o.model					= 0;
	o.loading				= false;
	o.used					= false;
	++o.revision;
}

bool world::object_put		( unsigned oid, float const* xform, char const* package_dir, char const* package )
{
	object* o				= find_object( oid );
	if ( o )
		detach				( *o );
	else {
		for ( u32 i = 0; i < max_objects && !o; ++i )
			if ( !m_objects[i].used )
				o			= &m_objects[i];
		if ( !o )
			return			false;
	}
	unsigned const slot		= unsigned( o - m_objects );
	o->used					= true;
	o->oid					= oid;
	o->transform			= to_float4x4( xform );
	o->loading				= true;
	o->in_scene				= false;
	o->pending_add			= false;
	++o->revision;
	strings::copy			( o->package, package );

	// mount what the package has; the model is queried when all mounts are done
	pcstr const kinds[]		= { "models", "materials", "textures" };
	u32 mounts				= 0;
	for ( u32 i = 0; i < 3; ++i ) {
		fixed_string<512> physical;
		physical.assignf	( "%s\\%s", package_dir, kinds[i] );
		if ( !xrb_is_directory( physical.c_str() ) )
			continue;
		++mounts;
	}
	o->pending_mounts		= mounts;
	if ( !mounts )
		return				false;
	for ( u32 i = 0; i < 3; ++i ) {
		fixed_string<512> physical;
		physical.assignf	( "%s\\%s", package_dir, kinds[i] );
		if ( !xrb_is_directory( physical.c_str() ) )
			continue;
		xray::fs_new::virtual_path_string virtual_path;
		virtual_path.assignf	( "resources/%s/xrb/%s", kinds[i], package );
		xray::resources::query_mount_physical	(
			virtual_path,
			xray::fs_new::native_path_string::convert( physical.c_str() ),
			package,
			xray::fs_new::watcher_enabled_false,
			boost::bind( &world::on_mounted, this, _1, slot, o->revision ),
			xrb::g_allocator,
			xray::resources::recursive_true
		);
	}
	return					true;
}

void world::on_mounted		( xray::resources::mount_ptr result, unsigned slot, unsigned revision )
{
	if ( result ) {
		if ( m_mount_count < max_mounts )
			m_mounts[m_mount_count++] = result;		// packages stay mounted: later objects share textures and materials
	}
	else
		LOG_ERROR			( "xrb: mount failed for object slot %d", int(slot) );

	object& o				= m_objects[slot];
	if ( !o.used || o.revision != revision )
		return;
	if ( o.pending_mounts && --o.pending_mounts == 0 )
		query_model			( slot );
}

void world::query_model		( unsigned slot )
{
	object& o				= m_objects[slot];
	fixed_string<256> path;
	path.assignf			( "resources/models/xrb/%s/o.model/render", o.package );
	xray::resources::query_resource	(
		path.c_str(),
		xray::resources::static_render_model_instance_class,
		boost::bind( &world::on_model_loaded, this, _1, slot, o.revision ),
		xrb::g_allocator,
		0,
		0,
		::assert_on_fail_false
	);
}

void world::on_model_loaded	( xray::resources::queries_result& data, unsigned slot, unsigned revision )
{
	object& o				= m_objects[slot];
	if ( !o.used || o.revision != revision )
		return;
	o.loading				= false;
	if ( !data.is_successful() ) {
		LOG_ERROR			( "xrb: cannot load model of object %d (package %s)", int(o.oid), o.package );
		return;
	}
	o.model					= static_cast_resource_ptr< xray::render::render_model_instance_ptr >( data[0].get_unmanaged_resource() );
	o.pending_add			= true;		// added in tick
}

void world::object_xform	( unsigned oid, float const* xform )
{
	object* const o			= find_object( oid );
	if ( !o )
		return;
	o->transform			= to_float4x4( xform );
	if ( o->in_scene )
		m_renderer.scene().update_model	( m_scene, o->model, o->transform );
}

void world::object_remove	( unsigned oid )
{
	object* const o			= find_object( oid );
	if ( o )
		detach				( *o );
}

void world::scene_clear		( )
{
	for ( u32 i = 0; i < max_objects; ++i )
		if ( m_objects[i].used )
			detach			( m_objects[i] );
	for ( u32 i = 0; i < max_lights; ++i )
		if ( m_lights[i].used ) {
			m_lights[i].used	= false;
			m_lights[i].dirty	= true;
		}
}

void world::light_put		( unsigned lid, xrb_light const& props )
{
	light* free_slot		= 0;
	for ( u32 i = 0; i < max_lights; ++i ) {
		light& l			= m_lights[i];
		if ( l.used && l.lid == lid ) {
			l.props			= props;
			l.dirty			= true;
			return;
		}
		if ( !free_slot && !l.used && !l.added && !l.dirty )
			free_slot		= &l;
	}
	if ( !free_slot ) {
		LOG_WARNING			( "xrb: too many lights, %d is dropped", lid );
		return;
	}
	free_slot->props		= props;
	free_slot->lid			= lid;
	free_slot->used			= true;
	free_slot->dirty		= true;
}

void world::light_remove	( unsigned lid )
{
	for ( u32 i = 0; i < max_lights; ++i )
		if ( m_lights[i].used && m_lights[i].lid == lid ) {
			m_lights[i].used	= false;
			m_lights[i].dirty	= true;
		}
}

void world::remove_lights	( )
{
	for ( u32 i = 0; i < max_lights; ++i ) {
		light& l			= m_lights[i];
		if ( l.added && m_scene )
			m_renderer.scene().remove_light	( m_scene, first_light_id + i );
		l.used				= false;
		l.added				= false;
		l.dirty				= false;
	}
}

void world::apply_lights	( )
{
	if ( !m_scene )
		return;
	for ( u32 i = 0; i < max_lights; ++i ) {
		light& l			= m_lights[i];
		if ( !l.dirty )
			continue;
		l.dirty				= false;
		u32 const id		= first_light_id + i;
		if ( !l.used ) {
			if ( l.added )
				m_renderer.scene().remove_light	( m_scene, id );
			l.added			= false;
			continue;
		}

		xrb_light const& p	= l.props;
		float3 const color( p.color[0], p.color[1], p.color[2] );
		float const intensity	= xray::math::max( xray::math::max( color.x, color.y ), xray::math::max( color.z, 1e-3f ) );
		// spot lights shine along the local -y axis of the transform (lights_db.cpp, fill_light)
		float3 const axis	= -normalized( float3( p.dir[0], p.dir[1], p.dir[2] ), float3( 0, -1, 0 ) );
		float3 const side	= normalized( xray::math::abs( axis.x ) < 0.9f ? float3( 1, 0, 0 ) ^ axis : float3( 0, 0, 1 ) ^ axis,
								float3( 0, 0, 1 ) );

		xray::render::light_props props;
		xray::memory::zero	( &props, sizeof(props) );
		props.transform.i	= float4( side ^ axis, 0.f );
		props.transform.j	= float4( axis, 0.f );
		props.transform.k	= float4( side, 0.f );
		props.transform.c	= float4( p.pos[0], p.pos[1], p.pos[2], 1.f );
		props.type			= p.spot ? xray::render::light_type_spot : xray::render::light_type_point;
		props.color			= xray::math::color( u32( 255.f * color.x / intensity ), u32( 255.f * color.y / intensity ),
								u32( 255.f * color.z / intensity ), 255u ).m_value;
		props.intensity		= intensity;
		props.range			= xray::math::max( p.range, 0.01f );
		props.attenuation_power	= 2.f;
		props.spot_penumbra_angle	= p.cone;
		props.spot_umbra_angle	= p.cone * 0.5f;
		props.spot_falloff	= 2.f;
		props.diffuse_influence_factor	= 1.f;
		props.specular_influence_factor	= 1.f;
		props.lighting_model	= 1;
		props.shadow_map_size	= 512;
		props.local_light_z_bias	= 0.0001f;
		props.does_cast_shadows	= p.shadow;
		for ( u32 k = 0; k < 6; ++k )
			props.shadow_distribution_sides[k] = true;

		if ( l.added )
			m_renderer.scene().update_light	( m_scene, id, props );
		else
			m_renderer.scene().add_light	( m_scene, id, props );
		l.added				= true;
	}
}

unsigned world::objects		( )
{
	unsigned result			= 0;
	for ( u32 i = 0; i < max_objects; ++i )
		if ( m_objects[i].used )
			++result;
	return					result;
}

unsigned world::objects_loading	( )
{
	unsigned result			= 0;
	for ( u32 i = 0; i < max_objects; ++i )
		if ( m_objects[i].used && ( m_objects[i].loading || m_objects[i].pending_add ) )	// added on the next tick
			++result;
	return					result;
}

// ---------------------------------------------------------------------------------------------------------------
// xrb_engine_side

bool world::scene_ready		( )
{
	return					m_scene && m_output_window;
}

unsigned world::frame_id	( )
{
	return					m_frame_id;
}

void world::set_camera		( xrb_camera const& camera )
{
	m_camera				= camera;
}

void world::set_frame_size	( unsigned w, unsigned h )
{
	// the renderer follows the window client size by itself (renderer::render -> res_render_output::resize)
	m_wanted_w				= w;
	m_wanted_h				= h;
	m_output_w				= w;
	m_output_h				= h;
}

void world::set_sun			( xrb_sun const& sun )
{
	m_sun					= sun;
	m_sun_dirty				= true;
}

void world::quit			( )
{
	m_quit					= true;
}

void world::log				( char const* text )
{
	LOG_INFO				( "%s", text );
}

// ---------------------------------------------------------------------------------------------------------------
// engine_user::world: the engine calls these for the game; the bridge has nothing to load

void world::enable			( bool value )						{ XRAY_UNREFERENCED_PARAMETER( value ); }
void world::clear_resources	( )									{ }
void world::load			( pcstr name, pcstr path )			{ XRAY_UNREFERENCED_PARAMETERS( name, path ); }
void world::unload			( pcstr name, bool value )			{ XRAY_UNREFERENCED_PARAMETERS( name, value ); }
void world::on_application_activate		( )						{ }
void world::on_application_deactivate	( )						{ }

xray::ui::world& world::ui_world	( )
{
	FATAL					( "xrb: the bridge has no ui world" );
	return					*(xray::ui::world*)0;
}

xray::input::world& world::input_world	( )
{
	FATAL					( "xrb: the bridge has no input world" );
	return					*(xray::input::world*)0;
}
