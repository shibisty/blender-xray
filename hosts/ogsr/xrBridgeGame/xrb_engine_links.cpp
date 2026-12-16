// Символы, которые xrEngine.exe и xrRender_R4.lib OGSR берут из xrGame (статическая сборка). Мост встаёт на место
// xrGame.lib, поэтому определяет их сам — нейтральными значениями, как у игры без редактора и без прицела:
// - editor_weather_no_mixer, editor_override_sun_position: флаги встроенного редактора погоды (Environment.cpp);
// - Is3dssZoomed: «3D-прицел приближен» (r__dsgraph_build.cpp);
// - CImGuiEditor: встроенный редактор ImGui; движок только спрашивает его состояние (device.cpp), окон у моста нет.
#include "stdafx.h"
#if __has_include("xrGame/ingame_editors/embedded_editor_main.h")		// ветка main_cop_cs (ЗП)
#include "xrGame/ingame_editors/embedded_editor_main.h"
#else																	// ветка main (ТЧ)
#include "xrGame/embedded_editor/embedded_editor_main.h"
#endif

bool editor_weather_no_mixer{};
bool editor_override_sun_position{};
bool Is3dssZoomed{};

CImGuiEditor::CImGuiEditor() {}
CImGuiEditor::~CImGuiEditor() {}
