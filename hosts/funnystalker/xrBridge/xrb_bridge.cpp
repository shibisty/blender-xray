#include "stdafx.h"
#include "xrb_bridge.h"
#include "xrb_game.h"

#include "Engine/xrEngine/Environment.h"
#include "Engine/xrEngine/SdkCamera.h"
#include "Engine/xrEngine/XR_IOConsole.h"
#include "Engine/xrEngine/xr_ioc_cmd.h"
#include "Engine/xrEngine/api/render/Render.h"
#include "Core/xrCore/PostProcess/PPInfo.hpp"

#include <wincodec.h>				// снимки рендера — PNG
#pragma comment(lib, "windowscodecs.lib")
#pragma comment(lib, "ole32.lib")
#pragma comment(lib, "winmm.lib")

CXrbBridge*	g_xrb = nullptr;

#define XRB_ENGINE_NAME		"funnystalker"

// уровни $game_levels$ с файлом level (список «игры» Levels закрыт в OpenXRay)
template <typename F> static void xrb_levels(F&& f)
{
	xr_vector<char*>* folders = FS.file_list_open("$game_levels$", FS_ListFolders | FS_RootOnly);
	if (!folders) return;
	for (char* name : *folders)
	{
		string_path n; xr_strcpy(n, name);
		string_path lvl; strconcat(lvl, n, "level");
		if (!FS.exist("$game_levels$", lvl)) continue;
		const size_t len = xr_strlen(n);
		if (len && (n[len - 1] == '\\' || n[len - 1] == '/')) n[len - 1] = 0;
		f(n);
	}
	FS.file_list_close(folders);
}

static unsigned short param_port()
{
	LPCSTR p = strstr(Core.Params, "-xrb_port ");
	return p ? (unsigned short)atoi(p + 10) : 47001;
}

// ---------------------------------------------------------------------------------------------

CXrbBridge::CXrbBridge()
	: m_show_window(strstr(Core.Params, "-xrb_show") != nullptr)
{
	m_cam_pos.set(0, 2, 0); m_cam_dir.set(0, 0, 1); m_cam_up.set(0, 1, 0);
	m_env_weather = "default";
	FS.update_path(m_world_ready_file, "$app_data_root$", "xrb_world_ready");
	CoInitializeEx(nullptr, COINIT_MULTITHREADED);

	const unsigned short port = param_port();
	string64 prefix; xr_sprintf(prefix, "xrb_%u", u32(port));
	m_shm.set_prefix(prefix);

	if (m_srv.start(port))	Msg("* [xrb] listening on 127.0.0.1:%u", u32(port));
	else					Msg("! [xrb] can't listen on 127.0.0.1:%u", u32(port));

	Device.seqFrame.Add		(this, REG_PRIORITY_HIGH + 2);
}

CXrbBridge::~CXrbBridge()
{
	Device.seqFrame.Remove	(this);
	m_srv.stop				();
}

bool CXrbBridge::level_ready() const
{
	return g_pGameLevel && g_pGameLevel->bReady;
}

void CXrbBridge::on_level_loaded()
{
	++m_loads;
	// солнце и погода — от Blender и пресета, а не от небесной механики движка
	Console->Execute("env_celestial 0");
	// подставку не рисуем, белые лампы не «теплим» (в играх это нить накала), снимок — без растягивания
	Console->Execute("lw_level 0");
	Console->Execute("lw_lamps 0");
	// небо, лампы, предел отражённого вклада, вырезы, доля пикселя, солнце: лампы аддон шлёт в единицах солнца (world_sync.py)
	Console->Execute("lw_path_light 1 1 8 1 0.5 1.6");
	// снимок lw_shot (F12) свечения не содержит — убираем его и у вьюпорта порогом: кадры должны совпадать. Сам проход
	// (r_stage_cb_bloom) выключать нельзя: в нём же меряется экспозиция
	Console->Execute("r2_ls_bloom_threshold 1");
	apply_env();
}

// ---------------------------------------------------------------------------------------------

