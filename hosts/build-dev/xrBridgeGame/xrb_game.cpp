#include "xrb_game.h"
#include "xrb_bridge.h"

CXrbLevel*	g_xrb_level = 0;

// ---------------------------------------------------------------------------------------------

struct xrb_portal		// b_portal из FStaticRender_Loader.cpp
{
	WORD			sector_front, sector_back;
#if XRB_DATE < 20020410
	DWORD			vert_count;
	Fvector			vertices[6];
#else										// svector: число — после массива
	Fvector			vertices[6];
	DWORD			vert_count;
#endif
};

// с апреля 2003 дерево столкновений (уровня и порталов) требует хотя бы четыре вершины и два треугольника
#define XRB_STAGE_VERTS		(XRB_DATE >= 20030430 ? 4 : 3)

void CXrbLevel::build_stage()
{
	CFS_Memory&	F = m_mem;
	const float	far_y = -50000.f;			// служебные элементы подставки — далеко под сценой

#if XRB_DATE >= 20031028			// уровни версии 12: шейдер с текстурами — одной строкой, модели хранят его номер
	F.open_chunk	(fsL_SHADERS);			F.Wdword(2); F.WstringZ(""); F.WstringZ("hud\\default/$null"); F.close_chunk();
	F.open_chunk	(fsL_VB);				F.Wdword(0);	F.close_chunk();
#elif XRB_DATE >= 20030708			// уровни версии 10: только объявления DX9, столкновения — отдельным файлом
	F.open_chunk	(fsL_VBUFFERS_DX9);		F.Wdword(0);	F.close_chunk();
#else
	F.open_chunk	(fsL_VBUFFERS);			F.Wdword(0);	F.close_chunk();
#endif

	F.open_chunk	(fsL_VISUALS);
	F.open_chunk	(0);
	{
		ogf_bbox	B; B.min.set(-1.f, far_y - 1.f, -1.f); B.max.set(1.f, far_y, 1.f);
		xrb_ogf_header(F, MT_HIERRARHY, B);
		DWORD		none = 0;
		F.write_chunk(OGF_CHIELDS_L, &none, 4);
	}
	F.close_chunk	();
	F.close_chunk	();

	{
		xrLIGHT		L; ZeroMemory(&L, sizeof(L));
		L.type		= D3DLIGHT_POINT;
		L.position.set(0, far_y, 0);
		L.range		= 1.f;
		L.attenuation0 = 1.f;
#if XRB_DATE >= 20030708			// обязателен один направленный источник; моделям моста он не достаётся
		L.type		= D3DLIGHT_DIRECTIONAL;
		L.direction.set(0, -1, 0);
#endif
#if XRB_DATE >= 20031028			// слоёв освещения больше нет
		F.open_chunk(fsL_LIGHT_DYNAMIC);	F.Wdword(0); F.XRB_WRITE(&L, sizeof(Flight)); F.close_chunk();
#elif XRB_DATE >= 20021002			// уровни версии 9: слои освещения и лампы с номером слоя
		char layer[64]; ZeroMemory(layer, sizeof(layer)); strcpy(layer, "xrb");		// пустого куска загрузчик не ждёт
		F.open_chunk(fsL_LIGHT_CONTROL);	F.XRB_WRITE(layer, sizeof(layer)); F.Wdword(0); F.close_chunk();
		F.open_chunk(fsL_LIGHT_DYNAMIC);	F.Wdword(0); F.XRB_WRITE(&L, sizeof(Flight)); F.close_chunk();
#else
		F.write_chunk(fsL_LIGHTS, &L, sizeof(L));
#endif
	}

	F.open_chunk	(fsL_GLOWS);
#if XRB_DATE >= 20031028
	F.Wfloat(0); F.Wfloat(far_y); F.Wfloat(0); F.Wfloat(1.f); F.w_u16(1);
#else
	F.Wfloat(0); F.Wfloat(far_y); F.Wfloat(0); F.Wfloat(1.f); F.Wdword(0); F.Wdword(XRB_DATE < 20020410 ? 0 : 1);	// текстура, шейдер
#endif
	F.close_chunk	();

	{
		xrb_portal	P; ZeroMemory(&P, sizeof(P));
		P.vert_count = XRB_STAGE_VERTS;
		P.vertices[0].set(0, far_y, 0); P.vertices[1].set(0, far_y, 1); P.vertices[2].set(1, far_y, 0);
		if (XRB_STAGE_VERTS > 3) { P.vertices[2].set(1, far_y, 1); P.vertices[3].set(1, far_y, 0); }
		F.write_chunk(fsL_PORTALS, &P, sizeof(P));
	}

	F.open_chunk	(fsL_SECTORS);
	F.open_chunk	(0);
	F.open_chunk	(fsP_Root);				F.Wdword(0);	F.close_chunk();
	F.close_chunk	();
	F.close_chunk	();

#if XRB_DATE < 20030708
	F.open_chunk	(fsL_CFORM);
	{
		hdrCFORM	H; H.version = CFORM_CURRENT_VERSION; H.vertcount = XRB_STAGE_VERTS; H.facecount = 2;	// дерево Opcode не строится из одного
		H.aabb.min.set(0, far_y, 0); H.aabb.max.set(1, far_y, 1);
		F.XRB_WRITE		(&H, sizeof(H));
		Fvector		V[4]; V[0].set(0, far_y, 0); V[1].set(0, far_y, 1); V[2].set(1, far_y, 0); V[3].set(1, far_y, 1);
		F.XRB_WRITE		(V, XRB_STAGE_VERTS * sizeof(Fvector));
#if XRB_DATE >= 20020605			// столкновения — в xrCDB.dll
		CDB::TRI	T; ZeroMemory(&T, sizeof(T));
#else
		RAPID::tri	T; ZeroMemory(&T, sizeof(T));
#endif
		for (int i = 0; i < 3; ++i) { T.IDverts()[i] = i; T.IDadj()[i] = 0xffffffff; }
		F.XRB_WRITE		(&T, sizeof(T));
		F.XRB_WRITE		(&T, sizeof(T));
	}
	F.close_chunk	();
#endif
}

