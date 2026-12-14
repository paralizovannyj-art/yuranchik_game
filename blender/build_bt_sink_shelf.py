"""Полочка над раковиной и всё, что на ней, — заново по фото автора 2026-12-14 (полочка крупно)
и docs/references/bathroom/01_sink_mirror.webp (полочка целиком под зеркалом).

Как устроена настоящая полочка (по фото):
  * две тонкие хромовые стойки Ø12 мм в 4 см от стены, между ними 30 см; сверху — острый «пулевидный» наконечник
    с бусиной, снизу — шарик;
  * каждая стойка держится на двух настенных розетках-полушариях Ø44 мм (верхняя на 6 см выше верхнего стекла,
    нижняя на 2,5 см выше нижнего) — от розетки к стойке короткий штырь, на стойке муфта;
  * два яруса матового (пескоструйного) стекла: сзади прямой край у стены, спереди дуга, вынос середины 13,5 см;
    под передним краем каждого стекла — хромовая дуга-кант от стойки к стойке, у стоек муфты и лапки;
  * над верхним стеклом — тонкий поручень-бортик по дуге (на 3,5 см выше стекла); под нижним кантом у стоек —
    маленькие висюльки-капельки.
  Ярусы на тех же высотах, что раньше (0,91 и 1,09 — сходится с фото: под нижним ярусом раковина, верхние вещи
  заходят на низ зеркала).
Вещи (каждая отдельной моделью bt_ss_*, начало — в центре дна, перед смотрит в -Y):
  верх: две чёрные складные силиконовые бутылки с серыми крышками (правая с петлёй), чёрный мужской гель на
        серебристой крышке, белый крем на чёрной крышке, жестяная баночка, стеклянная баночка с медной крышкой,
        чёрная бритва лежит у левой стойки, бирюзовый тюбик лежит на краю;
  низ: белая подставка с двумя стаканчиками и гнездом посередине; в левом стакане — тёмно-синяя и красная щётки,
       белая зубочистка-флоссер, флакончик геля с розовой крышкой; в правом — деревянная щётка и маленький тюбик;
       в гнезде — зелёная щётка и зелёный скребок для языка с жёлтой петлёй (петля торчит у края верхнего стекла);
       у правой стойки стоит большой тюбик Colgate, слева лежит Lacalut (свешивается за край), спереди — чёрная
       палочка.

Материалы и сборщик меша — из build_bt_corner_shelf.py (класс M, экспорт); текстуры — build_bt_sink_shelf_tex.py
(запустить первым), регионы — blender/bt_sink_shelf_atlas.json.

Оси Blender: X = X Godot, -Y = +Z Godot, Z — вверх. Рамка — стена с раковиной на уровне пола, по центру полочки.
Узел полочки в Godot: Bathroom/Decor/SinkShelf (-9.20, 8.40, -0.71), без поворота. После сборки пишется
blender/bt_sink_shelf_places.json — по нему вещи ставятся в Bathroom/Smalls/SinkShelf.

Запуск в живом Blender через Blender MCP:
    g = {"__name__": "bt_ss"}; exec(open(r"<проект>/blender/build_bt_sink_shelf.py", encoding="utf-8").read(), g)
    g["build"]()
"""
import json
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
cs = {"__name__": "bt_cs_lib"}
exec(open(os.path.join(ROOT, "blender", "build_bt_corner_shelf.py"), encoding="utf-8").read(), cs)
cs["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bt_sink_shelf_atlas.json"), encoding="utf-8"))
cs["REG"] = cs["ATLAS"]["items"]["regions"]
cs["MATS"] = {
    # ключ: (имя, текстура, металл, шероховатость, режим прозрачности, двусторонний, цвет)
    "chrome": ("BtSsChrome", "bt_ss_chrome.png", 0.0, 0.35, None, False, None),
    "glass": ("BtSsGlass", "bt_ss_glass.png", 0.0, 0.5, "BLEND", False, None),
    "glass_edge": ("BtSsGlassEdge", None, 0.0, 0.3, "BLEND", False, (0.62, 0.78, 0.68, 0.8)),
    "plastic": ("BtSsPlastic", "bt_ss_items.png", 0.0, 0.45, None, False, None),
    "paint": ("BtSsPaint", "bt_ss_items.png", 0.15, 0.35, None, False, None),
    "matte": ("BtSsMatte", "bt_ss_items.png", 0.0, 0.9, None, False, None),
    "green": ("BtSsGreen", None, 0.0, 0.25, "BLEND", False, (0.22, 0.52, 0.36, 0.72)),
}
M, T, rot, tris, tube_standing, export, camel = (cs[k] for k in ("M", "T", "rot", "tris", "tube_standing", "export", "camel"))
MODELS = cs["MODELS"]
FRAME = (-9.20, 8.40, -0.71)

