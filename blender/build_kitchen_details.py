"""Мелочи кухни, сделанные заново и подробнее — по фото автора docs/references/kitchen/02 и 03:
  kt_cutting_board — бамбуковая доска со скруглёнными углами и сквозной прорезью-ручкой;
  kt_multicooker   — белая мультиварка (как на фото 02): круглый корпус, чёрная чаша, открытая крышка,
                     чёрная панель с кнопкой спереди, ручки по бокам;
  kt_dog_bowls     — две стальные миски Хьюги в чёрной стойке: крестовина на полу, стойка, рамка с кольцами;
  kt_vent_grille   — кремовая пластиковая решётка: жалюзи внизу, круглый патрубок сверху;
  kt_duct          — гофра от вытяжки; конец поворачивает к стене и надет на патрубок решётки.

Атлас locations/apartment/textures/kt_details.png (прямоугольники — blender/kitchen_details_atlas.json,
делает build_kitchen_textures.py → make_details).

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх.
Начало: доска, мультиварка, миски — центр низа; решётка — левый задний нижний угол (спиной к стене);
гофра — точка мира (0, пол кухни, 0), построена сразу на своём месте.

Запуск фоном: blender -b blender/kitchen.blend --python blender/build_kitchen_details.py
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_details.png")
ATLAS = json.load(open(os.path.join(ROOT, "blender", "kitchen_details_atlas.json"), encoding="utf-8"))
SIZE = 512.0


def uv(name, u, v):
    x0, y0, x1, y1 = ATLAS[name]
    u = min(max(u, 0.0), 1.0)
    v = min(max(v, 0.0), 1.0)
    return ((x0 + 1 + (x1 - x0 - 2) * u) / SIZE, 1 - (y1 - 1 - (y1 - y0 - 2) * v) / SIZE)


class Model:
    def __init__(self):
        self.bm = bmesh.new()
        self.uvl = self.bm.loops.layers.uv.verify()

    def face(self, pts, reg, uvs):
        f = self.bm.faces.new([self.bm.verts.new(tuple(p)) for p in pts])
        for loop, (u, v) in zip(f.loops, uvs):
            loop[self.uvl].uv = uv(reg, u, v)
        return f

    def lathe(self, prof, seg, xf=None, planar=None):
        """Тело вращения вокруг Z. prof — [(r, z, регион, v)], регион полосы берётся у её нижней точки.
        planar — имена регионов, которые кладутся сверху (u, v по x, y), а не вокруг."""
        planar = planar or ()
        rmax = max(p[0] for p in prof) or 1.0
        for i in range(len(prof) - 1):
            (r0, z0, reg, v0), (r1, z1, _, v1) = prof[i], prof[i + 1]
            for s in range(seg):
                a0, a1 = 2 * math.pi * s / seg, 2 * math.pi * (s + 1) / seg
                pts, uvs = [], []
                for r, a, z, v in ((r0, a0, z0, v0), (r0, a1, z0, v0), (r1, a1, z1, v1), (r1, a0, z1, v1)):
                    p = (r * math.cos(a), r * math.sin(a), z)
                    if any((Vector(p) - Vector(q)).length < 1e-9 for q in pts):
                        continue                                    # точка на оси — выходит треугольник
                    pts.append(p)
                    if reg in planar:
                        uvs.append((0.5 + p[0] / (2 * rmax), 0.5 + p[1] / (2 * rmax)))
                    else:
                        uvs.append((a / (2 * math.pi), v))
                if len(pts) < 3:
                    continue
                if xf:
                    pts = [xf @ Vector(p) for p in pts]
                self.face(pts, reg, uvs)

    def rbox(self, x0, x1, y0, y1, z0, z1, r, reg, front=None, top=None, xf=None):
        """Коробка со скруглёнными рёбрами; UV по направлению грани, в пределах всей коробки."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                           (z0 + z1) / 2 + v.co.z * (z1 - z0)))
        if r > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges) + list(tmp.verts), offset=r, segments=1, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
        tmp.normal_update()
        lo, size = (x0, y0, z0), (max(x1 - x0, 1e-6), max(y1 - y0, 1e-6), max(z1 - z0, 1e-6))
        for f in tmp.faces:
            n = f.normal
            if n.z > 0.6:
                rg, ax = top or reg, (0, 1)
            elif n.y < -0.6:
                rg, ax = front or reg, (0, 2)
            elif abs(n.x) > abs(n.y):
                rg, ax = reg, (1, 2)
            else:
                rg, ax = reg, (0, 2)
            pts = [(xf @ v.co) if xf else v.co.copy() for v in f.verts]
            uvs = [((v.co[ax[0]] - lo[ax[0]]) / size[ax[0]], (v.co[ax[1]] - lo[ax[1]]) / size[ax[1]]) for v in f.verts]
            self.face(pts, rg, uvs)
        tmp.free()

    def finish(self, name, sharp=40):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(sharp))   # круглое — гладко, рёбра — острые
        return me


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


