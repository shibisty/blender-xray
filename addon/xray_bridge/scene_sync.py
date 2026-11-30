"""Сцена Blender -> хост: меши как модели OGF (из памяти), материалы -> текстуры DDS в gamedata, лампы.

Вызывается из главного потока (вьюпорт) и из потока рендера (F12) — оба с depsgraph.
"""
import hashlib
import math
import os
import zlib

import mathutils
import numpy as np

from . import coords, xray_formats as xf

DEFAULT_SHADER = "models\\model"     # шейдер движка для динамических моделей ТЧ


def _srgb8(c):
    c = max(0.0, min(1.0, float(c)))
    c = c * 12.92 if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055
    return int(round(c * 255))


def _oid(name):
    return zlib.crc32(name.encode("utf-8")) & 0x7FFFFFFF


class SceneSync:
    def __init__(self, gamedata):
        self.gamedata = gamedata
        self.objects = {}          # oid -> (geom_hash, xform)
        self.lights = {}           # lid -> params
        self.textures = set()      # уже записанные имена текстур
        self.new_textures = False

    # --- материалы ----------------------------------------------------------------------------

    def _texture_for(self, mat):
        """Имя текстуры движка (без .dds) для материала Blender."""
        if mat is None:
            return self._solid((0.8, 0.8, 0.8))
        name = mat.get("xray_texture")                          # своя текстура игры, напр. "wood\\wood_board"
        if name:
            return str(name)
        img = None
        if mat.use_nodes and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image is not None and n.image.size[0] > 0:
                    img = n.image
                    break
        if img is not None:
            return self._image(img)
        color = mat.diffuse_color[:3]
        if mat.use_nodes and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    color = n.inputs["Base Color"].default_value[:3]
                    break
        return self._solid(color)

    def _solid(self, rgb):
        c = [_srgb8(x) for x in rgb]
        name = "xrb\\c_%02x%02x%02x" % tuple(c)
        if name not in self.textures:
            path = os.path.join(self.gamedata, "textures", name + ".dds")
            if not os.path.isfile(path):
                xf.write_dds_bgra(path, 4, 4, bytes([c[2], c[1], c[0], 255]) * 16)
                self.new_textures = True
            self.textures.add(name)
        return name

    def _image(self, img):
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        px = (np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8).reshape(h, w, 4)[::-1]   # Blender — снизу вверх
        bgra = px[:, :, [2, 1, 0, 3]].tobytes()
        name = "xrb\\i_" + hashlib.sha1(bgra).hexdigest()[:16]
        if name not in self.textures:
            path = os.path.join(self.gamedata, "textures", name + ".dds")
            if not os.path.isfile(path):
                xf.write_dds_bgra(path, w, h, bgra)
                self.new_textures = True
            self.textures.add(name)
        return name

    # --- меши ---------------------------------------------------------------------------------

    def _mesh_parts(self, ob):
        me = ob.to_mesh()
        try:
            me.calc_loop_triangles()
            nt = len(me.loop_triangles)
            if nt == 0:
                return []
            nl = len(me.loops)
            vco = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", vco)
            lv = np.empty(nl, np.int32)
            me.loops.foreach_get("vertex_index", lv)
            pos = vco.reshape(-1, 3)[lv]
            nrm = np.empty(nl * 3, np.float32)
            me.corner_normals.foreach_get("vector", nrm)
            nrm = nrm.reshape(-1, 3)
            uv = np.zeros((nl, 2), np.float32)
            if me.uv_layers.active:
                t = np.empty(nl * 2, np.float32)
                me.uv_layers.active.data.foreach_get("uv", t)
                uv = t.reshape(-1, 2)
            tl = np.empty(nt * 3, np.int32)
            me.loop_triangles.foreach_get("loops", tl)
            tl = tl.reshape(-1, 3)[:, [0, 2, 1]]                    # смена «руки» осей -> обратный обход
            tm = np.empty(nt, np.int32)
            me.loop_triangles.foreach_get("material_index", tm)

            # X-Ray: (x, z, y), v сверху вниз
            vx = np.concatenate([pos[:, [0, 2, 1]], nrm[:, [0, 2, 1]],
                                 np.stack([uv[:, 0], 1.0 - uv[:, 1]], axis=1)], axis=1)
            parts = []
            mats = ob.material_slots
            for mi in np.unique(tm):
                loops = tl[tm == mi].reshape(-1)
                used, inv = np.unique(loops, return_inverse=True)
                verts = [tuple(r) for r in vx[used].tolist()]
                idx = inv.astype(np.int64).tolist()
                mat = mats[mi].material if mi < len(mats) else None
                tex = self._texture_for(mat)
                sh = str(mat.get("xray_shader", DEFAULT_SHADER)) if mat else DEFAULT_SHADER
                for v, i in xf.split_u16(verts, idx):
                    parts.append((tex, sh, v, i))
            return parts
        finally:
            ob.to_mesh_clear()

    # --- синхронизация ------------------------------------------------------------------------

    def sync(self, cli, depsgraph):
        """Отправить изменившееся. Возвращает число отправленных объектов."""
        seen, seen_l, sent = set(), set(), 0
        for inst in depsgraph.object_instances:
            ob = inst.object
            if inst.is_instance:
                key = "%s/%s/%d" % (inst.parent.name if inst.parent else "", ob.name, inst.random_id)
            else:
                key = ob.name
            if ob.type == "LIGHT":
                lid = _oid(key)
                seen_l.add(lid)
                self._sync_light(cli, lid, ob, inst.matrix_world)
                continue
            if ob.type not in ("MESH", "CURVE", "SURFACE", "META", "FONT"):
                continue
            oid = _oid(key)
            seen.add(oid)
            xform = coords.matrix(inst.matrix_world)
            parts = self._mesh_parts(ob)
            if not parts:
                continue
            ogf = xf.ogf_model(parts)
            h = hashlib.sha1(ogf).digest()
            old = self.objects.get(oid)
            if old is None or old[0] != h:
                cli.request("object.put", data=ogf, oid=oid, xform=xform, rescan=1 if self.new_textures else 0)
                self.new_textures = False
                self.objects[oid] = (h, xform)
                sent += 1
            elif old[1] != xform:
                cli.send("object.xform", oid=oid, xform=xform)
                self.objects[oid] = (h, xform)
        for oid in [o for o in self.objects if o not in seen]:
            cli.send("object.remove", oid=oid)
            del self.objects[oid]
        for lid in [l for l in self.lights if l not in seen_l]:
            cli.send("light.remove", lid=lid)
            del self.lights[lid]
        return sent

    def _sync_light(self, cli, lid, ob, mw):
        L = ob.data
        if L.type not in ("POINT", "SPOT"):
            return                                                   # солнце — из погоды игры
        energy = float(L.energy)
        k = min(energy / 1000.0, 8.0)
        rng = float(L.cutoff_distance) if getattr(L, "use_custom_distance", False) else 4.0 * math.sqrt(max(energy, 1.0) / 100.0)
        p = {
            "type": "spot" if L.type == "SPOT" else "point",
            "pos": coords.vec(mw.translation),
            "dir": coords.vec((mw.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()),
            "color": [float(c) * k for c in L.color],
            "range": rng,
            "cone": float(getattr(L, "spot_size", math.pi / 3)),
            "shadow": 1 if L.use_shadow else 0,
        }
        if self.lights.get(lid) != p:
            cli.request("light.put", lid=lid, **p)
            self.lights[lid] = p


def scene_ground(scene):
    """Высота плоскости CForm под сценой (Blender Z): ниже всех мешей."""
    zs = []
    for ob in scene.objects:
        if ob.type == "MESH" and ob.visible_get():
            for c in ob.bound_box:
                zs.append((ob.matrix_world @ mathutils.Vector(c)).z)
    return (min(zs) - 0.05) if zs else -0.05
