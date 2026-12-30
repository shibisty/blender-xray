"""Панель «X-Ray» во вкладке Render и операторы управления хостом."""
import math
import os

import bpy

from . import engine, i18n, prefs, props
from .session import DEV_BUILDS, PATH_TRACED, RENDERERS, Session


def _gamedata(context):
    return engine.gamedata_dir(prefs.get(context), context.scene.xrb.profile)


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
    bl_label = "Start host"
    bl_description = "Start the engine of the selected version and load the level"

    def execute(self, context):
        engine.session(context)
        return {"FINISHED"}


class XRB_OT_stop(bpy.types.Operator):
    bl_idname = "xrb.stop"
    bl_label = "Stop"
    bl_description = "Close the engine host"

    def execute(self, context):
        engine.stop_session()
        return {"FINISHED"}


class XRB_OT_restart(bpy.types.Operator):
    bl_idname = "xrb.restart"
    bl_label = "Restart"
    bl_description = "Restart the engine host"

    def execute(self, context):
        engine.stop_session()
        engine.session(context)
        return {"FINISHED"}


class XRB_OT_color_standard(bpy.types.Operator):
    bl_idname = "xrb.color_standard"
    bl_label = "Game colors"
    bl_description = "View Transform Standard, Look None, exposure 0, gamma 1: the screen shows exactly the engine's pixels"

    def execute(self, context):
        vs = context.scene.view_settings
        vs.view_transform = "Standard"
        vs.look = "None"
        vs.exposure = 0.0
        vs.gamma = 1.0
        return {"FINISHED"}


class XRB_OT_camera_to_level(bpy.types.Operator):
    bl_idname = "xrb.camera_to_level"
    bl_label = "Camera above level"
    bl_description = ("Place the scene camera above the middle of the loaded level, looking down at 35°. "
                      "Blender coordinates are X-Ray level coordinates (Z up)")

    def execute(self, context):
        sess = engine.current_session()
        if sess is None or sess.state != Session.READY:
            self.report({"ERROR"}, i18n.tr("Host not ready: press Start host and wait for the level to load"))
            return {"CANCELLED"}
        try:
            b = sess.call("status").get("bbox")
        except Exception as e:      # noqa: BLE001
            self.report({"ERROR"}, i18n.err(e))
            return {"CANCELLED"}
        if not b:
            self.report({"ERROR"}, i18n.tr("The host did not send the level bounds"))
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
        self.report({"INFO"}, i18n.tr("Level: X %.0f…%.0f, Y %.0f…%.0f, height %.0f…%.0f", b[0], b[3], b[2], b[5], b[1], b[4]))
        return {"FINISHED"}


class XRB_OT_pick(bpy.types.Operator):
    """Pick a level or weather from the list sent by the host"""
    bl_idname = "xrb.pick"
    bl_label = "Pick"
    bl_property = "item"

    what: bpy.props.StringProperty()

    def _items(self, context):
        names = props._cache["levels" if self.what == "level" else "weathers"]
        if not names:
            names = local_list(context, self.what)     # хост не запущен — читаем gamedata сами
        return [(n, n, "") for n in names] or [("", "(host not running, gamedata not found)", "")]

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
        if s.renderer not in RENDERERS.get(s.profile, ()):
            col.label(text="This renderer is not available in the selected engine", icon="ERROR")
        col.prop(s, "stage")
        if s.stage == "LEVEL":
            row = col.row(align=True)
            row.prop(s, "level")
            row.operator("xrb.pick", text="", icon="VIEWZOOM").what = "level"
        row = col.row(align=True)
        row.prop(s, "weather")
        row.operator("xrb.pick", text="", icon="VIEWZOOM").what = "weather"
        col.prop(s, "time")

        col = lay.column(heading="Frame")
        col.prop(s, "viewport_scale")
        col.prop(s, "gamma")
        col.prop(s, "settle_viewport")
        if s.profile in PATH_TRACED:
            col.prop(s, "path_samples")
        else:
            col.prop(s, "settle_final")
        vs = context.scene.view_settings
        if vs.view_transform != "Standard" or vs.look != "None" or vs.exposure != 0.0 or vs.gamma != 1.0:
            box = col.box()
            box.label(text="Colors differ from the game: the view transform is not Standard", icon="INFO")
            box.operator("xrb.color_standard", icon="COLOR")

        box = lay.box()
        box.label(text=i18n.tr("add-on %s", engine.ADDON_VERSION), translate=False)
        sess = engine.current_session()
        if sess is None:
            box.label(text="Host not running", icon="RADIOBUT_OFF")
            box.operator("xrb.start", icon="PLAY")
        else:
            icon = {"ready": "CHECKMARK", "error": "ERROR"}.get(sess.state, "TIME")
            box.label(text=i18n.session_text(sess), icon=icon, translate=False)
            if sess.info:
                box.label(text=i18n.tr("engine %s, renderer %s, level %s", sess.info.get("engine", "?"),
                                       sess.info.get("renderer", "?"), sess.loaded_level or "—"), translate=False)
            if s.stage == "LEVEL":
                box.operator("xrb.camera_to_level", icon="CAMERA_DATA")
            row = box.row(align=True)
            row.operator("xrb.restart", icon="FILE_REFRESH")
            row.operator("xrb.stop", icon="CANCEL")


