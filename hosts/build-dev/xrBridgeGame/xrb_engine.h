// Заголовки движка для xrGame.dll моста; XRB_BUILD — номер билда (по дате: 1097, 1098, 1102…).
#pragma once

// Дата исходников: номера билдов идут не по порядку (1114 — 19 мая, позже 1125), поэтому различия — под XRB_DATE
#if XRB_BUILD == 1097
#	define XRB_DATE 20020202
#elif XRB_BUILD == 1098
#	define XRB_DATE 20020203
#elif XRB_BUILD == 1102
#	define XRB_DATE 20020307
#elif XRB_BUILD == 1105
#	define XRB_DATE 20020410
#elif XRB_BUILD == 1125
#	define XRB_DATE 20020430
#elif XRB_BUILD == 1114
#	define XRB_DATE 20020519
#elif XRB_BUILD == 1096
#	define XRB_DATE 20020601
#elif XRB_BUILD == 1109
#	define XRB_DATE 20020614
#elif XRB_BUILD == 1121
#	define XRB_DATE 20020726
#elif XRB_BUILD == 1139
#	define XRB_DATE 20020813
#elif XRB_BUILD == 1154
#	define XRB_DATE 20020828
#elif XRB_BUILD == 1189
#	define XRB_DATE 20021002
#elif XRB_BUILD == 1212
#	define XRB_DATE 20021025
#elif XRB_BUILD == 1230
#	define XRB_DATE 20021112
#elif XRB_BUILD == 1233
#	define XRB_DATE 20021115
#elif XRB_BUILD == 1254
#	define XRB_DATE 20021206
#elif XRB_BUILD == 1265
#	define XRB_DATE 20021217
#elif XRB_BUILD == 1277
#	define XRB_DATE 20021229
#elif XRB_BUILD == 1476
#	define XRB_DATE 20030116
#elif XRB_BUILD == 1485
#	define XRB_DATE 20030225
#elif XRB_BUILD == 1465
#	define XRB_DATE 20030305
#elif XRB_BUILD == 1488
#	define XRB_DATE 20030328
#elif XRB_BUILD == 146804			// 1468-apr: номер повторяется в июле
#	define XRB_DATE 20030408
#elif XRB_BUILD == 1479
#	define XRB_DATE 20030419
#elif XRB_BUILD == 149004			// 1490-apr: номер повторяется в мае
#	define XRB_DATE 20030430
#elif XRB_BUILD == 1469
#	define XRB_DATE 20030509
#elif XRB_BUILD == 1472
#	define XRB_DATE 20030512
#elif XRB_BUILD == 149005			// 1490-may
#	define XRB_DATE 20030530
#elif XRB_BUILD == 146807			// 1468-jul
#	define XRB_DATE 20030708
#elif XRB_BUILD == 1475
#	define XRB_DATE 20030715
#elif XRB_BUILD == 1482
#	define XRB_DATE 20030722
#elif XRB_BUILD == 1510
#	define XRB_DATE 20030819
#elif XRB_BUILD == 1512
#	define XRB_DATE 20030821
#elif XRB_BUILD == 1537
#	define XRB_DATE 20030915
#elif XRB_BUILD == 1558
#	define XRB_DATE 20031006
#elif XRB_BUILD == 1569
#	define XRB_DATE 20031017
#elif XRB_BUILD == 1580
#	define XRB_DATE 20031028
#elif XRB_BUILD == 1595
#	define XRB_DATE 20031112
#elif XRB_BUILD == 1610
#	define XRB_DATE 20031127
#elif XRB_BUILD == 1616
#	define XRB_DATE 20031203
#elif XRB_BUILD == 1623
#	define XRB_DATE 20031210
#elif XRB_BUILD == 1629
#	define XRB_DATE 20031216
#elif XRB_BUILD == 1632
#	define XRB_DATE 20031219
#elif XRB_BUILD == 1640
#	define XRB_DATE 20031227
#elif XRB_BUILD == 1834			// срез от 9 января, не официальный билд 1834
#	define XRB_DATE 20040109
#elif XRB_BUILD == 184401			// 1844-jan: номер повторяется в феврале
#	define XRB_DATE 20040119
#elif XRB_BUILD == 1851
#	define XRB_DATE 20040126
#elif XRB_BUILD == 1828
#	define XRB_DATE 20040203
#elif XRB_BUILD == 1829
#	define XRB_DATE 20040204
#elif XRB_BUILD == 183402			// 1834-feb: номер повторяется у чекпоинта в январе и у билда в мае
#	define XRB_DATE 20040209
#elif XRB_BUILD == 1835
#	define XRB_DATE 20040210
#elif XRB_BUILD == 1844
#	define XRB_DATE 20040219
#elif XRB_BUILD == 1849
#	define XRB_DATE 20040224
#elif XRB_BUILD == 184903			// 1849-mar и 1828-apr: номера повторяются у билдов в феврале
#	define XRB_DATE 20040324
#elif XRB_BUILD == 182804
#	define XRB_DATE 20040403
#elif XRB_BUILD == 1840
#	define XRB_DATE 20040415
#elif XRB_BUILD == 1853
#	define XRB_DATE 20040428
#elif XRB_BUILD == 1833
#	define XRB_DATE 20040508
#elif XRB_BUILD == 183405			// 1834-may и 1835-jun: номера повторились в третий раз
#	define XRB_DATE 20040510
#elif XRB_BUILD == 183506
#	define XRB_DATE 20040610
#elif XRB_BUILD == 1842
#	define XRB_DATE 20040617
#elif XRB_BUILD == 1850
#	define XRB_DATE 20040625
#elif XRB_BUILD == 1841
#	define XRB_DATE 20040716
#elif XRB_BUILD == 1865
#	define XRB_DATE 20040809
#elif XRB_BUILD == 1893
#	define XRB_DATE 20040906
#elif XRB_BUILD == 1902
#	define XRB_DATE 20040915
#elif XRB_BUILD == 1911
#	define XRB_DATE 20040924
#elif XRB_BUILD == 1917
#	define XRB_DATE 20040930
#elif XRB_BUILD == 1925
#	define XRB_DATE 20041008
#elif XRB_BUILD == 1935
#	define XRB_DATE 20041018
#elif XRB_BUILD == 1936
#	define XRB_DATE 20041019
#elif XRB_BUILD == 1964
#	define XRB_DATE 20041116
#elif XRB_BUILD == 1971
#	define XRB_DATE 20041123
#elif XRB_BUILD == 1994
#	define XRB_DATE 20041216
#elif XRB_BUILD == 2008
#	define XRB_DATE 20041230
#elif XRB_BUILD == 2212
#	define XRB_DATE 20050122
#elif XRB_BUILD == 2218
#	define XRB_DATE 20050128
#elif XRB_BUILD == 2194
#	define XRB_DATE 20050204
#elif XRB_BUILD == 220502			// 2205-feb и 2205-mar: номер официального билда от 15 апреля
#	define XRB_DATE 20050215
#elif XRB_BUILD == 220503
#	define XRB_DATE 20050315
#elif XRB_BUILD == 2205
#	define XRB_DATE 20050415
#elif XRB_BUILD == 2215
#	define XRB_DATE 20050425
#elif XRB_BUILD == 2217
#	define XRB_DATE 20050727
#elif XRB_BUILD == 2232
#	define XRB_DATE 20050811
#elif XRB_BUILD == 2246
#	define XRB_DATE 20050825
#elif XRB_BUILD == 2265
#	define XRB_DATE 20050913
#elif XRB_BUILD == 2307
#	define XRB_DATE 20051025
#elif XRB_BUILD == 2365
#	define XRB_DATE 20051222
#elif XRB_BUILD == 2566
#	define XRB_DATE 20060111
#elif XRB_BUILD == 2562
#	define XRB_DATE 20060307
#elif XRB_BUILD == 2571
#	define XRB_DATE 20060316
#elif XRB_BUILD == 2559
#	define XRB_DATE 20060504
#elif XRB_BUILD == 2588
#	define XRB_DATE 20060802
#elif XRB_BUILD == 2590
#	define XRB_DATE 20060804
#else
#	error "xrb: add the date of this build"
#endif

