// «Игра» билда для моста: уровень без игровой логики и пустой HUD.
#pragma once
#include "xrb_engine.h"

// с декабря 2002 (1254) движок пишет u32 = unsigned int: чистые функции с DWORD его не переопределяют
#if XRB_DATE >= 20021206
typedef u32		xrb_dword;
#else
typedef DWORD	xrb_dword;
#endif

#if XRB_DATE >= 20030708
typedef u64		xrb_event_arg;
typedef IGame_Level	xrb_level_base;
#else
typedef xrb_dword	xrb_event_arg;
typedef CCreator	xrb_level_base;
#endif

#if XRB_DATE >= 20030225
#define XRB_FORM_BOX	bv_box
#else
#define XRB_FORM_BOX	s_box
#endif

#define XRB_STAGE	"xrb_scene"			// пустой уровень-подставка для сцены Blender

class CXrbHUD : public CCustomHUD
{
public:
	virtual void	RenderModel		(FBasicVisual*, Fmatrix&, int)	{}
	virtual void	UIActivate		()								{}
	virtual void	UIDeactivate	()								{}
	virtual BOOL	IsUIActive		()								{ return FALSE; }
	virtual CUI*	GetUI			()								{ return 0; }
};

// «Игрок» без тела в точке камеры: блик солнца (CLensFlare::OnMove) на время луча отключает форму столкновений
// текущей сущности и без неё падает.
#if XRB_DATE >= 20030708			// бит «участвует в столкновениях» теперь у самого объекта: форма ему не нужна
class CXrbViewer : public CObject {};
#else
class CXrbViewer : public CObject
{
	class CForm : public CCFModel
	{
	public:
						CForm		(CObject* O) : CCFModel(O)							{ XRB_FORM_BOX.set(0, 0, 0, 0, 0, 0); dwQueryID = 0; }
		virtual BOOL	_clRayTest	(RayQuery&)											{ return FALSE; }
		virtual BOOL	_svRayTest	(RayQuery&)											{ return FALSE; }
		virtual void	_BoxQuery	(const Fbox&, const Fmatrix&, xrb_dword)				{}
	};
public:
					CXrbViewer		()						{ cfModel = XRB_NEW(CForm)(this); light_none(); }
#if XRB_DATE >= 20021025			// чистые виртуальные: появление в сети — дело игры
	virtual BOOL	net_Spawn		(LPVOID)				{ return FALSE; }
	virtual void	net_Destroy		()						{}
#endif
#if XRB_DATE >= 20020813			// ~CObject удаляет pLights, а создаёт его только загрузка модели
#if XRB_DATE >= 20030408			// лампы модели — данные рендера у объекта (ROS): CLightTrack живёт в его DLL
	void			light_none		()						{ pROS = 0; }
#else
	void			light_none		()						{ pLights = 0; }
#endif
#else
	void			light_none		()						{}
#endif
};
#endif

