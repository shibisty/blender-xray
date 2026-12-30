"""Запечённый свет билдов 2002 года: сцена -> xrb_lc (tools/xrb_lc) -> карты освещения и модели для хоста.

Рендер 2002 года теней статики не считает — их заранее запекал компилятор уровней xrLC. xrb_lc делает то же со
сценой Blender: крупным граням — карты освещения, мелким и листве — цвет вершин. Модуль не зависит от bpy.
"""
import hashlib
import os
import struct
import subprocess
import threading

import numpy as np

from . import xray_formats as xf

MAGIC_IN, MAGIC_OUT, VERSION = 0x434C5258, 0x524C5258, 1
SUN, POINT, SPOT = 0, 1, 2
FVF_VERTEX, FVF_LIGHTMAP = 0x142, 0x202         # XYZ|DIFFUSE|TEX1, XYZ|TEX2
STRIDE = {FVF_VERTEX: 24, FVF_LIGHTMAP: 28}
# имена условные: настоящий шейдер своего билда подставляет мост (load_part)
SHADER_LIGHTMAP, SHADER_VERTEX, SHADER_LEAF = "xrb_lit\\lightmap", "xrb_lit\\vertex", "xrb_lit\\leaf"
PREFIX = "lm_"
EDGE = 0.5          # м: грани с более длинным ребром получают карту освещения, остальные — свет в вершинах
PAGE = 1024


def tool_path(host_exe):
    """runtime\\<билд>\\bin\\XR_3DA.exe -> runtime\\tools\\xrb_lc.exe"""
    runtime = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(host_exe))))
    return os.path.join(runtime, "tools", "xrb_lc.exe")


def light_records(sun, lights):
    """sun: {"dir", "color"} или None; lights: параметры light.put. Свет 2002 года кончается на единице: солнце
    ярче неё приводится к ней с сохранением оттенка, иначе освещённая сторона залита белым без полутонов."""
    out = []
    if sun:
        c = [float(x) for x in sun["color"]]
        k = max(1.0, max(c))
        out.append((SUN, (0.0, 0.0, 0.0), sun["dir"], [x / k for x in c], 1e6, 0.0, 0.0))
    for p in lights:
        spot = p["type"] == "spot"
        half = min(max(float(p["cone"]), 0.02), 3.1) * 0.5
        out.append((SPOT if spot else POINT, p["pos"], p["dir"], p["color"], float(p["range"]),
                    float(np.cos(half * 0.8)), float(np.cos(half))))
    return [struct.pack("<I12f", t, *pos, *d, *c, r, ci, co) for t, pos, d, c, r, ci, co in out]


def pack_scene(parts, records, texture_file, density=20.0, samples=4, ambient=(0.4, 0.43, 0.5), sky=0):
    """parts: [(texture, shader, verts (N, 8), indices)] в мировых координатах X-Ray. Возвращает (куски, digest)."""
    mats = {}
    for tex, _sh, _v, _i in parts:
        mats.setdefault(tex, len(mats))
    head = [struct.pack("<II2f2I3fI", MAGIC_IN, VERSION, float(density), EDGE, int(samples), PAGE, *ambient, int(sky)),
            struct.pack("<I", len(records)), *records, struct.pack("<I", len(mats))]
    for tex in mats:
        name = texture_file(tex).encode("utf-8")
        head.append(struct.pack("<I", len(name)) + name)
    head.append(struct.pack("<I", len(parts)))
    out = [b"".join(head)]
    for tex, _sh, v, i in parts:
        v = np.ascontiguousarray(v, np.float32)
        i = np.ascontiguousarray(np.asarray(i).reshape(-1), np.uint32)
        out.append(struct.pack("<3I", mats[tex], len(v), len(i)))
        out.append(v.data)
        out.append(i.data)
    h = hashlib.sha1()
    for b in out:
        h.update(b)
    return out, h.hexdigest()


def compile_scene(exe, pieces, work_dir, tex_dir, digest, progress=None, cancel=None, log=print):
    """Запустить xrb_lc. Карты — в tex_dir под именами lm_<digest>_<n>.dds; карты прошлых сцен удаляются."""
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(tex_dir, exist_ok=True)
    src, dst = os.path.join(work_dir, "scene.xrlc"), os.path.join(work_dir, "baked.xrlc")
    prefix = PREFIX + digest[:12] + "_"
    for n in os.listdir(tex_dir):
        if n.startswith(PREFIX) and n.endswith(".dds"):
            os.remove(os.path.join(tex_dir, n))
    try:
        with open(src, "wb") as f:
            for b in pieces:
                f.write(b)
        p = subprocess.Popen([exe, src, dst, tex_dir, prefix], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) |
                             getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
        state = {"f": 0.0, "err": ""}

        def read():
            for line in p.stdout:
                kind, _, text = line.decode("utf-8", "replace").strip().partition(" ")
                if kind == "P":
                    state["f"] = float(text)
                elif kind == "E":
                    state["err"] = text
                elif kind == "I":
                    log("xrb_lc: " + text)
        t = threading.Thread(target=read, daemon=True)
        t.start()
        while True:
            try:
                p.wait(0.25)
                break
            except subprocess.TimeoutExpired:
                if cancel is not None and cancel():
                    p.kill()
                    p.wait()
                    raise RuntimeError("cancelled") from None
                if progress is not None:
                    progress(state["f"])
        t.join(5.0)
        if p.returncode:
            raise RuntimeError("xrb_lc: %s" % (state["err"] or "exit code %d" % p.returncode))
        with open(dst, "rb") as f:
            return f.read(), "xrb\\" + prefix
    finally:
        for n in (src, dst):
            if os.path.isfile(n):
                os.remove(n)


def baked_models(data, parts, lightmap_prefix):
    """Результат xrb_lc -> модели OGF для object.put (координаты мировые)."""
    magic, version, _pages, count = struct.unpack_from("<4I", data, 0)
    if magic != MAGIC_OUT or version != VERSION:
        raise RuntimeError("xrb_lc: unexpected result, rebuild the tool")
    p = 16
    for _ in range(count):
        part, page, nv, ni = struct.unpack_from("<IiII", data, p)
        p += 16
        tex = parts[part][0]
        if page >= 0:
            fvf, sh, tex = FVF_LIGHTMAP, SHADER_LIGHTMAP, "%s,%s%d" % (tex, lightmap_prefix, page)
        else:
            fvf, sh = FVF_VERTEX, SHADER_VERTEX if page == -1 else SHADER_LEAF
        size = nv * STRIDE[fvf]
        vb = data[p:p + size]
        ib = data[p + size:p + size + ni * 2]
        p += size + ni * 2
        pos = np.frombuffer(vb, np.uint8).reshape(nv, -1)[:, :12].copy().view(np.float32)
        yield (xf.chunk(xf.OGF_HEADER, xf.ogf_header(xf.MT_NORMAL, tuple(map(float, pos.min(axis=0))),
                                                     tuple(map(float, pos.max(axis=0))))) +
               xf.chunk(xf.OGF_TEXTURE, tex.encode("cp1251") + b"\0" + sh.encode("cp1251") + b"\0") +
               xf.chunk(xf.OGF_VERTICES, struct.pack("<II", fvf, nv) + vb) +
               xf.chunk(xf.OGF_INDICES, struct.pack("<I", ni) + ib))
