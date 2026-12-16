// Мост XRB: команды из Blender -> движок, кадр -> разделяемая память.
#pragma once

#include "../Render.h"		// ref_light

class CXrbObject;

class CXrbBridge : public pureFrame, public pureRender
{
public:
						CXrbBridge			();
	virtual				~CXrbBridge			();

	virtual void _BCL	OnFrame				();		// REG_PRIORITY_HIGH+2: раньше «игры» и уровня (ЗП: __stdcall)
	virtual void		OnRender			();		// REG_PRIORITY_LOW: после рендера уровня

	void				on_level_loaded		();
	void				on_level_unload		();		// объекты удаляются до уровня

	bool				level_ready			() const;

private:
	xrb_server			m_srv;
	xrb_frame_shm		m_shm;
	bool				m_show_window;
	bool				m_quit;
	u32					m_dropped_parallel = 0;
	bool				m_dropped_logged = false;
	void				drop_stale_parallel();

	// камера (пространство X-Ray)
	bool				m_cam_set;
	Fvector				m_cam_pos, m_cam_dir, m_cam_up;
	float				m_cam_fov, m_cam_near, m_cam_far;

	// окружение
	bool				m_env_time_set;
	float				m_env_time_sec, m_env_time_factor;
	// солнце из Blender (поверх погоды): направление света (куда светит, Y вниз < 0) и цвет
	bool				m_sun_set = false;
	Fvector				m_sun_dir, m_sun_color;
public:
	void				env_override		();
private:
	shared_str			m_env_weather;

	// запрос кадра
	struct frame_req
	{
		bool			active;
		int				id;
		u32				w, h;
		u32				target_frame;
		bool			gamma;
		bool			linear;
		u32				t_start;
	}					m_frame;

	// снимок кадра штатным путём рендера (Render->ScreenshotAsyncBegin/End): HW у ЧН внутри рендер-DLL
	bool				m_ss_pending;		// Begin вызван, ждём кадр, в котором DoAsyncScreenshot скопирует буфер
	bool				m_ss_hook;			// R4: снимок берёт перехват Present, а не ScreenshotAsyncEnd
	u32					m_ss_frame;			// Device.dwFrame на момент Begin
	u32					m_pad_w;			// R3: ширина буфера, кратная 64 (ScreenshotAsyncEnd не учитывает RowPitch)
	CMemoryWriter		m_ss;

	// объекты
	typedef xr_map<u32, CXrbObject*>	objects_t;
	objects_t			m_objects;
	typedef xr_map<u32, ref_light>		lights_t;
	lights_t			m_lights;
	u32					m_rev;
	u32					m_loads = 0;		// загрузок уровня (status.loads): аддон ждёт перезагрузку той же подставки

	void				dispatch			(xrb_server::message* m);
	void				reply				(xrb_json_writer& w);
	void				reply_error			(int id, LPCSTR text);
	void				apply_camera		();
	void				apply_env			();
	void				frame_resize		(u32 w, u32 h);
	void				frame_capture		();
	bool				grab				(xrb_json_writer& w);
	void				objects_clear		();
};

extern CXrbBridge*	g_xrb;
