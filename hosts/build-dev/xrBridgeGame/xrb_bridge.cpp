#include "xrb_bridge.h"
#include "xrb_game.h"
#include <dbghelp.h>
#pragma comment(lib, "dbghelp.lib")

CXrbBridge*			g_xrb = 0;
static WNDPROC		s_wndproc = 0;

static bool arg(LPCSTR key)	{ return strstr(GetCommandLine(), key) != 0; }

// ---------------------------------------------------------------------------------------------
// Окно: движок рисует только пока активен (Device.bActive), а хост работает в фоне и без окна на экране.

static LRESULT CALLBACK xrb_wndproc(HWND h, UINT m, WPARAM w, LPARAM l)
{
	if (m == WM_ACTIVATE)				{ Device.bActive = TRUE; return 0; }
	if (m == WM_CLOSE)					{ PostQuitMessage(0); return 0; }
	if (g_xrb && !g_xrb->m_show)
	{
		if (m == WM_WINDOWPOSCHANGING)	{ WINDOWPOS* P = (WINDOWPOS*)l; P->flags = (P->flags & ~SWP_SHOWWINDOW) | SWP_NOACTIVATE; }
		if (m == WM_STYLECHANGING && int(w) == GWL_STYLE)	{ ((STYLESTRUCT*)l)->styleNew &= ~WS_VISIBLE; return 0; }
	}
	return CallWindowProc(s_wndproc, h, m, w, l);
}

// Место падения с именами из .pdb: стек, который пишет движок, на современной Windows недостоверен.
static LONG CALLBACK xrb_crash_log(EXCEPTION_POINTERS* X)
{
	static LONG once = 0;
	DWORD code = X->ExceptionRecord->ExceptionCode;
	if ((code != EXCEPTION_ACCESS_VIOLATION && code != EXCEPTION_STACK_OVERFLOW && code != EXCEPTION_ILLEGAL_INSTRUCTION) ||
		InterlockedExchange(&once, 1)) return EXCEPTION_CONTINUE_SEARCH;
	HANDLE P = GetCurrentProcess();
	SymSetOptions(SYMOPT_UNDNAME | SYMOPT_LOAD_LINES | SYMOPT_DEFERRED_LOADS);
	SymCleanup(P);							// движок мог открыть dbghelp раньше, без наших модулей
	char dir[MAX_PATH]; GetModuleFileName(0, dir, MAX_PATH); if (strrchr(dir, '\\')) *strrchr(dir, '\\') = 0;
	SymInitialize(P, dir, TRUE);
	Msg("! [xrb] modules: exe %08x", DWORD(GetModuleHandle(0)));
	Msg("! [xrb] exception %08x, access %08x", code, X->ExceptionRecord->NumberParameters > 1 ? DWORD(X->ExceptionRecord->ExceptionInformation[1]) : 0);
	CONTEXT C = *X->ContextRecord;
	STACKFRAME64 F; ZeroMemory(&F, sizeof(F));
	F.AddrPC.Offset = C.Eip; F.AddrFrame.Offset = C.Ebp; F.AddrStack.Offset = C.Esp;
	F.AddrPC.Mode = F.AddrFrame.Mode = F.AddrStack.Mode = AddrModeFlat;
	for (int i = 0; i < 24 && StackWalk64(IMAGE_FILE_MACHINE_I386, P, GetCurrentThread(), &F, &C, 0, SymFunctionTableAccess64, SymGetModuleBase64, 0) && F.AddrPC.Offset; ++i)
	{
		char buf[sizeof(SYMBOL_INFO) + 256]; SYMBOL_INFO* S = (SYMBOL_INFO*)buf; ZeroMemory(buf, sizeof(buf));
		S->SizeOfStruct = sizeof(SYMBOL_INFO); S->MaxNameLen = 255;
		IMAGEHLP_LINE64 L; ZeroMemory(&L, sizeof(L)); L.SizeOfStruct = sizeof(L); DWORD d; DWORD64 dd;
		bool n = SymFromAddr(P, F.AddrPC.Offset, &dd, S) != 0, l = SymGetLineFromAddr64(P, F.AddrPC.Offset, &d, &L) != 0;
		Msg("! [xrb]   %08x %s %s:%d", DWORD(F.AddrPC.Offset), n ? S->Name : "?", l ? L.FileName : "", l ? int(L.LineNumber) : 0);
	}
	return EXCEPTION_CONTINUE_SEARCH;
}

#if XRB_DATE >= 20020410
// постобработка движка (CRenderTarget): сам CRender::Render на эту дату выключает её нулями
static float s_blur = 0.f, s_gray = 0.f;
#endif

// с марта 2003 журнал копится в памяти: перед TerminateProcess его надо записать самим
static void xrb_flush_log()
{
#if XRB_DATE >= 20030305
	FlushLog();
#endif
}

void xrb_attach()
{
#if XRB_DATE >= 20020410
	CMD4(CCC_Float,		"xrb_blur",		&s_blur,	0.f, 1.f);
	CMD4(CCC_Float,		"xrb_gray",		&s_gray,	0.f, 1.f);
#endif
	AddVectoredExceptionHandler(1, xrb_crash_log);
	g_xrb				= new CXrbBridge();
	s_wndproc			= (WNDPROC)SetWindowLong(Device.m_hWnd, GWL_WNDPROC, (LONG)xrb_wndproc);
	Device.bActive		= TRUE;
	Device.seqFrame.Add	(g_xrb, REG_PRIORITY_HIGH + 2000);		// раньше CApplication
}

CXrbBridge::CXrbBridge()
	: m_show(arg("-xrb_show")), m_started(false), m_quit(false), m_loads(0),
	  m_cam_fov(67.5f), m_cam_near(0.2f), m_cam_far(300.f), m_ambient(255),
	  m_rt(0), m_ds(0), m_sys(0), m_rt_w(0), m_rt_h(0), m_post_ready(false), m_sun(false), m_sun_handle(-1), m_light_count(0)
{
	m_cam_pos.set(0, 2, 0); m_cam_dir.set(0, 0, 1); m_cam_up.set(0, 1, 0);
	ZeroMemory(&m_frame, sizeof(m_frame));
}

// ---------------------------------------------------------------------------------------------

