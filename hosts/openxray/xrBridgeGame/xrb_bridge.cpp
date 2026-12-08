#include "stdafx.h"
#include "xrb_bridge.h"
#include "xrb_game.h"
#include "common/xrb_bake.h"		// bake.hemi: hemi/солнце в вершины статики (как xrLC)

#include "xrEngine/Render.h"
#include "xrEngine/Environment.h"
#include "xrEngine/IGame_Persistent.h"
#include "xrEngine/IGame_Level.h"
#include "xrEngine/XR_IOConsole.h"
#include "xrEngine/xr_ioc_cmd.h"

CXrbBridge*	g_xrb = 0;

#define XRB_ENGINE_NAME		"openxray"

// renderer_r2a | renderer_r2 | renderer_r2.5 | renderer_r3 | renderer_r4 (xrRender_R4, DX11) | renderer_rgl (xrRender_GL)
static LPCSTR renderer_name()
{
	LPCSTR t = Console ? Console->GetToken("renderer") : 0;
	if (t && !strncmp(t, "renderer_", 9)) return t + 9;
	return t ? t : "?";
}

// окно движка (SDL) скрыто: ищем окна SDL своего процесса (заголовки SDL в мост не тянем). Только класс SDL_app:
// окна BugTrap (отчёт о падении) и прочие диалоги должны оставаться видимыми
static BOOL CALLBACK xrb_hide_window(HWND wnd, LPARAM)
{
	DWORD pid = 0;
	GetWindowThreadProcessId(wnd, &pid);
	if (pid != GetCurrentProcessId() || !IsWindowVisible(wnd)) return TRUE;
	char cls[64] = {};
	GetClassNameA(wnd, cls, sizeof(cls));
	if (!strcmp(cls, "SDL_app")) ShowWindow(wnd, SW_HIDE);
	return TRUE;
}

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
	: m_show_window(strstr(Core.Params, "-xrb_show") != 0), m_quit(false),
	  m_cam_set(false), m_cam_fov(67.5f), m_cam_near(0.2f), m_cam_far(300.f),
	  m_env_time_set(false), m_env_time_sec(12.f * 3600.f), m_env_time_factor(0.f),
	  m_rev(0)
{
	m_cam_pos.set(0, 2, 0); m_cam_dir.set(0, 0, 1); m_cam_up.set(0, 1, 0);
	m_frame.active = false;
	m_env_weather = "default";

	unsigned short port = param_port();
	string64 prefix; sprintf_s(prefix, sizeof(prefix), "xrb_%u", (u32)port);
	m_shm.set_prefix(prefix);

	if (m_srv.start(port))	Msg("* [xrb] listening on 127.0.0.1:%u", (u32)port);
	else					Msg("! [xrb] can't listen on 127.0.0.1:%u", (u32)port);

	Device.seqFrame.Add		(this, REG_PRIORITY_HIGH + 2);
	Device.seqRender.Add	(this, REG_PRIORITY_LOW);		// после IGame_Level::OnRender (кадр уровня готов)
}

CXrbBridge::~CXrbBridge()
{
	Device.seqFrame.Remove	(this);
	Device.seqRender.Remove	(this);
	objects_clear			();
	m_srv.stop				();
}

bool CXrbBridge::level_ready() const
{
	return g_pGameLevel && g_pGameLevel->bReady;
}

// Рендер (OnFrame) уже поставил в seqParallel задачи этого кадра (трава, HOM) с указателями уровня; уровень
// меняется позже в том же кадре (Event: disconnect/start), при перезагрузке той же подставки указатели висячие.
// Задачи выполняются после seqFrame (TaskScheduler) — выкидываем их: один кадр без пересчёта травы ничего не стоит.
static void xrb_drop_parallel()
{
	Device.seqParallel.clear();
}

void CXrbBridge::on_level_loaded()
{
	xrb_drop_parallel();
	++m_loads;
	apply_env();
}

void CXrbBridge::on_level_unload()
{
	xrb_drop_parallel();
	objects_clear();
}

void CXrbBridge::objects_clear()
{
	m_lights.clear();
	for (objects_t::iterator it = m_objects.begin(); it != m_objects.end(); ++it)
		xr_delete(it->second);
	m_objects.clear();
}

// ---------------------------------------------------------------------------------------------

void CXrbBridge::OnFrame()
{
	// хост работает в фоне: окно скрыто, но движок считает себя активным (иначе DoRender не рисует)
	if (!m_show_window && (Device.dwFrame < 600 || (Device.dwFrame & 63) == 0))
		EnumWindows(xrb_hide_window, 0);
	Device.b_is_Active = true;

	xrb_server::message* m;
	while ((m = m_srv.pop()) != 0)
	{
		dispatch(m);
		xrb_server::free_message(m);
	}

	if (level_ready())
	{
		apply_camera();
		if (m_env_time_set) g_pGamePersistent->Environment().SetGameTime(m_env_time_sec, m_env_time_factor);
	}

	if (m_quit) { m_quit = false; Console->Execute("quit"); }
}

