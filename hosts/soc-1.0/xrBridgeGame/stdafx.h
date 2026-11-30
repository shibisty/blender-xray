// xrBridgeGame — замена xrGame.dll для X-Ray 1.0 (S.T.A.L.K.E.R.: Тень Чернобыля).
// Оригинальные xrEngine.exe (бывший xr_3da.exe), xrRender_R1.dll и xrRender_R2.dll грузят эту DLL вместо игры.
// Кода движка и рендеров не меняем: только свои классы уровня, «игры» и HUD + сервер XRB.
#pragma once

#include "../stdafx.h"			// xrEngine/stdafx.h: xrCore, d3d9, ENGINE_API = dllimport

#include <mmsystem.h>				// timeGetTime: xrCore подключает его не всегда
#include "common/xrb_server.h"	// winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"

#pragma comment(lib, "xrEngine.lib")	// сборка xrmodder/x-ray: xr_3da -> xrEngine