void CXrbBridge::OnFrame()
{
	if (!m_started)				// первый кадр: устройство готово, движок в цикле
	{
		m_started = true;
		LPCSTR p = strstr(GetCommandLine(), "-xrb_port ");
		unsigned short port = p ? (unsigned short)atoi(p + 10) : 47001;
		char prefix[64]; sprintf(prefix, "xrb_%u", (unsigned)port);
		m_shm.set_prefix(prefix);
		Msg(m_srv.start(port) ? "* [xrb] listening on 127.0.0.1:%d" : "! [xrb] can't listen on 127.0.0.1:%d", int(port));
		XRB_CONSOLE.Hide();
	}

	// кадр снимается в начале следующего, вне BeginScene/EndScene
	if (m_frame.active && m_frame.drawn && Device.dwFrame > m_frame.target)
	{
		xrb_json_writer w; w.i("id", m_frame.id);
		grab(w);
		m_frame.active = false;
		reply(w);
	}

#if XRB_DATE >= 20030225
	// Windows отобрала устройство: движок создал бы новое и упал (на нём нет целей кадра моста). Выходим сразу — аддон
	// запустит хост ещё раз
	HRESULT lost = HW.pDevice->TestCooperativeLevel();
	if (FAILED(lost))
	{
		Msg("! [xrb] device lost (%08x), exit", DWORD(lost));
		xrb_flush_log();
		TerminateProcess(GetCurrentProcess(), 2);
	}
#endif

	xrb_server::message* m;
	while ((m = m_srv.pop()) != 0) { dispatch(m); xrb_server::free_message(m); }

	if (m_quit)
	{
		// CRenderDevice::Run на выходе удаляет критическую секцию, которую второй поток ещё отпускает (падение):
		// уровень выгружен, остальное освободит система
		unload_level();
		Msg("* [xrb] exit");
		xrb_flush_log();
		TerminateProcess(GetCurrentProcess(), 0);
	}

	if (g_xrb_level)
	{
		if (m_rt)
		{
			CHK_DX(xrb_set_rt(m_rt, m_ds));
#if XRB_DATE >= 20020726			// CRender::Render сам ставит «основную» цель в начале и в конце кадра
			if (!m_base_rt) { m_base_rt = HW.pBaseRT; m_base_ds = HW.pBaseZB; }
			HW.pBaseRT = m_rt; HW.pBaseZB = m_ds;
			XRB_CACHE_RT = m_rt; XRB_CACHE.pZB = m_ds;
#endif
			// движок чистит только глубину: кадр закрывает небо. Купол 1097 ниже горизонта кончается — там цвет тумана
			CHK_DX(HW.pDevice->Clear(0, 0, D3DCLEAR_TARGET, xrb_fog(g_xrb_level->env()), 0, 0));
			Device.dwWidth = m_rt_w; Device.dwHeight = m_rt_h;
			Device.fWidth_2 = float(m_rt_w) / 2; Device.fHeight_2 = float(m_rt_h) / 2;
		}
		apply_camera();
		m_frame.drawn = true;
	}
}

#if XRB_DATE < 20020307

static bool shader_known(LPCSTR name)
{
	for (DWORD i = 0; i < Device.Shader.shaders.size(); ++i)
		if (0 == strcmp(Device.Shader.shaders[i]->cName, name)) return true;
	return false;
}
// менеджер сравнивает шейдеры по адресу — не оставлять ему удалённый
static void shaders_forget()	{ Device.Shader.SetNULL(); }

#else

static bool shader_known(LPCSTR name)	{ return XRB_BLENDERS.find(LPSTR(name)) != XRB_BLENDERS.end(); }
static void shaders_forget()			{ XRB_CACHE.Invalidate(); }

#endif

// ---------------------------------------------------------------------------------------------
// Уровень

