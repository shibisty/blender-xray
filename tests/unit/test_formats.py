"""xray_formats: OGF, разбиение на u16, уровень-подставка, DDS — разбор того, что записано."""
import os
import struct
import tempfile
import unittest

import numpy as np

from helpers import addon_module

xf = addon_module("xray_formats")


def chunks(data):
    """Разобрать последовательность чанков X-Ray: {id: bytes} (id уникальны в тестах)."""
    out, off = {}, 0
    while off < len(data):
        cid, size = struct.unpack_from("<II", data, off)
        out[cid] = data[off + 8:off + 8 + size]
        off += 8 + size
    assert off == len(data), "хвост после чанков"
    return out


def parse_mesh(data):
    c = chunks(data)
    ver, mtype = struct.unpack_from("<BB", c[xf.OGF_HEADER], 0)
    bbox = struct.unpack_from("<6f", c[xf.OGF_HEADER], 4)
    tex, sh = c[xf.OGF_TEXTURE].rstrip(b"\0").split(b"\0")
    fvf, nv = struct.unpack_from("<II", c[xf.OGF_VERTICES], 0)
    verts = np.frombuffer(c[xf.OGF_VERTICES][8:], np.float32).reshape(nv, 8)
    ni = struct.unpack_from("<I", c[xf.OGF_INDICES], 0)[0]
    idx = np.frombuffer(c[xf.OGF_INDICES][4:], np.uint16)
    assert len(idx) == ni
    return dict(ver=ver, type=mtype, bbox=bbox, tex=tex.decode(), shader=sh.decode(), fvf=fvf, verts=verts, idx=idx)


def quad():
    v = np.array([[0, 0, 0, 0, 1, 0, 0, 0], [1, 0, 0, 0, 1, 0, 1, 0],
                  [1, 0, 1, 0, 1, 0, 1, 1], [0, 0, 1, 0, 1, 0, 0, 1]], np.float32)
    return v, np.array([0, 1, 2, 0, 2, 3], np.uint16)


class OgfTest(unittest.TestCase):
    def test_chunk(self):
        self.assertEqual(xf.chunk(7, b"abc"), struct.pack("<II", 7, 3) + b"abc")

    def test_single_part_is_mt_normal(self):
        v, i = quad()
        m = parse_mesh(xf.ogf_model([("xrb\\c_ff0000", "models\\model", v, i)]))
        self.assertEqual(m["ver"], xf.OGF_FORMAT_VERSION)
        self.assertEqual(m["type"], xf.MT_NORMAL)
        self.assertEqual(m["fvf"], xf.D3DFVF_XYZ_NORMAL_TEX1)
        self.assertEqual((m["tex"], m["shader"]), ("xrb\\c_ff0000", "models\\model"))
        np.testing.assert_array_equal(m["verts"], v)
        np.testing.assert_array_equal(m["idx"], i)
        self.assertEqual(m["bbox"], (0.0, 0.0, 0.0, 1.0, 0.0, 1.0))

    def test_multi_part_is_hierarchy(self):
        v, i = quad()
        v2 = v.copy()
        v2[:, 1] += 5.0
        data = xf.ogf_model([("a", "s", v, i), ("b", "s", v2, i)])
        c = chunks(data)
        self.assertEqual(struct.unpack_from("<BB", c[xf.OGF_HEADER])[1], xf.MT_HIERRARHY)
        self.assertEqual(struct.unpack_from("<6f", c[xf.OGF_HEADER], 4), (0.0, 0.0, 0.0, 1.0, 5.0, 1.0))
        kids = chunks(c[xf.OGF_CHILDREN])
        self.assertEqual(sorted(kids), [0, 1])
        self.assertEqual(parse_mesh(kids[1])["tex"], "b")

    def test_empty_parts(self):
        v, _ = quad()
        self.assertIsNone(xf.ogf_model([("a", "s", v, np.array([], np.uint16))]))

    def test_rigid_pieces_fit_hw_quantization(self):
        """Куски жёсткой модели: позиции в ±12 м, UV в ±16 (vertHW_1W), площадь сохраняется."""
        v = np.array([[-50, 0, -50, 0, 1, 0, 0, 0], [50, 0, -50, 0, 1, 0, 50, 0],
                      [50, 0, 50, 0, 1, 0, 50, 50], [-50, 0, 50, 0, 1, 0, 0, 50]], np.float32)
        i = np.array([0, 1, 2, 0, 2, 3], np.uint16)
        pieces = xf.rigid_pieces([("a", "s", v, i)])
        self.assertGreater(len(pieces), 1)
        area = 0.0
        for off, parts in pieces:
            for _, _, pv, pi in parts:
                self.assertLess(np.abs(pv[:, 0:3]).max(), 12.0)
                self.assertLess(np.abs(pv[:, 6:8]).max(), 16.0)
                tri = pv[pi.reshape(-1, 3).astype(np.int64)][:, :, 0:3] + np.array(off, np.float32)
                self.assertTrue(np.all(np.abs(tri) <= 50.0001))
                area += 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum()
        self.assertAlmostEqual(area, 10000.0, places=1)

    def test_rigid_small_model_single_piece(self):
        v = np.array([[100, 5, 100, 0, 1, 0, 3, 3], [101, 5, 100, 0, 1, 0, 4, 3], [100, 5, 101, 0, 1, 0, 3, 4]], np.float32)
        pieces = xf.ogf_pieces([("a", "s", v, np.array([0, 1, 2], np.uint16))], rigid=True)
        self.assertEqual(len(pieces), 1)
        np.testing.assert_allclose(pieces[0][0], (100.5, 5.0, 100.5))

    def test_rigid_model(self):
        """ЧН/ЗП: MT_SKELETON_RIGID, одна кость, вершины vertBoned1W (60 байт) с единичными касательными."""
        import struct
        v = np.array([[0, 0, 0, 0, 1, 0, 0, 0], [1, 0, 0, 0, 1, 0, 1, 0], [0, 0, 1, 0, 1, 0, 0, 1]], np.float32)
        i = np.array([0, 1, 2], np.uint16)
        data = xf.ogf_model([("a", "models\\model", v, i)], rigid=True)
        top = {}
        o = 0
        while o < len(data):
            cid, sz = struct.unpack_from("<II", data, o)
            top[cid] = data[o + 8:o + 8 + sz]
            o += 8 + sz
        self.assertEqual(top[xf.OGF_HEADER][1], xf.MT_SKELETON_RIGID)
        self.assertEqual(struct.unpack_from("<I", top[xf.OGF_S_BONE_NAMES])[0], 1)
        self.assertEqual(len(top[xf.OGF_S_IKDATA]), 4 + 8 + 112 + 76 + 40)
        child = top[xf.OGF_CHILDREN][8:]
        o, parts = 0, {}
        while o < len(child):
            cid, sz = struct.unpack_from("<II", child, o)
            parts[cid] = child[o + 8:o + 8 + sz]
            o += 8 + sz
        self.assertEqual(parts[xf.OGF_HEADER][1], xf.MT_SKELETON_GEOMDEF_ST)
        fvf, n = struct.unpack_from("<II", parts[xf.OGF_VERTICES])
        self.assertEqual((fvf, n), (xf.OGF_VERTEXFORMAT_FVF_1L, 3))
        vb = np.frombuffer(parts[xf.OGF_VERTICES][8:], np.float32).reshape(3, 15)
        np.testing.assert_allclose(np.linalg.norm(vb[:, 6:9], axis=1), 1.0, rtol=1e-5)
        np.testing.assert_allclose(np.sum(vb[:, 3:6] * vb[:, 6:9], axis=1), 0.0, atol=1e-6)
        self.assertTrue(np.all(vb[:, 14].view(np.uint32) == 0))