# ---------------------------------------------------------------- доска
def cutting_board():
    bw, bl, bt, rc = 0.30, 0.44, 0.018, 0.035
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()

    def loop(pts):
        vs = [bm.verts.new((x, y, 0)) for x, y in pts]
        return [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]

    outer = []
    for cx, cy, a0 in ((bw / 2 - rc, -bl / 2 + rc, -90), (bw / 2 - rc, bl / 2 - rc, 0),
                       (-bw / 2 + rc, bl / 2 - rc, 90), (-bw / 2 + rc, -bl / 2 + rc, 180)):
        for i in range(4):
            a = math.radians(a0 + 30 * i)
            outer.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
    hole, hw, hr, hy = [], 0.024, 0.017, -0.163        # прорезь-ручка: «стадион» у ближнего края
    for cx, a0 in ((hw, -90), (-hw, 90)):
        for i in range(7):
            a = math.radians(a0 + 30 * i)
            hole.append((cx + hr * math.cos(a), hy + hr * math.sin(a)))
    edges = loop(outer) + loop(hole)
    faces = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)["geom"]
    faces = [f for f in faces if isinstance(f, bmesh.types.BMFace)]
    # убрать треугольники внутри прорези
    inside = [f for f in faces if abs(f.calc_center_median().y - hy) < hr and abs(f.calc_center_median().x) < hw + hr]
    bmesh.ops.delete(bm, geom=inside, context="FACES_ONLY")
    faces = [f for f in bm.faces]
    for f in faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    ext = bmesh.ops.extrude_face_region(bm, geom=faces, use_keep_orig=True)
    for v in [g for g in ext["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z += bt
    for f in faces:
        f.normal_flip()                                  # низ смотрит вниз
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.normal_update()
        for lp in f.loops:
            co = lp.vert.co
            if abs(f.normal.z) > 0.6:
                lp[uvl].uv = uv("board_top", (co.x + bw / 2) / bw, (co.y + bl / 2) / bl)
            else:
                lp[uvl].uv = uv("board_edge", ((co.x + co.y) / (bw + bl)) % 1.0, co.z / bt)
    me = bpy.data.meshes.new("KtCuttingBoard_nocol")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40))
    return me, []


# ---------------------------------------------------------------- мультиварка
def multicooker():
    m, seg = Model(), 16
    W, B = "cooker_white", "cooker_black"
    body = [(0.118, 0.000, W, 0.0), (0.137, 0.012, W, 0.08), (0.147, 0.050, W, 0.28), (0.149, 0.110, W, 0.60),
            (0.146, 0.165, W, 0.88), (0.139, 0.186, W, 0.98), (0.131, 0.192, B, 1.0),
            (0.117, 0.192, B, 1.0), (0.112, 0.170, B, 0.85), (0.110, 0.075, B, 0.2), (0.096, 0.062, B, 0.1),
            (0.0, 0.062, B, 0.0)]
    m.lathe(body, seg, planar=())
    for sx in (-1, 1):                                       # ручки по бокам
        x0, x1 = (0.140, 0.172) if sx > 0 else (-0.172, -0.140)
        m.rbox(x0, x1, -0.035, 0.035, 0.150, 0.178, 0.008, W)
    m.rbox(-0.046, 0.046, -0.161, -0.128, 0.055, 0.150, 0.008, "dark", front="panel")   # панель
    # крышка: купол, снизу чёрная; откинута назад на петле, как на фото
    lid = [(0.0, 0.004, B, 0.0), (0.140, 0.004, B, 1.0), (0.150, 0.000, W, 0.0), (0.149, 0.018, W, 0.3),
           (0.135, 0.040, W, 0.6), (0.095, 0.056, W, 0.85), (0.0, 0.062, W, 1.0)]
    hinge_y, hinge_z = 0.140, 0.194
    xf = (Matrix.Translation((0, hinge_y, hinge_z)) @ Matrix.Rotation(math.radians(-100), 4, "X") @
          Matrix.Translation((0, -hinge_y, 0)))
    m.lathe(lid, seg, xf=xf, planar=(B,))
    m.rbox(-0.012, 0.012, -0.030, -0.006, 0.056, 0.078, 0.004, "dark", xf=xf)     # клапан пара
    m.rbox(-0.030, 0.030, 0.118, 0.152, 0.160, 0.200, 0.006, W)                    # петля
    return m.finish("KtMulticooker_nocol"), []


