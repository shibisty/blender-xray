// Точка входа: движок со скрытым окном, наш модуль игры, рендер NG. Ключи командной строки уходят движку как есть.
#include "stdafx.h"
#include "xrb_game.h"

#include "Engine/xrEngine/x_ray.h"
#include "Engine/xrEngine/embed/embed.h"
#include "Engine/xrEngine/api/sound/Sound.h"
#include "Engine/xrEngine/api/render/xrRender.h"
#include "Core/xrCore/CrashReport.h"

#include <cstring>
#include <string>

static RendererModuleList s_renderers = {
	xray::render::render_ng::GetRendererModule(),
};

// Скрытое окно не должно забирать клавиатуру у Blender: при смене размера кадра движок двигает и «захватывает» окно, и
// Windows делает его активным, хотя его не видно. Окнам этого потока активация и фокус запрещены.
// Хуки движок из windows.h вырезает (NOWH) — объявлены здесь.
extern "C" __declspec(dllimport) HANDLE __stdcall SetWindowsHookExW(int, LRESULT (__stdcall*)(int, WPARAM, LPARAM), HINSTANCE, DWORD);
extern "C" __declspec(dllimport) LRESULT __stdcall CallNextHookEx(HANDLE, int, WPARAM, LPARAM);
static LRESULT __stdcall no_activate(int code, WPARAM w, LPARAM l)
{
	if (code == 5 /*HCBT_ACTIVATE*/ || code == 9 /*HCBT_SETFOCUS*/) return 1;
	return CallNextHookEx(nullptr, code, w, l);
}

int main(int argc, char* argv[])
{
	std::string cmd;
	bool show = false;
	for (int i = 1; i < argc; ++i)
	{
		if (std::strstr(argv[i], "-xr_dump_process"))		// процесс, пишущий отчёт о падении, — тот же exe
			return xray::crash::DumpProcessMain(argv[i]);
		if (!std::strcmp(argv[i], "-xrb_show")) show = true;
		if (!cmd.empty()) cmd += ' ';
		cmd += argv[i];
	}
	// -silent_error_mode: окно ошибки висело бы невидимо для Blender вместе с памятью движка
	cmd += " -rng -silent_error_mode -nosplash";

	if (!show) SetWindowsHookExW(5 /*WH_CBT*/, no_activate, nullptr, GetCurrentThreadId());

	xr::EngineDesc desc;
	desc.window			= show ? xr::EngineDesc::Window::Native : xr::EngineDesc::Window::Hidden;
	desc.sound			= false;
	desc.input			= false;
	desc.ui				= false;
	desc.command_line	= cmd.c_str();

	xr::Engine* engine = xr::Engine::Create(desc, &g_xrb_module, s_renderers, xrSound_Module());
	engine->Run();
	delete engine;
	return 0;
}
