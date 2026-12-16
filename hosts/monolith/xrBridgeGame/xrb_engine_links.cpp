// Глобальные переменные игры, на которые ссылается сам движок Monolith (xr_ioc_cmd.cpp — консольные команды прицела
// и разброса, x_ray.cpp — множитель времени из [alife], FDemoRecord.cpp — таблица кнопок мыши). В оригинале их
// определяет xrGame.lib; мост её заменяет — даём те же определения и значения, что у xrGame.
#include "stdafx.h"

u32		g_crosshair_color	= D3DCOLOR_RGBA(0xff, 0xff, 0xff, 0x80);	// HUDTarget.cpp: C_DEFAULT
float	g_dispersion_base	= 1.0f;					// ai/stalker/ai_stalker_fire.cpp
float	g_dispersion_factor	= 1.0f;
float	g_fTimeFactor		= 10.0f;				// game_base.cpp; x_ray.cpp перечитывает из [alife] time_factor
// Level_input.cpp: MOUSE_1..MOUSE_8 = DIK 0xED+100..0xED+107 (Xr_input.cpp)
int		mouse_button_2_key[] = { 0xED + 100, 0xED + 101, 0xED + 102, 0xED + 103, 0xED + 104, 0xED + 105, 0xED + 106, 0xED + 107 };
