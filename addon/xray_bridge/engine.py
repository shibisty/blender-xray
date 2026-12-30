"""RenderEngine «X-Ray»: вьюпорт и F12 рисует настоящий движок через хост (session.py)."""
import math
import tempfile
import time

import blf
import bpy
import gpu
import mathutils
import numpy as np
from gpu_extras.presets import draw_texture_2d

import os

from . import client, coords, gfx, i18n, lightmaps, prefs, props, scene_sync, world_sync, xray_formats
from . import session as session_mod
from .session import HostConfig, Session

ENGINE_ID = "XRAY_BRIDGE"
STAGE_LEVEL = "xrb_scene"            # пустой уровень-подставка для сцены Blender (пишет аддон)

_session = None
_texture = None          # (rev, GPUTexture)
_tex_rev = 0
_new_frame = False
_sync = None             # SceneSync текущей сессии
_sync_dirty = True


# --- сессия ------------------------------------------------------------------------------------

def build_config(context):
    return build_config_for(context.scene, prefs.get(context))


def build_config_for(scene, p):
    s = scene.xrb
    cfg = HostConfig()
    cfg.profile = s.profile
    cfg.mode = p.mode
    cfg.exe = p.exe_for(s.profile)
    cfg.game_root = bpy.path.abspath(p.soc_game_root) if s.profile == "soc-1.0" else ""
    cfg.appdata = p.appdata() if s.profile == "soc-1.0" else ""
    cfg.port = p.port
    cfg.renderer = s.renderer
    cfg.level = STAGE_LEVEL if s.stage == "SCENE" else s.level
    cfg.ground = scene_sync.scene_ground(scene) if s.stage == "SCENE" else 0.0
    cfg.show_window = p.show_window
    cfg.extra_args = p.extra_args
    cfg.gamedata = gamedata_dir(p, s.profile)
    cfg.gfx = s.gfx_lines()
    return cfg


ADDON_VERSION = "0.10.0"
_log_path = None


def log(msg):
    """Журнал аддона: runtime\\soc-1.0\\appdata\\xrb_addon.log (и консоль Blender)."""
    line = "%s %s" % (time.strftime("%H:%M:%S"), msg)
    print("X-Ray:", line)
    if _log_path:
        try:
            with open(_log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass


session_mod.log = log          # сессия пишет в тот же журнал


def gamedata_dir(p, profile="soc-1.0"):
    """gamedata хоста: каталог игры ТЧ (если указан) или runtime\\<профиль>\\gamedata рядом с bin\\xrEngine.exe."""
    if profile == "soc-1.0" and p.soc_game_root:
        return os.path.join(bpy.path.abspath(p.soc_game_root), "gamedata")
    exe = p.exe_for(profile)
    if profile == "xray-2.0":
        # xr2-dsgn\build\x64\xrb-xray2.exe -> xr2-dsgn\xrb_gamedata (только текстуры сцены)
        return os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(exe))), "xrb_gamedata") if exe else ""
    if profile in session_mod.DEV_BUILDS:                   # bin\\XR_3DA.exe -> game\\data (ресурсы билда)
        if not exe:
            return ""
        game = os.path.join(os.path.dirname(os.path.dirname(exe)), "game")
        new = os.path.join(game, "gamedata")                     # с октября 2002 (no-1212); раньше — data
        return new if os.path.isdir(new) else os.path.join(game, "data")
    return os.path.join(os.path.dirname(os.path.dirname(exe)), "gamedata") if exe else ""


def _frame_ready():
    # рабочий поток: только флаг, перерисовку просит таймер в главном потоке
    global _new_frame
    _new_frame = True


def session(context, start=True):
    return session_for(build_config(context), start)


