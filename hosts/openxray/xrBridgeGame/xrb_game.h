// Классы «игры» для OpenXRay (xray-16 dev, x64): модуль игры, «игра», уровень, HUD и объект сцены.
// В OpenXRay xrEngine.exe связан с xrGame.dll по импорту: берёт экспорт `xrGame` (xrGameModule) и вызывает
// create_persistent(); уровень создаёт сама «игра» (IGame_Persistent::CreateLevel), уровни ищет она же (Level_ID).
#pragma once

#include "xrEngine/EngineAPI.h"
#include "xrEngine/IGame_Persistent.h"
#include "xrEngine/IGame_Level.h"
#include "xrEngine/CustomHUD.h"
#include "xrEngine/ILoadingScreen.h"
#include "xrEngine/IRenderable.h"
#include "xrCDB/ISpatial.h"

// --- модуль игры: тот же класс и имя экспорта, что у xrGame/xrGame.h (xr_3da импортирует ?xrGame@@3VxrGameModule@@A)
class xrGameModule final : public GameModule
{
public:
    void initialize(Factory_Create*& pCreate, Factory_Destroy*& pDestroy) override;
    void finalize() override;
    IGame_Persistent* create_persistent() override;
    void destroy_persistent(IGame_Persistent*& persistent) override;
};

extern "C" __declspec(dllexport) IFactoryObject* __cdecl xrFactory_Create(CLASS_ID clsid);
extern "C" __declspec(dllexport) void __cdecl xrFactory_Destroy(IFactoryObject* O);
extern __declspec(dllexport) xrGameModule xrGame;

// --- экран загрузки и главное меню: движок зовёт их без проверок (LoadTitle, LoadDraw, CCameraManager)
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

// --- «игра»: окружение (погода, время) из базового класса, без объектов игры, без паузы
class CXrbPersistent final : public IGame_Persistent
{
    CXrbLoadingScreen m_loading;
    CXrbMainMenu m_menu;
public:
    CXrbPersistent();
    ~CXrbPersistent() override;

    IGame_Level* CreateLevel() override;
    void DestroyLevel(IGame_Level*& lvl) override;

    void OnAppStart() override;
    void OnAppEnd() override;
    void OnGameStart() override {}      // базовый делает ObjectPool.prefetch — объектов игры у нас нет
    bool CanBePaused() override { return false; }
    void OnFrame() override;            // погода смешивается здесь; после неё — солнце из Blender
};

// --- уровень: геометрию, CForm, секторы и свет грузит базовый IGame_Level::Load
class CXrbLevel final : public IGame_Level
{
    shared_str m_name;
    u64 m_game_time = 0;
    float m_time_factor = 1.f;
public:
    CXrbLevel();
    ~CXrbLevel() override;

    shared_str name() const override { return m_name; }
    void GetLevelInfo(CServerInfo*) override {}
    bool net_Start(const char* op_server, const char* op_client) override;
    void net_Load(const char*) override {}
    void net_Save(const char*) override {}
    void net_Update() override {}

    // CForm: материалы у подставки не нужны; кэш дерева CDB — без своих данных
    void Load_GameSpecific_CFORM(CDB::TRI*, u32) override {}
    void Load_GameSpecific_CFORM_Serialize(IWriter&) override {}
    bool Load_GameSpecific_CFORM_Deserialize(IReader&) override { return true; }
    void Load_GameSpecific_CFORM_SetMaterials(CDB::TRI*, u32, xr_map<u16, shared_str>&) override {}

    shared_str OpenDemoFile(const char*) override { return shared_str(""); }
    void net_StartPlayDemo() override {}
    void OnEvent(EVENT, u64, u64) override {}

    // время окружения: им управляет мост (CEnvironment::SetGameTime), здесь — для тех, кто спросит уровень
    u64 GetEnvironmentGameTime() const override { return m_game_time; }
    float GetEnvironmentTimeFactor() const override { return m_time_factor; }
    void SetEnvironmentTimeFactor(float f) override { m_time_factor = f; }
    void SetEnvironmentGameTimeFactor(u64 const& t, float const& f) override { m_game_time = t; m_time_factor = f; }
    float GetEnvironmentGameDayTimeSec() const override { return float((m_game_time / 1000) % (24 * 60 * 60)); }
};

// --- HUD: рендеры зовут pHUD->Render_First/Render_Last — пусто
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

// --- объект сцены из Blender: визуал (OGF из памяти) + матрица, в SpatialSpace «игры»
class CXrbObject final : public SpatialBase, public RenderableBase
{
public:
    u32 oid;

    explicit CXrbObject(u32 _oid);
    ~CXrbObject() override;
    bool create(pcstr unique_name, const u8* data, u32 size);
    void set_xform(const Fmatrix& M);

    void renderable_Render(u32 context_id, IRenderable* root) override;
    bool renderable_ShadowGenerate() override { return true; }
    bool renderable_ShadowReceive() override { return true; }
    IRenderable* dcast_Renderable() override { return this; }
    void spatial_move() override;

private:
    void update_sphere();
    bool m_registered = false;
};