# ---------------------------------------------------------------- размеры полочки
XP, YP = 0.152, -0.04                         # оси стоек: ±x, вынос от стены
PR = 0.006                                    # радиус стойки
Z = (0.91, 1.09)                              # верх стекла ярусов
GT, RR = 0.006, 0.004                         # толщина стекла, радиус канта
XG, YS, YC = 0.142, 0.05, 0.135               # полуширина стекла, вынос переда у стоек и в середине
ZR = (0.935, 1.15)                            # розетки: нижние, верхние
Z_RAIL = Z[1] + 0.035                         # поручень над верхним стеклом


def yfront(x):
    t = min(1.0, abs(x) / XG)
    return -(YS + (YC - YS) * (1.0 - t * t) ** 0.55)


def front_pts(n=24, off=0.0):
    """Точки переднего края слева направо; off > 0 — наружу (вперёд), < 0 — внутрь."""
    out = []
    for k in range(n + 1):
        x = -XG * math.cos(math.pi * k / n)                         # гуще у краёв
        out.append((x, yfront(x) - off))
    return out


def tilt(rz, rx=0.0, ry=0.0):
    """Сначала поворот вокруг своей оси, потом наклон в рамке полки: rx > 0 — верх вперёд (-Y), ry > 0 — верх вправо (+X)."""
    return rot("X", rx) @ rot("Y", ry) @ rot("Z", rz)


# ---------------------------------------------------------------- стойка
def rosette(m, x, z):
    """Розетка-полушарие на стене и штырь к стойке (локальная z — от стены вперёд, к -Y)."""
    prof = [(0.0, 0.0, None, 0.0), (0.0215, 0.0, None, 0.05), (0.0222, 0.0025, None, 0.1), (0.0212, 0.0068, None, 0.2),
            (0.0185, 0.0108, None, 0.3), (0.0145, 0.0142, None, 0.4), (0.0095, 0.0166, None, 0.5),
            (0.0058, 0.0176, None, 0.55), (0.0048, 0.0186, None, 0.6), (0.0045, -YP - 0.004, None, 1.0)]
    m.lathe(prof, 16, "chrome", xf=T(x, 0, z) @ rot("X", 90))
    m.lathe([(PR + 0.0002, z - 0.007, None, 0), (0.0082, z - 0.006, None, 0.1), (0.0086, z - 0.003, None, 0.3),
             (0.0086, z + 0.003, None, 0.7), (0.0082, z + 0.006, None, 0.9), (PR + 0.0002, z + 0.007, None, 1)],
            12, "chrome", xf=T(x, YP, 0))                             # муфта на стойке