#if XRB_DATE >= 20030708
// как CObjectSpace::Load, но без файла: у подставки он был бы от чужого уровня
void CXrbLevel::stage_cform()
{
	const float	far_y = -50000.f;
	Fvector		V[4]; V[0].set(0, far_y, 0); V[1].set(0, far_y, 1); V[2].set(1, far_y, 0); V[3].set(1, far_y, 1);
	CDB::TRI	T[2]; ZeroMemory(T, sizeof(T));
	for (int k = 0; k < 2; ++k) for (int i = 0; i < 3; ++i)
	{
#if XRB_DATE >= 20031203				// вместо указателей — сразу номера вершин
		T[k].verts[i] = i + k;
#else
		T[k].IDverts()[i] = i + k;
#endif
#if XRB_DATE < 20030915				// соседей у треугольника больше не хранят
		T[k].IDadj()[i] = 0xffffffff;
#endif
	}
	ObjectSpace.Static.build(V, 4, T, 2);
	Fbox		B; B.min.set(-1000.f, -1000.f, -1000.f); B.max.set(1000.f, 1000.f, 1000.f);
#if XRB_DATE >= 20030722
	ObjectSpace.m_BoundingVolume.set(B);
#endif
	g_SpatialSpace.initialize(B);
}
#endif

template <class NAMES> static void read_names(CStream* fs, DWORD id, NAMES& dest)
{
	CStream* C	= fs->OpenChunk(id);
	DWORD n		= C->Rdword();
	dest.resize	(n);
	for (DWORD i = 0; i < n; ++i) { dest[i] = (char*)C->Pointer(); C->SkipStringZ(); }
	C->Close	();
}