// winsock2 — до windows.h из stdafx.h движка (иначе подключится старый winsock)
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>

// Мосту нужны закрытые поля движка: список файлов CLocatorAPI::files (аддон пишет текстуры на ходу, а движок
// читает список файлов один раз при старте) и список шейдеров CShaderManager::shaders (проверить имя: неизвестный
// шейдер — фатальная ошибка движка). Раскладку классов это не меняет, исходники движка не тронуты.
#if XRB_DATE >= 20030225			// с февраля 2003 — DirectX 9
#include <d3d9.h>
#include <d3dx9.h>
#pragma comment(lib, "d3dx9.lib")		// с 14 января 2004 stdafx.h движка её не подключает
typedef IDirect3DSurface9	xrb_surface;
typedef D3DVIEWPORT9		xrb_viewport;
typedef D3DCAPS9			xrb_caps;
#else
#include <d3d8.h>
#include <d3dx8.h>
typedef IDirect3DSurface8	xrb_surface;
typedef D3DVIEWPORT8		xrb_viewport;
typedef D3DCAPS8			xrb_caps;
#endif
#define private public
#include "stdafx.h"
#if XRB_DATE < 20030225
#include "xr_list.h"
#endif
#if XRB_DATE >= 20020605 && XRB_DATE < 20030328	// заслонители CHOM::m_pModel: на подставке они от чужого уровня
#include "fixedvector.h"
#include "frustum.h"
class CTexture; class Shader; class CVertexStream;
#include "hom.h"
#if XRB_DATE >= 20020726
#include "light.h"
#define class struct				// у CLightDB_Static поля закрыты без слова private
#include "flightscontroller.h"
#undef class
#endif
#endif
#undef private