// Карты освещения всех уровней зовутся одинаково (L#1, L#2…), а движок держит текстуры по имени до выхода: в игре
// уровень один на запуск. Поэтому текстуры из папки уровня отпускаются вместе с ним и читаются заново для следующего.
static void level_textures(bool load)
{
#if XRB_DATE < 20020307
	for (DWORD i = 0; i < Device.Shader.textures.size(); ++i)
	{
		CTexture* T = Device.Shader.textures[i];
		LPCSTR name = T->cName;
		bool used = T->dwRefCount != 0;
#else
	for (auto i = XRB_TEXTURES.begin(); i != XRB_TEXTURES.end(); ++i)
	{
		CTexture* T = i->second;
		LPCSTR name = i->first;
		bool used = T->dwReference != 0;
#endif
		FILE_NAME fn;
		if (strchr(name, '$') || !xrb_exist(fn, XRB_LEVEL_DIR, name, ".dds")) continue;
		if (!load)					T->Unload();
		else if (used && !T->pSurface)
#if XRB_DATE < 20020307 || XRB_DATE >= 20030722
			T->Load();
#else
			T->Load(name);
#endif
	}
}

// Карты освещения прошлого запекания (xrb\\lm_*): моделей на них уже нет, а движок держал бы их до выхода
static void lightmaps_unload()
{
#if XRB_DATE < 20020307
	for (DWORD i = 0; i < Device.Shader.textures.size(); ++i)
	{
		CTexture* T = Device.Shader.textures[i];
		if (0 == strncmp(T->cName, "xrb\\lm_", 7)) T->Unload();
	}
#else
	for (auto i = XRB_TEXTURES.begin(); i != XRB_TEXTURES.end(); ++i)
		if (0 == strncmp(i->first, "xrb\\lm_", 7)) i->second->Unload();
#endif
}

bool CXrbBridge::load_level(LPCSTR name)
{
	// имя проверяется до выгрузки: недогруженный уровень движок удалить не может
	if (pApp->Levels.empty() || (stricmp(name, XRB_STAGE) && pApp->Level_ID(name) < 0)) return false;
	unload_level();
	g_xrb_level = new CXrbLevel();
	g_xrb_level->load(name);
#if XRB_DATE >= 20020726			// цель постобработки создана под размер окна, а нужна под кадр
	m_post_ready = true; post_free();
#endif
	level_textures(true);
	++m_loads;
	lights_rebuild();
	return true;
}

void CXrbBridge::unload_level()
{
	if (!g_xrb_level) return;
	clear();
	m_sun = false; lights_rebuild();
	CXrbLevel* L = g_xrb_level; g_xrb_level = 0;
#if XRB_DATE >= 20020430 && XRB_DATE < 20030722		// с этого дня ~CCreator сам удаляет цель постобработки и считает, что она создана
	if (!m_post_ready) post_make();
	m_post_ready = false;
#endif
	delete L;
	// модели движок тоже помнит по имени, а небо ($Sky) у каждого уровня своё: следующий получил бы небо этого
#if XRB_DATE >= 20030225
	XRB_MODELS.Destroy();
#else
	XRB_MODELS.OnDeviceDestroy();
#endif
	shaders_forget();
	level_textures(false);
	pCreator = 0;						// с июля 2003 — g_pGameLevel
}

void CXrbBridge::env_override(CEnvironment& E, bool stage)
{
#if XRB_DATE >= 20031028
	if (!stage || !E.CurrentWeather) return;
	for (u32 i = 0; i < E.CurrentWeather->size(); ++i)
	{
		(*E.CurrentWeather)[i]->fog_density = 0.f;
		(*E.CurrentWeather)[i]->far_plane = m_cam_far * 1.3f;
#if XRB_DATE >= 20060111			// туман считается от своей дальности
		(*E.CurrentWeather)[i]->fog_distance = m_cam_far * 1.3f;
#endif
	}
	return;
#else
	if (!stage || E.Palette.empty()) return;
	// туман уровня билда сцене Blender не нужен: начало — у дальней плоскости камеры
#endif
#if XRB_DATE >= 20031028
#elif XRB_DATE >= 20030915			// текущую погоду из неё считает CEnvironment::OnFrame
	E.Palette[0].fog_density = 0.f;
	E.Palette[0].far_plane = m_cam_far * 1.3f;
#else
	SEnvDef& D	= E.Palette[0];
	D.Fogness	= 0.f;
	D.Far		= m_cam_far * 1.3f;			// туман начинается с 0.85 от Far
	E.Current	= D;
#endif
}

// как CCameraManager::Update: у X-Ray угол обзора вертикальный, aspect = высота / ширина
void CXrbBridge::apply_camera()
{
	Fvector right; right.crossproduct(m_cam_up, m_cam_dir); right.normalize();
	Fvector up; up.crossproduct(m_cam_dir, right);
	Device.vCameraPosition.set	(m_cam_pos);
	Device.vCameraDirection.set	(m_cam_dir);
	Device.vCameraTop.set		(up);
	Device.vCameraRight.set		(right);
	Device.mView.build_camera_dir(m_cam_pos, m_cam_dir, up);
	Device.fFOV					= m_cam_fov;
	Device.mProject.build_projection(deg2rad(m_cam_fov), float(Device.dwHeight) / float(Device.dwWidth), m_cam_near, m_cam_far);
}

// ---------------------------------------------------------------------------------------------
// Объекты

// чанк OGF (id, размер, данные) в памяти
static const BYTE* find_chunk(const BYTE* p, DWORD size, DWORD id, DWORD& len)
{
	const BYTE* end = p + size;
	while (p + 8 <= end)
	{
		DWORD c = ((DWORD*)p)[0], n = ((DWORD*)p)[1];
		p += 8;
		if (n > DWORD(end - p)) break;
		if (c == id) { len = n; return p; }
		p += n;
	}
	len = 0;
	return 0;
}

// текстура, записанная аддоном после старта движка, — в список файлов движка
static bool texture_known(LPCSTR name)
{
	FILE_NAME fn;
	if (0 == strcmp(name, "$null"))	return true;
	if (strlen(name) > 60)			return false;
	if (xrb_exist(fn, XRB_LEVEL_DIR, name, ".dds") || xrb_exist(fn, XRB_TEXTURES_DIR, name, ".dds"))	return true;
	if (xrb_exist(fn, XRB_LEVEL_DIR, name, ".tga") || xrb_exist(fn, XRB_TEXTURES_DIR, name, ".tga"))	return true;
	{ FILE_NAME file; strconcat(file, name, ".dds"); xrb_path(fn, XRB_TEXTURES_DIR, file); }
	if (GetFileAttributes(fn) == 0xffffffff) return false;
#if XRB_DATE >= 20020531			// файлы теперь с размером и местом в архиве .xrp
	CLocatorAPI::file f; ZeroMemory(&f, sizeof(f));
	f.name = strlwr(XRB_STRDUP(fn)); f.vfs = 0xffffffff;
	XRB_FS.files.insert(f);
#else
	XRB_FS.files.insert(strlwr(XRB_STRDUP(fn)));
#endif
	return true;
}

static bool part_lit = false;				// load_part встретил запечённую часть
#if XRB_DATE >= 20030915
static std::vector<BYTE> part_verts;
#endif

// Запечённый свет (xrb_lc): у каждого билда свои имена шейдеров с картой освещения и со светом в вершинах
static void lit_shader(char* sh)
{
	LPCSTR kind = sh + 8;
#if XRB_DATE < 20020410
	strcpy(sh, !strcmp(kind, "lightmap") ? "default" : !strcmp(kind, "leaf") ? "def_leaf" : "def_vertex");
#else
	strcpy(sh, !strcmp(kind, "lightmap") ? "default" : !strcmp(kind, "leaf") ? "def_shaders\\def_aref_v" : "def_shaders\\def_vertex");
#endif
}

#if XRB_DATE >= 20031017
// Проход дальних моделей билда 1558 (CBlender_Model::Compile): текстура на свет аппаратных ламп. С середины октября
// 2003 его место заняла программа r1_model_def_lq, которая знает только солнце погоды.
class CXrbModel : public IBlender
{
	BOOL			m_aref;
public:
					CXrbModel		(BOOL aref) : m_aref(aref)	{}
	virtual LPCSTR	getComment		()							{ return "blender scene"; }
	virtual BOOL	canBeLMAPped	()							{ return FALSE; }
	virtual void	Compile			(CBlender_Compile& C)
	{
		IBlender::Compile	(C);
		C.PassBegin			();
		C.PassSET_ZB		(TRUE, TRUE);
		C.PassSET_Blend_SET	(m_aref, 200);
		C.PassSET_LightFog	(TRUE, TRUE);
		C.StageBegin		();
		C.StageSET_Color	(D3DTA_TEXTURE, D3DTOP_MODULATE2X, D3DTA_DIFFUSE);
		C.StageSET_Alpha	(D3DTA_TEXTURE, D3DTOP_SELECTARG1, D3DTA_DIFFUSE);
		C.StageSET_TMC		("$base0", "$null", "$null", 0);
		C.StageEnd			();
		C.PassEnd			();
	}
};
static void models_register()
{
	if (shader_known("xrb\\model")) return;
	XRB_BLENDERS.insert(std::make_pair(XRB_STRDUP("xrb\\model"),		(IBlender*)XRB_NEW(CXrbModel)(FALSE)));
	XRB_BLENDERS.insert(std::make_pair(XRB_STRDUP("xrb\\model_aref"),	(IBlender*)XRB_NEW(CXrbModel)(TRUE)));
}
#endif

// Модель аддона — OGF v4 (формат ТЧ): заголовок с рамкой, имя текстуры и шейдера, вершины и индексы те же, что у
// билда. Переписываются номера чанков и заголовок (v3), грузит модель родной Fvisual::Load.
static Fvisual* load_part(const BYTE* data, DWORD size, char* err)
{
	enum { S_HEADER = 1, S_TEXTURE = 2, S_VERTICES = 3, S_INDICES = 4 };
	DWORD nh, nt, nv, ni;
	const BYTE* h = find_chunk(data, size, S_HEADER, nh);
	const BYTE* t = find_chunk(data, size, S_TEXTURE, nt);
	const BYTE* v = find_chunk(data, size, S_VERTICES, nv);
	const BYTE* i = find_chunk(data, size, S_INDICES, ni);
	if (!h || nh < 28 || !t || !v || nv < 8 || !i || ni < 4) { strcpy(err, "bad mesh data"); return 0; }

	char tex[256], sh[256];
	strncpy(tex, (LPCSTR)t, 255); tex[255] = 0;
	strncpy(sh, (LPCSTR)t + strlen((LPCSTR)t) + 1, 255); sh[255] = 0;
	strlwr(sh);
	char* lmap = strchr(tex, ',');						// запечённый свет: «текстура,карта освещения»
	if (lmap) *lmap++ = 0;
	if (0 == strncmp(sh, "xrb_lit\\", 8))	{ lit_shader(sh); part_lit = true; }
#if XRB_DATE >= 20031017			// модели освещает программа с одним солнцем: лампы сцены остались бы не у дел
	else { bool aref = strstr(sh, "aref") != 0; models_register(); strcpy(sh, aref ? "xrb\\model_aref" : "xrb\\model"); }
#endif
	if (!shader_known(sh)) strcpy(sh, strstr(sh, "aref") ? "model_aref" : "model");
	if (!shader_known(sh)) strcpy(sh, "models\\model_aref");	// с мая 2002 (1114) — в папке models
	if (!texture_known(tex)) { sprintf(err, "texture not found: %.100s", tex); return 0; }
	if (lmap && !texture_known(lmap)) { sprintf(err, "texture not found: %.100s", lmap); return 0; }

	std::vector<BYTE> swapped;
	if (lmap)
	{
		if (nv < 8 + ((DWORD*)v)[1] * 28) { strcpy(err, "bad mesh data"); return 0; }
		char both[256];
#if XRB_DATE < 20020410							// до апреля карта освещения и её координаты — первые (xrFlex2OGF)
		sprintf(both, "%.120s,%.120s", lmap, tex);
		swapped.assign(v, v + nv);
		float* f = (float*)&swapped[8];
		for (DWORD k = ((DWORD*)v)[1]; k; --k, f += 7) { std::swap(f[3], f[5]); std::swap(f[4], f[6]); }
		v = &swapped[0];
#elif XRB_DATE < 20041116
		sprintf(both, "%.120s,%.120s", tex, lmap);
#else									// с ноября 2004 (1964) третья — карта полусферы; небо у моста не светит, подойдёт любая
		sprintf(both, "%.80s,%.80s,%.80s", tex, lmap, lmap);
#endif
		strcpy(tex, both);
	}

#if XRB_DATE >= 20030915						// координаты текстур — как их пишет xrLC: распаковывает шейдер
	part_verts.clear();
	if (part_lit)
	{
		swapped.assign(v, v + nv);
		DWORD& fvf = *(DWORD*)&swapped[0];
		DWORD count = ((DWORD*)&swapped[0])[1], stride = D3DXGetFVFVertexSize(fvf);
		if (nv < 8 + count * stride) { strcpy(err, "bad mesh data"); return 0; }
		// с конца октября 2003 координаты текстуры — обычные, а карты освещения — во втором наборе (r1_common.h);
		// шейдеры 2217 снова распаковывают и те и другие
		const float pack = XRB_DATE >= 20031028 && XRB_DATE < 20050727 ? 1.f : 1024.f;
		if (XRB_DATE >= 20031017 || lmap || !strstr(sh, "aref"))	// листва до октября рисуется без шейдера, ей нужны обычные
			for (DWORD k = 0; k < count; ++k)
			{
				float* uv = (float*)&swapped[8 + k * stride + stride - (lmap ? 16 : 8)];
				uv[0] *= pack; uv[1] *= pack;
				if (lmap) { uv[2] *= 32768.f; uv[3] *= 32768.f; }
			}
		if (lmap && XRB_DATE < 20031028) fvf = D3DFVF_XYZ | D3DFVF_TEX1 | D3DFVF_TEXCOORDSIZE4(0);
		v = &swapped[0];
		part_verts.assign(swapped.begin() + 8, swapped.end());
	}
#endif

	CFS_Memory F;
	xrb_ogf_header	(F, MT_NORMAL, *(const ogf_bbox*)(h + 4));
	F.open_chunk	(OGF_TEXTURE); F.WstringZ(tex); F.WstringZ(sh); F.close_chunk();
	F.write_chunk	(OGF_VERTICES, (void*)v, nv);
	F.write_chunk	(OGF_INDICES, (void*)i, ni);

	CStream S(F.pointer(), F.size());
	Fvisual* V = (Fvisual*)XRB_MODELS.Instance_Create(MT_NORMAL);
	V->Load(0, &S, 0);
	return V;
}

bool CXrbBridge::put_mesh(xrb_object* O, const BYTE* data, DWORD size, char* err)
{
	if (m_objects.empty()) lightmaps_unload();
	enum { S_CHILDREN = 9 };
	DWORD nc; const BYTE* c = find_chunk(data, size, S_CHILDREN, nc);
	for (DWORD k = 0; ; ++k)
	{
		const BYTE* p = data; DWORD n = size;
		if (c)			{ p = find_chunk(c, nc, k, n); if (!p) break; }
		else if (k)		break;
		part_lit = false;
		Fvisual* V = load_part(p, n, err);
		if (!V) return false;
		O->lit = part_lit;
		xrb_part P; P.V = V; P.radius = V->bv_Radius;
#if XRB_DATE >= 20030915
		P.lit = part_verts;
#endif
		O->parts.push_back(P);
	}
	return true;
}

void CXrbBridge::put_xform(xrb_object* O, const Fmatrix& M)
{
	O->xform = M;
	float sx = M._11 * M._11 + M._12 * M._12 + M._13 * M._13;
	float sy = M._21 * M._21 + M._22 * M._22 + M._23 * M._23;
	float sz = M._31 * M._31 + M._32 * M._32 + M._33 * M._33;
	float s = sx > sy ? sx : sy; if (sz > s) s = sz; s = sqrtf(s);
	// рендер выбирает лампы и отсекает мелкое по радиусу модели без учёта масштаба матрицы
	for (size_t i = 0; i < O->parts.size(); ++i) O->parts[i].V->bv_Radius = O->parts[i].radius * s;
#if XRB_DATE >= 20030915
	for (size_t i = 0; i < O->parts.size(); ++i)
	{
		std::vector<BYTE> world = O->parts[i].lit;
		if (world.empty()) continue;
		auto& G = O->parts[i].V->XRB_GEOM;
		for (size_t k = 0; k + G->vb_stride <= world.size(); k += G->vb_stride)
		{
			Fvector P; memcpy(&P, &world[k], sizeof(P));
			M.transform_tiny(P);
			memcpy(&world[k], &P, sizeof(P));
		}
		void* p = 0;
		CHK_DX(G->vb->Lock(0, 0, &p, 0));
		if (p) { memcpy(p, &world[0], world.size()); G->vb->Unlock(); }
	}
#endif
}

void CXrbBridge::destroy(xrb_object* O)
{
	shaders_forget();
	for (size_t i = 0; i < O->parts.size(); ++i) { O->parts[i].V->Release(); xrb_delete(O->parts[i].V); }
#if XRB_DATE >= 20020813
	delete O->lamps;
#endif
	delete O;
}

void CXrbBridge::clear()
{
	for (objects_t::iterator i = m_objects.begin(); i != m_objects.end(); ++i) destroy(i->second);
	m_objects.clear();
	m_lights.clear();
	lights_rebuild();
}

#if XRB_DATE >= 20020813			// лампы — у моделей (CXrbLit): мост хранит их у себя

static std::vector<xrLIGHT> s_lamps;

static int light_add(const xrLIGHT& L)	{ s_lamps.push_back(L); return int(s_lamps.size()) - 1; }
static void lights_cut(int)				{ s_lamps.clear(); }

#elif XRB_DATE >= 20020726			// динамических источников больше нет: лампы моста — в конце списка ламп уровня

static int light_add(const xrLIGHT& L)
{
	CLightDB_Static& C = XRB_RENDER.L_DB;
	int n = int(C.Lights.size());
	C.Lights.push_back(L); C.Enabled.push_back(FALSE); C.Distance.push_back(0);
	CHK_DX(HW.pDevice->SetLight(n, C.Lights[n].d3d()));
	return n;
}

static void lights_cut(int count)
{
	CLightDB_Static& C = XRB_RENDER.L_DB;
	C.UnselectAll();
	size_t n = C.Lights.size() - count;
	C.Lights.resize(n); C.Enabled.resize(n); C.Distance.resize(n);
}

#else

static int light_add(xrLIGHT& L)	{ return XRB_RENDER.Lights.Add(L); }

static void lights_cut(int count)
{
	XRB_RENDER.Lights.UnselectAll();
	while (count) XRB_RENDER.Lights.Remove(--count);
}

#endif

#if XRB_DATE >= 20020813

// Кто освещает модель: солнце и до восьми самых заметных в её точке ламп
static CXrbLit* lamps_of(xrb_object* O, float ambient)
{
	static CXrbLit *s_dark = new CXrbLit(), *s_all = new CXrbLit();		// запечённым моделям свет не нужен
	if (O->lit) return s_dark;
	CXrbLit* D = s_all;
	if (s_lamps.size() > 8) { if (!O->lamps) O->lamps = new CXrbLit(); D = O->lamps; }
	D->reset(ambient);

	Fbox B; B.invalidate();
	for (size_t k = 0; k < O->parts.size(); ++k)
	{
		Fvector C, R; O->xform.transform_tiny(C, O->parts[k].V->bv_Position);
		float r = O->parts[k].V->bv_Radius;
		R.set(C.x - r, C.y - r, C.z - r); B.modify(R);
		R.set(C.x + r, C.y + r, C.z + r); B.modify(R);
	}
	Fvector center; float radius; B.getsphere(center, radius);
	std::vector<std::pair<float, int> > order;
	for (size_t k = 0; k < s_lamps.size(); ++k)
	{
		const xrLIGHT& L = s_lamps[k];
		float w = 1e10f;
		if (L.type != D3DLIGHT_DIRECTIONAL)
		{
			float d = center.distance_to(L.position), r = L.range + radius;
			if (d >= r) continue;
			w = (L.diffuse.r + L.diffuse.g + L.diffuse.b) * (1.f - d / r);
		}
		order.push_back(std::make_pair(-w, int(k)));
	}
	std::sort(order.begin(), order.end());
	for (size_t k = 0; k < order.size() && k < 8; ++k) D->add(s_lamps[order[k].second]);
	return D;
}

#endif

void CXrbBridge::add_scene()
{
#if XRB_DATE >= 20020813
#if XRB_DATE >= 20020828
	XRB_RENDER.set_HUD(FALSE);
#else								// в 1139 окружающий свет ещё не доходит до устройства: строка движка закомментирована
	XRB_RENDER.set_Nearer(FALSE);
	CHK_DX(HW.pDevice->SetRenderState(D3DRS_AMBIENT, D3DCOLOR_XRGB(m_ambient / 2, m_ambient / 2, m_ambient / 2)));
#endif
#elif XRB_DATE >= 20020726			// список выбранных ламп CRender::Calculate собирает заново в каждом кадре
	for (int k = m_light_count; k > 0; --k) XRB_RENDER.L_DB.Selected.push_back(int(XRB_RENDER.L_DB.Lights.size()) - k);	// солнце первым: устройство берёт восемь
	XRB_RENDER.set_Nearer(FALSE);
#endif
	for (objects_t::iterator i = m_objects.begin(); i != m_objects.end(); ++i)
	{
		xrb_object* O = i->second;
		// у 1097 и 1102 цвет вершин — свечение материала, уровень освещённости прибавился бы к нему
#if XRB_DATE >= 20020813
		CXrbLit* lit = lamps_of(O, float(m_ambient));
		XRB_RENDER.val_pObject = lit;
#if XRB_DATE >= 20031006
		lit->ask();
#endif
#else
		XRB_RENDER.set_LightLevel(O->lit ? 0 : m_ambient);
#endif
		XRB_RENDER.set_Transform(&O->xform);
		for (size_t k = 0; k < O->parts.size(); ++k)
		{
			Fvisual* V = O->parts[k].V;
			Fvector C; O->xform.transform_tiny(C, V->bv_Position);
#if XRB_DATE >= 20020726
			if (!XRB_RENDER.ViewBase.testSphere_dirty(C, V->bv_Radius)) continue;
#if XRB_DATE >= 20030915				// вершины уже в мире, границы — ещё нет
			if (!O->parts[k].lit.empty())
			{
				Fvector local = V->bv_Position; V->bv_Position = C;
				XRB_RENDER.set_Transform(&Fidentity);
				XRB_RENDER.add_Visual(V);
				XRB_RENDER.set_Transform(&O->xform);
				V->bv_Position = local;
				continue;
			}
#endif
			XRB_RENDER.add_Visual(V);
#elif XRB_DATE >= 20020605
			if (XRB_RENDER.ViewBase.testSphere_dirty(C, V->bv_Radius)) XRB_RENDER.InsertSG_Dynamic(V, C);
#else
			if (XRB_RENDER.ViewBase.testSphereDirty(C, V->bv_Radius)) XRB_RENDER.InsertSG_Dynamic(V, C);
#endif
		}
	}
#if XRB_DATE >= 20020813
	XRB_RENDER.val_pObject = 0;
#endif
}

// ---------------------------------------------------------------------------------------------
// Свет: динамические источники CLightsController (аппаратный свет DirectX 8, до 8 на модель)

void CXrbBridge::lights_rebuild()
{
	lights_cut(m_light_count);			// все динамические источники — наши
	m_light_count = 0;
	m_sun_handle = -1;
	if (m_sun)
	{
		xrLIGHT L; ZeroMemory(&L, sizeof(L));
		L.type		= D3DLIGHT_DIRECTIONAL;
		L.diffuse.set(m_sun_color.x, m_sun_color.y, m_sun_color.z, 1.f);
		L.specular.set(L.diffuse); L.specular.mul_rgb(0.2f);		// как у ламп уровня (CLightsController::Load)
		L.direction.set(m_sun_dir);
		L.position.set(m_cam_pos);
		L.range		= 100000.f;
		m_sun_handle = light_add(L); ++m_light_count;
	}
	for (lights_t::iterator i = m_lights.begin(); i != m_lights.end(); ++i) { i->second.handle = light_add(i->second.L); ++m_light_count; }
}

// ---------------------------------------------------------------------------------------------
// Кадр

bool CXrbBridge::set_target(DWORD w, DWORD h)
{
	if (m_rt && m_rt_w == w && m_rt_h == h) return true;
	post_free();
	if (m_rt)
	{
		xrb_surface* bb = 0;
#if XRB_DATE >= 20030225
		HW.pDevice->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &bb);
#else
		HW.pDevice->GetBackBuffer(0, D3DBACKBUFFER_TYPE_MONO, &bb);
#endif
		xrb_set_rt(bb, 0);
		_RELEASE(bb);
#if XRB_DATE >= 20020726
		if (m_base_rt) { HW.pBaseRT = m_base_rt; HW.pBaseZB = m_base_ds; }
		XRB_CACHE_RT = 0; XRB_CACHE.pZB = 0;
#endif
	}
	_RELEASE(m_rt); _RELEASE(m_ds); _RELEASE(m_sys);
#if XRB_DATE >= 20030225
	if (FAILED(HW.pDevice->CreateRenderTarget(w, h, D3DFMT_X8R8G8B8, D3DMULTISAMPLE_NONE, 0, FALSE, &m_rt, 0)) ||
		FAILED(HW.pDevice->CreateDepthStencilSurface(w, h, D3DFMT_D24S8, D3DMULTISAMPLE_NONE, 0, FALSE, &m_ds, 0)) ||
		FAILED(HW.pDevice->CreateOffscreenPlainSurface(w, h, D3DFMT_X8R8G8B8, D3DPOOL_SYSTEMMEM, &m_sys, 0)))
#else
	if (FAILED(HW.pDevice->CreateRenderTarget(w, h, D3DFMT_X8R8G8B8, D3DMULTISAMPLE_NONE, FALSE, &m_rt)) ||
		FAILED(HW.pDevice->CreateDepthStencilSurface(w, h, D3DFMT_D24S8, D3DMULTISAMPLE_NONE, &m_ds)) ||
		FAILED(HW.pDevice->CreateImageSurface(w, h, D3DFMT_X8R8G8B8, &m_sys)))
#endif
	{
		_RELEASE(m_rt); _RELEASE(m_ds); _RELEASE(m_sys);
		m_rt_w = m_rt_h = 0;
		return false;
	}
	m_rt_w = w; m_rt_h = h;
	return true;
}

