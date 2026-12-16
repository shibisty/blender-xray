// Точка входа: то, что xrEngine.exe ищет в xrGame.dll (CEngineAPI::Initialize, IX-Ray):
// xrGameInitialize, xrFactory_Create, xrFactory_Destroy.
#include "stdafx.h"
#include "xrb_game.h"
#include "xrEngine/std_classes.h"
#include <luabind/config.hpp>
#include <luabind/luabind_memory.h>

extern "C" {
	DLL_API DLL_Pure* __cdecl xrFactory_Create(CLASS_ID clsid)
	{
		DLL_Pure* object = 0;
		if		(clsid == CLSID_GAME_PERSISTANT)	object = new CXrbPersistent();
		else if (clsid == CLSID_GAME_LEVEL)			object = new CXrbLevel();
		else if (clsid == CLSID_HUDMANAGER)			object = new CXrbHUD();
		if (!object)
		{
			string16 t; CLSID2TEXT(clsid, t);
			Msg("! [xrb] factory: class '%s' is not provided by xrBridgeGame", t);
			return 0;
		}
		object->CLS_ID = clsid;
		return object;
	}

	DLL_API void __cdecl xrFactory_Destroy(DLL_Pure* O)
	{
		xr_delete(O);
	}
};

// luabind IX-Ray (как ЗП 1.6) выделяет память через luabind::allocator (по умолчанию 0). Оригинальный xrGame.dll
// задаёт его в xrGameInitialize (setup_luabind_allocator, xrGame/xrGame.cpp); без него рендер
// падает на вызове нулевого указателя при загрузке скриптов шейдеров (CResourceManager::LS_Load).
static LPVOID __cdecl xrb_luabind_allocator(luabind::memory_allocation_function_parameter const, void const* const pointer, size_t const size)
{
	if (!size)
	{
		LPVOID p = const_cast<LPVOID>(pointer);
		xr_free(p);
		return 0;
	}
	if (!pointer)
		return Memory.mem_alloc(size);
	return Memory.mem_realloc(const_cast<LPVOID>(pointer), size);
}

// IX-Ray: движок зовёт xrGameInitialize сразу после загрузки xrGame.dll (у игры: game_global.ltx, консольные
// команды игры, аллокатор luabind). Нам нужен только аллокатор.
extern "C" DLL_API void __cdecl xrGameInitialize()
{
	luabind::allocator			= &xrb_luabind_allocator;
	luabind::allocator_parameter	= 0;
}
