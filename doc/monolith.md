# Экспонат monolith: X-Ray Monolith, движок S.T.A.L.K.E.R. Anomaly 1.5.3 (x64)

X-Ray Monolith — движок модификации S.T.A.L.K.E.R. Anomaly. Основа — исходники ЗП 1.6.02 с правками Call of
Chernobyl 1.4.22 (OpenXRay CoC Edition). Движок только x64, и на каждый рендер собирается свой exe, куда статически
входят движок, рендер и игра:

| exe | Конфигурация `engine.sln` | Рендер |
|---|---|---|
| `AnomalyDX8.exe` | `DX8` (`ReleaseR1`) | R1 (DX9, статическое освещение) |
| `AnomalyDX9.exe` | `DX9` (`ReleaseR2`) | R2 (DX9) |
| `AnomalyDX10.exe` | `DX10` (`ReleaseR3`) | R3 (DX10) |
| `AnomalyDX11.exe` | `DX11` (`ReleaseR4`) | R4 (DX11) |

Экспонат пока собирает только **`AnomalyDX11.exe` (R4)**.

Сборка: `build.bat -Exhibit monolith -AnomalyGame "<каталог Anomaly 1.5.3>"` — **только явно**, в `all` не входит.
Путь к игре запоминается в `runtime\monolith\game_path.txt`.

## Исходники

- Подмодуль `museum/monolith` = `github.com/themrdemonized/xray-monolith`, ветка `master` @ `028ccf5`
  («X-Ray Monolith Engine for S.T.A.L.K.E.R. Anomaly 1.5.3»), неглубокий (`shallow = true`). Ветка `master` — это
  выкладки исходников самой Anomaly (1.5.1, 1.5.2, 1.5.3), по коммиту на версию. Остальные ветки репозитория —
  продолжение движка сообществом (Monolith «all-in-one»), к релизу 1.5.3 не относятся.
- Exe в релизе Anomaly 1.5.3 собраны 23.09.2024; у коммита `028ccf5` дата автора 18.09.2024, дата фиксации —
  28.09.2024.
- В дереве уже есть всё нужное для сборки: DirectX SDK June 2010, ogg/vorbis/theora, nvapi, tbb, ICU, Discord SDK
  (`sdk\include`, `sdk\libraries\x64`).

## Сборка

Решение записано под VS2015 (набор `v140`, Windows SDK 8.1). Ни того ни другого не ставим: `build.ps1` собирает
решение целью `xrEngine` в конфигурации `DX11|x64`, подставляя набор корневого скрипта (`v145` из VS 2026, если
она установлена, иначе `v143`) и Windows SDK 10 свойствами MSBuild. Файлы проектов не меняются.

**Совместимость** (`hosts/monolith/compat`, подключается ко всем проектам через `ForceImportAfterCppTargets`):

- `xrb.override.props`: без листингов `.asm` и без `/GL` + LTCG; C++14, как у `v140` по умолчанию; `/MP`; макросы
  `_SILENCE_*` для устаревших частей STL; `_HAS_AUTO_PTR_ETC=1` (`std::binary_function` и т. п. и в файле с C++17);
  `_ENFORCE_MATCHING_ALLOCATORS=0` (`xr_map` дерева задаёт распределитель `pair<K, V>` вместо `pair<const K, V>` —
  STL 14.50+ на этом останавливает сборку).
- `include\typeinfo.h`, `include\hash_map`, `include\hash_set` — заголовки, которых нет в новом MSVC (`hash_map` и
  `hash_set` — с 14.50, переходники на `std::unordered_*`; те же, что у ЗП 1.6).
- `include\experimental\filesystem` — переходник на `<filesystem>`: в 14.50 `<experimental/filesystem>` убран. Его
  берёт только `xrCore/LocatorAPI.cpp` (поиск `fsgame.ltx`), этот файл собирается с C++17 и без PCH.
- `include\xrb_compat.h` подключается ко всем файлам: `<functional>` (старый STL подключал его из других
  заголовков), `std::_Construct/_Destroy` для распределителей `xalloc`, `_vsscanf` для NVTT (`#define vsscanf
  _vsscanf` в `DefsVcWin32.h`), TR1-имена `std::uniform_real/uniform_int` для `lua-extensions` (с 14.50).
- `include\afxres.h` без MFC — для `.rc`.

