# Экспонат xray-2.0: движок прототипа S.T.A.L.K.E.R. 2 (2011)

X-Ray 2.0 — движок GSC Game World для S.T.A.L.K.E.R. 2, разработка которого остановилась в декабре 2011 г.
Новый движок, а не развитие 1.x: x64, многопоточный (логика, рендер, ресурсы, звук — свои потоки), ресурсы через
VFS и «варку» исходников (TGA, Lua-описания материалов и моделей) в формат платформы. Рендер — **DX11**,
Light Pre-Pass (`render/core/dx11`; путь DX9 в дереве тоже есть, хост его не берёт); в профиле аддона он называется `dx11`.

Сборка: `build.bat -Exhibit xray-2.0 -Xr2Archive "<путь>\S.T.A.L.K.E.R. 2 (Dec 7, 2011 prototype).7z"` —
**только явно**, в `all` не входит. Нужны Python 3 (конвертер проектов) и 7-Zip. Хост:
`runtime\xray-2.0\xr2-dsgn\build\x64\xrb-xray2.exe`.

## Исходники

- Подмодуль `museum/xray-2.0` = `github.com/tsnest/xray-2-2011` @ **`1795aa3`** — дерево движка 2011 г.
  (решение `sources\xray v2.0.sln`, проекты VS2008, STLport, x86/x64/Xbox 360/PS3).
- Проекты `.vcproj` переводятся в `.vcxproj` своим конвертером `hosts/xray-2.0/tools/vcproj2vcxproj.py`
  (в VS2019+ нет `vcupgrade`): одна конфигурация `Release|x64`, порядок сборки — замыкание зависимостей
  `stalker2 - PC - Windows` по решению (`xr2_sln.py`) плюс библиотеки GSC `cs` (Lua 5.1.4, luabind 0.8.1, cs core/script),
  которые в дереве лежали собранными. Статические библиотеки VS2008 несли в себе выходы зависимостей —
  конвертер подставляет exe и DLL всё замыкание.
- Настройки сборки — `hosts/xray-2.0/compat/xrb.override.props`: C++17 (гарантированный пропуск копирования:
  VS2008 разрешал возвращать некопируемые временные), `ConformanceMode=false`, MSVC STL вместо STLport
  (`std::hash_map` — псевдоним `unordered_map` в `compat/include`), без `/GL`. DirectX: d3d11/dxgi — Windows SDK;
  D3DX9/D3DX11 — пакет NuGet Microsoft.DXSDK.D3DX; XAudio2 2.7, X3DAudio, XAPO (звук) — DirectX SDK June 2010:
  `DXSDK_Jun10.exe` скачивается с download.microsoft.com (sha256 `705271dc…2a02cb`, подпись Microsoft), из него
  берутся только `Include` и `Lib\x64`.
- Правки исходников — `hosts/xray-2.0/patches/0001-msvc-compat.patch`, только совместимость с новым MSVC:
  - вариативный `XRAY_UNREFERENCED_PARAMETERS` (объекты в `...` VS2022 не пропускает), `ucrtbase.dll` вместо
    `msvcr90.dll`, без `_malloc_crt` и родни (нет в универсальном CRT);
  - итераторы `vector`/`vectora` — указатели, как в STLport (`xray/pointer_iterators.h`; код движка везде
    смешивает их с `T*`); `const` у компараторов, `remove_if` по `std::set` — циклом, `boost/array.hpp`,
    имена параметров шаблонов, `lrintf` OpenJPEG, типы итераторов в `SpeedTree/Forest/CellContainer.inl`;
  - рендер (`render/core`): `inline` снят с объявлений двух методов `backend`, определённых в `.cpp`; `DELETE`
    по приведённому указателю — через переменную. Логика рендера не меняется;
  - аллокатор: контейнеры MSVC STL выделяют память в конструкторе по умолчанию (STLport — нет), глобальные
    контейнеры движка обращаются к аллокатору до его создания — такие выделения обслуживает статическая арена
    `xrb_bootstrap_arena.h`.
- Закрытые библиотеки, которых нет в дереве, заменены своими (`hosts/xray-2.0/compat`, собираются `cl` до проектов):
  - **ATI_Compress** (`ati_compress_mt_dll_vc8.lib`, AMD) → `ati_compress_xrb.cpp`: `ATI_TC_ConvertTexture` из
    ARGB_8888 / RGB_888 / ARGB_16 в несжатые форматы и BC1–BC5 (концы отрезка — рамка блока). DDS валидные, но
    не побитно как у AMD; путь высокого качества (`high_quality`) идёт через nvtt из дерева и не затронут.
  - **SpeedTree 5.2** (`SpeedTreeCore/Forest_v5.2_VC80MTDLL64_Static.lib`, IDV) → `speedtree_xrb.cpp`: заглушки
    тех классов, что вызывает рендер; лес всегда пуст. В мосту деревьев нет.