#if XRB_DATE >= 20030915
// Погода теперь одна на игру и меняется по кругу. Подставке нужна одна, без солнца и дождя: от неё — небо, туман задаёт мост
#if XRB_DATE >= 20031028
// С октября 2003 погода — список состояний на сутки. Берём полдень; у подставки он стоит весь день: два одинаковых
// состояния движок смешивает без деления на ноль
#if XRB_DATE >= 20050913			// 2265: цвета карты света у погоды больше нет, а шейдеры R1 (они из билда 2232) на него ещё умножают
static class xrb_lmap_color : public R_constant_setup
{
	virtual void setup(R_constant* C)	{ RCache.set_c(C, 1.f, 1.f, 1.f, 0.f); }
} g_lmap_color;
#endif

static void weather_load(CEnvironment& E, bool stage)
{
	const float noon = 12 * 3600.f;
#if XRB_DATE >= 20050913
	static CResourceManager* known = 0;
	if (known != Device.Resources) { known = Device.Resources; known->RegisterConstantSetup("L_lmap_color", &g_lmap_color); }
#endif
	E.unload();
	E.load();
	E.SetGameTime(noon, 1.f);
	if (!stage) return;
	CEnvironment::EnvVec& W = *E.CurrentWeather;
	CEnvDescriptor D = *W[0];
	for (u32 i = 1; i < W.size(); ++i) if (_abs(W[i]->exec_time - noon) < _abs(D.exec_time - noon)) D = *W[i];
	D.rain_density = 0; D.lens_flare_id = -1;
#if XRB_DATE >= 20050727
	D.tb_id = -1;
#else
	D.thunderbolt = FALSE;
#endif
	// статику уже освещают шейдеры: карту света берём как есть, остальной свет сцены в ней запечён
#if XRB_DATE < 20050913
	D.lmap_color.set(1, 1, 1);
#endif
	D.hemi_color.set(0, 0, 0); D.sun_color.set(0, 0, 0); D.ambient.set(0, 0, 0);
#if XRB_DATE >= 20050913			// copy сохраняет оба времени: у погоды их теперь два
	for (u32 i = 0; i < W.size(); ++i) W[i]->copy(D);
#else
	for (u32 i = 0; i < W.size(); ++i) { float t = W[i]->exec_time; *W[i] = D; W[i]->exec_time = t; }
#endif
}
#else
static void weather_load(CEnvironment& E, bool stage)
{
	E.Palette.clear();
	E.load();
	R_ASSERT2(E.Palette.size(), "no weather in environment.ltx");
	if (!stage) return;
	E.Palette.resize(1);
	E.Palette[0].rain_density = 0;
	// статику уже освещают шейдеры: карту света берём как есть, остальной свет сцены в ней запечён
	E.Palette[0].lmap_color.set(1, 1, 1);
	E.Palette[0].hemi_color.set(0, 0, 0); E.Palette[0].sun_color.set(0, 0, 0); E.Palette[0].ambient.set(0, 0, 0);
#if XRB_DATE >= 20031006
	E.Palette[0].lens_flare_id = -1;
#endif
}
#endif
#endif

