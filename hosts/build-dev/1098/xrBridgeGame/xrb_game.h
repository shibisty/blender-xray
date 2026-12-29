// «Игра» билда 1098 для моста: уровень без игровой логики и пустой HUD.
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
					CXrbViewer		()						{ cfModel = new CForm(this); }
};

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
	virtual void	OnEvent			(EVENT, DWORD, DWORD)			{}
};

extern CXrbLevel*	g_xrb_level;
