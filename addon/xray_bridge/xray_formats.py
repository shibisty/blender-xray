"""Форматы X-Ray 1.0 (ТЧ), которые аддон пишет сам: уровень-подставка, OGF модели, DDS.

Без bpy. Структуры — по исходникам GSC 1.0007rc1:
  xrLevel.h (hdrLEVEL, hdrCFORM, fsL_*), xrCDB.h (CDB::TRI), _d3d_extensions.h (Flight),
  Fmesh.h (ogf_header, OGF_*), editors/ECore/Editor/ExportObjectOGF.cpp (OGF модели SDK).
Координаты — уже X-Ray (Y вверх, левая система).
"""
import os
import struct

# --- чанки X-Ray: u32 id, u32 size, данные


def chunk(cid, data):
    return struct.pack("<II", cid, len(data)) + bytes(data)


# --- уровень --------------------------------------------------------------------------------------

fsL_HEADER, fsL_SHADERS, fsL_VISUALS, fsL_PORTALS = 1, 2, 3, 4
fsL_LIGHT_DYNAMIC, fsL_GLOWS, fsL_SECTORS, fsL_VB, fsL_IB = 6, 7, 8, 9, 10
fsP_Portals, fsP_Root = 1, 2
XRCL_PRODUCTION_VERSION = 14
CFORM_CURRENT_VERSION = 4
D3DLIGHT_DIRECTIONAL = 3

OGF_HEADER, OGF_TEXTURE, OGF_VERTICES, OGF_INDICES = 1, 2, 3, 4
OGF_CHILDREN, OGF_CHILDREN_L = 9, 10
MT_NORMAL, MT_HIERRARHY = 0, 1
MT_SKELETON_GEOMDEF_ST, MT_SKELETON_RIGID = 5, 10
OGF_S_BONE_NAMES, OGF_S_IKDATA = 13, 16
OGF_VERTEXFORMAT_FVF_1L = 0x12071980                   # vertBoned1W: P, N, T, B, u, v, u32 кость — 60 байт
OGF_FORMAT_VERSION = 4
D3DFVF_XYZ_NORMAL_TEX1 = 0x002 | 0x010 | (1 << 8)      # 32 байта на вершину


def ogf_header(mtype, bmin, bmax):
    c = [(bmin[i] + bmax[i]) * 0.5 for i in range(3)]
    r = max(((bmax[0] - bmin[0]) ** 2 + (bmax[1] - bmin[1]) ** 2 + (bmax[2] - bmin[2]) ** 2) ** 0.5 * 0.5, 0.001)
    # u8 format, u8 type, u16 shader_id, bbox (6f), bsphere (4f) — 44 байта
    return struct.pack("<BBH6f4f", OGF_FORMAT_VERSION, mtype, 0, *bmin, *bmax, *c, r)