#if XRB_DATE < 20020410

bool CXrbBridge::post_begin()	{ return false; }
void CXrbBridge::post_end()		{}
void CXrbBridge::post_free()	{}
void CXrbBridge::post_make()	{}

#else

// Постобработка чекпоинта: сцена рисуется в текстуру CRenderTarget, потом прямоугольником на весь кадр — в цель моста.
// Свои Begin/End внутри CRender::Render при нулевых параметрах ничего не делают, поэтому вызываем их вокруг кадра сами —
// заодно в текстуру попадает и небо (в самом движке оно рисуется до Begin).
#if XRB_DATE >= 20030722			// цель создаёт конструктор; её текстуру из списка движка убирает последняя ссылка
static void target_forget()	{}
static void target_create()
{
	xr_delete(XRB_RENDER.Target);
	XRB_RENDER.Target = xr_new<CRenderTarget>();
	CRenderTarget& T = XRB_TARGET;
	if (!T.RT) T.ZB = 0;				// без суперсэмплинга поле не заполнено, а деструктор его отпускает
	// CRT::Valid() в этот день перевёрнут (return !pTexture): созданную цель движок считает негодной, и своя постобработка в билде не работала
	T.bAvailable = T.RT && T.RT->pSurface;
}
#elif XRB_DATE >= 20020726			// цели движок помнит по имени и отдаёт старую, даже если размер кадра уже другой
static void target_forget()
{
	auto i = XRB_RTARGETS.find(LPSTR("$user$rendertarget"));
	if (i == XRB_RTARGETS.end() || i->second->dwReference) return;
	if (i->second->Valid()) i->second->Destroy();
	xrb_delete(i->second);
	LPSTR key = LPSTR(i->first); XRB_FREE(key);
	XRB_RTARGETS.erase(i);
}
#else
static void target_forget()	{}
#endif

