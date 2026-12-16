# Экспонат lost-alpha-dc: движок S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (1.4007, 2018)

Рендеры: **R1** (`xrRender_R1`, DX9), **R2a** и **R2** (`xrRender_R2`, DX9), **R3** (`xrRender_R3`, Direct3D 10),
**R4** (`xrRender_R4`, Direct3D 11). Выбор — консольной командой `renderer renderer_<r1|r2a|r2|r3|r4>` в `user.ltx`.

Сборка: `build.bat -Exhibit lost-alpha-dc -LadcGame "<каталог Lost Alpha DC>"` — **только явно**, в `all` не входит.

## Исходники

- Подмодуль `museum/lost-alpha-dc/engine` = `github.com/xrLil-Batya/lost-alpha-dc-sources-master` @ **`fbb61af`**
  (одна выкладка «Upload» 2021 г.). Других исходников DC в открытом доступе нет.
- Насколько это 1.4007: по набору cvar'ов рендера (`xrRender_console.cpp` против бинарников игры, 8.12.2018, build 7246)
  совпадение 0.89. 11 команд есть только в бинарниках (`r2_bloom_type`, `r2_color_boost`, `r__wireframe`,
  `r_cpu_wait_gpu` …), 4 — только в исходниках. Исходники близки к 1.4007, но немного старше. Для сравнения:
  дерево lost-alpha (2014) даёт 0.77.
- Устройство дерева то же, что у lost-alpha: `xray-svn-trunk\xr_3da\XR_3DA.sln`, проекты VS2013 (`v120_xp`), своё SDK,
  выходы на уровень выше корня подмодуля — `museum\lost-alpha-dc\{binaries_release, libraries_release, intermediate,
  bridge}` (в `.gitignore`). Цели `XR_3DA;xrCPU_Pipe;xrRender_R1;xrRender_R2;xrRender_R3;xrRender_R4`.
- Совместимость с новым MSVC — та же, что у lost-alpha (`hosts/lost-alpha-dc/compat`, копия):
  `xrb.override.props` (`ForceImportAfterCppTargets`), `compat\include` (`hash_map`, `std::_Construct`,
  `<functional>`), правки только для компиляции `patches/0001…0004` — без изменений применяются и к дереву DC.
  Всё собралось с первого раза.

## Мост

`hosts/lost-alpha-dc/xrBridgeGame` — копия моста lost-alpha. Интерфейсы движка, которые использует мост, в DC почти не
изменились (`CCustomHUD` потерял `GetUIHudType`, `CEnvDescriptor` получил поля `sun_lumscale`, DOF, «качание»), правки
кода не понадобились. Отличия:

- R4 распознаётся (`rsR4`) и отдаётся в `hello` как `r4`.
- **Снимок R4.** В рендере DC `CRenderTarget::DoAsyncScreenshot` для R4 скопирован из R3: просит у цепочки DX11
  интерфейс `ID3D10Texture2D`. Цепочка DX11 его не отдаёт, указатель остаётся мусорным, и `CopyResource` падает в
  `d3d11.dll` (BugTrap, «The parameter is incorrect»). Код рендера не меняем, поэтому на R4 мост не вызывает
  `ScreenshotAsyncBegin`. Кадр он снимает сам (`xrb_dx11_present.h`): подменяет `IDXGISwapChain::Present` в таблице
  DXGI и перед настоящим `Present` копирует задний буфер в staging-текстуру. Таблицу берёт у временной цепочки,
  сделанной так же, как у движка (D3D11, оконная, `SEQUENTIAL`, 2 буфера). R1–R3 снимаются штатным `ScreenshotAsync`
  (в DC `Present` идёт после `DoAsyncScreenshot`).

## Ресурсы

Нужна установленная **Lost Alpha Developer's Cut 1.4007**. Архивы DC лежат в двух местах:

- в корне игры (`gamedata.db0`, `gamedata.db1`);
- внутри `gamedata` (`anims.db0`, `textures.db0/1`, `levels\<уровень>.db0` …).

Движок монтирует архив относительно его каталога и рекурсивно сканирует `$game_data$`. Отсюда раскладка
`runtime\lost-alpha-dc`:

- корневые архивы — жёсткими ссылками рядом с нашим `fsgame.ltx`;
- в `gamedata` — ссылки на папки игры и жёсткие ссылки на её файлы;
- в `levels`, `textures`, `meshes` — свои папки (туда пишет аддон), внутри них ссылки на подпапки и файлы игры.

Копий нет, игра и репозиторий должны быть на одном диске. `fsgame.ltx` — из игры, `$app_data_root$` = `appdata\`.

## Состояние

**Работает (16.12.2026)** на ресурсах DC 1.4007: F12 в Blender 5.1 на **R1, R2a, R2** — уровень-подставка,
объекты и текстуры из Blender, погода DC; на R2a/R2 — тени солнца, на R1 — без теней. В журнале движка нет FATAL.
Вьюпорт не проверялся.

**R3 и R4: чёрный кадр при включённом солнце** — та же ошибка, что у R3 в lost-alpha. Связка прохода солнца и
тонмаппинга даёт inf/NaN на весь кадр. С `r2_tonemap off` и `r2_sun off` изображение есть: на R4 оно проявляется
через несколько секунд, пока идёт адаптация по времени. Поэтому снимок исправен, а ошибка в рендере. Код рендера
не меняем.
