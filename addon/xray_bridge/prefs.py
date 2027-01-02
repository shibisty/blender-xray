"""Настройки аддона: где лежит хост каждой версии движка и игра к нему."""
import os

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from . import i18n, session

ADDON_ID = __package__


class XRB_Preferences(bpy.types.AddonPreferences):
    bl_idname = ADDON_ID

    soc_exe: StringProperty(
        name="SoC 1.0 host",
        description="xrEngine.exe in runtime/soc-1.0/bin made by build.bat (next to it: the bridge xrGame.dll and the R1/R2 renderers)",
        subtype="FILE_PATH")
    cs_exe: StringProperty(
        name="CS 1.5 host",
        description="xrEngine.exe in runtime/cs-1.5/bin made by build.bat (resources come from the archives of the "
                    "installed game). Empty: next to the SoC host",
        subtype="FILE_PATH")
    cop_exe: StringProperty(
        name="CoP 1.6 host",
        description="xrEngine.exe in runtime/cop-1.6/bin made by build.bat (game resources plus the original "
                    "1.6.02 shaders). Empty: next to the SoC host",
        subtype="FILE_PATH")
    oxr_exe: StringProperty(
        name="OpenXRay host",
        description="xrEngine.exe in runtime/openxray/bin made by build.bat -Exhibit openxray (x64; uses the CoP "
                    "exhibit's game data). Empty: next to the SoC host",
        subtype="FILE_PATH")
    la_exe: StringProperty(
        name="Lost Alpha host",
        description="XR_3DA.exe in runtime/lost-alpha/bin made by build.bat -Exhibit lost-alpha (resources come from "
                    "the archives of the installed game). Empty: next to the SoC host",
        subtype="FILE_PATH")
    ladc_exe: StringProperty(
        name="Lost Alpha DC host",
        description="XR_3DA.exe in runtime/lost-alpha-dc/bin made by build.bat -Exhibit lost-alpha-dc (resources come "
                    "from the installed Developer's Cut). Empty: next to the SoC host",
        subtype="FILE_PATH")
    ixr_exe: StringProperty(
        name="IX-Ray host",
        description="xrEngine.exe in runtime/ixray-1.6/bin made by build.bat -Exhibit ixray-1.6 (x64; Call of "
                    "Pripyat resources). Empty: next to the SoC host",
        subtype="FILE_PATH")
    ogsr_soc_exe: StringProperty(
        name="OGSR (SoC) host",
        description="xrEngine.exe in runtime/ogsr-soc/bin made by build.bat -Exhibit ogsr-soc (x64; Shadow of "
                    "Chernobyl resources). Empty: next to the SoC host",
        subtype="FILE_PATH")
    ogsr_cop_exe: StringProperty(
        name="OGSR (CoP) host",
        description="xrEngine.exe in runtime/ogsr-cop/bin made by build.bat -Exhibit ogsr-cop (x64; Call of "
                    "Pripyat resources). Empty: next to the SoC host",
        subtype="FILE_PATH")
    mono_exe: StringProperty(
        name="X-Ray Monolith host",
        description="AnomalyDX11.exe in runtime/monolith/bin made by build.bat -Exhibit monolith (x64; resources come "
                    "from the installed Anomaly 1.5.3). Empty: next to the SoC host",
        subtype="FILE_PATH")
    fs_exe: StringProperty(
        name="funnystalker host",
        description="xrBridge.exe in runtime/funnystalker/bin made by build.bat -Exhibit funnystalker (x64; Call of "
                    "Pripyat resources, a video card with DXR). Empty: next to the SoC host",
        subtype="FILE_PATH")
    olr_exe: StringProperty(
        name="OLR host",
        description="XR_3DA.exe in runtime/olr-3.0/bin made by build.bat -Exhibit olr-3.0 (resources come from the "
                    "installed Oblivion Lost Remake). Empty: next to the SoC host",
        subtype="FILE_PATH")
    dev_runtime: StringProperty(
        name="Development builds",
        description="Folder with the hosts of the 2002-2006 builds (build-1097, build-1098, no-1102, no-1105, no-1125, build-1114, build-1096, no-1109, no-1121, no-1139, build-1154, no-1189, no-1212, build-1230, build-1233, build-1254, build-1265, no-1277, no-1476, no-1485, build-1465, no-1488, no-1468-apr, no-1479, no-1490-apr, build-1469, build-1472, no-1490-may, no-1468-jul, build-1475, no-1482, build-1510, build-1512, build-1537, build-1558, build-1569, build-1580, no-1595, build-1610, build-1616, build-1623, build-1629, build-1632, no-1640, no-1834, no-1844, build-1851, build-1828, build-1829, build-1834, build-1835, build-1844, build-1849, no-1849, no-1828, no-1840, no-1853, build-1833, build-1834-may, no-1835, build-1842, build-1850, no-1841, build-1865, build-1893, build-1902, build-1911, build-1917, build-1925, build-1935, build-1936, build-1964, build-1971, build-1994, build-2008, build-2212, build-2218, no-2194, no-2205-feb, no-2205-mar, build-2205, build-2215, build-2217, build-2232, no-2246, no-2265, build-2307, no-2365, no-2566, no-2562, build-2571, build-2559, build-2588, build-2590) "
                    "made by build.bat -Exhibit <build>. Empty: next to the SoC host",
        subtype="DIR_PATH")
    xr2_exe: StringProperty(
        name="X-Ray 2.0 host",
        description="xrb-xray2.exe in runtime/xray-2.0/xr2-dsgn/build/x64 made by build.bat -Exhibit xray-2.0 "
                    "(resources come from the archive of the 2011 prototype). Empty: next to the SoC host",
        subtype="FILE_PATH")
    soc_game_root: StringProperty(
        name="SoC game (optional)",
        description="SoC game folder with fsgame.ltx, to use its textures and levels. Empty: only the resources from the sources",
        subtype="DIR_PATH")
    soc_appdata: StringProperty(
        name="Host data",
        description="Only with a game: the host's own $app_data_root$ (user.ltx, logs), a path without spaces. "
                    "Empty: xrb_appdata next to xrEngine.exe",
        subtype="DIR_PATH")
    mode: EnumProperty(
        name="Host",
        items=[("launch", "Launch", "The add-on starts and closes the host itself"),
               ("attach", "Attach", "The host is already running (debugging, tools/fake_host.py)")],
        default="launch")
    port: IntProperty(name="Port", default=47001, min=1024, max=65535)
    show_window: BoolProperty(name="Show engine window", description="The -xrb_show switch, for debugging", default=False)
    extra_args: StringProperty(name="Extra arguments", description="Additional engine command-line switches")

    def exe_for(self, profile):
        """Хост экспоната; ЧН без своего пути — рядом с хостом ТЧ (runtime\\cs-1.5 рядом с runtime\\soc-1.0)."""
        own = {"cs-1.5": self.cs_exe, "cop-1.6": getattr(self, "cop_exe", ""), "openxray": getattr(self, "oxr_exe", ""),
               "lost-alpha": getattr(self, "la_exe", ""), "lost-alpha-dc": getattr(self, "ladc_exe", ""),
               "ixray-1.6": getattr(self, "ixr_exe", ""), "olr-3.0": getattr(self, "olr_exe", ""),
               "ogsr-soc": getattr(self, "ogsr_soc_exe", ""), "ogsr-cop": getattr(self, "ogsr_cop_exe", ""),
               "monolith": getattr(self, "mono_exe", ""), "funnystalker": getattr(self, "fs_exe", ""),
               "xray-2.0": getattr(self, "xr2_exe", "")}
        if profile in session.DEV_BUILDS:           # все билды — в одном каталоге: <каталог>\\<билд>\\bin\\XR_3DA.exe
            top = bpy.path.abspath(getattr(self, "dev_runtime", ""))
            if not top and self.soc_exe:
                top = os.path.join(os.path.dirname(bpy.path.abspath(self.soc_exe)), "..", "..")
            return os.path.normpath(os.path.join(top, profile, "bin", session.EXE_NAMES[profile])) if top else ""
        if profile in own:
            if own[profile]:
                return bpy.path.abspath(own[profile])
            soc = bpy.path.abspath(self.soc_exe)
            if soc and profile == "xray-2.0":       # раскладка прототипа: xr2-dsgn\build\x64
                return os.path.normpath(os.path.join(os.path.dirname(soc), "..", "..", profile, "xr2-dsgn", "build",
                                                     "x64", session.EXE_NAMES[profile]))
            if soc:
                return os.path.normpath(os.path.join(os.path.dirname(soc), "..", "..", profile, "bin",
                                                     session.EXE_NAMES.get(profile, "xrEngine.exe")))
            return ""
        return bpy.path.abspath(self.soc_exe)

    def appdata(self):
        if self.soc_appdata:
            return os.path.normpath(bpy.path.abspath(self.soc_appdata))
        exe = bpy.path.abspath(self.soc_exe)
        return os.path.normpath(os.path.join(os.path.dirname(exe), "xrb_appdata")) if exe else ""

    def draw(self, context):
        col = self.layout.column()
        col.prop(self, "mode")
        col.prop(self, "port")
        box = col.box()
        box.label(text="X-Ray 1.0: Shadow of Chernobyl (R1, R2)")
        box.prop(self, "soc_exe")
        box.prop(self, "soc_game_root")
        box.prop(self, "soc_appdata")
        r = box.row()
        r.label(text=i18n.tr("Current: %s", self.appdata()), translate=False)
        box = col.box()
        box.label(text="X-Ray 1.5: Clear Sky (R1, R2, R2.5, R3)")
        box.prop(self, "cs_exe")
        if not self.cs_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("cs-1.5")), translate=False)
        box = col.box()
        box.label(text="X-Ray 1.6: Call of Pripyat (R1, R2, R2.5, R3, R4)")
        box.prop(self, "cop_exe")
        if not self.cop_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("cop-1.6")), translate=False)
        box = col.box()
        box.label(text="OpenXRay: xray-16 dev, x64 (R2a-R4 on DX11, OpenGL)")
        box.prop(self, "oxr_exe")
        if not self.oxr_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("openxray")), translate=False)
        box = col.box()
        box.label(text="Lost Alpha: engine of 2014 on X-Ray 1.0 (R1, R2, R3)")
        box.prop(self, "la_exe")
        if not self.la_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("lost-alpha")), translate=False)
        box = col.box()
        box.label(text="Lost Alpha DC: Developer's Cut engine 1.4007 (R1, R2, R3, R4)")
        box.prop(self, "ladc_exe")
        if not self.ladc_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("lost-alpha-dc")), translate=False)
        box = col.box()
        box.label(text="IX-Ray 1.6: x64 engine on Call of Pripyat (R1, R2, R4)")
        box.prop(self, "ixr_exe")
        if not self.ixr_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("ixray-1.6")), translate=False)
        box = col.box()
        box.label(text="OGSR Engine: x64 engine on Shadow of Chernobyl and Call of Pripyat (R4)")
        box.prop(self, "ogsr_soc_exe")
        if not self.ogsr_soc_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("ogsr-soc")), translate=False)
        box.prop(self, "ogsr_cop_exe")
        if not self.ogsr_cop_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("ogsr-cop")), translate=False)
        box = col.box()
        box.label(text="X-Ray Monolith: the S.T.A.L.K.E.R. Anomaly 1.5.3 engine, x64 (R4)")
        box.prop(self, "mono_exe")
        if not self.mono_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("monolith")), translate=False)
        box = col.box()
        box.label(text="funnystalker: xray-1.7 with RendererNG, path tracing, x64 (DX12)")
        box.prop(self, "fs_exe")
        if not self.fs_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("funnystalker")), translate=False)
        box = col.box()
        box.label(text="Oblivion Lost Remake: OLR engine on X-Ray 1.0 (R1, R2)")
        box.prop(self, "olr_exe")
        if not self.olr_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("olr-3.0")), translate=False)
        box = col.box()
        box.label(text="S.T.A.L.K.E.R. development builds, 2002 (DX8)")
        box.prop(self, "dev_runtime")
        if not self.dev_runtime:
            exe = self.exe_for(session.DEV_BUILDS[0])
            box.label(text=i18n.tr("Current: %s", os.path.normpath(os.path.join(exe, "..", "..", "..")) if exe else ""),
                      translate=False)
        box = col.box()
        box.label(text="X-Ray 2.0: S.T.A.L.K.E.R. 2 prototype, 2011 (DX11)")
        box.prop(self, "xr2_exe")
        if not self.xr2_exe:
            box.label(text=i18n.tr("Current: %s", self.exe_for("xray-2.0")), translate=False)
        col.prop(self, "show_window")
        col.prop(self, "extra_args")


def get(context=None):
    context = context or bpy.context
    return context.preferences.addons[ADDON_ID].preferences