def shelf():
    frame, glass = M(), M()
    for sx in (-1, 1):
        x = sx * XP
        # стойка: шарик снизу, трубка, бусина и острый наконечник сверху
        prof = [(0.0, 0.873, None, 0.0), (0.0045, 0.8745, None, 0.0), (0.0075, 0.878, None, 0.01), (0.0088, 0.884, None, 0.02),
                (0.0078, 0.890, None, 0.03), (0.0052, 0.8935, None, 0.04), (PR, 0.897, None, 0.05),
                (PR, 1.160, None, 0.9), (0.0082, 1.1625, None, 0.91), (0.0088, 1.166, None, 0.92), (0.0078, 1.1695, None, 0.93),
                (0.0058, 1.171, None, 0.94), (0.0066, 1.176, None, 0.95), (0.0062, 1.184, None, 0.97),
                (0.0042, 1.191, None, 0.985), (0.0018, 1.196, None, 0.995), (0.0, 1.198, None, 1.0)]
        frame.lathe(prof, 12, "chrome", xf=T(x, YP, 0))
        for zr in ZR:
            rosette(frame, x, zr)
        for z in Z:                                                   # муфта яруса, винт сбоку, лапка под стеклом
            zc = z - GT - RR
            frame.lathe([(PR + 0.0002, zc - 0.010, None, 0), (0.0080, zc - 0.010, None, 0), (0.0086, zc - 0.008, None, 0.1),
                         (0.0086, zc + 0.007, None, 0.9), (0.0080, zc + 0.009, None, 1), (PR + 0.0002, zc + 0.009, None, 1)],
                        12, "chrome", xf=T(x, YP, 0))
            frame.tube([(x + sx * 0.0084, YP, zc), (x + sx * 0.0124, YP, zc)], 0.0026, "chrome", seg=8)
            frame.rbox(-0.03, -0.006, -0.006, 0.006, -0.0032, -0.0002, 0.0012, "chrome",
                       xf=T(x, YP, z - GT) @ rot("Z", 0 if sx > 0 else 180) @ rot("Z", 20 if sx > 0 else -20))
    # канты под передним краем стекла: от стойки к стойке
    for z in Z:
        zc = z - GT - RR
        pts = [(-XP, YP, zc)] + [(x, y, zc) for x, y in front_pts(26, -0.004)[1:-1]] + [(XP, YP, zc)]
        frame.tube(pts, RR, "chrome", seg=8, caps=False)
    # висюльки-капельки под нижним кантом у стоек
    for sx in (-1, 1):
        x = sx * 0.118
        y = yfront(x) + 0.004
        zc = Z[0] - GT - RR
        frame.lathe([(0.0, zc - 0.024, None, 0), (0.0022, zc - 0.0225, None, 0.2), (0.0036, zc - 0.019, None, 0.4),
                     (0.0030, zc - 0.014, None, 0.6), (0.0016, zc - 0.009, None, 0.8), (0.0016, zc - 0.002, None, 1)],
                    8, "chrome", xf=T(x, y, 0))
    # поручень над верхним стеклом
    pts = [(-XP, YP, Z_RAIL)] + [(x, y, Z_RAIL) for x, y in front_pts(26, 0.001)[1:-1]] + [(XP, YP, Z_RAIL)]
    frame.tube(pts, 0.0034, "chrome", seg=8, caps=False)
    for sx in (-1, 1):
        frame.lathe([(PR + 0.0002, Z_RAIL - 0.006, None, 0), (0.0078, Z_RAIL - 0.005, None, 0.2),
                     (0.0078, Z_RAIL + 0.005, None, 0.8), (PR + 0.0002, Z_RAIL + 0.006, None, 1)], 12, "chrome",
                    xf=T(sx * XP, YP, 0))
    # стёкла: сзади прямой край у стены, спереди дуга
    outline = [(-XG, -0.006)] + front_pts(24) + [(XG, -0.006)]
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))
    if area < 0:
        outline = outline[::-1]                                       # против часовой сверху
    span = 2 * XG
    guv = lambda x, y: (0.5 + x / span, 1.0 + y / span)
    for z in Z:
        top = [(x, y, z) for x, y in outline]
        bot = [(x, y, z - GT) for x, y in outline]
        glass.face(top, [guv(x, y) for x, y in outline], "glass")
        glass.face(bot[::-1], [guv(x, y) for x, y in outline[::-1]], "glass")
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            glass.face([bot[i], bot[j], top[j], top[i]], [(0, 0), (1, 0), (1, 1), (0, 1)], "glass_edge")
    return frame, glass


