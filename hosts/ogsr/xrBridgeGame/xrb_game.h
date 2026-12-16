// Классы, которые движок создаёт через фабрику моста (OGSR: xrFactory_Create вместо xrGame.lib):
// CLSID_GAME_PERSISTANT -> CXrbPersistent, CLSID_GAME_LEVEL -> CXrbLevel, CLSID_HUDMANAGER -> CXrbHUD.
#pragma once

#include "xr_3da/IGame_Persistent.h"
#include "xr_3da/IGame_Level.h"
#include "xr_3da/CustomHUD.h"
#include "xrCDB/ISpatial.h"
#include "xr_3da/IRenderable.h"
#include "Include/xrRender/UIRender.h"	// UIRender->CreateUIGeom
#include "xr_3da/ILoadingScreen.h"
#include "xr_3da/x_ray.h"			// pApp->SetLoadingScreen

// --- экран загрузки: движок OGSR обращается к нему без проверки (Level_Set, load_draw_internal, LoadTitle);
// у игры это UILoadingScreen (xrGame/ui), ставится в CGamePersistent::PreStart. Окно скрыто — пустой
class CXrbLoadingScreen : public ILoadingScreen
{
public:
	virtual void		Initialize			()						{}
	virtual void		Show				(bool status)			{}
	virtual bool		IsShown				()						{ return false; }
	virtual void		Update				(int stagesCompleted, int stagesTotal)	{}
	virtual void		ForceFinish			()						{}
	virtual void		SetLevelLogo		(const char* name)		{}
	virtual void		SetLevelText		(const char* name)		{}
	virtual void		SetStageTitle		(const char* title)		{}
	virtual void		SetStageTip			()						{}
};

// --- «игра»: окружение (погода, время) из базового класса, без префетча объектов игры, без паузы
class CXrbPersistent : public IGame_Persistent
{
public:
						CXrbPersistent		();
	virtual				~CXrbPersistent		();
	virtual void		OnGameStart			()			{}		// базовый делает ObjectPool.prefetch — объектов игры у нас нет
	// консоль и экран загрузки рисуют через UIRender, его геометрию создаёт игра (init_game_globals ->
	// CreateUIGeom в CGamePersistent::OnAppStart). Без неё — AV в dxUIRender::StartPrimitive.
	virtual void		OnAppStart			()			{ UIRender->CreateUIGeom(); IGame_Persistent::OnAppStart(); }
	virtual void		OnAppEnd			()			{ IGame_Persistent::OnAppEnd(); UIRender->DestroyUIGeom(); }
	virtual void		PreStart			(LPCSTR op)	{ pApp->SetLoadingScreen(xr_new<CXrbLoadingScreen>()); IGame_Persistent::PreStart(op); }
	virtual void		LoadTitle			(const char* title_name)	{}	// экран загрузки — у нас не нужен
	virtual void		SetTip				()			{}
	virtual void _BCL	OnFrame				();		// погода смешивается здесь; после неё — солнце из Blender
	// чистые виртуальные базового класса (у игры — через GMLib/статистику xrGame)
	virtual void		RegisterModel		(IRenderVisual* V)	{}			// игра: материалы костей — для физики
	virtual float		MtlTransparent		(u32 mtl_idx)		{ return 0.f; }	// окклюзия бликов: без gamemtl — непрозрачно
	virtual void		Statistics			(CGameFont* F)		{}
};

// --- уровень: геометрия, CForm, секторы и свет уровня грузит базовый IGame_Level::Load
class CXrbLevel : public IGame_Level
{
	shared_str			m_name;
public:
						CXrbLevel			();
	virtual				~CXrbLevel			();

	virtual shared_str	name				() const	{ return m_name; }
	virtual BOOL		net_Start			(LPCSTR op_server, LPCSTR op_client);
	virtual void		net_Load			(LPCSTR name)		{}
	virtual void		net_Save			(LPCSTR name)		{}
	virtual void		net_Update			()					{}
	virtual void		Load_GameSpecific_CFORM	(CDB::TRI* T, const size_t count)	{}
	virtual void		OnDestroyObject		(u16 id)			{}
	virtual void		GetGameTimeForShaders(u32& hours, u32& minutes, u32& seconds, u32& milliseconds)	{ hours = minutes = seconds = milliseconds = 0; }
	virtual bool		is_removing_objects	() const			{ return false; }
	virtual void		script_gc			() const			{}
	virtual void _BCL	OnFrame				();
	virtual void _BCL	OnRender			();		// OGSR: базовый пуст, мир рисует уровень
	virtual void		OnEvent				(EVENT E, u64 P1, u64 P2)	{}
};

// --- HUD: рендеры зовут pHUD->Render_First/Render_Last — пусто
class CXrbHUD : public CCustomHUD
{
public:
	virtual CUI*		GetUI				()	{ return nullptr; }
	virtual void		OnDisconnected		()	{}
	virtual void		OnConnected			()	{}
	virtual void		RenderActiveItemUI	()	{}
	virtual bool		RenderActiveItemUIQuery()	{ return false; }
	virtual void		net_Relcase			(CObject* object)	{}
	virtual void		OnScreenResolutionChanged()	{}		// ветка ТЧ: pureScreenResolutionChanged (у игры — пересоздание UI)
	virtual void		OnUIReset			()	{}		// ветка ЗП: pureUIReset (CUIResetNotifier), у игры — пересоздание UI
};

// --- объект сцены из Blender: визуал (OGF из памяти) + матрица, зарегистрирован в g_SpatialSpace
class CXrbObject : public ISpatial, public IRenderable
{
public:
	u32					oid;

						CXrbObject			(u32 _oid);
	virtual				~CXrbObject			();
	bool				create				(LPCSTR unique_name, const u8* data, u32 size);
	void				set_xform			(const Fmatrix& M);

	virtual void		renderable_Render	(u32 context_id, IRenderable* root);
	virtual BOOL		renderable_ShadowGenerate	()	{ return TRUE; }
	virtual BOOL		renderable_ShadowReceive	()	{ return TRUE; }
	virtual IRenderable*	dcast_Renderable	()	{ return this; }
	virtual void		spatial_move		();
private:
	void				update_sphere		();
	bool				m_registered;
};
