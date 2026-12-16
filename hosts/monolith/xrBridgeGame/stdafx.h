// xrBridgeGame — замена xrGame для X-Ray Monolith (движок S.T.A.L.K.E.R. Anomaly 1.5.3, x64, один exe на рендер):
// статическая библиотека, которую xrEngine (AnomalyDX*.exe) линкует вместо xrGame.lib (hosts/monolith/xrb_inject.targets).
// Кода движка и рендеров не меняем: только свои классы уровня, «игры» и HUD + сервер XRB.
#pragma once

#include "xrEngine/stdafx.h"		// xrCore, xrAPI, d3d9; ENGINE_API и DLL_API в этом дереве пустые (всё статическое)

#include <mmsystem.h>				// timeGetTime
#include "common/xrb_server.h"	// winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"
