"""Сессия с хостом: запуск процесса движка, подключение, загрузка уровня, кадры в фоне.

Сеть и ожидание — в рабочем потоке; текстуры GPU создаются только в главном потоке Blender (poll_frame).
Без bpy — проверяется вне Blender.
"""
import os
import subprocess
import threading
import time

from . import client


def _print_log(msg):
    print("X-Ray:", msg)


log = _print_log        # engine.py подменяет на журнал аддона (appdata\xrb_addon.log); тесты — без bpy


class HostConfig:
    """Что и как запускать. Заполняется из настроек аддона и сцены (prefs.py / props.py)."""

    def __init__(self):
        self.profile = "soc-1.0"
        self.mode = "launch"          # launch — запустить хост; attach — подключиться к уже запущенному
        self.exe = ""                 # runtime\<профиль>\bin\xrEngine.exe
        self.game_root = ""           # каталог с fsgame.ltx (игра ТЧ)
        self.appdata = ""             # отдельный $app_data_root$ хоста: user.ltx, логи
        self.port = 47001
        self.run_port = 0             # фактический порт запущенного хоста (не входит в key)
        self.renderer = "r2"          # r1 | r2a | r2 | r2.5 | r3 (RENDERERS[profile])
        self.level = ""
        self.show_window = False
        self.extra_args = ""
        self.gamedata = ""            # gamedata хоста (уровень-подставка и текстуры сцены)
        self.ground = 0.0             # высота плоскости CForm подставки (Blender Z)
        self.gfx = ()                 # настройки графики игры: ((команда, значение, depend), ...) -> user.ltx

    def key(self):
        # подставка xrb_* пишется до запуска хоста (движок читает список файлов один раз) — смена на неё = перезапуск
        stage = self.level if self.level.startswith("xrb_") else ""
        # настройки графики с depend="restart" применяются только при запуске — их смена перезапускает хост
        restart = tuple((c, v) for c, v, d in self.gfx if d == "restart")
        return (self.profile, self.mode, self.exe, self.game_root, self.appdata, self.port,
                self.renderer, self.show_window, self.extra_args, stage, restart)


