"""Плинтусы квартиры 47 — по одной модели на стену, под коробку локации, которая сейчас стоит в Godot
(стены — CSG в apartment.tscn, размеры сняты оттуда; двери и коробки — по их моделям).

  коридор, комната Юрчика — деревянный плинтус, крашенный тёмно-коричневой краской: 6,5 см высотой,
      1,8 см от стены, верх скруглён к стене;
  кухня — плинтус из плитки пола (фото кухни 02): 7 см, 0,9 см от стены, срез сверху;
  ванная — без плинтуса (кафель на стенах).

Плинтус кончается у наличника двери (или у края проёма, если наличника нет), не идёт за шкафом
и кухонными тумбами; во внутренних углах куски сходятся под 45°, у арки — наружные углы под 45°.

Текстура — locations/apartment/textures/ap_skirting.png (build_apartment_skirting_tex.py): верх — краска,
низ — плитка. u — метры вдоль стены / 0,8, так что рисунок продолжается из куска в кусок.

Модель skirting_<имя>.gltf кладётся в locations/apartment/models/; начало модели — начало первого куска
на полу у стены, в Godot узел ставится в эту точку (WALLS[...]["origin"], высота пола 8,4) без поворота.
Куда ставить — PLACES ниже.

Оси Blender: X = X Godot, -Y = +Z Godot, Z — вверх.

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_apartment_skirting.py", encoding="utf-8").read(), {"__name__": "__main__"})
или без окна:
    blender -b blender/apartment.blend --python blender/build_apartment_skirting.py
"""
import os

import bpy
import bmesh
from mathutils import Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "ap_skirting.png")
FLOOR_Y = 8.4

# профиль: (от стены, высота) — снизу вверх; v — полоса текстуры (низ, верх)
PROFILES = {
    "wood": {"pts": [(0.018, 0.0), (0.018, 0.040), (0.016, 0.052), (0.011, 0.060), (0.005, 0.064), (0.0, 0.065)],
             "v": (0.51, 0.99)},
    "tile": {"pts": [(0.009, 0.0), (0.009, 0.066), (0.006, 0.070), (0.0, 0.070)],
             "v": (0.01, 0.49)},
}
U_METERS = 0.8