def session_for(cfg, start=True):
    """Сессия под настройки cfg; при смене движка/рендера — перезапуск хоста."""
    global _session, _sync, _sync_dirty, _log_path
    if cfg.gamedata:
        _log_path = os.path.join(os.path.dirname(cfg.gamedata), "appdata", "xrb_addon.log")
    if _session is not None and _session.cfg.key() != cfg.key():
        log("перезапуск хоста: %r -> %r" % (_session.cfg.key(), cfg.key()))
        stop_session()
    if _session is None and start:
        gd = cfg.gamedata
        if cfg.level == STAGE_LEVEL and cfg.profile not in session_mod.NO_STAGE_FILES:
            if not gd or not os.path.isdir(gd):
                raise client.XrbError("host gamedata not found: %s", gd)
            # уровень пишется до запуска: движок читает список файлов один раз при старте
            xray_formats.write_stage(os.path.join(gd, "levels", STAGE_LEVEL), cfg.ground)
            log("подставка %s записана (земля %.2f)" % (os.path.join(gd, "levels", STAGE_LEVEL), cfg.ground))
        log("аддон %s: запуск хоста %s, рендер %s, уровень %r, gamedata %s" % (
            ADDON_VERSION, cfg.exe, cfg.renderer, cfg.level, gd))
        sync_cls = world_sync.WorldSync if cfg.profile in session_mod.PATH_TRACED else scene_sync.SceneSync
        _sync = sync_cls(gd, rigid=cfg.profile not in session_mod.PLAIN_OGF)
        _sync_dirty = True
        _session = Session(cfg)
        _session.on_frame = _frame_ready
        _session.start()
    elif _session is not None and cfg.level and cfg.level != _session.cfg.level:
        _session.set_level(cfg.level)
        _sync_dirty = True
    return _session


def current_session():
    return _session


# --- настройки графики игры (gfx.py) ----------------------------------------------------------------

_gfx_loaded = set()      # (профиль, exe): список уже получен у хоста в этой сессии Blender
_gfx_cache_tried = set() # профили, для которых уже читали xrb_gfx.json


def _host_appdata(cfg):
    return os.path.join(os.path.dirname(cfg.gamedata), "appdata") if cfg.gamedata else ""


def gfx_cached(scene):
    """Список настроек из кэша прошлого запуска (хост ещё не запущен)."""
    s = scene.xrb
    if s.gfx_items() or s.profile in _gfx_cache_tried:
        return
    _gfx_cache_tried.add(s.profile)
    cfg = build_config_for(scene, prefs.get(bpy.context))
    items = gfx.load_cache(_host_appdata(cfg))
    if items:
        props.fill_gfx(s, s.profile, items)


def gfx_refresh(scene, force=False):
    """Запросить у готового хоста пункты меню графики, значения и пределы (раз за сессию на версию)."""
    sess = _session
    if sess is None or sess.state != Session.READY or not sess.cli:
        return False
    key = (sess.cfg.profile, sess.cfg.exe)
    if key in _gfx_loaded and not force:
        return False
    _gfx_loaded.add(key)
    try:
        items = gfx.load(sess.cli, bpy.app.translations.locale, sess.cfg.profile)
        if sess.cfg.profile in gfx.BUILTIN:
            for it in items:
                it["label"] = bpy.app.translations.pgettext_iface(it["label"])
    except Exception as e:     # noqa: BLE001
        log("настройки графики: %s" % e)
        return False
    if not items:
        log("настройки графики: хост не отдал ui\\ui_mm_opt.xml")
        return False
    gfx.save_cache(_host_appdata(sess.cfg), items)
    s = scene.xrb
    if s.profile == sess.cfg.profile:
        known = {it.entry for it in s.gfx_items()}
        props.fill_gfx(s, s.profile, items)
        # значения, заданные до запуска (кэш), применить к хосту
        if known:
            for it in s.gfx_items():
                if it.depend != "restart":
                    _gfx_send(sess, it, reset=False)
    log("настройки графики: %d пунктов меню игры" % len(items))
    return True


def _gfx_send(sess, it, reset=True):
    sess.cli.send("console", line="%s %s" % (it.entry, it.value()))
    if reset and it.depend == "vid":
        sess.cli.send("reset")


def gfx_apply(context, it):
    """Пользователь поменял настройку: сразу в консоль хоста; vid — пересоздать устройство; restart — перезапуск."""
    if it.profile != context.scene.xrb.profile:
        return
    if it.depend == "restart":
        on_settings_changed(context)            # ключ сессии включает такие значения -> перезапуск с новым user.ltx
        return
    sess = _session
    if sess is not None and sess.state == Session.READY and sess.cli:
        try:
            _gfx_send(sess, it)
            sess.invalidate()
        except Exception as e:     # noqa: BLE001
            log("настройка %s: %s" % (it.entry, e))
    _tag_redraw()


