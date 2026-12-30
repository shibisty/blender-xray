// «Игра» билда для моста: уровень без игровой логики и пустой HUD.
#pragma once
#include "xrb_engine.h"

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
class CXrbViewer : public CObject
{
	class CForm : public CCFModel
	{
	public:
						CForm		(CObject* O) : CCFModel(O)							{ s_box.set(0, 0, 0, 0, 0, 0); dwQueryID = 0; }
		virtual BOOL	_clRayTest	(RayQuery&)											{ return FALSE; }
		virtual BOOL	_svRayTest	(RayQuery&)											{ return FALSE; }
		virtual void	_BoxQuery	(const Fbox&, const Fmatrix&, DWORD)				{}
	};
public:
					CXrbViewer		()						{ cfModel = new CForm(this); light_none(); }
#if XRB_DATE >= 20021025			// чистые виртуальные: появление в сети — дело игры
	virtual BOOL	net_Spawn		(LPVOID)				{ return FALSE; }
	virtual void	net_Destroy		()						{}
#endif
#if XRB_DATE >= 20020813			// ~CObject удаляет pLights, а создаёт его только загрузка модели
	void			light_none		()						{ pLights = 0; }
#else
	void			light_none		()						{}
#endif
};

#if XRB_DATE >= 20020813
// С августа 2002 рендер берёт лампы и окружающий свет у объекта, которому принадлежит модель: у моделей моста это он.
class CXrbLit : public CObject
{
public:
					CXrbLit			()
	{
		// списки устройства — массивы постоянной длины без проверки, а таких объектов бывает по одному на модель
		Device.seqDevCreate.Remove(this); Device.seqDevDestroy.Remove(this);
		pLights = new CLightTrack; reset(0);
	}
	void			reset			(float ambient)			{ pLights->lights.clear(); pLights->ambient = ambient; pLights->dwFrame = 0; pLights->Shadowed_dwFrame = DWORD(-1); pLights->Shadowed_Slot = 0; }
	void			add				(const xrLIGHT& L)
	{
		CLightTrack::Light D; D.L = L; D.L.diffuse.mul_rgb(.5f); D.energy = 1.f;	// как CLightDB_Static::Track: блендер умножает на 2
		pLights->lights.push_back(D);
	}
#if XRB_DATE >= 20021025			// чистые виртуальные: появление в сети — дело игры
	virtual BOOL	net_Spawn		(LPVOID)				{ return FALSE; }
	virtual void	net_Destroy		()						{}
#endif
	virtual void	OnDeviceCreate	()						{}
	virtual void	OnDeviceDestroy	()						{}
};
#endif

// Загрузка — как CCreator::Load, но без объектов игры, AI и звуков. Подставка собирается в памяти: загрузчик
// рендера (CRender::level_Load) не принимает уровень без источника света, свечения и портала, поэтому в ней по
// одному такому элементу вне кадра.
class CXrbLevel : public CCreator
{
	CFS_Memory		m_mem;
	bool			m_stage;
	char			m_name[128];
	CXrbViewer*		m_viewer;

	void			build_stage		();
public:
					CXrbLevel		() : m_stage(false), m_viewer(0)	{ m_name[0] = 0; }
	virtual			~CXrbLevel		();

	void			load			(LPCSTR name);		// имя уже проверено (CXrbBridge::load_level)
	bool			stage			() const						{ return m_stage; }
	LPCSTR			name			() const						{ return m_name; }

	virtual void	OnFrame			();
	virtual void	OnRender		();
#if XRB_DATE >= 20021025
	virtual BOOL	net_Start		(LPCSTR, BOOL)			{ return FALSE; }
	virtual void	net_Load		(LPCSTR)				{}
	virtual void	net_Save		(LPCSTR)				{}
	virtual void	net_Stop		()						{}
#endif
	virtual void	OnEvent			(EVENT, DWORD, DWORD)			{}
};

extern CXrbLevel*	g_xrb_level;