def write_stage(level_dir, ground_y, extent=10000.0):
    """Пустой уровень для сцены Blender: один сектор без геометрии, CForm — плоскость под сценой (нужна движку
    для поиска сектора объектов и hemi), солнце (R2 требует его в списке света), один невидимый блик (R1)."""
    os.makedirs(level_dir, exist_ok=True)
    e = float(extent)
    y = float(ground_y)
    bmin, bmax = (-e, y - 1.0, -e), (e, y + 1.0, e)

    # level
    shaders = struct.pack("<I", 1) + b"\0"                              # [0] — «зарезервированный» пустой
    root = chunk(OGF_HEADER, ogf_header(MT_HIERRARHY, bmin, bmax)) + chunk(OGF_CHILDREN_L, struct.pack("<I", 0))
    visuals = chunk(0, root)
    # солнце: Flight = u32 type, 3x Fcolor, position, direction, range, falloff, att0..2, theta, phi (104 байта)
    sun = struct.pack("<I", 0) + struct.pack("<I12f3f3f7f", D3DLIGHT_DIRECTIONAL,
                                              1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0,
                                              0, 0, 0, -0.3, -0.8, -0.5,
                                              1000, 0, 1, 0, 0, 0, 0)
    glow = struct.pack("<4fH", 0.0, -100000.0, 0.0, 0.01, 0)          # R1: «Can't find glows» без него
    sector = chunk(fsP_Portals, b"") + chunk(fsP_Root, struct.pack("<I", 0))
    level = (chunk(fsL_HEADER, struct.pack("<HH", XRCL_PRODUCTION_VERSION, 0)) +
             chunk(fsL_SHADERS, shaders) +
             chunk(fsL_VISUALS, visuals) +
             chunk(fsL_PORTALS, b"") +
             chunk(fsL_LIGHT_DYNAMIC, sun) +
             chunk(fsL_GLOWS, glow) +
             chunk(fsL_SECTORS, chunk(0, sector)))
    geom = chunk(fsL_VB, struct.pack("<I", 0)) + chunk(fsL_IB, struct.pack("<I", 0))

    # level.cform: hdrCFORM (36 байт) + вершины + CDB::TRI (3x u32 + u32: material:14, shadows:1, wm:1, sector:16)
    verts = [(-e, y, -e), (e, y, -e), (e, y, e), (-e, y, e)]
    tris = [(0, 2, 1), (0, 3, 2)]
    cform = struct.pack("<III6f", CFORM_CURRENT_VERSION, len(verts), len(tris), *bmin, *bmax)
    for v in verts:
        cform += struct.pack("<3f", *v)
    for t in tris:
        cform += struct.pack("<4I", t[0], t[1], t[2], 0)

    files = {"level": level, "level.geom": geom, "level.geomx": geom, "level.cform": cform, "level.ltx": b""}
    for name, data in files.items():
        with open(os.path.join(level_dir, name), "wb") as f:
            f.write(data)


# --- OGF модели -----------------------------------------------------------------------------------

def ogf_mesh_part(texture, shader, verts, indices):
    """verts: numpy float32 (N, 8) — px,py,pz, nx,ny,nz, u,v в X-Ray; indices: numpy uint16, обход X-Ray."""
    import numpy as np
    verts = np.ascontiguousarray(verts, dtype=np.float32)
    indices = np.ascontiguousarray(indices, dtype=np.uint16)
    bmin = tuple(float(x) for x in verts[:, :3].min(axis=0))
    bmax = tuple(float(x) for x in verts[:, :3].max(axis=0))
    vb = struct.pack("<II", D3DFVF_XYZ_NORMAL_TEX1, len(verts)) + verts.tobytes()
    ib = struct.pack("<I", len(indices)) + indices.tobytes()
    return (chunk(OGF_HEADER, ogf_header(MT_NORMAL, bmin, bmax)) +
            chunk(OGF_TEXTURE, texture.encode("cp1251") + b"\0" + shader.encode("cp1251") + b"\0") +
            chunk(OGF_VERTICES, vb) +
            chunk(OGF_INDICES, ib)), bmin, bmax


def ogf_model(parts, rigid=False):
    """parts: [(texture, shader, verts, indices)]. Одна часть — MT_NORMAL, несколько — MT_HIERRARHY (как SDK).
    rigid=True — жёсткая модель со скелетом из одной кости (ogf_rigid): формат ЧН/ЗП для DX10."""
    if rigid:
        return ogf_rigid(parts)
    built = [ogf_mesh_part(*p) for p in parts if len(p[3])]
    if not built:
        return None
    if len(built) == 1:
        return built[0][0]
    bmin = tuple(min(b[1][i] for b in built) for i in range(3))
    bmax = tuple(max(b[2][i] for b in built) for i in range(3))
    children = b"".join(chunk(i, b[0]) for i, b in enumerate(built))
    return chunk(OGF_HEADER, ogf_header(MT_HIERRARHY, bmin, bmax)) + chunk(OGF_CHILDREN, children)