# ---------------------------------------------------------------- верхний ярус
def fold_bottle(r, h, steps, loop):
    """Складная силиконовая бутылка: «гармошка» колец, к верху чуть уже; серая крышка (у правой — петля)."""
    m = M()
    prof = [(0.0, 0.0015, "rubber", 0.0), (r * 0.9, 0.0, "rubber", 0.0), (r, 0.004, "rubber", 0.02)]
    hb = h - 0.034
    for k in range(steps):
        z0, z1 = hb * k / steps, hb * (k + 1) / steps
        rk = r * (1.0 - 0.035 * k)
        prof += [(rk, z0 + 0.006, "rubber", (z0 + 0.006) / hb), (rk * 0.995, z1 - 0.007, "rubber", (z1 - 0.007) / hb),
                 (rk * 0.95, z1 - 0.003, "rubber", (z1 - 0.003) / hb), (rk * 0.93, z1, "rubber", z1 / hb)]
    rn = r * (1.0 - 0.035 * steps) * 0.86
    prof += [(rn, hb + 0.002, "rubber", 1.0), (0.0, hb + 0.002, "rubber", 1.0)]
    m.lathe(prof, 20, "matte")
    rc = r * 0.98 if loop else r * 0.9
    z0 = hb - 0.002
    m.lathe([(rc * 0.97, z0, "cap_grey_side", 0), (rc, z0 + 0.003, "cap_grey_side", 0.1), (rc, h - 0.006, "cap_grey_side", 0.85),
             (rc * 0.94, h - 0.0015, "cap_grey_side", 1.0), (rc * 0.78, h, "cap_grey_top", 0),
             (rc * 0.3, h + 0.0005, "cap_grey_top", 0), (0.0, h + 0.0005, "cap_grey_top", 0)], 20, "plastic")
    if loop:                                                          # петля-ручка спереди крышки
        m.tube([(-0.009, -rc + 0.002, h - 0.004), (-0.009, -rc - 0.006, h - 0.006), (-0.008, -rc - 0.009, h - 0.018),
                (0.0, -rc - 0.010, h - 0.024), (0.008, -rc - 0.009, h - 0.018), (0.009, -rc - 0.006, h - 0.006),
                (0.009, -rc + 0.002, h - 0.004)], 0.0024, "plastic", "grey", seg=6)
    return m


def tin():
    m = M()
    r, h = 0.026, 0.04
    m.lathe([(0.0, 0.001, "silver", 0), (r * 0.96, 0.0, "silver", 0), (r, 0.002, "tin_side", 0), (r, h - 0.011, "tin_side", 0.7),
             (r * 0.985, h - 0.010, "silver", 0), (r * 0.985, h - 0.0095, "silver", 0)], 20, "paint")
    m.lathe([(r * 1.012, h - 0.0115, "silver", 0), (r * 1.022, h - 0.0105, "silver", 0), (r * 1.022, h - 0.0015, "silver", 0),
             (r * 1.0, h, "tin_top", 0), (r * 0.9, h, "tin_top", 0), (0.0, h - 0.0004, "tin_top", 0)], 20, "paint")
    return m


def jar_copper():
    m = M()
    r, h = 0.022, 0.044
    m.lathe([(0.0, 0.0015, "jar_side", 0), (r * 0.9, 0.0, "jar_side", 0), (r, 0.004, "jar_side", 0.05),
             (r * 1.01, h * 0.6, "jar_side", 0.6), (r, h - 0.012, "jar_side", 0.85), (r * 0.9, h - 0.008, "jar_side", 0.95),
             (r * 0.88, h - 0.006, "jar_side", 1.0)], 20, "plastic")
    m.lathe([(r * 0.98, h - 0.0115, "lid_side", 0), (r * 1.03, h - 0.011, "lid_side", 0.1), (r * 1.03, h - 0.001, "lid_side", 0.9),
             (r * 1.0, h, "lid_top", 0), (r * 0.6, h + 0.0004, "lid_top", 0), (0.0, h + 0.0004, "lid_top", 0)], 20, "paint")
    return m


def razor():
    """Бритва лежит: ручка вдоль X (головка у -X), чуть изогнута; головка — брусок с серой полосой."""
    m = M()
    L = 0.118
    path = [(-L / 2 + 0.026 + (L - 0.026) * k / 8, 0.0, 0.0065 + 0.0035 * math.sin(math.pi * k / 8)) for k in range(9)]
    m.tube(path, 0.0055, "plastic", "razor", seg=8)
    x0 = -L / 2 + 0.026
    m.tube([(x0, 0, 0.0065), (x0 - 0.012, 0, 0.007)], 0.0028, "plastic", "silver", seg=6)               # шейка
    m.rbox(x0 - 0.024, x0 - 0.012, -0.021, 0.021, 0.0, 0.009, 0.002, "plastic", "black",
           xf=Matrix.Identity(4))                                                                       # головка
    m.rbox(x0 - 0.0236, x0 - 0.0196, -0.019, 0.019, 0.0085, 0.0095, 0.0004, "plastic", "blue_light")   # смазывающая полоса
    m.rbox(x0 - 0.0192, x0 - 0.0128, -0.019, 0.019, 0.0085, 0.0092, 0.0003, "plastic", "silver")       # лезвия
    return m


