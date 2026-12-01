# Экспонат cs-1.5: X-Ray 1.5 (S.T.A.L.K.E.R.: Чистое небо)

Рендеры: **R1**, **R2a**, **R2**, **R2.5** (R2 + лучи солнца, мягкие частицы, вода; DX9), **R3** (DX10).

## Исходники

- Подмодуль `museum/cs-1.5` = `github.com/OpenXRay/xray-15` @ **`1d76182`** «Initial commit (without editors)»,
  23.08.2014 — дерево GSC 1.5.10 до правок OpenXRay (ветки `master`/`dev`/`xd_dev` уже меняют рендеры:
  89/274/277 файлов в `engine/layers`). Проекты VS2013 (v120), Win32; зависимости — в `cs/sdk` (boost 1.30,
  Xiph, OpenAL, nvapi, ATI) и `cs/3rd party` (BugTrap, LuaJIT 1.1.4, luabind, ODE).
- Рендеры: `cs/engine/layers/xrRenderPC_R1|R2|R3` + общие `xrRender`, `xrRenderDX9`, `xrRenderDX10`; интерфейс
  рендера — `xrAPI` (`IRenderVisual`, фабрики), `HW` живёт внутри рендер-DLL.
- Правки совместимости (только сборка на VS2022+, не код рендеров) — `hosts/cs-1.5/patches/*.patch`; настройки
  компилятора для всех проектов — `hosts/cs-1.5/compat/xrb.override.props` (C++14, без /GL и листингов,
  `_SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS`).
- DirectX SDK June 2010: `$(DXSDK_DIR)` → `deps\dxsdk_jun2010` (ссылки на `museum\soc-1.0\Sources\Externals\DXSDK_Jun2010`).

## Ресурсы

Из **архивов установленной игры** (`resources\*.db`, `patches\xpatch_*.db`, `levels\*.db`): `runtime\cs-1.5\fsgame.ltx`
повторяет `fsgame.ltx` игры, но `$arch_dir_*$` указывают в каталог игры, а `$game_data$` — в `runtime\cs-1.5\gamedata`
(только текстуры сцены Blender и уровень-подставка). Распакованная `gamedata` игры не подключается: в ней могут
быть свои правки шейдеров, а экспонат — оригинальные шейдеры 1.5.10.

## Мост (`hosts/cs-1.5/xrBridgeGame`)

Тот же протокол XRB и та же логика, что у ТЧ; отличия ЧН:

- кадр — штатным путём рендера: `Render->ScreenshotAsyncBegin()` в кадре N (рендер перед `Present` копирует буфер:
  DX9 `GetRenderTargetData`, DX10 `CopyResource` в staging), `ScreenshotAsyncEnd()` в кадре N+1 → `{w, h, BGRX}`;
- R3: `ScreenshotAsyncEnd` не учитывает `RowPitch` staging-текстуры — ширина буфера округляется до кратной 64,
  лишние столбцы по краям срезаются (вертикальный угол обзора тот же);
- гамма игры — формула `CGammaControl::GenLUT` по `rs_c_gamma/brightness/contrast`;
- рендер выбирается только `renderer renderer_<r>` в `user.ltx` (ключей `-r2` у ЧН нет);
- погоды — циклы `$game_weathers$` (`CEnvironment::WeatherCycles`); неизвестное имя → первый цикл;
- `CurrentEnv` — указатель; солнце из Blender — поверх него после `CEnvironment::OnFrame`;
- те же делегаты `seqParallel` с `this == NULL` после загрузки уровня в кадре — `drop_stale_parallel()`.

## Совместимость с MSVC 14.5x (VS2026): что понадобилось

Патчи (`hosts/cs-1.5/patches`, код рендеров не меняется по смыслу):
0001 luabind `std::terminate` и размещающий `new` BugTrap; 0002 `xr_delete(T* const&)` (объявление вместо вызова);
0003 объявление `_set_new_handler` (уже в UCRT); 0004 `std::terminate` в `ResourceManager_Scripting` R1/R2/DX10;
0005 luabind `get_class_rep<class T>`; 0006 `_quaternion` без `XRCORE_API` (шаблон в заголовке; иначе LNK2019);
0007 `light::export` → `_export` (`export` — ключевое слово).

`compat/` (подключается ко всем проектам через props, исходники не трогает): `include/typeinfo.h`, `include/hash_map`
и `include/hash_set` (stdext убран из STL 14.50) на `std::unordered_*`; `include/xrb_compat.h` — `std::_Construct`/
`std::_Destroy` для аллокаторов `xalloc`/`doug_lea_alloc`; `xrb_iob.cpp` — `__iob_func` для `oalibmt.lib`
(OpenAutomate, CRT VS2008); DirectX SDK в путях поиска (`dxerr.h`) и `legacy_stdio_definitions.lib`.

Мост: `luabind::allocator` задаётся в `DllMain`, как у `xrGame.dll` (`setup_luabind_allocator`) — без него рендер
падает на нулевом указателе при загрузке скриптов шейдеров.

Аддон: модели ЧН/ЗП — жёсткий скелет из одной кости (`MT_SKELETON_RIGID`, вершины с касательными): DX10 строит
input layout по шейдеру, а он ждёт `TANGENT/BINORMAL`. Движок сжимает такие вершины в `vertHW_1W` (позиция ±12 м,
UV ±16), поэтому меши режутся на куски по 10 м (масштаб объекта — в вершины), каждый кусок — объект хоста со смещением.

DX10.1: не отдельный рендер, а режим R3 — `r3_use_dx10_1 on` (SM 4.1, гибридный MSAA и MSAA alpha-test при `r3_msaa`).

## Сборка

`build.bat -Exhibit cs-1.5 -CsGame "C:\games\stalker\Clear Sky"` (каталог запоминается в `runtime\cs-1.5\game_path.txt`).
Логи: `museum\cs-1.5\cs\intermediate\logs\build_engine_<cfg>.log`, `build_bridge_<cfg>.log`.
