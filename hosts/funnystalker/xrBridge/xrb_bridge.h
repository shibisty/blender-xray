// Мост XRB (funnystalker, RendererNG): команды из Blender -> движок, кадр трассировки пути -> разделяемая память.
#pragma once

class CXrbBridge : public pureFrame
{
public:
						CXrbBridge			();
	virtual				~CXrbBridge			();

	void				OnFrame				() override;	// REG_PRIORITY_HIGH+2: раньше «игры» и уровня

	void				on_level_loaded		();
	bool				level_ready			() const;
	void				env_override		();

private:
	xrb_server			m_srv;
	xrb_frame_shm		m_shm;
	bool				m_show_window;
	bool				m_quit = false;

	// камера (пространство X-Ray)
	Fvector				m_cam_pos, m_cam_dir, m_cam_up;
	float				m_cam_fov = 67.5f, m_cam_near = 0.2f, m_cam_far = 300.f;

	// окружение
	bool				m_env_time_set = false;
	float				m_env_time_sec = 12.f * 3600.f, m_env_time_factor = 0.f;
	shared_str			m_env_weather;
	// солнце из Blender (поверх погоды): направление света (куда светит, Y вниз < 0) и цвет
	bool				m_sun_set = false;
	Fvector				m_sun_dir, m_sun_color;

	// мир библиотеки: файлы сцены пишет аддон, рендер сообщает о готовности файлом (lw_ready)
	string_path			m_world_ready_file;
	bool				m_world_open = false;
	bool				m_world_ready = false;
	bool				m_path_on = false;
	u32					m_path_from = 0;		// с какого кадра снова копить (см. path_restart)

	// запрос кадра
	struct frame_req
	{
		bool			active = false;
		bool			shot = false;			// true — снимок lw_shot (F12: все пути), false — кадр вьюпорта
		bool			shot_sent = false;
		int				id = -1;
		u32				w = 0, h = 0;
		u32				target_frame = 0;
		int				paths = 0;
		bool			linear = false;
		u32				t_start = 0;
		string_path		file = {};
	}					m_frame;
	u32					m_shots = 0;
	u32					m_loads = 0;		// загрузок уровня (status.loads): аддон ждёт перезагрузку той же подставки

	void				dispatch			(xrb_server::message* m);
	void				reply				(xrb_json_writer& w);
	void				reply_ok			(int id);
	void				reply_error			(int id, LPCSTR text);
	void				apply_camera		();
	void				apply_env			();
	void				frame_resize		(u32 w, u32 h);
	void				frame_step			();
	void				frame_done			();
	bool				grab				(LPCSTR file, xrb_json_writer& w);
	void				world_open			(LPCSTR dir, LPCSTR name);
	void				world_close			();
	void				set_path			(bool on);
	void				path_restart			();
};

extern CXrbBridge*	g_xrb;