def on_light_units(context):
    """Сменились единицы света: переслать лампы и солнце."""
    global _sync_dirty
    _sync_dirty = True
    _tag_redraw()


_dirty_full = True      # перепроверить геометрию всех объектов
_dirty_geom = set()     # имена объектов, у которых поменялась геометрия
_dirty_other = True     # поменялось что-то кроме ламп (матрицы объектов, видимость, состав сцены)


def mark_updates(depsgraph):
    """Что поменялось по depsgraph.updates: перемещение — только матрицы, правка меша — только этот объект."""
    global _dirty_full, _sync_dirty, _dirty_other
    _sync_dirty = True
    for u in depsgraph.updates:
        idt = u.id
        if isinstance(idt, bpy.types.Light):
            continue                                             # параметры лампы — быстрый проход
        if isinstance(idt, bpy.types.Object):
            if idt.type == "LIGHT":
                continue
            _dirty_other = True
            if u.is_updated_geometry:
                _dirty_geom.add(idt.name)
            continue
        if isinstance(idt, (bpy.types.Scene, bpy.types.ViewLayer)):
            continue                     # приходит почти с любым изменением; видимость объектов проверит sync_scene
        if isinstance(idt, bpy.types.NodeTree) and not _is_material_tree(idt):
            continue                     # узлы лампы/мира: Blender 4+ шлёт их с каждой правкой лампы — не сцена
        _dirty_other = True                                      # коллекции, меши, материалы — полный (без мешей) проход
        if isinstance(idt, bpy.types.Mesh):
            orig = idt.original
            _dirty_geom.update(o.name for o in depsgraph.objects if o.type == "MESH" and o.data.original == orig)
        elif isinstance(idt, bpy.types.NodeTree):
            _dirty_full = True                                   # узлы материала: перепроверить всё
        elif isinstance(idt, (bpy.types.Material, bpy.types.Image)):
            _dirty_full = True                                   # материалы: перепроверить всё


def _is_material_tree(tree):
    """Узлы материала или группа узлов (её могут использовать материалы); встроенные узлы ламп и миров — нет."""
    orig = getattr(tree, "original", tree)
    for L in bpy.data.lights:
        if getattr(L, "node_tree", None) == orig:
            return False
    for w in bpy.data.worlds:
        if getattr(w, "node_tree", None) == orig:
            return False
    return True


def sync_scene(depsgraph, force=False):
    """Отправить сцену хосту (меши, лампы). Только когда хост готов. force — полная перепроверка (F12)."""
    global _sync_dirty, _dirty_full, _dirty_other
    sess = _session
    if sess is None or sess.state != Session.READY or _sync is None or not sess.cli:
        return False
    if not (force or _sync_dirty):
        return False
    xs = getattr(getattr(depsgraph, "scene", None) or bpy.context.scene, "xrb", None)
    if xs is not None:
        _sync.sun_unit, _sync.lamp_unit = xs.sun_unit, xs.lamp_unit
    static = bool(xs is not None and static_wanted(xs.id_data))
    if not static and _static_digest is not None:
        unbake_static(sess)                                     # выключили hemi: пустая подставка, меши — моделями
        force = True
    # до первого запекания (F12 или кнопка) меши остаются моделями, чтобы вьюпорт не был пустым
    if _sync.static != (static and _static_digest is not None):
        _sync.static = static and _static_digest is not None
        force = True
    dirty = None if (force or _dirty_full or not _sync.objects) else set(_dirty_geom)
    n_obj = sum(1 for o in depsgraph.objects if o.type != "LIGHT")     # скрыли/показали объект — полный проход
    if dirty is not None and not dirty and not _dirty_other and n_obj == _sync.n_obj:
        _sync.sync_lights(sess.cli, depsgraph)                  # двигали/меняли только лампы
    else:
        _sync.sync(sess.cli, depsgraph, dirty=dirty)
        _sync.n_obj = n_obj
    _sync_dirty = False
    _dirty_full = False
    _dirty_other = False
    _dirty_geom.clear()
    return True


# --- статика подставки с запечённым hemi (как xrLC) -------------------------------------------------

_baked = None            # (digest, результат xrb_lc, имя карт), пока не дошёл до хоста: перезапуск хоста не запекает заново
_static_digest = None    # что сейчас запечено на хосте (геометрия + параметры + солнце)


