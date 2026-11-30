"""Настройки сцены: экспонат музея (движок + рендер), уровень, погода, время."""
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty

# списки от хоста (ответ hello) — для выпадающих меню
_cache = {"levels": [], "weathers": []}


def set_host_lists(info):
    _cache["levels"] = list(info.get("levels", []))
    _cache["weathers"] = list(info.get("weathers", []))


def _on_change(self, context):
    from . import engine
    engine.on_settings_changed(context)


class XRB_SceneSettings(bpy.types.PropertyGroup):
    profile: EnumProperty(
        name="Engine",
        items=[("soc-1.0", "X-Ray 1.0 (SoC)", "S.T.A.L.K.E.R.: Shadow of Chernobyl, DX9"),
               ("cs-1.5", "X-Ray 1.5 (CS)", "S.T.A.L.K.E.R.: Clear Sky, DX9/DX10"),
               ("cop-1.6", "X-Ray 1.6 (CoP)", "S.T.A.L.K.E.R.: Call of Pripyat, DX9/DX10/DX11")],
        default="soc-1.0", update=_on_change)
    renderer: EnumProperty(
        name="Renderer",
        items=[("r1", "R1", "Static lighting (lightmaps), DX9"),
               ("r2a", "R2a", "R2: per-object dynamic lighting"),
               ("r2", "R2", "R2: full dynamic lighting"),
               ("r2.5", "R2.5", "R2 with sun shafts, soft particles and better water (DX9); Clear Sky and later"),
               ("r3", "R3", "R2.5 on Direct3D 10; Clear Sky and later"),
               ("r4", "R4", "R2.5 on Direct3D 11 (tessellation, compute shaders); Call of Pripyat and later")],
        default="r2", update=_on_change)
    stage: EnumProperty(
        name="Scene",
        items=[("SCENE", "Blender scene", "Empty stand-in level; the frame shows the objects and lights of the Blender scene"),
               ("LEVEL", "Game level", "A level from gamedata (e.g. l01_escape) plus the scene objects")],
        default="SCENE", update=_on_change)
    level: StringProperty(name="Level", description="Level folder in $game_levels$, e.g. l01_escape", update=_on_change)
    weather: StringProperty(name="Weather", description="A section from the game's [weathers]", default="default", update=_on_change)
    time: FloatProperty(name="Time", description="Time of day, hours", default=12.0, min=0.0, max=24.0, update=_on_change)
    gamma: BoolProperty(name="Game gamma", description="Apply the engine's gamma ramp (a D3D9 window has none)", default=True,
                        update=_on_change)
    viewport_scale: FloatProperty(name="Viewport scale", description="Engine frame resolution relative to the viewport",
                                  default=0.5, min=0.1, max=1.0, subtype="FACTOR", update=_on_change)
    settle_viewport: IntProperty(name="Frames (viewport)", default=1, min=1, max=60)
    settle_final: IntProperty(name="Frames (F12)", description="How many frames to render before the capture: R2 eye adaptation",
                              default=30, min=1, max=600)

    def env(self):
        return {"weather": self.weather, "time": float(self.time), "time_factor": 0.0}


def register():
    bpy.utils.register_class(XRB_SceneSettings)
    bpy.types.Scene.xrb = PointerProperty(type=XRB_SceneSettings)


def unregister():
    del bpy.types.Scene.xrb
    bpy.utils.unregister_class(XRB_SceneSettings)