void CXrbBridge::OnFrame()
{
	Device.b_is_Active = true;		// окно скрыто, но кадры нужны (иначе DoRender не рисует)

	xrb_server::message* m;
	while ((m = m_srv.pop()) != nullptr)
	{
		dispatch(m);
		xrb_server::free_message(m);
	}

	if (m_world_open && !m_world_ready && GetFileAttributesA(m_world_ready_file) != INVALID_FILE_ATTRIBUTES)
		m_world_ready = true;

	if (level_ready())
	{
		apply_camera();
		if (m_env_time_set) g_pGamePersistent->Environment().SetGameTime(m_env_time_sec, m_env_time_factor);
	}
	if (Device.dwFrame >= m_path_from) set_path(m_world_open);
	frame_step();

	if (m_quit) { m_quit = false; Console->Execute("quit"); }
}

// F12: рендер сам копит пути и пишет снимок в файл (lw_shot), под своим именем файл появляется уже целиком
// Вьюпорт: накопленный к этому моменту кадр (lw_path 1) — снимком экрана; как в xrFrame, до рендера следующего кадра:
// тогда цель кадра уже собрана целиком
void CXrbBridge::frame_step()
{
	if (!m_frame.active || !level_ready()) return;
	if (m_world_open && Device.dwFrame < m_path_from + 2) return;	// свет сменился: первый кадр нового накопления
	if (!m_frame.shot)
	{
		if (Device.dwFrame <= m_frame.target_frame) return;
		const bool size_ok = (Device.dwWidth == m_frame.w && Device.dwHeight == m_frame.h);
		if (!size_ok && Device.dwFrame < m_frame.target_frame + 10) return;	// ждём Reset; не дали размер — снимаем как есть
		SdkScreenshot(IRender::SM_PNG_FILE, m_frame.file);
		frame_done();
		return;
	}
	if (!m_frame.shot_sent)
	{
		if (Device.dwFrame < m_frame.target_frame) return;
		string1024 cmd; xr_sprintf(cmd, "lw_shot \"%s\" %d 1", m_frame.file, m_frame.paths);
		Console->Execute(cmd);
		m_frame.shot_sent = true;
		return;
	}
	if (GetFileAttributesA(m_frame.file) != INVALID_FILE_ATTRIBUTES) frame_done();
}

void CXrbBridge::frame_done()
{
	xrb_json_writer w;
	w.i("id", m_frame.id);
	grab(m_frame.file, w);
	DeleteFileA(m_frame.file);
	m_frame.active = false;
	reply(w);
}

// ---------------------------------------------------------------------------------------------

void CXrbBridge::reply(xrb_json_writer& w) { m_srv.send_line(w.line()); }

void CXrbBridge::reply_ok(int id)
{
	if (id < 0) return;
	xrb_json_writer w; w.i("id", id).b("ok", true); reply(w);
}

void CXrbBridge::reply_error(int id, LPCSTR text)
{
	if (id < 0) { Msg("! [xrb] %s", text); return; }
	xrb_json_writer w;
	w.i("id", id).b("ok", false).s("error", text);
	reply(w);
}

// ---------------------------------------------------------------------------------------------
// мир библиотеки

void CXrbBridge::world_close()
{
	if (m_world_open) Console->Execute("lw_close");
	m_world_open = m_world_ready = false;
}

void CXrbBridge::world_open(LPCSTR dir, LPCSTR name)
{
	world_close();
	DeleteFileA(m_world_ready_file);
	string1024 cmd;
	xr_sprintf(cmd, "lw_open \"%s\" %s", dir, name);		Console->Execute(cmd);
	xr_sprintf(cmd, "lw_ready \"%s\"", m_world_ready_file);	Console->Execute(cmd);
	m_world_open = true;
}

void CXrbBridge::set_path(bool on)
{
	if (m_path_on == on) return;
	m_path_on = on;
	Console->Execute(on ? "lw_path 1" : "lw_path 0");
}

// Рендер начинает копить заново при смене камеры, размера и мира, но не солнца и погоды (LwPathKey в r2_lw_draw.cpp):
// в игре они за это время не меняются. Выключаем накопление на несколько кадров, пока новый свет дойдёт до рендера
void CXrbBridge::path_restart()
{
	set_path(false);
	m_path_from = Device.dwFrame + 4;
}

// ---------------------------------------------------------------------------------------------