def tube_lying(label, L, w, th, cap_r, cap_len, cap_reg, droop=0.0):
    """Тюбик лежит вдоль +X: крышка у -X, шов у +X. droop — насколько конец со швом свешивается вниз (за край)."""
    m = M()
    xf = T(-L / 2, 0, th * 0.5) @ rot("Y", 90)
    m.lathe([(0.0, 0.0, cap_reg, 0), (cap_r * 0.94, 0.0, cap_reg, 0), (cap_r, 0.0015, cap_reg, 0),
             (cap_r, cap_len - 0.001, cap_reg, 0), (cap_r * 0.8, cap_len, cap_reg, 0)], 12, "plastic", xf=xf)
    zs = [cap_len, cap_len + 0.005, cap_len + (L - cap_len) * 0.3, cap_len + (L - cap_len) * 0.6,
          cap_len + (L - cap_len) * 0.86, L]
    rx = [cap_r * 0.75, th * 0.5, th * 0.5, th * 0.43, th * 0.26, 0.0012]
    ry = [cap_r * 0.75, w * 0.36, w * 0.43, w * 0.47, w * 0.5, w * 0.5]
    rings = []
    for k, (zz, ax, ay) in enumerate(zip(zs, rx, ry)):
        s = (zz - cap_len) / (L - cap_len)
        rings.append((zz, ax, ay, label, s, droop * max(0.0, s - 0.55) ** 2 * 4))
    m.loft(rings, 14, "plastic", xf=xf, a0=0.0)
    m.rbox(L / 2 - 0.004, L / 2 + 0.009, -w * 0.51, w * 0.51, -0.0016, 0.0016, 0.0007, "plastic", "crimp",
           xf=T(0, 0, th * 0.5 - droop * 0.81))                       # шов с рифлением
    return m


def loop_head(m, at, ang):
    """Жёлтая петля скребка: скруглённый прямоугольник, загнут вперёд на ang° от ручки (как у настоящих)."""
    xf = T(*at) @ rot("X", ang)
    pts = []
    for k in range(25):
        a = 2 * math.pi * k / 24
        c, s = math.cos(a), math.sin(a)
        x = 0.026 * math.copysign(abs(c) ** 0.6, c)
        z = 0.022 * math.copysign(abs(s) ** 0.6, s)
        pts.append(xf @ Vector((x, 0.0, 0.021 + z)))
    m.tube(pts, 0.0022, "plastic", "yellow", seg=6, caps=False)


# ---------------------------------------------------------------- нижний ярус
def holder_base():
    """Белая подставка: две круглые лапы под стаканы, посередине выступ с гнездом для щёток."""
    m = M()
    circles = [(-0.062, 0.0, 0.041), (0.062, 0.0, 0.041), (0.0, -0.018, 0.031), (0.0, 0.012, 0.03)]
    n = 72
    out = []
    for j in range(n):
        a = 2 * math.pi * j / n
        d = Vector((math.cos(a), math.sin(a)))
        best = 0.0
        for cx, cy, r in circles:
            c = Vector((cx, cy))
            b = d.dot(c)
            disc = b * b - (c.length_squared - r * r)
            if disc >= 0:
                best = max(best, b + math.sqrt(disc))
        out.append((best * d.x, best * d.y))
    sm = [((out[j - 1][0] + 2 * out[j][0] + out[(j + 1) % n][0]) / 4, (out[j - 1][1] + 2 * out[j][1] + out[(j + 1) % n][1]) / 4)
          for j in range(n)]
    H = 0.021
    rings = [(0.0, 0.97), (0.0018, 1.0), (H - 0.006, 1.0), (H - 0.002, 0.975), (H, 0.94)]
    for (z0, s0), (z1, s1) in zip(rings, rings[1:]):
        for j in range(n):
            a, b = sm[j], sm[(j + 1) % n]
            q = [(a[0] * s0, a[1] * s0, z0), (b[0] * s0, b[1] * s0, z0), (b[0] * s1, b[1] * s1, z1), (a[0] * s1, a[1] * s1, z1)]
            m.face(q, [(j / n, z0 / H), ((j + 1) / n, z0 / H), ((j + 1) / n, z1 / H), (j / n, z1 / H)], "plastic", "base_side")
    s = rings[-1][1]
    W = 0.21
    m.face([(x * s, y * s, H) for x, y in sm], [(0.5 + x * s / W, 0.5 + y * s / 0.1) for x, y in sm], "plastic", "base_top")
    m.face([(x * 0.97, y * 0.97, 0.0) for x, y in sm[::-1]], [(0.5, 0.5)] * n, "plastic", "white_dirty")
    # гнездо: белый бортик с отверстием (спереди посередине)
    gx, gy = 0.0, -0.03
    m.lathe([(0.0105, H, "white", 0), (0.0108, H + 0.008, "white", 0), (0.0098, H + 0.0105, "white", 0),
             (0.0062, H + 0.0108, "white", 0), (0.0055, H + 0.008, "black", 0), (0.0, H + 0.008, "black", 0)], 14,
            "plastic", xf=T(gx, gy, 0))
    return m


