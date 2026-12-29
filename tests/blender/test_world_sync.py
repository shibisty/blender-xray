"""world_sync в Blender: сцена -> файлы мира и команда world поддельному хосту."""
import json
import math
import os
import tempfile
import unittest

import bpy
import numpy as np

from helpers import addon_module, cmds, fake_host

client = addon_module("client")
world_sync = addon_module("world_sync")


def depsgraph():
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def head(data):
    size = int.from_bytes(data[4:8], "little")
    return json.loads(data[8:8 + size])


class WorldSyncTest(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=False)
        self.tmp = tempfile.TemporaryDirectory()
        self.port, self.state, self._stop = fake_host()
        self.cli = client.connect(self.port, wait=5)
        self.sync = world_sync.WorldSync(os.path.join(self.tmp.name, "gamedata"))
        self.world = os.path.join(self.tmp.name, "world", "rawdata", "worlds", "scene")

    def tearDown(self):
        self.cli.close()
        self._stop()
        self.tmp.cleanup()

    def cell(self):
        with open(os.path.join(self.world, "cells", "scene", "L0", "X0Y0.cell"), "rb") as f:
            return head(f.read())

    def materials(self):
        with open(os.path.join(self.world, "materials.json"), encoding="utf-8") as f:
            return json.load(f)

    def material(self, **inputs):
        m = bpy.data.materials.new("m")
        m.use_nodes = True
        for k, v in inputs.items():
            m.node_tree.nodes["Principled BSDF"].inputs[k.replace("_", " ")].default_value = v
        ob = bpy.data.objects["Cube"]
        ob.data.materials.clear()
        ob.data.materials.append(m)
        return m

    def test_factory_scene(self):
        self.assertEqual(self.sync.sync(self.cli, depsgraph()), 1)
        sent = cmds(self.state, "world")
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0]["name"], "scene")
        self.assertFalse(cmds(self.state, "object.put") + cmds(self.state, "light.put"))
        c = self.cell()
        self.assertEqual((c["instances"], len(c["models"]), [x["kind"] for x in c["lights"]]), (1, 1, ["point"]))
        # без изменений мир не открывается заново
        self.sync.sync(self.cli, depsgraph())
        self.assertEqual(len(cmds(self.state, "world")), 1)
        # сдвинули лампу: ячейка другая, сетки те же
        bpy.data.objects["Light"].location.x += 1
        self.sync.sync_lights(self.cli, depsgraph())
        self.assertEqual(len(cmds(self.state, "world")), 2)
        self.assertEqual(self.cell()["models"], c["models"])
        self.assertAlmostEqual(self.cell()["lights"][0]["pos"][0], c["lights"][0]["pos"][0] + 1, places=4)

    def test_linked_copies_share_model(self):
        cube = bpy.data.objects["Cube"]
        for k in range(3):
            d = cube.copy()
            d.location.x = 3 * k
            bpy.context.scene.collection.objects.link(d)
        self.assertEqual(self.sync.sync(self.cli, depsgraph()), 4)
        self.assertEqual(len(self.cell()["models"]), 1)

    def test_deleted_object(self):
        self.sync.sync(self.cli, depsgraph())
        bpy.data.objects.remove(bpy.data.objects["Cube"])
        self.sync.sync(self.cli, depsgraph(), dirty=set())
        self.assertEqual(self.cell()["instances"], 0)

    def test_materials(self):
        def entry(**inputs):
            self.material(**inputs)
            self.sync.materials.clear()
            self.sync.sync(self.cli, depsgraph())
            return next(iter(self.materials().values()))
        e = entry(Base_Color=(0.5, 0.0, 1.0, 1.0), Roughness=0.3, Metallic=1.0)
        self.assertEqual(e["kind"], 0)
        self.assertAlmostEqual(e["tint"][0], 0.735, places=2)               # sRGB, как цвет картинки
        self.assertEqual((e["rough"][3], e["metal"][1], e["texture"]), (0.3, 1.0, "xrb/white_255"))
        e = entry(Alpha=0.4)
        self.assertEqual((e["kind"], e["texture"]), (2, "xrb/white_102"))
        e = entry(Transmission_Weight=1.0)
        self.assertEqual((e["kind"], e["shade"]), (2, "glass"))

    def test_image_alpha_is_cutout(self):
        img = bpy.data.images.new("i", 8, 8, alpha=True)
        px = np.ones((8, 8, 4), np.float32)
        px[:4, :, 3] = 0
        img.pixels.foreach_set(px.ravel())
        img.update()
        m = self.material()
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = img
        b = m.node_tree.nodes["Principled BSDF"].inputs
        m.node_tree.links.new(t.outputs["Color"], b["Base Color"])
        m.node_tree.links.new(t.outputs["Alpha"], b["Alpha"])
        self.sync.sync(self.cli, depsgraph())
        e = next(iter(self.materials().values()))
        self.assertEqual((e["kind"], e["tint"]), (1, [1.0, 1.0, 1.0]))
        self.assertTrue(e["texture"].startswith("xrb/i_"))

    def image_material(self, alpha):
        img = bpy.data.images.new("c", 8, 8, alpha=True)
        px = np.ones((8, 8, 4), np.float32)
        px[:4, :, 3] = alpha
        img.pixels.foreach_set(px.ravel())
        img.update()
        m = self.material()
        nt = m.node_tree
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        b = nt.nodes["Principled BSDF"].inputs
        nt.links.new(t.outputs["Alpha"], b["Alpha"])
        return nt, t, b

    def test_solid_image_is_opaque(self):
        """Альфа подключена, но картинка сплошная — обычный материал, а не вырез."""
        nt, t, b = self.image_material(1.0)
        nt.links.new(t.outputs["Color"], b["Base Color"])
        self.sync.sync(self.cli, depsgraph())
        self.assertEqual(next(iter(self.materials().values()))["kind"], 0)

    def test_base_colour_image_by_links(self):
        """Картинка цвета — та, что ведёт в Base Color, даже через другой узел; карта нормалей не годится."""
        nt, t, b = self.image_material(1.0)
        n = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], n.inputs["Color"])
        nt.links.new(n.outputs["Normal"], b["Normal"])
        m = bpy.data.materials["m"]
        self.assertIsNone(world_sync.material_look(m)["image"])
        g = nt.nodes.new("ShaderNodeGamma")
        t2 = nt.nodes.new("ShaderNodeTexImage")
        t2.image = bpy.data.images.new("colour", 8, 8)
        nt.links.new(t2.outputs["Color"], g.inputs["Color"])
        nt.links.new(g.outputs["Color"], b["Base Color"])
        self.assertEqual(world_sync.material_look(m)["image"].name, "colour")

    def test_lamp_units(self):
        """Отношение ламп к солнцу — как в Cycles: солнце S/pi, точка P/(4 pi²)."""
        ob = bpy.data.objects["Light"]
        ob.data.energy = 1000.0
        e = world_sync.lamp_entry(ob, ob.matrix_world, 1000.0)
        sun = world_sync.SUN_GAIN / world_sync.SUN_UNIT                     # солнце 1 Вт/м²
        self.assertAlmostEqual(e["intensity"] / sun, (1000 / (4 * math.pi ** 2)) / (1 / math.pi), places=3)
        self.assertAlmostEqual(world_sync.lamp_entry(ob, ob.matrix_world, 500.0)["intensity"], 2 * e["intensity"], places=3)


if __name__ == "__main__":
    unittest.main()
