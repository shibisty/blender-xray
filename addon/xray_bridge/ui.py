"""Панель «X-Ray» во вкладке Render и операторы управления хостом."""
import math
import os

import bpy

from . import engine, prefs, props
from .session import Session


def _gamedata(context):
    """gamedata хоста: игра (если указана) или runtime\\soc-1.0\\gamedata рядом с bin\\xrEngine.exe."""
    p = prefs.get(context)
    if p.soc_game_root:
        return os.path.join(bpy.path.abspath(p.soc_game_root), "gamedata")
    exe = bpy.path.abspath(p.soc_exe)
    return os.path.join(os.path.dirname(os.path.dirname(exe)), "gamedata") if exe else ""


def local_list(context, what):
    gd = _gamedata(context)
    if not gd or not os.path.isdir(gd):
        return []
    if what == "level":
        root = os.path.join(gd, "levels")
        if not os.path.isdir(root):
            return []
        return sorted(d for d in os.listdir(root) if os.path.isfile(os.path.join(root, d, "level")))
    # погоды: секция [weathers] в config\\weathers\\environment.ltx (ТЧ)
    names = []
    ltx = os.path.join(gd, "config", "weathers", "environment.ltx")
    try:
        with open(ltx, encoding="cp1251", errors="replace") as f:
            inside = False
            for line in f:
                line = line.split(";")[0].strip()
                if line.startswith("["):
                    inside = line.lower().startswith("[weathers]")
                    continue
                if inside and "=" in line:
                    names.append(line.split("=")[0].strip())
    except OSError:
        pass
    return names


class XRB_OT_start(bpy.types.Operator):
    bl_idname = "xrb.start"
    bl_label = "Запустить хост"
    bl_description = "Запустить движок выбранной версии и загрузить уровень"

    def execute(self, context):
        engine.session(context)
        return {"FINISHED"}


class XRB_OT_stop(bpy.types.Operator):
    bl_idname = "xrb.stop"
    bl_label = "Остановить"
    bl_description = "Закрыть хост движка"

    def execute(self, context):
        engine.stop_session()
        return {"FINISHED"}


class XRB_OT_restart(bpy.types.Operator):
    bl_idname = "xrb.restart"
    bl_label = "Перезапустить"

    def execute(self, context):
        engine.stop_session()
        engine.session(context)
        return {"FINISHED"}


class XRB_OT_color_standard(bpy.types.Operator):
    bl_idname = "xrb.color_standard"
    bl_label = "Цвет как в игре"
    bl_description = "View Transform = Standard, Look = None, экспозиция 0, гамма 1: на экране ровно пиксели движка"

    def execute(self, context):
        vs = context.scene.view_settings
        vs.view_transform = "Standard"
        vs.look = "None"
        vs.exposure = 0.0
        vs.gamma = 1.0
        return {"FINISHED"}


class XRB_OT_camera_to_level(bpy.types.Operator):
    bl_idname = "xrb.camera_to_level"
    bl_label = "Камера над уровнем"
    bl_description = ("Поставить камеру сцены над серединой загруженного уровня, взгляд вниз под 35°: "
                      "координаты Blender = координаты уровня X-Ray (Z вверх)")

    def execute(self, context):
        sess = engine.current_session()
        if sess is None or sess.state != Session.READY:
            self.report({"ERROR"}, "Хост не готов: сначала «Запустить хост» и дождаться загрузки уровня")
            return {"CANCELLED"}
        try:
            b = sess.call("status").get("bbox")
        except Exception as e:      # noqa: BLE001
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        if not b:
            self.report({"ERROR"}, "Хост не прислал габариты уровня")
            return {"CANCELLED"}
        # X-Ray (x, y-вверх, z) -> Blender (x, z, y-вверх)
        cx, cz = (b[0] + b[3]) / 2, (b[2] + b[5]) / 2
        top = b[4]
        scene = context.scene
        cam = scene.camera
        if cam is None:
            data = bpy.data.cameras.new("X-Ray Camera")
            cam = bpy.data.objects.new("X-Ray Camera", data)
            scene.collection.objects.link(cam)
            scene.camera = cam
        cam.location = (cx, cz - 60.0, top + 20.0)
        cam.rotation_mode = "XYZ"
        cam.rotation_euler = (math.radians(55.0), 0.0, 0.0)      # от вертикали вниз: 90-35
        cam.data.clip_start = 0.2
        cam.data.clip_end = max(500.0, (b[3] - b[0] + b[5] - b[2]))
        self.report({"INFO"}, "Уровень: X %.0f…%.0f, Y %.0f…%.0f, высота %.0f…%.0f" % (b[0], b[3], b[2], b[5], b[1], b[4]))
        return {"FINISHED"}