def host_lost(e):
    """Ошибка означает, что процесс хоста закрылся (а не отказ в команде и не отмена)."""
    return isinstance(e, ConnectionError) or (isinstance(e, client.XrbError) and
                                              str(e).startswith(("host closed", "the host exited")))


def lightmaps_wanted(scene):
    """Билды 2002 года: свет и тени запекает xrb_lc (карты освещения и цвет вершин), как компилятор уровней xrLC."""
    s = scene.xrb
    return s.stage == "SCENE" and s.lc_bake and s.profile in session_mod.DEV_BUILDS


class _NoHost:
    """Вместо хоста, пока сцена только собирается: отправлять ещё рано, да и сам он может не дожить до конца запекания."""
    def send(self, *_, **__):
        pass


def host_dead(sess):
    return not sess.alive() or (sess.process is not None and sess.process.poll() is not None)


def bake_lightmaps(depsgraph, sess, progress=None, cancel=None, revive=None):
    """Сцена -> xrb_lc -> модели с запечённым светом на хосте. Повторно — только если изменились сцена, свет или
    параметры. Возвращает True, если запекали.
    revive — вернуть живую сессию перед отправкой; тогда запечённое остаётся в _baked до конца F12 (forget_baked)."""
    global _static_digest, _baked
    s = depsgraph.scene.xrb
    t0 = time.perf_counter()
    exe = lightmaps.tool_path(sess.cfg.exe)
    if not os.path.isfile(exe):
        raise client.XrbError("xrb_lc.exe not found: rebuild the host with build.ps1")
    if progress:
        progress(i18n.tr("X-Ray: static geometry…"))
    with _sync.lock:
        parts = _sync.static_parts(depsgraph)
        sent = dict(_sync.lights), _sync.sun
    _sync.sun_unit, _sync.lamp_unit = s.sun_unit, s.lamp_unit
    _sync.sync_lights(_NoHost(), depsgraph)
    tex_dir = os.path.join(_sync.gamedata, "textures")
    pieces, digest = lightmaps.pack_scene(
        parts, lightmaps.light_records(_sync.sun if isinstance(_sync.sun, dict) else None, _sync.lights.values()),
        lambda n: os.path.join(tex_dir, n + ".dds"),
        density=s.lc_density, samples=int(s.lc_samples), ambient=tuple(s.lc_ambient), sky=int(s.lc_sky))
    with _sync.lock:
        _sync.lights, _sync.sun = sent                          # хост этих ламп ещё не видел
    if digest == _static_digest and not host_dead(sess):
        return False
    t1 = time.perf_counter()
    if _baked is None or _baked[0] != digest:
        _baked = None
        with tempfile.TemporaryDirectory(prefix="xrb_lc_") as work:
            _baked = (digest, *lightmaps.compile_scene(
                exe, pieces, work, os.path.join(tex_dir, "xrb"), digest,
                progress=progress and (lambda f: progress(i18n.tr("X-Ray: baking light, %d%%…", int(f * 100)))),
                cancel=cancel, log=log))
    data, prefix = _baked[1:]
    t2 = time.perf_counter()
    if progress:
        progress(i18n.tr("X-Ray: loading static geometry…"))
    if revive:
        sess = revive()
    _sync.sun_unit, _sync.lamp_unit = s.sun_unit, s.lamp_unit   # у нового хоста — новый _sync
    _sync.sync_lights(sess.cli, depsgraph)
    with _sync.lock:
        n = _sync.put_baked(sess.cli, lightmaps.baked_models(data, parts, prefix))
    _static_digest = digest
    if not revive:
        _baked = None
    log("запечённый свет: %d моделей, %.1f МБ; сбор сцены %.1f с, xrb_lc %.1f с, хост %.1f с" % (
        n, len(data) / 1048576.0, t1 - t0, t2 - t1, time.perf_counter() - t2))
    return True


def forget_baked():
    global _baked
    _baked = None


def static_wanted(scene):
    s = scene.xrb
    if s.profile in session_mod.DEV_BUILDS:
        return lightmaps_wanted(scene)
    return (s.stage == "SCENE" and s.hemi_bake and s.profile not in session_mod.PATH_TRACED
            and s.profile not in session_mod.NO_STAGE_FILES)


