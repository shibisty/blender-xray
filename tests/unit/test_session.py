"""session: сессия с поддельным хостом в режиме attach — уровень, кадры вьюпорта, F12."""
import unittest

from helpers import addon_module, cmds, fake_host, wait_for

session = addon_module("session")


def config(port, level="xrb_fake"):
    c = session.HostConfig()
    c.mode = "attach"
    c.port = port
    c.level = level
    return c


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.port, self.state, self._stop = fake_host()
        self.s = session.Session(config(self.port))

    def tearDown(self):
        self.s.stop()
        self._stop()

    def ready(self):
        self.s.start()
        self.assertTrue(wait_for(lambda: self.s.state in (self.s.READY, self.s.ERROR), 10), self.s.state)
        self.assertEqual(self.s.state, self.s.READY, self.s.message)

    def test_start_loads_level(self):
        self.ready()
        self.assertEqual(self.s.loaded_level, "xrb_fake")
        self.assertEqual([m["level"] for m in cmds(self.state, "stage")], ["xrb_fake"])

    def test_viewport_frame(self):
        self.ready()
        cam = {"pos": [0, 2, -5], "dir": [0, 0, 1], "up": [0, 1, 0], "fov": 60, "near": 0.1, "far": 100}
        self.s.request_view(80, 40, cam)
        self.assertTrue(wait_for(lambda: self.s.poll_frame() is not None, 5))
        w, h, mv = self.s.poll_frame()
        self.assertEqual((w, h, len(mv)), (80, 40, 80 * 40 * 4))
        del mv
        self.s.release_frame()
        self.assertEqual(cmds(self.state, "camera")[-1]["pos"], [0, 2, -5])

    def test_render_still(self):
        self.ready()
        cam = {"pos": [1, 2, 3], "dir": [0, 0, 1], "up": [0, 1, 0], "fov": 50, "near": 0.1, "far": 100}
        w, h, data = self.s.render_still(48, 24, cam, settle=3, env={"weather": "default", "time": 12.0})
        self.assertEqual((w, h, len(data)), (48, 24, 48 * 24 * 16))
        f = cmds(self.state, "frame")[-1]
        self.assertEqual((f["w"], f["h"], f["settle"]), (48, 24, 3))
        self.assertEqual(cmds(self.state, "env")[-1]["weather"], "default")

    def test_error_message_is_translatable(self):
        orig = session.client.connect
        session.client.connect = lambda port, wait=0, process=None: orig(port, wait=0.3, process=process)
        s = session.Session(config(1))
        s.start()
        try:
            self.assertTrue(wait_for(lambda: s.state == s.ERROR, 5), s.state)
            fmt, args = s.msg
            self.assertEqual(fmt, "can't connect to host on port %d: %s")
            self.assertEqual(args[0], 1)
        finally:
            session.client.connect = orig
            s.stop()

    def test_config_key_restarts_on_stage(self):
        a, b = config(1, "xrb_scene"), config(1, "l01_escape")
        self.assertNotEqual(a.key(), b.key())               # подставка пишется до запуска — смена = перезапуск
        c, d = config(1, "l01_escape"), config(1, "l02_garbage")
        self.assertEqual(c.key(), d.key())                  # обычный уровень меняется без перезапуска

    def test_gfx_in_user_ltx_and_restart_key(self):
        a, b = session.HostConfig(), session.HostConfig()
        a.gfx = (("r2_sun", "on", ""), ("r2_ssao", "st_opt_high", "restart"))
        b.gfx = (("r2_sun", "off", ""), ("r2_ssao", "st_opt_high", "restart"))
        self.assertIn("r2_sun on\n", session.user_ltx(a))
        self.assertIn("r2_ssao st_opt_high\n", session.user_ltx(a))
        self.assertEqual(a.key(), b.key())                  # runtime-настройка — без перезапуска
        b.gfx = (("r2_sun", "on", ""), ("r2_ssao", "st_opt_low", "restart"))
        self.assertNotEqual(a.key(), b.key())               # restart — перезапуск с новым user.ltx


if __name__ == "__main__":
    unittest.main()
