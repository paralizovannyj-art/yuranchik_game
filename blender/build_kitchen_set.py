"""Кухонный гарнитур и техника квартиры 47 (фото docs/references/kitchen/, в основном 04).

Каждая вещь — отдельная модель в locations/apartment/models/kt_<имя>.gltf.
Все на одном атласе locations/apartment/textures/kt_set.png
(прямоугольники — blender/kitchen_atlas.json, их пишет build_kitchen_textures.py).
Ручки, конфорки, кнопки, магниты — нарисованы в текстуре, не геометрия.

Оси в Blender: X — вправо (если смотреть на фасад), -Y — вперёд (фасад), Z — вверх.
Начало координат у мебели — левый задний нижний угол (ставится спиной к стене).
У гофры начало — точка мира (0, пол, 0): она построена сразу на своём месте.

Запуск в живом Blender через Blender MCP (сцена «Kitchen», чужие сцены не трогает):
    exec(open(r"<проект>/blender/build_kitchen_set.py", encoding="utf-8").read(), {"__name__": "__main__"})
Если сцена «Kitchen» была не включена — скрипт её включит и попросит запустить ещё раз.
"""
import json
import math
import os

import bmesh
import bpy

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_set.png")
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
ATLAS = json.load(open(os.path.join(ROOT, "blender", "kitchen_atlas.json"), encoding="utf-8"))
SIZE = 512.0

LEG = 0.06        # ножки тумб
TOP = 0.88        # верх столешницы
DEPTH = 0.60      # глубина нижних тумб
UP_D = 0.32       # глубина верхних шкафов
UP_H = 0.70       # высота верхних шкафов


# ---------------------------------------------------------------- основа
def rect_uv(name, u, v, flip_u=False, flip_v=False):
    """u, v в 0..1 внутри прямоугольника атласа -> UV Blender (v вверх)."""
    x0, y0, x1, y1 = ATLAS[name]
    if flip_u:
        u = 1 - u
    if flip_v:
        v = 1 - v
    pad = 0.5
    px = x0 + pad + (x1 - x0 - 2 * pad) * u
    py = y1 - pad - (y1 - y0 - 2 * pad) * v      # v=0 — низ прямоугольника
    return (px / SIZE, 1 - py / SIZE)


class Mesh:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()

    def quad(self, pts, rect, flip_u=False, flip_v=False):
        """pts: 4 точки по кругу, начиная с левой нижней (если смотреть на грань)."""
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[self.uv].uv = rect_uv(rect, u, v, flip_u, flip_v)
        return f

    def box(self, x0, x1, y0, y1, z0, z1, front="carcass", side="carcass", top=None,
            bottom=None, back=None, flip_u=False, flip_v=False, skip=()):
        top = top or side
        bottom = bottom or side
        back = back or side
        f = {
            "front": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "back": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
            "left": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            "right": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "top": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            "bottom": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
        }
        rects = {"front": front, "back": back, "left": side, "right": side, "top": top, "bottom": bottom}
        for k, pts in f.items():
            if k in skip:
                continue
            if k == "front":
                self.quad(pts, rects[k], flip_u, flip_v)
            else:
                self.quad(pts, rects[k])

    def cylinder(self, cx, cy, z0, z1, r, rect, seg=8, cap=True):
        ring0 = [(cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0) for i in range(seg)]
        ring1 = [(x, y, z1) for x, y, _ in ring0]
        for i in range(seg):
            j = (i + 1) % seg
            self.quad([ring0[i], ring0[j], ring1[j], ring1[i]], rect)
        if cap:
            vs = [self.bm.verts.new(p) for p in ring1]
            f = self.bm.faces.new(vs)
            for loop in f.loops:
                loop[self.uv].uv = rect_uv(rect, 0.5, 0.5)

    def finish(self, name):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = False
        return me


def legs(m, w, d):
    for x in (0.04, w - 0.07):
        for y in (-d + 0.04, -0.07):
            m.box(x, x + 0.03, y, y + 0.03, 0, LEG, front="black", side="black")


def base_carcass(m, w, front="carcass", flip_v=False):
    legs(m, w, DEPTH)
    m.box(0, w, -DEPTH + 0.02, 0, LEG, TOP - 0.04, front=front, side="carcass", flip_v=flip_v)


def counter(m, w, rect="counter", edge="counter"):
    m.box(0, w, -DEPTH - 0.01, 0, TOP - 0.04, TOP, front=edge, side=edge, top=rect)


def door(m, x0, x1, z0, z1, y_front, rect="door", flip_u=False, flip_v=False, t=0.018):
    m.box(x0 + 0.002, x1 - 0.002, y_front - t, y_front, z0, z1, front=rect, side="wood",
          flip_u=flip_u, flip_v=flip_v, skip=("back",))


