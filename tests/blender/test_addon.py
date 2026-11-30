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
