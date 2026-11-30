"""Регистрация аддона в Blender: движок рендера, панели ламп, свойства сцены, переводы."""
import unittest

import bpy

from helpers import addon_module

pkg = addon_module("engine") and __import__("xray_bridge")
engine = addon_module("engine")
i18n = addon_module("i18n")


def setUpModule():
    pkg.register()


def tearDownModule():
    pkg.unregister()


class AddonTest(unittest.TestCase):
    def test_render_engine_selectable(self):
        bpy.context.scene.render.engine = engine.ENGINE_ID
        self.assertEqual(bpy.context.scene.render.engine, engine.ENGINE_ID)

    def test_scene_settings(self):
        s = bpy.context.scene.xrb
        self.assertEqual(s.renderer, "r2")
        self.assertEqual(s.env(), {"weather": "default", "time": 12.0, "time_factor": 0.0})

    def test_profiles_and_renderers(self):
        s = bpy.context.scene.xrb
        s.profile = "cs-1.5"
        for r in ("r1", "r2a", "r2", "r2.5", "r3"):
            s.renderer = r
            self.assertEqual(s.renderer, r)
        s.profile = "cop-1.6"
        s.renderer = "r4"
        self.assertEqual(s.renderer, "r4")
        s.profile, s.renderer = "soc-1.0", "r2"

    def test_host_paths_per_profile(self):
        import os
        import types
        prefs = addon_module("prefs")
        soc = os.path.join(os.sep, "x", "runtime", "soc-1.0", "bin", "xrEngine.exe")
        p = types.SimpleNamespace(soc_exe=soc, cs_exe="")
        exe_for = prefs.XRB_Preferences.exe_for
        self.assertEqual(exe_for(p, "soc-1.0"), soc)
        self.assertEqual(exe_for(p, "cs-1.5"), os.path.join(os.sep, "x", "runtime", "cs-1.5", "bin", "xrEngine.exe"))
        self.assertEqual(exe_for(p, "cop-1.6"), os.path.join(os.sep, "x", "runtime", "cop-1.6", "bin", "xrEngine.exe"))
        p.cs_exe = os.path.join(os.sep, "y", "cs.exe")
        self.assertEqual(exe_for(p, "cs-1.5"), p.cs_exe)

    def test_light_and_camera_panels(self):
        for name in ("DATA_PT_EEVEE_light", "DATA_PT_spot", "DATA_PT_camera", "RENDER_PT_format"):
            cls = getattr(bpy.types, name, None)
            if cls is None:
                continue                                  # панель переименована в этой версии Blender
            self.assertIn(engine.ENGINE_ID, cls.COMPAT_ENGINES, name)

    def test_translation_registered(self):
        prefs = bpy.context.preferences.view
        if not bpy.app.build_options.international:
            self.skipTest("Blender без переводов")
        old = (prefs.language, prefs.use_translate_interface)
        try:
            prefs.language = "ru_RU"
            prefs.use_translate_interface = True
            got = bpy.app.translations.pgettext_iface("Viewport scale")
            if got == "Viewport scale" and bpy.app.translations.locale != "ru_RU":
                self.skipTest("локаль ru_RU недоступна в этой сборке")
            self.assertEqual(got, "Масштаб вьюпорта")
            self.assertEqual(i18n.tr("loading level %s…", "l01"), "загрузка уровня l01…")
        finally:
            prefs.language, prefs.use_translate_interface = old


if __name__ == "__main__":
    unittest.main()
