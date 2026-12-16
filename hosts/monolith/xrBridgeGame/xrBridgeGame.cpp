// Точка входа моста Monolith: движок собран одним exe, игра — статическая библиотека. CEngineAPI::Initialize
// (xrEngine/EngineAPI.cpp) вызывает DllMainXrGame и берёт фабрику xrFactory_Create/Destroy — их даёт мост вместо xrGame.lib.
#include "stdafx.h"
#include "xrb_game.h"
#include "xrEngine/std_classes.h"
#include <luabind/config.hpp>
#include <luabind/luabind_memory.h>

extern "C" {
	DLL_Pure* __cdecl xrFactory_Create(CLASS_ID clsid)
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

	void __cdecl xrFactory_Destroy(DLL_Pure* O)
	{
		xr_delete(O);
	}
};

// luabind выделяет память через luabind::allocator (по умолчанию 0). xrGame задаёт его в DllMainXrGame
// (setup_luabind_allocator, xrServerEntities/script_storage.cpp); без него рендер падает на вызове нулевого
// указателя при загрузке скриптов шейдеров (CResourceManager::LS_Load).
static void* __cdecl xrb_luabind_allocator(luabind::memory_allocation_function_parameter const, void const* const pointer, size_t const size)
{
	if (!size)
	{
		void* p = const_cast<void*>(pointer);
		xr_free(p);
		return 0;
	}
	if (!pointer)
		return Memory.mem_alloc(size);
	return Memory.mem_realloc(const_cast<void*>(pointer), size);
}

// у xrGame здесь регистрация консольных команд и раскладки клавиш — мосту они не нужны
BOOL DllMainXrGame(HANDLE hModule, u32 ul_reason_for_call, LPVOID lpReserved)
{
	if (ul_reason_for_call == DLL_PROCESS_ATTACH)
	{
		luabind::allocator				= &xrb_luabind_allocator;
		luabind::allocator_parameter	= 0;
	}
	return TRUE;
}