class XRB_OT_pick(bpy.types.Operator):
    """Выбрать уровень или погоду из списка, который прислал хост"""
    bl_idname = "xrb.pick"
    bl_label = "Выбрать"
    bl_property = "item"

    what: bpy.props.StringProperty()

    def _items(self, context):
        names = props._cache["levels" if self.what == "level" else "weathers"]
        if not names:
            names = local_list(context, self.what)     # хост не запущен — читаем gamedata сами
        return [(n, n, "") for n in names] or [("", "(хост не запущен, gamedata не найдена)", "")]

    item: bpy.props.EnumProperty(items=_items)

    def execute(self, context):
        if self.item:
            setattr(context.scene.xrb, self.what, self.item)
        return {"FINISHED"}

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}


class XRB_PT_render(bpy.types.Panel):
    bl_label = "X-Ray"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "render"
    COMPAT_ENGINES = {engine.ENGINE_ID}

    @classmethod
    def poll(cls, context):
        return context.engine in cls.COMPAT_ENGINES

    def draw(self, context):
        s = context.scene.xrb
        lay = self.layout
        lay.use_property_split = True
        lay.use_property_decorate = False

        col = lay.column()
        col.prop(s, "profile")
        col.prop(s, "renderer")
        row = col.row(align=True)
        row.prop(s, "level")
        row.operator("xrb.pick", text="", icon="VIEWZOOM").what = "level"
        row = col.row(align=True)
        row.prop(s, "weather")
        row.operator("xrb.pick", text="", icon="VIEWZOOM").what = "weather"
        col.prop(s, "time")

        col = lay.column(heading="Кадр")
        col.prop(s, "viewport_scale")
        col.prop(s, "gamma")
        col.prop(s, "settle_viewport")
        col.prop(s, "settle_final")
        vs = context.scene.view_settings
        if vs.view_transform != "Standard" or vs.look != "None" or vs.exposure != 0.0 or vs.gamma != 1.0:
            box = col.box()
            box.label(text="Цвет отличается от игры: вид сцены не Standard", icon="INFO")
            box.operator("xrb.color_standard", icon="COLOR")

        box = lay.box()
        sess = engine.current_session()
        if sess is None:
            box.label(text="Хост не запущен", icon="RADIOBUT_OFF")
            box.operator("xrb.start", icon="PLAY")
        else:
            icon = {"ready": "CHECKMARK", "error": "ERROR"}.get(sess.state, "TIME")
            box.label(text="%s %s" % (sess.state, sess.message), icon=icon)
            if sess.info:
                box.label(text="движок %s, рендер %s, уровень %s" % (
                    sess.info.get("engine", "?"), sess.info.get("renderer", "?"), sess.info.get("level") or "—"))
            box.operator("xrb.camera_to_level", icon="CAMERA_DATA")
            row = box.row(align=True)
            row.operator("xrb.restart", icon="FILE_REFRESH")
            row.operator("xrb.stop", icon="CANCEL")


classes = (XRB_OT_start, XRB_OT_stop, XRB_OT_restart, XRB_OT_color_standard, XRB_OT_camera_to_level, XRB_OT_pick,
           XRB_PT_render)


def register():
    for c in classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
