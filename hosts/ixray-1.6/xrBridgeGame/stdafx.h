// xrBridgeGame — замена xrGame.dll для IX-Ray 1.6 (ixray-team/ixray-1.6-stcop @ r1.3.5, x64).
// Оригинальные xrEngine.exe и рендеры xrRender_R1/R2/R4 грузят эту DLL вместо игры.
// Кода движка и рендеров не меняем: только свои классы уровня, «игры» и HUD + сервер XRB.
#pragma once

#include "xrEngine/stdafx.h"			// xrEngine/stdafx.h: xrCore, xrAPI, d3d9, ENGINE_API = dllimport

#include <mmsystem.h>				// timeGetTime
#include "common/xrb_server.h"	// winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"