# экспонаты музея и их рендеры (значение консольной команды renderer: renderer_<имя>)
RENDERERS = {
    "soc-1.0": ("r1", "r2a", "r2"),
    "cs-1.5": ("r1", "r2a", "r2", "r2.5", "r3"),
    "cop-1.6": ("r1", "r2a", "r2", "r2.5", "r3", "r4"),
    # OpenXRay: R1 убран; xrRender_R4 (DX11) даёт R2a…R4, xrRender_GL — OpenGL
    "openxray": ("r2a", "r2", "r2.5", "r3", "r4", "rgl"),
    # Lost Alpha (движок 2014 г. на базе ТЧ): R1, R2a, R2 (DX9) и R3 (DX10); R2.5 нет
    "lost-alpha": ("r1", "r2a", "r2", "r3"),
    # Lost Alpha Developer's Cut (движок 1.4007, 2018): к рендерам LA добавлен R4 (DX11)
    "lost-alpha-dc": ("r1", "r2a", "r2", "r3", "r4"),
    # IX-Ray 1.6 (x64, на ЗП): R1, R2 (DX9) и R4 (DX11); R2a, R2.5 и R3 в нём убраны
    "ixray-1.6": ("r1", "r2", "r4"),
    # OGSR Engine (x64, на ТЧ и на ЗП): один рендер — R4 (DX11), без выбора
    "ogsr-soc": ("r4",),
    "ogsr-cop": ("r4",),
    # X-Ray Monolith (движок Anomaly 1.5.3, x64): exe на каждый рендер, собран AnomalyDX11.exe — R4
    "monolith": ("r4",),
    # Oblivion Lost Remake (движок OLR на X-Ray 1.0): R1, R2a, R2 (DX9), выбор — как у ТЧ
    "olr-3.0": ("r1", "r2a", "r2"),
    # funnystalker (xray-1.7, ветка mm, x64): RendererNG (Direct3D 12) в режиме трассировки пути
    "funnystalker": ("rng",),
    # билды разработки 2002 года (build-<N> — официальный, no-<N> — чекпоинт рендера между ними): рендер DirectX 8
    # внутри XR_3DA.exe, без выбора
    "build-1097": ("r1",),
    "build-1098": ("r1",),
    "no-1102": ("r1",),
    "no-1105": ("r1",),
    "no-1125": ("r1",),
    "build-1114": ("r1",),
    "build-1096": ("r1",),
    "no-1109": ("r1",),
    "no-1121": ("r1",),
    "no-1139": ("r1",),
    "build-1154": ("r1",),
    "no-1189": ("r1",),
    "no-1212": ("r1",),
    "build-1230": ("r1",),
    "build-1233": ("r1",),
    "build-1254": ("r1",),
    "build-1265": ("r1",),
    "no-1277": ("r1",),
    "no-1476": ("r1",),
    "no-1485": ("r1",),
    "build-1465": ("r1",),
    "no-1488": ("r1",),
    "no-1468-apr": ("r1",),
    "no-1479": ("r1",),
    "no-1490-apr": ("r1",),
    "build-1469": ("r1",),
    "build-1472": ("r1",),
    "no-1490-may": ("r1",),
    "no-1468-jul": ("r1",),
    "build-1475": ("r1",),
    "no-1482": ("r1",),
    "build-1510": ("r1",),
    "build-1512": ("r1",),
    "build-1537": ("r1",),
    "build-1558": ("r1",),
    "build-1569": ("r1",),
    "build-1580": ("r1",),
    "no-1595": ("r1",),
    "build-1610": ("r1",),
    "build-1616": ("r1",),
    "build-1623": ("r1",),
    "build-1629": ("r1",),
    "build-1632": ("r1",),
    "no-1640": ("r1",),
    "no-1834": ("r1",),
    "no-1844": ("r1",),
    "build-1851": ("r1",),
    "build-1828": ("r1",),
    "build-1829": ("r1",),
    "build-1834": ("r1",),
    "build-1835": ("r1",),
    "build-1844": ("r1",),
    "build-1849": ("r1",),
    "no-1849": ("r1",),
    "no-1828": ("r1",),
    "no-1840": ("r1",),
    "no-1853": ("r1",),
    "build-1833": ("r1",),
    "build-1834-may": ("r1",),
    "no-1835": ("r1",),
    "build-1842": ("r1",),
    "build-1850": ("r1",),
    "no-1841": ("r1",),
    "build-1865": ("r1",),
    "build-1893": ("r1",),
    "build-1902": ("r1",),
    "build-1911": ("r1",),
    "build-1917": ("r1",),
    "build-1925": ("r1",),
    "build-1935": ("r1",),
    "build-1936": ("r1",),
    "build-1964": ("r1",),
    "build-1971": ("r1",),
    "build-1994": ("r1",),
    "build-2008": ("r1",),
    "build-2212": ("r1",),
    "build-2218": ("r1",),
    "no-2194": ("r1",),
    "no-2205-feb": ("r1",),
    "no-2205-mar": ("r1",),
    "build-2205": ("r1",),
    "build-2215": ("r1",),
    "build-2217": ("r1",),
    "build-2232": ("r1",),
    "no-2246": ("r1",),
    "no-2265": ("r1",),
    "build-2307": ("r1",),
    "no-2365": ("r1",),
    "no-2566": ("r1",),
    "no-2562": ("r1",),
    "build-2571": ("r1",),
    "build-2559": ("r1",),
    "build-2588": ("r1",),
    "build-2590": ("r1",),
    # X-Ray 2.0 (прототип S.T.A.L.K.E.R. 2, 2011): один рендер, Direct3D 11
    "xray-2.0": ("dx11",),
}

# профили на движке ТЧ: R2 выбирается ключом -r2/-r2a, модели — форматом ТЧ (без жёсткого скелета ЧН/ЗП)
SOC_FAMILY = ("soc-1.0", "olr-3.0")

