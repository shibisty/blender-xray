// xrBridgeGame — замена xrGame.dll для OpenXRay (OpenXRay/xray-16, ветка dev, x64).
// xrEngine.exe и рендеры xrRender_R4 (DX11: R2a…R4) / xrRender_GL грузят эту DLL вместо игры.
// Кода движка и рендеров не меняем, кроме правки 0001 (снимок кадра в память): свои «игра», уровень, HUD + сервер XRB.
#pragma once

#include "Common/Common.hpp"
#include "xrEngine/stdafx.h"        // xrCore, xrEngine (ENGINE_API = импорт), устройство, FS

#include <mmsystem.h>               // timeGetTime
#include "common/xrb_server.h"      // winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"

// IRender::ScreenshotMode, добавленный правкой 0001: {u32 w, u32 h, BGRX сверху вниз} в CMemoryWriter*, переданный как name
#define XRB_SM_FOR_MEMORY 4