#if XRB_DATE < 20030225
#include "xr_list.h"
#endif
#include "fixedvector.h"
#include "x_ray.h"
#if XRB_DATE >= 20030708			// CCreator разобран: уровень — IGame_Level, пул объектов — IGame_Persistant
#define private public
#include "_d3d_extensions.h"
#if XRB_DATE >= 20030722
#include "resourcemanager.h"
#endif
#include "igame_level.h"
#undef private
#if XRB_DATE >= 20030915			// IGame_Persistant -> IGame_Persistent, и окружение (небо, туман, погода) теперь в нём
#include "igame_persistent.h"
typedef IGame_Persistent	IGame_Persistant;
#else
#include "igame_persistant.h"
#endif
#include "environment.h"
#include "ispatial.h"
#define pCreator			g_pGameLevel
typedef Flight				xrLIGHT;
#else
#include "xr_creator.h"
#endif
#include "customHUD.h"
#if XRB_DATE >= 20020813			// лампы модели — у её CObject (pLights закрыт)
#define private public
#include "xr_object.h"
#undef private
#if XRB_DATE < 20030328
#include "LightTrack.h"
#endif
#else
#include "xr_object.h"
#endif
#include "xr_ini.h"
#include "xr_ioconsole.h"
#include "xr_ioc_cmd.h"
#if XRB_DATE < 20021206				// старые шрифты остались в исходниках, но уже не собираются
#include "xr_smallfont.h"
#endif
#if XRB_DATE >= 20020726			// рендер — за интерфейсом CRender_interface; мосту нужен сам CRender и список ламп CLightDB_Static
#define private public
#if XRB_DATE >= 20030225			// склад моделей очищает только его закрытая без слова private Destroy
#define friend public: friend
#if XRB_DATE >= 20040428			// типы частиц больше не объявлены заранее
#include "psystem.h"
#endif
#if XRB_DATE >= 20030408
#include "PSLibrary.h"
#include "xrRender_R1/ModelPool.h"
#else
#include "modelpool.h"
#endif
#undef friend
// движок экспортирует их как закрытые, а доступ — часть имени символа
#pragma comment(linker, "/alternatename:__imp_?Destroy@CModelPool@@QAEXXZ=__imp_?Destroy@CModelPool@@AAEXXZ")
#pragma comment(linker, "/alternatename:__imp_?Invalidate@CBackend@@QAEXXZ=__imp_?Invalidate@CBackend@@AAEXXZ")
#endif
#if XRB_DATE >= 20030328			// рендер — отдельная xrRender_R1.dll; её методы, нужные мосту, экспортирует xrRender.def
#include "render.h"
#if XRB_DATE >= 20030512			// общий с R2 portal.h различает рендеры: без этих имён взялась бы ветка R2
#define R_R1	1
#define R_R2	2
#define RENDER	R_R1
#endif
#include "xrRender_R1/FStaticRender.h"
#include "FBasicVisual.h"
#if XRB_DATE >= 20030408
#include "xrRender_R1/LightTrack.h"
#if XRB_DATE >= 20041216			// 1994: прежний CLightTrack; своего окружающего света у него больше нет
typedef CROS_impl	CLightTrack;
#define Shadowed_dwFrame	shadow_recv_frame
#define Shadowed_Slot	shadow_recv_slot
#endif
#else
#include "LightTrack.h"
#endif
#else
#include "fstaticrender.h"
#endif
#undef private
#if XRB_DATE >= 20021206			// сам объект больше не экспортируется; его методы виртуальные, указатель у движка есть
#define XRB_RENDER			(*static_cast<CRender*>(::Render))
#else
extern ENGINE_API CRender	Render_Implementation;
#define XRB_RENDER			Render_Implementation
#endif
#if XRB_DATE >= 20030708
typedef IRender_Visual		FBasicVisual;
#elif XRB_DATE >= 20030328
typedef IVisual				FBasicVisual;
#else
typedef CVisual				FBasicVisual;
#endif
#else
#include "fstaticrender.h"
#define XRB_RENDER			Render
#endif
#include "fvisual.h"
#include "fmesh.h"
#if XRB_DATE >= 20040625
#include <mmsystem.h>			// с июня 2004 ядро его не подключает
#endif
#include "xrLevel.h"
#if XRB_DATE >= 20031028			// вместо флагов — номер шейдера уровня, 0 — имя в самой модели
#define XRB_OGF_FLAGS		shader_id
#else
#define XRB_OGF_FLAGS		flags
#endif
#include "std_classes.h"
#if XRB_DATE >= 20031017			// свет моделей теперь в шейдере: проход с лампами мост описывает сам (CXrbModel)
#define private public
#define protected public
#include "Blenders/Blender.h"
#undef protected
#undef private
#endif
#if XRB_DATE < 20020307
#include "xrShader.h"
#include "Texture.h"
#else
#include "SH_Texture.h"
#endif

