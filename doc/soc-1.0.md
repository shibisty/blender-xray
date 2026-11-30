# Хост X-Ray 1.0 (ТЧ): R1 и R2 на DX9

Исходники: `github.com/OpenXRay/xray` — **не путать с `OpenXRay/xray-16`** (ЗП 1.6 с R1–R4 и GL). Это
отдельный репозиторий: дерево GSC **X-Ray 1.0, «Patch 1.0007rc1»** (коммит `ff6e880`, 24.03.2019) — неизданный
кандидат патча после последнего официального 1.0006. Рендеров два: `xr_3da/xrRender_R1` и `xr_3da/xrRender_R2`
(+ общий `xr_3da/xrRender`), только DX9 (`d3d9.h`); `CEngineAPI::Initialize` грузит `xrRender_R1.dll` или
`xrRender_R2.dll`. R3/R4 в дереве нет.

Поверх 1.0007rc1 в репозитории три правки сообщества (июнь 2019): нет вылета при отсутствии звука
(`xrSound`), при отсутствии текстуры (`xrRender/Texture.cpp`: `Debug.fatal` → `Msg`), исправление
контролёра в `xrGame`. Для музея берём **`ff6e880` без них** — рендер ровно как у GSC. Отличие 1.0007rc1 от
релиза 1.0006 сверяется снимками (план, риски).

Решение `trunk/xr_3da/XR_3DA.sln` — **VS2005** (формат 9.00, проекты `.vcproj` 8.00), x86, STLport из
`SDK/stlport`, вывод в `x:\binaries`, `x:\libraries`, `x:\intermediate` (у GSC диск `X:` — `subst`).

## Как устроен хост: ни строчки в коде движка

`CEngineAPI::Initialize` (`xr_3da/EngineAPI.cpp`) грузит рендер (`xrRender_R1.dll` или, с ключом `-r2`/`-r2a`,
`xrRender_R2.dll`) и затем **`xrGame.dll` по имени** и берёт из неё `xrFactory_Create/xrFactory_Destroy`. Движок
создаёт через фабрику только три класса:

| CLSID | где | у нас |
|---|---|---|
| `CLSID_GAME_PERSISTANT` | `Startup()` в `x_ray.cpp` | `CXrbPersistent : IGame_Persistent` — окружение из базового класса, без префетча объектов, без паузы |
| `CLSID_GAME_LEVEL` | `CApplication::OnEvent(eStart)` | `CXrbLevel : IGame_Level` — `net_Start` → базовый `IGame_Level::Load` (CForm, `Render->level_Load`, секторы) |
| `CLSID_HUDMANAGER` | `IGame_Level::Load` | `CXrbHUD : CCustomHUD` — пусто |

Поэтому хост = **оригинальные `xr_3da.exe`, `xrRender_R1.dll`, `xrRender_R2.dll`, `xrCore.dll`…** + наш
`xrGame.dll` (проект `xrBridgeGame`) в отдельном каталоге `x:\binaries_xrb`. Рендеры работают как в игре.

Что рендеры берут у «игры» (проверено по `xrRender*`): `g_pGameLevel->ObjectSpace` (CForm уровня — HOM,
секторы, свет), `pHUD->Render_First/Last`, `CurrentViewEntity()` (может быть NULL),
`g_pGamePersistent->OnRenderPPUI_*`, `m_pMainMenu` (NULL), `LoadTitle`, `RegisterModel`,
`m_game_params.m_game_type`. Всё это есть в базовых классах движка.

## Кадр

- Окно: `ShowWindow(SW_HIDE)` и `Device.b_is_Active = TRUE` каждый кадр (иначе `CRenderDevice::Run` не рисует).
  Ключ `-xrb_show` оставляет окно видимым.
- Размер: в окне D3D9 размер буфера — `psCurrentVidMode` (`CHW::selectResolution`), смена — `Device.Reset`.
- Камера: как `CCameraManager::ApplyDevice`, без эффекторов. `fFOV` — вертикальный, `fASPECT` = высота/ширина.
- Снятие: `seqRender` с `REG_PRIORITY_LOW` — после уровня (`NORMAL`), до статистики и консоли;
  `HW.pBaseRT` → `StretchRect` (снимает MSAA) → `GetRenderTargetData` → RGBA32F снизу вверх.
- Гамма: в окне D3D9 `SetGammaRamp` не действует, поэтому применяем `Device.Gamma.GenLUT` к пикселям сами
  (как выглядела бы игра в полноэкранном режиме). Выключается полем `gamma: 0`.

## Модели из Blender

`IRender_interface::model_Create(name, IReader* data)` грузит OGF из памяти (`CModelPool::Create` →
`Instance_Load(name, data)`), поэтому модели идут по TCP без файлов. `ModelPool` кэширует по имени — у каждой
ревизии своё имя `xrb\o<oid>_r<rev>`, старая удаляется `model_Delete(V, TRUE)`. Объект — `ISpatial + IRenderable`
в `g_SpatialSpace`, рендер сам находит его в секторах и освещает (`ROS`, hemi по CForm).

## Запуск (это делает аддон)

```
cd <игра ТЧ>            (там fsgame.ltx; $fs_root$ = текущий каталог)
x:\binaries_xrb\xr_3da.exe -xrb_port 47001 -overlaypath x:\binaries_xrb\xrb_appdata\ -nosound -noprefetch [-r2|-r2a]
```

`-overlaypath` — штатный ключ `CLocatorAPI`: свой `$app_data_root$` и `$logs$` (user.ltx и логи хоста не
трогают настройки игры). Путь без пробелов (`sscanf %[^ ]`). Рендер выбирается ключом `-r2`/`-r2a`, без
ключа — `renderer` из user.ltx (аддон пишет `renderer_r1`).

## Сборка

1. Исходники: `tools\fetch_museum.bat` (клон в `museum\soc-1.0`, закреплённый коммит).
2. Тулчейн оригинала: VS2005 SP1, DirectX SDK того времени (`d3dx9.h`, `dxguid`, `dinput8`), VC++ Directories:
   `SDK\stlport` первым в include, затем DX SDK; `subst X: <каталог для вывода>`.
   Сначала собирается **оригинальное** решение `XR_3DA.sln` (Release) — это и есть экспонат.
3. `python hosts\soc-1.0\install.py` — кладёт `xrBridgeGame` в `trunk\xr_3da\` и пишет `XR_3DA_xrb.sln`.
4. Собрать `xrBridgeGame` в `XR_3DA_xrb.sln` (та же конфигурация, что движок: макросы `DEBUG`/`MIXED` меняют
   раскладку классов движка). После сборки `post_build.bat` копирует движок в `x:\binaries_xrb`.

## Дальше

- DX8: история X-Ray 1.0 (`github.com/ugozapad/gitxray`, 2002–2007) — до 10.05.2004 рендер на DX8, затем DX9
  (R1, потом R2). Тот же хост подходит к сборкам, у которых уже есть фабрика `xrGame.dll` и `IGame_Level`.
- Экспорт OGF ТЧ из Blender (`object.put`) — по коду blender-xray.