# ---------------------------------------------------------------- вещи
def sink_cabinet():
    m, w = Mesh(), 1.00
    base_carcass(m, w)
    y = -DEPTH + 0.02
    door(m, 0.0, 0.5, LEG + 0.01, TOP - 0.05, y, flip_u=True, flip_v=True)
    door(m, 0.5, 1.0, LEG + 0.01, TOP - 0.05, y, flip_v=True)
    counter(m, w, rect="sink", edge="steel")
    # белый смеситель-водонагреватель (фото 4)
    m.box(0.30, 0.36, -0.08, -0.02, TOP, TOP + 0.14, front="white", side="white")
    m.box(0.31, 0.35, -0.22, -0.08, TOP + 0.10, TOP + 0.13, front="white", side="white")
    return m, w


def drawers():
    m, w = Mesh(), 0.40
    base_carcass(m, w)
    y = -DEPTH + 0.02
    z = TOP - 0.05
    for h in (0.17, 0.17, 0.17):
        door(m, 0, w, z - h, z, y, rect="drawer")
        z -= h
    door(m, 0, w, LEG + 0.01, z, y, rect="drawer")
    counter(m, w)
    return m, w


def stove():
    m, w = Mesh(), 0.50
    legs(m, w, DEPTH)
    m.box(0, w, -DEPTH, 0, LEG, TOP - 0.02, front="oven", side="steel", top="hob")
    return m, w


def base_cabinet():
    m, w = Mesh(), 0.60
    base_carcass(m, w)
    door(m, 0, w, LEG + 0.01, TOP - 0.05, -DEPTH + 0.02, rect="basecab")
    counter(m, w)
    return m, w


def upper_cabinets():
    m, w = Mesh(), 1.40
    m.box(0, w, -UP_D + 0.02, 0, 0, UP_H)
    dw = w / 3
    for i in range(3):
        door(m, i * dw, (i + 1) * dw, 0.0, UP_H, -UP_D + 0.02, flip_u=(i == 0))
    return m, w


def hood_cabinet():
    m, w = Mesh(), 0.50
    m.box(0, w, -UP_D + 0.02, 0, 0, 0.40)
    door(m, 0, w, 0, 0.40, -UP_D + 0.02, rect="hoodcab")
    return m, w


def hood():
    m, w = Mesh(), 0.50
    m.box(0, w, -0.45, 0, 0, 0.08, front="hood", side="black")
    return m, w


def glass_cabinet():
    m, w = Mesh(), 0.60
    m.box(0, w, -UP_D + 0.02, 0, 0, UP_H)
    door(m, 0, 0.3, 0, UP_H, -UP_D + 0.02, rect="glassdoor", flip_u=True)
    door(m, 0.3, 0.6, 0, UP_H, -UP_D + 0.02, rect="glassdoor")
    return m, w


def fridge():
    m, w = Mesh(), 0.60
    m.box(0.03, w - 0.03, -0.58, -0.03, 0, 0.03, front="black", side="black")
    m.box(0, w, -0.62, 0, 0.03, 1.85, front="fridge", side="white")
    return m, w


def microwave():
    m, w = Mesh(), 0.45
    m.box(0, w, -0.33, 0, 0, 0.26, front="micro", side="black")
    return m, w


def breadbox():
    """Стальная хлебница с округлой крышкой (5 граней свода)."""
    m, w, d = Mesh(), 0.38, 0.26
    m.box(0, w, -d, 0, 0, 0.08, front="steel", side="steel")
    prev = None
    for i in range(6):
        a = math.pi * i / 10            # четверть-свод спереди назад
        y = -d + d * (1 - math.cos(a)) * 0.9
        z = 0.08 + 0.09 * math.sin(a)
        if prev:
            m.quad([(0, prev[0], prev[1]), (w, prev[0], prev[1]), (w, y, z), (0, y, z)], "steel")
        prev = (y, z)
    m.quad([(0, prev[0], prev[1]), (w, prev[0], prev[1]), (w, 0, prev[1]), (0, 0, prev[1])], "steel")
    m.quad([(w, 0, 0.08), (0, 0, 0.08), (0, 0, prev[1]), (w, 0, prev[1])], "steel")
    for x in (0, w):     # боковины свода — веером
        pts = []
        for i in range(6):
            a = math.pi * i / 10
            pts.append((x, -d + d * (1 - math.cos(a)) * 0.9, 0.08 + 0.09 * math.sin(a)))
        pts += [(x, 0, prev[1]), (x, 0, 0.08)]
        vs = [m.bm.verts.new(p) for p in (pts if x == w else pts[::-1])]
        f = m.bm.faces.new(vs)
        for loop in f.loops:
            loop[m.uv].uv = rect_uv("steel", 0.5, 0.5)
    return m, w


def kettle():
    m = Mesh()
    m.cylinder(0.09, -0.09, 0, 0.02, 0.085, "black")                 # подставка
    m.cylinder(0.09, -0.09, 0.02, 0.20, 0.075, "kettle", cap=False)
    m.cylinder(0.09, -0.09, 0.20, 0.22, 0.065, "black")              # крышка
    m.box(0.155, 0.18, -0.10, -0.08, 0.05, 0.20, front="black", side="black")  # ручка
    return m, 0.18


