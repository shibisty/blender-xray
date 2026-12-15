# Экспонат olr-3.0: движок Oblivion Lost Remake

Oblivion Lost Remake (hi_flyer и команда) — мод S.T.A.L.K.E.R.: Тень Чернобыля, восстанавливающий игру 2002–2004 гг.;
движок — X-Ray 1.0 ТЧ с правками команды (alpet, K.D., Real Wolf, Red Virus и др., см. `src\build_config_defines.h`).
Рендеры: **R1** (`xrRender_R1`) и **R2a**, **R2** (`xrRender_R2`), DX9 — те же два DLL, что у ТЧ, с правками OLR.
Выбор — как у ТЧ: ключ `-r2` / `-r2a`.

Сборка: `build.bat -Exhibit olr-3.0 -OlrGame "<каталог OLR>"` — **только явно**, в `all` не входит.
Без `-OlrGame` собираются движок и мост, раскладка runtime пропускается (предупреждение).

## Исходники

- Подмодуль `museum/olr-3.0` = `github.com/OLR-xray/OLR-3.0` @ **`2905fbd`** «stable release 25.01.2016» (Apache-2.0).
  Это движок, выложенный командой OLR в январе 2016 г. (во время работы над 3.0), до их же перевода на x64 и VS2015
  (ветка `master` дальше — x64, убран LuaJIT, пути на диск `X:`). Публичная бета OLR 3.0 (2024) может идти на более
  новом движке — исходников его нет; совместимость ресурсов проверим на установленной игре.
- Решение `src\xray\XRay_OLR.sln`, проекты VS2010 (v100), `Release|Win32`. Цели: `Lua\LuaJIT` (`lua5.1.dll`) и
  `Lua\Luabind` (`luabind.dll`) — отдельным шагом, затем `Game\XR_3DA`, `Game\xrCPU_Pipe`, `Game\xrRender_R1`,
  `Game\xrRender_R2`. Lua и luabind собираются тем же компилятором, что и движок (у них общие CRT и STL).
- Файлы проектов не меняются; настройки — `hosts/olr-3.0/compat/xrb.override.props`:
  - библиотеки импорта: в проектах `x:\libraries\…` (команда собирала с диска `X:` через `subst`) → `<дерево>\libraries`
    (`/p:XrbOlrRoot`); диск `X:` не нужен;
  - DirectX SDK June 2010 (из дерева ТЧ, `$(DXSDK_DIR)`) **первым** в путях: SDK дерева — февраль 2007 г.
    (`d3dx9_34.dll`), а у музея D3DX9_43 — из системы или пакета NuGet, как у остальных экспонатов;
  - он же ещё и через `/I` впереди путей проектов: проекты задают `IncludePath` сами, и старый SDK дерева (его
    `rpcsal.h` без `__RPC__*_xcount*`) иначе перекрывает Windows SDK (`objidl.h`: C2061);
  - `xrNetServer` — ещё и `dxguid.lib` дерева (февраль 2007): GUID DirectPlay8 в `dxguid.lib` June 2010 уже нет;
  - без `/GL`/LTCG и листингов `.asm`, C++14, `compat\include` (`hash_map`, `typeinfo.h`, `std::_Construct`,
    `<functional>` — в MSVC 14.52 `binary_function` объявлен только там), `legacy_stdio_definitions.lib`, без SAFESEH
    и LIBCMT.
- Правки кода — только для компиляции, `hosts/olr-3.0/patches` (те же, что у ЗП/ТЧ): `xr_delete`,
  `_set_new_handler`, `_quaternion` без `XRCORE_API`, `light::export` → `_export` (рендеры: только имя),
  неиспользуемая константа `nan` в `xrCPU_Pipe`.
- Выходы дерева: `binaries\`, `libraries\` в корне подмодуля — они **под git** (там же бинарники OLR 2016 г.):
  каждая сборка начинается со сброса подмодуля, в runtime копируется только свежесобранное (+ `OpenAL32.dll`, `eax.dll`).

## Мост

API движка совпадает с ТЧ 1.0 (сверка заголовков `IGame_Persistent`, `IGame_Level`, `CustomHUD`, `Render`,
`Environment`, `x_ray`, `device`: отличия — новые методы у `IRender_Light`, `CCustomHUD::Render_Actor_Shadow`,
загрузочная текстура в `CApplication`; мост их не касается). Поэтому мост — копия моста ТЧ
(`hosts/soc-1.0/xrBridgeGame`), отличаются только `XR_3DA.lib` (имя exe дерева) и имя экспоната. Кладётся в
`src\xray\xr_3da\xrBridgeGame`, собирается отдельным проектом с `SolutionDir = src\xray\`.

## Ресурсы

- `fsgame.ltx` — из установленной игры (у репака OLR 2.5 — `_bin_olr_\fsolr.ltx`: exe пропатчен, пути те же),
  `$app_data_root$` = `appdata\` в runtime; ключи, которых у игры нет (у 2.5 — `$mod_dir$`), — из `fsgame.ltx` дерева.
- Архивы `*.db*` из каталога игры — жёсткими ссылками в `runtime\olr-3.0` (движок кладёт файлы архива в
  `<каталог архива>\gamedata\…`); запасной вариант — символические ссылки.
- `gamedata`: распакованная gamedata игры — ссылками на папки; поверх копиями — из `gamedata` дерева OLR только
  `shaders` и `textures` (под этот рендер): папки, где есть файлы дерева, — свои, остальное внутри них — ссылки на
  игру. Прочее в дереве (`config`, `scripts`, `meshes`, `gamemtl.xr`) — игровой контент OLR 3.0 в работе: с конфигами
  2.5 он расходится («Duplicate section 'wpn_aks74_hud'»), рендеру не нужен. `levels` и `textures` — свои папки
  (туда пишет аддон).

## Игра: OLR 2.5

Публичного дистрибутива «3.0 той поры» нет; ресурсы — **OLR 2.5** (репак 2.5 + fixx по август 2019 г., без установщика:
каталог с `gamedata.db*`, `_bin_olr_`). Движок самой 2.5 — не отдельная ветка исходников, а бинарники ТЧ 1.0006
(даты линковки до минуты те же: 27.02.2008, `xrGame` — 06.03.2008), пропатченные ассемблерными врезками («X-ray
extensions», `_bin_olr_\patch2.exe` и `corrections_list_*.txt`): рендеры выросли (R2 540 → 802 КБ), +17 консольных
переменных (`r2_sun_shafts*`, `r2_ssao`, `r2_soft_*`, `r2_depth_of_field`, `r2_hdr_2003`, `r__detail_radius`…).
По набору переменных рендера дерево 2016 г. — ближайшее к 2.5 из всех исходников (0.67 против 0.66 у ТЧ 1.0000 и
0.41 у 1935): оно и есть пересборка этого движка из исходников. Экспонат olr-3.0 показывает её на ресурсах 2.5.

## Состояние

**Работает** (16.12.2026): `build.bat -Exhibit olr-3.0 -OlrGame "<каталог OLR 2.5>"` с нуля на VS 18 (v145, Win32),
F12 в Blender 5.1 на всех трёх рендерах — R1, R2a, R2 (куб с текстурой, пол, тени от солнца и лампы в R2a/R2).
Неба нет (серый фон): погоды `default` у 2.5, видимо, нет — не проверялось. Вьюпорт не проверен.
