"""«Мир библиотеки» funnystalker (xray-1.7, ветка mm): формат, геометрию которого трассирует RendererNG.

Без bpy. Структуры — по исходникам движка, src/Core/xrCore/common:
  LibraryWorld.hpp (ячейка, модель, world.ltx, cells.json), LibraryStream.hpp (materials.json), LibraryTexture.hpp (DDS).
Папка: <dir>/rawdata/worlds/<мир>/… и <dir>/rawdata/{assets/mesh,textures/s2}/….
Координаты — уже X-Ray (Y вверх, левая система), метры.
"""
import hashlib
import json
import math
import os
import shutil
import struct
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .xray_formats import chunk

LW_HEAD, LW_PLACEMENTS, LW_LOD = 1, 2, 16
KIND_OPAQUE, KIND_CUT, KIND_BLEND = 0, 1, 2
CELL_SIDE = 200000.0        # одна ячейка на всю сцену: камера всегда внутри неё
BOUNDS = 64.0               # границы мира: движок размечает по ним карту воды (её нет), сцену они не режут
MAX_SIDE = 4096             # предел движка (lw_tex)


def _head(magic, fields):
    d = {"magic": magic, "version": 0}
    d.update(fields)
    return chunk(LW_HEAD, json.dumps(d, separators=(",", ":")).encode("utf-8"))


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    part = path + ".part"
    with open(part, "wb") as f:
        f.write(data)
    os.replace(part, path)


# --- модель ---------------------------------------------------------------------------------------

