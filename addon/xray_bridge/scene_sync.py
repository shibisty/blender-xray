"""Сцена Blender -> хост: меши как модели OGF (из памяти), материалы -> текстуры DDS в gamedata, лампы.

Вызывается из главного потока (вьюпорт) и из потока рендера (F12) — оба с depsgraph.
"""
import hashlib
import math
import threading
import time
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


def _offset(xform, off):
    """Fmatrix (16 чисел по строкам) со сдвигом начала координат модели на off (в её осях)."""
    if not off or off == (0.0, 0.0, 0.0):
        return xform
    m = list(xform)
    for k in range(3):
        m[12 + k] += off[0] * m[k] + off[1] * m[4 + k] + off[2] * m[8 + k]
    return m


SUN_UNIT = 3.0          # Strength солнца (Вт/м²), которая даёт цвет солнца 1.0 — как у погоды ТЧ днём
LAMP_UNIT = 1000.0      # мощность лампы (Вт), которая даёт цвет 1.0
GAIN_MAX = 64.0


def light_gain(L, sun_unit=SUN_UNIT, lamp_unit=LAMP_UNIT):
    """Множитель цвета лампы в движке: линейно от силы, без «потолка» (раньше 4/8 — выше него сила не менялась)."""
    unit = sun_unit if L.type == "SUN" else lamp_unit
    return min(light_energy(L) / max(float(unit), 1e-6), GAIN_MAX)


def light_energy(L):
    """Сила лампы, как её считает Blender: Strength/Power × 2^Exposure (Exposure — с Blender 4.0)."""
    return float(L.energy) * (2.0 ** float(getattr(L, "exposure", 0.0)))