void CXrbBridge::dispatch(xrb_server::message* m)
{
	xrb_json j;
	if (!j.parse(m->json)) { reply_error(-1, "bad json"); return; }
	const char*	cmd	= j.str("cmd");
	const int	id	= j.has("id") ? int(j.num("id")) : -1;

	if (!xr_strcmp(cmd, "hello"))
	{
		xrb_json_writer w;
		w.i("id", id).b("ok", true).s("engine", XRB_ENGINE_NAME).i("proto", XRB_PROTO_VERSION)
		 .s("renderer", "rng").s("level", level_ready() ? g_pGameLevel->name().c_str() : "");
		w.begin_arr("levels");
		xrb_levels([&w](pcstr n) { w.item(n); });
		w.end_arr();
		w.begin_arr("weathers");			// циклы погоды — файлы $game_weathers$, загружены окружением
		if (g_pGamePersistent && g_pGamePersistent->pEnvironment)
		{
			for (auto& it : g_pGamePersistent->Environment().WeatherCycles) w.item(it.first.c_str());
		}
		w.end_arr();
		reply(w);
	}
	else if (!xr_strcmp(cmd, "status"))
	{
		xrb_json_writer w;
		w.i("id", id).b("ok", true).s("level", g_pGameLevel ? g_pGameLevel->name().c_str() : "")
		 .b("level_ready", level_ready()).i("frame", int(Device.dwFrame))
		 .i("w", int(Device.dwWidth)).i("h", int(Device.dwHeight)).i("objects", 0).i("loads", int(m_loads))
		 .b("world_open", m_world_open).b("world_ready", m_world_ready);
		reply(w);
	}
	else if (!xr_strcmp(cmd, "world"))
	{
		// {"dir":"<папка с rawdata>", "name":"<мир>"} — сцена, записанная аддоном; {"off":1} — закрыть
		if (!level_ready()) { reply_error(id, "no level"); return; }
		if (j.num("off", 0) != 0) world_close();
		else world_open(j.str("dir"), j.str("name", "scene"));
		reply_ok(id);
	}
	else if (!xr_strcmp(cmd, "stage"))
	{
		LPCSTR level = j.str("level");
		if (j.num("rescan", 0) != 0)		// аддон переписал файлы уровня-подставки (статика, CForm)
		{
			FS_Path* P = FS.get_path("$game_levels$");
			if (P) { P->m_Flags.set(FS_Path::flNeedRescan, TRUE); FS.rescan_pathes(); }
			g_pGamePersistent->Level_Scan();		// новая подставка — в список уровней «игры»
		}
		if (g_pGamePersistent->Level_ID(level, "1.0", false) < 0) { reply_error(id, "level not found"); return; }
		string256 op; sprintf_s(op, sizeof(op), "%s/xrb", level);
		if (g_pGameLevel) Engine.Event.Defer("KERNEL:disconnect");
		Engine.Event.Defer("KERNEL:start", u64(xr_strdup(op)), u64(xr_strdup("localhost")));
		xrb_json_writer w; w.i("id", id).b("ok", true); reply(w);
	}
	else if (!xr_strcmp(cmd, "camera"))
	{
		float v[3];
		if (j.arr("pos", v, 3) == 3) m_cam_pos.set(v[0], v[1], v[2]);
		if (j.arr("dir", v, 3) == 3) m_cam_dir.set(v[0], v[1], v[2]);
		if (j.arr("up",  v, 3) == 3) m_cam_up.set(v[0], v[1], v[2]);
		m_cam_fov	= float(j.num("fov",  m_cam_fov));
		m_cam_near	= float(j.num("near", m_cam_near));
		m_cam_far	= float(j.num("far",  m_cam_far));
		m_cam_dir.normalize_safe(); m_cam_up.normalize_safe();
		reply_ok(id);
	}
	else if (!xr_strcmp(cmd, "env"))
	{
		const shared_str was_weather = m_env_weather; const float was_time = m_env_time_sec;
		if (j.has("weather"))	m_env_weather = j.str("weather");
		if (j.has("time"))		{ m_env_time_sec = float(j.num("time")) * 3600.f; m_env_time_set = true; }
		if (j.has("time_factor")) m_env_time_factor = float(j.num("time_factor"));
		apply_env();
		if (was_weather != m_env_weather || !fsimilar(was_time, m_env_time_sec)) path_restart();
		reply_ok(id);
	}
	else if (!xr_strcmp(cmd, "frame"))
	{
		if (m_frame.active) reply_error(m_frame.id, "superseded");
		u32 w = u32(j.num("w", Device.dwWidth)), h = u32(j.num("h", Device.dwHeight));
		clamp(w, u32(16), u32(8192)); clamp(h, u32(16), u32(8192));
		const u32 settle = u32(j.num("settle", 1));
		m_frame.active			= true;
		m_frame.id				= id;
		m_frame.w				= w;
		m_frame.h				= h;
		m_frame.paths			= int(j.num("paths", 0));
		m_frame.shot			= m_frame.paths > 0 && m_world_open;
		m_frame.shot_sent		= false;
		m_frame.linear			= j.num("linear", 0) != 0;
		m_frame.t_start			= timeGetTime();
		m_frame.target_frame	= Device.dwFrame + (settle ? settle - 1 : 0);
		string64 name; xr_sprintf(name, "xrb_frame_%u.png", ++m_shots & 7);
		FS.update_path(m_frame.file, "$app_data_root$", name);
		DeleteFileA(m_frame.file);
		if (w != Device.dwWidth || h != Device.dwHeight)
		{
			frame_resize(w, h);
			m_frame.target_frame = Device.dwFrame + 1 + settle;
		}
	}
	else if (!xr_strcmp(cmd, "object.put") || !xr_strcmp(cmd, "light.put"))
	{
		// трассировка пути видит только мир библиотеки: меши и лампы приходят командой world
		reply_error(id, "use 'world': the path tracer draws the library world only");
	}
	else if (!xr_strcmp(cmd, "object.xform") || !xr_strcmp(cmd, "object.remove") || !xr_strcmp(cmd, "light.remove"))
	{
		reply_ok(id);
	}
	else if (!xr_strcmp(cmd, "scene.clear"))
	{
		world_close();
		reply_ok(id);
	}
	else if (!xr_strcmp(cmd, "sun"))
	{
		// {"dir":[x,y,z], "color":[r,g,b]} — солнце из Blender; {"off":1} — снова из погоды
		float v[3];
		const bool		was_set = m_sun_set;
		const Fvector	was_dir = m_sun_dir, was_color = m_sun_color;
		if (j.num("off", 0) != 0) m_sun_set = false;
		else
		{
			Fvector D; D.set(0, -1, 0);
			if (j.arr("dir", v, 3) == 3) D.set(v[0], v[1], v[2]);
			D.normalize_safe();
			if (D.y > -0.01f) { D.y = -0.01f; D.normalize_safe(); }	// R2: солнце не может светить снизу (VERIFY в Light_DB)
			m_sun_dir.set(D);
			m_sun_color.set(1, 1, 1);
			if (j.arr("color", v, 3) == 3) m_sun_color.set(v[0], v[1], v[2]);
			m_sun_set = true;
		}
		if (was_set != m_sun_set || !was_dir.similar(m_sun_dir, EPS_S) || !was_color.similar(m_sun_color, EPS_S)) path_restart();
		reply_ok(id);
	}
	else if (!xr_strcmp(cmd, "console"))
	{
		LPCSTR line = j.str("line");
		Console->Execute(line);
		// эхо: имя команды и её состояние после выполнения
		string256 name; name[0] = 0; sscanf(line, "%255s", name);
		IConsole_Command::TStatus st; xr_strcpy(st, "?");
		auto it = Console->Commands.find(name);
		bool known = (it != Console->Commands.end());
		if (known) it->second->GetStatus(st);
		Msg("* [xrb] console '%s' -> %s", line, known ? st : "unknown command");
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true).b("known", known).s("status", st); reply(w); }
	}
	else if (!xr_strcmp(cmd, "cvar"))
	{
		// одна консольная команда для настроек графики в Blender: тип, значение, пределы (Info), варианты
		LPCSTR name = j.str("name");
		xrb_json_writer w; w.i("id", id).b("ok", true);
		auto it = Console->Commands.find(name);
		if (it == Console->Commands.end()) { w.b("known", false); reply(w); return; }
		IConsole_Command* C = it->second;
		IConsole_Command::TStatus st; st[0] = 0; C->GetStatus(st);
		IConsole_Command::TInfo inf; inf[0] = 0; C->Info(inf);
		w.b("known", true).s("status", st).s("info", inf);
		if (dynamic_cast<CCC_Float*>(C))			w.s("kind", "float");
		else if (dynamic_cast<CCC_Integer*>(C))	w.s("kind", "int");
		else if (CCC_Token* T = dynamic_cast<CCC_Token*>(C))
		{
			w.s("kind", "token").begin_arr("tokens");
			for (const xr_token* t = T->GetToken(); t && t->name; ++t) w.item(t->name);
			w.end_arr();
		}
		else if (dynamic_cast<CCC_Mask*>(C) || dynamic_cast<CCC_ToggleMask*>(C))	w.s("kind", "bool");
		else w.s("kind", "other");
		reply(w);
	}
	else if (!xr_strcmp(cmd, "file"))
	{
		// файл из файловой системы игры (в т. ч. из архивов), кусками в hex: ui\ui_mm_opt.xml, text\*\ui_st_mm.xml
		LPCSTR root = j.str("root", "$game_config$");
		LPCSTR path = j.str("path");
		int offset = (int)j.num("offset", 0);
		if (!FS.exist(root, path)) { reply_error(id, "file not found"); return; }
		IReader* F = FS.r_open(root, path);
		if (!F) { reply_error(id, "can't open file"); return; }
		const int CHUNK = 6000;
		int size = int(F->length());
		int n = size - offset; if (n > CHUNK) n = CHUNK; if (n < 0) n = 0;
		static char hex[CHUNK * 2 + 1];
		const u8* p = (const u8*)F->pointer() + offset;
		for (int i = 0; i < n; ++i) { static const char* d = "0123456789abcdef"; hex[i * 2] = d[p[i] >> 4]; hex[i * 2 + 1] = d[p[i] & 15]; }
		hex[n * 2] = 0;
		FS.r_close(F);
		xrb_json_writer w; w.i("id", id).b("ok", true).i("size", size).i("offset", offset).s("hex", hex);
		reply(w);
	}
	else if (!xr_strcmp(cmd, "reset"))
	{
		Device.Reset(false);
		reply_ok(id);
	}
	else if (!xr_strcmp(cmd, "quit"))
	{
		reply_ok(id);
		m_quit = true;
	}
	else
	{
		string256 t; xr_sprintf(t, "unknown cmd '%s'", cmd);
		reply_error(id, t);
	}
}