- Игра (`game`, `stalker2`) не собирается: хост — свой exe поверх `xray_engine_pc.dll`.

## Ресурсы

Нужны из архива прототипа от 7 декабря 2011 г. (15.6 ГБ; распаковывать целиком не нужно). `build.ps1` берёт ~150 МБ
в раскладке прототипа `runtime\xray-2.0\xr2-dsgn`:

- `mounts\resources.mount` — монтирование VFS: `resources\sources` и `resources\exported` → `resources`,
  `resources\platforms\pc_dx11` → `resources.converted` (кэш «сваренного», пишет сам движок);
- `resources\sources`: `shaders` (HLSL 2011 г.), `materials`, `material_instances`, `effects`, `render`, `stages`,
  `library`, `startup.cfg`, текстуры движка и редактора (`textures\engine`, `fx`, `ui`, `editor`, небо `test\sky_19_cube`).

Исполняемые файлы прототипа не используются. Сцену Blender хост превращает в ресурсы того же вида:
`resources\xrb\p<N>\{models,materials,textures}` (по пакету на `object.put`), монтируются в
`resources/{models,materials,textures}/xrb/p<N>`:

- модель: OGF от аддона (как у ТЧ: `MT_NORMAL`/`MT_HIERRARHY`, FVF или вершины с касательными) →
  папка `o.model` (`settings`, `render\export_properties`, `render\s<i>\{vertices,indices,export_properties}`),
  статическая модель только с рендером (без коллизии); система координат и обход треугольников у обоих движков
  одинаковые (сверено по `cube5m` из архива), вершины переносятся как есть, касательные досчитываются;
- текстуры: DDS аддона (BGRA без сжатия, `xrb_gamedata\textures`) → `t<K>.tga` + `.options` (`UNCOMPRESSED`, sRGB);
- материал: шаблон `materials\default.material`, в нём меняются `texture_diffuse`, `constant_diffuse` и выключается
  `use_nmap` (normal map шаблона — фаска панели редактора; у мешей Blender карт нормалей нет).

## Хост

`hosts/xray-2.0/xrb_host` — `xrb-xray2.exe`: `engine_user::module_proxy` (как `stalker2`), мир `xrb::world`.
Две половины: «чистая» (`xrb_plain.cpp`, `xrb_ogf.cpp`: STL, Win32, протокол XRB `hosts/common`, D3D11) и движковая
(`xrb_world.cpp`: заголовки X-Ray, где `malloc`, `new`, `windows.h` переопределены) — общаются через `xrb_plain.h`.

- Кадр: окно рендера своё (`render_output_window` на свой HWND), создаётся в главном потоке — рендер сам подгоняет
  цепочку обмена под клиентскую область окна (`renderer::render` → `res_render_output::resize`), а DXGI ждёт ответа
  окна именно в этом потоке. Готовый кадр берётся перехватом `IDXGISwapChain::Present` (таблица методов общая для
  всех цепочек): копия заднего буфера → staging → RGBA → общая память `xrb_frame_shm`, как у остальных хостов.
- Логика движка тикает, только пока главное окно активно (`engine_world_win.cpp`, `WM_ACTIVATE`); хост работает в
  фоне, поэтому деактивация скрытого главного окна отбрасывается.
- Команды рендера — только из `world::tick`: в обратных вызовах ресурсов канал рендера ещё не готов. Выход: сначала
  сцена очищается (модели, солнце, лампы) — `~scene` не переживает оставшиеся в ней источники, — `exit` на
  следующем кадре.
- Модели грузятся асинхронно (монтирование, варка, конвертация текстур): `frame` начинает отсчёт кадров, только
  когда загрузка закончилась (до 2 минут) — аддон, как и с другими хостами, просит кадр сразу после `object.put`.
- Свет: солнце — `light_type_parallel` (направление — ось `k`), лампы аддона — `light_type_point` и
  `light_type_spot` (ось прожектора — локальная −Y, `lights_db.cpp`; угол — полный конус), цвет — `math::color` +
  `intensity` (яркость выше 1 — в `intensity`).

## Ограничения

- Уровней и погоды нет: `stage` и `env` принимаются, сцена — всегда сцена Blender. Запекания hemi нет.
- Настроек графики (`console`/`cvar`) нет — `known: false`.
- Только статические меши; деревья SpeedTree не рисуются (заглушка).

## Состояние

Собирается из исходников одной командой (`build.bat -Exhibit xray-2.0`, проверено с нуля: 50 проектов дерева +
хост, ресурсы из архива). Работает F12 в Blender 5.1 (сцена с текстурой, полом, солнцем и тенью); клиентом протокола
проверены смена размера кадра, точечная лампа и прожектор, чистый выход. Вьюпорт ещё не проверен.
