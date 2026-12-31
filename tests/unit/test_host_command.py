"""session.host_command: как запускается хост каждого экспоната (без запуска процесса)."""
import os
import tempfile
import unittest

from helpers import addon_module

session = addon_module("session")
client = addon_module("client")


def runtime(tmp, profile):
    """runtime\\<профиль>\\bin\\xrEngine.exe (LA: XR_3DA.exe) + fsgame.ltx, как раскладывает build.ps1."""
    root = os.path.join(tmp, "runtime", profile)
    os.makedirs(os.path.join(root, "bin"))
    exe = os.path.join(root, "bin", session.EXE_NAMES.get(profile, "xrEngine.exe"))
    open(exe, "wb").close()
    open(os.path.join(root, "fsgame.ltx"), "w").close()
    return root, exe


def cfg(profile, exe, renderer):
    c = session.HostConfig()
    c.profile, c.exe, c.renderer = profile, exe, renderer
    return c


class HostCommandTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_soc_r2_switch(self):
        root, exe = runtime(self.tmp.name, "soc-1.0")
        args, cwd, appdata = session.host_command(cfg("soc-1.0", exe, "r2"), 47010)
        self.assertEqual(args[:3], [exe, "-xrb_port", "47010"])
        self.assertIn("-r2", args)
        self.assertEqual(cwd, root)
        self.assertEqual(appdata, os.path.join(root, "appdata"))

    def test_cs_renderer_only_from_user_ltx(self):
        root, exe = runtime(self.tmp.name, "cs-1.5")
        for r in ("r1", "r2a", "r2", "r2.5", "r3"):
            c = cfg("cs-1.5", exe, r)
            args, cwd, _ = session.host_command(c, 47011)
            self.assertFalse([a for a in args if a.startswith("-r2")], r)      # ЧН: ключей -r2 нет
            self.assertEqual(cwd, root)
            self.assertIn("renderer renderer_%s\n" % r, session.user_ltx(c))

    def test_cop_renderers(self):
        root, exe = runtime(self.tmp.name, "cop-1.6")
        for r in ("r1", "r2a", "r2", "r2.5", "r3", "r4"):
            c = cfg("cop-1.6", exe, r)
            args, cwd, _ = session.host_command(c, 47016)
            self.assertFalse([a for a in args if a.startswith("-r2")], r)
            self.assertEqual(cwd, root)
            self.assertIn("renderer renderer_%s\n" % r, session.user_ltx(c))
        with self.assertRaises(client.XrbError):
            session.host_command(cfg("cs-1.5", exe, "r4"), 47017)      # R4 только с ЗП

    def test_openxray(self):
        """OpenXRay: R1 нет, есть OpenGL; без заставки и без кэша CDB; не ставит паузу без фокуса (окно скрыто)."""
        root, exe = runtime(self.tmp.name, "openxray")
        for r in ("r2a", "r2", "r2.5", "r3", "r4", "rgl"):
            c = cfg("openxray", exe, r)
            args, cwd, appdata = session.host_command(c, 47018)
            self.assertEqual(cwd, root)
            self.assertEqual(appdata, os.path.join(root, "appdata"))
            self.assertIn("-nosplash", args)
            self.assertIn("-no_cdb_cache", args)
            ltx = session.user_ltx(c)
            self.assertIn("renderer renderer_%s\n" % r, ltx)
            self.assertIn("rs_always_active on\n", ltx)
        with self.assertRaises(client.XrbError):
            session.host_command(cfg("openxray", exe, "r1"), 47019)   # R1 в OpenXRay убран
        self.assertNotIn("-nosplash", session.host_command(cfg("cop-1.6", exe, "r4"), 47020)[0])

    def test_lost_alpha(self):
        """Lost Alpha: XR_3DA.exe, рендер — консольной командой (как ЧН), R2.5 и R4 нет."""
        root, exe = runtime(self.tmp.name, "lost-alpha")
        self.assertTrue(exe.endswith("XR_3DA.exe"))
        for r in ("r1", "r2a", "r2", "r3"):
            c = cfg("lost-alpha", exe, r)
            args, cwd, appdata = session.host_command(c, 47021)
            self.assertEqual(cwd, root)
            self.assertEqual(appdata, os.path.join(root, "appdata"))
            self.assertNotIn("-r2", args)
            self.assertNotIn("-nosplash", args)
            self.assertIn("renderer renderer_%s\n" % r, session.user_ltx(c))
        for r in ("r2.5", "r4", "rgl"):
            with self.assertRaises(client.XrbError):
                session.host_command(cfg("lost-alpha", exe, r), 47022)

    def test_olr(self):
        """OLR: XR_3DA.exe, R2 ключом командной строки, как у ТЧ."""
        root, exe = runtime(self.tmp.name, "olr-3.0")
        self.assertTrue(exe.endswith("XR_3DA.exe"))
        for r, flag in (("r1", None), ("r2a", "-r2a"), ("r2", "-r2")):
            args, cwd, appdata = session.host_command(cfg("olr-3.0", exe, r), 47031)
            self.assertEqual(cwd, root)
            self.assertEqual(appdata, os.path.join(root, "appdata"))
            if flag:
                self.assertIn(flag, args)
            else:
                self.assertFalse([a for a in args if a.startswith("-r2")])
        for r in ("r2.5", "r3", "r4"):
            with self.assertRaises(client.XrbError):
                session.host_command(cfg("olr-3.0", exe, r), 47032)

    def test_ogsr(self):
        """OGSR (ТЧ и ЗП): только R4; user.ltx — ключом -ltx (своё имя у OGSR — user_ogsr.ltx); рисует и без фокуса."""
        for profile, port in (("ogsr-soc", 47033), ("ogsr-cop", 47035)):
            root, exe = runtime(self.tmp.name, profile)
            c = cfg(profile, exe, "r4")
            args, cwd, appdata = session.host_command(c, port)
            self.assertEqual(cwd, root)
            self.assertEqual(appdata, os.path.join(root, "appdata"))
            self.assertEqual(args[args.index("-ltx") + 1], "user.ltx")
            self.assertNotIn("-r2", args)
            self.assertIn("rs_always_active on\n", session.user_ltx(c))
            for r in ("r1", "r2", "r3"):
                with self.assertRaises(client.XrbError):
                    session.host_command(cfg(profile, exe, r), port + 1)
        self.assertNotIn("-ltx", session.host_command(cfg("ixray-1.6", runtime(self.tmp.name, "ixray-1.6")[1], "r4"), 47037)[0])

    def test_monolith(self):
        """X-Ray Monolith: bin\\AnomalyDX11.exe, только R4; окно — rs_screenmode windowed, без ключа -ltx."""
        root, exe = runtime(self.tmp.name, "monolith")
        self.assertEqual(os.path.basename(exe), "AnomalyDX11.exe")
        c = cfg("monolith", exe, "r4")
        args, cwd, appdata = session.host_command(c, 47038)
        self.assertEqual(cwd, root)
        self.assertEqual(appdata, os.path.join(root, "appdata"))
        self.assertNotIn("-ltx", args)
        self.assertIn("rs_screenmode windowed\n", session.user_ltx(c))
        for r in ("r1", "r2", "r3"):
            with self.assertRaises(client.XrbError):
                session.host_command(cfg("monolith", exe, r), 47039)

    def test_funnystalker(self):
        """funnystalker: bin\\xrBridge.exe, один рендер — RendererNG; рисует и без фокуса; без ключей чужих движков."""
        root, exe = runtime(self.tmp.name, "funnystalker")
        self.assertEqual(os.path.basename(exe), "xrBridge.exe")
        c = cfg("funnystalker", exe, "rng")
        args, cwd, appdata = session.host_command(c, 47043)
        self.assertEqual(cwd, root)
        self.assertEqual(appdata, os.path.join(root, "appdata"))
        self.assertNotIn("-ltx", args)
        self.assertIn("rs_always_active on\n", session.user_ltx(c))
        self.assertIn("funnystalker", session.PATH_TRACED)
        with self.assertRaises(client.XrbError):
            session.host_command(cfg("funnystalker", exe, "r4"), 47044)

    def test_dev_build(self):
        """Билды разработки: bin\\XR_3DA.exe, рабочий каталог — game с system.ltx, там же user.ltx; подставку собирает хост."""
        for name in session.DEV_BUILDS:
            with self.subTest(name):
                root, exe = runtime(self.tmp.name, name)
                c = cfg(name, exe, "r1")
                with self.assertRaises(client.XrbError):                # нет ресурсов билда
                    session.host_command(c, 47045)
                game = os.path.join(root, "game")
                os.makedirs(game)
                open(os.path.join(game, "system.ltx"), "w").close()
                args, cwd, appdata = session.host_command(c, 47045)
                external = ["-external"] if name == "build-1465" else []        # ресурсы рядом, а не на сервере GSC
                self.assertEqual(args, [exe, "-q", "-xrb_port", "47045"] + external)
                self.assertEqual((cwd, appdata), (game, game))
                self.assertNotIn("renderer", session.user_ltx(c))       # рендер один, команды renderer в консоли нет
                self.assertIn("vid_mode 640x480\n", session.user_ltx(c))
                self.assertIn(name, session.PLAIN_OGF)
                self.assertIn(name, session.NO_STAGE_FILES)
                with self.assertRaises(client.XrbError):
                    session.host_command(cfg(name, exe, "r2"), 47046)

    def test_xray2(self):
        """X-Ray 2.0: раскладка прототипа (xr2-dsgn\\build\\x64, mounts), текстуры сцены — ключом -xrb_gamedata."""
        dsgn = os.path.join(self.tmp.name, "runtime", "xray-2.0", "xr2-dsgn")
        bin_dir = os.path.join(dsgn, "build", "x64")
        os.makedirs(bin_dir)
        exe = os.path.join(bin_dir, session.EXE_NAMES["xray-2.0"])
        open(exe, "wb").close()
        c = cfg("xray-2.0", exe, "dx11")
        c.gamedata = os.path.join(dsgn, "xrb_gamedata")
        with self.assertRaises(client.XrbError):                # без mounts\\resources.mount — не из build.ps1
            session.host_command(c, 47040)
        os.makedirs(os.path.join(dsgn, "mounts"))
        open(os.path.join(dsgn, "mounts", "resources.mount"), "w").close()
        args, cwd, appdata = session.host_command(c, 47041)
        self.assertEqual(args[:3], [exe, "-xrb_port", "47041"])
        self.assertEqual(args[args.index("-xrb_gamedata") + 1], c.gamedata)
        self.assertEqual(cwd, bin_dir)
        self.assertEqual(appdata, os.path.join(dsgn, "appdata"))
        with self.assertRaises(client.XrbError):
            session.host_command(cfg("xray-2.0", exe, "r4"), 47042)
        self.assertIn("xray-2.0", session.PLAIN_OGF)           # модели — обычным OGF, не жёсткой моделью ЧН/ЗП

    def test_cs_ignores_soc_game_root(self):
        root, exe = runtime(self.tmp.name, "cs-1.5")
        c = cfg("cs-1.5", exe, "r3")
        c.game_root = os.path.join(self.tmp.name, "no_such_game")
        args, cwd, _ = session.host_command(c, 47012)
        self.assertEqual(cwd, root)
        self.assertNotIn("-overlaypath", args)

    def test_renderer_not_in_profile(self):
        _, exe = runtime(self.tmp.name, "soc-1.0")
        with self.assertRaises(client.XrbError) as cm:
            session.host_command(cfg("soc-1.0", exe, "r3"), 47013)
        self.assertEqual(cm.exception.fmt, "renderer %s is not available in %s")

    def test_unknown_profile(self):
        with self.assertRaises(client.XrbError) as cm:
            session.host_command(cfg("cop-1.7", "x", "r4"), 47014)
        self.assertEqual(cm.exception.fmt, "profile %s is not supported yet")

    def test_missing_exe(self):
        with self.assertRaises(client.XrbError) as cm:
            session.host_command(cfg("cs-1.5", os.path.join(self.tmp.name, "none.exe"), "r2"), 47015)
        self.assertEqual(cm.exception.fmt, "host executable not found: %s (run build.bat)")

    def test_profiles_match_scene_enum(self):
        import ast
        src = open(os.path.join(os.path.dirname(session.__file__), "props.py"), encoding="utf-8").read()
        ids = {n.elts[0].value for n in ast.walk(ast.parse(src))
               if isinstance(n, ast.Tuple) and len(n.elts) == 3 and isinstance(n.elts[0], ast.Constant)}
        self.assertTrue(set(session.RENDERERS) <= ids)
        for rs in session.RENDERERS.values():
            self.assertTrue(set(rs) <= ids, rs)


if __name__ == "__main__":
    unittest.main()
