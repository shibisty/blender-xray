# X-Ray Bridge: музей рендеров X-Ray в Blender

*[English version](README.md)*

Blender отдаёт сцену (камеру, меши, материалы, лампы) внешнему процессу с **оригинальным** движком X-Ray
(S.T.A.L.K.E.R.) и показывает кадр, который нарисовал настоящий рендер игры: во вьюпорте и по
**Render → Render Image (F12)**. Каждая версия движка — свой хост; код рендеров не меняется.

![Amazon Lumberyard Bistro во вьюпорте Blender, кадр оригинального рендера R2 X-Ray 1.0](doc/images/bistro_r2_viewport.jpg)

*Amazon Lumberyard Bistro во вьюпорте Blender, рисует оригинальный R2 «Тени Чернобыля»: солнце Blender как солнце движка, тени R2 в реальном времени.*

![Тот же угол Bistro, F12 оригинальным R2 «Зова Припяти» с hemi, запечённым в вершины как у xrLC](doc/images/bistro_cop16_r2_hemi.jpg)

*Тот же угол по F12, «Зов Припяти» 1.6, R2: меши — статика уровня, hemi (затенение неба) и видимость солнца хост запёк в вершины, как xrLC («Запечённый HEMI»).*

Окно Blender целиком, с панелью X-Ray (свойства Render): [doc/images/bistro_r2_blender.jpg](doc/images/bistro_r2_blender.jpg).

Протокол: [doc/protocol.md](doc/protocol.md).