// Снимок: в OnRender (seqRender, после кадра уровня, до интерфейса и Present) — Render->Screenshot с режимом
// SM_FOR_MEMORY (правка 0001): {w, h, пиксели BGRX сверху вниз}. Кадр, в котором поменяли размер, пропускаем.
void CXrbBridge::frame_capture()
{
	if (!m_frame.active) return;
	if (Device.dwFrame < m_frame.target_frame) return;
	// ждём Reset; если размер так и не совпал (окно не дали) — снимаем как есть
	const bool size_ok = (Device.dwWidth == m_frame.w && Device.dwHeight == m_frame.h);
	if (!size_ok && Device.dwFrame < m_frame.target_frame + 10) return;
	if (!level_ready()) return;

	m_ss.clear();
	GEnv.Render->Screenshot(IRender::ScreenshotMode(XRB_SM_FOR_MEMORY), (pcstr)&m_ss);

	xrb_json_writer w;
	w.i("id", m_frame.id);
	grab(w);
	m_frame.active = false;
	reply(w);
}

void CXrbBridge::OnRender()
{
	frame_capture();
}

// ---------------------------------------------------------------------------------------------

void CXrbBridge::reply(xrb_json_writer& w)
{
	m_srv.send_line(w.line());
}

void CXrbBridge::reply_error(int id, LPCSTR text)
{
	if (id < 0) { Msg("! [xrb] %s", text); return; }
	xrb_json_writer w;
	w.i("id", id).b("ok", false).s("error", text);
	reply(w);
}

static void to_matrix(const float* m, Fmatrix& M)
{
	M._11 = m[0];  M._12 = m[1];  M._13 = m[2];  M._14 = m[3];
	M._21 = m[4];  M._22 = m[5];  M._23 = m[6];  M._24 = m[7];
	M._31 = m[8];  M._32 = m[9];  M._33 = m[10]; M._34 = m[11];
	M._41 = m[12]; M._42 = m[13]; M._43 = m[14]; M._44 = m[15];
}

