"""Всё, что лежит на стиралке ванной, — по фото автора 2026-12-14 (docs/references/bathroom/07_washer_top.webp).

Слева (у двери) направо (каждая вещь — отдельная модель bt_wt_*, начало — в центре дна, перед смотрит в -Y):
  Tub          — мутный прозрачный таз Ø 20 см, грязный, с наклейкой; стоит ровно у переднего левого угла,
                 кромкой чуть свешивается за край;
  Wicker       — круглый плетёный поднос Ø 25 см, сквозь прутья видно;
  Bin          — бежевая тканевая корзинка в подносе, в ней коробочки (BoxTeal, BoxWhite) и смотанный белый провод;
  WhiteCord    — один цельный белый провод: витки в корзинке, через край на крышку, петлёй поверх ободка, вилка;
  Spray        — белый пульверизатор с красным кольцом и носиком;
  EggBox       — коробка из-под десятка яиц торчком (окошки с бурыми яйцами), клапаны открыты;
  Straightener — чёрная плойка в коробке, её провод петлёй по крышке и вниз по пульту, вилка висит над люком;
  Headband     — чёрный ободок с ушками и перьями, лежит спереди;
  Stains       — пятна, разводы и пыль на крышке (прозрачная плёнка на 1 мм выше крышки).
WhiteCord, Straightener и Stains построены сразу в рамке стиралки (начало — угол у двери на полу).

Рамка: угол у двери на уровне пола, как у стиралки (-8.70, 8.40, 1.34), поворот 180; стиралка сдвинута автором
на 4,4 см вправо, поэтому крышка — x 0,064…0,664, y 0…-0,44, верх 0,85.
Сборщик меша и экспорт — из build_bt_corner_shelf.py; текстура — build_bt_washer_top_tex.py (запустить первым).
После сборки пишется blender/bt_washer_top_places.json — по нему вещи ставятся в Bathroom/Smalls/Washer.

Запуск в живом Blender через Blender MCP:
    g = {"__name__": "bt_wt"}; exec(open(r"<проект>/blender/build_bt_washer_top.py", encoding="utf-8").read(), g)
    g["build"]()
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
cs = {"__name__": "bt_cs_lib"}
exec(open(os.path.join(ROOT, "blender", "build_bt_corner_shelf.py"), encoding="utf-8").read(), cs)
cs["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bt_washer_top_atlas.json"), encoding="utf-8"))
cs["REG"] = cs["ATLAS"]["items"]["regions"]
TEX = "bt_wt_items.png"
cs["MATS"] = {
    "plastic": ("BtWtPlastic", TEX, 0.0, 0.5, None, False, None),
    "matte": ("BtWtMatte", TEX, 0.0, 0.95, None, False, None),
    "card": ("BtWtCard", TEX, 0.0, 1.0, None, True, None),
    "clear": ("BtWtClear", TEX, 0.0, 0.25, "BLEND", True, None),
    "mask": ("BtWtMask", TEX, 0.0, 1.0, "MASK", True, None),
    "decal": ("BtWtDecal", TEX, 0.0, 1.0, "BLEND", False, None),
}
M, T, rot, tris, export, camel = (cs[k] for k in ("M", "T", "rot", "tris", "export", "camel"))
FRAME = (-8.70, 8.40, 1.34)
FRAME_ROT = 180.0
X0, XW, YF, TOP = 0.064, 0.60, -0.437, 0.85        # крышка стиралки: левый край, ширина, перед, верх
B2G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
I4 = Matrix.Identity(4)

TUB = (0.135, -0.34)
WICKER = (0.22, -0.14)
BIN = (0.25, -0.12)
EGG = (0.52, -0.10)


def tilt(rz, rx=0.0, ry=0.0):
    return rot("X", rx) @ rot("Y", ry) @ rot("Z", rz)


def smooth(pts, n=2):
    pts = [Vector(p) for p in pts]
    for _ in range(n):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            out += [p.lerp(q, 0.25), p.lerp(q, 0.75)]
        out.append(pts[-1])
        pts = out
    return pts


def disc(m, r, z, reg, mat, n=20, xf=I4, down=False, sx=1.0, sy=1.0):
    pts = [(r * sx * math.cos(2 * math.pi * j / n), r * sy * math.sin(2 * math.pi * j / n), z) for j in range(n)]
    if down:
        pts = pts[::-1]
    m.face([xf @ Vector(p) for p in pts], [(0.5 + p[0] / (2 * r * sx), 0.5 + p[1] / (2 * r * sy)) for p in pts], mat, reg)


# ---------------------------------------------------------------- таз, плетёнка, корзинка
def tub():
    """Мутный тонкий таз: одна двусторонняя оболочка; кромка завёрнута наружу."""
    m = M()
    m.lathe([(0.0, 0.0, "tub", 0.0), (0.06, 0.0, "tub", 0.15), (0.066, 0.006, "tub", 0.2), (0.091, 0.084, "tub", 0.92),
             (0.097, 0.089, "tub", 0.97), (0.1, 0.085, "tub", 1.0)], 24, "clear")    # Ø 20 см (автор: «чуть поменьше»)
    return m


def wicker():
    """Плетёный поднос: стенки — решётка (вырез по маске), дно плотное, сверху витой обод."""
    m = M()
    m.lathe([(0.104, 0.004, "wicker", 0.0), (0.125, 0.07, "wicker", 1.0)], 24, "mask")
    disc(m, 0.104, 0.004, "wicker_bottom", "matte", n=24)
    disc(m, 0.104, 0.0, "wicker_bottom", "matte", n=24, down=True)
    ring = [(0.126 * math.cos(2 * math.pi * j / 24), 0.126 * math.sin(2 * math.pi * j / 24), 0.07) for j in range(25)]
    m.tube(ring, 0.0055, "matte", "egg", seg=6, caps=False)
    return m


def fabric_bin():
    """Бежевая тканевая корзинка: стенки чуть продавлены, кромка подвёрнута, внутри темнее."""
    m = M()
    wob = lambda a, z: 1.0 + 0.035 * math.sin(3 * a + 0.7) + 0.02 * math.sin(5 * a + z * 20)
    m.lathe([(0.0, 0.0, "bin", 0), (0.072, 0.0, "bin", 0.0), (0.08, 0.008, "bin", 0.1), (0.085, 0.11, "bin", 0.9),
             (0.088, 0.122, "bin", 1.0), (0.082, 0.126, "bin", 1.0), (0.078, 0.112, "bin_in", 1.0),
             (0.074, 0.008, "bin_in", 0.1), (0.0, 0.008, "bin_in", 0.0)], 20, "matte", sy=0.92, wob=wob)
    return m


def box(reg, w, d, h):
    m = M()
    m.rbox(-w / 2, w / 2, -d / 2, d / 2, 0.0, h, 0.002, "plastic", reg)
    return m


# ---------------------------------------------------------------- пульверизатор
def spray():
    m = M()
    m.lathe([(0.0, 0.0, "grey", 0), (0.036, 0.0, "spray", 0.0), (0.04, 0.008, "spray", 0.04), (0.04, 0.17, "spray", 0.82),
             (0.026, 0.198, "spray", 0.95), (0.015, 0.208, "spray", 1.0)], 16, "plastic", sy=0.72)
    m.lathe([(0.015, 0.206, "red", 0), (0.019, 0.206, "red", 0), (0.019, 0.224, "red", 1), (0.012, 0.226, "red", 1),
             (0.0, 0.226, "red", 1)], 12, "plastic")                                 # красное кольцо
    m.rbox(-0.014, 0.014, -0.066, 0.016, 0.224, 0.262, 0.006, "plastic", "white")   # белая голова
    m.rbox(-0.008, 0.008, -0.074, -0.062, 0.24, 0.258, 0.002, "plastic", "red")     # красный носик
    m.rbox(-0.007, 0.007, -0.054, -0.044, 0.17, 0.228, 0.003, "plastic", "white")   # курок
    m.tube([(0.0, 0.0, 0.21), (0.004, 0.005, 0.1), (0.0, 0.0, 0.01)], 0.002, "plastic", "white", seg=4, caps=False)
    return m


# ---------------------------------------------------------------- коробка из-под яиц
EW, ED, EH = 0.12, 0.10, 0.25


def egg_box():
    m = M()
    x0, x1, y0, y1 = -EW / 2, EW / 2, -ED / 2, ED / 2
    full = [(0, 0), (1, 0), (1, 1), (0, 1)]
    m.face([(x0, y0, 0), (x1, y0, 0), (x1, y0, EH), (x0, y0, EH)], full, "card", "egg_front")
    m.face([(x1, y1, 0), (x0, y1, 0), (x0, y1, EH), (x1, y1, EH)], full, "card", "egg_side")
    m.face([(x1, y0, 0), (x1, y1, 0), (x1, y1, EH), (x1, y0, EH)], full, "card", "egg_side")
    m.face([(x0, y1, 0), (x0, y0, 0), (x0, y0, EH), (x0, y1, EH)], full, "card", "egg_side")
    m.face([(x0, y1, 0.01), (x1, y1, 0.01), (x1, y0, 0.01), (x0, y0, 0.01)], full, "card", "egg_flap")

    def flap(p0, p1, d, ln):
        d = Vector(d).normalized() * ln
        a, b = Vector(p0), Vector(p1)
        m.face([a, b, b + d, a + d], full, "card", "egg_flap")

    th = math.radians(112)
    flap((x0, y1, EH), (x1, y1, EH), (0, -math.cos(th), math.sin(th)), ED * 0.95)          # задний клапан к стене
    th = math.radians(135)
    flap((x1, y0, EH), (x1, y1, EH), (-math.cos(th), 0, math.sin(th)), EW * 0.45)          # правый — наружу
    th = math.radians(70)
    flap((x0, y1, EH), (x0, y0, EH), (math.cos(th), 0, math.sin(th)), EW * 0.4)            # левый — полуприкрыт
    th = math.radians(160)
    flap((x1, y0, EH), (x0, y0, EH), (0, math.cos(th), math.sin(th)), 0.05)                # передний надорван, висит
    return m


# ---------------------------------------------------------------- плойка с проводом (в рамке стиралки)
def straightener():
    m = M()
    ex, ey = EGG
    base = Vector((ex - 0.012, ey - 0.005, TOP + 0.13))
    top = Vector((ex - 0.022, ey - 0.02, TOP + 0.295))
    ax = (top - base).normalized()
    q = ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
    xf = T(*base) @ q
    m.rbox(-0.017, 0.017, -0.012, 0.012, 0.0, (top - base).length, 0.006, "plastic", "device", xf=xf)
    m.lathe([(0.009, 0.0, "black", 0), (0.006, 0.03, "black", 1), (0.0, 0.032, "black", 1)], 8, "plastic",
            xf=T(*top) @ q)                                                                  # хвостик провода
    tip = top + ax * 0.03
    yb = ey - ED / 2 - 0.006                                                                 # перед коробки
    path = smooth([tip, tip + Vector((-0.005, -0.02, 0.0)), (ex - 0.04, yb - 0.004, TOP + EH + 0.01),
                   (ex - 0.045, yb - 0.006, TOP + 0.16), (ex - 0.05, yb - 0.01, TOP + 0.03),
                   (ex - 0.06, yb - 0.03, TOP + 0.004), (0.44, -0.25, TOP + 0.004), (0.47, -0.33, TOP + 0.004),
                   (0.535, -0.345, TOP + 0.004), (0.565, -0.29, TOP + 0.004), (0.535, -0.235, TOP + 0.004),
                   (0.49, -0.265, TOP + 0.009), (0.465, -0.34, TOP + 0.004), (0.455, -0.41, TOP + 0.004),
                   (0.452, YF - 0.004, TOP - 0.002), (0.451, YF - 0.016, TOP - 0.02), (0.45, -0.457, TOP - 0.08),
                   (0.448, -0.458, 0.70), (0.447, -0.46, 0.668)], n=2)
    m.tube(path, 0.0026, "plastic", "cord_black", seg=6)
    end = Vector(path[-1])
    m.rbox(end.x - 0.009, end.x + 0.009, end.y - 0.008, end.y + 0.006, end.z - 0.036, end.z, 0.003, "plastic", "black")
    for dx in (-0.0045, 0.0045):                                                             # штырьки вилки
        m.tube([(end.x + dx, end.y - 0.001, end.z - 0.036), (end.x + dx, end.y - 0.001, end.z - 0.052)], 0.0018,
               "plastic", "silver", seg=5)
    return m


# ---------------------------------------------------------------- белый провод (в рамке стиралки)
def white_cord():
    """Один цельный провод: конец лежит на дне корзинки, витками поднимается, через край корзинки и плетёнки
    сползает на крышку, петлёй ложится поверх ободка и кончается белой вилкой (просьба автора 2026-12-14)."""
    m = M()
    bx, by = BIN
    n, turns, a_end = 26, 3.6, -math.pi / 3                     # последний виток смотрит вперёд-вправо
    a0 = a_end - turns * 2 * math.pi
    pts = [(bx + 0.01, by + 0.01, TOP + 0.014)]
    for k in range(n):
        t = k / (n - 1)
        a = a0 + (a_end - a0) * t
        r = 0.052 + 0.008 * math.sin(k * 1.3)
        pts.append((bx + r * math.cos(a), by + 0.92 * r * math.sin(a), TOP + 0.02 + 0.085 * t + 0.006 * math.sin(a * 1.7)))
    c, sn = math.cos(a_end), math.sin(a_end)
    pts += [(bx + 0.072 * c, by + 0.066 * sn, TOP + 0.124), (bx + 0.088 * c, by + 0.081 * sn, TOP + 0.138),
            (bx + 0.102 * c, by + 0.094 * sn, TOP + 0.112), (0.298, -0.232, TOP + 0.084), (0.303, -0.252, TOP + 0.082),
            (0.31, -0.272, TOP + 0.045), (0.316, -0.288, TOP + 0.006), (0.35, -0.3, TOP + 0.004), (0.382, -0.276, TOP + 0.004),
            (0.37, -0.238, TOP + 0.004), (0.338, -0.252, TOP + 0.004), (0.322, -0.31, TOP + 0.004), (0.3, -0.36, TOP + 0.006),
            (0.27, -0.398, TOP + 0.013), (0.24, -0.418, TOP + 0.008), (0.212, -0.424, TOP + 0.0045)]
    path = smooth(pts, 2)
    m.tube(path, 0.0028, "plastic", "cord_white", seg=6)
    end, prev = Vector(path[-1]), Vector(path[-3])                # белая вилка на конце
    d = (end - prev).normalized()
    q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m.rbox(-0.008, 0.008, -0.006, 0.006, 0.0, 0.028, 0.003, "plastic", "white", xf=T(*end) @ q)
    for dx in (-0.0045, 0.0045):
        m.tube([(dx, 0, 0.028), (dx, 0, 0.045)], 0.0018, "plastic", "silver", seg=5, xf=T(*end) @ q)
    return m


# ---------------------------------------------------------------- ободок с ушками
def headband():
    """Чёрный ободок лежит плашмя, дуга открыта к нам; на дуге два ушка с перьями."""
    m = M()
    R = 0.068
    arc = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a)), 0.004) for a in range(-25, 206, 10)]
    m.tube(arc, 0.0038, "plastic", "black", seg=6)
    for a in (58, 122):
        c = math.radians(a)
        b0 = Vector((R * math.cos(c - 0.2), R * math.sin(c - 0.2), 0.005))
        b1 = Vector((R * math.cos(c + 0.2), R * math.sin(c + 0.2), 0.005))
        ap = Vector(((R + 0.06) * math.cos(c), (R + 0.06) * math.sin(c), 0.022))
        m.face([b0, ap, b1], [(0, 0), (0.5, 1), (1, 0)], "card", "black")
        out = Vector((math.cos(c), math.sin(c), 0))
        side = Vector((-math.sin(c), math.cos(c), 0))
        for k, (sw, up) in enumerate(((0.0, 0.4), (0.7, 0.15), (-0.7, 0.2), (0.3, 0.6), (-0.35, 0.05))):  # пучок перьев
            d = (out + side * sw * 0.5).normalized()
            n = d.cross(Vector((0, 0, 1))).normalized()
            base = (b0 + b1) / 2 + d * 0.012
            p = [base - n * 0.05, base + n * 0.05, base + n * 0.05 + d * 0.1 + Vector((0, 0, up * 0.1)),
                 base - n * 0.05 + d * 0.1 + Vector((0, 0, up * 0.1))]
            m.face(p, [(0, 0.38), (1, 0.38), (1, 1), (0, 1)], "mask", "feather")
    return m


# ---------------------------------------------------------------- пятна на крышке (в рамке стиралки)
def stains():
    m = M()
    z = TOP + 0.0012
    m.face([(X0, YF, z), (X0 + XW, YF, z), (X0 + XW, 0, z), (X0, 0, z)], [(0, 0), (1, 0), (1, 1), (0, 1)], "decal", "stains")
    return m


ITEMS = {
    "bt_wt_tub": tub, "bt_wt_wicker": wicker, "bt_wt_bin": fabric_bin,
    "bt_wt_box_teal": lambda: box("box_teal", 0.055, 0.022, 0.085),
    "bt_wt_box_white": lambda: box("box_white", 0.05, 0.02, 0.075),
    "bt_wt_white_cord": white_cord, "bt_wt_spray": spray, "bt_wt_egg_box": egg_box,
    "bt_wt_straightener": straightener, "bt_wt_headband": headband, "bt_wt_stains": stains,
}

# (узел, модель, x, y, z, поворот Z, наклон X, наклон Y) в рамке стиралки — по фото, слева направо
PLACES = [
    ("Stains", "bt_wt_stains", 0, 0, 0, 0, 0, 0),
    ("Wicker", "bt_wt_wicker", *WICKER, TOP, 0, 0, 0),
    ("Bin", "bt_wt_bin", *BIN, TOP + 0.004, 20, 0, 0),
    ("BoxTeal", "bt_wt_box_teal", BIN[0] + 0.025, BIN[1] + 0.02, TOP + 0.012, 25, -12, 6),
    ("BoxWhite", "bt_wt_box_white", BIN[0] - 0.025, BIN[1] + 0.03, TOP + 0.012, -35, 10, -8),
    ("WhiteCord", "bt_wt_white_cord", 0, 0, 0, 0, 0, 0),
    ("Tub", "bt_wt_tub", *TUB, TOP, 0, 0, 0),
    ("Spray", "bt_wt_spray", 0.385, -0.1, TOP, 75, 0, 0),
    ("EggBox", "bt_wt_egg_box", *EGG, TOP, -3, 0, -3),
    ("Straightener", "bt_wt_straightener", 0, 0, 0, 0, 0, 0),
    ("Headband", "bt_wt_headband", 0.275, -0.398, TOP, -80, 0, 0),
]


def godot_xf(mb):
    mg = B2G @ (rot("Z", FRAME_ROT) @ mb) @ B2G.inverted()
    basis = [[mg[i][j] for j in range(3)] for i in range(3)]
    origin = [FRAME[0] + mg[0][3], FRAME[1] + mg[1][3], FRAME[2] + mg[2][3]]
    return basis, origin


def build():
    sc = bpy.data.scenes.get("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    col = bpy.data.collections.get("BathroomWasherTop")
    if not col:
        col = bpy.data.collections.new("BathroomWasherTop")
        sc.collection.children.link(col)
    for o in list(col.objects):
        me = o.data
        bpy.data.objects.remove(o)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    report, meshes = [], {}
    show = Vector((-1.5, -8.0, 0))
    for fname, fn in ITEMS.items():
        vis = camel(fname) + "_nocol"
        o = bpy.data.objects.get(vis)
        if o:
            bpy.data.objects.remove(o)
        me = fn().finish(vis, 40)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        export(ob, sc, fname)
        meshes[fname] = ob
        report.append(f"{fname}: {tris(me)}")
    places = []
    for node, model, x, y, z, rz, rx, ry in PLACES:
        mb = T(x, y, z) @ tilt(rz, rx, ry)
        meshes[model].matrix_world = T(*show) @ mb
        basis, origin = godot_xf(mb)
        places.append({"name": node, "model": model, "basis": basis, "origin": origin})
    json.dump(places, open(os.path.join(ROOT, "blender", "bt_washer_top_places.json"), "w", encoding="utf-8"), indent=1)
    total = sum(tris(o.data) for o in col.objects if o.type == "MESH")
    return report + [f"всего {total}"]


if __name__ == "__main__":
    build()
