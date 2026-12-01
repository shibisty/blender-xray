# Экспонат cop-1.6: X-Ray 1.6.02 (S.T.A.L.K.E.R.: Зов Припяти)

Рендеры: **R1**, **R2a**, **R2**, **R2.5**, **R3** (DX10), **R4** (DX11).

## Исходники

- Подмодуль `museum/cop-1.6` = `github.com/OpenXRay/xray-16` @ **`8030188`** (28.09.2014). История:
  `ce3c373` «Restore original sources state (almost unmodified leaked version)» — утёкшее дерево 1.6.02 (проекты VS2008
  `.vcproj`, STLport, без `sdk`: собрать как есть нельзя) → `b5fa8cd` «Migrate to VS2013» (проекты `.vcxproj`, без
  STLport) → `8030188` (пути). Код рендеров (`src/Layers`) от `ce3c373` отличается в 4 файлах на +3/−30 строк
  (`HWCaps.cpp`, `ResourceManager_Scripting.cpp`, `dx10ResourceManager_Scripting.cpp` — привязки Lua под STLport).
  Позже OpenXRay меняет рендеры сильно (к 12.2014 — 16 файлов, дальше — сотни): это уже экспонат `openxray`.
- Сторонние библиотеки дерево ждёт в `$(XRAY_16X_LIBS)` (у OpenXRay это был отдельный архив). Собираем каталог
  `deps\xray16x_libs` из того, что уже есть в музее: Xiph (ogg 1.3.5, theora 1.1.1, vorbis 1.3.7) и BugTrap — проекты
  VS2022 из дерева ТЧ (xrmodder); OpenAutomate (`oalibmt.lib` → `oalib.lib`) и NVAPI — из `sdk` ЧН (xray-15).
- DirectX SDK June 2010 — как у ЧН (`deps\dxsdk_jun2010`).
- Правки совместимости — `hosts/cop-1.6/patches`, настройки компилятора — `hosts/cop-1.6/compat/xrb.override.props`.

## Ресурсы

- `museum/cop-1.6-res` = тот же репозиторий @ **`0d00ac8`** «Add reference configs, scripts and shaders» (04.10.2014):
  оригинальные шейдеры `r1/r2/r3` (R3 и R4 — общие), конфиги и скрипты 1.6.02.
- Текстуры, модели, уровни, анимации и `*.xr` — копия распакованной `gamedata` установленной игры (`-CopGame`),
  шейдеры/конфиги/скрипты игры заменяются оригинальными (у пользователя в игре могут быть свои шейдеры).

## Мост

Как у ЧН (`doc/cs-1.5.md`), отличия ЗП: `OnFrame` — `__stdcall` (`_BCL`), `LoadTitle(bool, shared_str)`, у уровня —
`OpenDemoFile`/`net_StartPlayDemo`, у HUD нет `GetUI`; R4 — та же обрезка ширины до кратной 64 (DX11 `Map` без `RowPitch`).

## Совместимость с MSVC 14.5x (VS2026)

Учтено всё, что понадобилось ЧН (`doc/cs-1.5.md`), кроме того, что в дереве ЗП уже исправлено OpenXRay
(luabind `std::terminate`/`get_class_rep`, `std::terminate` в рендерах): патчи 0001 `xr_delete`, 0002
`_set_new_handler`, 0003 `_quaternion` без `XRCORE_API`, 0004 `light::export`; `compat/` — те же `typeinfo.h`,
`hash_map`/`hash_set`, `xrb_compat.h`, `xrb_iob.cpp` (здесь `oalib.lib` линкуют и `xrEngine`, и `xrRender_R1..R4`),
DXSDK и `legacy_stdio_definitions.lib`; плюс `libcmt.lib` в игнорируемых: `ogg_static.lib` из дерева ТЧ собран с `/MT`,
а дерево ЗП — `/MD`. Мост задаёт `luabind::allocator` так же, как у ЧН.

## Сборка

`build.bat -Exhibit cop-1.6 -CopGame "C:\games\stalker\Call of Pripyat"`.
Логи: `museum\cop-1.6\intermediate\logs\build_engine_<cfg>.log`, `build_bridge_<cfg>.log`.
