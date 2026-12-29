"""Сцена Blender -> «мир библиотеки» funnystalker (library_world.py): трассировка пути RendererNG видит только его.

Отличие от scene_sync.SceneSync: хосту не шлются модели и лампы по одной — сцена пишется файлами целиком, и хост
открывает её командой world. Солнце идёт обычной командой sun.
"""
import hashlib
import math
import os
import time

import bpy
import mathutils
import numpy as np

from . import coords, library_world as lw
from .scene_sync import SUN_UNIT, SceneSync, _oid, _srgb8, light_energy, light_gain

# Единица источника в шейдере: сколько света отдаёт белая поверхность (1/pi внутри источника), солнце x1.6 (lw_path_light).
# Лампы — в том же отношении к солнцу, что в Cycles: солнце S Вт/м² -> S/pi, точка P Вт -> P/(4 pi²) на d².
SUN_GAIN = 1.6
LAMP_K = SUN_GAIN / SUN_UNIT / (4.0 * math.pi)
AREA_K = SUN_GAIN / SUN_UNIT / math.pi          # площадка: P/pi² по нормали, дальше по косинусу
LAMP_FLOOR = 2e-3                               # дальность: где лампа слабее этой доли единицы, её нет


def _upstream_image(socket):
    """Ближайшая картинка по связям от входа; None — вход не подключён или картинки там нет."""
    queue, seen = [socket], set()
    while queue:
        for link in queue.pop(0).links:
            n = link.from_node
            if n in seen:
                continue
            seen.add(n)
            if n.type == "TEX_IMAGE" and n.image is not None and n.image.size[0] > 0:
                return n.image
            queue.extend(s for s in n.inputs if s.is_linked)
    return None


def material_look(mat):
    """Числа Principled BSDF: цвет, шероховатость, металл, непрозрачность, пропускание, картинка цвета."""
    look = {"color": (0.8, 0.8, 0.8), "rough": 0.5, "metal": 0.0, "alpha": 1.0, "glass": 0.0, "image": None,
            "image_alpha": False, "two_sided": True}
    if mat is None:
        return look
    look["two_sided"] = not mat.use_backface_culling
    look["color"] = tuple(mat.diffuse_color[:3])
    look["rough"], look["metal"] = float(mat.roughness), float(mat.metallic)
    if not (mat.use_nodes and mat.node_tree):
        return look
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        def val(name, default):
            s = bsdf.inputs.get(name)
            return default if s is None or s.is_linked else s.default_value
        look["color"] = tuple(val("Base Color", (0.8, 0.8, 0.8, 1.0))[:3])
        look["rough"] = float(val("Roughness", 0.5))
        look["metal"] = float(val("Metallic", 0.0))
        look["alpha"] = float(val("Alpha", 1.0))
        look["glass"] = float(val("Transmission Weight", val("Transmission", 0.0)))
        a = bsdf.inputs.get("Alpha")
        look["image_alpha"] = bool(a is not None and a.is_linked)
        look["image"] = _upstream_image(bsdf.inputs["Base Color"])      # не первая попавшаяся: ею бывает карта нормалей
        return look
    look["image"] = next((n.image for n in nodes if n.type == "TEX_IMAGE" and n.image is not None and n.image.size[0] > 0),
                         None)
    return look


def material_entry(look, texture):
    """Запись materials.json; texture — ссылка на текстуру цвета (своя картинка или белая)."""
    tint = [1.0, 1.0, 1.0] if look["image"] is not None else [_srgb8(c) / 255.0 for c in look["color"]]
    e = {"texture": texture, "kind": lw.KIND_OPAQUE, "two_sided": bool(look["two_sided"]), "tint": tint,
         "rough": [0.0, 0.0, 0.0, round(max(look["rough"], 0.04), 4)], "metal": [0.0, round(look["metal"], 4)]}
    if look["glass"] > 0.5:
        e.update(kind=lw.KIND_BLEND, shade="glass", opacity=0.0)
    elif look["alpha"] < 0.999:
        e["kind"] = lw.KIND_BLEND                   # доля — из альфы текстуры: _texture_for кладёт её туда
    elif look["image_alpha"]:
        e["kind"] = lw.KIND_CUT
    return e