def tangents(verts, indices):
    """Касательная и бинормаль по UV (numpy, накопление по треугольникам, ортогонализация к нормали)."""
    import numpy as np
    p = verts[:, 0:3].astype(np.float64)
    n = verts[:, 3:6].astype(np.float64)
    uv = verts[:, 6:8].astype(np.float64)
    tri = indices.reshape(-1, 3).astype(np.int64)
    e1 = p[tri[:, 1]] - p[tri[:, 0]]
    e2 = p[tri[:, 2]] - p[tri[:, 0]]
    d1 = uv[tri[:, 1]] - uv[tri[:, 0]]
    d2 = uv[tri[:, 2]] - uv[tri[:, 0]]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(r) < 1e-20, 1.0, r)[:, None]
    ft = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r
    fb = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r
    t = np.zeros_like(p)
    b = np.zeros_like(p)
    for k in range(3):
        np.add.at(t, tri[:, k], ft)
        np.add.at(b, tri[:, k], fb)
    t -= n * np.sum(n * t, axis=1, keepdims=True)
    ln = np.linalg.norm(t, axis=1)
    # вырожденные UV: любой перпендикуляр к нормали
    alt = np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, [[0.0, 1.0, 0.0]], [[1.0, 0.0, 0.0]]))
    bad = ln < 1e-12
    t[bad] = alt[bad]
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    bn = np.cross(n, t)
    sign = np.where(np.sum(bn * b, axis=1) < 0.0, -1.0, 1.0)[:, None]
    return t.astype(np.float32), (bn * sign).astype(np.float32)


def ogf_rigid_part(texture, shader, verts, indices):
    """Часть жёсткой модели: MT_SKELETON_GEOMDEF_ST, вершины vertBoned1W (все на кости 0)."""
    import numpy as np
    verts = np.ascontiguousarray(verts, dtype=np.float32)
    indices = np.ascontiguousarray(indices, dtype=np.uint16)
    t, b = tangents(verts, indices)
    vb1 = np.zeros((len(verts), 15), np.float32)        # последний столбец — u32 0 (кость), биты 0.0f
    vb1[:, 0:6] = verts[:, 0:6]
    vb1[:, 6:9] = t
    vb1[:, 9:12] = b
    vb1[:, 12:14] = verts[:, 6:8]
    bmin = tuple(float(x) for x in verts[:, :3].min(axis=0))
    bmax = tuple(float(x) for x in verts[:, :3].max(axis=0))
    vb = struct.pack("<II", OGF_VERTEXFORMAT_FVF_1L, len(verts)) + vb1.tobytes()
    ib = struct.pack("<I", len(indices)) + indices.tobytes()
    return (chunk(OGF_HEADER, ogf_header(MT_SKELETON_GEOMDEF_ST, bmin, bmax)) +
            chunk(OGF_TEXTURE, texture.encode("cp1251") + b"\0" + shader.encode("cp1251") + b"\0") +
            chunk(OGF_VERTICES, vb) +
            chunk(OGF_INDICES, ib)), bmin, bmax


def ogf_rigid(parts):
    """Жёсткая модель (MT_SKELETON_RIGID) с одной костью, как пропсы игры. Вершины несут касательные:
    DX10-рендеры ЧН/ЗП (R3/R4) строят input layout по шейдеру, а он ждёт TANGENT/BINORMAL; у OGF_VERTICES
    с FVF их нет, layout не создаётся и геометрия рисуется с чужим форматом вершин."""
    built = [ogf_rigid_part(*p) for p in parts if len(p[3])]
    if not built:
        return None
    bmin = tuple(min(b[1][i] for b in built) for i in range(3))
    bmax = tuple(max(b[2][i] for b in built) for i in range(3))
    c = [(bmin[i] + bmax[i]) * 0.5 for i in range(3)]
    h = [max((bmax[i] - bmin[i]) * 0.5, 0.001) for i in range(3)]
    obb = struct.pack("<9f3f3f", 1, 0, 0, 0, 1, 0, 0, 0, 1, *c, *h)         # Fobb: rotate, translate, halfsize
    bones = struct.pack("<I", 1) + b"root\0" + b"\0" + obb
    # OGF_S_IKDATA, версия 1: материал, SBoneShape (112 байт), SJointIKData (76), поворот и смещение покоя,
    # масса, центр масс. Нулевые поворот/смещение -> bind_transform и m2b единичные.
    shape = struct.pack("<HH", 0, 0) + struct.pack("<15f", 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0) + \
        struct.pack("<4f", 0, 0, 0, 0) + struct.pack("<8f", 0, 0, 0, 0, 0, 0, 0, 0)
    joint = struct.pack("<I", 0) + struct.pack("<12f", *([0.0] * 12)) + struct.pack("<2fI3f", 1.0, 1.0, 0, 0, 0, 0)
    ik = struct.pack("<I", 1) + b"default\0" + shape + joint + struct.pack("<3f3ff3f", 0, 0, 0, 0, 0, 0, 1.0, *c)
    children = b"".join(chunk(i, b[0]) for i, b in enumerate(built))
    return (chunk(OGF_HEADER, ogf_header(MT_SKELETON_RIGID, bmin, bmax)) + chunk(OGF_CHILDREN, children) +
            chunk(OGF_S_BONE_NAMES, bones) + chunk(OGF_S_IKDATA, ik))


