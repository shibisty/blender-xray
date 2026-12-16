# Экспонаты ogsr-soc и ogsr-cop: OGSR Engine (x64) на ресурсах Тени Чернобыля и Зова Припяти

OGSR Engine — развитие движка ТЧ командой OGSR: x64, многопоточный рендер, DX11 с DLSS/FSR3, новые эффекты
(SSS, SSR, объёмный туман). Рендер один — **R4** (`xrRender_R4`, Direct3D 11), выбора нет. Движок, рендер и игра
собираются статически в один `xrEngine.exe`.

Два экспоната из одного репозитория, общий хост `hosts/ogsr`:

| Экспонат | Ветка дерева | Коммит | Релиз CI (30.11.2026) | Данные |
|---|---|---|---|---|
| `ogsr-soc` | `main` | `68fbac8` (тег `3.612_SoC`) | `OGSR_Engine_SHOC_EDITION_x64_3.613`, 17:56 UTC | ТЧ 1.0006 + `Game/Resources_SoC_1.0006` |
| `ogsr-cop` | `main_cop_cs` | `e5c1798` (тег `3.616_CoP`) | `OGSR_Engine_COP_EDITION_x64_3.615`, 18:26 UTC | ЗП 1.6.02 + `Game/Resources_CoP_1.6.02` |

Сборка: `build.bat -Exhibit ogsr-soc [-Game "<каталог ТЧ>"]`, `build.bat -Exhibit ogsr-cop [-CopGame "<каталог ЗП>"]`
— **только явно**, в `all` не входят. Без `-Game`/`-CopGame` пути берутся из `runtime\soc-1.0\game_path.txt` и
`runtime\cop-1.6\game_path.txt`.

## Исходники

- Подмодули `museum/ogsr-soc` и `museum/ogsr-cop` = `github.com/OGSR/OGSR-Engine`, неглубокие (`shallow = true`).
  Коммиты — последние в ветках до времени сборки релизов с GitHub (время сборки и номер CI — 3.613 и 3.615 —
  записаны в exe релиза).
- **Внешние компоненты.** Перед сборкой CI запускает `Update_Components.cmd` дерева: 14 репозиториев клонируются
  с плавающих веток (`DirectXTex`, `DLSS`, `FidelityFX-SDK`, `mimalloc`, `zstd` …). Здесь они закреплены на
  последних коммитах веток до времени сборки релиза — `hosts/ogsr/components.txt`. Клоны лежат в
  `deps\ogsr\<имя>-<коммит>` (около 1,5 ГБ, из них DLSS — 0,9 ГБ), в дереве — ссылки (junction) на них; пути
  компонентов закрыты `.gitignore` дерева. Ветки отличаются только `zstd`: между двумя сборками в `dev` вошёл
  коммит `ead8791`.
- **CRLF.** Раннер Windows у CI получает файлы с `core.autocrlf=true`. `msvcbuild.bat` (LuaJIT собирается
  NMake-проектом) с LF в `cmd.exe` не работает, поэтому сборка ставит подмодулям и клонам компонентов
  `core.autocrlf true` и выбирает файлы заново.
- Код дерева не тронут, патчей нет.

## Сборка

CI собирает `Engine.sln`, где `XR_3DA` (exe) зависит от `xrGame`. Сборка экспоната обходится без решения:

1. Библиотеки — по одной, в порядке зависимостей решения, с `BuildProjectReferences=false`:
   `libogg_static … LuaJIT … DirectXTex DiscordRPC ffx_* xrCore Luabind xrCDB xrSound xrParticles xrRender_R4`.
2. `XR_3DA.vcxproj` с `ForceImportAfterCppTargets=hosts\ogsr\xrb_inject.targets`: этот файл убирает из проекта
   ссылку на `xrGame.vcxproj` и добавляет `hosts\ogsr\xrBridgeGame\xrBridgeGame.vcxproj`. Файлы дерева не меняются.

Подробности:

- Конфигурация `Release|x64`, набор инструментов выбирает `OgsrBuildProps.props` дерева (VS 2026 — v145).
- Переменные CI: `APPVEYOR_BUILD_VERSION` (3.613 / 3.615) и `APPVEYOR_REPO_NAME` попадают в exe
  (`ogsr_build_info.hpp`), `CONFIGURATION_GA` — в `resource.rc` (без неё — RC2104).
- `SolutionDir` — корень дерева **без** «\» в конце. С двойной «\\» в путях MSVC v145 при LTCG не создаёт
  листинги `.asm` (проекты просят `/FAs`): C1083 «Invalid argument», LNK1257. Воспроизводится на файле из двух
  строк: `cl /GL /FAs /Fa"<каталог>\\out\\"` + `link /LTCG`.
- Переменная окружения `NoDefaultCurrentDirectoryInExePath` ломает `call msvcbuild.bat` в NMake-проекте LuaJIT —
  сборка её снимает.
- Ветка ЗП: `xr_object_list.cpp` движка берёт `NET_Packet::r_advance/w_seek` из `xrNetServer`, а тот подключён
  только к `xrGame` (ссылки статических библиотек транзитивны). `xrb_inject.targets` подключает `xrNetServer` к
  `XR_3DA` напрямую, если проект есть, а сборка добавляет его в список библиотек.
