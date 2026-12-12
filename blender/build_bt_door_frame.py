# Рама двери ванной (bt_door_frame) — собирается с нуля, по фото автора
# docs/references/bathroom/04_door_towels.webp.
#
# Стена у двери двойная: стена коридора 15 см (Wall_CorridorWest, проём Opening2) и вплотную
# стена ванной 10 см (Wall_BathDoor, проём Opening1) — всего 25 см. Проём: 0,80 × 2,07 м.
# Части (все — одним мешем, один материал, текстура blender/build_bt_door_frame_tex.py):
#   коробка  — стойки 25 мм и перекладина, глубина 25 см — на обе стены,
#              чтобы откосов стены не было видно; внешние грани,
#              которые прилегают к стене, не строятся (не мерцают со стеной);
#   стоп     — планка 12 × 35 мм по периметру просвета со стороны коридора, в неё упирается дверь;
#   наличник — с обеих сторон стены, плоская доска 70 × 15 мм с фасками, углы «на ус» (45°),
#              отступ 5 мм от кромки коробки, как у настоящего;
#   порожек  — тёмное дерево 18 мм между стойками, с фасками.
#
# Координаты Blender: x — поперёк проёма (0 — середина), y = 0 — плоскость стены со стороны
# коридора, y < 0 — к ванной, z — вверх от пола. Начало координат — середина проёма на полу,
# плоскость стены коридора.
#
# Запуск (Blender 5.2): blender -b --python blender/build_bt_door_frame.py
import os

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "locations", "apartment", "models", "bt_door_frame.gltf")
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "bt_door_frame.png")

WALL = 0.25            # толщина стены (коридор 0,15 + ванная 0,10)
XO = 0.40              # полуширина проёма в стене
XI = 0.375             # внутренняя грань стоек коробки
ZT = 2.07              # верх проёма в стене
ZI = 2.045             # низ перекладины коробки
STOP_T, STOP_Y0, STOP_Y1 = 0.012, -0.010, -0.045
CAS_W, CAS_T, CAS_REVEAL = 0.07, 0.015, 0.005
TH_H = 0.018           # высота порожка
LEN = 2.12             # сколько метров детали ложится на всю высоту текстуры

# колонки текстуры (u): лицо наличника, коробка изнутри, кромки, порожек
U_CAS = (0.0, 0.5)
U_JAMB = (0.5, 0.75)
U_EDGE = (0.75, 0.875)
U_TH = (0.875, 1.0)

bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")


def face(pts, uvs, out=None):
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.smooth = False
    f.normal_update()
    if out is not None and f.normal.dot(Vector(out)) < 0:
        f.normal_flip()
        # после переворота порядок петель меняется — UV ставим по вершинам
    for l in f.loops:
        l[uvl].uv = uvs[vs.index(l.vert)]
    return f


def col(rng, t):
    return rng[0] + (rng[1] - rng[0]) * (0.03 + 0.94 * max(0.0, min(1.0, t)))


def v_post(z):
    return z / LEN


def v_head(x):
    # перекладина берёт середину текстуры (без грязи у пола)
    return 0.30 + (x + 0.5) / LEN


# ---------- коробка ----------
for s in (-1, 1):
    x = s * XI
    # внутренняя грань стойки
    face([(x, 0, 0), (x, -WALL, 0), (x, -WALL, ZI), (x, 0, ZI)],
         [(col(U_JAMB, 0), v_post(0)), (col(U_JAMB, 1), v_post(0)),
          (col(U_JAMB, 1), v_post(ZI)), (col(U_JAMB, 0), v_post(ZI))], out=(-s, 0, 0))
    # торцы стоек (под наличниками, видна только щель 5 мм)
    for y, n in ((0.0, 1), (-WALL, -1)):
        face([(x, y, 0), (s * XO, y, 0), (s * XO, y, ZT), (x, y, ZT)],
             [(col(U_EDGE, 0), v_post(0)), (col(U_EDGE, 1), v_post(0)),
              (col(U_EDGE, 1), v_post(ZT)), (col(U_EDGE, 0), v_post(ZT))], out=(0, n, 0))
