"""library_world: файлы «мира библиотеки» funnystalker читаются обратно теми же правилами, что у движка."""
import json
import os
import struct
import tempfile
import unittest

import numpy as np

from helpers import addon_module

lw = addon_module("library_world")


def chunks(data):
    out, p = {}, 0
    while p < len(data):
        cid, size = struct.unpack_from("<II", data, p)
        out[cid] = data[p + 8:p + 8 + size]
        p += 8 + size
    return out


def quad():
    v = np.array([[0, 0, 0, 0, 1, 0, 0, 0], [2, 0, 0, 0, 1, 0, 1, 0], [2, 0, 3, 0, 1, 0, 1, 1], [0, 0, 3, 0, 1, 0, 0, 1]], np.float32)
    return v, np.array([0, 2, 1, 0, 3, 2], np.uint16)


def bc1_colors(block):
    c0, c1, bits = struct.unpack("<HHI", block)

    def rgb(c):
        return np.array([(c >> 11) * 255 / 31, ((c >> 5) & 63) * 255 / 63, (c & 31) * 255 / 31])
    p = [rgb(c0), rgb(c1)]
    p += [(2 * p[0] + p[1]) / 3, (p[0] + 2 * p[1]) / 3] if c0 > c1 else [(p[0] + p[1]) / 2, np.zeros(3)]
    return np.array([p[(bits >> (2 * i)) & 3] for i in range(16)])


