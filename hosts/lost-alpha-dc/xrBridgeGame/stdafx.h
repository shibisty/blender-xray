// xrBridgeGame — замена xrGame.dll для движка S.T.A.L.K.E.R.: Lost Alpha DC (xrLil-Batya/lost-alpha-dc-sources-master @ fbb61af).
// Оригинальные XR_3DA.exe и рендеры xrRender_R1/R2/R3/R4 грузят эту DLL вместо игры.
// Кода движка и рендеров не меняем: только свои классы уровня, «игры» и HUD + сервер XRB.
#pragma once

#include "../stdafx.h"			// xr_3da/stdafx.h: xrCore, xrCDB, xrAPI, d3d9, ENGINE_API = dllimport (+ pragma lib)

#include <mmsystem.h>				// timeGetTime
#include "common/xrb_server.h"	// winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"

#pragma comment(lib, "XR_3DA.lib")	// библиотека импорта XR_3DA.exe
