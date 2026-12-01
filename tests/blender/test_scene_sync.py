"""scene_sync в Blender: заводская сцена (куб, лампа, камера) -> команды поддельному хосту."""
import math
import os
import struct
import tempfile
import unittest

import bpy
import numpy as np

from helpers import addon_module, cmds, fake_host

client = addon_module("client")
scene_sync = addon_module("scene_sync")


def depsgraph():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


class SceneSyncTest(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=False)
        self.tmp = tempfile.TemporaryDirectory()
        self.port, self.state, self._stop = fake_host()
        self.cli = client.connect(self.port, wait=5)
        self.sync = scene_sync.SceneSync(self.tmp.name)

    def tearDown(self):
        self.cli.close()
        self._stop()
        self.tmp.cleanup()

    def clear_log(self):
        self.state["log"].clear()

    def flush(self):
        self.cli.request("status")          # send() без ответа: дождаться, что хост всё принял

    # --- ЧН/ЗП: жёсткие модели кусками

    def test_rigid_big_mesh_sent_in_pieces(self):
        """Плоскость 60 м режется на куски (каждый — объект хоста со смещением); перемещение двигает все,
        удаление убирает все."""
        sync = scene_sync.SceneSync(self.tmp.name, rigid=True)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()
        bpy.ops.mesh.primitive_plane_add(size=60.0)
        n = sync.sync(self.cli, depsgraph())
        self.flush()
        put = cmds(self.state, "object.put")
        self.assertGreater(len(put), 4)
        self.assertEqual(n, len(put))
        self.assertEqual(len({p["oid"] for p in put}), len(put))
        xs = sorted({round(p["xform"][12], 3) for p in put})
        self.assertGreater(len(xs), 1)                              # разные смещения кусков
        self.clear_log()
        bpy.context.active_object.location.x += 1.0
        sync.sync(self.cli, depsgraph(), dirty=set())
        self.flush()
        self.assertEqual(len(cmds(self.state, "object.xform")), len(put))
        self.clear_log()
        bpy.ops.object.delete()
        sync.sync(self.cli, depsgraph())
        self.flush()
        self.assertEqual(sorted(r["oid"] for r in cmds(self.state, "object.remove")), sorted(p["oid"] for p in put))

    def test_rigid_bakes_scale(self):
        """Меш в сантиметрах с масштабом 0.01: масштаб уходит в вершины, куски считаются в метрах."""
        sync = scene_sync.SceneSync(self.tmp.name, rigid=True)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()
        bpy.ops.mesh.primitive_plane_add(size=1500.0)
        bpy.context.active_object.scale = (0.01, 0.01, 0.01)
        sync.sync(self.cli, depsgraph())
        self.flush()
        put = cmds(self.state, "object.put")
        self.assertEqual(len(put), 1)                               # 15 м — один кусок
        x = put[0]["xform"]
        self.assertAlmostEqual(math.sqrt(x[0] ** 2 + x[1] ** 2 + x[2] ** 2), 1.0, places=5)
        self.clear_log()
        bpy.context.active_object.scale = (0.02, 0.02, 0.02)     # смена масштаба — новая геометрия, не xform
        sync.sync(self.cli, depsgraph(), dirty=set())
        self.flush()
        self.assertGreater(len(cmds(self.state, "object.put")), 1)  # 30 м — уже куски

    # --- полный проход

    def test_first_sync_sends_cube_and_light(self):
        n = self.sync.sync(self.cli, depsgraph())
        self.flush()
        self.assertEqual(n, 1)
        put = cmds(self.state, "object.put")
        self.assertEqual(len(put), 1)
        self.assertEqual(put[0]["rescan"], 1)                    # новая текстура цвета материала
        self.assertGreater(put[0]["_data"], 0)
        self.assertEqual(len(put[0]["xform"]), 16)
        lights = cmds(self.state, "light.put")
        self.assertEqual(len(lights), 1)
        self.assertEqual(lights[0]["type"], "point")
        L = bpy.data.objects["Light"]
        self.assertEqual(lights[0]["pos"], [L.location.x, L.location.z, L.location.y])
        self.assertEqual(cmds(self.state, "sun"), [])            # солнца нет и не было — не трогаем погоду

    def test_second_sync_sends_nothing(self):
        self.sync.sync(self.cli, depsgraph())
        self.clear_log()
        self.assertEqual(self.sync.sync(self.cli, depsgraph()), 0)
        self.flush()
        self.assertEqual([m["cmd"] for m in self.state["log"]], ["status"])

    def test_move_sends_xform_only(self):
        self.sync.sync(self.cli, depsgraph())
        self.clear_log()
        bpy.data.objects["Cube"].location = (3.0, 4.0, 5.0)
        self.sync.sync(self.cli, depsgraph(), dirty=set())
        self.flush()
        self.assertEqual(cmds(self.state, "object.put"), [])
        xf = cmds(self.state, "object.xform")
        self.assertEqual(len(xf), 1)
        self.assertEqual(xf[0]["xform"][12:15], [3.0, 5.0, 4.0])    # (x, z, y)

    def test_dirty_object_rebuilt(self):
        self.sync.sync(self.cli, depsgraph())
        self.clear_log()
        cube = bpy.data.objects["Cube"]
        cube.data.vertices[0].co.z += 1.0
        cube.data.update()
        self.sync.sync(self.cli, depsgraph(), dirty={"Cube"})
        self.flush()
        self.assertEqual(len(cmds(self.state, "object.put")), 1)

    def test_not_dirty_object_not_rebuilt(self):
        self.sync.sync(self.cli, depsgraph())
        self.clear_log()
        cube = bpy.data.objects["Cube"]
        cube.data.vertices[0].co.z += 1.0
        cube.data.update()
        self.sync.sync(self.cli, depsgraph(), dirty=set())       # Blender не сообщил — геометрию не трогаем
        self.flush()
        self.assertEqual(cmds(self.state, "object.put"), [])

    def test_deleted_object_removed(self):
        self.sync.sync(self.cli, depsgraph())
        oid = cmds(self.state, "object.put")[0]["oid"]
        bpy.data.objects.remove(bpy.data.objects["Cube"])
        self.clear_log()
        self.sync.sync(self.cli, depsgraph(), dirty=set())
        self.flush()
        self.assertEqual([m["oid"] for m in cmds(self.state, "object.remove")], [oid])

    def test_linked_duplicates_built_once(self):
        cube = bpy.data.objects["Cube"]
        for i in range(5):
            dup = cube.copy()                                    # данные меша общие
            dup.location.x += 3 * (i + 1)
            bpy.context.collection.objects.link(dup)
        self.sync.sync(self.cli, depsgraph())
        self.flush()
        puts = cmds(self.state, "object.put")
        self.assertEqual(len(puts), 6)
        self.assertEqual(len({m["oid"] for m in puts}), 6)
        self.assertEqual(len({m["_data"] for m in puts}), 1)

    # --- геометрия

    def test_cube_parts_and_winding(self):
        ob = depsgraph().objects["Cube"]
        parts = self.sync._mesh_parts(ob)
        self.assertEqual(len(parts), 1)
        tex, shader, v, idx = parts[0]
        self.assertEqual(shader, scene_sync.DEFAULT_SHADER)
        self.assertEqual(len(idx), 12 * 3)
        self.assertEqual(len(v), 24)                             # углы граней: позиция + нормаль + UV
        # X-Ray: после перестановки осей (смена «руки») и обратного обхода нормаль треугольника,
        # посчитанная обычным векторным произведением, смотрит наружу — как задано нормалью вершины
        tri = idx.reshape(-1, 3)
        p = v[:, :3]
        n = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        self.assertTrue(np.all(np.einsum("ij,ij->i", n, v[tri[:, 0], 3:6]) > 0))
        # Z Blender -> Y X-Ray: куб 2x2x2 вокруг нуля
        np.testing.assert_allclose(p.min(axis=0), [-1, -1, -1])
        np.testing.assert_allclose(p.max(axis=0), [1, 1, 1])

    def test_uv_flipped_v(self):
        ob = depsgraph().objects["Cube"]
        uv_bl = np.empty(len(ob.data.loops) * 2, np.float32)
        ob.data.uv_layers.active.data.foreach_get("uv", uv_bl)
        _, _, v, _ = self.sync._mesh_parts(ob)[0]
        got = sorted(map(tuple, np.round(v[:, 6:8], 4)))
        want = sorted(set((round(float(u), 4), round(1.0 - float(w), 4)) for u, w in uv_bl.reshape(-1, 2)))
        self.assertEqual(sorted(set(got)), want)

    # --- материалы и текстуры

    def test_solid_color_texture(self):
        mat = bpy.data.materials.new("red")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1.0, 0.0, 0.0, 1.0)
        bpy.data.objects["Cube"].data.materials[0] = mat
        name = self.sync._texture_for(mat)
        self.assertEqual(name, "xrb\\c_ff0000")
        self.assertTrue(os.path.isfile(os.path.join(self.tmp.name, "textures", name + ".dds")))

    def test_custom_xray_texture(self):
        mat = bpy.data.materials.new("game")
        mat["xray_texture"] = "wood\\wood_board"
        self.assertEqual(self.sync._texture_for(mat), "wood\\wood_board")

    def test_image_texture_written_once(self):
        img = bpy.data.images.new("tex", 4, 2, alpha=True)
        img.pixels = [0.0, 0.5, 1.0, 1.0] * 8
        mat = bpy.data.materials.new("img")
        mat.use_nodes = True
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = img
        name = self.sync._texture_for(mat)
        self.assertTrue(name.startswith("xrb\\i_"))
        path = os.path.join(self.tmp.name, "textures", name + ".dds")
        with open(path, "rb") as f:
            data = f.read()
        h, w = struct.unpack_from("<II", data, 12)
        self.assertEqual((w, h), (4, 2))
        self.assertEqual(data[128:132], bytes([255, 128, 0, 255]))   # BGRA
        self.assertTrue(self.sync.new_textures)
        mtime = os.path.getmtime(path)
        self.assertEqual(self.sync._texture_for(mat), name)       # кэш: второй раз не пишем
        self.assertEqual(os.path.getmtime(path), mtime)

    # --- лампы и солнце

    def test_lights_fast_path(self):
        self.sync.sync(self.cli, depsgraph())
        self.clear_log()
        L = bpy.data.objects["Light"]
        L.location = (1.0, 2.0, 3.0)
        L.data.energy = 2000.0
        self.sync.sync_lights(self.cli, depsgraph())
        self.flush()
        put = cmds(self.state, "light.put")
        self.assertEqual(len(put), 1)
        self.assertEqual(put[0]["pos"], [1.0, 3.0, 2.0])
        self.assertAlmostEqual(put[0]["color"][0], 2.0)               # 2000 W / 1000
        self.assertEqual(cmds(self.state, "object.put") + cmds(self.state, "object.xform"), [])

    def test_hidden_light_removed(self):
        self.sync.sync(self.cli, depsgraph())
        lid = cmds(self.state, "light.put")[0]["lid"]
        self.clear_log()
        bpy.data.objects["Light"].hide_viewport = True
        self.sync.sync_lights(self.cli, depsgraph())
        self.flush()
        self.assertEqual([m["lid"] for m in cmds(self.state, "light.remove")], [lid])

    def test_sun_overrides_weather_and_back(self):
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        bpy.context.collection.objects.link(sun)
        sun.data.energy = 3.0
        sun.data.color = (1.0, 0.5, 0.25)
        sun.rotation_euler = (math.radians(45), 0, 0)
        self.sync.sync(self.cli, depsgraph())
        self.flush()
        s = cmds(self.state, "sun")
        self.assertEqual(len(s), 1)
        np.testing.assert_allclose(s[0]["color"], [1.0, 0.5, 0.25], atol=1e-6)
        d = s[0]["dir"]
        self.assertLess(d[1], 0)                                        # светит вниз (Y X-Ray)
        np.testing.assert_allclose(d, [0, -math.cos(math.radians(45)), math.sin(math.radians(45))], atol=1e-6)
        self.clear_log()
        sun.hide_viewport = True
        self.sync.sync_lights(self.cli, depsgraph())
        self.flush()
        self.assertEqual([m.get("off") for m in cmds(self.state, "sun")], [1])


if __name__ == "__main__":
    unittest.main()