class SplitTest(unittest.TestCase):
    def test_small_mesh_one_part(self):
        vx = np.random.rand(10, 8).astype(np.float32)
        loops = np.array([3, 4, 5, 5, 4, 9])
        parts = xf.split_u16(vx, loops)
        self.assertEqual(len(parts), 1)
        v, i = parts[0]
        self.assertEqual(len(v), 4)                       # только использованные углы
        np.testing.assert_array_equal(v[i], vx[loops])

    def test_big_mesh_split_keeps_triangles(self):
        rng = np.random.default_rng(1)
        vx = rng.random((200000, 8), dtype=np.float32)
        loops = rng.integers(0, len(vx), size=60000 * 3)
        parts = xf.split_u16(vx, loops)
        self.assertGreater(len(parts), 1)
        got = []
        for v, i in parts:
            self.assertLessEqual(len(v), 65535)
            self.assertEqual(i.dtype, np.uint16)
            self.assertEqual(len(i) % 3, 0)
            got.append(v[i])
        np.testing.assert_array_equal(np.concatenate(got), vx[loops])   # те же треугольники в том же порядке


class StageTest(unittest.TestCase):
    def test_stage_files(self):
        with tempfile.TemporaryDirectory() as d:
            xf.write_stage(d, ground_y=-2.0, extent=100.0)
            for name in ("level", "level.geom", "level.geomx", "level.cform", "level.ltx"):
                self.assertTrue(os.path.isfile(os.path.join(d, name)), name)
            with open(os.path.join(d, "level"), "rb") as f:
                lvl = chunks(f.read())
            self.assertEqual(struct.unpack_from("<H", lvl[xf.fsL_HEADER])[0], xf.XRCL_PRODUCTION_VERSION)
            for cid in (xf.fsL_SHADERS, xf.fsL_VISUALS, xf.fsL_PORTALS, xf.fsL_LIGHT_DYNAMIC, xf.fsL_GLOWS,
                        xf.fsL_SECTORS):
                self.assertIn(cid, lvl)
            # солнце: Flight после u32-контроллера; направление вниз (R2: VERIFY sun_dir.y < 0)
            ltype = struct.unpack_from("<I", lvl[xf.fsL_LIGHT_DYNAMIC], 4)[0]
            self.assertEqual(ltype, xf.D3DLIGHT_DIRECTIONAL)
            sun_dir = struct.unpack_from("<3f", lvl[xf.fsL_LIGHT_DYNAMIC], 8 + 48 + 12)
            self.assertLess(sun_dir[1], 0)
            with open(os.path.join(d, "level.cform"), "rb") as f:
                cf = f.read()
            ver, nv, nt = struct.unpack_from("<III", cf)
            self.assertEqual((ver, nv, nt), (xf.CFORM_CURRENT_VERSION, 4, 2))
            self.assertEqual(len(cf), 36 + nv * 12 + nt * 16)
            ys = struct.unpack_from("<12f", cf, 36)[1::3]
            self.assertEqual(set(ys), {-2.0})


class DdsTest(unittest.TestCase):
    def test_header_and_size(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t", "x.dds")
            xf.write_dds_bgra(p, 4, 2, bytes(range(32)))
            with open(p, "rb") as f:
                data = f.read()
        self.assertEqual(data[:4], b"DDS ")
        size, flags, h, w, pitch = struct.unpack_from("<5I", data, 4)
        self.assertEqual((size, h, w, pitch), (124, 2, 4, 16))
        self.assertEqual(len(data), 128 + 32)
        self.assertEqual(data[128:], bytes(range(32)))
        pf_size, pf_flags, _, bits = struct.unpack_from("<4I", data, 76)
        self.assertEqual((pf_size, bits), (32, 32))


if __name__ == "__main__":
    unittest.main()
