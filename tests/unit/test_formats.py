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


class StaticLevelTest(unittest.TestCase):
    """Статика подставки как у xrLC: r1v_vert, визуалы с OGF_GCONTAINER, корень последним, CForm из сцены."""

    def _cube_part(self, tex="xrb\\t", sh=xf.STATIC_SHADER, off=0.0):
        import numpy as np
        v = np.array([[off + x, y, z, 0, 1, 0, x * 3.0, z * 2.0] for x in (0, 1) for y in (0,) for z in (0, 1)],
                     np.float32)
        return (tex, sh, v, np.array([0, 1, 2, 1, 3, 2]))

    def test_pack_r1v(self):
        import numpy as np
        v = np.array([[1, 2, 3, 0, 1, 0, 1.5, -0.25]], np.float32)
        t = np.array([[1, 0, 0]], np.float32)
        b = np.array([[0, 0, -1]], np.float32)
        raw = xf.pack_r1v(v, t, b, hemi=np.array([7], np.uint8), sun=np.array([9], np.uint8))
        self.assertEqual(len(raw), 32)
        self.assertEqual(struct.unpack_from("<3f", raw, 0), (1.0, 2.0, 3.0))
        # D3DCOLOR (b, g, r, a): нормаль (0, 1, 0) -> x=127, y=255, z=127, hemi в альфе
        self.assertEqual(tuple(raw[12:16]), (127, 255, 127, 7))
        self.assertEqual(tuple(raw[16:19]), (127, 127, 255))       # T = +x
        self.assertEqual(tuple(raw[20:23]), (0, 127, 127))         # B = -z
        self.assertEqual(raw[27], 9)                               # солнце — альфа цвета
        u, vv = struct.unpack_from("<2h", raw, 28)
        self.assertEqual((u, vv), (1536, -256))                    # s24_tc_base: uv * 1024
        self.assertEqual((raw[19], raw[23]), (0, 0))               # дробная часть 0

    def test_static_stage(self):
        import numpy as np
        st = xf.StaticLevel([self._cube_part(), self._cube_part("xrb\\a", xf.STATIC_ALPHA_SHADER, 5.0)])
        self.assertEqual(st.shaders, [xf.STATIC_SHADER + "/xrb\\t", xf.STATIC_ALPHA_SHADER + "/xrb\\a"])
        self.assertEqual((st.vcount, st.icount, len(st.visuals)), (8, 12, 2))
        self.assertEqual(len(st.vb), 8 * 32)
        with tempfile.TemporaryDirectory() as d:
            xf.write_stage(d, ground_y=-1.0, extent=100.0, static=st)
            with open(os.path.join(d, "level"), "rb") as f:
                lvl = chunks(f.read())
            sh = lvl[xf.fsL_SHADERS]
            self.assertEqual(struct.unpack_from("<I", sh)[0], 3)
            self.assertEqual(sh[4:].split(b"\0")[:3], [b"", st.shaders[0].encode(), st.shaders[1].encode()])
            vis = chunks(lvl[xf.fsL_VISUALS])
            self.assertEqual(sorted(vis), [0, 1, 2])
            v1 = chunks(vis[1])
            self.assertEqual(struct.unpack_from("<BBH", v1[xf.OGF_HEADER]), (xf.OGF_FORMAT_VERSION, xf.MT_NORMAL, 2))
            self.assertEqual(struct.unpack("<6I", v1[xf.OGF_GCONTAINER]), (0, 4, 4, 0, 6, 6))
            root = chunks(vis[2])
            self.assertEqual(struct.unpack_from("<BB", root[xf.OGF_HEADER])[1], xf.MT_HIERRARHY)
            self.assertEqual(struct.unpack("<3I", root[xf.OGF_CHILDREN_L]), (2, 0, 1))
            sector = chunks(chunks(lvl[xf.fsL_SECTORS])[0])
            self.assertEqual(struct.unpack("<I", sector[xf.fsP_Root])[0], 2)
            with open(os.path.join(d, "level.geom"), "rb") as f:
                geom = chunks(f.read())
            vb = geom[xf.fsL_VB]
            self.assertEqual(struct.unpack_from("<I", vb)[0], 1)
            self.assertEqual(vb[4:4 + len(xf.R1V_DECL)], xf.R1V_DECL)
            o = 4 + len(xf.R1V_DECL)
            self.assertEqual(struct.unpack_from("<I", vb, o)[0], 8)
            self.assertEqual(len(vb), o + 4 + 8 * 32)
            self.assertEqual(struct.unpack_from("<II", geom[xf.fsL_IB]), (1, 12))
            with open(os.path.join(d, "level.cform"), "rb") as f:
                cf = f.read()
            ver, nv, nt = struct.unpack_from("<III", cf)
            self.assertEqual((nv, nt), (4 + 4, 2 + 2))             # альфа-тест (второй куб) лучи не держит
            self.assertEqual(len(cf), 36 + nv * 12 + nt * 16)
            tri = np.frombuffer(cf, np.uint32, offset=36 + nv * 12).reshape(-1, 4)
            self.assertEqual(int(tri[:, :3].max()), nv - 1)

    def test_uv_fit_big_span_shares_vertices(self):
        """Полоса из 200 квадратов с UV 0…200: сдвиг по треугольникам, но общие вершины не размножаются втрое."""
        n = 200
        v = np.array([[x, 0, z, 0, 1, 0, x, z] for x in range(n + 1) for z in (0, 1)], np.float32)
        t = np.array([[2 * i, 2 * i + 2, 2 * i + 1] for i in range(n)] +
                     [[2 * i + 1, 2 * i + 2, 2 * i + 3] for i in range(n)], np.int64)
        nv, nt = xf._uv_fit(v, t, xf.STATIC_UV_SPAN)
        self.assertLess(len(nv), (n + 1) * 2 + 40)
        tuv = nv[nt][:, :, 6:8]
        self.assertLessEqual(float(np.abs(tuv).max()), 32.0)
        # позиции и UV по модулю сдвига совпадают с исходными
        self.assertTrue(np.allclose(nv[nt][:, :, 0:3], v[t][:, :, 0:3]))
        d = v[t][:, :, 6:8] - tuv
        self.assertTrue(np.allclose(d, np.round(d)))

    def test_static_edge_budget(self):
        """Большая плоскость: делятся самые длинные треугольники, всего не больше ×1.5."""
        v = np.array([[x, 0, z, 0, 1, 0, 0, 0] for x in (0, 100) for z in (0, 100)], np.float32)
        parts = [("t", xf.STATIC_SHADER, v, np.array([0, 1, 2, 1, 3, 2]))] * 1
        many = [("t", xf.STATIC_SHADER, np.concatenate([v + [i * 200, 0, 0, 0, 0, 0, 0, 0] for i in range(40)]),
                 np.concatenate([np.array([0, 1, 2, 1, 3, 2]) + 4 * i for i in range(40)]))]
        st = xf.StaticLevel(many, edge=1.0)
        self.assertLessEqual(st.icount // 3, int(80 * xf.STATIC_TRI_BUDGET) + 64)
        self.assertGreater(st.icount // 3, 80)
        self.assertTrue(parts)

    def _fake_bake(self, st, fn):
        """Как bake.hemi: солнце fn(P) в C.a всех вершин level.geom."""
        g = bytearray(st.geom())
        p = 8 + 4
        for data, n in st.buffers:
            p += len(xf.R1V_DECL) + 4
            a = np.frombuffer(g, np.uint8, count=n * 32, offset=p).reshape(-1, 32).copy()
            pos = a[:, 0:12].copy().view(np.float32)
            a[:, 27] = [fn(q) for q in pos]
            g[p:p + n * 32] = a.tobytes()
            p += n * 32
        return bytes(g)

    def test_refine_shadow_edge(self):
        """Край тени поперёк квадрата 4×4 м: делятся только треугольники на краю, они уходят в буфер 1,
        запечённые байты остальных сохраняются; повторное уточнение сужает полосу."""
        n = 4
        v = np.array([[x, 0, z, 0, 1, 0, x, z] for x in range(n + 1) for z in range(n + 1)], np.float32)
        t = []
        for x in range(n):
            for z in range(n):
                i = x * (n + 1) + z
                t += [[i, i + 1, i + n + 1], [i + 1, i + n + 2, i + n + 1]]
        far = v.copy()
        far[:, 0] += 100.0                                         # второй квадрат целиком на солнце
        st = xf.StaticLevel([("t", xf.STATIC_SHADER, v, np.array(t)), ("u", xf.STATIC_SHADER, far, np.array(t))])
        self.assertEqual(len(st.buffers), 1)
        sun = lambda q: 255 if (q[0] < 1.5 or q[0] > 50) else 0
        baked = self._fake_bake(st, sun)
        st.read_baked(baked)
        far_bytes = st.vis[1][3]
        done, first = st.refine()
        self.assertEqual(done, 8)                                  # столбец квадратов x 1…2
        self.assertEqual(first, 1)
        self.assertEqual([n for _, n in st.buffers], [25 + 25, 10 + 17])   # запечённое: второй квадрат и остаток первого; полоса: 10 углов + 17 середин
        self.assertTrue(b"".join(st.buffers[0][0]).startswith(far_bytes))              # запечённое не пересчитывается
        gcs = [struct.unpack_from("<I", chunks(x)[xf.OGF_GCONTAINER])[0] for x in st.visuals]
        self.assertEqual(gcs, [0, 0, 1])
        self.assertEqual(st.icount // 3, 32 + 32 + 8 * 3)
        st.read_baked(self._fake_bake(st, sun))
        done2, _ = st.refine()
        self.assertGreater(done2, 0)
        st.read_baked(self._fake_bake(st, lambda q: 255))
        self.assertEqual(st.refine(), (0, None))

    def test_static_edge_split(self):
        st0 = xf.StaticLevel([self._cube_part()])
        st1 = xf.StaticLevel([self._cube_part()], edge=0.3)
        self.assertGreater(st1.icount, st0.icount)
        self.assertEqual(len(st1.cform_tris), 2)                  # CForm — исходные треугольники
        self.assertNotEqual(st0.digest(), st1.digest())
        self.assertEqual(st0.digest(), xf.StaticLevel([self._cube_part()]).digest())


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