// ---------------------------------------------------------------------------------------------

// как CCameraManager::ApplyDevice, без эффекторов
void CXrbBridge::apply_camera()
{
	Fvector right;
	right.crossproduct(m_cam_up, m_cam_dir).normalize_safe();
	Fvector up; up.crossproduct(m_cam_dir, right);

	Device.vCameraPosition.set	(m_cam_pos);
	Device.vCameraDirection.set	(m_cam_dir);
	Device.vCameraTop.set		(up);
	Device.vCameraRight.set		(right);
	Device.mView.build_camera_dir(m_cam_pos, m_cam_dir, up);

	float aspect = float(Device.dwHeight) / float(Device.dwWidth);		// у X-Ray: высота/ширина
	Device.fFOV		= m_cam_fov;
	Device.fASPECT	= aspect;
	Device.mProject.build_projection(deg2rad(m_cam_fov), aspect, m_cam_near, m_cam_far);

	// постобработка без эффектов (CCameraManager::ResetPP): у цели рендера влияние цветовой карты само не обнулено
	SPPInfo pp;
	pp.blur = pp.gray = 0.f;
	pp.duality.h = pp.duality.v = 0.f;
	pp.noise.intensity = 0.f; pp.noise.grain = 1.f; pp.noise.fps = 30.f;
	pp.color_base.set(.5f, .5f, .5f);
	pp.color_gray.set(.333f, .333f, .333f);
	pp.color_add.set(0.f, 0.f, 0.f);
	pp.cm_influence = 0.f; pp.cm_interpolate = 1.f;
	pp.cm_tex1 = ""; pp.cm_tex2 = "";
	GEnv.Render->SetPostProcessParams(pp);
}

