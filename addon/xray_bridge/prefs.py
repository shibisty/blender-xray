"""Настройки аддона: где лежит хост каждой версии движка и игра к нему."""
import os

import bpy
from bpy.props import BoolProperty, EnumProperty, IntProperty, StringProperty

ADDON_ID = __package__


class XRB_Preferences(bpy.types.AddonPreferences):
    bl_idname = ADDON_ID

    soc_exe: StringProperty(
        name="Хост ТЧ 1.0",
        description="runtime\\soc-1.0\\bin\\xrEngine.exe из build.bat (рядом — xrGame.dll моста и рендеры R1/R2)",
        subtype="FILE_PATH")
    soc_game_root: StringProperty(
        name="Игра ТЧ (необязательно)",
        description="Каталог игры ТЧ с fsgame.ltx — взять её текстуры и уровни. Пусто — только ресурсы из исходников",
        subtype="DIR_PATH")
    soc_appdata: StringProperty(
        name="Данные хоста",
        description="Только с игрой: свой $app_data_root$ хоста (user.ltx, логи), путь без пробелов. "
                    "Пусто — каталог xrb_appdata рядом с xrEngine.exe",
        subtype="DIR_PATH")
    mode: EnumProperty(
        name="Хост",
        items=[("launch", "Запускать", "Аддон сам запускает и закрывает хост"),
               ("attach", "Подключаться", "Хост уже запущен (отладка, tools/fake_host.py)")],
        default="launch")
    port: IntProperty(name="Порт", default=47001, min=1024, max=65535)
    show_window: BoolProperty(name="Показывать окно движка", description="Ключ -xrb_show: для отладки", default=False)
    extra_args: StringProperty(name="Доп. ключи", description="Дополнительные ключи командной строки движка")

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
        box.label(text="X-Ray 1.0 — Тень Чернобыля (R1, R2)")
        box.prop(self, "soc_exe")
        box.prop(self, "soc_game_root")
        box.prop(self, "soc_appdata")
        r = box.row()
        r.label(text="Сейчас: " + self.appdata())
        col.prop(self, "show_window")
        col.prop(self, "extra_args")


def get(context=None):
    context = context or bpy.context
    return context.preferences.addons[ADDON_ID].preferences