#if XRB_DATE >= 20020813
// С августа 2002 рендер берёт лампы и окружающий свет у объекта, которому принадлежит модель: у моделей моста это он.
#if XRB_DATE >= 20030708			// лампы — у IRenderable, полный CObject для этого больше не нужен
class CXrbLit : public IRenderable
{
	CLightTrack*	pLights;
	float			m_ambient;
#if XRB_DATE >= 20031028			// лампа трека — ссылка на объект рендера: параметры своих мост хранит сам
	std::vector<xrLIGHT>	m_lamps;
#endif
public:
#if XRB_DATE >= 20051025			// с билда 2307 трек ламп создаётся по первому запросу
					CXrbLit			()						{ pLights = (CLightTrack*)renderable_ROS(); reset(0); }
#else
					CXrbLit			()						{ pLights = (CLightTrack*)renderable.ROS; reset(0); }
#endif
	virtual void	renderable_Render ()					{}
#if XRB_DATE >= 20031006
	// Лампы моделям рендер больше не ставит, их свет — в карте проектора теней, а в ней только объекты игры.
	// Но перед выводом каждой модели он спрашивает, принимает ли объект тень: здесь мост и ставит лампы сам
	virtual BOOL	renderable_ShadowReceive ()
	{
		D3DMATERIAL9 M; ZeroMemory(&M, sizeof(M));
		M.Diffuse.r = M.Diffuse.g = M.Diffuse.b = M.Diffuse.a = 1.f; M.Ambient = M.Diffuse;
		CHK_DX(HW.pDevice->SetMaterial(&M));
		int a = int(m_ambient) / 2;
		CHK_DX(HW.pDevice->SetRenderState(D3DRS_AMBIENT, D3DCOLOR_XRGB(a, a, a)));
		for (int k = 0; k < 8; ++k)
		{
#if XRB_DATE >= 20031028
			BOOL on = k < int(m_lamps.size());
			if (on) CHK_DX(HW.pDevice->SetLight(k, (D3DLIGHT9*)&m_lamps[k]));
#else
			BOOL on = k < int(pLights->lights.size());
			if (on) CHK_DX(HW.pDevice->SetLight(k, (D3DLIGHT9*)&pLights->lights[k].L));
#endif
			CHK_DX(HW.pDevice->LightEnable(k, on));
		}
		return FALSE;
	}
	void			ask				()						{ pLights->Shadowed_dwFrame = Device.dwFrame; }
#endif
#else
class CXrbLit : public CObject
{
#if XRB_DATE >= 20030408
	CLightTrack*	pLights;
#endif
public:
					CXrbLit			()
	{
#if XRB_DATE < 20030225
		// списки устройства — массивы постоянной длины без проверки, а таких объектов бывает по одному на модель
		Device.seqDevCreate.Remove(this); Device.seqDevDestroy.Remove(this);
#endif
		pLights = XRB_NEW(CLightTrack)(); reset(0);
#if XRB_DATE >= 20030408
		pROS = pLights;
#endif
	}
#endif
	void			reset			(float ambient)
	{
#if XRB_DATE >= 20031028
		m_lamps.clear();
#endif
#if XRB_DATE >= 20030708
		m_ambient = ambient;
#endif
#if XRB_DATE < 20041216
		pLights->ambient = ambient;
#endif
		pLights->lights.clear(); pLights->dwFrame = 0; pLights->Shadowed_dwFrame = DWORD(-1); pLights->Shadowed_Slot = 0;
	}
	void			add				(const xrLIGHT& L)
	{
#if XRB_DATE >= 20031028
		m_lamps.push_back(L); m_lamps.back().diffuse.mul_rgb(.5f);
#else
		CLightTrack::Light D; D.L = L; D.L.diffuse.mul_rgb(.5f); D.energy = 1.f;	// как CLightDB_Static::Track: блендер умножает на 2
		pLights->lights.push_back(D);
#endif
	}
#if XRB_DATE < 20030708
#if XRB_DATE >= 20021025			// чистые виртуальные: появление в сети — дело игры
	virtual BOOL	net_Spawn		(LPVOID)				{ return FALSE; }
	virtual void	net_Destroy		()						{}
#endif
	virtual void	OnDeviceCreate	()						{}
	virtual void	OnDeviceDestroy	()						{}
#endif
};
#endif

#if XRB_DATE >= 20030708
// Пул объектов игры, общий для всех уровней: загружать в него нечего
class CXrbPersistent : public IGame_Persistant
{
public:
#if XRB_DATE >= 20041216
	virtual void	OnAppStart		()						{}
	virtual void	OnAppEnd		()						{}
#else
	virtual void	OnAppCycleStart	()						{}
	virtual void	OnAppCycleEnd	()						{}
#endif
#if XRB_DATE >= 20031028			// погода идёт и без уровня, а молния ищет землю лучом по его столкновениям
	virtual void	OnFrame			()						{ if (g_pGameLevel) IGame_Persistent::OnFrame(); }
#endif
#if XRB_DATE >= 20031210
	virtual void	RegisterModel	(IRender_Visual*)		{}
#endif
#if XRB_DATE >= 20040809
	virtual void	Statistics		(CGameFont*)			{}
#endif
#if XRB_DATE >= 20041116			// прозрачность материала для бликов солнца
	virtual float	MtlTransparent	(u32)					{ return 1.f; }
#endif
};
#endif

// Загрузка — как CCreator::Load, но без объектов игры, AI и звуков. Подставка собирается в памяти: загрузчик
// рендера (CRender::level_Load) не принимает уровень без источника света, свечения и портала, поэтому в ней по
// одному такому элементу вне кадра.
class CXrbLevel : public xrb_level_base
{
	CFS_Memory		m_mem;
	bool			m_stage;
	char			m_name[128];
	CXrbViewer*		m_viewer;
#if XRB_DATE >= 20030225 && XRB_DATE < 20030915
	decltype(CEnvironment::Suns) m_suns;				// солнца уровня, чьё небо взято подставкой
#endif

	void			build_stage		();
#if XRB_DATE >= 20030708
	void			stage_cform		();
#endif
public:
					CXrbLevel		() : m_stage(false), m_viewer(0)	{ m_name[0] = 0; }
	virtual			~CXrbLevel		();

	void			load			(LPCSTR name);		// имя уже проверено (CXrbBridge::load_level)
	bool			stage			() const						{ return m_stage; }
	LPCSTR			level_name		() const						{ return m_name; }
#if XRB_DATE >= 20050204
	virtual shared_str name			() const						{ return m_name; }
#endif
#if XRB_DATE >= 20030915
	CEnvironment&	env				()								{ return g_pGamePersistent->Environment; }
#elif XRB_DATE >= 20030708
	CEnvironment&	env				()								{ return *Environment; }
#else
	CEnvironment&	env				()								{ return Environment; }
#endif

	virtual void	OnFrame			();
	virtual void	OnRender		();
#if XRB_DATE >= 20021206
	virtual BOOL	net_Start		(LPCSTR, LPCSTR)		{ return FALSE; }
#elif XRB_DATE >= 20021025
	virtual BOOL	net_Start		(LPCSTR, BOOL)			{ return FALSE; }
#endif
#if XRB_DATE >= 20021025
	virtual void	net_Load		(LPCSTR)				{}
	virtual void	net_Save		(LPCSTR)				{}
	virtual void	net_Stop		()						{}
#endif
#if XRB_DATE >= 20040415
	virtual void	net_Update		()						{}
#endif
#if XRB_DATE >= 20021229			// материалы столкновений — дело игры
	virtual void	Load_GameSpecific_CFORM	(CDB::TRI*, u32)	{}
#endif
	virtual void	OnEvent			(EVENT, xrb_event_arg, xrb_event_arg)			{}
};

inline DWORD xrb_fog(CEnvironment& E)		// цвет очистки кадра
{
#if XRB_DATE >= 20031028
	Fcolor C; C.set(E.CurrentEnv.fog_color.x, E.CurrentEnv.fog_color.y, E.CurrentEnv.fog_color.z, 0);
	return C.get();
#elif XRB_DATE >= 20030915
	Fcolor C; C.set(E.Current.fog_color.x, E.Current.fog_color.y, E.Current.fog_color.z, 0);
	return C.get();
#else
	return E.Current.Fog.get();
#endif
}

extern CXrbLevel*	g_xrb_level;