**Правка исходников** (`hosts/monolith/patches`, накладывается после сброса подмодуля):

- `0001-elevator-state-enum-scope.patch` — `xrPhysics/ElevatorState.h`: размер таблицы `m_etable` задан как
  `CElevatorState::clbNoState`, хотя перечисление `Estate` объявлено вне класса. Старый MSVC это принимал, новый — нет.

Сборка идёт с `-m:2`: рендеры R1–R4 с большими PCH, собираемые параллельно (и каждый с `/MP`), упираются в память
(C3859, C1076). Выходы и промежуточные файлы — в `_build` дерева; журнал —
`_build\xrb\engine.log`.

## Мост

`hosts/monolith/xrBridgeGame` — статическая библиотека, сделана из моста ЗП 1.6 (API игры то же).
`hosts/monolith/xrb_inject.targets` (подключает и `compat\xrb.override.props`: свойство `ForceImportAfterCppTargets`
одно) убирает у `xrEngine` ссылку на `xrGame` и ставит ссылку на мост.

- `CEngineAPI::Initialize` вызывает `DllMainXrGame` и берёт `xrFactory_Create/Destroy` прямо из статической
  библиотеки. Мост даёт все три; в `DllMainXrGame` он задаёт распределитель luabind, как `xrGame`
  (`setup_luabind_allocator`).
- Сам движок ссылается на пять глобальных переменных игры (прицел и разброс в консольных командах, множитель
  времени, таблица кнопок мыши). `xrb_engine_links.cpp` определяет их с теми же значениями, что у `xrGame`.
- **Кадр без фокуса.** Monolith рисует кадр, только если окно активно или стоит флаг `rsAlwaysActive`. Консольную
  команду `g_always_active` регистрирует `xrGame`, поэтому мост ставит флаг сам.
- **Снимок кадра на R4.** Асинхронный снимок R4 (`DoAsyncScreenshot`) запрашивает у цепочки DX11 буфер с IID DX10 и
  копирует из мусорного указателя (та же ошибка, что у ЗП 1.6, там исправлена правкой рендера). Рендер не трогаем:
  кадр снимает перехват `IDXGISwapChain::Present` (`xrb_dx11_present.h`, как у OGSR). Для R1–R3 в мосте оставлен
  штатный `ScreenshotAsyncBegin/End`.
- Классы уровня, «игры» и HUD — как у ЗП 1.6. `net_Start` возвращает `bool` (в 1.6 — `BOOL`).

## Ресурсы

Установленная Anomaly 1.5.3 (полный архив, около 16,5 ГБ). `build.ps1` раскладывает `runtime\monolith`:

- `bin\AnomalyDX11.exe` (+ `.pdb`) — жёсткие ссылки на собранные; рядом — жёсткие ссылки на библиотеки из `bin`
  игры (`tbb.dll`, ICU, Discord SDK, OpenAL Soft), exe игры не берутся. D3DX9/D3DX11/D3DCompiler_43 — из системы
  (DirectX End-User Runtime June 2010).
- `fsgame.ltx` игры как есть: корень — каталог `fsgame.ltx`, архивы — `db\`, `$app_data_root$` = `appdata\`.
- `db` — ссылка (junction) на `db` игры: шейдеры, конфиги, уровни, текстуры в архивах.
- `gamedata` и `appdata` — свои каталоги: туда пишет аддон (уровень-подставка, модели и текстуры из Blender,
  `user.ltx`).

Аддон: профиль «X-Ray Monolith (Anomaly)», рендер R4, хост `runtime\monolith\bin\AnomalyDX11.exe`. Вместо
`rs_fullscreen` у Monolith `rs_screenmode` (по умолчанию `borderless` — окно на весь экран), аддон пишет
`rs_screenmode windowed`.

## Состояние

**Работает (16.12.2026)** на ресурсах Anomaly 1.5.3: F12 в Blender 5.1 на R4 — уровень-подставка, текстурированный
куб из Blender, тень солнца. В журнале движка нет FATAL, хост завершается штатно. Вьюпорт не
проверялся. R1–R3 (`AnomalyDX8/9/10.exe`) пока не собираются.

Промежуточные файлы сборки (`_build\intermediate`, около 1,9 ГБ) после проверки удалены; библиотеки и exe в
`_build\_game` (около 0,8 ГБ) оставлены.
