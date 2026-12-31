"""Архивы билдов 2003 года: распаковка LZO1X и оба вида списка файлов (hosts/build-dev/lzo1x.py, xrp.py)."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hosts", "build-dev"))
import lzhuf  # noqa: E402
import lzo1x  # noqa: E402
import xrp  # noqa: E402

END = b"\x11\0\0"


def stored(data):
    """Поток LZO1X из одних литералов: до 238 байт."""
    return bytes([17 + len(data)]) + data + END


def archive(entries, files):
    return struct.pack("<II", 0, len(files)) + files + struct.pack("<II", 0x80000001, len(entries)) + entries


class LzoTest(unittest.TestCase):
    def test_literals(self):
        self.assertEqual(lzo1x.decompress(stored(b"stalker"), 7), b"stalker")

    def test_long_literals(self):
        data = bytes(range(256)) + b"tail" * 11
        packed = b"\0\0" + bytes([len(data) - 3 - 15 - 255]) + data
        self.assertEqual(lzo1x.decompress(packed + END, len(data)), data)

    def test_overlapping_match(self):
        # «ab», затем совпадение длиной 9 на расстоянии 2: 001LLLLL, расстояние - 1 << 2
        self.assertEqual(lzo1x.decompress(bytes([19]) + b"ab" + bytes([0x20 | 7]) + struct.pack("<H", 1 << 2) + END, 11), b"abababababa")

    def test_damaged(self):
        with self.assertRaises(ValueError):
            lzo1x.decompress(stored(b"stalker"), 8)
        with self.assertRaises(ValueError):
            lzo1x.decompress(bytes([18]) + b"a" + bytes([0x27]) + struct.pack("<H", 9 << 2) + END, 10)


class ArchiveTest(unittest.TestCase):
    def read(self, m):
        return {n: xrp.unpack(m[p:p + s], plain, real) for n, plain, p, s, real in xrp.files(m)}

    def test_lzhuf_list(self):
        a = lzhuf.compress(b"first")
        e = b"A.ltx\0" + struct.pack("<III", 0, 8, len(a)) + b"b\\c.ini\0" + struct.pack("<III", 1, 8 + len(a), 3)
        self.assertEqual(self.read(archive(lzhuf.compress(e), a + b"two")), {"a.ltx": b"first", "b\\c.ini": b"two"})

    def test_lzo_list(self):
        a = stored(b"first")
        e = b"A.ltx\0" + struct.pack("<III", 8, 5, len(a)) + b"b\\c.ini\0" + struct.pack("<III", 8 + len(a), 3, 3)
        self.assertEqual(self.read(archive(lzhuf.compress(e), a + b"two")), {"a.ltx": b"first", "b\\c.ini": b"two"})


if __name__ == "__main__":
    unittest.main()
