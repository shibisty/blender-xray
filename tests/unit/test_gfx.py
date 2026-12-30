"""gfx: пункты меню графики игры (ui_mm_opt.xml), подписи (ui_st_mm.xml), значения у хоста (cvar)."""
import unittest

from helpers import addon_module, fake_host

gfx = addon_module("gfx")
client = addon_module("client")

XML = """<w>
<!-- <options_item entry="commented" group="mm_opt_video"/> -->
<tab_video>
  <cap_renderer><text>ui_mm_renderer</text></cap_renderer>
  <list_renderer><options_item entry="renderer" group="mm_opt_video" depend="restart"/></list_renderer>
  <cap_gamma x="1"><text r="1" font="f">ui_mm_gamma</text></cap_gamma>
  <track_gamma step="0.1"><options_item entry="rs_c_gamma" group="mm_opt_video" depend="runtime"/></track_gamma>
  <check_r2_sun><texture>t</texture><options_item entry="r2_sun" group="mm_opt_video"/></check_r2_sun>
</tab_video>
<video_adv>
  <cap_q><text>ui_mm_sun_quality</text></cap_q>
  <combo_q list_length="3"><options_item entry="r2_sun_quality" group="mm_opt_video" depend="vid"/></combo_q>
  <cap_ao><text>ui_mm_ao</text></cap_ao>
  <radio_tab_ao radio="1"><options_item entry="r2_ssao_mode" group="mm_opt_video" depend="restart"/></radio_tab_ao>
  <track_snd><options_item entry="snd_volume_eff" group="mm_opt_sound"/></track_snd>
</video_adv></w>"""

STRINGS = """<string_table>
<string id="ui_mm_gamma"><text>Гамма</text></string>
<string id="ui_mm_sun_quality">
    <text>Качество
      солнца</text>
</string></string_table>"""


class ParseTest(unittest.TestCase):
    def test_options(self):
        items = gfx.parse_options(XML.encode("cp1251"))
        self.assertEqual([i["entry"] for i in items], ["rs_c_gamma", "r2_sun", "r2_sun_quality", "r2_ssao_mode"])
        by = {i["entry"]: i for i in items}
        self.assertEqual(by["rs_c_gamma"]["widget"], "track")
        self.assertEqual(by["rs_c_gamma"]["caption"], "ui_mm_gamma")
        self.assertEqual(by["r2_sun"]["widget"], "check")
        self.assertEqual(by["r2_sun_quality"]["widget"], "list")         # combo_*
        self.assertEqual(by["r2_ssao_mode"]["widget"], "list")           # radio_*
        self.assertEqual(by["r2_sun_quality"]["depend"], "vid")
        self.assertEqual(by["r2_sun_quality"]["group"], "mm_opt_video")

    def test_strings(self):
        s = gfx.parse_strings(STRINGS.encode("cp1251"))
        self.assertEqual(s["ui_mm_gamma"], "Гамма")
        self.assertEqual(s["ui_mm_sun_quality"], "Качество солнца")

    def test_info(self):
        self.assertEqual(gfx.parse_info("float", "float value in range [0.500,1.500]"), (0.5, 1.5))
        self.assertEqual(gfx.parse_info("int", "integer value in range [0,4]"), (0, 4))
        self.assertEqual(gfx.parse_info("float", "?"), (0.0, 1.0))

    def test_console_value(self):
        self.assertEqual(gfx.console_value("bool", True), "on")
        self.assertEqual(gfx.console_value("bool", "off"), "off")
        self.assertEqual(gfx.console_value("float", 0.5), "0.5")
        self.assertEqual(gfx.console_value("float", 2.0), "2")
        self.assertEqual(gfx.console_value("int", 2.6), "3")

    def test_lang_dirs(self):
        self.assertEqual(gfx.lang_dirs("ru_RU"), ["rus", "eng"])
        self.assertEqual(gfx.lang_dirs("en_US"), ["eng", "rus"])
        self.assertEqual(gfx.lang_dirs("de_DE"), ["ger", "eng", "rus"])


class LoadTest(unittest.TestCase):
    def setUp(self):
        self.port, self.state, self._stop = fake_host()
        self.cli = client.connect(self.port, wait=5)
        pad = "<!--" + "x" * 15000 + "-->"                     # больше одного куска file (6000 байт)
        self.state["files"] = {"ui\\ui_mm_opt.xml": (pad + XML).encode("cp1251"),
                               "text\\rus\\ui_st_mm.xml": STRINGS.encode("cp1251")}
        self.state["cvars"] = {
            "rs_c_gamma": {"kind": "float", "status": "1.0", "info": "float value in range [0.500,1.500]"},
            "r2_sun": {"kind": "bool", "status": "on", "info": ""},
            "r2_sun_quality": {"kind": "token", "status": "st_opt_low", "info": "",
                               "tokens": ["st_opt_low", "st_opt_medium", "st_opt_high"]},
        }

    def tearDown(self):
        self.cli.close()
        self._stop()

    def test_load(self):
        items = gfx.load(self.cli, "ru_RU")
        self.assertEqual([i["entry"] for i in items], ["rs_c_gamma", "r2_sun", "r2_sun_quality"])   # r2_ssao_mode нет в консоли
        g, s, q = items
        self.assertEqual((g["label"], g["kind"], g["min"], g["max"], g["value"]), ("Гамма", "float", 0.5, 1.5, "1.0"))
        self.assertEqual(s["label"], "r2_sun")                   # нет строки — имя команды
        self.assertEqual(q["tokens"], ["st_opt_low", "st_opt_medium", "st_opt_high"])
        self.assertEqual(q["label"], "Качество солнца")

    def test_builtin(self):
        """Билд 2002 года без меню графики: ползунки добавляет мост; если хост их не знает — список пуст."""
        self.state["files"] = {}
        self.assertEqual(gfx.load(self.cli, "ru_RU", "no-1105"), [])
        self.state["cvars"]["xrb_blur"] = {"kind": "float", "status": "0.00000", "info": "float value in range [0.000,1.000]"}
        items = gfx.load(self.cli, "ru_RU", "no-1105")
        self.assertEqual([(i["entry"], i["label"], i["min"], i["max"]) for i in items],
                         [("xrb_blur", "Post-process: blur", 0.0, 1.0)])
        self.assertEqual(gfx.load(self.cli, "ru_RU", "no-1125"), items)
        self.assertEqual(gfx.load(self.cli, "ru_RU", "no-1102"), [])

    def test_read_file_missing(self):
        self.assertIsNone(gfx.read_file(self.cli, "nope.xml"))


if __name__ == "__main__":
    unittest.main()
