"""Настройки сцены: экспонат музея (движок + рендер), уровень, погода, время."""
import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty,
                       StringProperty)

# списки от хоста (ответ hello) — для выпадающих меню
_cache = {"levels": [], "weathers": []}


def set_host_lists(info):
    _cache["levels"] = list(info.get("levels", []))
    _cache["weathers"] = list(info.get("weathers", []))


def _on_change(self, context):
    from . import engine
    engine.on_settings_changed(context)


def _on_hemi(self, context):
    from . import engine
    engine.on_hemi_changed(context)


def _on_light_units(self, context):
    from . import engine
    engine.on_light_units(context)


# --- настройки графики игры (gfx.py): пункт меню «Опции → Графика» выбранной версии ---------------

_quiet = [0]            # заполнение из игры — без отправки хосту
_enum_cache = {}        # строки списков должны жить, пока Blender их показывает


def _gfx_apply(self, context):
    if _quiet[0]:
        return
    from . import engine
    engine.gfx_apply(context, self)


def _tokens(self, context):
    toks = tuple(t for t in self.tokens.split("\n") if t)
    items = _enum_cache.get(toks)
    if items is None:
        items = [(t, t, "") for t in toks] or [("", "", "")]
        _enum_cache[toks] = items
    return items


def _pos_get(self):
    span = self.vmax - self.vmin
    return (self.value_f - self.vmin) / span if span > 0 else 0.0


def _pos_set(self, p):
    v = self.vmin + max(0.0, min(1.0, p)) * (self.vmax - self.vmin)
    self.value_f = float(round(v)) if self.kind == "int" else v


class XRB_GfxItem(bpy.types.PropertyGroup):
    profile: StringProperty()
    entry: StringProperty()             # консольная команда
    label: StringProperty()             # подпись из меню игры (ui_st_mm.xml)
    kind: StringProperty()              # float | int | bool | token
    widget: StringProperty()            # track | check | list
    group: StringProperty()             # mm_opt_video | mm_opt_video_adv
    depend: StringProperty()            # "" / runtime — сразу; vid — reset устройства; restart — перезапуск хоста
    vmin: FloatProperty()
    vmax: FloatProperty(default=1.0)
    tokens: StringProperty()            # варианты списка, через \n
    value_f: FloatProperty(update=_gfx_apply)
    pos: FloatProperty(name="Value", min=0.0, max=1.0, subtype="FACTOR", get=_pos_get, set=_pos_set)
    value_b: BoolProperty(update=_gfx_apply)
    value_s: EnumProperty(items=_tokens, update=_gfx_apply)

    def value(self):
        from . import gfx
        if self.kind == "bool":
            return gfx.console_value("bool", self.value_b)
        if self.kind == "token":
            return self.value_s
        return gfx.console_value(self.kind, self.value_f)