#if XRB_DATE < 20030722
static void target_create()	{ XRB_TARGET.OnDeviceCreate(); }
#endif

#if XRB_DATE == 20030408
extern __declspec(dllimport) int psSupersample;		// xrRender.def
#elif XRB_DATE >= 20040202
extern __declspec(dllimport) int ps_r__Supersample;	// xrRender.def: ноль — «без цели» — консоль больше не принимает; с октября 2004 (1935) переменная у движка
#endif

void CXrbBridge::post_make()		// размер — Device.dwWidth/dwHeight, «основная» цель — текущая: обе уже от моста
{
	// движок ждёт флаг «произвольный размер с ограничениями»; у нынешних карт ограничений нет, и флаг не ставится
	xrb_caps caps;
	if (SUCCEEDED(HW.pDevice->GetDeviceCaps(&caps)) && !(caps.TextureCaps & D3DPTEXTURECAPS_POW2))
#if XRB_DATE >= 20040318
		HW.Caps.raster.bNonPow2 = TRUE;
#else
		HW.Caps.pixel.bNonPow2 = TRUE;
#endif
	target_forget();
#if XRB_DATE >= 20021112			// без суперсэмплинга цели больше нет; 1 — цель размером с кадр
#if XRB_DATE == 20030408			// переименование не закончено: команда консоли меняет новую переменную, а рендер читает старую
	psSupersample = 1;
#elif XRB_DATE > 20030408
	XRB_CONSOLE.Execute("r__supersample 1");
#else
	XRB_CONSOLE.Execute("rs_supersample 1");
#endif
#endif
	target_create();
	m_post_ready = true;
	if (!XRB_TARGET.Available()) Msg("! [xrb] post-process target %dx%d is not available", int(m_rt_w), int(m_rt_h));
}

