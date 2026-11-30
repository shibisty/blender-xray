"""Настройки аддона: где лежит хост каждой версии движка и игра к нему."""
import os

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

from . import i18n

ADDON_ID = __package__


class XRB_Preferences(bpy.types.AddonPreferences):
    bl_idname = ADDON_ID

    soc_exe: StringProperty(
        name="SoC 1.0 host",
        description="xrEngine.exe in runtime/soc-1.0/bin made by build.bat (next to it: the bridge xrGame.dll and the R1/R2 renderers)",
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
        col.prop(self, "show_window")
        col.prop(self, "extra_args")


def get(context=None):
    context = context or bpy.context
    return context.preferences.addons[ADDON_ID].preferences
