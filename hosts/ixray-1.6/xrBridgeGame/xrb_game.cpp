#include "stdafx.h"
#include "xrb_game.h"
#include "xrb_bridge.h"

#include "xrEngine/x_ray.h"
#include "xrEngine/Render.h"
#include "xrEngine/Environment.h"
#include "xrEngine/vis_common.h"
#include "xrEngine/../Include/xrRender/RenderVisual.h"

// ---------------------------------------------------------------------------------------------
// CXrbPersistent

CXrbPersistent::CXrbPersistent()
{
	g_xrb = new CXrbBridge();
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

	int id = pApp->Level_ID(level, "1.0", false);		// ЧН: версия нужна только уровням из архивов
	if (id < 0)
	{
		Msg("! [xrb] level '%s' not found in $game_levels$", level);
		return FALSE;
	}
	Msg("* [xrb] loading level '%s' (#%d)", level, id);
	// IX-Ray кэширует дерево CDB уровня в $app_data_root$\level_cache\<уровень>\cform.cache (CObjectSpace::Load)
	// и при той же CRC читает его обратно. Для крошечной CForm подставки корень дерева — два листа, и чтение
	// падает на R_ASSERT «Error reading mPos or mNeg!» (CDB Tree.cpp). Кэш нам не нужен: удаляем перед загрузкой.
	{
		string_path cache;
		xr_strconcat(cache, "level_cache\\", level, "\\cform.cache");
		if (FS.exist("$app_data_root$", cache)) FS.file_delete("$app_data_root$", cache);
	}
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

// ---------------------------------------------------------------------------------------------
// CXrbObject

CXrbObject::CXrbObject(u32 _oid) : oid(_oid), m_registered(false)
{
	renderable.pROS_Allowed = TRUE;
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
	renderable.xform.transform_tiny(SpatialComponent->spatial.sphere.P, V.sphere.P);
	Fvector sx, sy, sz;
	sx.set(renderable.xform._11, renderable.xform._12, renderable.xform._13);
	sy.set(renderable.xform._21, renderable.xform._22, renderable.xform._23);
	sz.set(renderable.xform._31, renderable.xform._32, renderable.xform._33);
	float k = _max(sx.magnitude(), _max(sy.magnitude(), sz.magnitude()));
	SpatialComponent->spatial.sphere.R = V.sphere.R * k;
}

void CXrbObject::spatial_move()
{
	update_sphere();
	IRenderable::spatial_move();
}

void CXrbObject::set_xform(const Fmatrix& M)
{
	renderable.xform = M;
	if (m_registered) spatial_move();
}

void CXrbObject::renderable_Render()
{
	::Render->set_Transform(&renderable.xform);
	::Render->add_Visual(renderable.visual);
}