def vent_grille():
    m = Mesh()
    m.box(0, 0.22, -0.02, 0, 0, 0.30, front="grille", side="wood")
    return m, 0.22


def duct():
    """Гофра от вытяжки над шкафами к решётке. Точки — мировые координаты Godot
    (x, высота над полом кухни, z); в Blender (x, -z, высота)."""
    path = [(-1.12, 2.10, 1.90), (-1.12, 2.26, 1.55), (-1.13, 2.22, 1.05), (-1.14, 2.28, 0.60),
            (-1.25, 2.36, 0.36), (-1.65, 2.40, 0.33), (-2.10, 2.42, 0.33), (-2.50, 2.38, 0.33),
            (-2.85, 2.48, 0.32), (-3.05, 2.53, 0.30)]      # кухня шире на 0,5 м (гарнитур у x −0,95)
    pts = [(x, -z, y) for x, y, z in path]
    m, r, seg = Mesh(), 0.06, 6
    rings = []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        t = [b[k] - a[k] for k in range(3)]
        ln = math.sqrt(sum(c * c for c in t)) or 1
        t = [c / ln for c in t]
        up = (0, 0, 1)
        n1 = [up[1] * t[2] - up[2] * t[1], up[2] * t[0] - up[0] * t[2], up[0] * t[1] - up[1] * t[0]]
        l1 = math.sqrt(sum(c * c for c in n1)) or 1
        n1 = [c / l1 for c in n1]
        n2 = [t[1] * n1[2] - t[2] * n1[1], t[2] * n1[0] - t[0] * n1[2], t[0] * n1[1] - t[1] * n1[0]]
        rings.append([tuple(p[k] + r * (math.cos(2 * math.pi * s / seg) * n1[k] + math.sin(2 * math.pi * s / seg) * n2[k])
                            for k in range(3)) for s in range(seg)])
    for i in range(len(rings) - 1):
        for s in range(seg):
            q = (s + 1) % seg
            m.quad([rings[i][s], rings[i + 1][s], rings[i + 1][q], rings[i][q]], "duct")
    return m, 0


ITEMS = [  # имя файла, объект, функция, нужен ли блок столкновений
    ("kt_sink_cabinet", "KtSinkCabinet", sink_cabinet, True),
    ("kt_drawers", "KtDrawers", drawers, True),
    ("kt_stove", "KtStove", stove, True),
    ("kt_base_cabinet", "KtBaseCabinet", base_cabinet, True),
    ("kt_upper_cabinets", "KtUpperCabinets", upper_cabinets, True),
    ("kt_hood_cabinet", "KtHoodCabinet", hood_cabinet, True),
    ("kt_hood", "KtHood", hood, False),
    ("kt_glass_cabinet", "KtGlassCabinet", glass_cabinet, True),
    ("kt_fridge", "KtFridge", fridge, True),
    ("kt_microwave", "KtMicrowave", microwave, False),
    ("kt_breadbox", "KtBreadbox", breadbox, False),
    ("kt_kettle", "KtKettle", kettle, False),
    ("kt_vent_grille", "KtVentGrille", vent_grille, False),
    ("kt_duct", "KtDuct", duct, False),
]


def material():
    m = bpy.data.materials.get("KtSet") or bpy.data.materials.new("KtSet")
    m.use_nodes = True
    nt = m.node_tree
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
    return m


def remove(name):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    me = bpy.data.meshes.get(name)
    if me:
        bpy.data.meshes.remove(me)


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("KitchenSet")
    if not col:
        col = bpy.data.collections.new("KitchenSet")
        sc.collection.children.link(col)
    report = []
    x_show = 0.0
    for fname, oname, fn, solid in ITEMS:
        vis, colname = oname + "_nocol", oname + "Col-colonly"
        remove(vis)
        remove(colname)
        m, w = fn()
        me = m.finish(vis)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        objs = [ob]
        if solid:
            bb = [v.co for v in me.vertices]
            lo = [min(c[k] for c in bb) for k in range(3)]
            hi = [max(c[k] for c in bb) for k in range(3)]
            cm = Mesh()
            cm.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
            cme = cm.finish(colname)
            cob = bpy.data.objects.new(colname, cme)
            col.objects.link(cob)
            objs.append(cob)
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        report.append(f"{fname}: {tris} tris")
        for o in sc.objects:
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        # раскладываем рядком для просмотра в Blender (на экспорт не влияет — он уже сделан)
        if fname != "kt_duct":
            for o in objs:
                o.location = (x_show, -3.0, 0)
            x_show += max(w, 0.2) + 0.15
        else:
            ob.location = (0, 0, 0)
        if solid:
            objs[1].hide_set(True)
    print("\n".join(report))


if __name__ == "__main__":
    build()