# Стена: линия в Godot — ("x", значение) или ("z", значение); n — куда смотрит плинтус (в комнату),
# куски — (от, конец, до, конец) вдоль стены; конец: "in" — внутренний угол (45°), "out" — наружный угол
# (45°), "cap" — торец (у наличника, проёма, шкафа).
WALLS = {
    # ---- коридор (Kvartira/Skirting)
    "hall_north": {"room": "Kvartira", "kind": "wood", "line": ("z", -2.2), "n": (0, 1),
                   "runs": [(-8.45, "in", -8.40, "cap"),        # наличник белой двери в торце коридора
                            (-7.50, "cap", -5.62, "cap"),       # дальше шкаф-купе до пола
                            (-3.91, "cap", -3.2, "in")]},
    "hall_entry": {"room": "Kvartira", "kind": "wood", "line": ("x", -3.2), "n": (-1, 0),
                   "runs": [(-2.2, "in", -1.70, "cap"),         # входная дверь — проём без наличника
                            (-0.80, "cap", -0.45, "cap")]},     # в углу — наличник кухонной двери
    "hall_south": {"room": "Kvartira", "kind": "wood", "line": ("z", -0.45), "n": (0, -1),
                   "runs": [(-7.3, "in", -6.40, "cap"),         # двустворчатая дверь — проём без наличника
                            (-5.05, "cap", -4.21, "cap")]},     # наличник кухонной двери
    "hall_arch": {"room": "Kvartira", "kind": "wood", "parts": [
        {"line": ("x", -7.3), "n": (1, 0), "runs": [(-0.95, "out", -0.45, "in")]},
        {"line": ("z", -0.95), "n": (0, -1), "runs": [(-7.45, "out", -7.3, "out")]},
        {"line": ("x", -7.45), "n": (-1, 0), "runs": [(-0.95, "out", 1.38, "in")]},
    ]},
    "hall_west": {"room": "Kvartira", "kind": "wood", "line": ("x", -8.45), "n": (1, 0),
                  "runs": [(-2.2, "in", -2.02, "cap"),          # наличник белой двери
                           (-1.08, "cap", 0.0, "cap"),          # наличник двери ванной
                           (0.94, "cap", 1.38, "in")]},
    "hall_end": {"room": "Kvartira", "kind": "wood", "line": ("z", 1.38), "n": (0, -1),
                 "runs": [(-8.45, "in", -8.40, "cap"),          # проём в комнату Юрчика
                          (-7.55, "cap", -7.45, "in")]},
    # ---- комната Юрчика (YurchikRoom/Skirting)
    "room_door": {"room": "YurchikRoom", "kind": "wood", "line": ("z", 1.5), "n": (0, 1),
                  "runs": [(-10.4, "in", -8.48, "cap")]},       # наличник двери
    "room_west": {"room": "YurchikRoom", "kind": "wood", "line": ("x", -10.4), "n": (1, 0),
                  "runs": [(1.5, "in", 5.68, "in")]},
    "room_window": {"room": "YurchikRoom", "kind": "wood", "line": ("z", 5.68), "n": (0, -1),
                    "runs": [(-10.4, "in", -7.45, "in")]},
    "room_east": {"room": "YurchikRoom", "kind": "wood", "line": ("x", -7.45), "n": (-1, 0),
                  "runs": [(1.52, "cap", 5.68, "in")]},         # у угла — наличник двери
    # ---- кухня (Kitchen/Skirting)
    "kitchen_vent": {"room": "Kitchen", "kind": "tile", "parts": [  # короб вентиляции выступает в кухню
        {"line": ("x", -3.25), "n": (-1, 0), "runs": [(-0.28, "cap", 0.25, "out")]},
        {"line": ("z", 0.25), "n": (0, 1), "runs": [(-3.25, "out", -1.58, "cap")]},   # дальше мойка
    ]},
    "kitchen_west": {"room": "Kitchen", "kind": "tile", "line": ("x", -4.2), "n": (1, 0),
                     "runs": [(-0.28, "cap", 3.7, "in")]},      # у угла — наличник двери
    "kitchen_window": {"room": "Kitchen", "kind": "tile", "line": ("z", 3.7), "n": (0, -1),
                       "runs": [(-4.2, "in", -0.95, "in")]},
    "kitchen_east": {"room": "Kitchen", "kind": "tile", "line": ("x", -0.95), "n": (-1, 0),
                     "runs": [(3.37, "cap", 3.7, "in")]},       # до угла холодильник и тумбы
}


def parts(w):
    return w["parts"] if "parts" in w else [w]


def to_world(line, t, d, n):
    """Точка на полу Godot (x, z): t — вдоль стены, d — от стены в сторону n."""
    if line[0] == "z":
        return (t + n[0] * d, line[1] + n[1] * d)
    return (line[1] + n[0] * d, t + n[1] * d)


def origin(w):
    p = parts(w)[0]
    t0 = p["runs"][0][0]
    return to_world(p["line"], t0, 0.0, p["n"])


