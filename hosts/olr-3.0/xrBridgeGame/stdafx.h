// xrBridgeGame — замена xrGame.dll для движка Oblivion Lost Remake (OLR-xray/OLR-3.0 @ 2905fbd, на базе X-Ray 1.0).
// Оригинальные XR_3DA.exe, xrRender_R1.dll и xrRender_R2.dll дерева OLR грузят эту DLL вместо игры.
// Кода движка и рендеров не меняем: только свои классы уровня, «игры» и HUD + сервер XRB.
#pragma once

#include "../stdafx.h"			// xr_3da/stdafx.h: xrCore, d3d9, ENGINE_API = dllimport (+ pragma lib: xrCore, xrCDB, lua5.1, luabind)

#include <mmsystem.h>				// timeGetTime: xrCore подключает его не всегда
#include "common/xrb_server.h"	// winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"

#pragma comment(lib, "XR_3DA.lib")		// библиотека импорта XR_3DA.exe (дерево OLR: libraries\)