void CXrbLevel::load(LPCSTR name)
{
	m_stage		= (0 == stricmp(name, XRB_STAGE));
	strncpy		(m_name, name, sizeof(m_name) - 1); m_name[sizeof(m_name) - 1] = 0;

	// подставка берёт небо и окружение первого уровня билда (в 1098 это lev5_aztec)
	pApp->Level_Set(m_stage ? 0 : pApp->Level_ID(name));

	pApp->LoadBegin();
	FILE_NAME	fn;
	xrb_path	(fn, XRB_LEVEL_DIR, "level.ltx");
	pLevel		= XRB_NEW(CInifile)(fn);

#if XRB_DATE >= 20050122			// уровень больше не держит файл открытым (2212), рендер получает его на время загрузки
	CStream*	LL_Stream;
#endif
	if (m_stage)
	{
		build_stage	();
		LL_Stream	= XRB_NEW(CStream)(m_mem.pointer(), m_mem.size());
#if XRB_DATE < 20020410
		LL_textures.push_back("$null");
		LL_shaders.push_back("null");
#elif XRB_DATE < 20031028			// с 1 апреля 2002 имена текстур и шейдеров — в одном списке (уровни версии 8)
		LL_strings.push_back("$null");
		LL_strings.push_back(XRB_DATE < 20020519 ? "null" : "hud\\default");	// в библиотеке 1114 шейдера null уже нет
#endif
	}
	else
	{
#if XRB_DATE >= 20021206			// уровни этих билдов — в архиве .xrp
		xrb_path	(fn, XRB_LEVEL_DIR, "level");
		LL_Stream	= XRB_FS.XRB_OPEN(fn);
#else
		strconcat	(fn, Path.Current, "level.");
		LL_Stream	= new CVirtualFileStream(fn);
#endif
	}
#if XRB_DATE >= 20030722			// их создаёт IGame_Level::Load, до него указатели не заполнены
	pHUD		= (CCustomHUD*)NEW_INSTANCE(CLSID_HUDMANAGER);
#if XRB_DATE < 20030915
	Environment	= xr_new<CEnvironment>();
#endif
#endif
	CEnvironment& E = env();
#if XRB_DATE >= 20030915
	weather_load(E, m_stage);
#else
	E.Load(pLevel, "environment");
	if (m_stage)					// солнце чужого уровня: его направление и блик не относятся к сцене Blender
	{
#if XRB_DATE >= 20030225			// ~CSun наружу не виден: солнца вернутся в ~CXrbLevel, удалит их сам движок
		m_suns = E.Suns;
#else
		for (DWORD i = 0; i < E.Suns.size(); ++i) delete E.Suns[i];
#endif
		E.Suns.clear();
	}
#endif
	if (!m_stage)
	{
#if XRB_DATE < 20020410
		read_names	(LL_Stream, fsL_TEXTURES, LL_textures);
		read_names	(LL_Stream, fsL_SHADERS, LL_shaders);
#elif XRB_DATE < 20031028
		read_names	(LL_Stream, fsL_STRINGS, LL_strings);
#endif
	}
#if XRB_DATE >= 20030708
	if (m_stage)	stage_cform(); else ObjectSpace.Load();
#else
	CStream* C		= LL_Stream->OpenChunk(fsL_CFORM);
	ObjectSpace.Load(C);
	C->Close		();
#endif

	m_viewer	= new CXrbViewer();
	SetEntity	(m_viewer);
#if XRB_DATE >= 20030722
#if XRB_DATE >= 20050204			// вершины уровня — в отдельном файле level.geom (2194), и подставке он тоже нужен
	if (m_stage && !FS.exist("$level$", "level.geom"))
	{
		IWriter* W	= FS.w_open("$level$", "level.geom");
		W->open_chunk(fsL_VB); W->w_u32(0); W->close_chunk();
		W->open_chunk(fsL_IB); W->w_u32(0); W->close_chunk();
		FS.w_close	(W);
	}
#endif
#if XRB_DATE >= 20040202			// по умолчанию цель постобработки теперь создаётся всегда; как и раньше, её создаёт мост, когда она нужна
	extern __declspec(dllimport) int ps_r__Supersample;		// xrRender.def
	ps_r__Supersample = 0;
#endif
#if XRB_DATE >= 20050122
	XRB_RENDER.level_Load		(LL_Stream);
	FS.r_close					(LL_Stream);
#else
	XRB_RENDER.level_Load		();
#endif
#if XRB_DATE >= 20031112			// загрузчик откладывает чтение текстур, завершала его игра (CLevel::net_start_client)
	Device.Resources->DeferredLoad	(FALSE);
	Device.Resources->DeferredUpload();
#endif
	if (!XRB_TARGET.Available()) XRB_TARGET.ZB = 0;		// без суперсэмплинга поле не заполнено, а деструктор его отпускает
#elif XRB_DATE >= 20020726			// вместе с уровнем — цель постобработки, тени и лампы
	XRB_RENDER.OnDeviceCreate	();
#else
	XRB_RENDER.level_Load			();
#endif
#if XRB_DATE < 20030722
	Device.seqDevDestroy.Add	(&XRB_RENDER);
	Device.seqDevCreate.Add		(&XRB_RENDER);
#endif
	pApp->LoadEnd				();
#if XRB_BUILD == 2008				// билд пишет ошибки журнала поверх кадра; к 2212 это осталось только отладочной сборке
	SetLogCB					(0);
	Device.Statistic.errors.clear();
#endif

	bReady						= true;
#if XRB_DATE < 20030708
	iCapture					();			// ~CCreator отпускает ввод безусловно
#endif
	Device.seqRender.Add		(this);
	Device.seqFrame.Add			(this);
}

