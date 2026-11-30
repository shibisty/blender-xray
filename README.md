# X-Ray Bridge — музей рендеров X-Ray во вьюпорте Blender

Blender отдаёт камеру (а дальше — модели и уровень) внешнему процессу с **оригинальным** движком X-Ray и показывает
кадр, который нарисовал настоящий рендер игры. Каждая версия движка — свой хост; код рендеров не меняется.

План: проект `xray-1.7`, `claude/blender_link_plan.md`. Протокол: [doc/protocol.md](doc/protocol.md).

| Экспонат | Рендеры | Хост | Состояние |
|---|---|---|---|
| X-Ray 1.0 — Тень Чернобыля (GSC 1.0007rc1, сборка VS2022) | R1, R2a, R2 (DX9) | `hosts/soc-1.0` ([заметки](doc/soc-1.0.md)) | код хоста и аддона, `build.bat`; ждёт первой сборки |
| X-Ray 1.0, сборки 2002–2004 | R1 (DX8) | — | по истории gitxray |
| ЧН 1.5.10, ЗП 1.6.02, Lost Alpha, OLR 3.0 | … | — | дальше |

## Состав

```
addon/xray_bridge/   расширение Blender 4.2+ (RenderEngine «X-Ray (музей)»)
hosts/common/        протокол на C++98: TCP-сервер, JSON, кадр в разделяемой памяти
hosts/soc-1.0/       xrBridgeGame (замена xrGame.dll, VS2022) и patches/ для дерева X-Ray 1.0
build.bat, build.ps1 проверка окружения, исходники, сборка, раскладка — одной командой
tools/fake_host.py   хост без движка (сетка и небо по камере) — проверка аддона
tools/test_client.py проверка протокола без Blender
museum/              исходники движков — подмодули git (xrmodder/x-ray, OpenXRay/xray @ GSC ff6e880)
runtime/, deps/      готовый хост, скачанные DLL (не в репозитории)
```

## Быстрая проверка без движка

1. Установить аддон: Blender → Edit → Preferences → Get Extensions → Install from Disk… → zip каталога
   `addon/xray_bridge` (или ссылка на каталог в `%APPDATA%\Blender Foundation\Blender\<версия>\extensions\user_default`).
2. `python tools\fake_host.py`
3. В настройках аддона: Хост = «Подключаться», порт 47001. Render Engine = «X-Ray (музей)», вьюпорт → Rendered.
   Должна появиться сетка пола с осями X (красная) и Y (зелёная), совпадающая с сеткой Blender.

## Тесты

`test.bat` — все тесты аддона в Blender (ищется сам в Program Files\Blender Foundation или PATH;
свой путь: `test.bat -Blender "D:\Blender 5.1\blender.exe"`). Без Blender: `test.bat -Python python` —
только модульные (нужен numpy). Код выхода 0 — всё прошло.

- `tests/unit` — без Blender: форматы OGF/DDS/подставки (разбор записанного), оси, клиент протокола
  (пачки, ошибки, команды во время ожидания кадра), сессия с поддельным хостом, полнота и согласованность
  переводов (все строки интерфейса в коде — английские msgid из `i18n.T`), версия манифеста.
- `tests/blender` — в Blender: сцена → команды хосту (первый проход, перемещение — только матрица, правка
  меша, удаление, связанные копии, обход треугольников, UV, текстуры цвета/картинки, лампы, солнце),
  выбор прохода по `depsgraph.updates`, регистрация движка, панелей и переводов.
- Хост в тестах — `tools/fake_host.py` в потоке того же процесса (`fake_host.start()`), журнал команд в
  `state["log"]`.

## С движком ТЧ

1. Нужны только git и Visual Studio 2022 (или новее) с C++ и набором v143 для Win32. DirectX SDK и остальные
   зависимости лежат в дереве исходников; диск `X:` и ресурсы игры не нужны.
2. `git clone --recursive <этот репозиторий>` (исходники движков — подмодули в `museum\`); `build.bat` —
   проверит окружение, подтянет подмодули, соберёт и разложит хост в `runtime\soc-1.0`
   (подробно — [doc/soc-1.0.md](doc/soc-1.0.md)).
3. В настройках аддона: «Хост ТЧ 1.0» = `runtime\soc-1.0\bin\xrEngine.exe`. Каталог игры — необязательно.

Шейдеры X-Ray как ноды материалов Blender — [doc/materials.md](doc/materials.md).
