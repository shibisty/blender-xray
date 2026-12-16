// Точка входа моста OGSR: движок собран одним exe (XRGAME_STATIC), игра — статическая библиотека. CEngineAPI::Initialize
// (xr_3da/EngineAPI.cpp) берёт фабрику xrFactory_Create/Destroy и вызывает AttachGame() — их даёт мост вместо xrGame.lib.
// Аллокатор luabind задаёт сам рендер (ResourceManager_Scripting), как в OGSR.
#include "stdafx.h"
#include "xrb_game.h"
#include "xr_3da/std_classes.h"

extern "C" {
	DLL_Pure* xrFactory_Create(CLASS_ID clsid)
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

	void xrFactory_Destroy(DLL_Pure* O)
	{
		xr_delete(O);
	}
};

// xrGame регистрирует здесь свои консольные команды и раскладку клавиш; мосту они не нужны
void AttachGame()
{
}