class SceneSync:
    def __init__(self, gamedata, rigid=False):
        self.gamedata = gamedata
        self.rigid = rigid              # ЧН/ЗП: модели скелетом из одной кости (касательные для DX10), см. ogf_rigid
        self.sun = None                 # отправленное солнце (None — из погоды)
        self.n_obj = -1                 # видимых не-ламп после полного прохода (engine.sync_scene)
        self.light_inst = set()         # лампы из инстансов коллекций — их видит только полный проход
        self._sun_frame = None
        self.lock = threading.Lock()    # F12 (поток рендера) и вьюпорт (главный поток) не синхронизируют вместе
        self.image_names = {}           # (имя, путь, размер) -> имя текстуры: не конвертировать повторно
        self.t_tex = 0.0
        self.objects = {}          # oid -> (geom_hash, xform)
        self.subs = {}             # oid -> [(oid на хосте, смещение куска)]: жёсткие модели режутся на куски
        self.scales = {}           # oid -> масштаб, запечённый в вершины (жёсткие модели)
        self.lights = {}           # lid -> params
        self.sun_unit = SUN_UNIT        # единицы света (настройки сцены, engine.sync_scene)
        self.lamp_unit = LAMP_UNIT
        self.textures = set()      # уже записанные имена текстур
        self.new_textures = False
        self.baked = []            # oid моделей с запечённым светом билдов 2002 года (engine.bake_lightmaps)
        self.static = False        # меши — статикой подставки с запечённым hemi (engine.bake_static), не моделями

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
        key = (img.name, img.filepath_raw, tuple(img.size))
        if not img.is_dirty and key in self.image_names:
            return self.image_names[key]
        name = self._image_convert(img)
        self.image_names[key] = name
        return name

    def _image_convert(self, img):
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

    def _mesh_parts(self, ob, scale=None, static=False):
        """scale: (x, y, z) X-Ray — запечь масштаб объекта в вершины (жёсткие модели ЧН/ЗП, см. _sync).
        static: шейдеры статики уровня (вершинное освещение, альфа-тест для прозрачных материалов)."""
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
            if scale is not None and scale[0] * scale[1] * scale[2] < 0.0:
                tl = tl[:, [0, 2, 1]]                               # зеркальный масштаб в вершинах — обход обратно
            tm = np.empty(nt, np.int32)
            me.loop_triangles.foreach_get("material_index", tm)

            # X-Ray: (x, z, y), v сверху вниз
            vx = np.concatenate([pos[:, [0, 2, 1]], nrm[:, [0, 2, 1]],
                                 np.stack([uv[:, 0], 1.0 - uv[:, 1]], axis=1)], axis=1)
            parts = []
            mats = ob.material_slots
            vx = vx.astype(np.float32)
            if scale is not None and scale != (1.0, 1.0, 1.0):
                sc = np.array(scale, np.float32)
                vx[:, 0:3] *= sc
                n = vx[:, 3:6] / np.where(sc == 0.0, 1.0, sc)
                vx[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            for mi in np.unique(tm):
                loops = tl[tm == mi].reshape(-1)
                mat = mats[mi].material if mi < len(mats) else None
                t0 = time.perf_counter()
                tex = self._texture_for(mat)
                self.t_tex += time.perf_counter() - t0
                sh = str(mat.get("xray_shader", DEFAULT_SHADER)) if mat else DEFAULT_SHADER
                if static:
                    sh = xf.STATIC_ALPHA_SHADER if _alpha(mat, sh) else xf.STATIC_SHADER
                for v, i in xf.split_u16(vx, loops):
                    parts.append((tex, sh, v, i))
            return parts
        finally:
            ob.to_mesh_clear()

    # --- статика подставки ---------------------------------------------------------------------

    def static_parts(self, depsgraph):
        """Все меши сцены в мировых координатах X-Ray: [(texture, shader, verts (N, 8), indices)]."""
        parts, by_mesh = [], {}
        perm = [0, 2, 1]
        for inst in depsgraph.object_instances:
            ob = inst.object
            if ob.type not in ("MESH", "CURVE", "SURFACE", "META", "FONT"):
                continue
            mkey = ob.data.as_pointer() if ob.type == "MESH" and not ob.modifiers else None
            if mkey is not None and mkey in by_mesh:
                local = by_mesh[mkey]
            else:
                local = self._mesh_parts(ob, static=True)
                if mkey is not None:
                    by_mesh[mkey] = local
            if not local:
                continue
            m = np.array(inst.matrix_world, np.float64)
            a = m[:3, :3][np.ix_(perm, perm)]                       # оси X-Ray (x, z, y)
            tr = m[:3, 3][perm]
            nm = np.linalg.inv(a).T if abs(np.linalg.det(a)) > 1e-20 else a
            flip = np.linalg.det(a) < 0.0
            for tex, sh, v, i in local:
                w = np.empty_like(v)
                w[:, 0:3] = v[:, 0:3] @ a.T + tr
                n = v[:, 3:6] @ nm.T
                w[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                w[:, 6:8] = v[:, 6:8]
                i = np.asarray(i).reshape(-1, 3)
                if flip:
                    i = i[:, [0, 2, 1]]
                parts.append((tex, sh, w, i))
        return parts

    def put_baked(self, cli, models):
        """Модели с запечённым светом (lightmaps.baked_models) вместо прежних запечённых."""
        self.drop_baked(cli)
        for oid in self.objects:                                 # те же меши динамическими моделями больше не нужны
            for sub, _ in self.subs.get(oid, [(oid, None)]):
                cli.send("object.remove", oid=sub)
        self.objects.clear()
        self.subs.clear()
        self.scales.clear()
        one = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
        reqs = []
        for n, ogf in enumerate(models):
            oid = _oid("xrb_lc#%d" % n)
            reqs.append(("object.put", ogf, {"oid": oid, "xform": one, "rescan": 1 if n == 0 else 0}))
            self.baked.append(oid)
        self.new_textures = False
        errors = cli.pipeline(reqs, timeout=600.0)
        if errors:
            raise RuntimeError("%d of %d baked models: %s" % (len(errors), len(reqs), errors[0]))
        return len(reqs)

    def drop_baked(self, cli):
        for oid in self.baked:
            cli.send("object.remove", oid=oid)
        self.baked = []

    def forget_host(self):
        """Уровень перезагружен: хост забыл модели и лампы — отправить заново при следующем проходе."""
        with self.lock:
            self.objects.clear()
            self.baked = []
            self.subs.clear()
            self.scales.clear()
            self.lights.clear()
            self.sun = ()           # не None и не dict: солнце уйдёт заново

    # --- синхронизация ------------------------------------------------------------------------

    def sync(self, cli, depsgraph, dirty=None):
        with self.lock:
            return self._sync(cli, depsgraph, dirty)

    def _sync(self, cli, depsgraph, dirty=None):
        """Отправить изменившееся. Возвращает число отправленных объектов.

        dirty: None — перепроверить геометрию всех объектов (F12, первый проход); иначе множество имён объектов,
        у которых Blender сообщил изменение геометрии/материала. Остальным известным объектам шлётся только
        матрица, если она поменялась (перемещение лампы или объекта не пересобирает меши).

        Сначала собирается всё (меши -> OGF, текстуры -> DDS), потом object.put уходят пачкой без ожидания
        ответа на каждый: хост разбирает очередь раз в кадр, и запрос-ответ на объект стоил бы кадр движка."""
        from .engine import log
        t_all = time.perf_counter()
        self.t_tex = 0.0
        t_mesh = t_ogf = 0.0
        seen, seen_l = set(), set()
        self._sun_frame = None
        puts, by_mesh = [], {}
        tris = 0
        for inst in depsgraph.object_instances:
            ob = inst.object
            if inst.is_instance:
                key = "%s/%s/%d" % (inst.parent.name if inst.parent else "", ob.name, inst.random_id)
            else:
                key = ob.name
            if ob.type == "LIGHT":
                lid = _oid(key)
                seen_l.add(lid)
                if inst.is_instance:
                    self.light_inst.add(lid)
                self._sync_light(cli, lid, ob, inst.matrix_world)
                continue
            if ob.type not in ("MESH", "CURVE", "SURFACE", "META", "FONT") or self.static:
                continue
            oid = _oid(key)
            seen.add(oid)
            mw = inst.matrix_world
            scl = None
            if self.rigid:
                # ЧН/ЗП: масштаб — в вершины (сжатие vertHW_1W считает метры модели: меш в сантиметрах
                # с масштабом 0.01 иначе резался бы на куски по 10 см), в матрице — только поворот и сдвиг
                loc, rot, sv = mw.decompose()
                mw = mathutils.Matrix.LocRotScale(loc, rot, None)
                scl = (round(float(sv.x), 6), round(float(sv.z), 6), round(float(sv.y), 6))
            xform = coords.matrix(mw)
            old = self.objects.get(oid)
            if dirty is not None and old is not None and ob.name not in dirty and self.scales.get(oid) == scl:
                if old[1] != xform:
                    self._send_xform(cli, oid, xform)
                    self.objects[oid] = (old[0], xform)
                continue
            # одинаковые меши (связанные копии, инстансы) собираем один раз за проход
            mkey = (ob.data.as_pointer(), scl) if ob.type == "MESH" and not ob.modifiers else None
            if mkey is not None and mkey in by_mesh:
                pieces, h = by_mesh[mkey]
            else:
                t0 = time.perf_counter()
                parts = self._mesh_parts(ob, scl)
                t1 = time.perf_counter()
                pieces = xf.ogf_pieces(parts, self.rigid) if parts else []
                t_ogf += time.perf_counter() - t1
                t_mesh += t1 - t0
                h = hashlib.sha1(b"".join(o for _, o in pieces)).digest() if pieces else None
                if parts:
                    tris += sum(len(p[3]) for p in parts) // 3
                if mkey is not None:
                    by_mesh[mkey] = (pieces, h)
            if not pieces:
                continue
            if old is None or old[0] != h:
                for sub in self._set_pieces(cli, oid, key, [p[0] for p in pieces]):
                    puts.append((sub[0], pieces[sub[2]][1], _offset(xform, sub[1])))
                self.objects[oid] = (h, xform)
                self.scales[oid] = scl
            elif old[1] != xform:
                self._send_xform(cli, oid, xform)
                self.objects[oid] = (h, xform)
                self.scales[oid] = scl
        t_send = time.perf_counter()
        reqs = []
        for n, (oid, ogf, xform) in enumerate(puts):
            fields = {"oid": oid, "xform": xform, "rescan": 1 if (n == 0 and self.new_textures) else 0}
            reqs.append(("object.put", ogf, fields))
        if reqs:
            errors = cli.pipeline(reqs, timeout=600.0)
            self.new_textures = False
            for e in errors[:5]:
                log("object.put: %s" % e)
        for oid in [o for o in self.objects if o not in seen]:
            for sub, _ in self.subs.pop(oid, [(oid, None)]):
                cli.send("object.remove", oid=sub)
            del self.objects[oid]
            self.scales.pop(oid, None)
        for lid in [l for l in self.lights if l not in seen_l]:
            cli.send("light.remove", lid=lid)
            del self.lights[lid]
        self.light_inst &= seen_l
        self._send_sun(cli)
        t_end = time.perf_counter()
        if puts or t_end - t_all > 1.0:
            log("sync: объектов %d (отправлено %d, уникальных мешей %d, треугольников %d, %.1f МБ); "
                "меши %.1f с (из них текстуры %.1f с), OGF %.1f с, хост %.1f с, всего %.1f с" % (
                    len(seen), len(puts), len(by_mesh), tris, sum(len(p[1]) for p in puts) / 1048576.0,
                    t_mesh - self.t_tex, self.t_tex, t_ogf, t_end - t_send, t_end - t_all))
        return len(puts)

    def _set_pieces(self, cli, oid, key, offsets):
        """Куски объекта на хосте: первый — под oid объекта, остальные — под oid от «ключ#n». Лишние старые
        куски удаляются. Возвращает [(oid куска, смещение, номер куска)]."""
        subs = [(oid if n == 0 else _oid("%s#%d" % (key, n)), off) for n, off in enumerate(offsets)]
        new = {s for s, _ in subs}
        for s, _ in self.subs.get(oid, []):
            if s not in new:
                cli.send("object.remove", oid=s)
        self.subs[oid] = subs
        return [(s, off, n) for n, (s, off) in enumerate(subs)]

    def _send_xform(self, cli, oid, xform):
        for sub, off in self.subs.get(oid, [(oid, None)]):
            cli.send("object.xform", oid=sub, xform=_offset(xform, off))

    def sync_lights(self, cli, depsgraph):
        """Быстрый проход, когда поменялись только лампы: без обхода 1000+ экземпляров мешей."""
        with self.lock:
            self._sun_frame = None
            seen = set()
            for ob in depsgraph.objects:
                if ob.type != "LIGHT":
                    continue
                lid = _oid(ob.name)
                seen.add(lid)
                self._sync_light(cli, lid, ob, ob.matrix_world)
            for lid in [l for l in self.lights if l not in seen and l not in self.light_inst]:
                cli.send("light.remove", lid=lid)
                del self.lights[lid]
            self._send_sun(cli)

    def _send_sun(self, cli):
        if self._sun_frame != self.sun:
            if self._sun_frame is None:
                cli.send("sun", off=1)
            else:
                cli.send("sun", **self._sun_frame)
            self.sun = self._sun_frame

    def _sync_light(self, cli, lid, ob, mw):
        L = ob.data
        if L.type == "SUN":
            if self._sun_frame is None:                              # первое видимое солнце сцены
                k = light_gain(L, self.sun_unit, self.lamp_unit)
                self._sun_frame = {
                    "dir": coords.vec((mw.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()),
                    "color": [float(c) * k for c in L.color],
                }
            return
        if L.type not in ("POINT", "SPOT"):
            return
        energy = light_energy(L)
        k = light_gain(L, self.sun_unit, self.lamp_unit)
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
            cli.send("light.put", lid=lid, **p)                     # без ожидания: перетаскивание лампы не ждёт кадр
            self.lights[lid] = p


def _alpha(mat, shader=""):
    """Прозрачный материал (альфа-тест/смешивание) -> шейдер статики с альфа-тестом."""
    if mat is None:
        return False
    if "aref" in shader or "alpha" in shader or "transparent" in shader:
        return True
    # режим смешивания в Blender 4.2+ ненадёжен (по умолчанию «Dithered» для всех), смотрим на сам Alpha BSDF
    if mat.use_nodes and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and "Alpha" in n.inputs:
                a = n.inputs["Alpha"]
                return bool(a.is_linked) or float(a.default_value) < 0.999
    return False


def scene_ground(scene):
    """Высота плоскости CForm под сценой (Blender Z): ниже всех мешей."""
    zs = []
    for ob in scene.objects:
        if ob.type == "MESH" and ob.visible_get():
            for c in ob.bound_box:
                zs.append((ob.matrix_world @ mathutils.Vector(c)).z)
    return (min(zs) - 0.05) if zs else -0.05