CXrbLevel::~CXrbLevel()
{
#if XRB_DATE >= 20030225 && XRB_DATE < 20030915
	if (m_stage) env().Suns = m_suns;
#endif
	delete m_viewer;				// раньше ~CCreator: форма снимается с учёта в ObjectSpace
}

void CXrbLevel::OnFrame()
{
#if XRB_DATE >= 20030708
	if (m_viewer) m_viewer->Position().set(Device.vCameraPosition);
#elif XRB_DATE >= 20020813
	if (m_viewer) { m_viewer->Position().set(Device.vCameraPosition); m_viewer->UpdateTransform(); }
#else
	if (m_viewer) m_viewer->ForcePosition(Device.vCameraPosition);
#endif
	if (g_xrb) g_xrb->env_override(env(), m_stage);
#if XRB_DATE >= 20030408
	env().OnFrame				();
#else
	env().OnMove				();
#endif
}

// как CCreator::OnRender; модели и статика моста добавляются в граф сцены между Calculate и Render
void CXrbLevel::OnRender()
{
	CEnvironment& E = env();
	bool post = g_xrb && g_xrb->post_begin();
#if XRB_DATE >= 20021112			// кадр теперь чистит CRenderTarget::Begin, а размер кадра рендер спрашивает у цели
	if (!post)
	{
		XRB_TARGET.set_blur(0); XRB_TARGET.set_gray(0);
#if XRB_DATE >= 20021206
		XRB_TARGET.set_noise(0);
#endif
		XRB_TARGET.Begin	();
		CHK_DX(HW.pDevice->Clear(0, 0, D3DCLEAR_TARGET, xrb_fog(E), 0, 0));
	}
#endif
#if XRB_DATE >= 20050425			// 2215: небо и облака разделены
	E.RenderSky			();
	E.RenderClouds		();
#else
	E.RenderFirst		();
#endif
#if XRB_DATE >= 20020605			// заслонители HOM загружены от чужого уровня: они скрыли бы сцену Blender
#if XRB_DATE >= 20030419			// у HOM появился свой выключатель, а без модели он теперь падает
	BOOL hom = XRB_RENDER.HOM.bEnabled;
	if (m_stage) XRB_RENDER.HOM.bEnabled = FALSE;
#else
	CDB::MODEL* hom = XRB_RENDER.HOM.m_pModel;
	if (m_stage) XRB_RENDER.HOM.m_pModel = 0;
#endif
#endif
	XRB_RENDER.Calculate			();
	if (g_xrb) g_xrb->add_scene	();
	// CRender::Render выводит модели только вместе со статикой приоритета 1: на пустой подставке её нет, и модели
	// остались бы в очереди. Рисуем их сами — той же функцией движка.
#if XRB_DATE >= 20020726
	XRB_RENDER.flush				();
#else
	XRB_RENDER.flush_Models			();
	XRB_RENDER.Lights.BeginStatic	();
#endif
#if XRB_DATE >= 20030915			// небо выводит сам CRender::Render, но только вместе со статикой уровня: на подставке её нет
	auto grass = XRB_DETAILS.dtFS;
	if (m_stage) XRB_DETAILS.dtFS = 0;
	xrb_viewport corner = { Device.dwWidth - 1, Device.dwHeight - 1, 1, 1, 0, 1.f };		// как ниже: очистка в Begin не должна стереть глубину
	CHK_DX(HW.pDevice->SetViewport(&corner));
	psDeviceFlags.set(rsClearBB, FALSE);
	XRB_RENDER.Render				();
	XRB_DETAILS.dtFS = grass;
#elif XRB_DATE >= 20020519			// небо и солнце выводит сам CRender::Render — поверх уже нарисованных моделей: прячем их от него
	FBasicVisual* sky = E.pSkydome; E.pSkydome = 0;
	auto suns = E.Suns; E.Suns.clear();
#if XRB_DATE >= 20020527			// на подставке — трава чужого уровня: без потока данных менеджер её не рисует
	CStream* grass = XRB_DETAILS.dtFS;
	if (m_stage) XRB_DETAILS.dtFS = 0;
#if XRB_DATE >= 20021112
	// CRender::Render начинает кадр ещё раз и стёр бы глубину уже нарисованных моделей. Цель та же, поэтому область
	// вывода при этом не сбрасывается: сужаем её до угловой точки. Полную сразу после очистки вернёт rmNear
	xrb_viewport corner = { Device.dwWidth - 1, Device.dwHeight - 1, 1, 1, 0, 1.f };
	CHK_DX(HW.pDevice->SetViewport(&corner));
#if XRB_DATE >= 20030116			// флаги — объект
	psDeviceFlags.set(rsClearBB, FALSE);
#else
	psDeviceFlags &= ~rsClearBB;
#endif
#endif
	XRB_RENDER.Render				();
	XRB_DETAILS.dtFS = grass;
#else
	XRB_RENDER.Render				();
#endif
	E.pSkydome = sky; E.Suns = suns;
#else
	XRB_RENDER.Render				();
#endif
#if XRB_DATE >= 20020605
#if XRB_DATE >= 20030419
	XRB_RENDER.HOM.bEnabled = hom;
#else
	XRB_RENDER.HOM.m_pModel = hom;
#endif
#endif
	if (post) g_xrb->post_end	();
	E.RenderLast		();
#if XRB_DATE >= 20050215 && XRB_DATE < 20050415	// срезы 2205 пишут поверх кадра «Verts > 500k» и «FPS < 30»; в билде 2205 это осталось только отладочной сборке
	RCache.stat.verts = RCache.stat.polys = 0;
	Device.Statistic.fFPS = 1000.f;
#endif
}