static void post_params()
{
	XRB_TARGET.set_blur(s_blur); XRB_TARGET.set_gray(s_gray);
#if XRB_DATE >= 20021206			// шум из настроек билда случайный: кадры не совпадали бы; обесцвечивание — под общим флагом
	XRB_TARGET.set_noise(0);
#if XRB_DATE >= 20030225			// двоение изображения — ещё один эффект цели
	XRB_TARGET.set_duality_h(0); XRB_TARGET.set_duality_v(0);
#endif
#if XRB_DATE >= 20040202			// общего флага больше нет
#elif XRB_DATE >= 20030116		// флаги — объект
	psDeviceFlags.set(rsPostprocess, TRUE);
#else
	psDeviceFlags |= rsPostprocess;
#endif
#endif
}

bool CXrbBridge::post_begin()
{
	post_params();
	if (!m_rt || !XRB_TARGET.NeedPostProcess()) return false;
	if (!m_post_ready) { post_make(); post_params(); }	// при создании движок включает размытие
	CRenderTarget& T = XRB_TARGET;		// с 22 июля 2003 post_make создаёт новый объект
	if (!T.Available()) return false;
	T.Begin();
#if XRB_DATE >= 20020726			// для CRender::Render «основной» целью становится наша текстура, а своя постобработка выключена
	xrb_surface* rt = 0;
	xrb_get_rt(&rt); HW.pBaseRT = rt; _RELEASE(rt);
	T.set_blur(0); T.set_gray(0);
#endif
	CHK_DX(HW.pDevice->Clear(0, 0, D3DCLEAR_TARGET, xrb_fog(g_xrb_level->env()), 0, 0));
	return true;
}

