// xrBridge — программа-хост для funnystalker (xray-1.7, ветка mm): движок поднимается как библиотека
// (xr::Engine, Engine/xrEngine/embed/embed.h) со скрытым окном и рендером RendererNG, без xrGame.
// Кода движка и рендера не меняем: свои «игра», уровень, HUD + сервер XRB.
#pragma once

#include "Core/xrCore/common/Common.hpp"
#include "Core/xrCore/xrCore.h"
#include "Engine/xrEngine/Engine.h"
#include "Engine/xrEngine/device.h"
#include "Engine/xrEngine/defines.h"  // psDeviceMode
#include "Engine/xrEngine/xr_input.h"

#include <mmsystem.h>               // timeGetTime
#include "common/xrb_server.h"      // winsock2 после windows.h: xrCore задаёт WIN32_LEAN_AND_MEAN
#include "common/xrb_frame_shm.h"
#include "common/xrb_json.h"