def mesh_file(parts):
    """parts: [(материал, вид, двусторонний, вершины (N, 8): xyz, нормаль, uv; индексы)] -> (ключ, байты файла)."""
    verts, idx, ranges, heads = [], [], [], []
    base = first = 0
    for n, (mat, kind, two_sided, v, i) in enumerate(parts):
        i = np.asarray(i, np.uint32).reshape(-1)
        verts.append(np.asarray(v, np.float32))
        idx.append(i + base)
        ranges.append([n, first, len(i) // 3])
        heads.append({"slot": n, "material": mat, "texture": "", "kind": int(kind), "two_sided": bool(two_sided)})
        base += len(v)
        first += len(i) // 3
    v = np.concatenate(verts)
    i = np.concatenate(idx)
    wide = len(v) > 65535
    nor = np.zeros((len(v), 4), np.int8)
    nor[:, :3] = np.clip(np.rint(v[:, 3:6] * 127.0), -127, 127)
    lod = (chunk(LW_LOD, v[:, 0:3].tobytes()) + chunk(LW_LOD + 1, nor.tobytes()) +
           chunk(LW_LOD + 2, v[:, 6:8].tobytes()) + chunk(LW_LOD + 3, i.astype(np.uint32 if wide else np.uint16).tobytes()))
    key = hashlib.sha1(lod + repr(heads).encode("utf-8")).hexdigest()[:24]
    head = _head("SMWM", {
        "key": key, "name": key,
        "box": [[float(x) for x in v[:, 0:3].min(axis=0)], [float(x) for x in v[:, 0:3].max(axis=0)]],
        "parts": heads,
        "lods": [{"error": 0.0, "points": len(v), "triangles": first, "wide": wide, "ranges": ranges}],
    })
    return key, head + lod


# --- ячейка ---------------------------------------------------------------------------------------

def cell_file(placements, lights):
    """placements: [(ключ модели, Fmatrix 16 чисел по строкам)]; lights — словари в мировых координатах."""
    keys = {}
    rec = bytearray()
    for n, (key, m) in enumerate(placements):
        model = keys.setdefault(key, len(keys))
        rec += struct.pack("<IIQ12f", model, 0, n + 1, m[0], m[1], m[2], m[4], m[5], m[6],
                           m[8], m[9], m[10], m[12], m[13], m[14])
    return _head("SMWC", {
        "layer": "scene", "tag": "", "source": "blender", "level": 0, "ix": 0, "iy": 0, "corner": [0, 0, 0],
        "models": [{"key": k} for k in keys], "lights": lights, "instances": len(placements),
    }) + chunk(LW_PLACEMENTS, bytes(rec))


def lamp(kind, pos, direction, color, intensity, rng, cone=(0.0, 0.0), shadows=True):
    """color — линейный: движок возводит цвет в 2,2 и режет по единице, поэтому яркость уходит в силу."""
    top = max(max(color), 1e-6)
    return {
        "kind": kind, "pos": [float(x) for x in pos], "dir": [float(x) for x in direction],
        "color": [max(float(c) / top, 0.0) ** (1.0 / 2.2) for c in color],
        "intensity": float(intensity) * top, "range": float(rng), "cone": [float(x) for x in cone],
        "shadows": bool(shadows),
    }


# --- текстуры BC1/BC3 -----------------------------------------------------------------------------

def _blocks(px):
    h, w = px.shape[:2]
    return px.reshape(h // 4, 4, w // 4, 4, -1).transpose(0, 2, 1, 3, 4).reshape(-1, 16, px.shape[2])


def _bc1(rgb):
    """(N, 16, 3) float 0..255 -> (N, 8) байт: концы — по главной оси цветов блока, четыре цвета."""
    mean = rgb.mean(axis=1, keepdims=True)
    d = rgb - mean
    cov = np.einsum("nij,nik->njk", d, d)
    axis = np.ones((len(rgb), 3), np.float32)
    for _ in range(6):
        axis = np.einsum("njk,nk->nj", cov, axis)
        axis /= np.maximum(np.abs(axis).max(axis=1, keepdims=True), 1e-6)
    axis /= np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-6)
    t = np.einsum("nij,nj->ni", d, axis)
    ends = [np.clip(mean[:, 0] + axis * t.max(axis=1)[:, None], 0, 255), np.clip(mean[:, 0] + axis * t.min(axis=1)[:, None], 0, 255)]
    c = []
    for e in ends:
        q = np.rint(e * np.array([31, 63, 31]) / 255.0).astype(np.uint32)
        c.append((q[:, 0] << 11) | (q[:, 1] << 5) | q[:, 2])
    c0, c1 = np.maximum(c[0], c[1]), np.minimum(c[0], c[1])                 # c0 > c1 — режим четырёх цветов

    def back(v):
        r, g, b = v >> 11, (v >> 5) & 63, v & 31
        return np.stack([r * 255.0 / 31, g * 255.0 / 63, b * 255.0 / 31], axis=1)
    p0, p1 = back(c0), back(c1)
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3], axis=1)
    err = ((rgb[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(axis=3)
    pick = err.argmin(axis=2).astype(np.uint32)
    pick[c0 == c1] = 0                                                       # одинаковые концы: индекс 3 был бы чёрным
    bits = (pick << (2 * np.arange(16, dtype=np.uint32))).sum(axis=1).astype(np.uint32)
    out = np.empty((len(rgb), 4), np.uint16)
    out[:, 0], out[:, 1], out[:, 2], out[:, 3] = c0, c1, bits & 0xFFFF, bits >> 16
    return out.view(np.uint8).reshape(-1, 8)


def _bc4(a):
    """(N, 16) float 0..255 -> (N, 8) байт: альфа BC3, восемь ступеней."""
    a0, a1 = np.rint(a.max(axis=1)), np.rint(a.min(axis=1))
    k = np.arange(1, 7)
    pal = np.concatenate([a0[:, None], a1[:, None], ((7 - k) * a0[:, None] + k * a1[:, None]) / 7.0], axis=1)
    pick = np.abs(a[:, :, None] - pal[:, None, :]).argmin(axis=2).astype(np.uint64)
    pick[a0 == a1] = 0
    bits = np.zeros(len(a), np.uint64)
    for n in range(16):
        bits |= pick[:, n] << np.uint64(3 * n)
    out = np.empty((len(a), 8), np.uint8)
    out[:, 0], out[:, 1] = a0, a1
    for n in range(6):
        out[:, 2 + n] = (bits >> np.uint64(8 * n)) & np.uint64(0xFF)
    return out


def _side(n):
    """Ближайшая степень двойки: только такие стороны дают движку всю цепочку уровней."""
    return int(min(max(2 ** round(math.log2(max(n, 1))), 4), MAX_SIDE))


def _resample(px, w, h):
    """Билинейно, с повтором по краям (текстуры материалов повторяются)."""
    sh, sw = px.shape[:2]
    if (sw, sh) == (w, h):
        return px

    def axis(n, m):
        x = (np.arange(n) + 0.5) * m / n - 0.5
        lo = np.floor(x).astype(np.int64)
        return lo % m, (lo + 1) % m, (x - lo).astype(np.float32)
    x0, x1, fx = axis(w, sw)
    y0, y1, fy = axis(h, sh)
    fx, fy = fx[None, :, None], fy[:, None, None]
    a = px[y0][:, x0] * (1 - fx) + px[y0][:, x1] * fx
    b = px[y1][:, x0] * (1 - fx) + px[y1][:, x1] * fx
    return a * (1 - fy) + b * fy


def dds_bc(rgba):
    """(h, w, 4) uint8, строки сверху вниз -> DDS: BC1, а при прозрачных точках BC3. Уровни достраивает движок."""
    px = np.asarray(rgba).astype(np.float32)
    px = _resample(px, _side(px.shape[1]), _side(px.shape[0]))
    h, w = px.shape[:2]
    alpha = bool((px[:, :, 3] < 250).any())

    def band(y):
        b = _blocks(px[y:y + 128])
        c = _bc1(b[:, :, :3])
        return (np.concatenate([_bc4(b[:, :, 3]), c], axis=1) if alpha else c).tobytes()
    with ThreadPoolExecutor(min(os.cpu_count() or 1, 6)) as pool:             # полосами: память; numpy отпускает GIL
        data = b"".join(pool.map(band, range(0, h, 128)))
    return _dds_head(w, h, alpha, len(data)) + data


def _dds_head(w, h, alpha, size):
    head = struct.pack("<4s7I44x", b"DDS ", 124, 0x81007, h, w, size, 0, 1)
    head += struct.pack("<II4s5I", 32, 4, b"DXT5" if alpha else b"DXT1", 0, 0, 0, 0, 0)
    return head + struct.pack("<5I", 0x1000, 0, 0, 0, 0)


def dds_pass(raw):
    """Содержимое .dds, уже сжатого в DXT1/DXT5, -> (DDS для движка, есть ли прозрачные точки); None — надо пережать.
    Берётся верхний уровень как есть: быстро и без повторных потерь."""
    if len(raw) < 128 or raw[:4] != b"DDS " or raw[84:88] not in (b"DXT1", b"DXT5"):
        return None
    h, w = struct.unpack_from("<II", raw, 12)
    if not all(4 <= n <= MAX_SIDE and n & (n - 1) == 0 for n in (w, h)):
        return None
    alpha = raw[84:88] == b"DXT5"
    size = w * h if alpha else w * h // 2
    data = raw[128:128 + size]
    if len(data) != size:
        return None
    if alpha:
        a = np.frombuffer(data, np.uint8).reshape(-1, 16)[:, :8].astype(np.uint64)
        a0, a1 = a[:, 0].astype(np.int32), a[:, 1].astype(np.int32)
        bits = sum(a[:, 2 + n] << np.uint64(8 * n) for n in range(6))
        clear = False
        for n in range(16):
            i = ((bits >> np.uint64(3 * n)) & np.uint64(7)).astype(np.int32)
            k = np.where(a0 > a1, 7, 5)
            v = np.where(i == 0, a0, np.where(i == 1, a1, ((k + 1 - i) * a0 + (i - 1) * a1) // k))
            v = np.where((a0 <= a1) & (i == 6), 0, np.where((a0 <= a1) & (i == 7), 255, v))
            clear = clear or bool((v < 250).any())
    else:
        c = np.frombuffer(data, np.uint16).reshape(-1, 4)
        bits = c[:, 2].astype(np.uint32) | (c[:, 3].astype(np.uint32) << 16)
        clear = bool(((c[:, 0] <= c[:, 1]) & ((bits & (bits >> 1) & 0x55555555) != 0)).any())    # три цвета и дыра
    return _dds_head(w, h, alpha, size) + data, clear


# --- запись мира ----------------------------------------------------------------------------------

class LibraryWorld:
    """Папка мира. Сетки и текстуры названы по содержимому и пишутся один раз."""

    def __init__(self, root, name="scene"):
        self.root = root
        self.name = name
        self.raw = os.path.join(root, "rawdata")
        self.known = set()

    def reset(self):
        """Новая сессия — с чистой папки: старые сетки и текстуры никому не нужны."""
        self.known.clear()
        shutil.rmtree(self.raw, ignore_errors=True)

    def _once(self, rel, make):
        if rel not in self.known:
            path = os.path.join(self.raw, *rel.split("/"))
            if not os.path.isfile(path):
                _write(path, make())
            self.known.add(rel)

    def mesh(self, parts):
        key, data = mesh_file(parts)
        self._once("assets/mesh/%s/%s.mesh" % (key[:2], key), lambda: data)
        return key

    def texture(self, name, rgba):
        """name — [a-z0-9_]; rgba — точки (или функция, что их даёт) либо готовый DDS. Ссылка для materials.json."""
        def make():
            t = rgba() if callable(rgba) else rgba
            return t if isinstance(t, bytes) else dds_bc(t)
        self._once("textures/s2/xrb/%s.dds" % name, make)
        return "xrb/" + name

    def write(self, placements, lights, materials):
        base = os.path.join(self.raw, "worlds", self.name)
        half = CELL_SIDE / 2
        ltx = ("[world]\nformat = 0\nname = %s\ntitle = Blender\nbounds = %g, %g, %g, %g\n\n"
               "[layer_0]\nname = scene\nkind = content\naxes = xz\ncell = %g\norigin = %g, %g\nradius = %g\n" % (
                   self.name, -BOUNDS, -BOUNDS, BOUNDS, BOUNDS, CELL_SIDE, -half, -half, CELL_SIDE))
        _write(os.path.join(base, "cells", "scene", "L0", "X0Y0.cell"), cell_file(placements, lights))
        _write(os.path.join(base, "cells.json"), json.dumps({"scene": {"0": [[0, 0, ""]]}}).encode("utf-8"))
        _write(os.path.join(base, "materials.json"), json.dumps(materials, sort_keys=True).encode("utf-8"))
        _write(os.path.join(base, "world.ltx"), ltx.encode("utf-8"))
