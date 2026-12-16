# Экспонат ixray-1.6: движок IX-Ray 1.6 (r1.3.5, x64) на ресурсах Зова Припяти

Рендеры: **R1** (`xrRender_R1`, DX9), **R2** (`xrRender_R2`, DX9), **R4** (`xrRender_R4`, Direct3D 11). R2a, R2.5 и
R3 в IX-Ray убраны. Выбор — консольной командой `renderer renderer_<r1|r2|r4>` в `user.ltx`.

Сборка: `build.bat -Exhibit ixray-1.6 [-CopGame "<каталог Зова Припяти>"]` — **только явно**, в `all` не входит.
Без `-CopGame` берётся путь из `runtime\cop-1.6\game_path.txt` (его пишет сборка cop-1.6).

## Исходники

- Подмодуль `museum/ixray-1.6` = `github.com/ixray-team/ixray-1.6-stcop`, тег **`r1.3.5`** (`0e56149`, 1.09.2026) —
  тот же код, что в релизе `ixray-1.6-r1.3.5-engine-x64-game-cop` с ModDB. Подмодуль неглубокий (`shallow = true`).
- CMake (C++23, x64). Пакеты (DirectX, SDL3, luajit, ImGui …) CMake дерева тянет из NuGet в `build\xrb\packages`.
  SDK 3ds Max и Maya нужны только плагинам редакторов: сборка кладёт на место их архивов пустые заглушки, и
  загрузка пропускается.
- Каталог сборки `museum\ixray-1.6\build\xrb` закрыт `.gitignore` самого дерева (`build*/`).
- Опции: `IXRAY_UTILS`, `IXRAY_EDITORS`, `IXRAY_MP`, `IXRAY_PLUGINS`, `IXRAY_USE_COMPRESSOR` выключены, R1 и R2
  включены, unity-сборка. Цели `xrEngine` (тянет `xrGame` и `xrRender_R4` зависимостями дерева) и `xrBridgeGame`.
- Конфигурация **Release**. В RelWithDebInfo (её публикует CI IX-Ray) и Debug определён `DEBUG_DRAW`: кадр рисуется
  в отдельную текстуру, а в окно его кладёт ImGui вместе с отладочным меню — уже после снимка, и R4 снимает
  пустую цепочку обмена. В Release рендер пишет прямо в цепочку обмена.
- MSBuild без `-m`: параллельные проекты пишут одни и те же PCH и `.ipdb` (C1085, C1088). Компиляторы внутри
  проекта и так параллельны (`/MP`).
- Код дерева не тронут, патчей нет.

## Мост

`hosts/ixray-1.6/xrBridgeGame` — мост cop-1.6, перенесённый на API IX-Ray. Подключается к дереву без правок его
файлов: `-DCMAKE_PROJECT_IXRay_INCLUDE=hosts/ixray-1.6/xrb_inject.cmake` после `project()` откладывает
(`cmake_language(DEFER)`) `include` файла `xrb_bridge.cmake`, а тот добавляет цель `xrBridgeGame` (DLL `xrGame.dll`
в `build\xrb\bridge\Release`). Сборка кладёт её в `runtime\ixray-1.6\bin` вместо игровой `xrGame.dll`.

Отличия от cop-1.6:

- DLL игры: вместо `DllMain` — экспорт `xrGameInitialize` (движок требует его вместе с `xrFactory_Create/Destroy`).
- `Device.dwWidth/dwHeight` → `Device.TargetWidth/TargetHeight`; `Engine.Event` → `g_pEventManager->Event`;
  `xr_new` → `new`; окно SDL3 (`g_AppInfo.Window`, `SDL_HideWindow`).
- `ISpatial` стал компонентом: `CXrbObject : IRenderable`, сфера — `SpatialComponent->spatial.sphere`.
- `IGame_Level` получил чистые виртуальные (`GetEnvironmentGameTime`, `SpawnItem`, `CreatePatrol` …) — заглушки;
  `Load_GameSpecific_CFORM` принимает `size_t`.
- **Кэш CDB.** `CObjectSpace::Load` кэширует дерево столкновений в `$app_data_root$\level_cache\<уровень>\cform.cache`
  по CRC. На маленькой подставке чтение кэша при повторной загрузке падает («Error reading mPos or mNeg!»), поэтому
  мост удаляет кэш перед каждой загрузкой уровня.
- **Экран загрузки.** Движок держит `load_screen_renderer` в `seqRender` с низшим приоритетом. Без экрана загрузки
  он делает `ClearTarget` поверх готового кадра — окно и снимок чёрные. Игра снимает его в `CGamePersistent`, мост
  — в `OnFrame`.
- **Снимок R4.** Staging-текстура R4 для снимков (`t_ss_async`) создана как `R8G8B8A8_SNORM`, а цепочка обмена —
  `B8G8R8A8_UNORM`. `CopyResource` между такими форматами недопустим, D3D11 молча его пропускает, и
  `ScreenshotAsyncEnd` всегда отдаёт чёрный кадр. Как в lost-alpha-dc, мост снимает кадр сам (`xrb_dx11_present.h`):
  подменяет `IDXGISwapChain::Present` в таблице, взятой у цепочки движка (`Device.GetSwapchain()`), и перед
  настоящим `Present` копирует задний буфер. R1 и R2 снимаются штатным `ScreenshotAsync`.

## Ресурсы

Нужен установленный **Зов Припяти** с распакованной `gamedata` (как для cop-1.6) и `gamedata` дерева IX-Ray (шейдеры
и конфиги движка). Раскладка `runtime\ixray-1.6`:

- `gamedata` — слияние ссылками: `gamedata` игры, сверху `gamedata` дерева. Папки из одного источника — ссылки на
  папку (junction), общие — свои папки со ссылками внутри, файлы — жёсткие ссылки на последний источник.
  `shaders` — только из дерева IX-Ray (старые шейдеры ЗП с новыми рендерами не совместимы).
- `levels`, `textures`, `meshes` — свои папки (туда пишет аддон).
- `fsgame.ltx` — из дерева, `$app_data_root$` = `appdata\`.

Копий нет, игра и репозиторий должны быть на одном диске.

## Состояние

**Работает (16.12.2026)** на ресурсах Зова Припяти и `gamedata` IX-Ray r1.3.5: F12 в Blender 5.1 на **R1, R2,
R4** — уровень-подставка, объекты и текстуры из Blender, погода по умолчанию; на R2 и R4 — тени солнца, на R1 —
без теней. В журнале движка нет FATAL. Вьюпорт не проверялся.
