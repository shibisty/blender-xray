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
#include <d3d8.h>
#include <d3dx8.h>
#define private public
#include "stdafx.h"
#include "xr_list.h"
#if XRB_DATE >= 20020605			// заслонители CHOM::m_pModel: на подставке они от чужого уровня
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

#include "xr_list.h"
#include "fixedvector.h"
#include "x_ray.h"
#include "xr_creator.h"
#include "customHUD.h"
#if XRB_DATE >= 20020813			// лампы модели — у её CObject (pLights закрыт)
#define private public
#include "xr_object.h"
#undef private
#include "LightTrack.h"
#else
#include "xr_object.h"
#endif
#include "xr_ini.h"
#include "xr_ioconsole.h"
#include "xr_ioc_cmd.h"
#include "xr_smallfont.h"
#if XRB_DATE >= 20020726			// рендер — за интерфейсом CRender_interface; мосту нужен сам CRender и список ламп CLightDB_Static
#define private public
#include "fstaticrender.h"
#undef private
extern ENGINE_API CRender	Render_Implementation;
#define XRB_RENDER			Render_Implementation
typedef CVisual				FBasicVisual;
#else
#include "fstaticrender.h"
#define XRB_RENDER			Render
#endif
#include "fvisual.h"
#include "fmesh.h"
#include "xrLevel.h"
#include "std_classes.h"
#if XRB_DATE < 20020307
#include "xrShader.h"
#include "Texture.h"
#else
#include "SH_Texture.h"
#endif

#if XRB_DATE >= 20021002			// строки движка — в выровненной памяти: чужие он освободить не сможет
#define XRB_STRDUP			xr_strdup
#define XRB_FREE			xr_free
#else
#define XRB_STRDUP			strdup
#define XRB_FREE			free
#endif

#include "xrb_proto.h"
#include "xrb_json.h"
#include "xrb_server.h"
#include "xrb_frame_shm.h"
