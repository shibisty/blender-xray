# Экспонат lost-alpha: движок S.T.A.L.K.E.R.: Lost Alpha (2014)

Рендеры: **R1** (`xrRender_R1`, DX9), **R2a** и **R2** (`xrRender_R2`, DX9), **R3** (`xrRender_R3`, Direct3D 10).
R2.5 и R4 у этого движка нет. Выбор — консольной командой `renderer renderer_<r1|r2a|r2|r3>` в `user.ltx` (как у ЧН).

Сборка: `build.bat -Exhibit lost-alpha -LaGame "<каталог Lost Alpha>"` — **только явно**, в `all` не входит.
Без `-LaGame` собираются движок и мост, раскладка runtime пропускается (предупреждение).

## Исходники

- Подмодуль `museum/lost-alpha/engine` = `github.com/LVutner/LostAlpha_Engine` @ **`950d413`** — исходники движка
  релиза Lost Alpha 2014 г. (основа — X-Ray 1.0 ТЧ, рендеры и часть API — из веток ЧН/ЗП). Проекты VS2013
  (`v120_xp`), своё SDK в дереве (`SDK\dxsdk` = DirectX SDK June 2010, Xiph, OpenAL, EAX, luabind).
- Подмодуль лежит во вложенной папке `engine\`: проекты дерева пишут выходы на уровень выше его корня —
  `museum\lost-alpha\{binaries_release, libraries_release, intermediate}` (в `.gitignore`).
- Решение `xray-svn-trunk\xr_3da\XR_3DA.sln`, цели `XR_3DA;xrCPU_Pipe;xrRender_R1;xrRender_R2;xrRender_R3`,
  `Release|Win32`. Набор инструментов — `/p:PlatformToolset` (как у остальных экспонатов).
- Файлы проектов не меняются. Настройки нового MSVC — `hosts/lost-alpha/compat/xrb.override.props`
  (`ForceImportAfterCppTargets`): без `/GL`/LTCG и листингов `.asm`, C++14, `hash_map`/`hash_set`/`typeinfo.h` и
  `std::_Construct` из `compat\include` (те же, что у ЧН/ЗП), `legacy_stdio_definitions.lib`, без SAFESEH,
  **`UACExecutionLevel=AsInvoker`** (в проекте `XR_3DA` стоит `RequireAdministrator` — аддон не смог бы запустить хост).
  Ещё там же:
  - `libcmt.lib` игнорируется везде, кроме `Router` (`OpenAL32.dll` сам собран с `/MT`: без libcmt у него нет ни CRT,
    ни kernel32 — LNK2019 `malloc`/`EnterCriticalSection`);
  - `xrParticles` берёт `x:\libraries_release\xrCPU_Pipe.lib` из `AdditionalOptions` линкера (команда собирала с
    диска `X:` через `subst`) — цель `XrbLinkOverrides` переводит путь на `museum\lost-alpha\libraries_release`.
- `compat\include\xrb_compat.h` (принудительный include) подключает `<functional>`: MSVC 14.52 объявляет
  `std::binary_function`/`unary_function` только там, а дерево берёт их без этого заголовка.
- Правки дерева только для компиляции — `hosts/lost-alpha/patches/*.patch`, `git apply` по порядку после сброса
  подмодуля (те же, что у olr-3.0, по путям `xray-svn-trunk/`):
  1. `0001` xrCore `xr_delete(T* const&)`: вызов функтора разбирался как объявление переменной (C2440);
  2. `0002` xrCore `xrDebugNew.cpp`: своё объявление `_set_new_handler` против UCRT `<new.h>` (C2375) — закомментировано;
  3. `0003` xrCore `_quaternion.h`: шаблон без `XRCORE_API` (новый MSVC не встраивает методы dllimport-шаблона — LNK2001);
  4. `0004` рендеры: `light::export` → `_export` (`export` — ключевое слово).

## Мост

`XR_3DA.exe` грузит `xrGame.dll` через `LoadLibrary` и фабрику `xrFactory_Create` (как ТЧ/ЧН/ЗП). Мост —
`hosts/lost-alpha/xrBridgeGame` (ответвление моста ЗП), кладётся в `xr_3da\xrBridgeGame`, линкуется с `XR_3DA.lib`
(имя исполняемого файла не меняется: рендеры и мост импортируют `XR_3DA.exe` по имени).

| Что | ЗП 1.6 | Lost Alpha |
|---|---|---|
| поиск уровня | `Level_ID(name, ver, bool)` | `Level_ID(name)` |
| `IGame_Level` | `OpenDemoFile`, `net_StartPlayDemo` | нет |
| `CCustomHUD` | — | чистая `GetUIHudType()` |
| `IGame_Persistent::LoadTitle` | `(bool, shared_str)` | `(LPCSTR)` |
| главное меню | может быть `NULL` | `m_pMainMenu->IsActive()` без проверки (камера, `Present` в R3) — мост ставит заглушку `CXrbMainMenu` |
| `ISpatial` | xrEngine | `xrCDB\ISpatial.h`, `XRCDB_API` |
| luabind | `luabind::allocator` в `DllMain` | нет (как ТЧ) |
| снимок кадра | `ScreenshotAsyncBegin/End` | то же (R3: staging-текстура, ширина кратна 64) |

## Ресурсы

Нужна установленная **Lost Alpha 2014** (1.3000–1.3003) — не Developer's Cut: у DC другой движок, шейдеры и форматы
могут не подойти этому.

- Архивы `gamedata.db*` из каталога игры — **жёсткими ссылками** в `runtime\lost-alpha` (запасной вариант —
  символические ссылки). Движок кладёт файлы архива в `<каталог архива>\gamedata\…`
  (`CLocatorAPI::ProcessArchive`), поэтому архивы должны лежать рядом с нашим `fsgame.ltx`, а не в каталоге игры.
  Жёсткие ссылки работают, если игра и репозиторий на одном диске; копии архивов не делаются.
- `fsgame.ltx` — из игры (или `installer\fsgame_template.ltx` дерева), `$app_data_root$` = `appdata\`.
- Распакованная `gamedata` игры — ссылками на её папки; в `levels`, `textures`, `meshes` — свои папки (туда пишет
  аддон: уровень-подставка, текстуры из Blender) со ссылками на подпапки игры.
- `eax.dll` (её импортирует `xrSound.dll`) и `wrap_oal.dll` — из `bins\` игры; D3DX9/10_43 — из системы или пакета
  NuGet `Microsoft.DXSDK.D3DX`.

## Состояние

**Работает (16.12.2026)** на ресурсах Lost Alpha 1.3000: F12 в Blender 5.1 на **R1, R2a, R2** — уровень-подставка,
объекты и текстуры из Blender, погода LA; на R2a/R2 — тени солнца, на R1 — без теней. В журнале движка нет FATAL.
Вьюпорт не проверялся.

**R3 (DX10): чёрный кадр.** Сцена рисуется, шейдеры `shaders\r3` игры компилируются без ошибок, но в проходе
солнца появляются inf/NaN, которые блум и тонмаппинг разносят на весь кадр:
- с `r2_sun off` и `r2_tonemap off` изображение есть;
- при `r2_tonemap_amount 1` кадр белый, а не чёрный;
- порог блума (`r2_ls_bloom_threshold`: в LA `0.00001`, у GSC было `0.3`) один не помогает.

Это ошибка самого рендера LA (или несовпадение шейдеров 1.3000 с этим деревом), а не моста: R1/R2 с тем же уровнем
рисуются верно. Снимок R3 при этом исправен: при выключенных солнце и тонмаппинге `ScreenshotAsync` отдаёт картинку.
Код рендера не меняем, поэтому R3 остаётся в списке, но как нерабочий.

Попутно в мосте: ответ на `hello` перечисляет все уровни игры (у LA — сотни), и строка не помещалась в 16 КБ
буфера `xrb_json_writer` — обрезалась без `}\n`, и аддон ждал `hello` до тайм-аута. Теперь буфер растёт
(`hosts/common/xrb_json.h`, общий для всех хостов).
