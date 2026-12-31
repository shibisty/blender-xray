// Мост XRB билдов разработки (DirectX 8, с 2003 года 9): команды из Blender -> движок, кадр -> разделяемая память.
#pragma once
#include "xrb_engine.h"
#include <map>

class CXrbLit;

struct xrb_part			// одна поверхность объекта: родной Fvisual движка
{
	Fvisual*		V;
	float			radius;		// без масштаба объекта
#if XRB_DATE >= 20030915
	std::vector<BYTE>	lit;	// вершины с запечённым светом до матрицы объекта: шейдеры статики ждут мировые координаты
#endif
};

struct xrb_object
{
	Fmatrix					xform;
	std::vector<xrb_part>	parts;
	bool					lit;				// свет запечён (xrb_lc): уровень освещённости модели не нужен
#if XRB_DATE >= 20020813
	CXrbLit*				lamps;				// свои лампы: только если их в сцене больше восьми
	xrb_object() : lit(false), lamps(0) {}
#else
	xrb_object() : lit(false) {}
#endif
};

struct xrb_light { xrLIGHT L; int handle; };

class CXrbBridge : public pureFrame
{
public:
						CXrbBridge		();
	virtual void		OnFrame			();

	void				env_override	(CEnvironment& E, bool stage);
	void				add_scene		();
	bool				post_begin		();
	void				post_end		();

	bool				m_show;
private:
	xrb_server			m_srv;
	xrb_frame_shm		m_shm;
	bool				m_started, m_quit;
	int					m_loads;

	Fvector				m_cam_pos, m_cam_dir, m_cam_up;
	float				m_cam_fov, m_cam_near, m_cam_far;
	int					m_ambient;			// уровень освещённости моделей 0..255 (CRender::iLightLevel)

	struct { bool active, drawn, gamma, linear; int id; DWORD w, h, target, t0; }	m_frame;

	xrb_surface	*m_rt, *m_ds, *m_sys;
	xrb_surface	*m_base_rt = 0, *m_base_ds = 0;		// цель движка, пока вместо неё стоит наша
	DWORD				m_rt_w, m_rt_h;
	bool				m_post_ready;		// CRenderTarget движка создан под текущую цель моста

	typedef std::map<DWORD, xrb_object*>	objects_t;
	typedef std::map<DWORD, xrb_light>		lights_t;
	objects_t			m_objects;
	lights_t			m_lights;
	bool				m_sun;
	Fvector				m_sun_dir, m_sun_color;
	int					m_sun_handle;
	int					m_light_count;

	void				dispatch		(xrb_server::message* m);
	void				reply			(xrb_json_writer& w)	{ m_srv.send_line(w.line()); }
	void				reply_ok		(int id);
	void				reply_error		(int id, LPCSTR text);
	bool				load_level		(LPCSTR name);
	void				unload_level	();
	void				apply_camera	();
	bool				set_target		(DWORD w, DWORD h);
	void				post_free		();
	void				post_make		();
	void				grab			(xrb_json_writer& w);

	bool				put_mesh		(xrb_object* O, const BYTE* data, DWORD size, char* err);
	void				put_xform		(xrb_object* O, const Fmatrix& M);
	void				destroy			(xrb_object* O);
	void				clear			();
	void				lights_rebuild	();
};

extern CXrbBridge*		g_xrb;
void					xrb_attach		();