# билды разработки 2002-2003 (hosts/build-dev): раскладка runtime\\<профиль>\\{bin, game}, рабочий каталог — game
DEV_BUILDS = ("build-1097", "build-1098", "no-1102", "no-1105", "no-1125", "build-1114", "build-1096",
              "no-1109", "no-1121", "no-1139", "build-1154", "no-1189", "no-1212", "build-1230", "build-1233",
              "build-1254", "build-1265", "no-1277", "no-1476", "no-1485", "build-1465",
              "no-1488", "no-1468-apr", "no-1479", "no-1490-apr", "build-1469", "build-1472",
              "no-1490-may", "no-1468-jul", "build-1475", "no-1482",
              "build-1510", "build-1512", "build-1537", "build-1558",
              "build-1569", "build-1580", "no-1595", "build-1610",
              "build-1616", "build-1623", "build-1629", "build-1632",
              "no-1640", "no-1834", "no-1844", "build-1851", "build-1828", "build-1829",
              "build-1834", "build-1835", "build-1844", "build-1849",
              "no-1849", "no-1828", "no-1840", "no-1853",
              "build-1833", "build-1834-may", "no-1835", "build-1842",
              "build-1850", "no-1841", "build-1865", "build-1893", "build-1902", "build-1911", "build-1917", "build-1925", "build-1935", "build-1936", "build-1964", "build-1971", "build-1994", "build-2008", "build-2212", "build-2218", "no-2194", "no-2205-feb", "no-2205-mar", "build-2205", "build-2215", "build-2217", "build-2232", "no-2246", "no-2265", "build-2307", "no-2365", "no-2566", "no-2562", "build-2571", "build-2559", "build-2588", "build-2590")

# профили, которым модели идут обычным OGF (MT_NORMAL/MT_HIERRARHY); остальным — жёсткой моделью ЧН/ЗП (ogf_rigid)
PLAIN_OGF = SOC_FAMILY + DEV_BUILDS + ("xray-2.0",)

# профили без файлов уровня-подставки: у X-Ray 2.0 уровней нет, у билдов подставку собирает в памяти сам хост
NO_STAGE_FILES = DEV_BUILDS + ("xray-2.0",)

# профили, где сцену рисует трассировка пути: меши и лампы идут «миром библиотеки» (world_sync), F12 ждёт пути
PATH_TRACED = ("funnystalker",)
PATH_BUSY = 12.0                # вьюпорт: столько секунд после изменения просить кадры — картинка накапливается

# имя исполняемого файла хоста: рендеры и xrGame.dll импортируют его по имени — не переименовать
EXE_NAMES = {"lost-alpha": "XR_3DA.exe", "lost-alpha-dc": "XR_3DA.exe", "olr-3.0": "XR_3DA.exe", "xray-2.0": "xrb-xray2.exe",
             "monolith": "AnomalyDX11.exe", "funnystalker": "xrBridge.exe"}
EXE_NAMES.update((_b, "XR_3DA.exe") for _b in DEV_BUILDS)

# OpenXRay: без заставки; CForm подставки меняется на каждом запекании — без кэша дерева CDB (cdb_cache);
# журнал сбрасывается на диск после каждой строки (иначе при падении теряются последние сотни строк)
OXR_ARGS = ["-nosplash", "-no_cdb_cache", "-force_flushlog"]

# OGSR читает настройки из user_ogsr.ltx; ключ -ltx возвращает общее для всех хостов имя user.ltx
OGSR_ARGS = ["-ltx", "user.ltx"]

# funnystalker: журнал — сразу на диск, пути — без сжатия DLSS (снимок в размере кадра)
FUNNY_ARGS = ["-force_flushlog"]

SOC_USER_LTX = """\
rs_fullscreen off
rs_v_sync off
rs_stats off
renderer renderer_{renderer}
snd_volume_eff 0
snd_volume_music 0
"""

DEV_USER_LTX = """\
rs_fullscreen off
rs_stats off
rs_renormalize on
rs_anisotropic on
vid_mode 640x480
snd_volume_eff 0
snd_volume_music 0
"""

# Команды консоли после старта: команды рендера регистрируются при создании устройства — из user.ltx их не задать.
# r2_mt off: в сборке VS2022+ вызов CDetailManager::MT_CALC (__stdcall) через FastDelegate из второго потока
# падает (неверный this) — тот же расчёт травы и HOM идут в основном потоке (штатная ветка R2, r2_R_render.cpp).
# (r2_mt есть только в DEBUG-сборке рендера; MT-вызовы деталей/HOM чиним патчем 0002)
SOC_START_CONSOLE = {"r2": [], "r2a": [], "r1": []}


def _free_port(start):
    """Первый свободный порт от start: не подключиться по ошибке к хосту, оставшемуся от прошлого запуска."""
    import socket
    for port in range(start, start + 200):
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", port))
            return port
        except OSError:
            continue
        finally:
            s.close()
    raise client.XrbError("no free port from %d", start)