def build_wall(name, w):
    prof = PROFILES[w["kind"]]
    pts = prof["pts"]
    # v по длине профиля
    seg = [0.0]
    for a, b in zip(pts, pts[1:]):
        seg.append(seg[-1] + ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5)
    v0, v1 = prof["v"]
    vs = [v0 + (v1 - v0) * s / seg[-1] for s in seg]
    ox, oz = origin(w)

    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def vert(line, t, d, h, n):
        gx, gz = to_world(line, t, d, n)
        return bm.verts.new((gx - ox, -(gz - oz), h))

    for p in parts(w):
        line, n = p["line"], p["n"]
        for (t0, e0, t1, e1) in p["runs"]:
            sgn = 1.0 if t1 > t0 else -1.0

            def end_t(t, e, d, at_start):
                inward = sgn if at_start else -sgn     # к середине куска
                if e == "in":
                    return t + inward * d
                if e == "out":
                    return t - inward * d
                return t

            a = [vert(line, end_t(t0, e0, d, True), d, h, n) for d, h in pts]
            b = [vert(line, end_t(t1, e1, d, False), d, h, n) for d, h in pts]
            # точка внутри бруска плинтуса — чтобы грани смотрели наружу
            mid_t = (t0 + t1) / 2
            gx, gz = to_world(line, mid_t, pts[0][0] * 0.4, n)
            inside = Vector((gx - ox, -(gz - oz), pts[-1][1] * 0.4))
            faces = []
            for i in range(len(pts) - 1):
                f = bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
                ta, tb = end_t(t0, e0, pts[i][0], True), end_t(t1, e1, pts[i][0], False)
                ta2, tb2 = end_t(t0, e0, pts[i + 1][0], True), end_t(t1, e1, pts[i + 1][0], False)
                uvs = [(ta / U_METERS, vs[i]), (tb / U_METERS, vs[i]), (tb2 / U_METERS, vs[i + 1]),
                       (ta2 / U_METERS, vs[i + 1])]
                for loop, c in zip(f.loops, uvs):
                    loop[uv].uv = c
                faces.append(f)
            # торцы: профиль + стена (точка (0, 0) на полу у стены)
            for e, ring, t in ((e0, a, t0), (e1, b, t1)):
                if e != "cap":
                    continue
                base = vert(line, t, 0.0, 0.0, n)
                f = bm.faces.new([base] + ring)
                for loop in f.loops:                   # торец — тем же цветом, v по высоте
                    loop[uv].uv = (0.02, v0 + (v1 - v0) * min(1.0, loop.vert.co.z / pts[-1][1]))
                faces.append(f)
            for f in faces:
                f.normal_update()
                c = f.calc_center_median()
                if f.normal.dot(c - inside) < 0:
                    f.normal_flip()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    me = bpy.data.meshes.new("Skirting_" + name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = False
    return me


def material():
    mt = bpy.data.materials.get("ApSkirting") or bpy.data.materials.new("ApSkirting")
    mt.use_nodes = True
    mt.use_backface_culling = True
    nt = mt.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(TEX, check_existing=True)
    img.reload()
    tn = nt.nodes.get("SkTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "SkTex"
    tn.image = img
    tn.interpolation = "Linear"
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return mt


def build():
    sc = bpy.context.scene
    mat = material()
    col = bpy.data.collections.get("ApartmentSkirting")
    if not col:
        col = bpy.data.collections.new("ApartmentSkirting")
        sc.collection.children.link(col)
    report = []
    for i, (name, w) in enumerate(WALLS.items()):
        oname = "Skirting_" + "".join(s.capitalize() for s in name.split("_")) + "_nocol"
        old = bpy.data.objects.get(oname)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        me = build_wall(name, w)
        me.materials.append(mat)
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        for o in sc.objects:
            o.select_set(o == ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "skirting_" + name + ".gltf"),
                                  export_format="GLTF_SEPARATE", use_selection=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        ob.location = (i * 0.5, 10.0, 0)
        ox, oz = origin(w)
        report.append(f"skirting_{name}: {len(me.polygons)} faces, узел {w['room']}/Skirting в ({ox:.3f}, {FLOOR_Y}, {oz:.3f})")
    print("\n".join(report))


PLACES = {name: (w["room"] + "/Skirting/" + "".join(s.capitalize() for s in name.split("_")), origin(w))
          for name, w in WALLS.items()}

if __name__ == "__main__":
    build()