U16_TRIS = 65535 // 3       # столько треугольников гарантированно умещается в u16-индексы


def split_u16(vx, loops):
    """vx: (L, 8) атрибуты по углам; loops: (T*3,) индексы углов. Возвращает [(verts, u16 indices)];
    части больше 65535 вершин режутся по треугольникам (numpy, без циклов по вершинам)."""
    import numpy as np
    used, inv = np.unique(loops, return_inverse=True)
    if len(used) <= 65535:
        return [(vx[used], inv.astype(np.uint16))]
    out = []
    for t0 in range(0, len(loops), U16_TRIS * 3):
        part = loops[t0:t0 + U16_TRIS * 3]
        u, i = np.unique(part, return_inverse=True)
        out.append((vx[u], i.astype(np.uint16)))
    return out


# --- DDS (A8R8G8B8 без мипов) ---------------------------------------------------------------------

def write_dds_bgra(path, w, h, bgra_top_down):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    hdr = struct.pack("<4sIIIIIII11I", b"DDS ", 124, 0x100F, h, w, w * 4, 0, 1, *([0] * 11))
    pf = struct.pack("<IIIIIIII", 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack("<IIII", 0x1000, 0, 0, 0) + struct.pack("<I", 0)
    with open(path, "wb") as f:
        f.write(hdr + pf + caps + bytes(bgra_top_down))


# --- жёсткие модели ЧН/ЗП: куски в пределах сжатия вершин -----------------------------------------
# Движок переводит vertBoned1W в формат GPU vertHW_1W (FSkinned.cpp): позиция — s16 с диапазоном ±12 м,
# UV — s16 с диапазоном ±16. Всё, что дальше, обрезается. Поэтому модель режется на куски по 10 м
# (каждый — отдельный объект хоста со своим смещением), крупные треугольники делятся, UV сдвигаются
# на целое число повторов (для тайлящихся текстур картинка та же).
RIGID_CELL = 10.0       # м: вершины куска — не дальше CELL/2 + RIGID_EDGE от центра ячейки (< 12)
RIGID_EDGE = 5.0        # м: самый длинный край треугольника после деления
RIGID_UV_EDGE = 30.0    # повторов UV на край: длиннее не влезает в ±16 даже со своим сдвигом у треугольника
RIGID_UV_SPAN = 28.0    # размах UV куска, который ещё помещается в ±16 одним сдвигом
RIGID_TRI_BUDGET = 4    # деление не больше чем в столько раз (+ 50 тыс.) по числу треугольников части


def _tessellate(v, t, lp, luv, max_iter=12):
    """Делит треугольники с краем длиннее lp (позиция) или luv (UV) на 4, пока такие есть. v: (N, 8).
    Рост числа треугольников ограничен (RIGID_TRI_BUDGET): огромные треугольники дальше не делятся,
    их вершины за пределами сжатия движок обрежет, но аддон не уйдёт в миллионы треугольников."""
    import numpy as np
    budget = len(t) * RIGID_TRI_BUDGET + 50000
    for _ in range(max_iter):
        p = v[t][:, :, 0:3]
        uv = v[t][:, :, 6:8]
        ep = np.stack([p[:, 1] - p[:, 0], p[:, 2] - p[:, 1], p[:, 0] - p[:, 2]], axis=1)
        eu = np.stack([uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 1], uv[:, 0] - uv[:, 2]], axis=1)
        big = (np.linalg.norm(ep, axis=2).max(axis=1) > lp) | (np.abs(eu).max(axis=(1, 2)) > luv)
        if not big.any() or len(t) + 3 * int(big.sum()) > budget:
            break
        tb = t[big]
        a, b, c = tb[:, 0], tb[:, 1], tb[:, 2]

        def mid(x, y):
            m = (v[x] + v[y]) * 0.5
            n = m[:, 3:6]
            m[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            return m

        k = len(tb)
        base = len(v)
        v = np.concatenate([v, mid(a, b), mid(b, c), mid(c, a)]).astype(np.float32)
        ab = base + np.arange(k)
        bc = ab + k
        ca = bc + k
        new = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1),
                              np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)])
        t = np.concatenate([t[~big], new])
    return v, t