class LibraryWorldTest(unittest.TestCase):
    def test_mesh(self):
        v, i = quad()
        key, data = lw.mesh_file([("a", 0, True, v, i), ("b", 1, False, v, i)])
        c = chunks(data)
        head = json.loads(c[1])
        self.assertEqual((head["magic"], head["version"], head["key"]), ("SMWM", 0, key))
        self.assertEqual([(p["material"], p["kind"], p["two_sided"]) for p in head["parts"]], [("a", 0, True), ("b", 1, False)])
        lod = head["lods"][0]
        self.assertEqual((lod["points"], lod["triangles"], lod["wide"]), (8, 4, False))
        self.assertEqual(lod["ranges"], [[0, 0, 2], [1, 2, 2]])
        self.assertEqual(head["box"], [[0, 0, 0], [2, 0, 3]])
        self.assertEqual([len(c[16 + n]) for n in range(4)], [8 * 12, 8 * 4, 8 * 8, 12 * 2])
        idx = np.frombuffer(c[19], np.uint16)
        np.testing.assert_array_equal(idx[6:], i + 4)                      # вторая часть — со своими вершинами
        self.assertEqual(tuple(np.frombuffer(c[17], np.int8)[:3]), (0, 127, 0))
        self.assertEqual(key, lw.mesh_file([("a", 0, True, v, i), ("b", 1, False, v, i)])[0])
        self.assertNotEqual(key, lw.mesh_file([("c", 0, True, v, i), ("b", 1, False, v, i)])[0])

    def test_mesh_wide(self):
        """Больше 65535 вершин — 32-битные индексы, без разрезания."""
        v = np.zeros((70000, 8), np.float32)
        _, data = lw.mesh_file([("a", 0, False, v, np.array([0, 1, 69999]))])
        c = chunks(data)
        self.assertTrue(json.loads(c[1])["lods"][0]["wide"])
        self.assertEqual(list(np.frombuffer(c[19], np.uint32)), [0, 1, 69999])

    def test_cell(self):
        m = list(range(1, 17))
        light = lw.lamp("spot", (1, 2, 3), (0, -1, 0), (2.0, 1.0, 0.0), 5.0, 10.0, (20, 30))
        c = chunks(lw.cell_file([("k1", m), ("k2", m), ("k1", m)], [light]))
        head = json.loads(c[1])
        self.assertEqual([x["key"] for x in head["models"]], ["k1", "k2"])
        self.assertEqual((head["magic"], head["instances"], len(c[2])), ("SMWC", 3, 3 * 64))
        self.assertEqual([struct.unpack_from("<I", c[2], n * 64)[0] for n in range(3)], [0, 1, 0])
        self.assertEqual(struct.unpack_from("<12f", c[2], 16), (1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15))
        got = head["lights"][0]
        self.assertEqual((got["kind"], got["intensity"], got["range"], got["cone"]), ("spot", 10.0, 10.0, [20.0, 30.0]))
        self.assertEqual(got["color"][0], 1.0)
        self.assertAlmostEqual(got["color"][1] ** 2.2, 0.5, places=6)       # движок возведёт обратно в 2,2

    def test_dds(self):
        """BC1 без прозрачности, BC3 с ней; стороны — степени двойки; цвета блока близки к исходным."""
        rng = np.random.default_rng(1)
        px = np.full((20, 30, 4), 255, np.uint8)
        px[:, :, :3] = rng.integers(0, 255, 3)
        d = lw.dds_bc(px)
        self.assertEqual((d[:4], struct.unpack_from("<II", d, 12), d[84:88]), (b"DDS ", (16, 32), b"DXT1"))
        self.assertEqual(len(d), 128 + 16 * 32 // 2)
        self.assertLess(np.abs(bc1_colors(d[128:136]) - px[0, 0, :3]).max(), 5)
        g = np.full((4, 4, 4), 255, np.uint8)
        g[:, :, 0] = np.arange(4) * 80                                      # градиент: четыре ступени — четыре цвета
        g[:, :, 1:3] = 0
        self.assertLess(np.abs(bc1_colors(lw.dds_bc(g)[128:136])[:, 0].reshape(4, 4) - g[:, :, 0]).max(), 6)
        a = np.full((8, 8, 4), 255, np.uint8)
        a[:, :, 3] = 102
        d = lw.dds_bc(a)
        self.assertEqual((d[84:88], d[128], d[129], len(d)), (b"DXT5", 102, 102, 128 + 64))
        np.testing.assert_allclose(bc1_colors(d[136:144]), 255)             # белый: нет чёрной четвёртой ступени

    def test_dds_pass(self):
        """Готовый DXT1/DXT5 идёт без пережатия, лишние уровни отрезаются; прозрачность видна по блокам."""
        solid = np.full((8, 8, 4), 200, np.uint8)
        solid[:, :, 3] = 255
        d = lw.dds_bc(solid)
        self.assertEqual(lw.dds_pass(d + b"\0" * 40), (d, False))
        hole = bytearray(d)
        hole[128:136] = struct.pack("<HHI", 0, 5, 3)                         # c0 <= c1 и индекс 3
        self.assertTrue(lw.dds_pass(bytes(hole))[1])
        hole[128:136] = struct.pack("<HHI", 5, 0, 3)                         # четыре цвета: дыр не бывает
        self.assertFalse(lw.dds_pass(bytes(hole))[1])
        a = solid.copy()
        a[2, 2, 3] = 0
        d = lw.dds_bc(a)
        self.assertEqual(lw.dds_pass(d), (d, True))
        full = bytearray(d)
        for n in range(4):
            full[128 + 16 * n:136 + 16 * n] = b"\xff\xff" + b"\0" * 6
        self.assertFalse(lw.dds_pass(bytes(full))[1])
        self.assertIsNone(lw.dds_pass(d[:-1]))
        self.assertIsNone(lw.dds_pass(d[:12] + struct.pack("<II", 6, 8) + d[20:]))
        self.assertIsNone(lw.dds_pass(d[:84] + b"ATI2" + d[88:]))
        self.assertIsNone(lw.dds_pass(b"PNG"))

    def test_world_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = lw.LibraryWorld(os.path.join(tmp, "world"))
            v, i = quad()
            key = w.mesh([("m", 0, True, v, i)])
            ref = w.texture("white", np.full((4, 4, 4), 255, np.uint8))
            w.write([(key, [1.0] * 16)], [], {"m": {"texture": ref}})
            raw = os.path.join(tmp, "world", "rawdata")
            for f in ("assets/mesh/%s/%s.mesh" % (key[:2], key), "textures/s2/xrb/white.dds", "worlds/scene/world.ltx",
                      "worlds/scene/cells.json", "worlds/scene/materials.json", "worlds/scene/cells/scene/L0/X0Y0.cell"):
                self.assertTrue(os.path.isfile(os.path.join(raw, *f.split("/"))), f)
            with open(os.path.join(raw, "worlds", "scene", "world.ltx"), encoding="utf-8") as f:
                ltx = f.read()
            bounds = [float(x) for x in ltx.split("bounds = ")[1].splitlines()[0].split(",")]
            self.assertLess(bounds[2] - bounds[0], 1000)                    # по границам движок размечает карту воды
            w.reset()
            self.assertFalse(os.path.exists(raw))


if __name__ == "__main__":
    unittest.main()
