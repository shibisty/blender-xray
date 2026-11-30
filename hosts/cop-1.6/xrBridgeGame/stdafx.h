// xrBridgeGame — замена xrGame.dll для X-Ray 1.6 (S.T.A.L.K.E.R.: Зов Припяти, OpenXRay/xray-16 @ 8030188).
// Оригинальные xrEngine.exe и рендеры xrRender_R1/R2/R3/R4 грузят эту DLL вместо игры.
// Кода движка и рендеров не меняем: только свои классы уровня, «игры» и HUD + сервер XRB.
#pragma once

#include "../stdafx.h"			// xrEngine/stdafx.h: xrCore, xrAPI, d3d9, ENGINE_API = dllimport

#include <mmsystem.h>				// timeGetTime
#include "common/xrb_server.h"	// winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"

#pragma comment(lib, "xrEngine.lib")
