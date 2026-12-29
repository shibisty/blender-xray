// Классы «игры» для funnystalker (xray-1.7): модуль игры, «игра», уровень, HUD. Объектов игры нет: сцену Blender рисует
// RendererNG как «мир библиотеки» (lw_open), уровень-подставка нужен только движку — небо, погода, камера, сектор.
#pragma once

#include "Engine/xrEngine/EngineAPI.h"
#include "Engine/xrEngine/IGame_Persistent.h"
#include "Engine/xrEngine/IGame_Level.h"
#include "Engine/xrEngine/CustomHUD.h"
#include "Engine/xrEngine/ILoadingScreen.h"

class CXrbModule final : public GameModule
{
public:
	void initialize(Factory_Create*& pCreate, Factory_Destroy*& pDestroy) override;
	void finalize() override {}
	IGame_Persistent* create_persistent() override;
	void destroy_persistent(IGame_Persistent*& persistent) override;
};
extern CXrbModule g_xrb_module;

// экран загрузки и главное меню: движок зовёт их без проверок (LoadTitle, LoadDraw, CCameraManager)
class CXrbLoadingScreen final : public ILoadingScreen
{
	bool m_shown = false;
public:
	void Initialize() override {}
	bool IsShown() const override { return m_shown; }
	void Show(bool show) override { m_shown = show; }
	void Update(int, int) override {}
	void Draw() override {}
	void SetLevelLogo(const char*) override {}
	void SetStageTitle(const char*) override {}
	void SetStageTip(const char*, const char*, const char*) override {}
};

class CXrbMainMenu final : public IMainMenu
{
public:
	void Activate(bool) override {}
	bool IsActive() const override { return false; }
	bool CanSkipSceneRendering() override { return false; }
	void DestroyInternal(bool) override {}
};

class CXrbPersistent final : public IGame_Persistent
{
	CXrbLoadingScreen	m_loading;
	CXrbMainMenu		m_menu;
public:
	CXrbPersistent();
	~CXrbPersistent() override;

	IGame_Level* CreateLevel() override;
	void DestroyLevel(IGame_Level*& lvl) override;

	void OnAppStart() override;
	void OnAppEnd() override;
	void OnGameStart() override {}		// базовый делает ObjectPool.prefetch — объектов игры у нас нет
	bool CanBePaused() override { return false; }
	void OnFrame() override;			// погода смешивается здесь; после неё — солнце из Blender
};

// уровень: геометрию, CForm, секторы и свет грузит базовый IGame_Level::Load
class CXrbLevel final : public IGame_Level
{
	shared_str	m_name;
	u64			m_game_time = 0;
	float		m_time_factor = 1.f;
public:
	CXrbLevel();
	~CXrbLevel() override;

	shared_str name() const override { return m_name; }
	void GetLevelInfo(CServerInfo*) override {}
	bool net_Start(const char* op_server, const char* op_client) override;
	void net_Load(const char*) override {}
	void net_Save(const char*) override {}
	void net_Update() override {}

	void Load_GameSpecific_CFORM(CDB::TRI*, u32) override {}
	void Load_GameSpecific_CFORM_Serialize(IWriter&) override {}
	bool Load_GameSpecific_CFORM_Deserialize(IReader&) override { return true; }
	void Load_GameSpecific_CFORM_SetMaterials(CDB::TRI*, u32, xr_map<u16, shared_str>&) override {}

	void OnEvent(EVENT, u64, u64) override {}

	u64 GetEnvironmentGameTime() const override { return m_game_time; }
	float GetEnvironmentTimeFactor() const override { return m_time_factor; }
	void SetEnvironmentTimeFactor(float f) override { m_time_factor = f; }
	void SetEnvironmentGameTimeFactor(u64 const& t, float const& f) override { m_game_time = t; m_time_factor = f; }
	float GetEnvironmentGameDayTimeSec() const override { return float((m_game_time / 1000) % (24 * 60 * 60)); }
};

class CXrbHUD final : public CCustomHUD
{
public:
	void Render_First(u32) override {}
	void Render_Last(u32) override {}
	void OnFrame() override {}
	void Load() override {}
	void OnDisconnected() override {}
	void OnConnected() override {}
	void RenderActiveItemUI() override {}
	bool RenderActiveItemUIQuery() override { return false; }
	void net_Relcase(IGameObject*) override {}
	void OnEvent(EVENT, u64, u64) override {}
	void OnUIReset() override {}
};