def cup():
    m = M()
    h, r0, r1, wl = 0.076, 0.026, 0.034, 0.0028
    m.lathe([(0.0, 0.0, "white_dirty", 0), (r0 * 0.92, 0.0, "white_dirty", 0), (r0, 0.003, "cup_out", 0.0),
             (r1, h - 0.002, "cup_out", 1.0), (r1 - 0.0006, h, "white", 0), (r1 - wl + 0.0004, h, "white", 0),
             (r1 - wl, h - 0.002, "cup_in", 0.0), (r0 - wl, 0.006, "cup_in", 1.0), (0.0, 0.006, "cup_in", 1.0)], 20, "plastic")
    return m


def toothbrush(handle, bristle="bristle", L=0.168, mat="plastic", grip=None):
    """Щётка ручкой вниз, головка вверху, щетина спереди (-Y). Ручка овальная, шейка тоньше."""
    m = M()
    rings = [(0.0, 0.0050, 0.0036, handle, 0.0, 0), (0.004, 0.0058, 0.0042, handle, 0.03, 0),
             (L * 0.35, 0.0066, 0.0046, grip or handle, 0.35, 0), (L * 0.6, 0.0056, 0.0040, handle, 0.6, 0),
             (L * 0.76, 0.0034, 0.0030, handle, 0.76, 0), (L * 0.82, 0.0042, 0.0027, handle, 0.82, 0),
             (L - 0.003, 0.0052, 0.0028, handle, 0.98, 0), (L, 0.0035, 0.0020, handle, 1.0, 0)]
    m.loft(rings, 8, mat, a0=0.0)
    m.lathe([(0.0, -0.0006, handle, 0), (0.0048, -0.0004, handle, 0), (0.0, 0.0, handle, 0)], 8, mat, sy=0.72)
    m.rbox(-0.0045, 0.0045, -0.0128, -0.0024, L * 0.84, L - 0.004, 0.0012, "matte", bristle)
    return m


def scraper():
    """Скребок для языка: зелёная прозрачная ручка, на конце жёлтая петля."""
    m = M()
    L = 0.12
    m.loft([(0.0, 0.0045, 0.0028, None, 0, 0), (0.004, 0.005, 0.003, None, 0.05, 0), (L * 0.7, 0.0045, 0.0026, None, 0.7, 0),
            (L, 0.0026, 0.002, None, 1.0, 0)], 8, "green", a0=0.0)
    loop_head(m, (0.0, 0.0, L - 0.002), 35.0)
    return m


def floss_pick():
    """Белая зубочистка-флоссер: плоская ручка и вилка с ниткой."""
    m = M()
    m.rbox(-0.0035, 0.0035, -0.0015, 0.0015, 0.0, 0.085, 0.0008, "plastic", "white")
    for sx in (-1, 1):
        m.tube([(sx * 0.002, 0, 0.083), (sx * 0.008, 0, 0.096), (sx * 0.008, 0, 0.106)], 0.0014, "plastic", "white", seg=5)
    m.tube([(-0.008, 0, 0.105), (0.008, 0, 0.105)], 0.0004, "plastic", "white", seg=3, caps=False)
    return m


def gel_bottle():
    m = M()
    r, h = 0.0095, 0.058
    m.lathe([(0.0, 0.0, "white", 0), (r * 0.9, 0.0, "white", 0), (r, 0.003, "gel", 0.0), (r, h * 0.8, "gel", 0.9),
             (r * 0.8, h * 0.9, "gel", 1.0), (0.0045, h, "white", 0), (0.0, h, "white", 0)], 12, "plastic")
    m.lathe([(0.0062, h - 0.003, "pink", 0), (0.0068, h, "pink", 0), (0.0068, h + 0.013, "pink", 0), (0.006, h + 0.0145, "pink", 0),
             (0.0, h + 0.015, "pink", 0)], 12, "plastic")
    return m


