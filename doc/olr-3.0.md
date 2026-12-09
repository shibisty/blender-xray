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
  - без `/GL`/LTCG и листингов `.asm`, C++14, `compat\include` (`hash_map`, `typeinfo.h`, `std::_Construct`),
    `legacy_stdio_definitions.lib`, без SAFESEH и LIBCMT.
- Выходы дерева: `binaries\`, `libraries\` в корне подмодуля — они **под git** (там же бинарники OLR 2016 г.):
  каждая сборка начинается со сброса подмодуля, в runtime копируется только свежесобранное (+ `OpenAL32.dll`, `eax.dll`).

## Мост

API движка совпадает с ТЧ 1.0 (сверка заголовков `IGame_Persistent`, `IGame_Level`, `CustomHUD`, `Render`,
`Environment`, `x_ray`, `device`: отличия — новые методы у `IRender_Light`, `CCustomHUD::Render_Actor_Shadow`,
загрузочная текстура в `CApplication`; мост их не касается). Поэтому мост — копия моста ТЧ
(`hosts/soc-1.0/xrBridgeGame`), отличаются только `XR_3DA.lib` (имя exe дерева) и имя экспоната. Кладётся в
`src\xray\xr_3da\xrBridgeGame`, собирается отдельным проектом с `SolutionDir = src\xray\`.

## Ресурсы

- `fsgame.ltx` — из установленной игры, `$app_data_root$` = `appdata\` в runtime.
- Архивы `*.db*` из каталога игры — жёсткими ссылками в `runtime\olr-3.0` (движок кладёт файлы архива в
  `<каталог архива>\gamedata\…`); запасной вариант — символические ссылки.
- `gamedata`: распакованная gamedata игры — ссылками на папки; поверх — `gamedata` из дерева OLR (шейдеры, конфиги,
  скрипты под этот движок) копиями: папки, где есть файлы дерева, — свои, остальное внутри них — ссылки на игру.
  `levels` и `textures` — свои папки (туда пишет аддон).

## Состояние

Код моста и сборки написан, первая сборка — впереди. Проверка — вместе с Lost Alpha, когда будут ресурсы.
