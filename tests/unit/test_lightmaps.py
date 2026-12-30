"""Запечённый свет: xrb_lc на сцене «плита над полом» и разбор результата (без xrb_lc.exe — только упаковка)."""
import os
import struct
import tempfile
import unittest

import numpy as np

from xray_bridge import lightmaps as lm

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXE = os.path.join(ROOT, "runtime", "tools", "xrb_lc.exe")
SUN = {"dir": (0.0, -1.0, 0.0), "color": (4.0, 2.0, 2.0)}


def quad(size, y):
    v = np.zeros((4, 8), np.float32)
    v[:, 0], v[:, 1], v[:, 2] = [-size, -size, size, size], y, [-size, size, size, -size]
    v[:, 4] = 1.0
    return v, np.array([[0, 1, 2], [0, 2, 3]])


def chunks(ogf):
    p, out = 0, {}
    while p < len(ogf):
        cid, n = struct.unpack_from("<II", ogf, p)
        out[cid] = ogf[p + 8:p + 8 + n]
        p += 8 + n
    return out


class LightmapTest(unittest.TestCase):
    def test_sun_is_normalised(self):
        rec = lm.light_records(SUN, [])
        self.assertEqual(struct.unpack("<I12f", rec[0])[7:10], (1.0, 0.5, 0.5))

    def test_digest_follows_scene(self):
        parts = [("a", "s", *quad(1.0, 0.0))]
        d = [lm.pack_scene(parts, lm.light_records(SUN, []), str, density=x)[1] for x in (10, 10, 20)]
        self.assertEqual(d[0], d[1])
        self.assertNotEqual(d[0], d[2])

    @unittest.skipUnless(os.path.isfile(EXE), "xrb_lc.exe не собран")
    def test_shadow(self):
        parts = [("floor", "s", *quad(4.0, 0.0)), ("roof", "s", *quad(1.0, 2.0)), ("bit", "s", *quad(0.1, 0.5)),
                 ("lit", "s", *(lambda q: (q[0] + np.float32([3, 0, 0, 0, 0, 0, 0, 0]), q[1]))(quad(0.1, 0.5)))]
        with tempfile.TemporaryDirectory() as t:
            pieces, digest = lm.pack_scene(parts, lm.light_records({"dir": SUN["dir"], "color": (1, 1, 1)}, []),
                                           lambda n: "", density=10.0, ambient=(0.2, 0.2, 0.2))
            data, prefix = lm.compile_scene(EXE, pieces, t, os.path.join(t, "tex"), digest, log=lambda s: None)
            got = [chunks(m) for m in lm.baked_models(data, parts, prefix)]
            names = [g[2].split(b"\0")[0].decode() for g in got]
            self.assertEqual(sorted(names), sorted(["floor,%s0" % prefix, "roof,%s0" % prefix, "bit", "lit"]))
            colour = {n: struct.unpack_from("<I", g[3], 8 + 12)[0] & 255 for n, g in zip(names, got)}
            self.assertEqual((colour["bit"], colour["lit"]), (51, 255))        # под плитой — рассеянный, рядом — солнце
            with open(os.path.join(t, "tex", os.path.basename(prefix.replace("\\", "/")) + "0.dds"), "rb") as f:
                dds = f.read()
            self.assertEqual(len(dds), 128 + lm.PAGE * lm.PAGE // 2)
            floor = got[names.index("floor,%s0" % prefix)][3]
            uv = np.array([struct.unpack_from("<5f2f", floor, 8 + 28 * k)[5:] for k in range(4)])

            def at(p):
                x, y = (int(c * lm.PAGE) for c in p)
                b = 128 + (y // 4 * (lm.PAGE // 4) + x // 4) * 8
                a, c, idx = struct.unpack_from("<HHI", dds, b)
                k = idx >> ((y % 4 * 4 + x % 4) * 2) & 3
                r = [(v >> 11) * 255 / 31 for v in (a, c)]
                return (r + [(2 * r[0] + r[1]) / 3, (r[0] + 2 * r[1]) / 3])[k]
            mid = uv.mean(axis=0)
            self.assertLess(at(mid), 70)
            self.assertGreater(at(mid + (uv[0] - mid) * 0.8), 240)


if __name__ == "__main__":
    unittest.main()