def lamp_entry(ob, mw, lamp_unit):
    """Лампа Blender -> лампа мира; None — такой вид не нужен (солнце)."""
    L = ob.data
    if L.type not in ("POINT", "SPOT", "AREA"):
        return None
    d = (mw.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()
    power = light_energy(L) * (AREA_K if L.type == "AREA" else LAMP_K) * (1000.0 / max(float(lamp_unit), 1e-6))
    top = power * max(max(L.color), 1e-6)
    rng = float(L.cutoff_distance) if getattr(L, "use_custom_distance", False) else \
        min(max(math.sqrt(top / LAMP_FLOOR), 2.0), 300.0)
    cone = (0.0, 0.0)
    if L.type == "SPOT":
        outer = math.degrees(L.spot_size) / 2.0
        cone = (outer * (1.0 - float(L.spot_blend)), outer)
    return lw.lamp({"POINT": "point", "SPOT": "spot", "AREA": "rect"}[L.type], coords.vec(mw.translation), coords.vec(d),
                   [float(c) for c in L.color], power, rng, cone, L.use_shadow)


class WorldSync(SceneSync):
    def __init__(self, gamedata, rigid=False):
        super().__init__(gamedata, rigid=False)
        self.world = lw.LibraryWorld(os.path.join(os.path.dirname(gamedata), "world"))
        self.world.reset()
        self.meshes = {}            # oid -> ключ модели
        self.materials = {}         # имя записи -> запись materials.json
        self._alpha = 255           # Alpha материала, который сейчас переводится
        self.sent = None            # отпечаток мира, открытого на хосте

    def forget_host(self):
        super().forget_host()
        self.sent = None

    # --- материалы: вместо имени текстуры из _mesh_parts приходит имя записи materials.json

    def _texture_for(self, mat):
        look = material_look(mat)
        opaque = look["glass"] > 0.5 or look["alpha"] >= 0.999
        self._alpha = 255 if opaque else max(int(look["alpha"] * 255 + 0.5), 1)
        if look["image"] is not None:
            tex, clear = self._image(look["image"])
            look["image_alpha"] = look["image_alpha"] and clear     # альфа подключена, а картинка сплошная — не вырез
        else:
            tex = self.world.texture("white_%d" % self._alpha, lambda: np.array([[[255, 255, 255, self._alpha]] * 4] * 4, np.uint8))
        e = material_entry(look, tex)
        name = "m_" + hashlib.sha1(repr(sorted(e.items())).encode()).hexdigest()[:12]
        self.materials[name] = e
        return name

    def _image(self, img):
        key = (img.name, img.filepath_raw, tuple(img.size), self._alpha)
        if img.is_dirty or key not in self.image_names:
            self.image_names[key] = self._image_convert(img)
        return self.image_names[key]

    def _image_convert(self, img):
        ready = self._image_ready(img)
        if ready is not None:
            data, clear = ready
            return self.world.texture("d_" + hashlib.sha1(data).hexdigest()[:16], data), clear
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        px = (np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8).reshape(h, w, 4)[::-1]   # Blender — снизу вверх
        if self._alpha < 255:                                    # Alpha материала — множителем альфы картинки
            px = px.copy()
            px[:, :, 3] = (px[:, :, 3].astype(np.uint16) * self._alpha // 255).astype(np.uint8)
        clear = bool((px[:, :, 3] < 250).any())
        return self.world.texture("i_" + hashlib.sha1(px.tobytes()).hexdigest()[:16], px), clear

    def _image_ready(self, img):
        """Картинка из файла .dds, уже сжатая так, как нужно движку; None — брать точки у Blender."""
        if img.is_dirty or img.packed_file or img.source != "FILE" or self._alpha < 255 or \
                not img.filepath.lower().endswith(".dds"):
            return None
        try:
            with open(bpy.path.abspath(img.filepath, library=img.library), "rb") as f:
                return lw.dds_pass(f.read())
        except OSError:
            return None

    def _model(self, ob):
        """Меш объекта -> ключ модели (файл пишется один раз); "" — пустой."""
        by_mat = {}
        for mat, _sh, v, i in self._mesh_parts(ob):
            by_mat.setdefault(mat, []).append((v, i))
        parts = []
        for mat, pieces in by_mat.items():                       # _mesh_parts режет по 65 тыс. вершин — здесь не нужно
            base, vs, idx = 0, [], []
            for v, i in pieces:
                vs.append(np.asarray(v))
                idx.append(np.asarray(i, np.uint32).reshape(-1) + base)
                base += len(v)
            e = self.materials[mat]
            parts.append((mat, e["kind"], e["two_sided"], np.concatenate(vs), np.concatenate(idx)))
        return self.world.mesh(parts) if parts else ""

    # --- синхронизация

    def _sync(self, cli, depsgraph, dirty=None):
        from .engine import log
        t0 = time.perf_counter()
        self._sun_frame = None
        placements, lights, seen, by_mesh, models = [], [], set(), {}, 0
        for inst in depsgraph.object_instances:
            ob = inst.object
            if ob.type == "LIGHT":
                self._sync_light(cli, 0, ob, inst.matrix_world)
                e = lamp_entry(ob, inst.matrix_world, self.lamp_unit)
                if e is not None:
                    lights.append(e)
                continue
            if ob.type not in ("MESH", "CURVE", "SURFACE", "META", "FONT"):
                continue
            key = "%s/%s/%d" % (inst.parent.name if inst.parent else "", ob.name, inst.random_id) if inst.is_instance else ob.name
            oid = _oid(key)
            seen.add(oid)
            if dirty is None or oid not in self.meshes or ob.name in dirty:
                # связанные копии: одна модель, если и материалы те же
                mkey = (ob.data.as_pointer(), tuple(s.material.name if s.material else "" for s in ob.material_slots)) \
                    if ob.type == "MESH" and not ob.modifiers else None
                if mkey is None or mkey not in by_mesh:
                    model = self._model(ob)
                    models += 1
                    if mkey is not None:
                        by_mesh[mkey] = model
                else:
                    model = by_mesh[mkey]
                self.meshes[oid] = model
            if self.meshes[oid]:
                xform = coords.matrix(inst.matrix_world)
                placements.append((self.meshes[oid], xform))
                self.objects[oid] = (self.meshes[oid], xform)
        for oid in [o for o in self.meshes if o not in seen]:
            del self.meshes[oid]
            self.objects.pop(oid, None)
        self._send_sun(cli)
        digest = hashlib.sha1(repr((placements, lights, sorted(self.materials.items(), key=lambda m: m[0]))).encode()).digest()
        if digest == self.sent:
            return 0
        self.world.write(placements, lights, self.materials)
        cli.request("world", dir=self.world.root.replace("\\", "/"), name=self.world.name, timeout=60.0)
        self.sent = digest
        log("мир: объектов %d, ламп %d, моделей собрано %d, %.2f с" % (len(placements), len(lights), models,
                                                                     time.perf_counter() - t0))
        return len(placements)

    def sync_lights(self, cli, depsgraph):
        """Лампы лежат в том же файле ячейки: проход тот же, меши не пересобираются."""
        with self.lock:
            self._sync(cli, depsgraph, dirty=set())

    def _sync_light(self, cli, lid, ob, mw):
        if ob.data.type == "SUN" and self._sun_frame is None:
            k = light_gain(ob.data, self.sun_unit, self.lamp_unit)
            self._sun_frame = {"dir": coords.vec((mw.to_3x3() @ mathutils.Vector((0, 0, -1))).normalized()),
                               "color": [float(c) * k for c in ob.data.color]}
