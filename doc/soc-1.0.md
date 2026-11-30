# Хост X-Ray 1.0 (ТЧ): R1 и R2 на DX9

## Исходники и сборка на VS2022

Оригинальное дерево GSC — `github.com/OpenXRay/xray` (не путать с `OpenXRay/xray-16` — это ЗП 1.6 с R1–R4 и GL),
коммит `ff6e880` «Patch 1.0007rc1» — неизданный кандидат патча после последнего официального 1.0006. Его проекты —
VS2005 + STLport 5.1 + DirectX SDK с DirectPlay; на современной студии без правок не собираются.

Поэтому строим из **`github.com/xrmodder/x-ray`** (коммит `2472299`, 18.05.2025): те же исходники GSC 1.0007rc1,
переведённые на **VS2022 (v143, Win32)**, без STLport, со всеми зависимостями внутри
(`Sources\Externals`: DirectX SDK Aug 2007 и June 2010 — заголовки и библиотеки, boost 1.30, Xiph, OpenAL, EAX,
BugTrap, ODE, zlib, Loki). Каталоги переименованы: `xr_3da` → `Sources\xrEngine` (exe — `xrEngine.exe`),
`xrXMLParser` → `xrCore\xrXMLParser`, `xrLua\src` → `xrLua\LuaJIT\src`.

**Сверка с GSC ff6e880** (`diff -w`, без файлов проектов и `xrGame`):

| каталог | отличия |
|---|---|
| `xrRender_R1`, `xrRender_R2` | только `#pragma comment(lib, "xrEngine")` |
| `xrRender` (общий код R1/R2) | `light::export` → `_export` (ключевое слово), без `std::binary_function`/`unary_function` (удалены в C++17), `construct/destroy` аллокатора через placement new |
| `xrEngine` (бывший `xr_3da`) | заголовок окна, `dxerr8.h` → `dxerr.h`, тот же `binary_function`, иконки; **ошибка порта** в `CEnvelope::ScaleKeys` (новая неинициализированная переменная цикла) — наша правка `patches/0001` возвращает строку GSC (проекты собираются с `/Zc:forScope-`, как оригинал) |
| `xrCore` | `FixedMap` (`template` для зависимого имени), `is_polymorphic` → `std::`, `dxerr9` → `dxerr`, `BOOST_NO_EXCEPTIONS`, строки в логе |
| `xrSound` | DirectSound8-интерфейсы → базовые (нет в новых SDK) |
| `xrLua`, `xrCDB`, `xrParticles` | перенос каталогов, LuaJIT `ljit_dasm` |

Код рендеров и шейдеры — как у GSC. Шейдеры и конфиги (`trunk\resources`) в дереве xrmodder отсутствуют —
берём их из GSC `ff6e880` (частичный клон, только `trunk/resources`).

Отличие от релиза, о котором стоит помнить: рендеры компилируют HLSL при запуске через **D3DX9_43** (DirectX SDK
June 2010), а релизный ТЧ — через свою, более раннюю D3DX. Байт-код шейдеров может немного отличаться; сверка —
снимки с релизного 1.0006 (шаг приёмки).

### `build.bat`

`build.bat` → `build.ps1` (PowerShell 5.1), одна команда:

1. **Проверка:** git; Visual Studio 2022 или новее с C++ (`vswhere`), MSBuild, набор инструментов **v143 Win32**.
   Больше ничего ставить не нужно: DirectX SDK и прочие зависимости — в дереве.