# перекладина снизу
face([(-XI, 0, ZI), (XI, 0, ZI), (XI, -WALL, ZI), (-XI, -WALL, ZI)],
     [(col(U_JAMB, 0), v_head(-XI)), (col(U_JAMB, 0), v_head(XI)),
      (col(U_JAMB, 1), v_head(XI)), (col(U_JAMB, 1), v_head(-XI))], out=(0, 0, -1))
for y, n in ((0.0, 1), (-WALL, -1)):
    face([(-XI, y, ZI), (XI, y, ZI), (XI, y, ZT), (-XI, y, ZT)],
         [(col(U_EDGE, 0), v_head(-XI)), (col(U_EDGE, 0), v_head(XI)),
          (col(U_EDGE, 1), v_head(XI)), (col(U_EDGE, 1), v_head(-XI))], out=(0, n, 0))

# ---------- стоп-планка ----------
XS = XI - STOP_T
ZS = ZI - STOP_T
tj0, tj1 = -STOP_Y0 / WALL, -STOP_Y1 / WALL
for s in (-1, 1):
    # лицо стопа к просвету
    face([(s * XS, STOP_Y0, TH_H), (s * XS, STOP_Y1, TH_H), (s * XS, STOP_Y1, ZS), (s * XS, STOP_Y0, ZS)],
         [(col(U_JAMB, tj0), v_post(TH_H)), (col(U_JAMB, tj1), v_post(TH_H)),
          (col(U_JAMB, tj1), v_post(ZS)), (col(U_JAMB, tj0), v_post(ZS))], out=(-s, 0, 0))
    # бока стопа (до низа перекладины, чтобы угол был закрыт)
    for y, n in ((STOP_Y0, 1), (STOP_Y1, -1)):
        face([(s * XS, y, TH_H), (s * XI, y, TH_H), (s * XI, y, ZI), (s * XS, y, ZI)],
             [(col(U_EDGE, 0), v_post(TH_H)), (col(U_EDGE, 1), v_post(TH_H)),
              (col(U_EDGE, 1), v_post(ZI)), (col(U_EDGE, 0), v_post(ZI))], out=(0, n, 0))
face([(-XS, STOP_Y0, ZS), (XS, STOP_Y0, ZS), (XS, STOP_Y1, ZS), (-XS, STOP_Y1, ZS)],
     [(col(U_JAMB, tj0), v_head(-XS)), (col(U_JAMB, tj0), v_head(XS)),
      (col(U_JAMB, tj1), v_head(XS)), (col(U_JAMB, tj1), v_head(-XS))], out=(0, 0, -1))
for y, n in ((STOP_Y0, 1), (STOP_Y1, -1)):
    face([(-XS, y, ZS), (XS, y, ZS), (XS, y, ZI), (-XS, y, ZI)],
         [(col(U_EDGE, 0), v_head(-XS)), (col(U_EDGE, 0), v_head(XS)),
          (col(U_EDGE, 1), v_head(XS)), (col(U_EDGE, 1), v_head(-XS))], out=(0, n, 0))

# ---------- наличники (углы на ус) ----------
# сечение: (a — поперёк от кромки у проёма, d — от стены наружу); задняя грань (d = 0) не строится
C1, C2 = 0.002, 0.003
PROF = [(0.0, 0.0), (0.0, CAS_T - C1), (C1, CAS_T), (CAS_W - C2, CAS_T), (CAS_W, CAS_T - C2), (CAS_W, 0.0)]
CI = XI + CAS_REVEAL         # внутренний край наличника
CZ = ZI + CAS_REVEAL         # низ верхнего наличника


