# Экспонат openxray: OpenXRay (OpenXRay/xray-16, ветка dev)

Рендеры: **R2a**, **R2**, **R2.5**, **R3**, **R4** — все из `xrRender_R4` (Direct3D 11), и **OpenGL** (`xrRender_GL`,
консоль `renderer_rgl`). R1 в OpenXRay убран. Процесс 64-битный: ограничение адресного пространства 32-битных
экспонатов (сцена в 15 млн вершин, копии OGF) здесь не мешает.

Сборка: `build.bat -Exhibit openxray` — **только явно**, в `all` не входит; сначала должен быть собран `cop-1.6`
(данные игры берутся из `runtime\cop-1.6\gamedata`).

## Исходники

- Подмодуль `museum/openxray` = `github.com/OpenXRay/xray-16` @ **`e973013`** (23.11.2026, ветка `dev`) со своими
  подмодулями `Externals` (LuaJIT, luabind, imgui, GameSpy, AGS_SDK, gli…).
- Пакеты NuGet (SDL2, DirectXTex) — `nuget restore src\engine.sln`, как в CI OpenXRay; `nuget.exe` скачивается в
  `deps\` один раз.
- Собирается цель `XR_3DA` решения `src\engine.sln` (`xrEngine.exe`), `x64`: зависимости уровня решения нужны
  LuaJIT (BuildVm генерирует `lj_ffdef.h` и др.).
  Наборы инструментов — как у остальных экспонатов (`/p:PlatformToolset`).

## Мост

В OpenXRay `xrEngine.exe` связан с `xrGame.dll` **по импорту**: берёт экспорт `xrGame` (класс `xrGameModule`) и зовёт
`create_persistent()`. Поэтому мост собирается вместо проекта игры: `hosts/openxray/xrBridgeGame/xrGame.vcxproj`
кладётся на место `src\xrGame\xrGame.vcxproj` (тот же GUID — `xr_3da` ссылается на него и линкуется с его
`xrGame.lib`), исходники моста — в `src\xrBridgeGame`. Свойства сборки — общие `xray.props` дерева.

Отличия от ЗП 1.6:

| Что | ЗП 1.6 | OpenXRay |
|---|---|---|
| вход в DLL игры | `xrFactory_Create` по CLSID | экспорт `xrGame` (`GameModule`); фабрика пустая |
| уровень | фабрика `CLSID_GAME_LEVEL` | `IGame_Persistent::CreateLevel/DestroyLevel` |
| список уровней | `pApp->Levels`, `pApp->Level_ID` | свой обход `$game_levels$`, `g_pGamePersistent->Level_ID`, `Level_Scan` после `stage rescan` |
| экран загрузки, меню | не обязательны | `m_pLoadingScreen`, `m_pMainMenu` обязательны — заглушки |
| материалы игры | у игры | `GMLib.Load()` в `OnAppStart` (жёстким моделям нужен `default_object`) |
| объект сцены | `ISpatial` + `IRenderable` | `SpatialBase` + `RenderableBase`, `renderable_Render(context_id, root)` |
| время окружения | `CEnvironment` | уровень отдаёт `GetEnvironmentGameTime`… (мост по-прежнему ставит `SetGameTime`) |
| окно | `Device.m_hWnd` | SDL: окна своего процесса прячутся через `EnumWindows`; `rs_always_active on` |
| снимок кадра | `ScreenshotAsyncBegin/End` | нет — **правка 0001**: `Screenshot(SM_FOR_MEMORY)` в `OnRender` моста |
| лучи CDB | `ray_options` + `ray_query` | режим — аргументом `ray_query` (`XRB_OXR` в `common/xrb_bake.h`) |

## Правки

- `0001-screenshot-to-memory.patch` — режим снимка `SM_FOR_MEMORY = 4` в `IRender::ScreenshotMode`: кадр базового
  RT в `CMemoryWriter` вызывающего как `{u32 w, u32 h, BGRX сверху вниз}`. DX11 — `CaptureTexture` (уже был в
  `Screenshot`) + `Convert` в BGRA при другом формате; OpenGL — `glReadPixels` из базового RT. Остальной код
  рендеров не меняется.
- `0002-xrcdb-no-asm-listing.patch` — без листинга `.asm` у `xrCDB_box/frustum/ray.cpp` (`AssemblerOutput` в
  `xrCDB.vcxproj`): MSVC 14.52 с LTCG падает на его записи (C1083 «Invalid argument», LNK1257). На код не влияет.

## Ресурсы

- `runtime\openxray\gamedata`: `textures`, `meshes`, `levels`, `anims`, `sounds`, `ai`, `spawns` — **ссылки**
  (junction) на `runtime\cop-1.6\gamedata` (второй копии нет; аддон пишет текстуры сцены и подставку туда же);
  `*.xr` — копия; `configs`, `scripts` — 1.6.02 из экспоната ЗП, поверх — `res\gamedata` OpenXRay
  (`openxray.ltx`, меню настроек); `shaders` — оригинальные 1.6.02, поверх — `res\gamedata\shaders` OpenXRay (полный
  набор у него только `gl`; для `r1/r2/r3` — правки поверх шейдеров игры, R4 без оригинального `r3` не стартует).
- Запуск: `-nosplash`, `-no_cdb_cache` (CForm подставки меняется на каждом запекании HEMI).

## Состояние

Код написан, первая сборка — у пользователя. Ожидаемые места для правок после неё: имена свойств пакетов NuGet в
`xrGame.vcxproj` (версия SDL2 закреплена под `e973013`), предупреждения уровня 2 в общем коде моста.
