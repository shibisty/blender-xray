// Точка входа: фабрика классов, которую xrEngine.exe ищет в xrGame.dll (CEngineAPI::Initialize, ЗП 1.6).
#include "stdafx.h"
#include "xrb_game.h"
#include "../std_classes.h"
#include <luabind/config.hpp>
#include <luabind/luabind_memory.h>

extern "C" {
	DLL_API DLL_Pure* __cdecl xrFactory_Create(CLASS_ID clsid)
	{
		DLL_Pure* object = 0;
		if		(clsid == CLSID_GAME_PERSISTANT)	object = xr_new<CXrbPersistent>();
		else if (clsid == CLSID_GAME_LEVEL)			object = xr_new<CXrbLevel>();
		else if (clsid == CLSID_HUDMANAGER)			object = xr_new<CXrbHUD>();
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

// luabind ЗП 1.6 выделяет память через luabind::allocator (по умолчанию 0). Оригинальный xrGame.dll
// задаёт его в DllMain (setup_luabind_allocator, xrServerEntities/script_storage.cpp); без него рендер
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

BOOL APIENTRY DllMain(HMODULE hModule, DWORD ul_reason_for_call, LPVOID lpReserved)
{
	if (ul_reason_for_call == DLL_PROCESS_ATTACH)
	{
		luabind::allocator			= &xrb_luabind_allocator;
		luabind::allocator_parameter	= 0;
	}
	return TRUE;
}
