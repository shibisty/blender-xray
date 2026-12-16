// xrBridgeGame — замена xrGame для OGSR Engine (x64, один exe): статическая библиотека, которую xrEngine.exe
// линкует вместо xrGame.lib (hosts/ogsr/xrb_inject.targets). Кода движка и рендера не меняем: только свои классы
// уровня, «игры» и HUD + сервер XRB.
#pragma once

#include "xr_3da/stdafx.h"			// xrCore, xrAPI, ENGINE_API (статическая сборка)

#include <mmsystem.h>				// timeGetTime
#include "common/xrb_server.h"	// winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"