def host_command(cfg, port):
    """(аргументы, рабочий каталог, appdata) запуска хоста; проверяет файлы. Без запуска — для тестов.

    ТЧ: без игры (runtime/soc-1.0 из build.ps1: свой fsgame.ltx и gamedata) или с игрой (её fsgame.ltx).
    ЧН: только runtime/cs-1.5 (fsgame.ltx из build.ps1 указывает на архивы установленной игры).
    ЗП: только runtime/cop-1.6 (gamedata из build.ps1: ресурсы игры + оригинальные шейдеры 1.6.02).
    OpenXRay: только runtime/openxray (данные ЗП ссылками, шейдеры и конфиги OpenXRay).
    IX-Ray: только runtime/ixray-1.6 (gamedata ЗП ссылками, поверх — gamedata дерева IX-Ray).
    OGSR: только runtime/ogsr-soc и runtime/ogsr-cop (gamedata игры ссылками, поверх — Game/Resources_* дерева).
    X-Ray Monolith: только runtime/monolith (bin\\AnomalyDX11.exe; архивы Anomaly 1.5.3 ссылкой, своя gamedata).
    Lost Alpha (и DC): только runtime/lost-alpha[-dc] (bin\\XR_3DA.exe; архивы игры ссылками из build.ps1).
    OLR: только runtime/olr-3.0 (bin\\XR_3DA.exe; ресурсы игры OLR ссылками, gamedata дерева OLR поверх).
    funnystalker: только runtime/funnystalker (bin\\xrBridge.exe — движок без игры; данные ЗП ссылками, шейдеры дерева).
    Билды разработки (DEV_BUILDS): runtime/<профиль>/bin (движок и мост) и game (ресурсы билда, рабочий каталог).
    X-Ray 2.0: runtime/xray-2.0/xr2-dsgn (раскладка прототипа: build\\x64\\xrb-xray2.exe, mounts, resources);
    текстуры сцены — в cfg.gamedata (xr2-dsgn\\xrb_gamedata), хост берёт их ключом -xrb_gamedata."""
    if cfg.profile not in RENDERERS:
        raise client.XrbError("profile %s is not supported yet", cfg.profile)
    if cfg.renderer not in RENDERERS[cfg.profile]:
        raise client.XrbError("renderer %s is not available in %s", cfg.renderer, cfg.profile)
    if not cfg.exe or not os.path.isfile(cfg.exe):
        raise client.XrbError("host executable not found: %s (run build.bat)", cfg.exe or "-")
    args = [cfg.exe, "-xrb_port", str(port), "-nosound", "-noprefetch"]
    game_root = cfg.game_root if cfg.profile == "soc-1.0" else ""
    if cfg.profile == "xray-2.0":
        # cwd — каталог exe: движок читает ../../mounts/resources.mount, ресурсы — ../../resources
        cwd = os.path.dirname(os.path.abspath(cfg.exe))
        root = os.path.dirname(os.path.dirname(cwd))
        if not os.path.isfile(os.path.join(root, "mounts", "resources.mount")):
            raise client.XrbError("%s not found: host not built by build.ps1?", os.path.join(root, "mounts", "resources.mount"))
        appdata = os.path.join(root, "appdata")
        if cfg.gamedata:
            args += ["-xrb_gamedata", cfg.gamedata]
    elif cfg.profile in DEV_BUILDS:
        # движок 2002 года ищет system.ltx, shaders.xr и data\\ в рабочем каталоге; -q — без окна журнала при старте
        cwd = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(cfg.exe))), "game")
        # с октября 2002 (no-1212) настройки лежат внутри gamedata, с декабря (1254) — внутри gamedata.xrp
        if not any(os.path.isfile(os.path.join(cwd, f)) for f in ("system.ltx", "gamedata\\system.ltx", "gamedata\\config\\system.ltx", "gamedata.xrp", "packed\\gamedata.xp0", "packed\\gamedata.db0")):
            raise client.XrbError("%s not found: host not built by build.ps1?", os.path.join(cwd, "system.ltx"))
        appdata = cwd                                       # user.ltx читается оттуда же
        args = [cfg.exe, "-q", "-xrb_port", str(port)]
        if cfg.profile == "build-1465":                     # иначе ищет ресурсы на сервере разработчиков (\\\\x-ray)
            args.append("-external")
    elif game_root:
        # игра ТЧ: её fsgame.ltx и ресурсы, свой $app_data_root$ (-overlaypath, путь без пробелов)
        cwd = game_root
        if not os.path.isfile(os.path.join(cwd, "fsgame.ltx")):
            raise client.XrbError("no fsgame.ltx in the game folder: %s", cwd)
        appdata = os.path.abspath(cfg.appdata)
        if " " in appdata:
            raise client.XrbError("the host appdata path must not contain spaces (-overlaypath): %s", appdata)
        args += ["-overlaypath", appdata.rstrip("\\/") + "\\"]
    else:
        # runtime\<профиль>\bin\xrEngine.exe (LA: XR_3DA.exe) -> runtime\<профиль>\fsgame.ltx, appdata\
        cwd = os.path.dirname(os.path.dirname(os.path.abspath(cfg.exe)))
        if not os.path.isfile(os.path.join(cwd, "fsgame.ltx")):
            raise client.XrbError("%s not found: host not built by build.ps1? Set the game folder", os.path.join(cwd, "fsgame.ltx"))
        appdata = os.path.join(cwd, "appdata")
    if cfg.profile in SOC_FAMILY:
        # ТЧ (и OLR) выбирает R2 ключом командной строки; ЧН — только консольной командой renderer из user.ltx
        if cfg.renderer == "r2":
            args.append("-r2")
        elif cfg.renderer == "r2a":
            args.append("-r2a")
    if cfg.profile == "openxray":
        args += OXR_ARGS
    if cfg.profile in ("ogsr-soc", "ogsr-cop"):
        args += OGSR_ARGS
    if cfg.profile == "funnystalker":
        args += FUNNY_ARGS
    if cfg.show_window:
        args.append("-xrb_show")
    if cfg.extra_args.strip():
        args += cfg.extra_args.split()
    return args, cwd, appdata


