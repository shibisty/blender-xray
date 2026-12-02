"""Запечённый hemi (как xrLC): меши сцены -> статика подставки, хост перезагружает уровень и запекает."""
import os
import struct
import tempfile
import types
import unittest

import bpy
import numpy as np

from helpers import addon_module, cmds, fake_host

client = addon_module("client")
engine = addon_module("engine")
scene_sync = addon_module("scene_sync")
session = addon_module("session")
xf = addon_module("xray_formats")
pkg = __import__("xray_bridge")


def setUpModule():
    pkg.register()


def tearDownModule():
    pkg.unregister()


def depsgraph():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


class StaticHemiTest(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=False)
        self.tmp = tempfile.TemporaryDirectory()
        self.port, self.state, self._stop = fake_host()
        cfg = session.HostConfig()
        cfg.gamedata = self.tmp.name
        cfg.level = engine.STAGE_LEVEL
        self.sess = session.Session(cfg)
        self.sess.cli = client.connect(self.port, wait=5)
        self.sess.state = session.Session.READY
        self.sess.cli.request("stage", level=engine.STAGE_LEVEL)
        self.saved = (engine._session, engine._sync, engine._static_digest)
        engine._session = self.sess
        engine._sync = scene_sync.SceneSync(self.tmp.name)
        engine._static_digest = None
        bpy.context.scene.xrb.hemi_bake = True

    def tearDown(self):
        engine._session, engine._sync, engine._static_digest = self.saved
        self.sess.cli.close()
        self._stop()
        self.tmp.cleanup()

    def test_static_parts_world_space(self):
        """Куб 2 м, сдвинутый на x=5 и масштабированный по z вдвое: вершины в мировых координатах X-Ray (x, z, y)."""
        cube = bpy.data.objects["Cube"]
        cube.location = (5.0, 0.0, 0.0)
        cube.scale = (1.0, 1.0, 2.0)
        parts = engine._sync.static_parts(depsgraph())
        self.assertEqual(len(parts), 1)
        tex, sh, v, i = parts[0]
        self.assertEqual(sh, xf.STATIC_SHADER)
        self.assertAlmostEqual(float(v[:, 0].min()), 4.0, places=4)
        self.assertAlmostEqual(float(v[:, 0].max()), 6.0, places=4)
        self.assertAlmostEqual(float(v[:, 1].max()), 2.0, places=4)     # высота X-Ray (Blender z) с масштабом
        self.assertTrue(np.allclose(np.linalg.norm(v[:, 3:6], axis=1), 1.0, atol=1e-4))
        # нормаль верхней грани смотрит вверх (+y X-Ray)
        top = v[v[:, 1] > 1.99]
        self.assertTrue(np.all(top[:, 4] > 0.99) or np.any(top[:, 4] > 0.99))

    def test_bake_flow(self):
        dg = depsgraph()
        self.assertTrue(engine.bake_static(dg, self.sess))
        lvl = os.path.join(self.tmp.name, "levels", engine.STAGE_LEVEL)
        with open(os.path.join(lvl, "level.geom"), "rb") as f:
            data = f.read()
        self.assertGreater(len(data), 1000)                              # вершины куба в level.geom
        stages = cmds(self.state, "stage")
        self.assertEqual(len(stages), 1 + 2)                             # setUp + до и после запекания
        self.assertTrue(all(s.get("rescan") for s in stages[1:]))
        bake = cmds(self.state, "bake.hemi")
        self.assertEqual(len(bake), 1)
        self.assertEqual(bake[0]["quality"], 1)
        # солнце сцены ушло до запекания (видимость солнца считается по нему)
        log = [m["cmd"] for m in self.state["log"]]
        self.assertLess(log.index("sun"), log.index("bake.hemi"))
        # ничего не поменялось — повторно не запекаем
        self.assertFalse(engine.bake_static(depsgraph(), self.sess))
        self.assertEqual(len(cmds(self.state, "bake.hemi")), 1)
        bpy.data.objects["Cube"].location.x += 1.0
        self.assertTrue(engine.bake_static(depsgraph(), self.sess))
        self.assertEqual(len(cmds(self.state, "bake.hemi")), 2)

    def test_refine_passes_end_to_end(self):
        """Хост «печёт» тень на половине сцены: аддон уточняет край, пишет level.geom с буфером 1 и печёт с from=1."""
        lvl = os.path.join(self.tmp.name, "levels", engine.STAGE_LEVEL)
        bpy.data.objects["Cube"].scale = (4.0, 4.0, 0.1)
        bpy.ops.mesh.primitive_cube_add(location=(20.0, 0.0, 0.0))          # целиком в «тени»: не уточняется

        def bake(msg):
            path = os.path.join(lvl, "level.geom")
            with open(path, "rb") as f:
                g = bytearray(f.read())
            p = 8 + 4
            nbuf = struct.unpack_from("<I", g, 8)[0]
            for b in range(nbuf):
                while struct.unpack_from("<H", g, p)[0] != 0xFF:
                    p += 8
                p += 8
                n = struct.unpack_from("<I", g, p)[0]
                p += 4
                if b >= msg.get("from", 0):
                    a = np.frombuffer(g, np.uint8, count=n * 32, offset=p).reshape(-1, 32).copy()
                    x = a[:, 0:12].copy().view(np.float32)[:, 0]
                    a[:, 27] = np.where(x < 0.3, 255, 0)
                    g[p:p + n * 32] = a.tobytes()
                p += n * 32
            with open(path, "wb") as f:
                f.write(g)
        self.state["on_bake"] = bake
        bpy.context.scene.xrb.hemi_refine = 2
        bpy.context.scene.xrb.hemi_edge = 0.0
        self.assertTrue(engine.bake_static(depsgraph(), self.sess))
        bakes = cmds(self.state, "bake.hemi")
        self.assertEqual(len(bakes), 3)
        self.assertEqual([b.get("from", 0) for b in bakes], [0, 1, 1])
        with open(os.path.join(lvl, "level.geom"), "rb") as f:
            self.assertEqual(struct.unpack_from("<I", f.read(), 8)[0], 2)      # два буфера VB

    def test_meshes_not_sent_as_models_after_bake(self):
        engine.sync_scene(depsgraph(), force=True)
        self.assertEqual(len(cmds(self.state, "object.put")), 1)        # до запекания — моделью
        engine.bake_static(depsgraph(), self.sess)
        self.state["log"].clear()
        engine.sync_scene(depsgraph(), force=True)
        self.sess.cli.request("status")
        self.assertEqual(cmds(self.state, "object.put"), [])
        self.assertEqual(self.state["objects"], {})
        # выключили — пустая подставка и снова модели
        bpy.context.scene.xrb.hemi_bake = False
        engine.sync_scene(depsgraph(), force=True)
        self.sess.cli.request("status")
        self.assertIsNone(engine._static_digest)
        self.assertEqual(len(cmds(self.state, "object.put")), 1)
        with open(os.path.join(self.tmp.name, "levels", engine.STAGE_LEVEL, "level.cform"), "rb") as f:
            self.assertEqual(struct.unpack_from("<III", f.read())[1:], (4, 2))


if __name__ == "__main__":
    unittest.main()
