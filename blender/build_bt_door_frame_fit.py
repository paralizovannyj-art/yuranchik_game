# Рама двери ванной под настоящую стену (10 см) + стоп-планка.
#
# Было: коробка рамы глубиной 25 см (под толстую стену), а стена ванной — 10 см.
# Рама торчала в коридор на 15 см, наличник со стороны коридора висел в воздухе,
# дверь стояла вне проёма.
#
# Стало: коробка глубиной 10 см ровно по стене, наличники прижаты к обеим
# сторонам стены, по периметру проёма — стоп-планка (в неё упирается дверь,
# как у настоящей коробки). Развёртка стоп-планки берётся с внутренней грани
# коробки, той же текстурой.
#
# Координаты Blender: y = 0 — плоскость стены со стороны коридора,
# y < 0 — в сторону ванной. Скрипт можно запускать повторно: если коробка уже
# 10 см, сдвиг не делается, стоп-планка пересоздаётся.
#
# Запуск (Blender 5.2):
#   blender -b --python blender/build_bt_door_frame_fit.py
import os
import bpy
import bmesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "locations", "apartment", "models", "bt_door_frame.gltf")

WALL = 0.10          # толщина стены ванной
OLD = 0.25           # старая глубина коробки
XI = 0.375           # внутренняя грань стоек (полуширина просвета)
ZI = 2.025           # низ перекладины коробки
STOP_T = 0.012       # насколько стоп выступает в просвет
STOP_Y0, STOP_Y1 = -0.010, -0.044   # стоп со стороны коридора, дверь — за ним
E = 1e-4

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=PATH)
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = ob.data
bm = bmesh.new()
bm.from_mesh(me)
uvl = bm.loops.layers.uv.active

# 1. старая стоп-планка (если скрипт уже запускали) — ищется по месту
tag = bm.faces.layers.int.new("stop")


def in_stop(f):
    return all(STOP_Y1 - E <= v.co.y <= STOP_Y0 + E and abs(v.co.x) <= XI + E and
               (abs(v.co.x) >= XI - STOP_T - E or v.co.z >= ZI - STOP_T - E)
               for v in f.verts)


old = [f for f in bm.faces if in_stop(f)]
bmesh.ops.delete(bm, geom=old, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")

# 2. укоротить коробку: всё, что со стороны ванной, подвинуть к коридору
depth = -min(v.co.y for v in bm.verts)
if depth > OLD - 0.02:
    shift = OLD - WALL
    for v in bm.verts:
        if v.co.y < -OLD / 2:
            v.co.y += shift

# 3. развёртка внутренней грани стойки — для стоп-планки
src = [f for f in bm.faces
       if abs(f.normal.x) > 0.9 and all(abs(abs(v.co.x) - XI) < 0.003 for v in f.verts)
       and f.calc_area() > 0.05]
src = max(src, key=lambda f: f.calc_area())
us = [l[uvl].uv.x for l in src.loops]
vs = [l[uvl].uv.y for l in src.loops]
u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
# вдоль длины стойки идёт та ось UV, что длиннее
along_v = (v1 - v0) > (u1 - u0)
mat = src.material_index


def uv(t_along, t_across):
    if along_v:
        return (u0 + (u1 - u0) * t_across, v0 + (v1 - v0) * t_along)
    return (u0 + (u1 - u0) * t_along, v0 + (v1 - v0) * t_across)


def box(x0, x1, y0, y1, z0, z1):
    """коробка без невидимых граней (к коробке и полу)"""
    c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    vv = [bm.verts.new(p) for p in c]
    faces = [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    out = []
    ctr = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    for q in faces:
        f = bm.faces.new([vv[i] for i in q])
        f.material_index = mat
        f.smooth = False
        f[tag] = 1
        f.normal_update()
        if (f.calc_center_median() - __import__("mathutils").Vector(ctr)).dot(f.normal) < 0:
            f.normal_flip()
        out.append(f)
    return out


H = ZI - STOP_T
made = []
made += box(-XI, -XI + STOP_T, STOP_Y1, STOP_Y0, 0.0, H)          # левая стойка
made += box(XI - STOP_T, XI, STOP_Y1, STOP_Y0, 0.0, H)            # правая стойка
made += box(-XI, XI, STOP_Y1, STOP_Y0, H, ZI)                     # верх
for f in made:
    # длина — по самой длинной оси грани, поперёк — по второй
    ext = [max(v.co[i] for v in f.verts) - min(v.co[i] for v in f.verts) for i in range(3)]
    la = max(range(3), key=lambda i: ext[i])
    rest = [i for i in range(3) if i != la and ext[i] > E]
    aa = rest[0] if rest else (la + 1) % 3
    lo_l = min(v.co[la] for v in f.verts)
    lo_a = min(v.co[aa] for v in f.verts)
    for l in f.loops:
        p = l.vert.co
        t_along = (p[la] - lo_l) / 2.1 + 0.002
        t_across = 0.15 + 0.7 * ((p[aa] - lo_a) / max(ext[aa], E))
        l[uvl].uv = uv(min(t_along, 0.998), t_across)
# убрать торцы стопа, которые утыкаются в пол или в перекладину/стойки
kill = [f for f in made if f.is_valid and (
    (abs(f.normal.z) > 0.9 and abs(f.calc_center_median().z) < E) or
    (abs(f.normal.x) > 0.9 and abs(abs(f.calc_center_median().x) - XI) < E) or
    (f.normal.z > 0.9 and abs(f.calc_center_median().z - ZI) < E))]
bmesh.ops.delete(bm, geom=kill, context="FACES")

bm.to_mesh(me)
bm.free()
me.update()
ys = [v.co.y for v in me.vertices]
print("BT_FRAME: depth %.3f..%.3f faces %d" % (min(ys), max(ys), len(me.polygons)))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=PATH, export_format="GLTF_SEPARATE",
                          export_keep_originals=True, export_yup=True,
                          export_apply=False, use_selection=False)