# ---------------------------------------------------------------- миски
def dog_bowls():
    m, K = Model(), "metal_black"
    m.rbox(-0.21, 0.21, -0.016, 0.016, 0.0, 0.020, 0.004, K)       # крестовина на полу
    m.rbox(-0.013, 0.013, -0.13, 0.11, 0.0, 0.018, 0.004, K)
    for x in (-0.21, 0.19):                                        # резиновые пятки
        m.rbox(x, x + 0.02, -0.018, 0.018, 0.0, 0.022, 0.003, "dark")
    m.rbox(-0.012, 0.012, -0.012, 0.012, 0.018, 0.34, 0.003, K)    # стойка
    m.rbox(-0.016, 0.016, -0.016, 0.016, 0.33, 0.35, 0.004, "dark")
    m.rbox(-0.03, 0.03, -0.012, 0.012, 0.19, 0.235, 0.004, K)      # хомут на стойке
    m.rbox(-0.025, 0.025, -0.008, 0.008, 0.204, 0.216, 0.0, K)
    ring = [(0.088, 0.204, K, 0), (0.096, 0.204, K, 0), (0.096, 0.216, K, 1), (0.088, 0.216, K, 1),
            (0.088, 0.204, K, 0)]
    bowl = [(0.055, 0.000, "steel_out", 0.0), (0.063, 0.004, "steel_out", 0.05), (0.086, 0.068, "steel_out", 0.85),
            (0.096, 0.076, "steel_out", 0.97), (0.097, 0.080, "steel_out", 1.0), (0.090, 0.080, "steel_in", 1.0),
            (0.083, 0.070, "steel_in", 0.9), (0.064, 0.010, "steel_in", 0.2), (0.0, 0.010, "steel_in", 0.0)]
    for cx in (-0.115, 0.115):
        m.lathe(ring, 12, xf=Matrix.Translation((cx, 0, 0)))
        m.lathe(bowl, 16, xf=Matrix.Translation((cx, 0, 0.148)), planar=("steel_in",))
    return m.finish("KtDogBowls_nocol"), []


# ---------------------------------------------------------------- решётка
GW, GH, GT = 0.17, 0.26, 0.012
SPIGOT = (0.085, 0.185, 0.060, 0.045)      # центр x, z, радиус, вылет


