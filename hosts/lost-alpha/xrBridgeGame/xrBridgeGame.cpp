// Точка входа: фабрика классов, которую xrEngine.exe ищет в xrGame.dll (CEngineAPI::Initialize, Lost Alpha).
#include "stdafx.h"
#include "xrb_game.h"
#include "../std_classes.h"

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

// LA: luabind из SDK дерева — без luabind::allocator (как в ТЧ), DllMain не нужен.
// Консольные команды игры (CCC_RegisterCommands в DllMain xrGame) — не регистрируем: у моста свои.