class XRB_SceneSettings(bpy.types.PropertyGroup):
    profile: EnumProperty(
        name="Engine",
        items=[("soc-1.0", "X-Ray 1.0 (SoC)", "S.T.A.L.K.E.R.: Shadow of Chernobyl, DX9"),
               ("cs-1.5", "X-Ray 1.5 (CS)", "S.T.A.L.K.E.R.: Clear Sky, DX9/DX10"),
               ("cop-1.6", "X-Ray 1.6 (CoP)", "S.T.A.L.K.E.R.: Call of Pripyat, DX9/DX10/DX11"),
               ("openxray", "OpenXRay", "OpenXRay (xray-16 dev, x64) on Call of Pripyat data: DX11 and OpenGL"),
               ("lost-alpha", "Lost Alpha", "S.T.A.L.K.E.R.: Lost Alpha (engine of 2014), DX9/DX10"),
               ("lost-alpha-dc", "Lost Alpha DC", "S.T.A.L.K.E.R.: Lost Alpha Developer's Cut (engine 1.4007, 2018), DX9/DX10/DX11"),
               ("ixray-1.6", "IX-Ray", "IX-Ray 1.6 (x64) on Call of Pripyat data: DX9 and DX11"),
               ("ogsr-soc", "OGSR (SoC)", "OGSR Engine (x64) on Shadow of Chernobyl data, DX11"),
               ("ogsr-cop", "OGSR (CoP)", "OGSR Engine (x64) on Call of Pripyat data, DX11"),
               ("monolith", "X-Ray Monolith (Anomaly)", "X-Ray Monolith (x64), the S.T.A.L.K.E.R. Anomaly 1.5.3 engine, DX11"),
               ("funnystalker", "funnystalker (path tracing)", "xray-1.7 with RendererNG (x64) on Call of Pripyat data, path tracing, DX12"),
               ("olr-3.0", "OLR", "Oblivion Lost Remake engine (X-Ray 1.0 mod), DX9"),
               ("build-1097", "Build 1097 (2002)", "S.T.A.L.K.E.R. development build 1097 (2 February 2002), DX8"),
               ("build-1098", "Build 1098 (2002)", "S.T.A.L.K.E.R. development build 1098 (3 February 2002), DX8"),
               ("no-1102", "Checkpoint 1102 (2002)", "Unofficial renderer checkpoint 1102 (7 March 2002), DX8"),
               ("no-1105", "Checkpoint 1105 (2002)", "Unofficial renderer checkpoint 1105 (10 April 2002), DX8"),
               ("no-1125", "Checkpoint 1125 (2002)", "Unofficial renderer checkpoint 1125 (30 April 2002), DX8"),
               ("build-1114", "Build 1114 (2002)", "S.T.A.L.K.E.R. development build 1114 (19 May 2002), DX8"),
               ("build-1096", "Build 1096 (2002)", "S.T.A.L.K.E.R. development build 1096 (1 June 2002), DX8"),
               ("no-1109", "Checkpoint 1109 (2002)", "Unofficial renderer checkpoint 1109 (14 June 2002), DX8"),
               ("no-1121", "Checkpoint 1121 (2002)", "Unofficial renderer checkpoint 1121 (26 July 2002), DX8"),
               ("no-1139", "Checkpoint 1139 (2002)", "Unofficial renderer checkpoint 1139 (13 August 2002), DX8"),
               ("build-1154", "Build 1154 (2002)", "S.T.A.L.K.E.R. development build 1154 (28 August 2002), DX8"),
               ("no-1189", "Checkpoint 1189 (2002)", "Unofficial renderer checkpoint 1189 (2 October 2002), DX8"),
               ("no-1212", "Checkpoint 1212 (2002)", "Unofficial renderer checkpoint 1212 (25 October 2002), DX8"),
               ("build-1230", "Build 1230 (2002)", "S.T.A.L.K.E.R. development build 1230 (12 November 2002), DX8"),
               ("build-1233", "Build 1233 (2002)", "S.T.A.L.K.E.R. development build 1233 (15 November 2002), DX8"),
               ("build-1254", "Build 1254 (2002)", "S.T.A.L.K.E.R. development build 1254 (6 December 2002), DX8"),
               ("build-1265", "Build 1265 (2002)", "S.T.A.L.K.E.R. development build 1265 (17 December 2002), DX8"),
               ("no-1277", "Checkpoint 1277 (2002)", "Unofficial renderer checkpoint 1277 (29 December 2002), DX8"),
               ("no-1476", "Checkpoint 1476 (2003)", "Unofficial renderer checkpoint 1476 (16 January 2003), DX8"),
               ("no-1485", "Checkpoint 1485 (2003)", "Unofficial renderer checkpoint 1485 (25 February 2003), DX9"),
               ("build-1465", "Build 1465 (2003)", "S.T.A.L.K.E.R. development build 1465 (5 March 2003), DX9"),
               ("no-1488", "Checkpoint 1488 (2003)", "Unofficial renderer checkpoint 1488 (28 March 2003), DX9"),
               ("no-1468-apr", "Checkpoint 1468 (2003-04)", "Unofficial renderer checkpoint 1468 (8 April 2003), DX9"),
               ("no-1479", "Checkpoint 1479 (2003)", "Unofficial renderer checkpoint 1479 (19 April 2003), DX9"),
               ("no-1490-apr", "Checkpoint 1490 (2003-04)", "Unofficial renderer checkpoint 1490 (30 April 2003), DX9"),
               ("build-1469", "Build 1469 (2003)", "S.T.A.L.K.E.R. development build 1469 (9 May 2003), DX9"),
               ("build-1472", "Build 1472 (2003)", "S.T.A.L.K.E.R. development build 1472 (12 May 2003), DX9"),
               ("no-1490-may", "Checkpoint 1490 (2003-05)", "Unofficial renderer checkpoint 1490 (30 May 2003), DX9"),
               ("no-1468-jul", "Checkpoint 1468 (2003-07)", "Unofficial renderer checkpoint 1468 (8 July 2003), DX9"),
               ("build-1475", "Build 1475 (2003)", "S.T.A.L.K.E.R. development build 1475 (15 July 2003), DX9"),
               ("no-1482", "Checkpoint 1482 (2003)", "Unofficial renderer checkpoint 1482 (22 July 2003), DX9"),
               ("build-1510", "Build 1510 (2003)", "S.T.A.L.K.E.R. development build 1510 (19 August 2003), DX9"),
               ("build-1512", "Build 1512 (2003)", "S.T.A.L.K.E.R. development build 1512 (21 August 2003), DX9"),
               ("build-1537", "Build 1537 (2003)", "S.T.A.L.K.E.R. development build 1537 (15 September 2003), DX9"),
               ("build-1558", "Build 1558 (2003)", "S.T.A.L.K.E.R. development build 1558 (6 October 2003), DX9"),
               ("build-1569", "Build 1569 (2003)", "S.T.A.L.K.E.R. development build 1569 (17 October 2003), DX9"),
               ("build-1580", "Build 1580 (2003)", "S.T.A.L.K.E.R. development build 1580 (28 October 2003), DX9"),
               ("no-1595", "Checkpoint 1595 (2003)", "Unofficial renderer checkpoint 1595 (12 November 2003), DX9"),
               ("build-1610", "Build 1610 (2003)", "S.T.A.L.K.E.R. development build 1610 (27 November 2003), DX9"),
               ("build-1616", "Build 1616 (2003)", "S.T.A.L.K.E.R. development build 1616 (3 December 2003), DX9"),
               ("build-1623", "Build 1623 (2003)", "S.T.A.L.K.E.R. development build 1623 (10 December 2003), DX9"),
               ("build-1629", "Build 1629 (2003)", "S.T.A.L.K.E.R. development build 1629 (16 December 2003), DX9"),
               ("build-1632", "Build 1632 (2003)", "S.T.A.L.K.E.R. development build 1632 (19 December 2003), DX9"),
               ("no-1640", "Checkpoint 1640 (2003)", "Unofficial renderer checkpoint 1640 (27 December 2003), DX9"),
               ("no-1834", "Checkpoint 1834 (2004)", "Unofficial renderer checkpoint 1834 (9 January 2004), DX9"),
               ("no-1844", "Checkpoint 1844 (2004)", "Unofficial renderer checkpoint 1844 (19 January 2004), DX9"),
               ("build-1851", "Build 1851 (2004)", "S.T.A.L.K.E.R. development build 1851 (26 January 2004), DX9"),
               ("build-1828", "Build 1828 (2004)", "S.T.A.L.K.E.R. development build 1828 (3 February 2004), DX9"),
               ("build-1829", "Build 1829 (2004)", "S.T.A.L.K.E.R. development build 1829 (4 February 2004), DX9"),
               ("build-1834", "Build 1834 (2004)", "S.T.A.L.K.E.R. development build 1834 (9 February 2004), DX9"),
               ("build-1835", "Build 1835 (2004)", "S.T.A.L.K.E.R. development build 1835 (10 February 2004), DX9"),
               ("build-1844", "Build 1844 (2004)", "S.T.A.L.K.E.R. development build 1844 (19 February 2004), DX9"),
               ("build-1849", "Build 1849 (2004)", "S.T.A.L.K.E.R. development build 1849 (24 February 2004), DX9"),
               ("no-1849", "Checkpoint 1849 (2004)", "Unofficial renderer checkpoint 1849 (24 March 2004), DX9"),
               ("no-1828", "Checkpoint 1828 (2004)", "Unofficial renderer checkpoint 1828 (3 April 2004), DX9"),
               ("no-1840", "Checkpoint 1840 (2004)", "Unofficial renderer checkpoint 1840 (15 April 2004), DX9"),
               ("no-1853", "Checkpoint 1853 (2004)", "Unofficial renderer checkpoint 1853 (28 April 2004), DX9"),
               ("build-1833", "Build 1833 (2004)", "S.T.A.L.K.E.R. development build 1833 (8 May 2004), DX9"),
               ("build-1834-may", "Build 1834 (2004-05)", "S.T.A.L.K.E.R. development build 1834 (9 May 2004), DX9"),
               ("no-1835", "Checkpoint 1835 (2004)", "Unofficial renderer checkpoint 1835 (10 June 2004), DX9"),
               ("build-1842", "Build 1842 (2004)", "S.T.A.L.K.E.R. development build 1842 (17 June 2004), DX9"),
               ("build-1850", "Build 1850 (2004)", "S.T.A.L.K.E.R. development build 1850 (25 June 2004), DX9"),
               ("no-1841", "Checkpoint 1841 (2004)", "Unofficial renderer checkpoint 1841 (16 July 2004), DX9"),
               ("build-1865", "Build 1865 (2004)", "S.T.A.L.K.E.R. development build 1865 (9 August 2004), DX9"),
               ("build-1893", "Build 1893 (2004)", "S.T.A.L.K.E.R. development build 1893 (6 September 2004), DX9"),
               ("build-1902", "Build 1902 (2004)", "S.T.A.L.K.E.R. development build 1902 (15 September 2004), DX9"),
               ("build-1911", "Build 1911 (2004)", "S.T.A.L.K.E.R. development build 1911 (24 September 2004), DX9"),
               ("build-1917", "Build 1917 (2004)", "S.T.A.L.K.E.R. development build 1917 (30 September 2004), DX9"),
               ("build-1925", "Build 1925 (2004)", "S.T.A.L.K.E.R. development build 1925 (8 October 2004), DX9"),
               ("build-1935", "Build 1935 (2004)", "S.T.A.L.K.E.R. development build 1935 (18 October 2004), DX9"),
               ("build-1936", "Build 1936 (2004)", "S.T.A.L.K.E.R. development build 1936 (19 October 2004), DX9"),
               ("build-1964", "Build 1964 (2004)", "S.T.A.L.K.E.R. development build 1964 (16 November 2004), DX9"),
               ("build-1971", "Build 1971 (2004)", "S.T.A.L.K.E.R. development build 1971 (23 November 2004), DX9"),
               ("build-1994", "Build 1994 (2004)", "S.T.A.L.K.E.R. development build 1994 (16 December 2004), DX9"),
               ("build-2008", "Build 2008 (2004)", "S.T.A.L.K.E.R. development build 2008 (30 December 2004), DX9"),
               ("build-2212", "Build 2212 (2005)", "S.T.A.L.K.E.R. development build 2212 (22 January 2005), DX9"),
               ("build-2218", "Build 2218 (2005)", "S.T.A.L.K.E.R. development build 2218 (28 January 2005), DX9"),
               ("no-2194", "Checkpoint 2194 (2005)", "Unofficial renderer checkpoint 2194 (4 February 2005), DX9"),
               ("no-2205-feb", "Checkpoint 2205 (2005-02)", "Unofficial renderer checkpoint 2205 (15 February 2005), DX9"),
               ("no-2205-mar", "Checkpoint 2205 (2005-03)", "Unofficial renderer checkpoint 2205 (15 March 2005), DX9"),
               ("build-2205", "Build 2205 (2005)", "S.T.A.L.K.E.R. development build 2205 (15 April 2005), DX9"),
               ("build-2215", "Build 2215 (2005)", "S.T.A.L.K.E.R. development build 2215 (25 April 2005), DX9"),
               ("build-2217", "Build 2217 (2005)", "S.T.A.L.K.E.R. development build 2217 (27 July 2005), DX9"),
               ("build-2232", "Build 2232 (2005)", "S.T.A.L.K.E.R. development build 2232 (11 August 2005), DX9"),
               ("no-2246", "Checkpoint 2246 (2005)", "Unofficial renderer checkpoint 2246 (25 August 2005), DX9"),
               ("no-2265", "Checkpoint 2265 (2005)", "Unofficial renderer checkpoint 2265 (13 September 2005), DX9"),
               ("build-2307", "Build 2307 (2005)", "S.T.A.L.K.E.R. development build 2307 (25 October 2005), DX9"),
               ("no-2365", "Checkpoint 2365 (2005)", "Unofficial renderer checkpoint 2365 (22 December 2005), DX9"),
               ("no-2566", "Checkpoint 2566 (2006)", "Unofficial renderer checkpoint 2566 (11 January 2006), DX9"),
               ("no-2562", "Checkpoint 2562 (2006)", "Unofficial renderer checkpoint 2562 (7 March 2006), DX9"),
               ("build-2571", "Build 2571 (2006)", "S.T.A.L.K.E.R. development build 2571 (16 March 2006), DX9"),
               ("build-2559", "Build 2559 (2006)", "S.T.A.L.K.E.R. development build 2559 (4 May 2006), DX9"),
               ("build-2588", "Build 2588 (2006)", "S.T.A.L.K.E.R. development build 2588 (2 August 2006), DX9"),
               ("build-2590", "Build 2590 (2006)", "S.T.A.L.K.E.R. development build 2590 (4 August 2006), DX9"),
               ("xray-2.0", "X-Ray 2.0", "S.T.A.L.K.E.R. 2 prototype engine (2011), DX11")],
        default="soc-1.0", update=_on_change)
    renderer: EnumProperty(
        name="Renderer",
        items=[("r1", "R1", "Static lighting (lightmaps), DX9"),
               ("r2a", "R2a", "R2: per-object dynamic lighting"),
               ("r2", "R2", "R2: full dynamic lighting"),
               ("r2.5", "R2.5", "R2 with sun shafts, soft particles and better water (DX9); Clear Sky and later"),
               ("r3", "R3", "R2.5 on Direct3D 10; Clear Sky and later"),
               ("r4", "R4", "R2.5 on Direct3D 11 (tessellation, compute shaders); Call of Pripyat and later"),
               ("rgl", "OpenGL", "OpenXRay's OpenGL renderer (R2.5-R4 features)"),
               ("dx11", "DX11", "X-Ray 2.0 renderer: Direct3D 11, deferred (2011)"),
               ("rng", "NG", "RendererNG: path tracing, DX12")],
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
    path_samples: IntProperty(name="Paths per pixel (F12)", description="Path tracing: how many light paths to gather per "
                              "pixel before the capture; more paths, less noise", default=512, min=1, max=65536)

    # единицы света: какая сила лампы Blender даёт цвет 1.0 в движке (линейно, без потолка)
    sun_unit: FloatProperty(name="Sun strength = 1.0",
                            description="Sun Strength (W/m²) that gives the engine sun color 1.0 (the game's daytime weather "
                                        "is about 1)", default=3.0, min=0.001, soft_max=100.0, update=_on_light_units)
    lamp_unit: FloatProperty(name="Lamp power = 1.0", description="Point/spot lamp power (W) that gives the engine light "
                             "color 1.0", default=1000.0, min=0.001, soft_max=100000.0, update=_on_light_units)
    # hemi как у xrLC: меши — статикой подставки, хост запекает hemi/солнце в вершины лучами по CForm
    hemi_bake: BoolProperty(name="Baked HEMI (like xrLC)",
                            description="Blender scene only: send the meshes as static level geometry and bake sky "
                                        "occlusion (hemi) and sun visibility into its vertices on F12, like the "
                                        "game's level compiler. Off: meshes are dynamic models lit by a ground plane",
                            default=False, update=_on_hemi)
    hemi_quality: EnumProperty(name="Hemisphere", description="Sky directions traced per vertex (xrLC quality)",
                               items=[("1", "Normal (26 directions)", "xrLC -hemi quality 1"),
                                      ("2", "High (91 directions)", "xrLC -hemi quality 2")], default="1")
    hemi_samples: IntProperty(name="Samples", description="Jittered normals per vertex (xrLC MU models use 6)",
                              default=1, min=1, max=16)
    hemi_refine: IntProperty(name="Refine passes", description="After baking, split triangles where hemi or sun "
                             "visibility changes sharply along them (shadow edges) and bake the new vertices; "
                             "per-vertex light otherwise draws shadows as triangles", default=3, min=0, max=8)
    hemi_edge: FloatProperty(name="Max edge", description="Split triangles with longer edges before baking: hemi is "
                             "stored per vertex, so big faces need extra vertices for shading detail (0 = as is)",
                             default=2.0, min=0.0, soft_max=10.0, unit="LENGTH")
    # билды 2002 года: свет и тени запекает xrb_lc перед F12 (lightmaps.py)
    lc_bake: BoolProperty(name="Baked light and shadows",
                          description="Bake sun, lamps and shadows into lightmaps and vertex colors before F12, like the "
                                      "level compiler of 2002: the renderer itself casts no shadows from static geometry. "
                                      "Off: meshes are dynamic models without shadows", default=True, update=_on_hemi)
    lc_density: FloatProperty(name="Lightmap density", description="Lightmap pixels per meter: higher means sharper "
                              "shadows, a longer bake and more video memory", default=20.0, min=1.0, max=200.0)
    lc_samples: EnumProperty(name="Edge samples", description="Rays per lightmap pixel at shadow edges",
                             items=[(n, n, "") for n in "149"], default="4")
    lc_ambient: FloatVectorProperty(name="Ambient light", description="Light in the shadows (m_lm_amb_color of the "
                                    "level compiler)", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0,
                                    default=(0.40, 0.43, 0.50))
    lc_sky: IntProperty(name="Sky rays", description="Rays to the sky per point: darkens corners and covered places. The "
                        "compiler of April 2002 had no such light: 0 gives its even shadow", default=0, min=0, max=256)
    gfx: CollectionProperty(type=XRB_GfxItem)
    gfx_show_adv: BoolProperty(name="Advanced", default=False)

    def gfx_items(self, profile=None):
        p = profile or self.profile
        return [it for it in self.gfx if it.profile == p]

    def gfx_lines(self, profile=None):
        """((команда, значение, depend), ...) для user.ltx и ключа перезапуска."""
        return tuple((it.entry, it.value(), it.depend) for it in self.gfx_items(profile) if it.value() != "")

    def env(self):
        return {"weather": self.weather, "time": float(self.time), "time_factor": 0.0}


def fill_gfx(settings, profile, items):
    """Заполнить настройки графики версии из списка gfx.load(); уже заданные пользователем значения сохраняются."""
    old = {it.entry: it.value() for it in settings.gfx_items(profile)}
    _quiet[0] += 1
    try:
        for i in reversed(range(len(settings.gfx))):
            if settings.gfx[i].profile == profile:
                settings.gfx.remove(i)
        for d in items:
            it = settings.gfx.add()
            it.profile = profile
            for k in ("entry", "label", "kind", "widget", "group", "depend"):
                setattr(it, k, str(d.get(k, "")))
            it.tokens = "\n".join(d.get("tokens", []))
            v = old.get(d["entry"], d.get("value", ""))
            if it.kind in ("float", "int"):
                it.vmin, it.vmax = float(d.get("min", 0.0)), float(d.get("max", 1.0))
                try:
                    it.value_f = float(v)
                except ValueError:
                    it.value_f = it.vmin
            elif it.kind == "bool":
                it.value_b = str(v).lower() in ("on", "1", "true")
            elif it.kind == "token" and v in d.get("tokens", []):
                it.value_s = v
    finally:
        _quiet[0] -= 1


def register():
    bpy.utils.register_class(XRB_GfxItem)
    bpy.utils.register_class(XRB_SceneSettings)
    bpy.types.Scene.xrb = PointerProperty(type=XRB_SceneSettings)


def unregister():
    del bpy.types.Scene.xrb
    bpy.utils.unregister_class(XRB_SceneSettings)
    bpy.utils.unregister_class(XRB_GfxItem)