class XRB_OT_gfx_refresh(bpy.types.Operator):
    bl_idname = "xrb.gfx_refresh"
    bl_label = "Read from game"
    bl_description = "Ask the running engine for its graphics menu (items, ranges, current values)"

    def execute(self, context):
        if not engine.gfx_refresh(context.scene, force=True):
            self.report({"WARNING"}, i18n.tr("Host not ready: press Start host and wait for the level to load"))
        return {"FINISHED"}


def _draw_gfx_item(col, it):
    row = col.row(align=True)
    if it.kind == "bool":
        row.prop(it, "value_b", text=it.label, translate=False)
    elif it.kind == "token":
        row.prop(it, "value_s", text=it.label, translate=False)
    else:
        # ползунок 0…1 по пределам команды, в подписи — значение, как его увидит консоль игры
        row.prop(it, "pos", text="%s = %s" % (it.label, it.value()), slider=True, translate=False)
    if it.depend == "restart":
        row.label(text="", icon="FILE_REFRESH")
    elif it.depend == "vid":
        row.label(text="", icon="SCREEN_BACK")


class XRB_PT_gfx(bpy.types.Panel):
    bl_label = "Game graphics"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "render"
    bl_parent_id = "XRB_PT_render"
    COMPAT_ENGINES = {engine.ENGINE_ID}

    @classmethod
    def poll(cls, context):
        return context.engine in cls.COMPAT_ENGINES

    def draw(self, context):
        s = context.scene.xrb
        lay = self.layout
        items = s.gfx_items()
        row = lay.row()
        row.operator("xrb.gfx_refresh", icon="IMPORT")
        if not items:
            lay.label(text="The list comes from the game menu: start the host", icon="INFO")
            return
        col = lay.column()
        for it in items:
            if it.group == "mm_opt_video":
                _draw_gfx_item(col, it)
        lay.prop(s, "gfx_show_adv", icon="TRIA_DOWN" if s.gfx_show_adv else "TRIA_RIGHT", emboss=False)
        if s.gfx_show_adv:
            col = lay.column()
            for it in items:
                if it.group != "mm_opt_video":
                    _draw_gfx_item(col, it)
        lay.label(text="Restart icon: applied by restarting the engine; screen icon: by resetting the device",
                  icon="INFO")


class XRB_OT_bake_hemi(bpy.types.Operator):
    bl_idname = "xrb.bake_hemi"
    bl_label = "Bake now"
    bl_description = "Send the meshes as static geometry and bake hemi/sun into the vertices now (F12 does it too)"

    def execute(self, context):
        try:
            ok = engine.bake_now(context)
        except Exception as e:    # noqa: BLE001
            self.report({"ERROR"}, i18n.tr("X-Ray: %s", i18n.err(e)))
            return {"CANCELLED"}
        if not ok:
            self.report({"WARNING"}, i18n.tr("Host not ready: press Start host and wait for the level to load"))
        return {"FINISHED"}