def stick_black():
    m = M()
    L = 0.112
    m.tube([(-L / 2 + L * k / 6, 0.0, 0.0035) for k in range(7)], 0.0035, "plastic", "black", seg=8)
    return m


# ---------------------------------------------------------------- список вещей и места
ITEMS = {
    "bt_ss_bottle_fold_l": lambda: fold_bottle(0.0235, 0.185, 5, False),
    "bt_ss_bottle_fold_r": lambda: fold_bottle(0.031, 0.178, 5, True),
    "bt_ss_tube_black": lambda: tube_standing("tube_black", 0.046, 0.165, 0.0135, 0.018, "silver", 0.8, 21),
    "bt_ss_tube_white": lambda: tube_standing("tube_white", 0.05, 0.15, 0.0125, 0.02, "black", 1.0, 22),
    "bt_ss_tin": tin,
    "bt_ss_jar": jar_copper,
    "bt_ss_razor": razor,
    "bt_ss_tube_teal": lambda: tube_lying("tube_teal", 0.092, 0.03, 0.012, 0.0065, 0.014, "white"),
    "bt_ss_holder": holder_base,
    "bt_ss_cup": cup,
    "bt_ss_brush_navy": lambda: toothbrush("navy", "bristle_dark", grip="black"),
    "bt_ss_brush_red": lambda: toothbrush("red", grip="white"),
    "bt_ss_brush_green": lambda: toothbrush(None, "bristle", mat="green"),
    "bt_ss_brush_wood": lambda: toothbrush("wood", L=0.172, mat="matte"),
    "bt_ss_scraper": scraper,
    "bt_ss_floss": floss_pick,
    "bt_ss_gel": gel_bottle,
    "bt_ss_tube_mini": lambda: tube_standing("tube_mini", 0.028, 0.088, 0.008, 0.012, "red", 1.0, 23),
    "bt_ss_colgate": lambda: tube_standing("colgate", 0.056, 0.152, 0.015, 0.016, "red", 1.0, 24),
    "bt_ss_lacalut": lambda: tube_lying("lacalut", 0.165, 0.05, 0.022, 0.012, 0.016, "red", droop=0.006),
    "bt_ss_stick": stick_black,
}

ZB = Z[0] + 0.021                                 # верх подставки
HX, HY = 0.0, -0.06                               # подставка
CUP_L, CUP_R = (HX - 0.062, HY), (HX + 0.062, HY)
SLOT = (HX, HY - 0.03)

# (узел, модель, x, y, z, поворот Z, наклон X, наклон Y) в рамке полочки. Всё — по фото (слева направо).
PLACES = [
    # верхний ярус: у стены — бутылки и баночки, спереди лежат бритва, тюбик
    ("BottleFoldL", "bt_ss_bottle_fold_l", -0.106, -0.047, Z[1], 20.0, 0, 0),
    ("TubeBlack", "bt_ss_tube_black", -0.064, -0.046, Z[1], -8.0, 0, 0),
    ("TubeWhite", "bt_ss_tube_white", -0.022, -0.068, Z[1], 4.0, 0, 0),
    ("Tin", "bt_ss_tin", 0.016, -0.048, Z[1], 30.0, 0, 0),
    ("Jar", "bt_ss_jar", 0.057, -0.05, Z[1], 0.0, 0, 0),
    ("BottleFoldR", "bt_ss_bottle_fold_r", 0.106, -0.056, Z[1], -12.0, 0, 0),
    ("Razor", "bt_ss_razor", -0.086, -0.083, Z[1], -24.0, 0, 0),
    ("TubeTeal", "bt_ss_tube_teal", -0.05, -0.116, Z[1], -28.0, 0, 0),
    # нижний ярус: подставка, стаканы, щётки
    ("Holder", "bt_ss_holder", HX, HY, Z[0], 0.0, 0, 0),
    ("CupLeft", "bt_ss_cup", *CUP_L, ZB, 0.0, 0, 0),
    ("CupRight", "bt_ss_cup", *CUP_R, ZB, 140.0, 0, 0),
    ("BrushNavy", "bt_ss_brush_navy", CUP_L[0] + 0.014, CUP_L[1] + 0.004, ZB + 0.006, 10.0, 6, -32),
    ("BrushRed", "bt_ss_brush_red", CUP_L[0] + 0.004, CUP_L[1] + 0.012, ZB + 0.006, -15.0, 18, -26),
    ("Floss", "bt_ss_floss", CUP_L[0] - 0.006, CUP_L[1] - 0.006, ZB + 0.006, 5.0, -6, 8),
    ("Gel", "bt_ss_gel", CUP_L[0] - 0.012, CUP_L[1] + 0.004, ZB + 0.006, 0.0, 4, 16),
    ("BrushWood", "bt_ss_brush_wood", CUP_R[0] - 0.014, CUP_R[1] + 0.004, ZB + 0.006, -20.0, 8, 33),
    ("TubeMini", "bt_ss_tube_mini", CUP_R[0] + 0.002, CUP_R[1] - 0.004, ZB + 0.006, 15.0, -4, 6),
    ("BrushGreen", "bt_ss_brush_green", SLOT[0] - 0.002, SLOT[1], ZB + 0.002, -10.0, -10, 28),
    ("Scraper", "bt_ss_scraper", SLOT[0] + 0.002, SLOT[1], ZB + 0.002, 0.0, 30, -6),
    # спереди и у стойки
    ("Colgate", "bt_ss_colgate", 0.118, -0.074, Z[0], -65.0, 0, 6),
    ("Lacalut", "bt_ss_lacalut", -0.062, -0.116, Z[0], -25.0, 0, 0),
    ("Stick", "bt_ss_stick", 0.04, -0.116, Z[0], 4.0, 0, 0),
]