def _uv_fit(v, t):
    """Сдвиг UV куска на целые повторы в ±16. v, t — локальные (вершины только этого куска)."""
    import numpy as np
    uv = v[:, 6:8]
    lo, hi = uv.min(axis=0), uv.max(axis=0)
    if np.all(hi - lo <= RIGID_UV_SPAN):
        v = v.copy()
        v[:, 6:8] -= np.round((lo + hi) * 0.5)
        return v, t
    # большой размах: у каждого треугольника свои вершины и свой сдвиг
    v = v[t.reshape(-1)].copy()
    tuv = v[:, 6:8].reshape(-1, 3, 2)
    shift = np.round((tuv.min(axis=1) + tuv.max(axis=1)) * 0.5)
    v[:, 6:8] = (tuv - shift[:, None, :]).reshape(-1, 2)
    return v, np.arange(len(v), dtype=np.int64).reshape(-1, 3)


def rigid_pieces(parts):
    """parts: [(texture, shader, verts, indices)] в координатах объекта (X-Ray). Возвращает
    [(offset xyz, [(texture, shader, verts, u16 indices)])]: вершины куска — относительно offset, в пределах
    сжатия vertHW_1W. Маленькие модели (до 20 м) — один кусок с центром в центре рамки."""
    import numpy as np
    parts = [(tx, sh, np.asarray(v, np.float32), np.asarray(i).reshape(-1, 3).astype(np.int64))
             for tx, sh, v, i in parts if len(i)]
    if not parts:
        return []
    used = [p[2][np.unique(p[3])][:, 0:3] for p in parts]
    lo = np.min([u.min(axis=0) for u in used], axis=0)
    hi = np.max([u.max(axis=0) for u in used], axis=0)
    single = bool(np.all(hi - lo <= 2.0 * RIGID_CELL))
    cells = {}
    for tx, sh, v, t in parts:
        if single:
            v, t = _tessellate(v, t, float("inf"), RIGID_UV_EDGE)
            keys = np.zeros((len(t), 3), np.int64)
        else:
            v, t = _tessellate(v, t, RIGID_EDGE, RIGID_UV_EDGE)
            keys = np.floor(v[t][:, :, 0:3].mean(axis=1) / RIGID_CELL).astype(np.int64)
        uk, inv = np.unique(keys, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        order = np.argsort(inv, kind="stable")
        bounds = np.concatenate([[0], np.cumsum(np.bincount(inv, minlength=len(uk)))])
        for ci, key in enumerate(uk):
            tc = t[order[bounds[ci]:bounds[ci + 1]]]
            u, li = np.unique(tc.reshape(-1), return_inverse=True)
            lv = v[u].copy()
            lt = li.reshape(-1, 3)
            off = (lo + hi) * 0.5 if single else (key.astype(np.float64) + 0.5) * RIGID_CELL
            lv[:, 0:3] -= off.astype(np.float32)
            lv, lt = _uv_fit(lv, lt)
            k = tuple(int(x) for x in key)
            cell = cells.setdefault(k, (tuple(float(x) for x in off), []))
            for sv, si in split_u16(lv, lt.reshape(-1)):
                cell[1].append((tx, sh, sv, si))
    return [cells[k] for k in sorted(cells)]


def ogf_pieces(parts, rigid=False):
    """[(offset, ogf)]: одна модель как раньше или (rigid) куски жёсткой модели со смещениями."""
    if not rigid:
        ogf = ogf_model(parts)
        return [((0.0, 0.0, 0.0), ogf)] if ogf else []
    out = []
    for off, cparts in rigid_pieces(parts):
        ogf = ogf_rigid(cparts)
        if ogf:
            out.append((off, ogf))
    return out