class XRB_PT_lightmaps(bpy.types.Panel):
    bl_label = "Baked light and shadows"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "render"
    bl_parent_id = "XRB_PT_render"
    COMPAT_ENGINES = {engine.ENGINE_ID}

    @classmethod
    def poll(cls, context):
        return context.engine in cls.COMPAT_ENGINES and context.scene.xrb.profile in DEV_BUILDS

    def draw_header(self, context):
        self.layout.prop(context.scene.xrb, "lc_bake", text="")

    def draw(self, context):
        s = context.scene.xrb
        lay = self.layout
        lay.use_property_split = True
        if s.stage != "SCENE":
            lay.label(text=i18n.tr("Only for the Blender scene stage"), icon="INFO")
            return
        col = lay.column()
        col.active = s.lc_bake
        col.prop(s, "lc_density")
        col.prop(s, "lc_samples")
        col.prop(s, "lc_ambient")
        col.prop(s, "lc_sky")
        col.operator("xrb.bake_hemi", icon="LIGHT_SUN")
        if s.lc_bake:
            col.label(text=i18n.tr("Baked: geometry edits show after F12 or Bake now") if engine.static_state()
                      else i18n.tr("Not baked yet: the viewport shows dynamic models"), icon="INFO")


class XRB_PT_hemi(bpy.types.Panel):
    bl_label = "Baked HEMI"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "render"
    bl_parent_id = "XRB_PT_render"
    bl_options = {"DEFAULT_CLOSED"}
    COMPAT_ENGINES = {engine.ENGINE_ID}

    @classmethod
    def poll(cls, context):
        return context.engine in cls.COMPAT_ENGINES and context.scene.xrb.profile not in DEV_BUILDS

    def draw_header(self, context):
        self.layout.prop(context.scene.xrb, "hemi_bake", text="")

    def draw(self, context):
        s = context.scene.xrb
        lay = self.layout
        lay.use_property_split = True
        if s.profile in PATH_TRACED:
            lay.label(text=i18n.tr("Not needed: this renderer traces the sky light itself"), icon="INFO")
            return
        if s.stage != "SCENE":
            lay.label(text=i18n.tr("Only for the Blender scene stage"), icon="INFO")
            return
        col = lay.column()
        col.active = s.hemi_bake
        col.prop(s, "hemi_quality")
        col.prop(s, "hemi_samples")
        col.prop(s, "hemi_edge")
        col.prop(s, "hemi_refine")
        row = col.row()
        row.operator("xrb.bake_hemi", icon="LIGHT_SUN")
        if s.hemi_bake:
            col.label(text=i18n.tr("Baked: geometry edits show after F12 or Bake now") if engine.static_state()
                      else i18n.tr("Not baked yet: the viewport shows dynamic models"), icon="INFO")


class XRB_PT_light_units(bpy.types.Panel):
    bl_label = "Light units"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "render"
    bl_parent_id = "XRB_PT_render"
    bl_options = {"DEFAULT_CLOSED"}
    COMPAT_ENGINES = {engine.ENGINE_ID}

    @classmethod
    def poll(cls, context):
        return context.engine in cls.COMPAT_ENGINES

    def draw(self, context):
        s = context.scene.xrb
        lay = self.layout
        lay.use_property_split = True
        lay.prop(s, "sun_unit")
        lay.prop(s, "lamp_unit")


class XRB_PT_light(bpy.types.Panel):
    """Что лампа даст в движке: множитель цвета (сила / единица)."""
    bl_label = "X-Ray"
    bl_space_type = "PROPERTIES"
    bl_region_type = "WINDOW"
    bl_context = "data"
    COMPAT_ENGINES = {engine.ENGINE_ID}

    @classmethod
    def poll(cls, context):
        return context.engine in cls.COMPAT_ENGINES and context.light is not None

    def draw(self, context):
        from . import scene_sync
        L = context.light
        s = context.scene.xrb
        lay = self.layout
        k = scene_sync.light_gain(L, s.sun_unit, s.lamp_unit)
        c = [round(x * k, 3) for x in L.color]
        lay.label(text=i18n.tr("Engine color: %.3f × color = (%.2f, %.2f, %.2f)", k, c[0], c[1], c[2]), translate=False)
        if L.type == "SUN":
            lay.label(text=i18n.tr("Game daytime sun is about 1.0; unit: %.3g W/m²", s.sun_unit), translate=False)
        else:
            lay.label(text=i18n.tr("Unit: %.3g W = color 1.0", s.lamp_unit), translate=False)
        lay.prop(s, "sun_unit" if L.type == "SUN" else "lamp_unit")


classes = (XRB_OT_start, XRB_OT_stop, XRB_OT_restart, XRB_OT_color_standard, XRB_OT_camera_to_level, XRB_OT_pick,
           XRB_OT_gfx_refresh, XRB_OT_bake_hemi, XRB_PT_render, XRB_PT_gfx, XRB_PT_lightmaps, XRB_PT_hemi, XRB_PT_light_units,
           XRB_PT_light)


def register():
    for c in classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