void CXrbBridge::dispatch(xrb_server::message* m)
{
	xrb_json j;
	if (!j.parse(m->json)) { reply_error(-1, "bad json"); return; }
	const char*	cmd	= j.str("cmd");
	int			id	= j.has("id") ? int(j.num("id")) : -1;

	if (!xr_strcmp(cmd, "hello"))
	{
		xrb_json_writer w;
		w.i("id", id).b("ok", true).s("engine", XRB_ENGINE_NAME).i("proto", XRB_PROTO_VERSION)
		 .s("renderer", renderer_name()).s("level", level_ready() ? g_pGameLevel->name().c_str() : "");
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
		 .i("w", int(Device.dwWidth)).i("h", int(Device.dwHeight)).i("objects", int(m_objects.size())).i("loads", int(m_loads));
		if (level_ready())
		{
			// габариты уровня (CForm) — аддон ставит по ним камеру
			const Fbox& B = g_pGameLevel->ObjectSpace.GetBoundingVolume();
			float b[6] = { B.vMin.x, B.vMin.y, B.vMin.z, B.vMax.x, B.vMax.y, B.vMax.z };
			w.nums("bbox", b, 6);
		}
		reply(w);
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
		m_cam_set	= true;
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
	}
	else if (!xr_strcmp(cmd, "env"))
	{
		if (j.has("weather"))	m_env_weather = j.str("weather");
		if (j.has("time"))		{ m_env_time_sec = float(j.num("time")) * 3600.f; m_env_time_set = true; }
		if (j.has("time_factor")) m_env_time_factor = float(j.num("time_factor"));
		apply_env();
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
	}
	else if (!xr_strcmp(cmd, "frame"))
	{
		if (m_frame.active) reply_error(m_frame.id, "superseded");
		u32 w = u32(j.num("w", Device.dwWidth)), h = u32(j.num("h", Device.dwHeight));
		clamp(w, u32(16), u32(8192)); clamp(h, u32(16), u32(8192));
		u32 settle = u32(j.num("settle", 1));
		m_frame.active			= true;
		m_frame.id				= id;
		m_frame.w				= w;
		m_frame.h				= h;
		m_frame.gamma			= j.num("gamma", 1) != 0;
		m_frame.linear			= j.num("linear", 0) != 0;
		m_frame.t_start			= timeGetTime();
		m_frame.target_frame	= Device.dwFrame + (settle ? settle - 1 : 0);
		if (w != Device.dwWidth || h != Device.dwHeight)
		{
			frame_resize(w, h);
			m_frame.target_frame = Device.dwFrame + 1 + settle;
		}
	}
	else if (!xr_strcmp(cmd, "object.put"))
	{
		if (!level_ready())		{ reply_error(id, "no level"); return; }
		if (!m->data)			{ reply_error(id, "no data"); return; }
		u32 oid = u32(j.num("oid"));
		objects_t::iterator it = m_objects.find(oid);
		if (it != m_objects.end()) { xr_delete(it->second); m_objects.erase(it); }

		// аддон только что записал текстуры в gamedata — файловая система движка кэширует список файлов
		if (j.num("rescan", 0) != 0)
		{
			FS_Path* P = FS.get_path("$game_textures$");
			if (P) { P->m_Flags.set(FS_Path::flNeedRescan, TRUE); FS.rescan_pathes(); }
		}
		CXrbObject* O = xr_new<CXrbObject>(oid);
		float xf[16];
		Fmatrix M; M.identity();
		if (j.arr("xform", xf, 16) == 16) to_matrix(xf, M);
		O->renderable.xform = M;
		// уникальное имя ревизии: ModelPool кэширует визуалы по имени
		string128 name; sprintf_s(name, sizeof(name), "xrb\\o%u_r%u", oid, ++m_rev);
		if (!O->create(name, m->data, m->data_size))
		{
			xr_delete(O);
			reply_error(id, "model_Create failed");
			return;
		}
		m_objects[oid] = O;
		xrb_json_writer w; w.i("id", id).b("ok", true); reply(w);
	}
	else if (!xr_strcmp(cmd, "object.xform"))
	{
		objects_t::iterator it = m_objects.find(u32(j.num("oid")));
		float xf[16];
		if (it != m_objects.end() && j.arr("xform", xf, 16) == 16)
		{
			Fmatrix M; to_matrix(xf, M);
			it->second->set_xform(M);
		}
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", it != m_objects.end()); reply(w); }
	}
	else if (!xr_strcmp(cmd, "object.remove"))
	{
		objects_t::iterator it = m_objects.find(u32(j.num("oid")));
		if (it != m_objects.end()) { xr_delete(it->second); m_objects.erase(it); }
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
	}
	else if (!xr_strcmp(cmd, "light.put"))
	{
		if (!level_ready()) { reply_error(id, "no level"); return; }
		u32 lid = u32(j.num("lid"));
		ref_light& L = m_lights[lid];
		if (!L) L = GEnv.Render->light_create();
		LPCSTR t = j.str("type", "point");
		L->set_type		(!xr_strcmp(t, "spot") ? IRender_Light::SPOT : IRender_Light::POINT);
		float v[3];
		Fvector P, D; P.set(0, 0, 0); D.set(0, -1, 0);
		if (j.arr("pos", v, 3) == 3) P.set(v[0], v[1], v[2]);
		if (j.arr("dir", v, 3) == 3) D.set(v[0], v[1], v[2]);
		D.normalize_safe();
		Fvector R; R.set(1, 0, 0);
		if (_abs(D.dotproduct(R)) > 0.99f) R.set(0, 0, 1);
		Fvector U; U.crossproduct(D, R).normalize_safe(); R.crossproduct(U, D).normalize_safe();
		Fcolor C; C.set(1, 1, 1, 1);
		if (j.arr("color", v, 3) == 3) C.set(v[0], v[1], v[2], 1);
		L->set_position	(P);
		L->set_rotation	(D, R);
		L->set_color	(C);
		L->set_range	(float(j.num("range", 10)));
		L->set_cone		(float(j.num("cone", PI_DIV_3)));
		L->set_shadow	(j.num("shadow", 1) != 0);
		L->set_active	(true);
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
	}
	else if (!xr_strcmp(cmd, "sun"))
	{
		// {"dir":[x,y,z], "color":[r,g,b]} — солнце из Blender; {"off":1} — снова из погоды
		float v[3];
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
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
	}
	else if (!xr_strcmp(cmd, "light.remove"))
	{
		m_lights.erase(u32(j.num("lid")));
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
	}
	else if (!xr_strcmp(cmd, "scene.clear"))
	{
		objects_clear();
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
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
		// настройки графики с depend="vid" применяются пересозданием устройства, как в меню игры
		Device.Reset(false);
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
	}
	else if (!xr_strcmp(cmd, "bake.hemi"))
	{
		// hemi и солнце в вершины статики подставки (как xrLC), затем аддон перезагружает уровень (stage)
		if (!level_ready()) { reply_error(id, "no level"); return; }
		Fvector sun_to; const Fvector* ps = 0;
		if (j.num("sun", 1) != 0)
		{
			if (m_sun_set) sun_to.invert(m_sun_dir);		// m_sun_dir — куда светит
			else sun_to.invert(g_pGamePersistent->Environment().CurrentEnv.sun_dir);
			sun_to.normalize_safe(); ps = &sun_to;
		}
		xrb_bake_result r = xrb_bake_hemi(int(j.num("quality", 1)), int(j.num("samples", 1)), ps, int(j.num("from", 0)));
		if (r.error) { reply_error(id, r.error); return; }
		Msg("* [xrb] bake.hemi: %d vertices (%d buffers), %.1f s", r.vertices, r.buffers, r.seconds);
		xrb_json_writer w; w.i("id", id).b("ok", true).i("vertices", r.vertices).n("seconds", r.seconds); reply(w);
	}
	else if (!xr_strcmp(cmd, "quit"))
	{
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true); reply(w); }
		m_quit = true;
	}
	else
	{
		string256 t; sprintf_s(t, sizeof(t), "unknown cmd '%s'", cmd);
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
}

