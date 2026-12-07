#include "stdafx.h"
#include "xrb_game.h"
#include "xrb_bridge.h"

#include "xrEngine/Render.h"
#include "xrEngine/Environment.h"
#include "xrEngine/vis_common.h"
#include "Include/xrRender/RenderVisual.h"
#include "xrMaterialSystem/GameMtlLib.h"

// ---------------------------------------------------------------------------------------------
// модуль игры (экспорт, который импортирует xrEngine.exe)

xrGameModule xrGame;

extern "C" IFactoryObject* __cdecl xrFactory_Create(CLASS_ID clsid)
{
    // «игру» движок берёт у модуля (create_persistent), уровень — у «игры» (CreateLevel), HUD уровень создаёт сам;
    // объектов игры (актёр, NPC, предметы) у моста нет
    string16 t;
    CLSID2TEXT(clsid, t);
    Msg("! [xrb] factory: class '%s' is not provided by xrBridgeGame", t);
    return nullptr;
}

extern "C" void __cdecl xrFactory_Destroy(IFactoryObject* O) { xr_delete(O); }

void xrGameModule::initialize(Factory_Create*& pCreate, Factory_Destroy*& pDestroy)
{
    pCreate = &xrFactory_Create;
    pDestroy = &xrFactory_Destroy;
}

void xrGameModule::finalize() {}

IGame_Persistent* xrGameModule::create_persistent() { return xr_new<CXrbPersistent>(); }

void xrGameModule::destroy_persistent(IGame_Persistent*& persistent) { xr_delete(persistent); }

// ---------------------------------------------------------------------------------------------
// CXrbPersistent

CXrbPersistent::CXrbPersistent()
{
    m_pLoadingScreen = &m_loading;      // IGame_Persistent::LoadTitle/LoadStage/LoadDraw — без проверок на nullptr
    m_pMainMenu = &m_menu;
    g_xrb = xr_new<CXrbBridge>();
}

CXrbPersistent::~CXrbPersistent()
{
    xr_delete(g_xrb);
    m_pLoadingScreen = nullptr;
    m_pMainMenu = nullptr;
}

void CXrbPersistent::OnAppStart()
{
    // игра грузит материалы в CGamePersistent::OnAppStart: ModelPool требует «default_object» для жёстких
    // моделей (MT_SKELETON_RIGID), блики — материалы CForm
    GMLib.Load();
    IGame_Persistent::OnAppStart();     // Environment().load(), Level_Scan()
}

void CXrbPersistent::OnAppEnd()
{
    IGame_Persistent::OnAppEnd();
    GMLib.Unload();
}

IGame_Level* CXrbPersistent::CreateLevel() { return xr_new<CXrbLevel>(); }

void CXrbPersistent::DestroyLevel(IGame_Level*& lvl) { xr_delete(lvl); }

void CXrbPersistent::OnFrame()
{
    IGame_Persistent::OnFrame();        // Environment().OnFrame(): CurrentEnv из погоды
    if (g_xrb)
        g_xrb->env_override();          // солнце из Blender поверх погоды, до рендера кадра
}

// ---------------------------------------------------------------------------------------------
// CXrbLevel

CXrbLevel::CXrbLevel()
{
    pHUD = xr_new<CXrbHUD>();
}

CXrbLevel::~CXrbLevel()
{
    // объекты сцены держат визуалы и узлы SpatialSpace — снимаем их раньше уровня
    if (g_xrb)
        g_xrb->on_level_unload();
    xr_delete(pHUD);
}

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
    if (!Load(u32(id)))
        return false;

    IR_Release();       // окно скрыто, ввод не нужен (IGame_Level::Load захватил его)
    if (g_xrb)
        g_xrb->on_level_loaded();
    return true;
}

// ---------------------------------------------------------------------------------------------
// CXrbObject

CXrbObject::CXrbObject(u32 _oid) : SpatialBase(g_pGamePersistent->SpatialSpace), oid(_oid)
{
    // RenderableBase ставит STYPE_RENDERABLE через dynamic_cast в своём конструкторе — при виртуальном
    // наследовании SpatialBase оттуда может быть ещё не виден, ставим сами
    spatial.type |= STYPE_RENDERABLE;
    renderable.pROS_Allowed = true;
}

CXrbObject::~CXrbObject()
{
    if (m_registered)
        spatial_unregister();
    if (renderable.visual)
        GEnv.Render->model_Delete(renderable.visual, true);
}

bool CXrbObject::create(pcstr unique_name, const u8* data, u32 size)
{
    // данные OGF движок копирует при загрузке (VB/IB, кости) — буфер не держим
    IReader R(const_cast<u8*>(data), int(size));
    renderable.visual = GEnv.Render->model_Create(unique_name, &R);
    if (!renderable.visual)
        return false;
    update_sphere();
    spatial_register();
    m_registered = true;
    return true;
}

void CXrbObject::update_sphere()
{
    if (!renderable.visual)
        return;
    const vis_data& V = renderable.visual->getVisData();
    renderable.xform.transform_tiny(spatial.sphere.P, V.sphere.P);
    Fvector sx, sy, sz;
    sx.set(renderable.xform._11, renderable.xform._12, renderable.xform._13);
    sy.set(renderable.xform._21, renderable.xform._22, renderable.xform._23);
    sz.set(renderable.xform._31, renderable.xform._32, renderable.xform._33);
    const float k = _max(sx.magnitude(), _max(sy.magnitude(), sz.magnitude()));
    spatial.sphere.R = V.sphere.R * k;
}

void CXrbObject::spatial_move()
{
    update_sphere();
    SpatialBase::spatial_move();
}

void CXrbObject::set_xform(const Fmatrix& M)
{
    renderable.xform = M;
    if (m_registered)
        spatial_move();
}

void CXrbObject::renderable_Render(u32 context_id, IRenderable* root)
{
    GEnv.Render->add_Visual(context_id, root, renderable.visual, renderable.xform);
}
