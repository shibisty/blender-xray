# X-Ray Bridge — музей рендеров X-Ray во вьюпорте Blender

Blender отдаёт камеру (а дальше — модели и уровень) внешнему процессу с **оригинальным** движком X-Ray и показывает
кадр, который нарисовал настоящий рендер игры. Каждая версия движка — свой хост; код рендеров не меняется.

План: проект `xray-1.7`, `claude/blender_link_plan.md`. Протокол: [doc/protocol.md](doc/protocol.md).

| Экспонат | Рендеры | Хост | Состояние |
|---|---|---|---|
| X-Ray 1.0 — Тень Чернобыля | R1, R2a, R2 (DX9) | `hosts/soc-1.0` ([заметки](doc/soc-1.0.md)) | код хоста и аддона, ждёт первой сборки |
| X-Ray 1.0, сборки 2002–2004 | R1 (DX8) | — | по истории gitxray |
| ЧН 1.5.10, ЗП 1.6.02, Lost Alpha, OLR 3.0 | … | — | дальше |

## Состав

```
addon/xray_bridge/   расширение Blender 4.2+ (RenderEngine «X-Ray (музей)»)
hosts/common/        протокол на C++98: TCP-сервер, JSON, кадр в разделяемой памяти
hosts/soc-1.0/       xrBridgeGame — замена xrGame.dll для X-Ray 1.0 + install.py
tools/fake_host.py   хост без движка (сетка и небо по камере) — проверка аддона
tools/test_client.py проверка протокола без Blender
museum/              исходники движков (не в репозитории): tools\fetch_museum.bat
```

## Быстрая проверка без движка

1. Установить аддон: Blender → Edit → Preferences → Get Extensions → Install from Disk… → zip каталога
   `addon/xray_bridge` (или ссылка на каталог в `%APPDATA%\Blender Foundation\Blender\<версия>\extensions\user_default`).
2. `python tools\fake_host.py`
3. В настройках аддона: Хост = «Подключаться», порт 47001. Render Engine = «X-Ray (музей)», вьюпорт → Rendered.
   Должна появиться сетка пола с осями X (красная) и Y (зелёная), совпадающая с сеткой Blender.

## С движком ТЧ

См. [doc/soc-1.0.md](doc/soc-1.0.md): собрать оригинальное решение VS2005, затем `install.py` и проект
`xrBridgeGame`. В настройках аддона указать `x:\binaries_xrb\xr_3da.exe` и каталог игры (с `fsgame.ltx`),
во вкладке Render — уровень (например `l01_escape`) и рендер.
