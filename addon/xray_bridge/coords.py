"""Blender (Z вверх, правая система) -> X-Ray (Y вверх, левая система): (x, y, z) -> (x, z, y).

Та же перестановка, что в аддоне blender-xray. Перестановка осей меняет «руку» системы — отражения не нужно.
"""
import math


def vec(v):
    return [float(v[0]), float(v[2]), float(v[1])]


def matrix(m):
    """mathutils.Matrix 4x4 (Blender, столбцы — оси) -> 16 чисел Fmatrix X-Ray по строкам.

    Fmatrix хранит оси в строках: i=(_11,_12,_13), j=(_21..), k=(_31..), c=(_41,_42,_43).
    Ось X Blender -> i, ось Z Blender -> j (вверх), ось Y Blender -> k.
    """
    ax = vec(m.col[0])
    ay = vec(m.col[2])
    az = vec(m.col[1])
    c = vec(m.col[3])
    return ax + [0.0] + ay + [0.0] + az + [0.0] + c + [1.0]


def camera_from_view(view_matrix, window_matrix, near, far):
    """Камера X-Ray из матриц вида и проекции Blender (вьюпорт или камера сцены)."""
    inv = view_matrix.inverted()
    pos = inv.col[3].xyz
    fwd = -inv.col[2].xyz          # камера Blender смотрит по -Z
    up = inv.col[1].xyz
    p11 = window_matrix[1][1]
    if window_matrix[3][3] != 0.0 or p11 == 0.0:
        return None                # ортографический вид: у X-Ray только перспектива
    fov_y = math.degrees(2.0 * math.atan(1.0 / p11))
    return {"pos": vec(pos), "dir": vec(fwd.normalized()), "up": vec(up.normalized()),
            "fov": fov_y, "near": float(near), "far": float(far)}
