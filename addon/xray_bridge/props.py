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
        name="Движок",
        items=[("soc-1.0", "X-Ray 1.0 (ТЧ)", "S.T.A.L.K.E.R.: Тень Чернобыля, DX9")],
        default="soc-1.0", update=_on_change)
    renderer: EnumProperty(
        name="Рендер",
        items=[("r1", "R1", "Статическое освещение (лайтмапы), DX9"),
               ("r2a", "R2a", "R2: объектное динамическое освещение"),
               ("r2", "R2", "R2: полное динамическое освещение")],
        default="r2", update=_on_change)
    stage: EnumProperty(
        name="Сцена",
        items=[("SCENE", "Сцена Blender", "Пустой уровень-подставка, в кадре — объекты и лампы сцены Blender"),
               ("LEVEL", "Уровень игры", "Уровень из gamedata (например l01_escape) + объекты сцены")],
        default="SCENE", update=_on_change)
    level: StringProperty(name="Уровень", description="Папка уровня в $game_levels$, например l01_escape", update=_on_change)
    weather: StringProperty(name="Погода", description="Секция из [weathers] игры", default="default", update=_on_change)
    time: FloatProperty(name="Время", description="Время суток, часы", default=12.0, min=0.0, max=24.0, update=_on_change)
    gamma: BoolProperty(name="Гамма игры", description="Применить гамма-рампу движка (в окне D3D9 её нет)", default=True,
                        update=_on_change)
    viewport_scale: FloatProperty(name="Масштаб вьюпорта", description="Разрешение кадра движка относительно окна",
                                  default=0.5, min=0.1, max=1.0, subtype="FACTOR", update=_on_change)
    settle_viewport: IntProperty(name="Кадров (вьюпорт)", default=1, min=1, max=60)
    settle_final: IntProperty(name="Кадров (F12)", description="Сколько кадров отрисовать до снимка: адаптация яркости R2",
                              default=30, min=1, max=600)

    def env(self):
        return {"weather": self.weather, "time": float(self.time), "time_factor": 0.0}


def register():
    bpy.utils.register_class(XRB_SceneSettings)
    bpy.types.Scene.xrb = PointerProperty(type=XRB_SceneSettings)


def unregister():
    del bpy.types.Scene.xrb
    bpy.utils.unregister_class(XRB_SceneSettings)
