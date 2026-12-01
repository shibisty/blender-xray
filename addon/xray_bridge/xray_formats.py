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