void CXrbBridge::post_end()
{
#if XRB_DATE >= 20020726
	HW.pBaseRT = m_rt;
#endif
	post_params();		// CRender::Render их обнулил
	XRB_TARGET.End();
}

void CXrbBridge::post_free()
{
	if (!m_post_ready) return;
	m_post_ready = false;
	shaders_forget();
#if XRB_DATE >= 20030722			// рендеру нужен и пустой объект цели
#if XRB_DATE >= 20040202
	ps_r__Supersample = 0;
#else
	XRB_CONSOLE.Execute("r__supersample 0");
#endif
	target_create();
#elif XRB_DATE >= 20020726			// и неудавшаяся цель держит ссылки
	XRB_TARGET.OnDeviceDestroy();
#else
	if (XRB_TARGET.Available()) XRB_TARGET.OnDeviceDestroy();
#endif
	target_forget();
}

#endif

void CXrbBridge::grab(xrb_json_writer& w)
{
	D3DLOCKED_RECT lr;
#if XRB_DATE >= 20030225
	HRESULT copied = m_rt ? HW.pDevice->GetRenderTargetData(m_rt, m_sys) : E_FAIL;
#else
	HRESULT copied = m_rt ? HW.pDevice->CopyRects(m_rt, 0, 0, m_sys, 0) : E_FAIL;
#endif
	if (FAILED(copied) || FAILED(m_sys->LockRect(&lr, 0, D3DLOCK_READONLY)))
	{
		w.b("ok", false).s("error", "readback failed");
		return;
	}
	// гамма игры — рампа монитора, в окне DirectX её не применяет: делаем сами (CGammaControl::GenLUT)
	D3DGAMMARAMP G; Device.Gamma.GenLUT(G);
	float lut[3][256];
	for (int i = 0; i < 256; ++i)
	{
		lut[0][i] = m_frame.gamma ? G.red[i] / 65535.f : i / 255.f;
		lut[1][i] = m_frame.gamma ? G.green[i] / 65535.f : i / 255.f;
		lut[2][i] = m_frame.gamma ? G.blue[i] / 65535.f : i / 255.f;
		if (m_frame.linear) for (int c = 0; c < 3; ++c)
		{
			float v = lut[c][i];
			lut[c][i] = (v <= 0.04045f) ? v / 12.92f : powf((v + 0.055f) / 1.055f, 2.4f);
		}
	}
	float* dst = m_shm.begin(m_rt_w, m_rt_h);
	if (dst) for (DWORD y = 0; y < m_rt_h; ++y)
	{
		const BYTE* row = (const BYTE*)lr.pBits + (m_rt_h - 1 - y) * lr.Pitch;		// снизу вверх
		float* o = dst + y * m_rt_w * 4;
		for (DWORD x = 0; x < m_rt_w; ++x, row += 4, o += 4)
		{
			o[0] = lut[0][row[2]]; o[1] = lut[1][row[1]]; o[2] = lut[2][row[0]]; o[3] = 1.f;
		}
	}
	m_sys->UnlockRect();
	if (!dst) { w.b("ok", false).s("error", "shared memory"); return; }
	float ms = float(timeGetTime() - m_frame.t0);
	int buf = int(m_shm.end(ms));
	w.b("ok", true).s("shm", m_shm.name()).i("buf", buf).i("w", int(m_rt_w)).i("h", int(m_rt_h))
	 .i("seq", int(m_shm.seq())).n("ms", ms).i("frame", int(Device.dwFrame));
}

// ---------------------------------------------------------------------------------------------
// Команды (doc/protocol.md)

void CXrbBridge::reply_ok(int id)
{
	if (id < 0) return;
	xrb_json_writer w; w.i("id", id).b("ok", true); reply(w);
}

void CXrbBridge::reply_error(int id, LPCSTR text)
{
	if (id < 0) { Msg("! [xrb] %s", text); return; }
	xrb_json_writer w; w.i("id", id).b("ok", false).s("error", text); reply(w);
}

static bool get_vec(const xrb_json& j, LPCSTR key, Fvector& V)
{
	float v[3];
	if (j.arr(key, v, 3) != 3) return false;
	V.set(v[0], v[1], v[2]);
	return true;
}

static bool get_matrix(const xrb_json& j, Fmatrix& M)
{
	return j.arr("xform", (float*)&M, 16) == 16;
}

