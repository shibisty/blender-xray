"""Билды 2002 года: кодек LZHUF и перевод библиотеки шейдеров (hosts/build-dev/lzhuf.py, <билд>/make_shaders.py)."""
import contextlib
import importlib.util
import io
import os
import random
import struct
import tempfile
import unittest

DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hosts", "build-dev")


def load(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


lzhuf = load(os.path.join(DEV, "lzhuf.py"))
make = load(os.path.join(DEV, "1102", "make_shaders.py"))
make_1105 = load(os.path.join(DEV, "1105", "make_shaders.py"))
make_1125 = load(os.path.join(DEV, "1125", "make_shaders.py"))


def stage(texture, channel, tcs=0, tcm=0):
    return (texture.ljust(64, b"\0") + channel.ljust(64, b"\0") + struct.pack("<I6fI5f", tcs, *[0] * 6, tcm, 2, 3, 0, .5, 0) +
            struct.pack("<I4f", 0, 1, 2, 3, 4) + struct.pack("<7I", 0, 2, 4, 1, 2, 2, 1))


def shader(name, state, lighting, stages, flags=0xC00, source=1):
    p = struct.pack("<II4f2I", flags, 1, .5, .25, 0, 1, source, len(stages)) + b"".join(stages).ljust(912, b"\0") + struct.pack("<2I", 5, 6)
    return (name.ljust(64, b"\0") + b"PC".ljust(64, b"\0") + struct.pack("<I2HI2fI", 7, state, 0, lighting, 0, 0, 1) +
            p.ljust(952 * 8, b"\0"))


class LzhufTest(unittest.TestCase):
    def test_round_trip(self):
        rnd = random.Random(1)
        noise = bytes(rnd.randrange(256) for _ in range(20000))     # больше MAX_FREQ символов: дерево перестраивается
        for data in (b"", b"a", b"stalker " * 50, noise):
            self.assertEqual(lzhuf.decompress(lzhuf.compress(data)), data)


class MakeShadersTest(unittest.TestCase):
    def convert(self, records):
        with tempfile.TemporaryDirectory() as d:
            src, dst = os.path.join(d, "a.xr"), os.path.join(d, "b.xr")
            with open(src, "wb") as f:
                f.write(b"xrSHADER" + struct.pack("<I", len(records)) + lzhuf.compress(b"".join(records)))
            with contextlib.redirect_stdout(io.StringIO()):
                make.main(src, dst)
            with open(dst, "rb") as f:
                b = f.read()
        self.assertEqual(b[:8], b"xrSHADER")
        data, p, chunks = lzhuf.decompress(b[8:]), 0, {}
        while p < len(data):
            i, n = struct.unpack_from("<II", data, p)
            chunks[i] = data[p + 8:p + 8 + n]
            p += 8 + n
        return chunks

    def test_lightmap_and_matrix(self):
        """Карта освещения — первая текстура уровня: имена и каналы остальных сдвигаются; сдвиг текстуры — матрица."""
        c = self.convert([shader(b"wall", 3, 2, [stage(b"$lmap", b"$lmap"), stage(b"$base0", b"$base0", tcm=4)]),
                          shader(b"wall_merge_0", 3, 2, [stage(b"$lmap", b"$lmap")])])
        self.assertEqual(c[2].count(b"XRB_FEB "[::-1]), 1)          # копия редактора отброшена
        passes = c[2][c[2].index(b"Passes\0") + 7:]
        ztest, count, zwrite, blend, src, dst, atest, aref, light, specular, fog = struct.unpack_from("<11I", passes)
        self.assertEqual((ztest, count, zwrite, blend, light, fog), (1, 1, 1, 0, 1, 1))
        n, = struct.unpack_from("<I", passes, 44 + 64)
        self.assertEqual(n, 2)
        s = [passes[112 + i * 160:112 + (i + 1) * 160] for i in range(2)]
        self.assertEqual([make.text(x[:64]) for x in s], ["$base0", "$base1"])
        self.assertEqual([make.text(x[64:128]) for x in s], ["$null", "wall/0/1"])
        self.assertEqual([struct.unpack_from("<2I", x, 128) for x in s], [(0, 1), (1, 1)])      # канал, D3DTADDRESS_WRAP
        self.assertTrue(c[1].startswith(b"wall/0/1\0" + struct.pack("<2I", make.MODE_TCM, make.SCROLL)))

    def test_factor_wave(self):
        c = self.convert([shader(b"sea", 4, 0, [stage(b"caustic", b"$base0", tcs=2)], flags=0x100, source=2)])
        self.assertEqual(c[0], b"sea/0\0" + struct.pack("<I4f", 2, .5, .25, 0, 1) * 4)          # fTRIANGLE: 1 -> 2
        self.assertTrue(c[1].startswith(b"sea/0/0\0" + struct.pack("<I", make.MODE_S_REFL)))
        self.assertIn(b"Strict sorting\0" + struct.pack("<i", 1), c[2])

    def test_wrong_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.xr")
            with open(p, "wb") as f:
                f.write(b"shENGINE" + struct.pack("<I", 1) + lzhuf.compress(b"x"))
            with self.assertRaises(SystemExit):
                make.main(p, p + "2")



class MakeShaders1105Test(unittest.TestCase):
    """Библиотека 19 мая -> 10 апреля: новые режимы и блендеры заменены, добавлены имена, которые спрашивает движок."""

    @staticmethod
    def record(cls, name, version=0, tail=b""):
        p = make.param
        return (cls.ljust(8)[::-1] + name.encode().ljust(128, b"\0") + b"PC".ljust(32, b"\0") + struct.pack("<IHH", 0, version, 0) +
                p(make.MARKER, "General") + p(make.INTEGER, "Priority", struct.pack("<3i", 1, 0, 3)) +
                p(make.BOOL, "Strict sorting", bytes(4)) + p(make.MARKER, "Base Texture") +
                p(make.TEXTURE, "Name", make.name64("$base0")) + p(make.MATRIX, "Transform", make.name64("$null")) + tail)

    @classmethod
    def screen(cls, name, blend):
        items = b"".join(struct.pack("<I", i) + bytes(64) for i in range(7))
        return cls.record(b"S_SET", name, 3, make.param(7, "Blending", struct.pack("<2I", blend, 7) + items) +
                          make.param(make.BOOL, "Texture clamp", struct.pack("<i", 1)))

    def test_convert(self):
        plain = self.record(b"LM", "rock")
        lib = [self.screen(n, 1) for n in sorted(set(make_1105.ALIASES.values()))]
        lib += [self.screen("mark", 6), self.record(b"LmBmmD", "rock", 0, make.param(make.TEXTURE, "Name", make.name64("det")))]
        data, count = make_1105.convert(make_1105.pack([(0, b""), (1, b"m"), (2, make_1105.pack(enumerate(lib))), (3, b"names")]))
        c = dict(make_1105.chunks(data))
        out = {make_1105.text(b[8:136]): b for _, b in make_1105.chunks(c[2])}
        self.assertEqual((count, sorted(c)), (len(out), [0, 1, 2]))
        self.assertTrue(c[0])                                       # пустой список констант апрельский движок не переживёт
        self.assertEqual(out["rock"], plain)                        # блендер с деталью стал простым, хвост отрезан
        self.assertEqual(out["mark"], self.screen("mark", 4))       # MUL_2X (B^D) -> MUL_2X
        for new, old in make_1105.ALIASES.items():
            self.assertEqual(out[new][136:], out[old][136:])

    def test_1125_keeps_lightmapped_detail(self):
        """30 апреля LmBmmD уже есть и должен пройти без изменений, а BmmD появится только 8 мая."""
        detail = make.param(make.TEXTURE, "Name", make.name64("det"))
        lib = [self.screen(n, 1) for n in sorted(set(make_1105.ALIASES.values()))]
        lib += [self.record(b"LmBmmD", "rock", 0, detail), self.record(b"BmmD", "land", 0, detail)]
        data, _ = make_1125.april.convert(make_1105.pack([(0, b""), (1, b"m"), (2, make_1105.pack(enumerate(lib)))]),
                                          make_1125.CLASSES)
        out = {make_1105.text(b[8:136]): b for _, b in make_1105.chunks(dict(make_1105.chunks(data))[2])}
        self.assertEqual(out["rock"], lib[-2])
        self.assertEqual(out["land"], self.record(b"V", "land"))


if __name__ == "__main__":
    unittest.main()