def bake_static(depsgraph, sess, progress=None, cancel=None):
    """Меши сцены -> статика подставки (level, level.geom, level.cform); хост перезагружает уровень, запекает
    hemi и солнце в вершины (bake.hemi) и перезагружает его ещё раз уже с ними. Повторно — только если
    изменились геометрия, параметры или направление солнца. Возвращает True, если запекали."""
    global _static_digest
    scene = depsgraph.scene
    s = scene.xrb
    t0 = time.perf_counter()
    if progress:
        progress(i18n.tr("X-Ray: static geometry…"))
    with _sync.lock:
        parts = _sync.static_parts(depsgraph)
    st = xray_formats.StaticLevel(parts, edge=float(s.hemi_edge))
    sun = None
    for ob in depsgraph.objects:
        if ob.type == "LIGHT" and ob.data.type == "SUN":
            sun = [round(x, 4) for x in coords.vec((ob.matrix_world.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized())]
            break
    ground = scene_sync.scene_ground(scene)
    extra = repr((s.hemi_quality, s.hemi_samples, s.hemi_refine, sun, s.weather, s.time, round(ground, 3),
                  sess.cfg.key())).encode()
    digest = st.digest(extra)
    if digest == _static_digest:
        return False
    if "loads" not in sess.cli.request("status"):
        raise client.XrbError("the host is older than the add-on (no bake.hemi): rebuild the hosts with build.ps1")
    t1 = time.perf_counter()
    gd = sess.cfg.gamedata
    xray_formats.write_stage(os.path.join(gd, "levels", STAGE_LEVEL), ground, static=st)
    log("статика: %d визуалов, %d вершин, %d треугольников, %.1f МБ; сборка %.1f с" % (
        len(st.visuals), st.vcount, st.icount // 3, len(st.vb) / 1048576.0, t1 - t0))
    with sess.exclusive():
        if progress:
            progress(i18n.tr("X-Ray: loading static geometry…"))
        sess.restage(STAGE_LEVEL, cancel=cancel)
        _sync.forget_host()
        _sync.sync_lights(sess.cli, depsgraph)              # солнце сцены — до запекания (видимость солнца)
        sess.cli.request("status")                          # дождаться, пока хост разберёт очередь
        if progress:
            progress(i18n.tr("X-Ray: baking hemi (%d vertices)…", st.vcount))
        r = sess.cli.request("bake.hemi", timeout=1800.0, quality=int(s.hemi_quality), samples=int(s.hemi_samples),
                             sun=1)
        log("bake.hemi: %s вершин, %.1f с" % (r.get("vertices"), float(r.get("seconds", 0.0))))
        # уточнение: где hemi/солнце резко меняются вдоль треугольника (край тени) — делим и допекаем только новое.
        # CForm не меняется, поэтому уровень между проходами не перезагружаем: хост печёт файл на диске
        lvl = os.path.join(gd, "levels", STAGE_LEVEL)
        for n in range(int(s.hemi_refine)):
            if cancel is not None and cancel():
                raise client.XrbError("cancelled")
            st.read_baked(os.path.join(lvl, "level.geom"))
            done, first = st.refine()
            if not done:
                break
            xray_formats.write_stage(lvl, ground, static=st, geom_only=True)
            if progress:
                progress(i18n.tr("X-Ray: refining shadow edges, pass %d (%d triangles)…", n + 1, done))
            r = sess.cli.request("bake.hemi", timeout=1800.0, quality=int(s.hemi_quality),
                                 samples=int(s.hemi_samples), sun=1, **{"from": first})
            log("уточнение %d: поделено %d треугольников, всего вершин %d; bake.hemi %s вершин, %.1f с" % (
                n + 1, done, st.vcount, r.get("vertices"), float(r.get("seconds", 0.0))))
        if progress:
            progress(i18n.tr("X-Ray: loading static geometry…"))
        sess.restage(STAGE_LEVEL, cancel=cancel)
        _sync.forget_host()
    _static_digest = digest
    log("статика с hemi готова за %.1f с" % (time.perf_counter() - t0))
    return True


def unbake_static(sess):
    """Вернуть пустую подставку (меши снова отправятся моделями)."""
    global _static_digest
    _static_digest = None
    if sess.cfg.profile in session_mod.DEV_BUILDS:
        _sync.static = False
        _sync.drop_baked(sess.cli)
        log("запечённый свет убран: меши — моделями")
        return
    xray_formats.write_stage(os.path.join(sess.cfg.gamedata, "levels", STAGE_LEVEL), sess.cfg.ground)
    with sess.exclusive():
        sess.restage(STAGE_LEVEL)
        _sync.forget_host()
    _sync.static = False
    log("статика убрана: пустая подставка")


def stop_session():
    global _session, _texture, _static_digest
    _static_digest = None
    if _session is not None:
        _session.stop()
    _session = None
    _texture = None


def on_settings_changed(context):
    if _session is not None:
        session(context, start=False)
    _tag_redraw()


def on_hemi_changed(context):
    """Включили/выключили запечённый hemi: следующий проход вьюпорта переключит меши (модели <-> статика)."""
    global _sync_dirty
    _sync_dirty = True
    _tag_redraw()


def bake_now(context):
    """Кнопка «Запечь сейчас» (главный поток): статика + hemi без F12. False — хост не готов."""
    global _sync_dirty
    sess = _session
    if sess is None or sess.state != Session.READY or _sync is None or not static_wanted(context.scene):
        return False
    dg = context.evaluated_depsgraph_get()
    (bake_lightmaps if lightmaps_wanted(context.scene) else bake_static)(dg, sess)
    _sync_dirty = True
    sync_scene(dg, force=True)
    _tag_redraw()
    return True


def static_state():
    """Для панели: запечено ли что-то сейчас."""
    return _static_digest is not None


def _tag_redraw():
    wm = bpy.context.window_manager
    if not wm:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()
            elif area.type == "PROPERTIES":
                area.tag_redraw()


def _timer():
    global _new_frame
    s = _session
    try:
        sc = bpy.context.scene
        if sc is not None and sc.render.engine == ENGINE_ID and not sc.xrb.gfx_items():
            gfx_cached(sc)                      # панель: список из кэша прошлого запуска (в draw писать нельзя)
    except Exception:     # noqa: BLE001
        pass
    if s is not None and s.state == Session.READY and (s.cfg.profile, s.cfg.exe) not in _gfx_loaded:
        try:
            gfx_refresh(bpy.context.scene)
        except Exception as e:     # noqa: BLE001
            log("настройки графики: %s" % e)
    if s is not None and (_new_frame or s.state != Session.READY):
        _new_frame = False
        _tag_redraw()
    return 1.0 / 30.0 if s is not None else 0.25


# --- движок ------------------------------------------------------------------------------------

class XRB_RenderEngine(bpy.types.RenderEngine):
    bl_idname = ENGINE_ID
    bl_label = "X-Ray (museum)"
    bl_use_preview = False
    bl_use_postprocess = False
    bl_use_eevee_viewport = False

    # F12: кадр движка камерой сцены
    def _ready_session(self, scene, p):
        """Запустить хост и дождаться уровня. None — отмена или ошибка (уже показана)."""
        s = scene.xrb
        try:
            sess = session_for(build_config_for(scene, p))
        except Exception as e:    # noqa: BLE001
            self.report({"ERROR"}, i18n.tr("X-Ray: %s", i18n.err(e)))
            return None
        want = build_config_for(scene, p).level
        log("F12: сцена %r, уровень %r, состояние %s, загружен %r" % (s.stage, want, sess.state, sess.loaded_level))
        while not (sess.state == Session.READY and (not want or sess.loaded_level == want)) and \
                sess.state not in (Session.ERROR, Session.STOPPED):
            if self.test_break():
                return None
            self.update_stats("", i18n.tr("X-Ray: %s", i18n.session_text(sess)))
            time.sleep(0.2)
        if sess.state != Session.READY:
            log("F12: хост не готов: %s %s" % (sess.state, sess.message))
            self.report({"ERROR"}, i18n.tr("X-Ray: %s", i18n.session_text(sess) if sess.message else i18n.tr("the host failed to start")))
            return None
        return sess

    def _live_session(self, scene, p):
        """Живая сессия перед отправкой сцены: хост, закрывшийся за время запекания, запускается заново."""
        if not host_dead(_session):
            return _session
        log("F12: хост закрылся, пока запекался свет, запускаю ещё раз")
        stop_session()
        sess = self._ready_session(scene, p)
        if sess is None:
            raise client.XrbError("the host failed to start")
        return sess

    def _render_frame(self, depsgraph, scene, p, w, h, cam):
        """Сцена -> хост -> кадр (w, h, данные). None — отмена или ошибка (уже показана).
        Windows может отнять у DirectX 8 устройство в любой момент (почти всегда — если рендеров несколько); движок
        2002 года этого не переживает. Поэтому билдам разработки даётся несколько попыток, свет заново не запекается."""
        s = scene.xrb
        tries = 4 if s.profile in session_mod.DEV_BUILDS else 1
        paths = s.path_samples if s.profile in session_mod.PATH_TRACED else 0
        for attempt in range(1, tries + 1):
            sess = self._ready_session(scene, p)
            if sess is None:
                return None
            self.update_stats("", i18n.tr("X-Ray: scene…"))
            sent = False
            try:
                if static_wanted(scene):
                    show = {"progress": lambda t: self.update_stats("", t), "cancel": self.test_break}
                    if lightmaps_wanted(scene):
                        bake_lightmaps(depsgraph, sess, revive=lambda: self._live_session(scene, p), **show)
                        sess = _session
                    else:
                        bake_static(depsgraph, sess, **show)
                sync_scene(depsgraph, force=True)
                sent = True
                log("F12: сцена отправлена, объектов %d" % len(_sync.objects if _sync else {}))
                if paths:
                    self.update_stats("", i18n.tr("X-Ray: path tracing %dx%d, %d paths per pixel…", w, h, paths))
                else:
                    self.update_stats("", i18n.tr("X-Ray: rendering %dx%d, %d frames…", w, h, s.settle_final))
                return sess.render_still(w, h, cam, settle=s.settle_final, gamma=s.gamma, env=s.env(), paths=paths)
            except Exception as e:    # noqa: BLE001
                import traceback
                log("F12: ошибка %s: %r\n%s" % ("кадра" if sent else "отправки сцены", e, traceback.format_exc()))
                if attempt < tries and not self.test_break() and (host_lost(e) or _session is None or host_dead(_session)):
                    log("F12: хост закрылся, запускаю ещё раз")
                    stop_session()
                    continue
                self.report({"ERROR"}, i18n.tr("X-Ray: %s", i18n.err(e)) if sent else
                            i18n.tr("X-Ray: sending the scene: %s", i18n.err(e)))
                return None
        return None

    def render(self, depsgraph):
        scene = depsgraph.scene
        s = scene.xrb
        r = scene.render
        w = int(r.resolution_x * r.resolution_percentage / 100)
        h = int(r.resolution_y * r.resolution_percentage / 100)
        cam_ob = scene.camera
        if cam_ob is None:
            self.report({"ERROR"}, i18n.tr("The scene has no camera"))
            return
        if s.stage == "LEVEL" and not s.level:
            self.report({"ERROR"}, i18n.tr("X-Ray: no level selected (Render > X-Ray > Level)"))
            return
        # хост запускается сам (если ещё не запущен вьюпортом) и грузит уровень; ждём с отменой по Esc
        try:
            p = bpy.context.preferences.addons[prefs.ADDON_ID].preferences
        except (AttributeError, KeyError):
            self.report({"ERROR"}, i18n.tr("X-Ray: add-on preferences not found"))
            return
        proj = cam_ob.calc_matrix_camera(depsgraph, x=w, y=h, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y)
        cam = coords.camera_from_view(cam_ob.matrix_world.inverted(), proj,
                                      cam_ob.data.clip_start, cam_ob.data.clip_end)
        if cam is None:
            self.report({"ERROR"}, i18n.tr("Orthographic camera: X-Ray has perspective only"))
            return
        try:
            frame = self._render_frame(depsgraph, scene, p, w, h, cam)
        finally:
            forget_baked()
        if frame is None:
            return
        fw, fh, data = frame
        px = np.frombuffer(data, np.float32)     # уже линейные (linear=1), строки снизу вверх — как Render Result
        if (fw, fh) != (w, h):
            self.report({"WARNING"}, i18n.tr("X-Ray: the engine returned a %dx%d frame instead of %dx%d", fw, fh, w, h))
        result = self.begin_result(0, 0, fw, fh)
        result.layers[0].passes["Combined"].rect.foreach_set(px)
        self.end_result(result)

    def view_update(self, context, depsgraph):
        global _sync_dirty
        session(context)
        mark_updates(depsgraph)
        try:
            if sync_scene(depsgraph):
                current = _session
                if current is not None:
                    current.invalidate()                         # лампа/объект сдвинулись — кадр заново
        except Exception as e:    # noqa: BLE001
            print("X-Ray: отправка сцены:", e)

    def view_draw(self, context, depsgraph):
        global _texture, _tex_rev
        region, rv3d, space = context.region, context.region_data, context.space_data
        s = context.scene.xrb
        sess = session(context)

        cam = coords.camera_from_view(rv3d.view_matrix, rv3d.window_matrix, space.clip_start, space.clip_end)
        if rv3d.view_perspective == "CAMERA" and context.scene.camera:
            cd = context.scene.camera.data
            cam = cam and dict(cam, near=cd.clip_start, far=cd.clip_end)
        if sess.state == Session.READY:
            try:
                if sync_scene(depsgraph):
                    sess.invalidate()                            # сцена изменилась — кадр заново
            except Exception as e:    # noqa: BLE001
                print("X-Ray: отправка сцены:", e)
            if cam is not None:
                w = max(16, int(region.width * s.viewport_scale))
                h = max(16, int(region.height * s.viewport_scale))
                sess.request_view(w, h, cam, settle=s.settle_viewport, gamma=s.gamma, env=s.env())
            props.set_host_lists(sess.info)

        f = sess.poll_frame()
        if f is not None:
            fw, fh, mv = f
            try:
                buf = gpu.types.Buffer("FLOAT", fw * fh * 4, mv)
                _texture = gpu.types.GPUTexture((fw, fh), format="RGBA32F", data=buf)
                _tex_rev += 1
                del buf
            finally:
                del mv
                sess.release_frame()

        if _texture is not None:
            # хост отдаёт линейные значения (linear=1); вид сцены Standard даёт на экране ровно пиксели игры
            gpu.state.blend_set("NONE")
            self.bind_display_space_shader(context.scene)
            draw_texture_2d(_texture, (0, 0), region.width, region.height)
            self.unbind_display_space_shader()

        text = None
        if sess.state != Session.READY:
            text = i18n.tr("X-Ray: %s", i18n.session_text(sess))
        elif cam is None:
            text = i18n.tr("X-Ray: orthographic view is not supported")
        if text:
            _draw_text(text, region)


def _draw_text(text, region):
    font = 0
    blf.size(font, 14 * bpy.context.preferences.system.ui_scale)
    blf.color(font, 1, 1, 1, 1)
    blf.enable(font, blf.SHADOW)
    blf.shadow(font, 3, 0, 0, 0, 0.8)
    blf.position(font, 16, region.height - 60, 0)
    blf.draw(font, text)
    blf.disable(font, blf.SHADOW)


# --- панели Blender, которые нужны и нашему движку

_COMPAT_PANELS = ("RENDER_PT_format", "RENDER_PT_frame_range", "RENDER_PT_output", "RENDER_PT_color_management",
                  "DATA_PT_camera", "DATA_PT_lens", "DATA_PT_camera_display",
                  # лампы: тип, цвет, мощность, дальность, конус прожектора, тень
                  "DATA_PT_context_light", "DATA_PT_EEVEE_light", "DATA_PT_EEVEE_light_distance",
                  "DATA_PT_EEVEE_light_shadow", "DATA_PT_spot", "DATA_PT_custom_props_light")


def register():
    import atexit
    atexit.register(stop_session)          # закрыть хост вместе с Blender
    bpy.utils.register_class(XRB_RenderEngine)
    for name in _COMPAT_PANELS:
        cls = getattr(bpy.types, name, None)
        if cls is not None and hasattr(cls, "COMPAT_ENGINES"):
            cls.COMPAT_ENGINES.add(ENGINE_ID)
    bpy.app.timers.register(_timer, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(_timer):
        bpy.app.timers.unregister(_timer)
    stop_session()
    for name in _COMPAT_PANELS:
        cls = getattr(bpy.types, name, None)
        if cls is not None and hasattr(cls, "COMPAT_ENGINES"):
            cls.COMPAT_ENGINES.discard(ENGINE_ID)
    bpy.utils.unregister_class(XRB_RenderEngine)
