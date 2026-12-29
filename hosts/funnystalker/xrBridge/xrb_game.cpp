#include "stdafx.h"
#include "xrb_game.h"
#include "xrb_bridge.h"

#include "Engine/xrEngine/Environment.h"
#include "Engine/xrEngine/materials/GameMtlLib.h"

CXrbModule g_xrb_module;

// Ввод не нужен. Без своего приёмника клавиши получает DummyReceiver движка, а он ищет действие в раскладке клавиш,
// которую загружает игра, — и падает (GetBindedAction)
static IInputReceiver s_no_input;

static IFactoryObject* __cdecl xrb_factory_create(CLASS_ID clsid)
{
	string16 t;
	CLSID2TEXT(clsid, t);
	Msg("! [xrb] factory: class '%s' is not provided by xrBridge", t);
	return nullptr;
}
static void __cdecl xrb_factory_destroy(IFactoryObject* O) { xr_delete(O); }

void CXrbModule::initialize(Factory_Create*& pCreate, Factory_Destroy*& pDestroy)
{
	pCreate		= &xrb_factory_create;
	pDestroy	= &xrb_factory_destroy;
}
IGame_Persistent* CXrbModule::create_persistent() { return xr_new<CXrbPersistent>(); }
void CXrbModule::destroy_persistent(IGame_Persistent*& persistent) { xr_delete(persistent); }

// ---------------------------------------------------------------------------------------------

CXrbPersistent::CXrbPersistent()
{
	m_pLoadingScreen	= &m_loading;
	m_pMainMenu			= &m_menu;
	g_xrb				= xr_new<CXrbBridge>();
}

CXrbPersistent::~CXrbPersistent()
{
	xr_delete(g_xrb);
	m_pLoadingScreen	= nullptr;
	m_pMainMenu			= nullptr;
}

void CXrbPersistent::OnAppStart()
{
	GMLib.Load();						// игра грузит материалы в CGamePersistent::OnAppStart: их ждёт IGame_Level::Load
	if (pInput) s_no_input.IR_Capture();
	IGame_Persistent::OnAppStart();		// Environment().load(), Level_Scan()
}

void CXrbPersistent::OnAppEnd()
{
	if (pInput) s_no_input.IR_Release();
	IGame_Persistent::OnAppEnd();
	GMLib.Unload();
}

IGame_Level* CXrbPersistent::CreateLevel() { return xr_new<CXrbLevel>(); }
void CXrbPersistent::DestroyLevel(IGame_Level*& lvl) { xr_delete(lvl); }

void CXrbPersistent::OnFrame()
{
	IGame_Persistent::OnFrame();		// Environment().OnFrame(): CurrentEnv из погоды
	if (g_xrb) g_xrb->env_override();	// солнце из Blender поверх погоды, до рендера кадра
}

// ---------------------------------------------------------------------------------------------

CXrbLevel::CXrbLevel() { pHUD = xr_new<CXrbHUD>(); }
CXrbLevel::~CXrbLevel() { xr_delete(pHUD); }

// op_server: "<уровень>/xrb", как у оригинала "<уровень>/single/alife/new"
bool CXrbLevel::net_Start(const char* op_server, const char* /*op_client*/)
{
	string256 level;
	_GetItem(op_server, 0, level, '/');
	m_name = level;

	const int id = g_pGamePersistent->Level_ID(level, "1.0", false);
	if (id < 0)
	{
		Msg("! [xrb] level '%s' not found in $game_levels$", level);
		return false;
	}
	Msg("* [xrb] loading level '%s' (#%d)", level, id);
	if (!Load(u32(id))) return false;

	IR_Release();						// окно скрыто, ввод не нужен (IGame_Level::Load захватил его)
	if (g_xrb) g_xrb->on_level_loaded();
	return true;
}
