"""X-Ray Bridge: вьюпорт и рендер Blender через оригинальные рендеры движка X-Ray (музей версий).

Первый экспонат — X-Ray 1.0 (S.T.A.L.K.E.R.: Тень Чернобыля), рендеры R1 и R2 (DX9).
Протокол — doc/protocol.md, хост — hosts/soc-1.0.
"""
import bpy

from . import engine, i18n, prefs, props, ui


def register():
    i18n.register()
    bpy.utils.register_class(prefs.XRB_Preferences)
    props.register()
    engine.register()
    ui.register()


def unregister():
    ui.unregister()
    engine.unregister()
    props.unregister()
    bpy.utils.unregister_class(prefs.XRB_Preferences)
    i18n.unregister()