// С 2003 года объекты движка живут в памяти xrCore: созданное мостом для движка (и наоборот) — только через неё
#if XRB_DATE >= 20030225
#define XRB_NEW(T)			xr_new<T>
template <class T> inline void xrb_delete(T* p)	{ xr_delete(p); }
#else
#define XRB_NEW(T)			new T
template <class T> inline void xrb_delete(T* p)	{ delete p; }
#endif

#if XRB_DATE >= 20021002			// строки движка — в выровненной памяти: чужие он освободить не сможет
#define XRB_STRDUP			xr_strdup
#define XRB_FREE			xr_free
#else
#define XRB_STRDUP			strdup
#define XRB_FREE			free
#endif

// С марта 2003 файловые классы переименованы; порядок и смысл методов те же
#if XRB_DATE >= 20030305
#define CStream				IReader
#define CFS_Memory			CMemoryWriter
#define OpenChunk			open_chunk
#define Rdword				r_u32
#define Pointer				pointer
#define SkipStringZ			skip_stringZ
#define Close				close
#define Wdword				w_u32
#define Wfloat				w_float
#define WstringZ			w_stringZ
#define write_chunk			w_chunk
#define XRB_WRITE			w
#define FILE_NAME			string256
#define bv_Position			vis.sphere.P			// границы модели — в общей структуре vis_data
#define bv_Radius			vis.sphere.R
#define bv_BBox				vis.box
#else
#define XRB_WRITE			write
#endif

// С марта 2003 файловая система — в xrCore, пути — по именам из fs.ltx
#if XRB_DATE >= 20030328
#define XRB_FS				FS
#define XRB_OPEN			r_open
#define XRB_LEVEL_DIR		"$level$"
#define XRB_TEXTURES_DIR	"$game_textures$"
inline bool xrb_exist		(LPSTR fn, LPCSTR dir, LPCSTR name, LPCSTR ext)	{ return 0 != FS.exist(fn, dir, name, ext); }
inline void xrb_path		(LPSTR fn, LPCSTR dir, LPCSTR name)				{ FS.update_path(fn, dir, name); }
#else
#define XRB_FS				Engine.FS
#define XRB_OPEN			Open
#define XRB_LEVEL_DIR		Path.Current
#define XRB_TEXTURES_DIR	Path.Textures
inline bool xrb_exist		(LPSTR fn, LPCSTR dir, LPCSTR name, LPCSTR ext)	{ return 0 != Engine.FS.Exist(fn, dir, name, ext); }
inline void xrb_path		(LPSTR fn, LPCSTR dir, LPCSTR name)				{ strconcat(fn, dir, name); }
#endif

