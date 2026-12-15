// XRB host for X-Ray 2.0: the engine user world that replaces the game.
#ifndef XRB_WORLD_H_INCLUDED
#define XRB_WORLD_H_INCLUDED

#include <xray/engine/engine_user.h>
#include <xray/render/engine/base_classes.h>
#include <xray/render/facade/game_renderer.h>
#include <xray/resources_fs.h>
#include <xray/render/facade/model.h>
#include "xrb_plain.h"

namespace xray {
namespace render {
	class world;
	class render_model_instance;
	typedef	resources::resource_ptr< render_model_instance, resources::unmanaged_intrusive_base >	render_model_instance_ptr;
} // namespace render
} // namespace xray

struct xrb_plain;

namespace xrb {

class world : public xray::engine_user::world, public xrb_engine_side, private boost::noncopyable {
public:
							world				( xray::engine_user::engine& engine, xray::render::world& render_world );
	virtual					~world				( );

	// engine_user::world
	virtual	void			enable				( bool value );
	virtual	void			tick				( u32 current_frame_id );
	virtual	void			clear_resources		( );
	virtual	void 			load				( pcstr project_resource_name, pcstr project_resource_path );
	virtual	void 			unload				( pcstr, bool );
	virtual	void 			on_application_activate		( );
	virtual	void 			on_application_deactivate	( );
	virtual xray::ui::world&	ui_world		( );
	virtual xray::input::world&	input_world		( );

	// xrb_engine_side
	virtual bool			scene_ready			( );
	virtual unsigned		frame_id			( );
	virtual void			set_camera			( xrb_camera const& camera );
	virtual void			set_frame_size		( unsigned w, unsigned h );
	virtual void			set_sun				( xrb_sun const& sun );
	virtual void			light_put			( unsigned lid, xrb_light const& light );
	virtual void			light_remove		( unsigned lid );
	virtual bool			object_put			( unsigned oid, float const* xform, char const* package_dir, char const* package );
	virtual void			object_xform		( unsigned oid, float const* xform );
	virtual void			object_remove		( unsigned oid );
	virtual void			scene_clear			( );
	virtual unsigned		objects				( );
	virtual unsigned		objects_loading		( );
	virtual void			quit				( );
	virtual void			log					( char const* text );

private:
	enum { max_objects = 4096, max_mounts = 3 * 4096, max_lights = 256 };

	struct light {
		xrb_light		props;
		unsigned		lid;
		bool			used;		// wanted in the scene
		bool			added;		// in the render scene
		bool			dirty;
	};
	void					apply_lights		( );
	void					remove_lights		( );

	struct object {
		xray::render::render_model_instance_ptr	model;
		xray::math::float4x4	transform;
		unsigned			oid;
		unsigned			revision;		// object.put count: late loads of replaced versions are dropped
		unsigned			pending_mounts;
		bool				used;
		bool				in_scene;
		bool				loading;
		bool				pending_add;
		char				package[16];
	}; // struct object

	object*					find_object			( unsigned oid );
	void					query_scene			( );
	void					on_scene_created	( xray::resources::queries_result& data );
	void					on_mounted			( xray::resources::mount_ptr result, unsigned slot, unsigned revision );
	void					query_model			( unsigned slot );
	void					on_model_loaded		( xray::resources::queries_result& data, unsigned slot, unsigned revision );
	void					detach				( object& o );
	void					apply_sun			( );

private:
	xray::engine_user::engine&			m_engine;
	xray::render::world&				m_render_world;
	xray::render::game::renderer&		m_renderer;
	xray::render::scene_ptr				m_scene;
	xray::render::scene_view_ptr		m_scene_view;
	xray::render::render_output_window_ptr	m_output_window;
	xray::render::viewport_type			m_viewport;
	xray::math::float4x4				m_view;
	xray::math::float4x4				m_projection;
	xrb_camera							m_camera;
	xrb_sun								m_sun;
	xrb_plain*							m_plain;
	object								m_objects[max_objects];
	xray::resources::mount_ptr			m_mounts[max_mounts];
	u32									m_mount_count;
	u32									m_frame_id;
	u32									m_output_w;
	u32									m_output_h;
	u32									m_wanted_w;
	u32									m_wanted_h;
	u32									m_object_revision;
	bool								m_sun_added;
	bool								m_sun_dirty;
	bool								m_quit;
	bool								m_exit_pending;
	light       m_lights[max_lights];
}; // class world

} // namespace xrb

#endif // #ifndef XRB_WORLD_H_INCLUDED