// после CEnvironment::OnFrame (из CXrbPersistent::OnFrame) и до рендера: рендер берёт солнце из CurrentEnv
void CXrbBridge::env_override()
{
	if (!m_sun_set || !g_pGamePersistent) return;
	auto& E = g_pGamePersistent->Environment().CurrentEnv;
	E.sun_dir.set(m_sun_dir);
	// рендер ждёт цвет погоды и сам возводит его в 2,2 (lin в lw_rt_path), а из Blender приходит линейный
	E.sun_color.set(powf(m_sun_color.x, 1.f / 2.2f), powf(m_sun_color.y, 1.f / 2.2f), powf(m_sun_color.z, 1.f / 2.2f));
}

void CXrbBridge::apply_env()
{
	if (!g_pGamePersistent) return;
	CEnvironment& E = g_pGamePersistent->Environment();
	// ЧН: погоды — файлы $game_weathers$; неизвестное имя оставило бы окружение без цикла (CurrentWeather == 0)
	if (E.WeatherCycles.find(m_env_weather) == E.WeatherCycles.end() && !E.WeatherCycles.empty())
	{
		Msg("* [xrb] weather '%s' not found, using '%s'", m_env_weather.size() ? m_env_weather.c_str() : "", E.WeatherCycles.begin()->first.c_str());
		m_env_weather = E.WeatherCycles.begin()->first;
	}
	if (m_env_weather.size()) E.SetWeather(m_env_weather, true);
	E.SetGameTime(m_env_time_sec, m_env_time_factor);
}