B2G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def godot_xf(mb):
    mg = B2G @ mb @ B2G.inverted()
    basis = [[mg[i][j] for j in range(3)] for i in range(3)]
    origin = [FRAME[0] + mg[0][3], FRAME[1] + mg[1][3], FRAME[2] + mg[2][3]]
    return basis, origin


def build():
    sc = bpy.data.scenes.get("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    col = bpy.data.collections.get("BathroomSinkShelf")
    if not col:
        col = bpy.data.collections.new("BathroomSinkShelf")
        sc.collection.children.link(col)
    old = ["BtSinkShelf_nocol"]                                       # старая полочка из build_bathroom_decor.py
    for name in [o.name for o in col.objects] + old:
        o = bpy.data.objects.get(name)
        if o:
            me = o.data
            bpy.data.objects.remove(o)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)
    report = []
    show = Vector((-1.5, -3.0, 0))                                    # где показать собранную полочку в Blender
    fr, gl = shelf()
    me_f, me_g = fr.finish("BtSinkShelf_nocol", 35), gl.finish("BtSinkShelfGlass_nocol", 20)
    ob_f = bpy.data.objects.new("BtSinkShelf_nocol", me_f)
    ob_g = bpy.data.objects.new("BtSinkShelfGlass_nocol", me_g)
    for o in (ob_f, ob_g):
        col.objects.link(o)
    for o in sc.objects:
        o.select_set(o in (ob_f, ob_g))
    bpy.context.view_layer.objects.active = ob_f
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "bt_sink_shelf.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    ob_f.location = ob_g.location = show
    report.append(f"bt_sink_shelf: {tris(me_f)} + стекло {tris(me_g)}")
    meshes = {}
    for fname, fn in ITEMS.items():
        vis = camel(fname) + "_nocol"
        me = fn().finish(vis, 40)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        export(ob, sc, fname)
        meshes[fname] = ob
        report.append(f"{fname}: {tris(me)}")
    places = []
    used = set()
    for node, model, x, y, z, rz, rx, ry in PLACES:
        ob = meshes[model]
        if model in used:
            ob = ob.copy()
            col.objects.link(ob)
        used.add(model)
        mb = T(x, y, z) @ tilt(rz, rx, ry)
        ob.matrix_world = T(*show) @ mb
        basis, origin = godot_xf(mb)
        places.append({"name": node, "model": model, "basis": basis, "origin": origin})
    json.dump(places, open(os.path.join(ROOT, "blender", "bt_sink_shelf_places.json"), "w", encoding="utf-8"), indent=1)
    print("\n".join(report))
    total = sum(tris(o.data) for o in col.objects if o.type == "MESH")
    print("всего треугольников:", total)
    return report + [f"всего {total}"]


if __name__ == "__main__":
    build()
