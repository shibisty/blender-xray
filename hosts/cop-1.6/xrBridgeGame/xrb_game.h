// Классы, которые движок создаёт через фабрику xrGame.dll (ЗП 1.6):
// CLSID_GAME_PERSISTANT -> CXrbPersistent, CLSID_GAME_LEVEL -> CXrbLevel, CLSID_HUDMANAGER -> CXrbHUD.
#pragma once

#include "../IGame_Persistent.h"
#include "../IGame_Level.h"
#include "../CustomHUD.h"
#include "../ISpatial.h"
#include "../IRenderable.h"
#include "../../Include/xrRender/UIRender.h"	// UIRender->CreateUIGeom (ЗП)

// --- «игра»: окружение (погода, время) из базового класса, без префетча объектов игры, без паузы
class CXrbPersistent : public IGame_Persistent
{
public:
						CXrbPersistent		();
	virtual				~CXrbPersistent		();
	virtual void		OnGameStart			()			{}		// базовый делает ObjectPool.prefetch — объектов игры у нас нет
	// ЗП: консоль и экран загрузки рисуют через UIRender, его геометрию создаёт игра (init_game_globals ->
	// CreateUIGeom в CGamePersistent::OnAppStart). Без неё — AV в dxUIRender::StartPrimitive.
	virtual void		OnAppStart			()			{ UIRender->CreateUIGeom(); IGame_Persistent::OnAppStart(); }
	virtual void		OnAppEnd			()			{ IGame_Persistent::OnAppEnd(); UIRender->DestroyUIGeom(); }
	virtual bool		CanBePaused			()			{ return false; }
	virtual void		LoadTitle			(bool change_tip, shared_str map_name)	{}	// ЗП: экран загрузки — у нас не нужен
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
	virtual void		GetLevelInfo		(CServerInfo* si)	{}
	virtual BOOL		net_Start			(LPCSTR op_server, LPCSTR op_client);
	virtual void		net_Load			(LPCSTR name)		{}
	virtual void		net_Save			(LPCSTR name)		{}
	virtual void		net_Update			()					{}
	virtual void		Load_GameSpecific_CFORM	(CDB::TRI* T, u32 count)	{}
	virtual void		SetEnvironmentGameTimeFactor(u64 const& GameTime, float const& fTimeFactor)	{}
	virtual shared_str	OpenDemoFile		(LPCSTR demo_file_name)	{ return shared_str(""); }
	virtual void		net_StartPlayDemo	()					{}
	virtual void _BCL	OnFrame				();
	virtual void		OnEvent				(EVENT E, u64 P1, u64 P2)	{}
};

// --- HUD: рендеры зовут pHUD->Render_First/Render_Last — пусто
class CXrbHUD : public CCustomHUD
{
public:
	virtual void		OnDisconnected		()	{}
	virtual void		OnConnected			()	{}
	virtual void		RenderActiveItemUI	()	{}
	virtual bool		RenderActiveItemUIQuery()	{ return false; }
	virtual void		net_Relcase			(CObject* object)	{}
	virtual void		OnScreenResolutionChanged()	{}		// ЗП: pureScreenResolutionChanged (у игры — пересоздание UI)
};

// --- объект сцены из Blender: визуал (OGF из памяти) + матрица, зарегистрирован в g_SpatialSpace
class CXrbObject : public ISpatial, public IRenderable
{
public:
	u32					oid;
	xr_vector<u8>		ogf;		// данные визуала держим, пока жив объект

						CXrbObject			(u32 _oid);
	virtual				~CXrbObject			();
	bool				create				(LPCSTR unique_name, const u8* data, u32 size);
	void				set_xform			(const Fmatrix& M);

	virtual void		renderable_Render	();
	virtual BOOL		renderable_ShadowGenerate	()	{ return TRUE; }
	virtual BOOL		renderable_ShadowReceive	()	{ return TRUE; }
	virtual IRenderable*	dcast_Renderable	()	{ return this; }
	virtual void		spatial_move		();
private:
	void				update_sphere		();
	bool				m_registered;
};