// Кэш состояния устройства — свой класс CBackend с 2003 года, до этого поле менеджера шейдеров
#if XRB_DATE >= 20030225
#define XRB_CACHE			RCache
#if XRB_DATE >= 20030722			// менеджер шейдеров стал менеджером ресурсов со счётчиками ссылок
#define XRB_SHADER_MGR		(*Device.Resources)
#else
#define XRB_SHADER_MGR		Device.Shader
#endif
#define XRB_BLENDERS		XRB_SHADER_MGR.m_blenders
#define XRB_TEXTURES		XRB_SHADER_MGR.m_textures
#define XRB_RTARGETS		XRB_SHADER_MGR.m_rtargets
inline HRESULT xrb_set_rt	(xrb_surface* rt, xrb_surface* ds)
{
	HRESULT r = HW.pDevice->SetRenderTarget(0, rt);
	return FAILED(r) ? r : HW.pDevice->SetDepthStencilSurface(ds);
}
inline HRESULT xrb_get_rt	(xrb_surface** rt)		{ return HW.pDevice->GetRenderTarget(0, rt); }
#else
#define XRB_CACHE			Device.Shader.cache
#define XRB_BLENDERS		Device.Shader.blenders
#define XRB_TEXTURES		Device.Shader.textures
#define XRB_RTARGETS		Device.Shader.rtargets
inline HRESULT xrb_set_rt	(xrb_surface* rt, xrb_surface* ds)	{ return HW.pDevice->SetRenderTarget(rt, ds); }
inline HRESULT xrb_get_rt	(xrb_surface** rt)		{ return HW.pDevice->GetRenderTarget(rt); }
#endif

#if XRB_DATE >= 20030408			// целей у кадра до четырёх (для R2)
#define XRB_CACHE_RT		XRB_CACHE.pRT[0]
#else
#define XRB_CACHE_RT		XRB_CACHE.pRT
#endif

#if XRB_DATE >= 20031006			// консоль и пространственная база движка — указатели
#define XRB_CONSOLE			(*Console)
#define g_SpatialSpace		(*g_SpatialSpace)
#else
#define XRB_CONSOLE			Console
#endif

#if XRB_DATE >= 20050204			// 2194: у моделей поля без h: shader, geom
#define XRB_GEOM			geom
#else
#define XRB_GEOM			hGeom
#endif

// Части рендера: с июля 2003 (1482) — отдельные объекты, созданные рендером вместе с уровнем
#if XRB_DATE >= 20030722
#define XRB_TARGET			(*XRB_RENDER.Target)
#define XRB_MODELS			(*XRB_RENDER.Models)
#define XRB_DETAILS			(*XRB_RENDER.Details)
#else
#define XRB_TARGET			XRB_RENDER.Target
#define XRB_MODELS			XRB_RENDER.Models
#define XRB_DETAILS			XRB_RENDER.Details
#endif

// Заголовок модели: тип и габариты. С сентября 2004 (OGF версии 4) рамка и сфера — в самом заголовке, сферу движок
// больше не считает: она здесь та же, что получалась у него из рамки
inline void xrb_ogf_header(CFS_Memory& F, BYTE type, const ogf_bbox& B)
{
	ogf_header	H; H.format_version = xrOGF_FormatVersion; H.type = type; H.XRB_OGF_FLAGS = 0;
#if XRB_DATE >= 20040906
	H.bb		= B;
	Fvector		R; R.sub(B.max, B.min); R.div(2);
	H.bs.r		= R.magnitude();
	H.bs.c.add	(R, B.min);
	F.write_chunk(OGF_HEADER, &H, sizeof(H));
#else
	F.write_chunk(OGF_HEADER, &H, sizeof(H));
	F.write_chunk(OGF_BBOX, (void*)&B, sizeof(B));
#endif
}
#if XRB_DATE >= 20040906
#define OGF_CHIELDS_L		OGF_CHILDREN_L
#endif

#include "xrb_proto.h"
#include "xrb_json.h"
#include "xrb_server.h"
#include "xrb_frame_shm.h"