// ---------------------------------------------------------------------------------------------

extern "C" __declspec(dllexport) DLL_Pure* __cdecl xrFactory_Create(CLASS_ID cls)
{
	if (cls == CLSID_HUDMANAGER)	return new CXrbHUD();
#if XRB_DATE >= 20030708
	if (cls == CLSID_GAME_LEVEL)	return new CXrbLevel();
#if XRB_DATE >= 20050913 && XRB_DATE < 20051222	// погоду читает уже конструктор, а погодных эффектов в ресурсах 2232 ещё нет; секции лежат по алфавиту
	if (cls == CLSID_GAME_PERSISTANT && !pSettings->section_exist("weather_effects"))
	{
		CInifile::Root& all = pSettings->sections();
		CInifile::RootIt at = all.begin();
		while (at != all.end() && xr_strcmp(*at->Name, "weather_effects") < 0) ++at;
		CInifile::Sect none; none.Name = "weather_effects";
		all.insert(at, none);
	}
#endif
	if (cls == CLSID_GAME_PERSISTANT) return new CXrbPersistent();
#else
	if (cls == CLSID_LEVEL)			return new CXrbLevel();
#endif
	return 0;
}
extern "C" __declspec(dllexport) void __cdecl xrFactory_Destroy(DLL_Pure* O)
{
	delete O;
}

BOOL APIENTRY DllMain(HINSTANCE, DWORD reason, LPVOID)
{
	// движок грузит dll после создания окна и до устройства: мост встаёт в очередь кадра
	if (reason == DLL_PROCESS_ATTACH) xrb_attach();
	return TRUE;
}