- Выходы — в `_LIB`, `_TEMP` и `bin_x64` дерева (закрыты его `.gitignore`), журналы — `ogsr_engine\_TEMP\xrb`.

## Мост

`hosts/ogsr/xrBridgeGame` — мост cop-1.6, перенесённый на API OGSR, общий для обеих веток. Статическая
библиотека вместо `xrGame.lib`:

- **Точка входа.** `CEngineAPI::Initialize` берёт `extern "C" xrFactory_Create/xrFactory_Destroy` и вызывает
  `AttachGame()` — мост даёт все три (классы «игры», уровня и HUD).
- **Символы игры.** `xrEngine` и `xrRender_R4` берут из xrGame несколько глобальных: флаги встроенного редактора
  погоды, `Is3dssZoomed` (3D-прицел), конструктор `CImGuiEditor` — `xrb_engine_links.cpp`, с нейтральными
  значениями. Заголовок редактора у веток в разных папках — выбор через `__has_include`. У ветки ЗП `CCustomHUD`
  наследует `CUIResetNotifier` — у HUD моста пустой `OnUIReset`. Имя экспоната в ответе `hello` задаёт сборка
  (`XrbExhibit`).
- **Рендер мира.** В OGSR `IGame_Level::OnRender` пуст: `Calculate()` и `Render()` вызывает уровень игры
  (`CLevel::OnRender`). Мост делает то же.
- **Экран загрузки.** Движок обращается к нему без проверки (`Level_Set`, `load_draw_internal`); игра ставит
  `UILoadingScreen` в `CGamePersistent::PreStart`, мост — пустой.
- **Уровень.** `$level$` ставит только `Level_Set`, поэтому `Level_ID(…, bSet = true)`.
- **ROS.** `CROS_impl::update` (слежение за освещённостью объекта для игры) приводит каждый динамический объект
  к `CObject` без проверки: у объектов сцены `pROS_Allowed = false`.
- **API.** `IRenderable` больше не пространственный (`CXrbObject : ISpatial, IRenderable`),
  `renderable_Render(context_id, root)`, `add_Visual(context_id, root, visual, xform)`; у `IGame_Level`,
  `IGame_Persistent` и `CCustomHUD` новые чистые виртуальные — заглушки; `FS.rescan_physical_pathes()`.
- **Снимок.** У рендера нет `ScreenshotAsyncBegin/End`, только снимок в файл. Как в lost-alpha-dc, мост подменяет
  `IDXGISwapChain::Present` (таблица — от временной цепочки обмена: тот же класс DXGI, что у цепочки
  `FLIP_DISCARD` движка) и перед настоящим `Present` копирует задний буфер (`xrb_dx11_present.h`).
- **Гамма.** Гамма-рампы в OGSR нет (`rs_c_gamma` и др. закомментированы, яркость — `ssfx_gamma` в шейдере):
  кадр отдаётся как есть.
- **Окно.** Без фокуса окна движок не рисует кадр (`b_is_Active`) — аддон пишет `rs_always_active on`.
- **Настройки.** Свой файл настроек OGSR — `user_ogsr.ltx`; аддон запускает хост с `-ltx user.ltx`, как у всех
  экспонатов.

## Ресурсы

Нужна установленная игра с распакованной `gamedata`: ТЧ 1.0006 для `ogsr-soc` (та же, что у soc-1.0), ЗП 1.6.02 для
`ogsr-cop` (та же, что у cop-1.6). Раскладка `runtime\ogsr-<soc|cop>`:

- `bin` — `xrEngine.exe`, `OpenAL32.dll`, `nvngx_dlss.dll`, `dbghelp.dll`, `xrEngine.pdb` (жёсткие ссылки на `bin_x64`
  дерева). Корень игры — на уровень выше `bin`.
- `gamedata` — слияние ссылками: `gamedata` игры, сверху `gamedata` из `Game\Resources_*` дерева (шейдеры,
  конфиги и скрипты OGSR — то же, что лежит в архиве релиза). `levels`, `textures`, `meshes` — свои папки (туда
  пишет аддон).
- `fsgame.ltx` — пишет сборка. `$game_weathers$` и `$game_weather_effects$` — **только у ЗП**: по наличию этого
  пути OGSR выбирает погоду формата ЗП (`config\environment\*.ltx`), а у ТЧ погода — секции `system.ltx`
  (иначе FATAL «Can't open section 'environment'»).

Копий нет, игра и репозиторий должны быть на одном диске.

## Состояние

**ogsr-soc работает (16.12.2026)** на ресурсах ТЧ 1.0006 и `Resources_SoC_1.0006`: F12 в Blender 5.1 на R4 —
уровень-подставка, объекты и текстуры из Blender, тень солнца. В журнале движка нет FATAL. Вьюпорт не проверялся.

**ogsr-cop работает (16.12.2026)** на ресурсах ЗП 1.6.02 и `Resources_CoP_1.6.02`: F12 в Blender 5.1 на R4 — то же
самое, погода формата ЗП. В журнале движка нет FATAL. Вьюпорт не проверялся.

Промежуточные файлы сборки (`_TEMP`, около 2 ГБ на дерево) после проверки удалены; следующая сборка соберёт
библиотеки заново.