// ---------------------------------------------------------------------------------------------

void CXrbBridge::frame_resize(u32 w, u32 h)
{
	psDeviceMode.Width = w;
	psDeviceMode.Height = h;
	psDeviceMode.WindowStyle = rsWindowedBorderless;	// окно с рамкой Windows не даст сделать больше экрана
	Device.Reset(false);
	if (pInput) pInput->GrabInput(false);				// Reset «захватывает» мышь: курсор — Blender
}

// PNG -> разделяемая память. Значения экранные (кривая AgX рендера уже наложена).
// linear: экранные -> линейные (sRGB EOTF): Blender 4.2+ сам применяет вид сцены
bool CXrbBridge::grab(LPCSTR file, xrb_json_writer& w)
{
	static IWICImagingFactory* wic = nullptr;
	if (!wic) CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&wic));
	wchar_t path[MAX_PATH * 2] = {};
	MultiByteToWideChar(CP_ACP, 0, file, -1, path, MAX_PATH * 2 - 1);

	IWICBitmapDecoder* dec = nullptr; IWICBitmapFrameDecode* src = nullptr; IWICFormatConverter* conv = nullptr;
	UINT W = 0, H = 0;
	xr_vector<u8> px;
	const bool ok = wic
		&& SUCCEEDED(wic->CreateDecoderFromFilename(path, nullptr, GENERIC_READ, WICDecodeMetadataCacheOnDemand, &dec))
		&& SUCCEEDED(dec->GetFrame(0, &src)) && SUCCEEDED(src->GetSize(&W, &H))
		&& SUCCEEDED(wic->CreateFormatConverter(&conv))
		&& SUCCEEDED(conv->Initialize(src, GUID_WICPixelFormat32bppRGBA, WICBitmapDitherTypeNone, nullptr, 0, WICBitmapPaletteTypeCustom))
		&& (px.resize(size_t(W) * H * 4), SUCCEEDED(conv->CopyPixels(nullptr, W * 4, UINT(px.size()), px.data())));
	if (conv) conv->Release();
	if (src) src->Release();
	if (dec) dec->Release();
	if (!ok) { w.b("ok", false).s("error", "renderer returned no screenshot"); return false; }

	float lut[256];
	for (int i = 0; i < 256; ++i)
	{
		const float v = i / 255.f;
		lut[i] = !m_frame.linear ? v : (v <= 0.04045f) ? v / 12.92f : powf((v + 0.055f) / 1.055f, 2.4f);
	}
	float* dst = m_shm.begin(W, H);
	if (!dst) { w.b("ok", false).s("error", "shared memory"); return false; }
	for (u32 y = 0; y < H; ++y)
	{
		const u8* row = px.data() + size_t(H - 1 - y) * W * 4;		// снизу вверх
		float* o = dst + size_t(y) * W * 4;
		for (u32 x = 0; x < W; ++x, row += 4, o += 4)
		{
			o[0] = lut[row[0]]; o[1] = lut[row[1]]; o[2] = lut[row[2]]; o[3] = 1.f;
		}
	}
	const float ms = float(timeGetTime() - m_frame.t_start);
	const u32 buf = m_shm.end(ms);
	w.b("ok", true).s("shm", m_shm.name()).i("buf", int(buf)).i("w", int(W)).i("h", int(H))
	 .i("seq", int(m_shm.seq())).n("ms", ms).i("frame", int(Device.dwFrame));
	return true;
}