| Экспонат | Рендеры | Хост | Состояние |
|---|---|---|---|
| X-Ray 1.0 — Тень Чернобыля (GSC 1.0007rc1, сборка VS2022+) | R1, R2a, R2 (DX9) | `hosts/soc-1.0` ([заметки](doc/soc-1.0.md)) | **работает**: вьюпорт и F12 на R2; R1 не проверен |
| Чистое небо 1.5 (`OpenXRay/xray-15` @ `1d76182`, сборка VS2022+) | R1, R2a, R2, R2.5, R3 (DX10) | `hosts/cs-1.5` ([заметки](doc/cs-1.5.md)) | **работает**: вьюпорт и F12 на R2, R3 |
| Зов Припяти 1.6.02 (`OpenXRay/xray-16` @ `8030188`: утёкшие исходники + перевод OpenXRay на VS2013; шейдеры @ `0d00ac8`) | R1, R2a, R2, R2.5, R3, R4 (DX11) | `hosts/cop-1.6` ([заметки](doc/cop-1.6.md)) | **работает** на R2: вьюпорт, F12, запечённый HEMI; R4 ещё не подтверждён; F12 на R1 даёт серый кадр |
| OpenXRay (`OpenXRay/xray-16` `dev` @ `e973013`, x64) | R2a, R2, R2.5, R3, R4 (DX11), OpenGL | `hosts/openxray` ([заметки](doc/openxray.md)) | **работает**: R4 и OpenGL (`build.bat -Exhibit openxray`, после cop-1.6) |
| Lost Alpha 2014 (`LVutner/LostAlpha_Engine` @ `950d413`) | R1, R2a, R2, R3 (DX10) | `hosts/lost-alpha` ([заметки](doc/lost-alpha.md)) | код написан, ждёт первой сборки (`build.bat -Exhibit lost-alpha -LaGame <игра>`) |
| Lost Alpha DC (`xrLil-Batya/lost-alpha-dc-sources-master` @ `fbb61af`, выложенные исходники Developer's Cut) | R1, R2a, R2 (DX9), R3 (DX10), R4 (DX11) | — | планируется |
| Движок Oblivion Lost Remake (`OLR-xray/OLR-3.0` @ `2905fbd`, «stable release 25.01.2016») | R1, R2a, R2 (DX9) | `hosts/olr-3.0` ([заметки](doc/olr-3.0.md)) | код написан, ждёт первой сборки (`build.bat -Exhibit olr-3.0 -OlrGame <игра>`) |
| Движок Oblivion Lost Remake 2.5 | R1, R2a, R2 (DX9), предположительно: основа — ТЧ | — | планируется: открытых исходников движка пока не нашли (`OLR-xray/XRay-NEW` — более поздняя основа ТЧ 1.0007, не 2.5) |
| OGSR Engine (`OGSR/OGSR-Engine` `main` @ `68fbac8`, x64; Тень Чернобыля) | R4 (DX11) | — | планируется |
| X-Ray Monolith, движок Anomaly (`themrdemonized/xray-monolith` `all-in-one-vs2022-wpo` @ `6082a14`) | R1, R2a, R2 (DX9), R3 (DX10), R4 (DX11) | — | планируется |
| funnystalker, RendererNG с **трассировкой пути** (`shibisty/funnystalker` `mm` @ `1da6d33`: xray-1.7 на Diligent Engine, x64) | NG: трассировка пути (DX12, DXR 1.1) | `hosts/funnystalker` ([заметки](doc/funnystalker.md)) | **работает**: F12 в Blender 5.1 на ресурсах ЗП — меши, текстуры, металл, стекло, прозрачность, солнце, точечные лампы, прожекторы и площадки (`build.bat -Exhibit funnystalker -CopGame <ЗП>`); кадры вьюпорта проверены через сессию аддона, но не в окне Blender |
| IXRay 1.6 STCoP (`ixray-team/ixray-1.6-stcop` `default` @ `6d39b1e`, x64; данные ТЧ, ЧН, ЗП и CoC) | R1, R2a, R2 (DX9), R4 (DX11) | — | планируется |
| X-Ray 2.0, S.T.A.L.K.E.R. 2 (2011, отменён) — исходники движка `tsnest/xray-2-2011` @ `1795aa3` (полное утёкшее дерево; также `bazik210/xray_2` `loxotron` @ `053030f`, восстановление на CMake, и `tyabus/xray-2.0`, билд 661); шейдеры из сборки-прототипа от 7 декабря 2011 (`xr2-dsgn/resources/sources/shaders`) | DX11 Light Pre-Pass (`render/core/dx11`), DX9 | — | планируется: исходники HLSL `sm_4_0` (119 `.ps`, 46 `.vs`, 6 `.gs`, 86 `.h`) и `sm_3_0`; скомпилированного кэша шейдеров в сборке нет |
| Билды X-Ray 1.0 времён разработки 1096–2945 (2002–2007, DX8 → DX9) | R1 (DX8/DX9), R2 | `build-<N>` | планируется, [по билдам](#билды-x-ray-10-времён-разработки-план) |

## Билды X-Ray 1.0 времён разработки (план)

Исходники: форк [`shibisty/xray-vss-archive`](https://github.com/shibisty/xray-vss-archive) репозитория
[`ixray-team/xray-vss-archive`](https://github.com/ixray-team/xray-vss-archive) (бывший `ugozapad/gitxray`):
история Visual SourceSafe GSC с 15.01.2002 по 06.2007, сконвертированная в git, 83 869 пофайловых коммитов без
сообщений и меток билдов. В форке каждый коммит получает сообщение, описывающее его дифф (на английском и
русском), а каждый билд ниже — тег `build-<N>`, текст которого описывает, что появилось с предыдущего билда;
нетронутая история хранится в ветке `original/default`, методика и инструменты — в ветке
[`museum-notes`](https://github.com/shibisty/xray-vss-archive/tree/museum-notes). Работа идёт по билдам; столбец
«Коммиты описаны» показывает готовые сегменты (✅) и размер ещё не описанных (— / N); все чекпоинты уже
сверены с бинарниками там, где они есть. После билда 2947 в архиве ещё 109 check-in'ов VSS (до 28.06.2007):
72 вошли в патч 1.0001, 10 из следующих 14 — в патч 1.0003 (его диффы `.bdd` —
это bsdiff 4.0, они применены без запуска патча), а 23 не относятся ни к одному известному билду.
Каждый билд — бинарный билд из коллекции утёкших сборок. Его тег указывает на **последний коммит архива перед
линковкой бинарников билда** (метка времени PE, UTC); для описанных сегментов это сверено с бинарниками (метки
времени, `engine.log`, строки в exe/dll), для остальных пока это последний коммит в дату сборки xrCore.
Один билд — один экспонат `build-<N>` (исходники берутся по этому тегу), протокол моста тот же.

Что видно по архиву:
- **DX8** — до 21.02.2003, когда `xr_3da/stdafx.h` переходит с `d3d8.h` на `d3d9.h`; билд 1465 (05.03.2003) —
  первый билд на DirectX 9 и первый с `xrCore.dll`;
- рендер — **внутри exe** (`FStaticRender`) до весны 2003 г.: `xrRender_R1` выделен 27.03.2003, а `xrRender_R2`
  (отложенный рендер, прототип которого с декабря 2002 г. живёт в `TestBed/xray2render`) создан 01.04.2003 и
  включается ключом `-r2`; билд 1469 (09.05.2003) — первый с обеими DLL;
- билды 749, 756, 788 (2001) старше архива (исходников нет); 3120 (19.08.2007) и позже — после него.

| Билд | Дата сборки xrCore | Тег в `shibisty/xray-vss-archive` | Рендер | Коммиты описаны | Состояние |
|---|---|---|---|---|---|
| 1097 | 2002-02-02 | [`build-1097`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1097) | R1 в exe (DX8) | ✅ 739 | `hosts/build-dev` ([заметки](doc/build-1097.md)) |
| 1098 | 2002-02-03 | [`build-1098`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1098) | R1 в exe (DX8) | ✅ 37 | `hosts/build-dev` ([заметки](doc/build-1098.md)) |
| 1114 | 2002-05-19 | [`build-1114`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1114) | R1 в exe (DX8) | ✅ 2530 | `hosts/build-dev` ([заметки](doc/build-1114.md)) |
| 1096 ¹ | 2002-06-01 | [`build-1096`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1096) | R1 в exe (DX8) | ✅ 311 | `hosts/build-dev` ([заметки](doc/build-1096.md)) |
| 1154 | 2002-08-28 | [`build-1154`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1154) | R1 в exe (DX8) | ✅ 2106 | `hosts/build-dev` ([заметки](doc/build-1154.md)) |
| 1230 | 2002-11-12 | [`build-1230`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1230) | R1 в exe (DX8) | ✅ 1800 | `hosts/build-dev` ([заметки](doc/build-1230.md)) |
| 1233 ² | 2002-11-15 | [`build-1233`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1233) | R1 в exe (DX8) | ✅ 134 | `hosts/build-dev` ([заметки](doc/build-1233.md)) |
| 1254 | 2002-12-06 | [`build-1254`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1254) | R1 в exe (DX8) | ✅ 946 | `hosts/build-dev` ([заметки](doc/build-1254.md)) |
| 1265 ² | 2002-12-17 | [`build-1265`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1265) | R1 в exe (DX8) | ✅ 327 | `hosts/build-dev` ([заметки](doc/build-1265.md)) |
| 1465 | 2003-03-05 | [`build-1465`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1465) | R1 в exe (**DX9**, первый), `xrCore.dll` | ✅ 2974 | `hosts/build-dev` ([заметки](doc/build-1465.md)) |
| 1469 ² | 2003-05-09 | [`build-1469`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1469) | R1, R2 — DLL (DX9) | ✅ 2616 | `hosts/build-dev`, R1 ([заметки](doc/build-1469.md)) |
| 1472 ² | 2003-05-12 | [`build-1472`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1472) | R1, R2 — DLL (DX9) | ✅ 198 | `hosts/build-dev`, R1 ([заметки](doc/build-1472.md)) |
| 1475 ² | 2003-07-15 | [`build-1475`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1475) | R1, R2 — DLL (DX9) | ✅ 1879 | `hosts/build-dev`, R1 ([заметки](doc/build-1475.md)) |
| 1510 ² | 2003-08-19 | [`build-1510`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1510) | R1, R2 — DLL (DX9) | ✅ 1039 | `hosts/build-dev`, R1 ([заметки](doc/build-1510.md)) |
| 1512 ² | 2003-08-21 | [`build-1512`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1512) | R1, R2 — DLL (DX9) | ✅ 80 | `hosts/build-dev`, R1 ([заметки](doc/build-1512.md)) |
| 1537 ² | 2003-09-15 | [`build-1537`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1537) | R1, R2 — DLL (DX9) | ✅ 791 | `hosts/build-dev`, R1 ([заметки](doc/build-1537.md)) |
| 1558 ² | 2003-10-06 | [`build-1558`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1558) | R1, R2 — DLL (DX9) | ✅ 886 | `hosts/build-dev`, R1 ([заметки](doc/build-1558.md)) |
| 1569 ² | 2003-10-17 | [`build-1569`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1569) | R1, R2 — DLL (DX9) | ✅ 618 | `hosts/build-dev`, R1 ([заметки](doc/build-1569.md)) |
| 1580 ² | 2003-10-28 | [`build-1580`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1580) | R1, R2 — DLL (DX9) | ✅ 867 | `hosts/build-dev`, R1 ([заметки](doc/build-1580.md)) |
| 1610 ² | 2003-11-27 | [`build-1610`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1610) | R1, R2 — DLL (DX9) | ✅ 1517 | `hosts/build-dev`, R1 ([заметки](doc/build-1610.md)) |
| 1616 | 2003-12-03 | [`build-1616`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1616) | R1, R2 — DLL (DX9) | ✅ 599 | `hosts/build-dev`, R1 ([заметки](doc/build-1616.md)) |
| 1623 ² | 2003-12-10 | [`build-1623`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1623) | R1, R2 — DLL (DX9) | ✅ 393 | `hosts/build-dev`, R1 ([заметки](doc/build-1623.md)) |
| 1629 ² | 2003-12-16 | [`build-1629`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1629) | R1, R2 — DLL (DX9) | ✅ 171 | `hosts/build-dev`, R1 ([заметки](doc/build-1629.md)) |
| 1632 ² | 2003-12-19 | [`build-1632`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1632) | R1, R2 — DLL (DX9) | ✅ 126 | `hosts/build-dev`, R1 ([заметки](doc/build-1632.md)) |
| 1851 ² | 2004-01-26 | [`build-1851`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1851) | R1, R2 — DLL (DX9) | ✅ 1648 | `hosts/build-dev`, R1 ([заметки](doc/build-1851.md)) |
| 1828 ¹ ² | 2004-02-03 | [`build-1828`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1828) | R1, R2 — DLL (DX9) | ✅ 799 | `hosts/build-dev`, R1 ([заметки](doc/build-1828.md)) |
| 1829 ² | 2004-02-04 | [`build-1829`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1829) | R1, R2 — DLL (DX9) | ✅ 110 | `hosts/build-dev`, R1 ([заметки](doc/build-1829.md)) |
| 1834 ² | 2004-02-09 | [`build-1834`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1834) | R1, R2 — DLL (DX9) | ✅ 347 | `hosts/build-dev`, R1 ([заметки](doc/build-1834.md)) |
| 1835 ² | 2004-02-10 | [`build-1835`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1835) | R1, R2 — DLL (DX9) | ✅ 139 | `hosts/build-dev`, R1 ([заметки](doc/build-1835.md)) |
| 1844 ² | 2004-02-19 | [`build-1844`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1844) | R1, R2 — DLL (DX9) | ✅ 978 | `hosts/build-dev`, R1 ([заметки](doc/build-1844.md)) |
| 1849 ² | 2004-02-24 | [`build-1849`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1849) | R1, R2 — DLL (DX9) | ✅ 352 | `hosts/build-dev`, R1 ([заметки](doc/build-1849.md)) |
| 1833 ¹ ² | 2004-05-08 | [`build-1833`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1833) | R1, R2 — DLL (DX9) | ✅ 5150 | `hosts/build-dev`, R1 ([заметки](doc/build-1833.md)) |
| 1834 (май) ² | 2004-05-09 | [`build-1834-may`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1834-may) | R1, R2 — DLL (DX9) | ✅ 106 | `hosts/build-dev`, R1 ([заметки](doc/build-1834-may.md)) |
| 1842 | 2004-06-17 | [`build-1842`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1842) | R1, R2 — DLL (DX9) | ✅ 2207 | `hosts/build-dev`, R1 ([заметки](doc/build-1842.md)) |
| 1850 ² | 2004-06-25 | [`build-1850`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1850) | R1, R2 — DLL (DX9) | ✅ 563 | `hosts/build-dev`, R1 ([заметки](doc/build-1850.md)) |
| 1865 | 2004-08-09 | [`build-1865`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1865) | R1, R2 — DLL (DX9) | ✅ 2929 | `hosts/build-dev`, R1 ([заметки](doc/build-1865.md)) |
| 1893 ² | 2004-09-06 | [`build-1893`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1893) | R1, R2 — DLL (DX9) | ✅ 1695 | `hosts/build-dev`, R1 ([заметки](doc/build-1893.md)) |
| 1902 | 2004-09-15 | [`build-1902`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1902) | R1, R2 — DLL (DX9) | ✅ 1274 | `hosts/build-dev`, R1 ([заметки](doc/build-1902.md)) |
| 1911 ² | 2004-09-24 | [`build-1911`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1911) | R1, R2 — DLL (DX9) | ✅ 710 | `hosts/build-dev`, R1 ([заметки](doc/build-1911.md)) |
| 1917 ² | 2004-09-30 | [`build-1917`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1917) | R1, R2 — DLL (DX9) | ✅ 448 | `hosts/build-dev`, R1 ([заметки](doc/build-1917.md)) |
| 1925 ² | 2004-10-08 | [`build-1925`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1925) | R1, R2 — DLL (DX9) | ✅ 637 | `hosts/build-dev`, R1 ([заметки](doc/build-1925.md)) |
| 1935 ² | 2004-10-18 | [`build-1935`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1935) | R1, R2 — DLL (DX9) | ✅ 676 | `hosts/build-dev`, R1 ([заметки](doc/build-1935.md)) |
| 1936 | 2004-10-19 | [`build-1936`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1936) | R1, R2 — DLL (DX9) | ✅ 145 | `hosts/build-dev`, R1 ([заметки](doc/build-1936.md)) |
| 1964 ² | 2004-11-16 | [`build-1964`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1964) | R1, R2 — DLL (DX9) | ✅ 1894 | `hosts/build-dev`, R1 ([заметки](doc/build-1964.md)) |
| 1971 ² | 2004-11-23 | [`build-1971`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1971) | R1, R2 — DLL (DX9) | ✅ 344 | `hosts/build-dev`, R1 ([заметки](doc/build-1971.md)) |
| 1994 ² | 2004-12-16 | [`build-1994`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-1994) | R1, R2 — DLL (DX9) | ✅ 2515 | `hosts/build-dev`, R1 ([заметки](doc/build-1994.md)) |
| 2008 | 2004-12-30 | [`build-2008`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2008) | R1, R2 — DLL (DX9) | ✅ 993 | `hosts/build-dev`, R1 ([заметки](doc/build-2008.md)) |
| 2212 ² | 2005-01-22 | [`build-2212`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2212) | R1, R2 — DLL (DX9) | ✅ 1222 | `hosts/build-dev`, R1 ([заметки](doc/build-2212.md)) |
| 2218 ² | 2005-01-28 | [`build-2218`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2218) | R1, R2 — DLL (DX9) | ✅ 418 | `hosts/build-dev`, R1 ([заметки](doc/build-2218.md)) |
| 2205 ¹ | 2005-04-15 | [`build-2205`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2205) | R1, R2 — DLL (DX9) | ✅ 5963 | `hosts/build-dev`, R1 ([заметки](doc/build-2205.md)) |
| 2215 ² | 2005-04-25 | [`build-2215`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2215) | R1, R2 — DLL (DX9) | ✅ 349 | `hosts/build-dev`, R1 ([заметки](doc/build-2215.md)) |
| 2217 ² | 2005-07-27 | [`build-2217`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2217) | R1, R2 — DLL (DX9) | ✅ 4756 | `hosts/build-dev`, R1 ([заметки](doc/build-2217.md)) |
| 2232 ² | 2005-08-11 | [`build-2232`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2232) | R1, R2 — DLL (DX9) | ✅ 1096 | `hosts/build-dev`, R1 ([заметки](doc/build-2232.md)) |
| 2307 ² | 2005-10-25 | [`build-2307`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2307) | R1, R2 — DLL (DX9) | ✅ 4082 | `hosts/build-dev`, R1 ([заметки](doc/build-2307.md)) |
| 2571 ² | 2006-03-16 | [`build-2571`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2571) | R1, R2 — DLL (DX9) | ✅ 7322 | `hosts/build-dev`, R1 ([заметки](doc/build-2571.md)) |
| 2559 ¹ | 2006-05-04 | [`build-2559`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2559) | R1, R2 — DLL (DX9) | ✅ 1437 | `hosts/build-dev`, R1 ([заметки](doc/build-2559.md)) |
| 2588 ² | 2006-08-02 | [`build-2588`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2588) | R1, R2 — DLL (DX9) | ✅ 2401 | `hosts/build-dev`, R1 ([заметки](doc/build-2588.md)) |
| 2590 ² | 2006-08-04 | [`build-2590`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2590) | R1, R2 — DLL (DX9) | ✅ 24 | `hosts/build-dev`, R1 ([заметки](doc/build-2590.md)) |
| 2604 ² | 2006-08-18 | [`build-2604`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2604) | R1, R2 — DLL (DX9) | ✅ 148 | планируется |
| 2607 | 2006-08-21 | [`build-2607`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2607) | R1, R2 — DLL (DX9) | ✅ 139 | планируется |
| 2945 ² | 2007-01-25 | [`build-2945`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2945) | R1, R2 — DLL (DX9) | ✅ 3417 | планируется |
| 2939 ¹ ² | 2007-02-19 | [`build-2939`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2939) | R1, R2 — DLL (DX9) | ✅ 450 | планируется |
| 2947 ² | 2007-02-27 | [`build-2947`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947) | R1, R2 — DLL (DX9) | ✅ 102 | планируется |
| патч 1.0001 ² | 2007-03-22 | [`build-2947-patch1`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947-patch1) | диффы DLL (исходников в архиве нет) | ✅ 72 | первый патч |
| патч 1.0003 | 2007-05-07 | [`build-2947-patch3`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947-patch3) | диффы DLL (исходников в архиве нет) | ✅ 14 | выборочно: 10 из 14 |
| после 1.0003 (не билд) | 2007-06-28 | [`build-2947-tail`](https://github.com/shibisty/xray-vss-archive/releases/tag/build-2947-tail) | движок не меняется | ✅ 23 | последний чекин VSS |

¹ номера билдов идут не по датам: движок считает номер по дате компиляции и прибавляет дни только с июля
(`xr_3da/log.cpp`: `for (mcnt=6; mcnt<mnum; mcnt++)`), поэтому с января по июнь номер равен *день месяца +
(год−1999)·365*: 1 июня 2002 даёт 1096, после 1114 от 19 мая. Отмечен билд, номер которого меньше
номера предыдущего. Формула воспроизводит все билды от 749 до 2947 и даёт 1834 и 9 февраля, и 9 мая 2004 г.,
поэтому даты достоверны, и таблица идёт по датам.
² тег перенесён с последнего коммита дня на последний коммит перед сборкой: 1233 слинкован в 12:08 UTC, а
последний check-in дня — в 17:50; в exe 1265 остались строки, удалённые в 07:58, хотя он слинкован в 08:04 UTC.
Этот же билд показывает, что даты коммитов — UTC. 1469 собран из исходников, взятых между 10:06 и 10:58 (строк
более поздних check-in'ов в нём нет); для 1472 два архива содержат дневную сборку 12 мая, DLL R2 которой
пересобрана в 12:04, а один — ночную сборку 11→12 мая. 1475 собран из исходников, взятых между 05:54 и 07:49, а DLL R2 в нём
старая, от 11 июля. Для 1510 в архиве только бинарники следующего дня (билд 1511); тег стоит на последнем
check-in'е перед записанным в логе запуском 1510 — это верхняя граница. 1512 — последний check-in перед
линковкой в 11:20 UTC. Бинарники в архиве 1537 — это сборка 1569 с переписанной датой в xrCore.dll, поэтому тег 1537
остаётся на последнем check-in'е 15 сентября как верхняя граница. 1558 сверен по xrGame.dll (09:37 UTC): тег — последний
check-in перед первым, которого в нём нет. 1569 и 1580 — последние check-in'ы перед сборкой движка; 1610, 1834 (май), 2215, 2217, 2232 и 2571 — последние check-in'ы перед первым, которого нет в их бинарниках; 1623, 1629, 1632, 1851, 1828, 1829, 1834, 1835, 1844, 1849, 1833, 1850, 1893, 1911, 1917, 1925, 1935, 1964, 1971, 1994, 2212, 2218, 2307, 2588, 2604 и 2939 — последние check-in'ы перед линковкой ядра (для 1834 и 1849 — перед более поздней из двух). У 2590 своего архива нет: его тег — последний check-in перед xrGame.dll, пересобранной 4 августа 2006 г. и лежащей в архиве 2588. В 2945 у DLL ядра метки PE от августа–сентября 2007 г., позже конца архива, поэтому опорой служит xrCPU_Pipe (17:34 UTC); 2939 и 2945 упакованы инсталляторами Inno Setup. 2947 — розничная 1.0000 (xrCore от 27 февраля 2007 г.); C++ после 2939 не менялся, а несжатые конфиги в её `gamedata.dba` датируют контент между 27 февраля 17:30 и 28 февраля 09:41 UTC, поэтому её тег — последний check-in 27 февраля. Патч 1.0001 (установщик от 23 марта 2007 г.) несёт конфиги и скрипты на 22 марта 19:26 UTC, найденные побайтово в его `gamedata.dbb`.

### Неофициальные чекпоинты рендера (`no-*`)

Не официальные билды: 39 дат между ними, когда рендер реально менялся; тег стоит на конце дня, как если бы программист рендера собрал движок в тот вечер. Номер считается по той же формуле; если две даты дают один номер, к нему добавлен месяц. Бинарники этих дат неизвестны.

| Чекпоинт | Дата | Тег | Внутри сегмента | Что умеет рендер |
|---|---|---|---|---|
| 1102 | 2002-03-07 | [`no-1102`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1102) | build-1114 | Новая шейдерная система: блендеры, shaders.xr, сортировка по состояниям. **Работает**: `hosts/build-dev` ([заметки](doc/no-1102.md)) |
| 1105 | 2002-04-10 | [`no-1105`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1105) | build-1114 | Постобработка через render target: размытие и ч/б экран. **Работает**: `hosts/build-dev` ([заметки](doc/no-1105.md)) |
| 1125 | 2002-04-30 | [`no-1125`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1125) | build-1114 | Многотекстурные блендеры: лайтмапа, детейл, env-map. **Работает**: `hosts/build-dev` ([заметки](doc/no-1125.md)) |
| 1109 | 2002-06-14 | [`no-1109`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1109) | build-1096 | HOM: программная окклюзия статической геометрии. **Работает**: `hosts/build-dev` ([заметки](doc/no-1109.md)) |
| 1121 | 2002-07-26 | [`no-1121`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1121) | build-1154 | Проекционные тени от объектов с размытием (CLightShadows). **Работает**: `hosts/build-dev` ([заметки](doc/no-1121.md)) |
| 1139 | 2002-08-13 | [`no-1139`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1139) | build-1154 | Освещение по объектам и проектор теней CLightProjector. **Работает**: `hosts/build-dev` ([заметки](doc/no-1139.md)) |
| 1189 | 2002-10-02 | [`no-1189`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1189) | build-1154 | LOD-билборды: визуалы FLOD с плавным переходом по дистанции. **Работает**: `hosts/build-dev` ([заметки](doc/no-1189.md)) |
| 1212 | 2002-10-25 | [`no-1212`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1212) | build-1230 | Детейл-текстуры и шейдерные объекты-детали. **Работает**: `hosts/build-dev` ([заметки](doc/no-1212.md)) |
| 1277 | 2002-12-29 | [`no-1277`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1277) | build-1265 | Стенд xray2render: deferred G-buffer и свет с shadow map. **Работает** (рендер движка, без стенда): `hosts/build-dev` ([заметки](doc/no-1277.md)) |
| 1476 | 2003-01-16 | [`no-1476`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1476) | build-1265 | Стенд: бамп-маппинг, gloss и bloom. **Работает** (рендер движка, без стенда): `hosts/build-dev` ([заметки](doc/no-1476.md)) |
| 1485 | 2003-02-25 | [`no-1485`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1485) | build-1465 | Шейдерный конвейер DX9 в движке: таблицы констант, детейл. **Работает**: `hosts/build-dev` ([заметки](doc/no-1485.md)) |
| 1488 | 2003-03-28 | [`no-1488`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1488) | build-1465 | Рендер вынесен в отдельную DLL xrRender_R1. **Работает**: `hosts/build-dev` ([заметки](doc/no-1488.md)) |
| 1468-apr | 2003-04-08 | [`no-1468-apr`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1468-apr) | build-1465 | Отложенный рендер R2 выводит G-буфер. **Работает** (R1, без недописанного R2): `hosts/build-dev` ([заметки](doc/no-1468-apr.md)) |
| 1479 | 2003-04-19 | [`no-1479`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1479) | build-1465 | R2: тени от солнца и точечный свет со стенсил-маской. **Работает** (R1, без недописанного R2): `hosts/build-dev` ([заметки](doc/no-1479.md)) |
| 1490-apr | 2003-04-30 | [`no-1490-apr`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1490-apr) | build-1465 | R2: bloom, небо отдельным проходом, прожекторы. **Работает** (R1, без недописанного R2): `hosts/build-dev` ([заметки](doc/no-1490-apr.md)) |
| 1490-may | 2003-05-30 | [`no-1490-may`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1490-may) | build-1472 | R2: постобработочное сглаживание в фазе combine. **Работает** (R1, без недописанного R2): `hosts/build-dev` ([заметки](doc/no-1490-may.md)) |
| 1468-jul | 2003-07-08 | [`no-1468-jul`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1468-jul) | build-1475 | Источники света и объекты через пространственную базу. **Работает** (R1, без недописанного R2): `hosts/build-dev` ([заметки](doc/no-1468-jul.md)) |
| 1482 | 2003-07-22 | [`no-1482`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1482) | build-1475 | Ресурсы шейдеров и целей рендера со счётчиком ссылок. **Работает** (R1, без недописанного R2): `hosts/build-dev` ([заметки](doc/no-1482.md)) |
| 1595 | 2003-11-12 | [`no-1595`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1595) | build-1610 | R1: общий dsgraph и проективные прожекторы. **Работает**: `hosts/build-dev` ([заметки](doc/no-1595.md)) |
| 1640 | 2003-12-27 | [`no-1640`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1640) | build-1851 | R2: переработанное накопление света и отсечение. **Работает**: `hosts/build-dev` ([заметки](doc/no-1640.md)) |
| 1834 | 2004-01-09 | [`no-1834`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1834) | build-1851 | R1: точечный свет и интерфейс glow. **Работает**: `hosts/build-dev` ([заметки](doc/no-1834.md)) |
| 1844 | 2004-01-19 | [`no-1844`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1844) | build-1851 | R2: заработал проход распаковки глубины G-буфера. **Работает**: `hosts/build-dev` ([заметки](doc/no-1844.md)) |
| 1849 | 2004-03-24 | [`no-1849`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1849) | build-1849 | R2: источники света с occlusion query и scissor. **Работает**: `hosts/build-dev` ([заметки](doc/no-1849.md)) |
| 1828 | 2004-04-03 | [`no-1828`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1828) | build-1849 | R2: непрямой свет, таблица материалов, быстрый bloom. **Работает**: `hosts/build-dev` ([заметки](doc/no-1828.md)) |
| 1840 | 2004-04-15 | [`no-1840`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1840) | build-1849 | R2: излучающая геометрия и карты высот. **Работает**: `hosts/build-dev` ([заметки](doc/no-1840.md)) |
| 1853 | 2004-04-28 | [`no-1853`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1853) | build-1849 | R2: тонмаппинг по яркости, небо, искажения. **Работает**: `hosts/build-dev` ([заметки](doc/no-1853.md)) |
| 1835 | 2004-06-10 | [`no-1835`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1835) | build-1842 | R1: аппаратный скининг на вершинных шейдерах. **Работает**: `hosts/build-dev` ([заметки](doc/no-1835.md)) |
| 1841 | 2004-07-16 | [`no-1841`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-1841) | build-1865 | Прототип теней солнца LiSPSM в TestBed. **Работает**: `hosts/build-dev` ([заметки](doc/no-1841.md)) |
| 2194 | 2005-02-04 | [`no-2194`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2194) | build-2205 | R1/R2: новые классы визуалов и быстрая геометрия. **Работает**: `hosts/build-dev` ([заметки](doc/no-2194.md)) |
| 2205-feb | 2005-02-15 | [`no-2205-feb`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2205-feb) | build-2205 | R2: Z-prefill и быстрая геометрия для теней. **Работает**: `hosts/build-dev` ([заметки](doc/no-2205-feb.md)) |
| 2205-mar | 2005-03-15 | [`no-2205-mar`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2205-mar) | build-2205 | Сортировка HOM, подстройка LOD, затухание динамики. **Работает**: `hosts/build-dev` ([заметки](doc/no-2205-mar.md)) |
| 2246 | 2005-08-25 | [`no-2246`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2246) | build-2232 | R2: фаза постобработки и амбиент солнца. **Работает**: `hosts/build-dev` ([заметки](doc/no-2246.md)) |
| 2265 | 2005-09-13 | [`no-2265`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2265) | build-2232 | Смешивание погоды, текстуры неба, блики линз. **Работает**: `hosts/build-dev` ([заметки](doc/no-2265.md)) |
| 2365 | 2005-12-22 | [`no-2365`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2365) | build-2571 | R2: рендер меню, порталы, пресеты качества. **Работает**: `hosts/build-dev` ([заметки](doc/no-2365.md)) |
| 2566 | 2006-01-11 | [`no-2566`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2566) | build-2571 | Отдельный проход следов (wallmarks) в R1/R2. **Работает**: `hosts/build-dev` ([заметки](doc/no-2566.md)) |
| 2562 | 2006-03-07 | [`no-2562`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2562) | build-2571 | Калькулятор пикселей для LOD-коэффициентов. **Работает**: `hosts/build-dev` ([заметки](doc/no-2562.md)) |
| 2689 | 2006-11-11 | [`no-2689`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2689) | build-2945 | R2: четыре детальные текстуры с нормалями |
| 2717 | 2006-12-09 | [`no-2717`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2717) | build-2945 | Динамическое полусферическое освещение объектов в R2 |
| 2926 | 2007-01-06 | [`no-2926`](https://github.com/shibisty/xray-vss-archive/releases/tag/no-2926) | build-2945 | R2: статичное солнце, LOD света и тест по HOM |

## Что работает

- Аддон — расширение Blender 4.2+ с движком рендера **X-Ray (музей)**: вьюпорт в режиме Rendered и F12
  показывают кадры движка.
- Сцена: меши → модели OGF (из памяти), базовый цвет или картинка материала → текстура DDS, точечные лампы и
  прожекторы → свет X-Ray, **солнце** Blender управляет солнцем движка (направление и цвет) вместо погоды.
  Текстура или шейдер игры задаются в материале свойствами `xray_texture` и `xray_shader`.
- Подставка: пустой сгенерированный уровень под сценой Blender или любой уровень из gamedata игры.
- Обновления точечные: перемещение объекта — только матрица, правка меша — только этот объект, правка лампы —
  только лампы. Большая сцена (Amazon Lumberyard Bistro, 1297 объектов, 2,8 млн треугольников) уходит при
  первом F12 меньше чем за минуту, в основном — перевод текстур.
- Интерфейс на языке Blender: английский, русский, украинский, немецкий, французский, испанский, японский,
  китайский упрощённый ([`i18n.py`](addon/xray_bridge/i18n.py)).

GI как в Cycles/EEVEE в X-Ray нет. Рассеянный свет в игре — *hemi*, его запекает в статику компилятор уровней
xrLC. Для сцены Blender его можно запечь так же: «Рендер > X-Ray > Запечённый HEMI» — меши уходят статикой
уровня-подставки, хост трассирует лучи полусферы xrLC (26 или 91 направление) по CForm из каждой вершины и
записывает hemi и видимость солнца в вершины (`bake.hemi`), затем перезагружает уровень. Без этого флажка меши —
динамические модели, их hemi движок берёт от плоскости земли.

## Состав

```
addon/xray_bridge/   расширение Blender 4.2+ (RenderEngine «X-Ray (музей)»)
hosts/common/        протокол на C++98: TCP-сервер, JSON, кадр в разделяемой памяти
hosts/soc-1.0/       xrBridgeGame (замена xrGame.dll) и patches/ для дерева X-Ray 1.0
build.bat, build.ps1 проверка окружения, исходники, сборка, раскладка — одной командой
                     (`-Exhibit soc-1.0|cs-1.5|cop-1.6|openxray|lost-alpha|olr-3.0|build-1097|build-1098|no-1102|no-1105|no-1125|build-1114|build-1096|no-1109|no-1121|no-1139|build-1154|no-1189|no-1212|build-1230|build-1233|build-1254|build-1265|no-1277|no-1476|no-1485|build-1465|no-1488|no-1468-apr|no-1479|no-1490-apr|build-1469|build-1472|no-1490-may|no-1468-jul|build-1475|no-1482|build-1510|build-1512|build-1537|build-1558|build-1569|build-1580|no-1595|build-1610|build-1616|build-1623|build-1629|build-1632|no-1640|no-1834|no-1844|build-1851|build-1828|build-1829|build-1834|build-1835|build-1844|build-1849|no-1849|no-1828|no-1840|no-1853|build-1833|build-1834-may|no-1835|build-1842|build-1850|no-1841|build-1865|build-1893|build-1902|build-1911|build-1917|build-1925|build-1935|build-1936|build-1964|build-1971|build-1994|build-2008|build-2212|build-2218|no-2194|no-2205-feb|no-2205-mar|build-2205|build-2215|build-2217|build-2232|no-2246|no-2265|build-2307|no-2365|no-2566|no-2562|build-2571|build-2559|build-2588|build-2590`, `-DevArchives` папка с архивами билдов, `-Game` каталог ТЧ, `-CsGame` каталог ЧН, `-CopGame` каталог ЗП, `-LaGame` каталог Lost Alpha, `-OlrGame` каталог OLR)
test.bat, test.ps1   тесты аддона (модульные и в Blender)
tests/               тесты
tools/fake_host.py   хост без движка (небо и сетка по камере): проверка аддона и тесты
tools/test_client.py проверка протокола без Blender
museum/              исходники движков — подмодули git (xrmodder/x-ray, OpenXRay/xray @ GSC ff6e880)
runtime/, deps/      готовый хост, скачанные DLL (не в репозитории)
doc/                 протокол, заметки по экспонатам, шейдеры X-Ray как ноды Blender (проект)
```

## Быстрая проверка без движка

1. Установить аддон: Blender → Edit → Preferences → Get Extensions → Install from Disk… → zip каталога
   `addon/xray_bridge` (`build.bat` делает `runtime\xray_bridge.zip`).
2. `python tools\fake_host.py`
3. В настройках аддона: Хост = «Подключаться», порт 47001. Render Engine = «X-Ray (музей)», вьюпорт → Rendered.
   Появится сетка пола с осями X (красная) и Y (зелёная), совпадающая с сеткой Blender.

## С движком ТЧ

1. Нужны git и Visual Studio 2022 или новее с C++ для Win32 (берётся самый новый набор: v143, на VS 2026 —
   v145). DirectX SDK и остальные зависимости лежат в дереве исходников; диск `X:` не нужен.
2. `git clone --recursive <этот репозиторий>`, затем `build.bat`: проверит окружение, обновит подмодули,
   наложит правки совместимости, соберёт движок, рендеры и мост и разложит `runtime\soc-1.0`
   ([подробно](doc/soc-1.0.md)). Ресурсы игры (текстуры, уровни, конфиги) копируются из каталога игры:
   `-Game "C:\...\Shadow of Chernobyl"` или `runtime\soc-1.0\game_path.txt`.
3. Установить `runtime\xray_bridge.zip`. В настройках аддона «Хост ТЧ 1.0» = `runtime\soc-1.0\bin\xrEngine.exe`.
   Движок рендера **X-Ray (музей)**, F12.

Журналы: `runtime\soc-1.0\appdata\xrb_addon.log` (аддон) и `runtime\soc-1.0\appdata\logs\` (движок).

## Тесты

`test.bat` — все тесты аддона в Blender (ищется сам в Program Files\Blender Foundation или PATH; свой путь:
`test.bat -Blender "D:\Blender 5.1\blender.exe"`). Без Blender: `test.bat -Python python` — только модульные
(нужен numpy). Код выхода 0 — всё прошло.

- `tests/unit` — без Blender: форматы OGF/DDS/подставки (разбор записанного), оси, клиент протокола
  (пачки, ошибки, команды во время ожидания кадра), сессия с поддельным хостом, полнота и согласованность
  переводов (все строки интерфейса в коде — английские msgid из `i18n.T`), версия манифеста.
- `tests/blender` — в Blender: сцена → команды хосту (первый проход, перемещение — только матрица, правка
  меша, удаление, связанные копии, обход треугольников, UV, текстуры цвета/картинки, лампы, солнце),
  выбор прохода по `depsgraph.updates`, регистрация движка, панелей и переводов.
- Хост в тестах — `tools/fake_host.py` в потоке того же процесса (`fake_host.start()`), журнал команд в
  `state["log"]`.

Шейдеры X-Ray как ноды материалов Blender — [doc/materials.md](doc/materials.md) (проект).