def user_ltx(cfg):
    if cfg.profile in DEV_BUILDS:
        # консоль 2002 года: рендер один; размер окна — из списка движка, кадр моста рисуется в свою текстуру
        return DEV_USER_LTX + "".join("%s %s\n" % (c, v) for c, v, _d in cfg.gfx if c and c != "renderer")
    text = SOC_USER_LTX.format(renderer=cfg.renderer)
    if cfg.profile in ("openxray", "ogsr-soc", "ogsr-cop", "funnystalker"):
        # окно скрыто: без фокуса OpenXRay и OGSR не рисуют кадр (CRenderDevice::OnWindowActivate, b_is_Active)
        text += "rs_always_active on\n"
    if cfg.profile == "monolith":
        # вместо rs_fullscreen у Monolith rs_screenmode; по умолчанию borderless — окно во весь экран
        text += "rs_screenmode windowed\n"
    for c, v, _d in cfg.gfx:          # настройки графики из панели рендера (как сохраняет меню игры)
        if c and c != "renderer":
            text += "%s %s\n" % (c, v)
    return text


def _launch_host(cfg):
    cfg.run_port = _free_port(cfg.port)
    args, cwd, appdata = host_command(cfg, cfg.run_port)
    os.makedirs(appdata, exist_ok=True)
    with open(os.path.join(appdata, "user.ltx"), "w", encoding="cp1251") as f:
        f.write(user_ltx(cfg))
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.Popen(args, cwd=cwd, creationflags=flags)


