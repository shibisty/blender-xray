#include "stdafx.h"
#include "xrb_game.h"
#include "xrb_bridge.h"

#include "xr_3da/x_ray.h"
#include "xr_3da/Render.h"
#include "xr_3da/Environment.h"
#include "xr_3da/vis_common.h"
#include "Include/xrRender/RenderVisual.h"

// ---------------------------------------------------------------------------------------------
// CXrbPersistent

CXrbPersistent::CXrbPersistent()
{
	g_xrb = xr_new<CXrbBridge>();
}

CXrbPersistent::~CXrbPersistent()
{
	xr_delete(g_xrb);
}

void _BCL CXrbPersistent::OnFrame()
{
	IGame_Persistent::OnFrame();			// Environment().OnFrame(): CurrentEnv из погоды
	if (g_xrb) g_xrb->env_override();		// солнце/амбиент из Blender поверх погоды, до рендера кадра
}

// ---------------------------------------------------------------------------------------------
// CXrbLevel

CXrbLevel::CXrbLevel()
{
}

CXrbLevel::~CXrbLevel()
{
	// объекты сцены держат визуалы и узлы g_SpatialSpace — снимаем их раньше уровня
	if (g_xrb) g_xrb->on_level_unload();
}

// op_server: "<уровень>/xrb", как у оригинала "<уровень>/single/alife/new"
BOOL CXrbLevel::net_Start(LPCSTR op_server, LPCSTR op_client)
{
	string256 level;
	_GetItem(op_server, 0, level, '/');
	m_name = level;

	int id = pApp->Level_ID(level, "1.0", true);		// OGSR: $level$ ставит только Level_Set (bSet = true)
	if (id < 0)
	{
		Msg("! [xrb] level '%s' not found in $game_levels$", level);
		return FALSE;
	}
	Msg("* [xrb] loading level '%s' (#%d)", level, id);
	if (!Load(u32(id)))
		return FALSE;

	IR_Release();		// окно скрыто, ввод не нужен
	if (g_xrb) g_xrb->on_level_loaded();
	return TRUE;
}

void _BCL CXrbLevel::OnFrame()
{
	IGame_Level::OnFrame();
}

// OGSR: IGame_Level::OnRender пуст — расчёт видимости и рендер мира вызывает уровень игры (CLevel::OnRender);
// здесь — та же пара вызовов, без UI, HUD и отладочной отрисовки
void _BCL CXrbLevel::OnRender()
{
	IGame_Level::OnRender();
	::Render->Calculate();
	::Render->Render();		// ui_is_rendering (сэмплеры UI) не ставим: UI у нас нет
}

// ---------------------------------------------------------------------------------------------
// CXrbObject

CXrbObject::CXrbObject(u32 _oid) : ISpatial(g_SpatialSpace), oid(_oid), m_registered(false)
{
	// IRenderable ставит STYPE_RENDERABLE через dynamic_cast в своём конструкторе — у нас ISpatial
	// ещё не виден оттуда, ставим сами
	spatial.type		|= STYPE_RENDERABLE;
	// без ROS: в OGSR он нужен только слежению за освещением (CROS_impl::update — освещённость актора для игры),
	// а оно приводит объект к CObject без проверки (smart_cast -> nullptr -> AV в LightTrack.cpp)
	renderable.pROS_Allowed = false;
}

CXrbObject::~CXrbObject()
{
	if (m_registered) spatial_unregister();
	if (renderable.visual) ::Render->model_Delete(renderable.visual, TRUE);
}

bool CXrbObject::create(LPCSTR unique_name, const u8* data, u32 size)
{
	// данные OGF движок копирует при загрузке (VB/IB, кости, у DX10 — копия vertBoned1W): буфер не держим,
	// иначе в 32-битном процессе сцена занимает адресное пространство дважды
	IReader R(const_cast<u8*>(data), int(size));
	renderable.visual = ::Render->model_Create(unique_name, &R);
	if (!renderable.visual) return false;
	update_sphere();
	spatial_register();
	m_registered = true;
	return true;
}

void CXrbObject::update_sphere()
{
	if (!renderable.visual) return;
	const vis_data& V = renderable.visual->getVisData();
	renderable.xform.transform_tiny(spatial.sphere.P, V.sphere.P);
	Fvector sx, sy, sz;
	sx.set(renderable.xform._11, renderable.xform._12, renderable.xform._13);
	sy.set(renderable.xform._21, renderable.xform._22, renderable.xform._23);
	sz.set(renderable.xform._31, renderable.xform._32, renderable.xform._33);
	float k = _max(sx.magnitude(), _max(sy.magnitude(), sz.magnitude()));
	spatial.sphere.R = V.sphere.R * k;
}

void CXrbObject::spatial_move()
{
	update_sphere();
	ISpatial::spatial_move();
}

void CXrbObject::set_xform(const Fmatrix& M)
{
	renderable.xform = M;
	if (m_registered) spatial_move();
}

void CXrbObject::renderable_Render(u32 context_id, IRenderable* root)
{
	::Render->add_Visual(context_id, root, renderable.visual, renderable.xform);
}