// после CEnvironment::OnFrame (из CXrbPersistent::OnFrame) и до рендера: CLight_DB::Update берёт солнце из CurrentEnv
void CXrbBridge::env_override()
{
	if (!m_sun_set || !g_pGamePersistent) return;
	CEnvDescriptor& E = g_pGamePersistent->Environment().CurrentEnv;
	E.sun_dir.set(m_sun_dir);
	E.sun_color.set(m_sun_color);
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
	// окно: размер буфера кадра — psDeviceMode (CRenderDevice::UpdateWindowProps, SelectResolution)
	psDeviceMode.Width = w;
	psDeviceMode.Height = h;
	psDeviceMode.WindowStyle = rsWindowed;
	Device.Reset(false);
}

// гамма-рампа игры, как CGammaControl::GenLUT (в окне D3D9/DXGI её нет — применяем сами)
static void gamma_lut(float lut[256])
{
	float mn, mx;
	float g = Console->GetFloat("rs_c_gamma", mn, mx);
	float b = Console->GetFloat("rs_c_brightness", mn, mx);
	float c = Console->GetFloat("rs_c_contrast", mn, mx);
	float og = 1.f / (g + EPS);
	float B = b / 2.f, C = c / 2.f;
	for (int i = 0; i < 256; ++i)
	{
		float v = (C + .5f) * powf(i / 255.f, og) * 65535.f + (B - 0.5f) * 32768.f - C * 32768.f + 16384.f;
		clamp(v, 0.f, 65535.f);
		lut[i] = v / 65535.f;
	}
}

bool CXrbBridge::grab(xrb_json_writer& w)
{
	if (m_ss.size() < 8) { w.b("ok", false).s("error", "renderer returned no screenshot"); return true; }
	const u8* p = m_ss.pointer();
	u32 SW = *(const u32*)p, SH = *(const u32*)(p + 4);
	if (m_ss.size() < 8 + SW * SH * 4) { w.b("ok", false).s("error", "screenshot is truncated"); return true; }
	const u8* px = p + 8;

	float lut[256];
	if (m_frame.gamma) gamma_lut(lut);
	else for (int i = 0; i < 256; ++i) lut[i] = i / 255.f;
	// linear: экранные значения -> линейные (sRGB EOTF): Blender 4.2+ сам применяет вид сцены
	if (m_frame.linear)
		for (int i = 0; i < 256; ++i)
		{
			float v = lut[i];
			lut[i] = (v <= 0.04045f) ? v / 12.92f : powf((v + 0.055f) / 1.055f, 2.4f);
		}

	// выдаём запрошенную ширину: при более широком буфере — середину
	u32 W = (SW > m_frame.w && SH == m_frame.h) ? m_frame.w : SW, H = SH;
	u32 x0 = (SW - W) / 2;
	float* dst = m_shm.begin(W, H);
	if (!dst) { w.b("ok", false).s("error", "shared memory"); return true; }
	for (u32 y = 0; y < H; ++y)
	{
		const u8* row = px + ((H - 1 - y) * SW + x0) * 4;		// снизу вверх; пиксель — B, G, R, X
		float* o = dst + y * W * 4;
		for (u32 x = 0; x < W; ++x, row += 4, o += 4)
		{
			o[0] = lut[row[2]];
			o[1] = lut[row[1]];
			o[2] = lut[row[0]];
			o[3] = 1.f;
		}
	}

	float ms = float(timeGetTime() - m_frame.t_start);
	u32 buf = m_shm.end(ms);
	w.b("ok", true).s("shm", m_shm.name()).i("buf", int(buf)).i("w", int(W)).i("h", int(H))
	 .i("seq", int(m_shm.seq())).n("ms", ms).i("frame", int(Device.dwFrame));
	return true;
}
