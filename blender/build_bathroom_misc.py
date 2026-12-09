"""Вещи у стиралки и на полу ванной квартиры 47 — по фото автора docs/references/bathroom/01, 03, 04:
  bt_washer       — стиральная машина 0,60 × 0,45 × 0,85 (фото 03): объёмный приоткрытый люк со стеклом, манжета и барабан
                    с бельём, пульт с лотком и кнопками, ножки; ржавые потёки под пультом — в текстуре, сверху таз-сушилка, пульверизатор,
                    плетёная корзинка, чёрные провода свисают на перед;
  bt_wood_shelf   — доска-полка над стиралкой на двух кронштейнах, на ней мелочи с фото 03 (кружки, бутылки,
                    свеча, салфетки, бокал, стакан с ручками);
  bt_socket       — двойная розетка над стиралкой;
  bt_laundry_box  — белая пластиковая корзина для белья с прорезями на крышке, у двери под полотенцами;
  bt_basin        — таз на вёдрах за ногами ванны, в тазу тряпка;
  bt_mop          — швабра, прислонена к стене между стиралкой и тазом.

Атлас locations/apartment/textures/bt_misc.png (прямоугольники — blender/bathroom_misc_atlas.json,
делает build_bathroom_textures.py → make_misc). Помощники — из build_bathroom_fixtures.py.

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх. Вещи на стене — начало на стене на уровне
пола; стиралка, полка и розетка — от угла у двери (x = 0), идут по +X. Куда ставить — PLACES ниже.

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_bathroom_misc.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bpy

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
fx = {"__name__": "bathroom_fixtures_lib"}
exec(open(os.path.join(ROOT, "blender", "build_bathroom_fixtures.py"), encoding="utf-8").read(), fx)
fx["lib"]["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bathroom_misc_atlas.json"), encoding="utf-8"))
Model, tris, remove, MODELS, box_mesh = fx["Model"], fx["tris"], fx["remove"], fx["MODELS"], fx["box_mesh"]
T, rot, tube, rrect, strip, cap = fx["T"], fx["rot"], fx["tube"], fx["rrect"], fx["strip"], fx["cap"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "bt_misc.png")

# узел в Godot: (путь в Bathroom, позиция, поворот по Y). 180 — на стене у комнаты Юрчика (смотрит в -Z),
# -90 — на стене у двери (смотрит в -X)
CORNER4 = (-8.70, 8.40, 1.34)
PLACES = {
    "bt_washer": ("Appliances/Washer", CORNER4, 180),
    "bt_wood_shelf": ("Decor/WoodShelf", CORNER4, 180),
    "bt_socket": ("Decor/Socket", CORNER4, 180),
    "bt_laundry_box": ("Props/LaundryBox", (-8.70, 8.40, -0.71), -90),
    "bt_basin": ("Props/Basin", (-10.12, 8.40, 1.07), 0),
    "bt_mop": ("Props/Mop", (-9.50, 8.40, 1.16), 180),
}

WX0, WX1, WD, WH = 0.02, 0.62, 0.45, 0.85


def strips(m, pts, reg, n, k, z, h, seg=8):
    """Цилиндр/коробка со «срезом» фото: k-я из n полос региона по ширине (мелочи на полке)."""
    u0, u1 = k / n, (k + 1) / n
    for s in range(len(pts)):
        (xa, ya), (xb, yb) = pts[s], pts[(s + 1) % len(pts)]
        m.face([(xa, ya, z), (xb, yb, z), (xb, yb, z + h), (xa, ya, z + h)], reg,
               [(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])
    m.face([(x, y, z + h) for x, y in pts], "m_plastic", [(0.5, 0.5)] * len(pts))


def circle(x, y, r, seg=8):
    return [(x + r * math.cos(2 * math.pi * s / seg), y + r * math.sin(2 * math.pi * s / seg)) for s in range(seg)]


def square(x, y, a, b):
    return [(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)]


# ---------------------------------------------------------------- стиралка
WY = -0.435                   # перед корпуса (пульт выступает до -0,448, ручка люка — до -0,45)
DC = (0.32, 0.38)             # центр люка (x, z)
DOOR_OPEN = -70               # люк приоткрыт, как на фото 03 (0 — закрыт)


def door_xf(local=None):
    """Матрица люка: петля слева, поворот наружу, ось люка — к нам (-Y)."""
    m = T(DC[0] - 0.255, WY - 0.006, DC[1]) @ rot("Z", DOOR_OPEN) @ T(0.255, 0, 0) @ rot("X", 90)
    return m @ local if local else m


def washer():
    m = Model()
    # перед корпуса с круглым проёмом: 16 лучей от центра люка до краёв (квадрат 0,6 × 0,6 вокруг центра)
    n, rh = 16, 0.20
    zb = DC[1] - 0.30
    ring = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        c, s_ = math.cos(a), math.sin(a)
        k = 0.30 / max(abs(c), abs(s_))
        ring.append(((DC[0] + rh * c, DC[1] + rh * s_), (DC[0] + k * c, DC[1] + k * s_)))
    fuv = lambda x, z: ((x - WX0) / 0.60, (z - zb) / 0.60)
    for i in range(n):
        (i0, o0), (i1, o1) = ring[i], ring[i + 1]
        pts = [i0, o0, o1, i1]
        m.face([(x, WY, z) for x, z in pts], "w_body", [fuv(x, z) for x, z in pts])
    # бока, цоколь, ножки (зад и низ не видны)
    z0, z1 = 0.02, 0.83
    m.face([(WX0, 0, z0), (WX0, WY, z0), (WX0, WY, z1), (WX0, 0, z1)], "w_side", [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.face([(WX1, WY, z0), (WX1, 0, z0), (WX1, 0, z1), (WX1, WY, z1)], "w_side", [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.face([(WX0, WY + 0.012, z0), (WX1, WY + 0.012, z0), (WX1, WY + 0.012, zb), (WX0, WY + 0.012, zb)], "m_grey",
           [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.face([(WX1, WY, zb), (WX0, WY, zb), (WX0, WY + 0.012, zb), (WX1, WY + 0.012, zb)], "w_side",
           [(0, 0), (1, 0), (1, 1), (0, 1)])
    for x, y in ((WX0 + 0.04, WY + 0.04), (WX1 - 0.04, WY + 0.04)):                  # ножки — только бок
        m.lathe([(0.02, 0.0, "m_dark", 0), (0.02, z0, "m_dark", 1)], 5, xf=T(x, y, 0))
    # крышка
    m.rbox(WX0 - 0.003, WX1 + 0.003, WY - 0.004, 0.0, z1, WH, 0.006, "w_side", top="m_white")
    # пульт: лоток, крестовина кнопок, табло — в текстуре; лоток и крестовина чуть выступают, кнопка питания
    m.rbox(WX0 + 0.004, WX1 - 0.004, WY - 0.013, WY + 0.02, 0.68, z1, 0.005, "w_side", front="w_panel", top="w_side")
    m.rbox(0.045, 0.251, WY - 0.019, WY - 0.012, 0.692, 0.811, 0.002, "w_side", front="w_drawer", top="w_side")
    m.lathe([(0.0, 0.0, "w_dial", 0), (0.041, 0.0, "w_dial", 0), (0.041, 0.005, "w_dial", 1), (0.0, 0.006, "w_dial", 1)],
            8, xf=T(0.345, WY - 0.013, 0.755) @ rot("X", 90), planar=("w_dial",))
    m.lathe([(0.016, 0.0, "m_dark", 0), (0.015, 0.008, "m_dark", 1), (0.0, 0.009, "m_dark", 1)], 8,
            xf=T(0.579, WY - 0.013, 0.764) @ rot("X", 90))
    # проём: обод, резиновая манжета, барабан с дырочками, бельё
    tun = T(DC[0], WY, DC[1]) @ rot("X", 90)
    m.lathe([(0.232, 0.0, "w_ring", 0), (0.21, 0.007, "w_ring", 1), (0.20, 0.0, "w_ring", 1)],
            n, xf=tun)
    m.lathe([(0.20, 0.0, "w_rubber", 1), (0.186, -0.03, "w_rubber", 0.5), (0.18, -0.07, "w_rubber", 0),
             (0.18, -0.07, "w_drum", 0), (0.18, -0.34, "w_drum", 3), (0.0, -0.34, "w_drum", 3)], n, xf=tun,
            planar=())
    m.lathe([(0.0, 0.0, "w_laundry", 0), (0.12, 0.0, "w_laundry", 0), (0.10, 0.05, "w_laundry", 0),
             (0.04, 0.08, "w_laundry", 0), (0.0, 0.08, "w_laundry", 0)], 7,
            xf=T(DC[0] + 0.01, WY + 0.20, DC[1] - 0.175) @ rot("Y", 8), planar=("w_laundry",))
    # люк: серое кольцо, выпуклое стекло с двух сторон, ручка, петля
    m.lathe([(0.0, -0.07, "w_glass", 0), (0.15, -0.05, "w_glass", 0), (0.17, -0.005, "w_ring", 0),
             (0.255, 0.0, "w_ring", 0.2), (0.255, 0.035, "w_ring", 0.6), (0.23, 0.05, "w_ring", 1.0),
             (0.17, 0.045, "w_glass", 0), (0.0, 0.055, "w_glass", 0)], 12, xf=door_xf(), planar=("w_glass",))
    m.rbox(0.215, 0.262, -0.03, 0.03, 0.035, 0.062, 0.006, "w_ring", xf=door_xf())
    m.rbox(DC[0] - 0.275, DC[0] - 0.245, WY - 0.012, WY, DC[1] - 0.06, DC[1] + 0.06, 0.004, "w_ring")
    # сверху: таз-сушилка, пульверизатор, плетёная корзинка (фото 03)
    m.lathe([(0.0, 0.0, "m_plastic", 0), (0.11, 0.0, "m_plastic", 0), (0.15, 0.10, "m_plastic", 1.0),
             (0.14, 0.10, "m_plastic", 1.0), (0.10, 0.012, "m_plastic", 0.1), (0.0, 0.012, "m_plastic", 0)], 8,
            xf=T(WX1 - 0.15, -0.24, WH) @ rot("Y", 10))
    x, y = WX0 + 0.30, -0.30
    m.lathe([(0.0, 0.0, "m_white", 0), (0.035, 0.0, "m_white", 0), (0.035, 0.17, "m_white", 1), (0.015, 0.20, "m_white", 1),
             (0.0, 0.20, "m_white", 1)], 8, xf=T(x, y, WH))
    m.rbox(x - 0.012, x + 0.012, y - 0.06, y + 0.01, WH + 0.20, WH + 0.24, 0.005, "m_red")
    m.rbox(x - 0.006, x + 0.006, y - 0.06, y - 0.04, WH + 0.13, WH + 0.21, 0.003, "m_red")
    m.rbox(WX0 + 0.40, WX0 + 0.50, -0.14, -0.04, WH, WH + 0.19, 0.01, "basket", top="m_dark")
    # провода: со столешницы через край на пульт
    tube(m, [(WX0 + 0.38, -0.10, WH + 0.01), (WX0 + 0.40, -0.40, WH + 0.012), (WX0 + 0.41, -WD - 0.004, WH - 0.02),
             (WX0 + 0.40, -WD - 0.006, WH - 0.25)], 0.004, "m_black", seg=4)
    tube(m, [(WX0 + 0.20, -0.20, WH + 0.01), (WX0 + 0.15, -0.38, WH + 0.012), (WX0 + 0.12, -WD - 0.004, WH - 0.01),
             (WX0 + 0.10, -WD - 0.006, WH - 0.10), (WX0 + 0.16, -WD - 0.006, WH - 0.14)], 0.004, "m_black", seg=4)
    return m


# ---------------------------------------------------------------- полка над стиралкой
SH_Z, SH_L, SH_D = 1.18, 0.85, 0.20


def wood_shelf():
    m = Model()
    m.rbox(0.0, SH_L, -SH_D, 0.0, SH_Z - 0.022, SH_Z, 0.004, "shelf_wood", front="shelf_wood", top="shelf_wood")
    for x in (0.12, SH_L - 0.12):                             # уголки-кронштейны
        m.rbox(x - 0.01, x + 0.01, -0.15, 0.0, SH_Z - 0.03, SH_Z - 0.022, 0.0, "m_grey")
        m.rbox(x - 0.01, x + 0.01, -0.012, 0.0, SH_Z - 0.17, SH_Z - 0.022, 0.0, "m_grey")
    z = SH_Z
    # мелочи слева направо как на фото 03 (полосы региона shelf_items по ширине, 9 штук)
    items = [(circle(0.06, -0.12, 0.05), 0.11), (square(0.17, -0.11, 0.06, 0.05), 0.10),
             (circle(0.27, -0.12, 0.04, 8), 0.085), (circle(0.31, -0.06, 0.025, 6), 0.15),
             (square(0.40, -0.11, 0.04, 0.03), 0.09), (circle(0.48, -0.06, 0.022, 6), 0.17),
             (circle(0.55, -0.11, 0.03, 8), 0.07), (square(0.66, -0.12, 0.05, 0.04), 0.05),
             (circle(0.77, -0.10, 0.05, 8), 0.12)]
    for k, (pts, h) in enumerate(items):
        strips(m, pts, "shelf_items", len(items), k, z, h)
    tube(m, [(0.77, -0.10, z + 0.12), (0.76, -0.12, z + 0.22)], 0.004, "m_dark", seg=4)   # ручки в стакане
    tube(m, [(0.785, -0.09, z + 0.12), (0.80, -0.08, z + 0.21)], 0.004, "m_red", seg=4)
    return m


def socket():
    m = Model()
    x0, x1, z0, z1, d = 0.12, 0.27, 0.98, 1.05, 0.018
    m.rbox(x0, x1, -d, 0.0, z0, z1, 0.004, "m_white", front="socket")
    return m


# ---------------------------------------------------------------- корзина для белья
def laundry_box():
    m = Model()
    x0, x1, d, h = 0.03, 0.43, 0.34, 0.42
    ring = rrect(x0, x1, -d, -0.01, 0.04, n=2)
    bot = rrect(x0 + 0.02, x1 - 0.02, -d + 0.02, -0.03, 0.03, n=2)
    strip(m, ring, h - 0.03, bot, 0.0, "m_white", 1.0, 0.0, outward=True)
    lid = rrect(x0 - 0.005, x1 + 0.005, -d - 0.005, -0.005, 0.045, n=2)
    strip(m, lid, h, lid, h - 0.035, "m_white", 1.0, 0.0, outward=True)
    cap(m, lid, h, "laundry_lid", lambda x, y: ((x - x0) / (x1 - x0), (y + d) / d))
    return m


# ---------------------------------------------------------------- таз на вёдрах
def basin():
    m = Model()
    for z0, r0, r1, h, reg in ((0.0, 0.13, 0.15, 0.28, "m_blue"), (0.22, 0.14, 0.16, 0.20, "m_dark")):
        m.lathe([(0.0, z0, reg, 0), (r0, z0, reg, 0), (r1, z0 + h, reg, 1), (r1 - 0.01, z0 + h, reg, 1),
                 (0.0, z0 + h - 0.03, reg, 1)], 10)
    zt = 0.42
    # таз: снаружи пластик, внутри — фото (тряпка на дне)
    out = [(0.0, zt, "m_plastic", 0), (0.17, zt, "m_plastic", 0), (0.25, zt + 0.17, "m_plastic", 1.0),
           (0.27, zt + 0.18, "m_plastic", 1.0)]
    m.lathe(out, 12)
    inner = [(0.27, zt + 0.18, "basin", 0), (0.24, zt + 0.175, "basin", 0), (0.16, zt + 0.015, "basin", 0),
             (0.0, zt + 0.015, "basin", 0)]
    m.lathe(inner, 12, planar=("basin",))
    for a in (0.0, math.pi):                                  # ручки по бокам
        x, y = 0.28 * math.cos(a), 0.28 * math.sin(a)
        m.rbox(x - 0.03, x + 0.03, y - 0.05, y + 0.05, zt + 0.15, zt + 0.18, 0.006, "m_plastic")
    return m


# ---------------------------------------------------------------- швабра
def mop():
    m = Model()
    tube(m, [(0.0, 0.0, 0.03), (0.02, 0.17, 1.30)], 0.012, "m_stick", seg=6)
    m.rbox(-0.14, 0.14, -0.04, 0.04, 0.0, 0.035, 0.01, "m_dark")
    for k in range(5):                                       # тряпка-«верёвки» свисают с головы
        x = -0.12 + k * 0.06
        tube(m, [(x, -0.04, 0.03), (x + 0.01, -0.07, 0.005)], 0.012, "m_mop", seg=4)
    return m


ITEMS = [
    ("bt_washer", "BtWasher", washer, (WX0, WX1, -WD, 0.0, 0.0, WH)),
    ("bt_wood_shelf", "BtWoodShelf", wood_shelf, None),
    ("bt_socket", "BtSocket", socket, None),
    ("bt_laundry_box", "BtLaundryBox", laundry_box, (0.03, 0.43, -0.34, 0.0, 0.0, 0.42)),
    ("bt_basin", "BtBasin", basin, (-0.27, 0.27, -0.27, 0.27, 0.0, 0.60)),
    ("bt_mop", "BtMop", mop, None),
]


def material():
    mt = bpy.data.materials.get("BtMisc") or bpy.data.materials.new("BtMisc")
    mt.use_nodes = True
    mt.use_backface_culling = True
    nt = mt.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(TEX, check_existing=True)
    img.reload()
    tn = nt.nodes.get("BtTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "BtTex"
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return mt


def build():
    sc = bpy.data.scenes.get("Bathroom") or bpy.data.scenes.new("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("BathroomMisc")
    if not col:
        col = bpy.data.collections.new("BathroomMisc")
        sc.collection.children.link(col)
    report = []
    for i, (fname, oname, fn, colbox) in enumerate(ITEMS):
        vis, cn = oname + "_nocol", oname + "Col-colonly"
        remove(vis)
        remove(cn)
        me = fn().finish(vis, sharp=45)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        sel = [ob]
        if colbox:
            cob = bpy.data.objects.new(cn, box_mesh(cn, colbox))
            col.objects.link(cob)
            sel.append(cob)
        report.append(f"{fname}: {tris(me)} tris")
        for o in sc.objects:
            o.select_set(o in sel)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        for o in sel:
            o.location = (i * 1.0, 6.0, 0)
        for o in sel[1:]:
            o.hide_set(True)
    print("\n".join(report))


if __name__ == "__main__":
    build()