class Session:
    STOPPED, STARTING, LOADING, READY, ERROR = "stopped", "starting", "loading", "ready", "error"

    def __init__(self, cfg):
        self.cfg = cfg
        self.state = self.STOPPED
        self.message = ""
        self.msg = ("", ())
        self.info = {}                # ответ hello
        self.loaded_level = ""        # уровень, загруженный хостом
        self.process = None
        self.cli = None
        self._lock = threading.Lock()
        self._frame_lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = False
        self._thread = None
        # запрос вида (главный поток -> рабочий)
        self._want = None             # dict(w, h, cam, settle, gamma)
        self._want_rev = 0
        self._busy_until = 0.0        # после изменения ещё сколько-то кадров (адаптация яркости R2)
        # готовый кадр (рабочий -> главный)
        self._frame = None            # (w, h, memoryview, reply)
        self._frame_rev = 0
        self._consumed = True
        self.on_frame = None          # вызывается из рабочего потока, когда кадр готов
        self._still = False
        self._level_pending = None
        self._busy = PATH_BUSY if cfg.profile in PATH_TRACED else 1.5

    # --- управление

    def start(self):
        if self._thread:
            return
        self._stop = False
        self.state = self.STARTING
        self._set(self.STARTING, "starting host…")
        self._thread = threading.Thread(target=self._run, name="xrb-session", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop = True
        self._wake.set()
        cli = self.cli
        if cli is not None:
            try:
                if self.cfg.mode == "launch":
                    cli.request("quit", timeout=2.0)
            except Exception:
                pass
            cli.close()
        if self._thread:
            self._thread.join(3.0)
        self._thread = None
        if self.process is not None and self.process.poll() is None:
            try:
                self.process.wait(3.0)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.process = None
        self.cli = None
        self.state = self.STOPPED

    def alive(self):
        return self._thread is not None and self.state not in (self.STOPPED, self.ERROR)

    # --- главный поток

    def request_view(self, w, h, cam, settle=1, gamma=True, env=None):
        """Запросить кадр с камерой cam (dict pos/dir/up/fov/near/far в пространстве X-Ray)."""
        want = {"w": int(w), "h": int(h), "cam": cam, "settle": settle, "gamma": bool(gamma), "env": env}
        with self._lock:
            if want != self._want:
                self._want = want
                self._want_rev += 1
                self._busy_until = time.time() + self._busy
        self._wake.set()

    def invalidate(self):
        """Сцена изменилась (не камера): запросить новые кадры."""
        with self._lock:
            self._want_rev += 1
            self._busy_until = time.time() + self._busy
        self._wake.set()

    def poll_frame(self):
        """Новый кадр (w, h, memoryview float32 RGBA) или None. Вызвавший должен вызвать release_frame()."""
        with self._lock:
            if self._frame is None or self._consumed:
                return None
            return self._frame[:3]

    def last_frame(self):
        with self._lock:
            return self._frame[:3] if self._frame else None

    def release_frame(self):
        with self._lock:
            self._consumed = True
        self._wake.set()

    def call(self, cmd, **fields):
        """Синхронная команда из главного потока (кнопки UI)."""
        if not self.cli:
            raise client.XrbError("no connection to the host")
        return self.cli.request(cmd, **fields)

    # --- рабочий поток

    def _set(self, state, fmt="", *args):
        """message — английский текст (журнал); msg — (msgid, args) для перевода в интерфейсе (i18n.session_text)."""
        self.msg = (str(fmt), args)
        self.state = state
        self.message = (fmt % args) if args else str(fmt)

    def _run(self):
        try:
            if self.cfg.mode == "launch":
                self.process = _launch_host(self.cfg)
            self._set(self.STARTING, "connecting…")
            self.cli = client.connect(self.cfg.run_port or self.cfg.port, wait=120.0, process=self.process)
            self.info = self.cli.hello()
            self._start_console(SOC_START_CONSOLE.get(self.cfg.renderer, []))
            if self.cfg.level and self.info.get("level") != self.cfg.level:
                self._load_level(self.cfg.level)
            else:
                self.loaded_level = self.info.get("level", "")
            self.info = self.cli.hello()
            self._set(self.READY, "")
            self._loop()
        except Exception as e:      # noqa: BLE001 — показываем любую ошибку в UI
            if not self._stop:
                if isinstance(e, client.XrbError):
                    self._set(self.ERROR, e.fmt, *e.fargs)
                else:
                    self._set(self.ERROR, "%s", str(e))
                try:
                    log("хост: ошибка: %s" % e)
                except Exception:   # noqa: BLE001
                    pass

    def _start_console(self, lines):
        """Команды рендера появляются в консоли только после создания рендера (позже hello):
        повторяем, пока хост не ответит known=true."""
        for line in lines:
            t_end = time.time() + 60
            while True:
                r = self.cli.request("console", line=line)
                if r.get("known", True):
                    log("консоль: %s -> %s" % (line, r.get("status", "?")))
                    break
                if time.time() > t_end:
                    raise client.XrbError("the engine does not know the command '%s'", line)
                if self.process is not None and self.process.poll() is not None:
                    raise client.XrbError("the host exited (code %s), see the log in appdata", self.process.returncode)
                time.sleep(0.25)

    def _load_level(self, level):
        self._set(self.LOADING, "loading level %s…", level)
        self.cli.request("stage", level=level)
        t_end = time.time() + 300
        while not self._stop:
            st = self.cli.request("status")
            if st.get("level_ready") and st.get("level") == level:
                break
            if time.time() > t_end:
                raise client.XrbError("the level did not load within 5 minutes")
            if self.process is not None and self.process.poll() is not None:
                raise client.XrbError("the host exited (code %s), see the log in appdata", self.process.returncode)
            time.sleep(0.5)
        with self._lock:
            self._busy_until = time.time() + self._busy
        self.loaded_level = level
        self._set(self.READY, "")

    def set_level(self, level):
        """Сменить уровень без перезапуска хоста."""
        self.cfg.level = level
        self._set(self.LOADING, "loading level %s…", level)
        with self._lock:
            self._level_pending = level
        self._wake.set()

    def _loop(self):
        sent_rev, sent_env = -1, None
        while not self._stop:
            self._wake.wait(0.1)
            self._wake.clear()
            if self.process is not None and self.process.poll() is not None:
                raise client.XrbError("the host exited (code %s)", self.process.returncode)
            with self._lock:
                want, rev, busy = self._want, self._want_rev, time.time() < self._busy_until
                consumed = self._consumed
                level, self._level_pending = self._level_pending, None
            if level:
                self._load_level(level)
                sent_env = None
                continue
            if want is None or not consumed or self._still:
                continue
            if rev == sent_rev and not busy:
                continue
            with self._frame_lock:                   # кадр вьюпорта и кадр F12 не перебивают друг друга
                if self._still:
                    continue
                if want["env"] is not None and want["env"] != sent_env:
                    self.cli.request("env", **want["env"])
                    sent_env = want["env"]
                self.cli.send("camera", **want["cam"])
                w, h, mv, reply = self.cli.frame(want["w"], want["h"], settle=want["settle"], gamma=want["gamma"])
            with self._lock:
                self._frame = (w, h, mv, reply)
                self._frame_rev += 1
                self._consumed = False
            sent_rev = rev
            cb = self.on_frame
            if cb:
                cb()

    # --- статика подставки (hemi как у xrLC): перезагрузка уровня и запекание без кадров вьюпорта

    def exclusive(self):
        """with sess.exclusive(): — вьюпорт не просит кадры (уровень перезагружается, хост запекает)."""
        sess = self

        class _Excl:
            def __enter__(self):
                sess._still = True
                sess._frame_lock.acquire()

            def __exit__(self, *a):
                sess._frame_lock.release()
                sess._still = False
                with sess._lock:
                    sess._busy_until = time.time() + sess._busy
                sess._wake.set()
        return _Excl()

    def restage(self, level, timeout=300.0, cancel=None):
        """Перезагрузить уровень level (файлы переписаны: rescan) и дождаться загрузки. Внутри exclusive()."""
        loads = int(self.cli.request("status").get("loads", 0))
        self.cli.request("stage", level=level, rescan=1)
        t_end = time.time() + timeout
        while True:
            st = self.cli.request("status")
            if st.get("level_ready") and st.get("level") == level and int(st.get("loads", 0)) > loads:
                break
            if time.time() > t_end:
                raise client.XrbError("the level did not load within 5 minutes")
            if self.process is not None and self.process.poll() is not None:
                raise client.XrbError("the host exited (code %s), see the log in appdata", self.process.returncode)
            if cancel is not None and cancel():
                raise client.XrbError("cancelled")
            time.sleep(0.2)
        self.loaded_level = level

    # --- кадр для F12 (синхронно, в потоке рендера Blender)

    def render_still(self, w, h, cam, settle=30, gamma=True, env=None, paths=0):
        """Кадр для F12 через то же соединение (хост обслуживает одного клиента). Возвращает (w, h, bytes)."""
        if not self.cli or self.state != self.READY:
            raise client.XrbError("host not ready: %s", self.message or self.state)
        self._still = True
        try:
            with self._frame_lock:
                return self._render_still(w, h, cam, settle, gamma, env, paths)
        finally:
            self._still = False
            with self._lock:
                self._busy_until = time.time() + self._busy     # вьюпорт: вернуть свою камеру и размер
            self._wake.set()

    def _render_still(self, w, h, cam, settle, gamma, env, paths):
        if True:
            if env:
                self.cli.request("env", **env)
            self.cli.send("camera", **cam)
            fw, fh, mv, _ = self.cli.frame(w, h, settle=settle, gamma=gamma, timeout=3600.0 if paths else 300.0, paths=paths)
            data = bytes(mv)
            del mv
            return fw, fh, data