2. **Исходники — подмодули git** (коммиты закреплены в репозитории, `.gitmodules`): `museum\soc-1.0` —
   xrmodder `2472299`, `museum\soc-1.0-gsc` — GSC `ff6e880` (целиком: шейдеры и конфиги из `trunk/resources`,
   оригинал для сверки, xrLC для запекания). Каждый запуск — `submodule update --init --force` и сброс прошлых
   правок (`reset --hard` + `clean`; `Output\` остаётся).
3. **Правки:** `hosts\soc-1.0\patches\*.patch` (`git apply`); мост — в `Sources\xrEngine\xrBridgeGame`.
4. **Сборка:** `MSBuild X-Ray.sln /t:xrEngine;xrRender_R1;xrRender_R2` (зависимости по решению), затем
   `xrBridgeGame.vcxproj` → `Output\Bridge\xrGame.dll`. Логи — `museum\soc-1.0\Output\build_*.log`.
5. **Раскладка** `runtime\soc-1.0`: `bin\` (движок, рендеры, мост как `xrGame.dll`, `EAX.dll`; если в системе нет
   `d3dx9_43.dll` — из пакета NuGet `Microsoft.DXSDK.D3DX`), `gamedata\`, `fsgame.ltx`, `appdata\`.
   - **С игрой** (`-Game "<каталог ТЧ>"`, запоминается в `game_path.txt`): копия (robocopy, только новое) из её
     распакованной `gamedata` — `shaders.xr`, `shaders_xrlc.xr`, `gamemtl.xr`, `lanims.xr`, `particles.xr`,
     `senvironment.xr`, `config`, `textures`, `levels`, `meshes`, `anims`. Игра не меняется.
   - **Шейдеры HLSL и `*.s`** — всегда из GSC `ff6e880` поверх: они под этот движок (1.0007rc1), а у игры — 1.0006.
   - Без игры — шейдеры и конфиги GSC (запуска пока нет: нужен `xrb_kit`).

Ключи: `-Config Release|Mixed|Debug`, `-Game <каталог ТЧ>`, `-NoFetch`, `-Rebuild`. Диск `X:` не используется.

## Как устроен хост: ни строчки в коде движка

`CEngineAPI::Initialize` (`xrEngine\EngineAPI.cpp`) грузит рендер (`xrRender_R1.dll` или, с ключом `-r2`/`-r2a`,
`xrRender_R2.dll`), затем **`xrGame.dll` по имени** и берёт из неё `xrFactory_Create/xrFactory_Destroy`. Движок
создаёт через фабрику только три класса:

| CLSID | где | у нас |
|---|---|---|
| `CLSID_GAME_PERSISTANT` | `Startup()` в `x_ray.cpp` | `CXrbPersistent : IGame_Persistent` — окружение из базового класса, без префетча объектов, без паузы |
| `CLSID_GAME_LEVEL` | `CApplication::OnEvent(eStart)` | `CXrbLevel : IGame_Level` — `net_Start` → базовый `IGame_Level::Load` (CForm, `Render->level_Load`, секторы) |
| `CLSID_HUDMANAGER` | `IGame_Level::Load` | `CXrbHUD : CCustomHUD` — пусто |

Хост = `xrEngine.exe`, `xrRender_R1.dll`, `xrRender_R2.dll`, `xrCore.dll`… + наш `xrGame.dll` (проект
`xrBridgeGame`). Рендеры работают как в игре.

Что рендеры берут у «игры»: `g_pGameLevel->ObjectSpace` (CForm уровня — HOM, секторы, свет),
`pHUD->Render_First/Last`, `CurrentViewEntity()` (может быть NULL), `g_pGamePersistent->OnRenderPPUI_*`,
`m_pMainMenu` (NULL), `LoadTitle`, `RegisterModel`, `m_game_params.m_game_type` — всё есть в базовых классах.

## Кадр

- Окно: `ShowWindow(SW_HIDE)` и `Device.b_is_Active = TRUE` каждый кадр (иначе `CRenderDevice::Run` не рисует).
  Ключ `-xrb_show` оставляет окно видимым.
- Размер: в окне D3D9 размер буфера — `psCurrentVidMode` (`CHW::selectResolution`), смена — `Device.Reset`.
- Камера: как `CCameraManager::ApplyDevice`, без эффекторов. `fFOV` — вертикальный, `fASPECT` = высота/ширина.
- Снятие: `seqRender` с `REG_PRIORITY_LOW` — после уровня (`NORMAL`), до статистики и консоли;
  `HW.pBaseRT` → `StretchRect` (снимает MSAA) → `GetRenderTargetData` → RGBA32F снизу вверх.
- Гамма: в окне D3D9 `SetGammaRamp` не действует — хост применяет `Device.Gamma.GenLUT` к пикселям сам.

## Модели из Blender

`model_Create(name, IReader* data)` грузит OGF из памяти (`CModelPool::Create` → `Instance_Load(name, data)`) —
модели идут по TCP без файлов. У каждой ревизии своё имя `xrb\o<oid>_r<rev>` (кэш `ModelPool`), старая удаляется
`model_Delete(V, TRUE)`. Объект — `ISpatial + IRenderable` в `g_SpatialSpace`; рендер освещает его сам (`ROS`).

## Запуск (это делает аддон)

- **Без игры:** cwd = `runtime\soc-1.0` (её `fsgame.ltx`, `$app_data_root$ = appdata\`).
- **С игрой ТЧ** (необязательно — её текстуры и уровни): cwd = каталог игры, `-overlaypath <appdata>\`
  (штатный ключ `CLocatorAPI`; путь без пробелов).

```
bin\xrEngine.exe -xrb_port 47001 -nosound -noprefetch [-r2|-r2a] [-overlaypath <appdata>\]
```

## Без игры: чего не хватает (набор `xrb_kit`)

- **`shaders.xr`** — библиотека «блендеров» (имя шейдера → класс + параметры). `Device::Create` без неё падает
  (`R_ASSERT`), а `CApplication` сразу берёт шейдер `font`. Движок умеет их сохранять сам:
  `Render->blender_create(CLSID)` + `IBlender::Save`. План: режим `-xrb_genlib` в `DllMain` моста (до
  `Device.Create`) — собрать библиотеку классами самого рендера. Нужные движку имена: `font`, `hud\default`,
  `effects\screen_set`, `effects\glow`, `effects\wallmark`, `details\set`, `editor\wire`…; часть (`clouds`,
  `portal`, `postprocess`, `distort`…) уже есть как `*.s` — Lua-скрипты имеют приоритет (`_lua_HasShader`).
- **Текстуры по имени** (небо и облака из погоды, `fx\fx_sun`, шрифты, `ui\ui_load`…): без файла оригинал падает
  (`Debug.fatal` в `CRender::texture_load`) — набор кладёт нейтральные DDS.
- **Уровень-подставка** `levels\xrb_stage` (один сектор, CForm) — в формате уровня ТЧ.

## Дальше

- `xrb_kit` (выше) → первый запуск без игры.
- Экспорт OGF ТЧ из Blender (`object.put`) — по коду blender-xray.
- Шейдеры X-Ray как ноды Blender — `doc/materials.md`.
- DX8: история X-Ray 1.0 (`github.com/ugozapad/gitxray`, 2002–2007) — до 10.05.2004 рендер на DX8.