void CXrbBridge::dispatch(xrb_server::message* m)
{
	static xrb_json j;
	if (!j.parse(m->json)) { reply_error(-1, "bad json"); return; }
	LPCSTR	cmd	= j.str("cmd");
	int		id	= j.has("id") ? int(j.num("id")) : -1;
	bool	ready = g_xrb_level != 0;

	if (!strcmp(cmd, "hello"))
	{
		xrb_json_writer w;
		w.i("id", id).b("ok", true).s("engine", XRB_ENGINE_NAME).i("proto", XRB_PROTO_VERSION).s("renderer", "r1")
		 .s("level", ready ? g_xrb_level->level_name() : "");
		w.begin_arr("levels");
		for (DWORD i = 0; i < pApp->Levels.size(); ++i)
		{
			char n[256]; strncpy(n, pApp->Levels[i].folder, 255); n[255] = 0;
			size_t l = strlen(n); if (l && n[l - 1] == '\\') n[l - 1] = 0;
			w.item(n);
		}
		w.end_arr();
		w.begin_arr("weathers"); w.end_arr();
		reply(w);
	}
	else if (!strcmp(cmd, "status"))
	{
		xrb_json_writer w;
		w.i("id", id).b("ok", true).s("level", ready ? g_xrb_level->level_name() : "").b("level_ready", ready)
		 .i("frame", int(Device.dwFrame)).i("w", int(Device.dwWidth)).i("h", int(Device.dwHeight))
		 .i("objects", int(m_objects.size())).i("loads", m_loads);
		if (ready && !g_xrb_level->stage() && XRB_RENDER.Visuals.size())
		{
			Fbox B; B.invalidate();			// рамка уровня — по корням секторов
			for (DWORD i = 0; i < XRB_RENDER.Visuals.size(); ++i) { B.modify(XRB_RENDER.Visuals[i]->bv_BBox.min); B.modify(XRB_RENDER.Visuals[i]->bv_BBox.max); }
			float b[6] = { B.min.x, B.min.y, B.min.z, B.max.x, B.max.y, B.max.z };
			w.nums("bbox", b, 6);
		}
		reply(w);
	}
	else if (!strcmp(cmd, "stage"))
	{
		if (load_level(j.str("level"))) reply_ok(id); else reply_error(id, "level not found");
	}
	else if (!strcmp(cmd, "camera"))
	{
		get_vec(j, "pos", m_cam_pos); get_vec(j, "dir", m_cam_dir); get_vec(j, "up", m_cam_up);
		m_cam_fov	= float(j.num("fov", m_cam_fov));
		m_cam_near	= float(j.num("near", m_cam_near));
		m_cam_far	= float(j.num("far", m_cam_far));
		m_cam_dir.normalize(); m_cam_up.normalize();
#if XRB_DATE < 20020726			// лампы выбирались по расстоянию, солнце — тоже
		if (m_sun_handle >= 0) XRB_RENDER.Lights.Get(m_sun_handle).position.set(m_cam_pos);
#endif
		reply_ok(id);
	}
	else if (!strcmp(cmd, "env"))
	{
		if (j.has("ambient")) { m_ambient = int(j.num("ambient")); clamp(m_ambient, 0, 255); }
		reply_ok(id);						// погоды и времени суток в билде нет
	}
	else if (!strcmp(cmd, "frame"))
	{
		if (m_frame.active) reply_error(m_frame.id, "superseded");
		m_frame.active = false;
		int w = int(j.num("w", 640)), h = int(j.num("h", 480));
		clamp(w, 16, 8192); clamp(h, 16, 8192);
		if (!ready)							{ reply_error(id, "no level"); return; }
		if (!set_target(w, h))				{ reply_error(id, "can't create render target"); return; }
		int settle = int(j.num("settle", 1));
		m_frame.active	= true;  m_frame.drawn = false;
		m_frame.id		= id;    m_frame.w = w;  m_frame.h = h;
		m_frame.gamma	= j.num("gamma", 1) != 0;
		m_frame.linear	= j.num("linear", 0) != 0;
		m_frame.t0		= timeGetTime();
		m_frame.target	= Device.dwFrame + (settle > 1 ? settle - 1 : 0);
	}
	else if (!strcmp(cmd, "object.put"))
	{
		if (!ready)		{ reply_error(id, "no level"); return; }
		if (!m->data)	{ reply_error(id, "no data"); return; }
		DWORD oid = DWORD(j.num("oid"));
		objects_t::iterator it = m_objects.find(oid);
		if (it != m_objects.end()) { destroy(it->second); m_objects.erase(it); }
		xrb_object* O = new xrb_object;
		char err[256] = "";
		if (!put_mesh(O, m->data, m->data_size, err)) { destroy(O); reply_error(id, err); return; }
		Fmatrix M; if (!get_matrix(j, M)) M.identity();
		put_xform(O, M);
		m_objects[oid] = O;
		reply_ok(id);
	}
	else if (!strcmp(cmd, "object.xform"))
	{
		objects_t::iterator it = m_objects.find(DWORD(j.num("oid")));
		Fmatrix M;
		if (it != m_objects.end() && get_matrix(j, M)) put_xform(it->second, M);
		reply_ok(id);
	}
	else if (!strcmp(cmd, "object.remove"))
	{
		objects_t::iterator it = m_objects.find(DWORD(j.num("oid")));
		if (it != m_objects.end()) { destroy(it->second); m_objects.erase(it); }
		reply_ok(id);
	}
	else if (!strcmp(cmd, "light.put"))
	{
		xrLIGHT L; ZeroMemory(&L, sizeof(L));
		bool spot	= !strcmp(j.str("type", "point"), "spot");
		L.type		= spot ? D3DLIGHT_SPOT : D3DLIGHT_POINT;
		Fvector C; C.set(1, 1, 1);
		get_vec(j, "color", C);
		L.diffuse.set(C.x, C.y, C.z, 1.f);
		L.specular.set(L.diffuse); L.specular.mul_rgb(0.2f);
		get_vec(j, "pos", L.position);
		L.direction.set(0, -1, 0); get_vec(j, "dir", L.direction); L.direction.normalize();
		L.range			= float(j.num("range", 10));
		L.attenuation0	= 1.f;							// спад до 1/9 у границы дальности
		L.attenuation2	= 8.f / (L.range * L.range);
		if (spot)
		{
			L.phi		= float(j.num("cone", PI / 3)); clamp(L.phi, 0.02f, 3.1f);
			L.theta		= L.phi * 0.8f;
			L.falloff	= 1.f;
		}
		xrb_light& R = m_lights[DWORD(j.num("lid"))];
		R.L = L;
		lights_rebuild();
		reply_ok(id);
	}
	else if (!strcmp(cmd, "light.remove"))
	{
		m_lights.erase(DWORD(j.num("lid")));
		lights_rebuild();
		reply_ok(id);
	}
	else if (!strcmp(cmd, "sun"))
	{
		m_sun = j.num("off", 0) == 0;
		if (m_sun)
		{
			m_sun_dir.set(0, -1, 0); m_sun_color.set(1, 1, 1);
			get_vec(j, "dir", m_sun_dir); get_vec(j, "color", m_sun_color);
			m_sun_dir.normalize();
		}
		lights_rebuild();
		reply_ok(id);
	}
	else if (!strcmp(cmd, "scene.clear"))	{ clear(); reply_ok(id); }
	else if (!strcmp(cmd, "console"))
	{
		char line[512]; strncpy(line, j.str("line"), 511); line[511] = 0;
		char name[256] = ""; sscanf(line, "%255s", name);
		bool known = XRB_CONSOLE.Commands.find(name) != XRB_CONSOLE.Commands.end();
		char st[256] = "";
		if (known) { XRB_CONSOLE.Execute(line); XRB_CONSOLE.Commands.find(name)->second->Status(st); }
		if (id >= 0) { xrb_json_writer w; w.i("id", id).b("ok", true).b("known", known).s("status", st); reply(w); }
	}
	else if (!strcmp(cmd, "cvar"))
	{
		LPCSTR name = j.str("name");
		bool known = XRB_CONSOLE.Commands.find(LPSTR(name)) != XRB_CONSOLE.Commands.end();
		xrb_json_writer w; w.i("id", id).b("ok", true).b("known", known);
		if (known)
		{
			auto* C = XRB_CONSOLE.Commands.find(LPSTR(name))->second;
			char st[256] = "", inf[256] = "";
			C->Status(st); C->Info(inf);
			w.s("kind", dynamic_cast<CCC_Float*>(C) ? "float" : dynamic_cast<CCC_Integer*>(C) ? "int" :
						dynamic_cast<CCC_Mask*>(C) ? "bool" : "other").s("status", st).s("info", inf);
		}
		if (id >= 0) reply(w);
	}
	else if (!strcmp(cmd, "quit"))			{ reply_ok(id); m_quit = true; }
	else
	{
		char t[256]; sprintf(t, "unknown cmd '%.100s'", cmd);
		reply_error(id, t);
	}
}
