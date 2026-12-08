"""Мебель кухни квартиры 47 — подробнее, по фото автора docs/references/kitchen/01 и 04:
тумба с мойкой, тумба с ящиками, тумба у холодильника, три верхних шкафа, шкаф над вытяжкой,
шкаф со стеклом, стол и табурет.

Как на фото: корпус из светлого дерева (бук), кремовые дверцы с деревянной кромкой и щелями между ними,
стальные ручки-скобы на ножках, тёмно-коричневая столешница со скруглённым передним краем,
тумбы на чёрных ножках, мойка — стальная, с настоящей чашей и сушилкой с рёбрами, у шкафа со стеклом —
деревянные рамки и рифлёное коричневое стекло.

Атлас locations/apartment/textures/kt_furniture.png (прямоугольники — blender/kitchen_furniture_atlas.json,
делает build_kitchen_textures.py → make_furniture). Помощники (Model: rbox, lathe) — из build_kitchen_details.py.

Оси Blender: X — вправо (если смотреть на фасад), -Y — вперёд (фасад, = +Z Godot), Z — вверх.
Начало у шкафов — левый задний нижний угол (ставится спиной к стене), у стола и табурета — центр низа.
Размеры шкафов прежние (они уже стоят в сцене).

Запуск фоном: blender -b blender/kitchen.blend --python blender/build_kitchen_furniture.py
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
lib = {"__name__": "kitchen_details_lib"}
exec(open(os.path.join(ROOT, "blender", "build_kitchen_details.py"), encoding="utf-8").read(), lib)
lib["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "kitchen_furniture_atlas.json"), encoding="utf-8"))
Model = lib["Model"]
MODELS = lib["MODELS"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_furniture.png")

LEG = 0.06        # ножки тумб
TOP = 0.88        # верх столешницы
DEPTH = 0.60      # глубина нижних тумб
UP_D = 0.32       # глубина верхних шкафов
UP_H = 0.70       # высота верхних шкафов
T = 0.016         # толщина плит корпуса
DT = 0.018        # толщина дверцы
GAP = 0.003       # щель вокруг дверцы


# ---------------------------------------------------------------- детали
def legs(m, w, d):
    for x in (0.05, w - 0.05):
        for y in (-d + 0.07, -0.06):
            m.lathe([(0.017, 0.0, "black", 0), (0.017, LEG, "black", 1), (0.0, LEG, "black", 1)], 8,
                    xf=Matrix.Translation((x, y, 0)))


def carcass(m, w, d, z0, z1, top=True):
    """Короб: две боковины, низ, верх — светлое дерево; спереди между дверцами видно торцы."""
    m.rbox(0, T, -d, 0, z0, z1, 0.0, "beech")
    m.rbox(w - T, w, -d, 0, z0, z1, 0.0, "beech")
    m.rbox(T, w - T, -d, 0, z0, z0 + T, 0.0, "beech")
    if top:                                       # у тумбы с мойкой верха нет — там чаша
        m.rbox(T, w - T, -d, 0, z1 - T, z1, 0.0, "beech")
    m.face([(T, -d + 0.004, z0 + T), (w - T, -d + 0.004, z0 + T), (w - T, -d + 0.004, z1 - T),
            (T, -d + 0.004, z1 - T)], "dark", [(0, 0), (1, 0), (1, 1), (0, 1)])     # тёмная глубина за щелями


def door(m, x0, x1, z0, z1, y_front, reg="door"):
    m.rbox(x0 + GAP, x1 - GAP, y_front - DT, y_front, z0 + GAP, z1 - GAP, 0.0025, "beech", front=reg)


def handle(m, x, z, y_front, length, vertical):
    """Ручка-скоба: две ножки и перекладина, стоит на 2,5 см от дверцы."""
    hl = length / 2
    yb = y_front - 0.025
    if vertical:
        for dz in (-hl + 0.008, hl - 0.008):
            m.rbox(x - 0.004, x + 0.004, yb, y_front, z + dz - 0.004, z + dz + 0.004, 0.0, "handle")
        m.rbox(x - 0.005, x + 0.005, yb - 0.008, yb + 0.002, z - hl, z + hl, 0.003, "handle")
    else:
        for dx in (-hl + 0.008, hl - 0.008):
            m.rbox(x + dx - 0.004, x + dx + 0.004, yb, y_front, z - 0.004, z + 0.004, 0.0, "handle")
        m.rbox(x - hl, x + hl, yb - 0.008, yb + 0.002, z - 0.005, z + 0.005, 0.003, "handle")


def counter(m, w):
    m.rbox(0, w, -DEPTH - 0.01, 0, TOP - 0.038, TOP, 0.012, "c_edge", top="counter")


def base(m, w, top=True):
    legs(m, w, DEPTH)
    carcass(m, w, DEPTH - 0.02, LEG, TOP - 0.038, top)


# ---------------------------------------------------------------- тумбы
def sink_cabinet():
    m, w = Model(), 1.00
    base(m, w, top=False)
    yf = -DEPTH + 0.02
    door(m, 0.0, 0.5, LEG, TOP - 0.045, yf)
    door(m, 0.5, 1.0, LEG, TOP - 0.045, yf)
    handle(m, 0.45, TOP - 0.16, yf - DT, 0.14, True)
    handle(m, 0.55, TOP - 0.16, yf - DT, 0.14, True)
    # стальная мойка: плита с вырезом, чаша слева, сушилка с рёбрами справа, бортик у стены
    z1, z0 = TOP, TOP - 0.03
    bx0, bx1, by0, by1, bd = 0.08, 0.48, -0.50, -0.12, 0.16
    m.rbox(0, bx0, -DEPTH - 0.01, 0, z0, z1, 0.0, "steel")
    m.rbox(bx1, w, -DEPTH - 0.01, 0, z0, z1, 0.0, "steel", top="drainer")
    m.rbox(bx0, bx1, -DEPTH - 0.01, by0, z0, z1, 0.0, "steel")
    m.rbox(bx0, bx1, by1, 0, z0, z1, 0.0, "steel")
    m.rbox(0, w, -DEPTH - 0.025, -DEPTH - 0.005, z0 - 0.012, z1 + 0.004, 0.008, "steel")   # завёрнутый край
    m.rbox(0, w, -0.02, 0, z1, z1 + 0.035, 0.006, "steel")                                  # бортик
    zb = z1 - bd
    walls = [((bx0, by0), (bx1, by0)), ((bx1, by0), (bx1, by1)), ((bx1, by1), (bx0, by1)), ((bx0, by1), (bx0, by0))]
    for (ax, ay), (cx, cy) in walls:      # стенки чаши смотрят внутрь
        m.face([(cx, cy, zb), (ax, ay, zb), (ax, ay, z1), (cx, cy, z1)], "bowl", [(1, 0), (0, 0), (0, 1), (1, 1)])
    m.face([(bx0, by0, zb), (bx1, by0, zb), (bx1, by1, zb), (bx0, by1, zb)], "drain",
           [(0, 0), (1, 0), (1, 1), (0, 1)])
    # белый смеситель-водонагреватель (фото 4)
    m.rbox(0.30, 0.37, -0.09, -0.02, z1, z1 + 0.15, 0.015, "white")
    m.rbox(0.315, 0.355, -0.24, -0.08, z1 + 0.105, z1 + 0.13, 0.008, "white")
    m.rbox(0.325, 0.345, -0.24, -0.22, z1 + 0.07, z1 + 0.11, 0.004, "handle")
    return m, w


def drawers():
    m, w = Model(), 0.40
    base(m, w)
    yf = -DEPTH + 0.02
    z = TOP - 0.045
    for h in (0.17, 0.17, 0.17, None):
        z0 = LEG if h is None else z - h
        door(m, 0, w, z0, z, yf)
        handle(m, w / 2, z - 0.05 if h else z - 0.07, yf - DT, 0.16, False)
        z = z0
    counter(m, w)
    return m, w


def base_cabinet():
    m, w = Model(), 0.60
    base(m, w)
    yf = -DEPTH + 0.02
    door(m, 0, w, LEG, TOP - 0.045, yf)
    handle(m, 0.05, TOP - 0.16, yf - DT, 0.14, True)
    counter(m, w)
    return m, w


# ---------------------------------------------------------------- верхние шкафы
def upper_cabinets():
    m, w = Model(), 1.40
    carcass(m, w, UP_D - DT, 0, UP_H)
    yf = -UP_D + DT
    dw = w / 3
    for i, hx in enumerate((dw - 0.05, dw + 0.05, 2 * dw + 0.05)):
        door(m, i * dw, (i + 1) * dw, 0, UP_H, yf)
        handle(m, hx, 0.13, yf - DT, 0.14, True)
    return m, w


def hood_cabinet():
    m, w = Model(), 0.50
    carcass(m, w, UP_D - DT, 0, 0.40)
    yf = -UP_D + DT
    door(m, 0, w, 0, 0.40, yf)
    handle(m, w / 2, 0.04, yf - DT, 0.16, False)
    return m, w


def glass_cabinet():
    m, w = Model(), 0.60
    carcass(m, w, UP_D - DT, 0, UP_H)
    yf = -UP_D + DT
    for x0, x1 in ((0.0, 0.3), (0.3, 0.6)):
        a, b, z0, z1, f = x0 + GAP, x1 - GAP, GAP, UP_H - GAP, 0.05
        m.rbox(a, b, yf - DT, yf, z0, z0 + f, 0.002, "beech")          # рамка
        m.rbox(a, b, yf - DT, yf, z1 - f, z1, 0.002, "beech")
        m.rbox(a, a + f, yf - DT, yf, z0 + f, z1 - f, 0.0, "beech")
        m.rbox(b - f, b, yf - DT, yf, z0 + f, z1 - f, 0.0, "beech")
        gy = yf - DT * 0.4
        m.face([(a + f, gy, z0 + f), (b - f, gy, z0 + f), (b - f, gy, z1 - f), (a + f, gy, z1 - f)], "glass",
               [(0, 0), (1, 0), (1, 1), (0, 1)])
        handle(m, (x0 + x1) / 2, 0.025, yf - DT, 0.12, False)
    m.rbox(T, w - T, -UP_D + 0.06, -0.01, 0.34, 0.34 + T, 0.0, "beech")   # полка за стеклом
    return m, w


# ---------------------------------------------------------------- стол и табурет
TW, TD, TH = 0.70, 0.80, 0.75


def table():
    m = Model()
    m.rbox(-TW / 2, TW / 2, -TD / 2, TD / 2, TH - 0.03, TH, 0.004, "beech")
    m.rbox(-TW / 2 + 0.05, TW / 2 - 0.05, -TD / 2 + 0.05, TD / 2 - 0.05, TH - 0.11, TH - 0.03, 0.0, "beech")
    leg = [(0.018, 0.000, "beech", 0.0), (0.021, 0.010, "beech", 0.02), (0.021, 0.250, "beech", 0.33),
           (0.030, 0.290, "beech", 0.39), (0.030, 0.360, "beech", 0.48), (0.024, 0.390, "beech", 0.53),
           (0.026, TH - 0.11, "beech", 1.0)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.lathe(leg, 10, xf=Matrix.Translation((sx * (TW / 2 - 0.07), sy * (TD / 2 - 0.07), 0)))
    return m, [(-TW / 2, TW / 2, -TD / 2, TD / 2, 0, TH)]


def stool():
    m = Model()
    m.rbox(-0.16, 0.16, -0.16, 0.16, 0.42, 0.45, 0.008, "beech")
    m.rbox(-0.13, 0.13, -0.13, 0.13, 0.39, 0.42, 0.0, "beech")                 # царга
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.12, sy * 0.12
            m.rbox(x - 0.018, x + 0.018, y - 0.018, y + 0.018, 0, 0.42, 0.004, "beech")
    for y in (-0.12, 0.12):                                                       # перекладины
        m.rbox(-0.11, 0.11, y - 0.01, y + 0.01, 0.12, 0.15, 0.002, "beech")
    for x in (-0.12, 0.12):
        m.rbox(x - 0.01, x + 0.01, -0.11, 0.11, 0.20, 0.23, 0.002, "beech")
    return m, [(-0.16, 0.16, -0.16, 0.16, 0, 0.45)]


# имя файла, объект, функция, вид блока столкновений ("set" — один по габаритам, "list" — свои)
ITEMS = [
    ("kt_sink_cabinet", "KtSinkCabinet", sink_cabinet, "set"),
    ("kt_drawers", "KtDrawers", drawers, "set"),
    ("kt_base_cabinet", "KtBaseCabinet", base_cabinet, "set"),
    ("kt_upper_cabinets", "KtUpperCabinets", upper_cabinets, "set"),
    ("kt_hood_cabinet", "KtHoodCabinet", hood_cabinet, "set"),
    ("kt_glass_cabinet", "KtGlassCabinet", glass_cabinet, "set"),
    ("kt_table", "KtTable", table, "list"),
    ("kt_stool", "KtStool", stool, "list"),
]


def material():
    mt = bpy.data.materials.get("KtFurniture") or bpy.data.materials.new("KtFurniture")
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


def box_mesh(name, b):
    x0, x1, y0, y1, z0, z1 = b
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                (z0 + z1) / 2 + v.co.z * (z1 - z0))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("KitchenFurniture")
    if not col:
        col = bpy.data.collections.new("KitchenFurniture")
        sc.collection.children.link(col)
    report, x_show = [], 0.0
    for fname, oname, fn, ckind in ITEMS:
        vis = oname + "_nocol"
        for n in [vis, oname + "Col-colonly"] + [f"{oname}Col{k}-colonly" for k in range(3)]:
            lib["remove"](n)
        m, extra = fn()
        me = m.finish(vis)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        objs = [ob]
        if ckind == "set":                         # как раньше: один блок по габаритам, имя ...Col
            bb = [v.co for v in me.vertices]
            lo = [min(c[k] for c in bb) for k in range(3)]
            hi = [max(c[k] for c in bb) for k in range(3)]
            boxes = [(oname + "Col-colonly", (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))]
        else:
            boxes = [(f"{oname}Col{k}-colonly", b) for k, b in enumerate(extra)]
        for cn, b in boxes:
            cob = bpy.data.objects.new(cn, box_mesh(cn, b))
            col.objects.link(cob)
            objs.append(cob)
        report.append(f"{fname}: {lib['tris'](me)} tris")
        for o in sc.objects:
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        for o in objs:
            o.location = (x_show, -15.0, 0)
            if o is not ob:
                o.hide_set(True)
        x_show += (extra if ckind == "set" else 0.8) + 0.3
    print("\n".join(report))


if __name__ == "__main__":
    build()