def casing(side):
    """side = +1 — сторона коридора (y > 0), -1 — сторона ванной (y < -WALL)"""
    y0 = 0.0 if side > 0 else -WALL

    def P(a, d, seg_pt):
        x, z = seg_pt
        return (x, y0 + side * d, z)

    n = len(PROF)
    for i in range(n - 1):
        (a0, d0), (a1, d1) = PROF[i], PROF[i + 1]
        front = abs(d0 - CAS_T) < 1e-6 and abs(d1 - CAS_T) < 1e-6
        # рельсы: для точки сечения (a) — левая стойка снизу, угол слева, угол справа, правая снизу
        def rail(a):
            r = CI + a
            return [(-r, 0.0), (-r, CZ + a), (r, CZ + a), (r, 0.0)]
        r0, r1 = rail(a0), rail(a1)
        if front:
            ua0, ua1 = col(U_CAS, a0 / CAS_W), col(U_CAS, a1 / CAS_W)
        else:
            ua0, ua1 = col(U_EDGE, 0.2), col(U_EDGE, 0.8)
        # нормаль наружу: для лица — от стены, для кромок — поперёк доски
        mid_a = (a0 + a1) / 2
        out_d = side * (1 if (d0 + d1) / 2 > CAS_T / 2 else 0.2)
        for k0, k1, kind in ((0, 1, "L"), (1, 2, "H"), (3, 2, "R")):
            pts = [P(a0, d0, r0[k0]), P(a1, d1, r1[k0]), P(a1, d1, r1[k1]), P(a0, d0, r0[k1])]
            if kind == "H":
                vv = [v_head(p[0]) for p in pts]
                out_a = (0, 0, 1) if mid_a > CAS_W / 2 else (0, 0, -1)
            else:
                vv = [v_post(p[2]) for p in pts]
                sx = -1 if kind == "L" else 1
                out_a = (sx, 0, 0) if mid_a > CAS_W / 2 else (-sx, 0, 0)
            uu = [ua0, ua1, ua1, ua0]
            if front:
                out = (0, side, 0)
            else:
                out = (out_a[0] + 0, side * 0.3, out_a[2])
            face(pts, list(zip(uu, vv)), out=out)


casing(1)
casing(-1)

# ---------- порожек ----------
C = 0.004
TPROF = [(0.0, 0.0), (0.0, TH_H - C), (-C, TH_H), (-WALL + C, TH_H), (-WALL, TH_H - C), (-WALL, 0.0)]
for i in range(len(TPROF) - 1):
    (y0, z0), (y1, z1) = TPROF[i], TPROF[i + 1]
    t0 = (i / (len(TPROF) - 1))
    t1 = ((i + 1) / (len(TPROF) - 1))
    my, mz = (y0 + y1) / 2 + WALL / 2, (z0 + z1) / 2
    face([(-XI, y0, z0), (XI, y0, z0), (XI, y1, z1), (-XI, y1, z1)],
         [(col(U_TH, t0), 0.05), (col(U_TH, t0), 0.05 + 2 * XI / LEN),
          (col(U_TH, t1), 0.05 + 2 * XI / LEN), (col(U_TH, t1), 0.05)],
         out=(0, my, mz + 0.001))

bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

# ---------- объект, материал, экспорт ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
me = bpy.data.meshes.new("BtDoorFrame_nocol")
bm.to_mesh(me)
bm.free()
ob = bpy.data.objects.new("BtDoorFrame_nocol", me)
bpy.context.scene.collection.objects.link(ob)

mat = bpy.data.materials.new("BtDoorFrame")
mat.use_nodes = True
mat.use_backface_culling = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 1.0
bsdf.inputs["Specular IOR Level"].default_value = 0.0
img = nt.nodes.new("ShaderNodeTexImage")
img.image = bpy.data.images.load(TEX)
nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
me.materials.append(mat)

tris = sum(len(p.vertices) - 2 for p in me.polygons)
print("BT_FRAME: faces %d tris %d" % (len(me.polygons), tris))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLTF_SEPARATE", export_texture_dir="../textures",
                          export_keep_originals=True, export_yup=True, export_apply=False,
                          use_selection=False)