def vent_grille():
    m, C = Model(), "cream"
    m.rbox(0, GW, -GT, 0, 0.125, GH, 0.003, C)                    # верх с патрубком
    m.rbox(0, GW, -GT, 0, 0, 0.018, 0.003, C)                     # низ рамки
    m.rbox(0, 0.018, -GT, 0, 0.018, 0.125, 0.0, C)                # бока рамки
    m.rbox(GW - 0.018, GW, -GT, 0, 0.018, 0.125, 0.0, C)
    m.face([(0.018, -0.002, 0.018), (GW - 0.018, -0.002, 0.018), (GW - 0.018, -0.002, 0.125),
            (0.018, -0.002, 0.125)], "dark", [(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(6):                                            # жалюзи наклонены вниз
        zc = 0.030 + i * 0.0175
        tilt = Matrix.Translation((0, -0.006, zc)) @ Matrix.Rotation(math.radians(35), 4, "X")
        m.rbox(0.018, GW - 0.018, -0.0065, 0.0065, -0.0012, 0.0012, 0.0, C, xf=tilt)
    cx, cz, r, d = SPIGOT
    prof = [(r, 0.0, C, 0.0), (r, d, C, 1.0), (r - 0.005, d, C, 1.0), (r - 0.005, 0.0, "dark", 0.0)]
    xf = Matrix.Translation((cx, -GT, cz)) @ Matrix.Rotation(math.radians(90), 4, "X")
    m.lathe(prof, 16, xf=xf)
    return m.finish("KtVentGrille_nocol", sharp=50), []


# ---------------------------------------------------------------- гофра
GRILLE_AT = (-3.16, 2.36, 0.25)    # где стоит решётка в Godot (x, высота над полом, z)


def duct():
    gx, gh, gz = GRILLE_AT
    ex, eh = gx + SPIGOT[0], gh + SPIGOT[1]
    ez = gz + GT + SPIGOT[3]                                   # торец патрубка
    path = [(-1.12, 2.10, 1.90), (-1.12, 2.26, 1.55), (-1.13, 2.22, 1.05), (-1.14, 2.28, 0.60),
            (-1.25, 2.36, 0.36), (-1.65, 2.40, 0.33), (-2.10, 2.42, 0.33), (-2.50, 2.41, 0.34),
            (-2.78, 2.46, 0.39), (-2.96, 2.52, 0.46), (ex, eh, 0.46), (ex, eh, ez + 0.06),
            (ex, eh, ez - 0.025)]
    P = [Vector((x, -z, y)) for x, y, z in path]
    # Catmull-Rom, потом точки ровно через 4 см (одна полоса = один кусок гофры на текстуре)
    dense = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(24):
            t = k / 24
            dense.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                                (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    dense.append(P[-1])
    step, pts, acc = 0.04, [dense[0]], 0.0
    for a, b in zip(dense, dense[1:]):
        seg_len = (b - a).length
        while acc + seg_len >= step:
            t = (step - acc) / seg_len
            a = a + (b - a) * t
            seg_len = (b - a).length
            pts.append(a.copy())
            acc = 0.0
        acc += seg_len
    if (pts[-1] - P[-1]).length > 0.005:
        pts.append(P[-1])
    # рамки вдоль пути без скручивания
    tang = []
    for i in range(len(pts)):
        t = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        tang.append(t.normalized())
    n = tang[0].cross(Vector((0, 0, 1))).normalized()
    frames = []
    for t in tang:
        n = (n - t * n.dot(t)).normalized()
        frames.append((n, t.cross(n)))
    m, seg, R = Model(), 10, 0.064

    def ring(i, r):
        n1, n2 = frames[i]
        return [pts[i] + (n1 * math.cos(2 * math.pi * s / seg) + n2 * math.sin(2 * math.pi * s / seg)) * r
                for s in range(seg + 1)]

    def tube(i0, i1, r, reg, v_per):
        for i in range(i0, i1):
            a, b = ring(i, r), ring(i + 1, r)
            for s in range(seg):
                u0, u1 = s / seg, (s + 1) / seg
                va, vb = v_per(i), v_per(i + 1)
                m.face([a[s], a[s + 1], b[s + 1], b[s]], reg, [(u0, va), (u1, va), (u1, vb), (u0, vb)])

    tube(0, len(pts) - 1, R, "duct", lambda i: 0.0 if i % 2 == 0 else 1.0)
    # хомуты на концах — чуть толще, гладкие
    tube(0, 1, R + 0.005, "clamp", lambda i: float(i))
    last = len(pts) - 1
    tube(last - 1, last, R + 0.005, "clamp", lambda i: float(i - last + 1))
    return m.finish("KtDuct_nocol", sharp=80), []


ITEMS = [
    ("kt_cutting_board", "KtCuttingBoard", cutting_board),
    ("kt_multicooker", "KtMulticooker", multicooker),
    ("kt_dog_bowls", "KtDogBowls", dog_bowls),
    ("kt_vent_grille", "KtVentGrille", vent_grille),
    ("kt_duct", "KtDuct", duct),
]


def material():
    mt = bpy.data.materials.get("KtDetails") or bpy.data.materials.new("KtDetails")
    mt.use_nodes = True
    mt.use_backface_culling = True
    nt = mt.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(TEX, check_existing=True)
    img.reload()
    tn = nt.nodes.get("KtTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "KtTex"
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return mt


def remove(name):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    me = bpy.data.meshes.get(name)
    if me:
        bpy.data.meshes.remove(me)


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("KitchenDetails")
    if not col:
        col = bpy.data.collections.new("KitchenDetails")
        sc.collection.children.link(col)
    report = []
    for i, (fname, oname, fn) in enumerate(ITEMS):
        vis = oname + "_nocol"
        remove(vis)
        for k in range(3):
            remove(f"{oname}Col{k}-colonly")
        remove(oname + "Col-colonly")
        res = fn()
        me = res[0] if isinstance(res[0], bpy.types.Mesh) else res[0].finish(vis)
        me.name = vis
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        report.append(f"{fname}: {tris(me)} tris")
        for o in sc.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        if fname != "kt_duct":
            ob.location = (i * 0.6, -12.0, 0)
    print("\n".join(report))


if __name__ == "__main__":
    build()
