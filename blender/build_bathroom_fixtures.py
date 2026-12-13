"""Дверь и сантехника ванной квартиры 47 — по фото автора docs/references/bathroom/01, 02, 04:
  bt_door_frame — деревянная коробка проёма 0,80 × 2,05: обшивка по толщине стены (0,25 м), наличники
                  с обеих сторон, тёмно-коричневый порог;
  bt_door       — белое полотно 0,745 × 2,02 × 0,04: филёнки (верхняя с аркой) нарисованы, круглая
                  коричневая ручка с двух сторон. Начало — низ у петель, полотно идёт по +X;
  bt_bath       — стальная ванна 1,5 × 0,7: широкий борт, чаша со спинкой у ног, слив и перелив у изголовья,
                  под бортом видно «брюхо» и ножки. Начало — угол у стены у ног (x = 0), ванна по +X,
                  перед — к -Y; изголовье (слив) на x = 1,5;
  bt_sink       — подвесная раковина 0,50 × 0,42, верх 0,82 м; слив нарисован в чаше; сифон. Начало — у стены
                  под серединой раковины, на полу;
  bt_mixer      — советский смеситель на стене: корпус, эксцентрики, два вентиля-«барашка», длинный
                  поворотный нос над раковиной, переключатель на душ. Начало — у стены в центре корпуса;
  bt_shower     — шланг от смесителя, провисает в ванну и поднимается к держателю, лейка на держателе.
                  Начало — то же, что у смесителя.

Атлас locations/apartment/textures/bt_fixtures.png (прямоугольники — blender/bathroom_fixtures_atlas.json,
делает build_bathroom_textures.py → make_fixtures). Помощники (Model) — из build_kitchen_details.py.

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх. Куда ставить узлы — PLACES ниже.

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_bathroom_fixtures.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
lib = {"__name__": "kitchen_details_lib"}
exec(open(os.path.join(ROOT, "blender", "build_kitchen_details.py"), encoding="utf-8").read(), lib)
lib["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bathroom_fixtures_atlas.json"), encoding="utf-8"))
lib["SIZE"] = 512.0
Model, tris, remove = lib["Model"], lib["tris"], lib["remove"]
MODELS = lib["MODELS"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "bt_fixtures.png")

# узел в Godot: (путь в Bathroom, позиция x, y, z, поворот по Y в градусах)
MIXER_AT = (-9.56, 9.37, -0.71)               # над краем ванны, корпус ≈ 15 см над раковиной, излив до её середины (фото 01)
PLACES = {
    "bt_door_frame": ("Doors/DoorFrame", (-8.45, 8.40, 0.47), -90),
    "bt_door": ("Doors/Door", (-8.47, 8.42, 0.8425), 20),        # 90 — закрыта, 75 — прикрыта (щель), 20 — открыта наружу на 70° (фото 04)
    "bt_bath": ("Fixtures/Bath", (-10.15, 8.40, 0.79), 90),
    "bt_sink": ("Fixtures/Sink", (-9.20, 8.40, -0.71), 0),       # край раковины над корзиной для белья (фото 01)
    "bt_mixer": ("Fixtures/Mixer", MIXER_AT, 0),
    "bt_shower": ("Fixtures/Shower", MIXER_AT, 0),
}


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def rrect(x0, x1, y0, y1, r, n=4):
    """Скруглённый прямоугольник против часовой (вид сверху), 4·(n+1) точек."""
    pts = []
    for (cx, cy), a0 in (((x1 - r, y0 + r), -90), ((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90), ((x0 + r, y0 + r), 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def strip(m, ra, za, rb, zb, reg, va, vb, outward=False, arc=False, weight=None):
    """Полоса между двумя кольцами одинаковой длины. outward=False — грани смотрят внутрь кольца/вверх.
    arc — u по длине кольца (без сгущения текстуры на скруглённых углах)."""
    n = len(ra)
    us = [(k / n, (k + 1) / n) for k in range(n)]
    if arc:                                   # шов текстуры — на задней стороне (у стены), не спереди
        k0 = n // 2
        seg = [math.hypot(ra[(k + 1) % n][0] - ra[k][0], ra[(k + 1) % n][1] - ra[k][1]) for k in range(n)]
        if weight:                            # где нужны мелкие детали (потёки) — больше текселей
            seg = [sg * weight((ra[k][0] + ra[(k + 1) % n][0]) / 2) for k, sg in enumerate(seg)]
        total, acc, us = sum(seg), 0.0, [None] * n
        for i in range(n):
            k = (k0 + i) % n
            us[k] = (acc / total, (acc + seg[k]) / total)
            acc += seg[k]
    for k in range(n):
        k1 = (k + 1) % n
        u0, u1 = us[k]
        pa, pa1 = (ra[k][0], ra[k][1], za), (ra[k1][0], ra[k1][1], za)
        pb, pb1 = (rb[k][0], rb[k][1], zb), (rb[k1][0], rb[k1][1], zb)
        if outward:
            m.face([pb, pb1, pa1, pa], reg, [(u0, vb), (u1, vb), (u1, va), (u0, va)])
        else:
            m.face([pa, pa1, pb1, pb], reg, [(u0, va), (u1, va), (u1, vb), (u0, vb)])


def cap(m, ring, z, reg, uvf, down=False):
    pts = [(x, y, z) for x, y in ring]
    if down:
        pts = list(reversed(pts))
    m.face(pts, reg, [uvf(p[0], p[1]) for p in pts])


def tube(m, pts, r, reg, seg=6, caps=True):
    pts = [Vector(p) for p in pts]
    tang = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
    up = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
    n = tang[0].cross(up).normalized()
    rings = []
    for t, p in zip(tang, pts):
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        rings.append([p + (n * math.cos(2 * math.pi * s / seg) + b * math.sin(2 * math.pi * s / seg)) * r
                      for s in range(seg)])
    last = len(pts) - 1
    for i in range(last):
        a, c = rings[i], rings[i + 1]
        for s in range(seg):
            s1 = (s + 1) % seg
            m.face([a[s], a[s1], c[s1], c[s]], reg,
                   [(0.0, s / seg), (0.0, (s + 1) / seg), (1.0, (s + 1) / seg), (1.0, s / seg)])
    if caps:
        m.face(list(reversed(rings[0])), reg, [(0.5, 0.5)] * seg)
        m.face(rings[-1], reg, [(0.5, 0.5)] * seg)


def disc(m, c, normal, r, reg, seg=10, depth=0.004):
    """Плоский диск (слив, перелив) с коротким бортиком."""
    nrm = Vector(normal).normalized()
    a = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
    e1 = nrm.cross(a).normalized()
    e2 = nrm.cross(e1)
    c = Vector(c)
    ring = [c + (e1 * math.cos(2 * math.pi * s / seg) + e2 * math.sin(2 * math.pi * s / seg)) * r for s in range(seg)]
    top = [p + nrm * depth for p in ring]
    m.face(top, reg,
           [(0.5 + 0.5 * math.cos(2 * math.pi * s / seg), 0.5 + 0.5 * math.sin(2 * math.pi * s / seg)) for s in range(seg)])
    for s in range(seg):
        s1 = (s + 1) % seg
        m.face([ring[s], ring[s1], top[s1], top[s]], reg, [(0, 0), (1, 0), (1, 1), (0, 1)])


# ---------------------------------------------------------------- коробка двери
def door_frame():
    m = Model()
    hw, d, h = 0.40, 0.25, 2.05           # полупроём, толщина стены, высота проёма
    j, cw, ct = 0.025, 0.07, 0.015        # обшивка, ширина и толщина наличника
    m.rbox(-hw, -hw + j, -d, 0, 0, h, 0.0, "frame")
    m.rbox(hw - j, hw, -d, 0, 0, h, 0.0, "frame")
    m.rbox(-hw, hw, -d, 0, h - j, h, 0.0, "frame")
    for y0, y1 in ((0.0, ct), (-d - ct, -d)):                 # коридор (+Y) и ванная (-Y)
        m.rbox(-hw - cw, -hw, y0, y1, 0, h + cw, 0.003, "frame")
        m.rbox(hw, hw + cw, y0, y1, 0, h + cw, 0.003, "frame")
        m.rbox(-hw - cw, hw + cw, y0, y1, h, h + cw, 0.003, "frame")
    m.rbox(-hw + j, hw - j, -d, 0, 0, 0.018, 0.004, "threshold", top="threshold")
    return m


# ---------------------------------------------------------------- полотно
DW, DH, DT = 0.745, 2.02, 0.04


def door():
    m = Model()
    t2 = DT / 2
    # лицевые стороны: рисунок филёнок с обеих сторон (на обратной — зеркально, чтобы ручка совпала)
    m.face([(0, -t2, 0), (DW, -t2, 0), (DW, -t2, DH), (0, -t2, DH)], "door",
           [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    m.face([(DW, t2, 0), (0, t2, 0), (0, t2, DH), (DW, t2, DH)], "door",
           [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)])
    for pts in ([(0, t2, 0), (0, -t2, 0), (0, -t2, DH), (0, t2, DH)],
                [(DW, -t2, 0), (DW, t2, 0), (DW, t2, DH), (DW, -t2, DH)],
                [(0, -t2, DH), (DW, -t2, DH), (DW, t2, DH), (0, t2, DH)],
                [(0, t2, 0), (DW, t2, 0), (DW, -t2, 0), (0, -t2, 0)]):
        m.face(pts, "white", [(0, 0), (1, 0), (1, 1), (0, 1)])
    kx, kz = DW - 0.065, 1.00
    for side in (-1, 1):                  # ручка-кнопка: шейка и шар-«гриб»
        y = side * t2
        m.lathe([(0.026, 0.0, "knob", 0), (0.026, 0.006, "knob", 0.1), (0.009, 0.008, "knob", 0.2),
                 (0.009, 0.040, "knob", 0.5), (0.024, 0.050, "knob", 0.7), (0.026, 0.065, "knob", 0.9),
                 (0.0, 0.072, "knob", 1.0)], 8, xf=T(kx, y, kz) @ rot("X", -90 * side))
    # петли
    for z in (0.25, 1.75):
        tube(m, [(0.0, t2 + 0.004, z), (0.0, t2 + 0.004, z + 0.10)], 0.007, "chrome", seg=6)
    return m


# ---------------------------------------------------------------- ванна
BL, BW, BH = 1.50, 0.70, 0.60
STEEL = 0.006                                   # толщина стального листа: снаружи чаша повторяет форму изнутри
BOWL_TOP = BH - 0.008                           # край чаши под закруглением борта
BOWL_BOTTOM = 0.215
BOWL_THETA = (0, 8, 18, 30, 42, 54, 66, 78, 90)  # шаги профиля стенки, градусы: сверху почти отвесно, внизу плавно в дно


def bowl_ring(theta, grow=0.0):
    """Кольцо чаши: стенка — четверть эллипса с лёгким уклоном. У ног (x = 0) спинка пологая (уходит на 0,30 м),
    у слива и по бокам стенки круче. grow — раздуть кольцо наружу (внешняя сторона листа)."""
    t = math.radians(theta)
    k = 0.75 * (1 - math.cos(t)) + 0.25 * t / (math.pi / 2)
    x0, x1, y0, y1 = 0.055 + 0.30 * k, BL - 0.055 - 0.08 * k, -BW + 0.055 + 0.085 * k, -0.055 - 0.085 * k
    r = min(0.12 + 0.04 * t / (math.pi / 2), (y1 - y0) / 2 - 0.002)
    z = BOWL_TOP - (BOWL_TOP - BOWL_BOTTOM) * math.sin(t)
    return z - grow, rrect(x0 - grow, x1 + grow, y0 - grow, y1 + grow, r + grow, n=5)


def bowl_point(side_x1, theta):
    """Точка на стенке у слива (x = x1) по середине ширины — для перелива."""
    z, ring = bowl_ring(theta)
    return max(p[0] for p in ring), z


def END_W(x):
    """Торец у слива (там потёки) получает втрое больше текстуры по ширине, чем остальные стенки."""
    return 3.0 if x > BL - 0.30 else 1.0


STAINS = os.path.join(ROOT, "blender", "bath_stains_uv.json")


def bath_stains(ob):
    """Где на текстуре рисовать потёки: пути воды по эмали в координатах ванны → пиксели атласа.
    Капля с носа смесителя стекает по торцу к сливу, ржавый след из-под перелива, налёт вокруг слива.
    Пишет blender/bath_stains_uv.json — его читает build_bathroom_textures.py (запускать после этого скрипта)."""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    atlas = lib["ATLAS"]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    bvh = BVHTree.FromBMesh(bm)

    def region(px, py):
        for name in ("enamel_in", "enamel_bot"):
            x0, y0, x1, y1 = atlas[name]
            if x0 <= px <= x1 and y0 <= py <= y1:
                return name
        return None

    def to_px(loc, idx):
        f = bm.faces[idx]
        w = poly_3d_calc([v.co for v in f.verts], loc)
        uv = sum((l[uvl].uv * wi for l, wi in zip(f.loops, w)), Vector((0, 0)))
        px, py = uv.x * 512, (1 - uv.y) * 512
        return px, py, region(px, py)

    def hit(origin, d):
        o_ = Vector(origin)
        for _ in range(8):                     # сквозь накладку, цепочку и слив — до эмали
            loc, nrm, idx, _d = bvh.ray_cast(o_, Vector(d))
            if loc is None:
                return None
            px, py, reg = to_px(loc, idx)
            if reg:
                return loc, px, py, reg
            o_ = loc + Vector(d).normalized() * 0.001
        return None

    def path(pts3, side, w0, w1, a0, a1, color):
        out, cur = [], None
        for i, (p3, d) in enumerate(pts3):
            h = hit(p3, d)
            if not h:
                continue
            loc, px, py, reg = h
            t = i / max(1, len(pts3) - 1)
            hw = (w0 + (w1 - w0) * t) / 2
            s1 = hit(Vector(p3) + Vector(side) * hw, d)
            hpx = math.hypot(s1[1] - px, s1[2] - py) if s1 and s1[3] == reg else 1.0
            if not cur or cur["reg"] != reg:
                cur = {"reg": reg, "color": color, "pts": []}
                out.append(cur)
            cur["pts"].append([round(px, 2), round(py, 2), round(max(hpx, 0.6), 2), round(a0 + (a1 - a0) * t, 3)])
        return [c for c in out if len(c["pts"]) > 1]

    dxy = (BL - 0.22, -BW / 2)
    down, inward = (0, 0, -1), (1, 0, 0)
    marks = []
    # капля с носа смесителя (x≈1.44, y≈-0.49): по торцу вниз, потом по дну к сливу — одним путём
    yd = -0.49
    wall = [((1.0, yd, z), inward) for z in [BH - 0.03 - i * 0.02 for i in range(20)] if z > BOWL_BOTTOM + 0.03]
    xs = BL - 0.06 - 0.08                                    # низ торца
    bot = [((xs + (dxy[0] + 0.05 - xs) * k / 6, yd + (dxy[1] - 0.03 - yd) * k / 6, BOWL_BOTTOM + 0.05), down)
           for k in range(7)]
    marks += path(wall + bot, (0, 1, 0), 0.020, 0.040, 0.22, 0.40, [0.80, 0.66, 0.48])
    # ржавый след из-под перелива
    ox, oz = bowl_point(True, 20)
    yo = dxy[1] - 0.016
    wall = [((1.0, yo, z), inward) for z in [oz - 0.035 - i * 0.015 for i in range(20)] if z > BOWL_BOTTOM + 0.03]
    bot = [((BL - 0.14 - 0.08 * k / 4, yo + 0.01 * k / 4, BOWL_BOTTOM + 0.05), down) for k in range(5)]
    marks += path(wall + bot, (0, 1, 0), 0.014, 0.028, 0.38, 0.22, [0.72, 0.50, 0.32])
    # налёт кольцом вокруг слива
    ring = [((dxy[0] + 0.055 * math.cos(a), dxy[1] + 0.055 * math.sin(a), BOWL_BOTTOM + 0.05), down)
            for a in [2 * math.pi * k / 28 for k in range(29)]]
    marks += path(ring, (1, 0, 0), 0.040, 0.040, 0.30, 0.30, [0.84, 0.78, 0.62])
    bm.free()
    json.dump(marks, open(STAINS, "w", encoding="utf-8"), indent=0)
    return marks


def bath():
    """Советская стальная ванна по фото 02: широкий плоский борт со скруглённой кромкой, глубокая чаша
    с пологой спинкой у ног, снаружи — тонкий лист по форме чаши (видно под бортом), крашеные ножки
    на клиньях, слив с решёткой и перелив в хромовых кольцах, под ванной сифон и труба перелива."""
    m = Model()
    n = 5
    rim_out = rrect(0, BL, -BW, 0, 0.05, n)
    rim_in = rrect(0.049, BL - 0.049, -BW + 0.049, -0.049, 0.126, n)
    strip(m, rim_out, BH, rim_in, BH, "bath_rim", 0.0, 1.0)                              # плоский борт
    rings = [bowl_ring(t) for t in BOWL_THETA]
    strip(m, rim_in, BH, rings[0][1], rings[0][0], "bath_rim", 1.0, 1.0)                # закругление внутрь
    vs = [1.0 - i / (len(rings) - 1) * 0.92 for i in range(len(rings))]
    for (za, ra), (zb, rb), va, vb in zip(rings, rings[1:], vs, vs[1:]):
        strip(m, ra, za, rb, zb, "enamel_in", va, vb, arc=True, weight=END_W)
    cap(m, rings[-1][1], rings[-1][0], "enamel_bot", lambda x, y: (x / BL, (y + BW) / BW))
    # кромка борта: валик наружу и вниз, юбка, под бортом — обратно к чаше
    roll = [(BH, rim_out),
            (BH - 0.007, rrect(-0.005, BL + 0.005, -BW - 0.005, 0.005, 0.055, n)),
            (BH - 0.016, rrect(-0.006, BL + 0.006, -BW - 0.006, 0.006, 0.056, n)),
            (BH - 0.034, rrect(-0.005, BL + 0.005, -BW - 0.005, 0.005, 0.055, n)),
            (BH - 0.040, rrect(0.002, BL - 0.002, -BW + 0.002, -0.002, 0.048, n))]
    rv = [1.0, 0.9, 0.75, 0.55, 0.45]
    for (za, ra), (zb, rb), va, vb in zip(roll, roll[1:], rv, rv[1:]):
        strip(m, ra, za, rb, zb, "bath_rim", va, vb, outward=True, arc=True)
    outer = [bowl_ring(t, STEEL) for t in BOWL_THETA[1:]]
    strip(m, roll[-1][1], roll[-1][0], outer[0][1], outer[0][0], "enamel_out", 1.0, 0.95, outward=True, arc=True)
    ov = [0.95 - i / (len(outer) - 1) * 0.9 for i in range(len(outer))]
    for (za, ra), (zb, rb), va, vb in zip(outer, outer[1:], ov, ov[1:]):
        strip(m, ra, za, rb, zb, "enamel_out", va, vb, outward=True, arc=True)
    cap(m, outer[-1][1], outer[-1][0], "enamel_out", lambda x, y: (x / BL, (y + BW) / BW), down=True)

    # слив (фото 02): выпуклое хромовое кольцо, в нём тёмная дыра, решётка геометрией — кольцо, крест
    # и шляпка винта в центре со шлицем
    dx, dy, dz = BL - 0.22, -BW / 2, BOWL_BOTTOM
    dxf = T(dx, dy, dz)
    m.lathe([(0.047, 0.0, "chrome", 0.1), (0.046, 0.0015, "chrome", 0.3), (0.042, 0.0038, "chrome", 0.6),
             (0.035, 0.0045, "chrome", 0.9), (0.030, 0.0032, "chrome", 1.0), (0.0275, 0.0008, "chrome", 0.4),
             (0.0275, 0.0006, "rubber", 0.5), (0.0, 0.0006, "rubber", 0.5)], 24, xf=dxf)
    m.lathe([(0.0215, 0.0006, "chrome", 0.2), (0.0215, 0.0028, "chrome", 0.6), (0.0200, 0.0034, "chrome", 1.0),
             (0.0185, 0.0028, "chrome", 0.6), (0.0185, 0.0006, "chrome", 0.2)], 20, xf=dxf)          # кольцо решётки
    for a in (45, 135):                                                                          # крест
        m.rbox(-0.0285, 0.0285, -0.0017, 0.0017, 0.0006, 0.0032, 0.0008, "chrome", xf=dxf @ rot("Z", a))
    m.lathe([(0.0075, 0.0006, "chrome", 0.2), (0.0075, 0.0034, "chrome", 0.6), (0.0055, 0.0046, "chrome", 0.9),
             (0.0, 0.0049, "chrome", 1.0)], 12, xf=dxf)                                          # шляпка винта
    m.rbox(-0.0045, 0.0045, -0.0006, 0.0006, 0.0040, 0.0050, 0.0, "rubber", xf=dxf @ rot("Z", 45))  # шлиц
    # перелив на стенке у слива: хромовая накладка-«коробочка» со скруглёнными рёбрами и плоской
    # полочкой сверху (на ней стоит пробка), винт по центру, прорези снизу
    ox, oz = bowl_point(True, 20)
    ox -= 0.002
    of = T(ox, dy, oz) @ rot("Y", -84)
    out = (of.to_3x3() @ Vector((0, 0, 1))).normalized()        # от стенки внутрь ванны
    upv = Vector((0, 0, 1))
    xx = (upv - out * upv.dot(out)).normalized()                 # вверх вдоль стенки
    yy = out.cross(xx)
    tr = of.translation
    cf = Matrix(((xx.x, yy.x, out.x, tr.x), (xx.y, yy.y, out.y, tr.y), (xx.z, yy.z, out.z, tr.z), (0, 0, 0, 1)))
    CT, CD, CB, CW = 0.026, 0.017, -0.036, 0.033                 # верх полочки, вынос, низ, полуширина
    crings = [(0.0, -0.004), (0.0, CD - 0.0095), (0.0016, CD - 0.0066), (0.0040, CD - 0.0040),
              (0.0070, CD - 0.0019), (0.0102, CD - 0.0006), (0.0135, CD)]                  # мягкий валик
    rings = []
    for ins, zc in crings:
        rr = rrect(CB + ins, CT - ins, -CW + ins, CW - ins, max(0.004, 0.022 - ins), n=7)
        rings.append([cf @ Vector((x, y, zc)) for x, y in rr])
    nr = len(rings[0])
    for i in range(len(rings) - 1):
        a_, b_ = rings[i], rings[i + 1]
        for k in range(nr):
            k1 = (k + 1) % nr
            m.face([a_[k], a_[k1], b_[k1], b_[k]], "chrome",
                   [(k / nr, i / 6), ((k + 1) / nr, i / 6), ((k + 1) / nr, (i + 1) / 6), (k / nr, (i + 1) / 6)])
    m.face(rings[-1], "chrome", [(0.5, 0.5)] * nr)                                           # лицо
    m.lathe([(0.0065, 0.0, "chrome", 0.2), (0.006, 0.003, "chrome", 0.7), (0.0, 0.004, "chrome", 1.0)], 10,
            xf=cf @ T(0.0005, 0.0, CD - 0.0002))                                                 # винт
    m.rbox(-0.0035, 0.0035, -0.0005, 0.0005, CD + 0.0028, CD + 0.0042, 0.0, "rubber",
           xf=cf @ T(0.0005, 0.0, 0.0) @ rot("Z", 20))
    for k in range(3):                                                                           # прорези
        x = -0.0105 - 0.0035 * k
        m.rbox(x - 0.0010, x + 0.0010, -0.011 + 0.002 * k, 0.011 - 0.002 * k, CD - 0.002, CD + 0.0004, 0.0,
               "rubber", xf=cf)
    # пробка (3 см) стоит на полочке сбоку от винта, задней стороной почти у стенки
    PY = 0.0
    def ins_at(z):                                               # отступ поверхности накладки на глубине z
        for (i0, z0), (i1, z1) in zip(crings, crings[1:]):
            if z0 <= z <= z1:
                return i0 + (i1 - i0) * (z - z0) / (z1 - z0)
        return 0.0 if z < crings[0][1] else crings[-1][0]
    zb_, zf_ = -0.003, 0.0155                                     # задний край у стенки, передний — на валике
    drop = ins_at(zf_)
    nx, nz = zf_ - zb_, drop                                         # пробка опирается на две точки и клонится
    ln = math.hypot(nx, nz)
    pax = (xx * (nx / ln) + out * (nz / ln)).normalized()
    base = cf @ Vector((CT - drop / 2 + 0.0002, PY, (zb_ + zf_) / 2))
    pxf = along(base, base + pax)
    PH = 0.018
    m.lathe([(0.0, 0.0, "rubber", 0), (0.0115, 0.0, "rubber", 0.2), (0.0140, 0.0145, "rubber", 0.6),
             (0.0133, 0.0170, "rubber", 0.8), (0.0, PH, "rubber", 1.0)], 14, xf=pxf)          # конус пробки
    top = base + pax * PH
    ear_c = top + pax * 0.0034
    m.lathe([(0.0038, -0.0007, "chrome", 0), (0.0038, 0.0007, "chrome", 0.5), (0.0021, 0.0007, "chrome", 1.0),
             (0.0021, -0.0007, "chrome", 0.5), (0.0038, -0.0007, "chrome", 0)], 8,
            xf=along(ear_c, ear_c + yy))                                                     # ушко (кольцо стоймя)
    # цепочка: из ушка через передний край пробки падает на полочку, переваливает через скруглённую кромку,
    # лежит на лице накладки, с нижней кромки висит отвесно; где стенка ванны подходит — ложится на эмаль
    def wall_x(z):
        th = math.degrees(math.asin(min(1.0, max(0.0, (BOWL_TOP - z) / (BOWL_TOP - BOWL_BOTTOM)))))
        return bowl_point(True, th)[0]
    R = 0.0016
    L = lambda x, z, y=PY: cf @ Vector((x, y, z))
    fwd = out
    pts = [ear_c - pax * 0.0028 + fwd * 0.0005, top + fwd * 0.009 + pax * (R + 0.0002),
           base + pax * (PH - 0.0004) + (pax.cross(yy)).normalized() * (0.0135 + R + 0.0004)]                # передняя кромка пробки
    pts.append(L(CT - ins_at(CD) + R + 0.004, CD + 0.003, PY + 0.001))               # падает вниз
    for zc, dy_ in ((CD - 0.0045, 0.0015), (CD - 0.0022, 0.002), (CD - 0.0006, 0.0025)):  # по валику
        nrm = Vector((1.0, 0.0, (ins_at(zc + 0.0005) - ins_at(zc - 0.0005)) / 0.001)).normalized()
        pts.append(L(CT - ins_at(zc) + nrm.x * (R + 0.0003), zc + nrm.z * (R + 0.0003), PY + dy_))
    fi = crings[-1][0]
    YA, YB = PY + 0.006, PY - 0.007                              # ветка к пробке и ветка к креплению
    pts += [L(CT - fi - 0.006, CD + R + 0.0003, YA),                                   # по лицу накладки
            L(CB + fi + 0.004, CD + R + 0.0003, YA),
            L(CB + 0.004, CD - 0.004 + R, YA)]                                         # нижний валик
    # ниже накладки цепочка свисает петлёй и возвращается к колечку под винтом — она прикреплена к накладке
    def hang(v):                                                 # не даёт цепочке уйти в стенку ванны
        return Vector((min(v.x, wall_x(v.z) - R), v.y, v.z))
    low = pts[-1]
    lowB = L(CB + 0.004, CD - 0.004 + R, YB)
    drop_z = 0.050
    for t in (0.25, 0.55, 0.85):
        pts.append(hang(low - Vector((0, 0, drop_z * t))))
    mid = (low + lowB) / 2 - Vector((0, 0, drop_z + 0.006))
    pts.append(hang(mid))
    for t in (0.85, 0.55, 0.25):
        pts.append(hang(lowB - Vector((0, 0, drop_z * t))))
    lug = Vector((0.0005, PY - 0.0095, CD + 0.0009))             # колечко под шляпкой винта
    pts += [lowB, L(CB + fi + 0.004, CD + R + 0.0003, YB), L(lug.x - 0.006, CD + R + 0.0003, YB - 0.0015),
            cf @ (lug + Vector((-0.0022, 0.0, 0.0006)))]
    m.lathe([(0.0032, -0.0006, "chrome", 0), (0.0032, 0.0006, "chrome", 0.5), (0.0018, 0.0006, "chrome", 1.0),
             (0.0018, -0.0006, "chrome", 0.5), (0.0032, -0.0006, "chrome", 0)], 8,
            xf=cf @ T(lug.x, lug.y, CD + 0.0003))                                            # шайба-колечко
    ball_chain(m, pts, step=0.0042, r=R)

    # ножки: клин-кронштейн под дном и изогнутая чугунная лапа
    zb = BOWL_BOTTOM - STEEL
    for x, sx in ((0.48, -1), (BL - 0.25, 1)):
        for y, sy in ((-BW + 0.20, -1), (-0.20, 1)):
            m.rbox(x - 0.05, x + 0.05, y - 0.025, y + 0.025, zb - 0.025, zb + 0.002, 0.006, "leg")
            path = [(x, y, zb - 0.02), (x + 0.01 * sx, y + 0.012 * sy, zb - 0.10),
                    (x + 0.03 * sx, y + 0.035 * sy, 0.05), (x + 0.045 * sx, y + 0.05 * sy, 0.012)]
            tube(m, path, 0.016, "leg", seg=8)
            m.lathe([(0.0, 0.0, "leg", 0), (0.028, 0.0, "leg", 0.2), (0.026, 0.008, "leg", 0.6),
                     (0.016, 0.016, "leg", 1.0), (0.0, 0.018, "leg", 1.0)], 10,
                    xf=T(x + 0.045 * sx, y + 0.05 * sy, 0.0))
    # сифон под сливом и труба перелива (серый пластик, гофра)
    py = dy
    tube(m, smooth([(dx, py, zb), (dx, py, 0.14), (dx + 0.01, py, 0.08), (dx + 0.06, py, 0.055),
                    (dx + 0.105, py, 0.08), (dx + 0.12, py, 0.13), (dx + 0.12, py + 0.12, 0.14),
                    (dx + 0.12, -0.07, 0.12), (dx + 0.12, -0.05, 0.0)], 3), 0.02, "plastic", seg=8)
    tube(m, smooth([(ox + STEEL + 0.002, py, oz), (ox + 0.03, py, oz - 0.02), (ox + 0.04, py, oz - 0.08),
                    (ox + 0.04, py, 0.24), (dx + 0.12, py, 0.15)], 3), 0.016, "plastic", seg=8)
    return m


# ---------------------------------------------------------------- раковина
def sink():
    m = Model()
    z1 = 0.82
    outer = rrect(-0.25, 0.25, -0.42, 0.0, 0.13)
    inner = rrect(-0.215, 0.215, -0.385, -0.03, 0.10)
    suv = lambda x, y: (0.47 + x, min(1.0, max(0.0, 0.25 + (y + 0.20) * 1.6)))
    strip(m, outer, z1, inner, z1, "white", 0, 1)
    lip = rrect(-0.25, 0.25, -0.42, 0.0, 0.13)
    strip(m, outer, z1, lip, z1 - 0.03, "sink_out", 1.0, 0.8, outward=True)
    under = rrect(-0.17, 0.17, -0.30, -0.02, 0.10)
    strip(m, lip, z1 - 0.03, under, 0.64, "sink_out", 0.8, 0.0, outward=True)
    cap(m, under, 0.64, "white", lambda x, y: (0.5, 0.5), down=True)
    rings = [(z1, inner), (z1 - 0.02, rrect(-0.21, 0.21, -0.38, -0.035, 0.10)),
             (z1 - 0.09, rrect(-0.15, 0.15, -0.32, -0.08, 0.09)), (z1 - 0.14, rrect(-0.07, 0.07, -0.27, -0.13, 0.06))]
    for (za, ra), (zb, rb) in zip(rings, rings[1:]):
        n = len(ra)
        for k in range(n):
            k1 = (k + 1) % n
            pts = [(ra[k][0], ra[k][1], za), (ra[k1][0], ra[k1][1], za), (rb[k1][0], rb[k1][1], zb), (rb[k][0], rb[k][1], zb)]
            m.face(pts, "sink_in", [suv(p[0], p[1]) for p in pts])
    cap(m, rings[-1][1], z1 - 0.14, "sink_in", suv)
    # сифон: вниз из-под чаши и назад в стену
    tube(m, [(0.0, -0.20, 0.66), (0.0, -0.20, 0.50), (0.0, -0.17, 0.44), (0.0, -0.10, 0.44), (0.0, 0.0, 0.46)],
         0.018, "white", seg=6)
    return m


# ---------------------------------------------------------------- смеситель
def along(p0, p1):
    """Матрица, ставящая ось Z лафета от p0 к p1."""
    p0, d = Vector(p0), Vector(p1) - Vector(p0)
    q = d.normalized().to_track_quat("Z", "Y")
    return Matrix.Translation(p0) @ q.to_matrix().to_4x4()


def smooth(pts, sub=4):
    """Сглаженный путь (Catmull-Rom через точки) — шланг и нос без изломов."""
    P = [Vector(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(sub):
            t = k / sub
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(P[-2])
    return out


def ball_chain(m, pts, r=0.0019, step=0.0047):
    """Шариковая цепочка: бусины через step по сглаженному пути и тонкая проволочка между ними."""
    path = smooth(pts, 6)
    tube(m, path, 0.0006, "chrome", seg=3, caps=False)
    acc, nxt = 0.0, 0.0
    for p0, p1 in zip(path, path[1:]):
        d = p1 - p0
        ln = d.length
        while nxt <= acc + ln:
            c = p0 + d * ((nxt - acc) / ln)
            t = d.normalized()
            m.lathe([(0.0, 0.0, "chrome", 0.2), (r * 0.87, r * 0.5, "chrome", 0.5), (r * 0.87, r * 1.5, "chrome", 0.8),
                     (0.0, 2 * r, "chrome", 1.0)], 6, xf=along(c - t * r, c + t))
            nxt += step
        acc += ln


MX_Y = -0.065                                   # ось корпуса смесителя от стены
MX_HOSE = (-0.05, MX_Y, -0.052)                 # низ гайки выхода на душ


def mixer():
    """Советский настенный смеситель по фото 01: эксцентрики с чашками-отражателями, круглый корпус
    с заглушками, две вентильные головки вверх с круглыми ручками, переключатель-кнопка на душ,
    длинный поворотный нос с муфтой и аэратором над раковиной, штуцер шланга снизу."""
    m = Model()
    yb = MX_Y
    for x in (-0.075, 0.075):
        m.lathe([(0.031, 0.0, "chrome", 0), (0.031, 0.004, "chrome", 0.3), (0.024, 0.011, "chrome", 0.6),
                 (0.013, 0.016, "chrome", 0.9), (0.011, 0.018, "chrome", 1.0)], 16, xf=T(x, 0.0, 0.0) @ rot("X", 90))
        tube(m, [(x, -0.017, 0.0), (x, yb + 0.012, 0.0)], 0.0105, "chrome", seg=10, caps=False)
        m.lathe([(0.0165, 0.0, "chrome", 0), (0.0165, 0.011, "chrome", 1.0)], 6,
                xf=T(x, yb + 0.030, 0.0) @ rot("X", 90))                       # гайка эксцентрика
        # вентиль: гайка, букса, круглая ручка-«барашек» с четырьмя лепестками
        vx = T(x, yb, 0.0) @ rot("X", 8)
        m.lathe([(0.017, 0.012, "chrome", 0), (0.017, 0.030, "chrome", 1.0), (0.013, 0.032, "chrome", 1.0)], 6, xf=vx)
        m.lathe([(0.013, 0.032, "chrome", 0), (0.0125, 0.046, "chrome", 0.6), (0.008, 0.049, "chrome", 0.8),
                 (0.007, 0.056, "chrome", 1.0)], 12, xf=vx)
        hx = vx @ T(0, 0, 0.056)
        m.lathe([(0.007, 0.0, "chrome", 0), (0.016, 0.004, "chrome", 0.2), (0.021, 0.011, "chrome", 0.5),
                 (0.021, 0.019, "chrome", 0.7), (0.015, 0.026, "chrome", 0.9), (0.0, 0.029, "chrome", 1.0)], 12, xf=hx)
        for a in (45, 135):                                                    # крест ручки
            m.rbox(-0.025, 0.025, -0.0055, 0.0055, 0.003, 0.017, 0.005, "chrome", xf=hx @ rot("Z", a))
        m.lathe([(0.0, 0.0, "drain", 0.5), (0.006, 0.0, "drain", 1.0)], 8, xf=hx @ T(0, 0, 0.0295), planar=("drain",))
    # корпус с заглушками по краям
    tube(m, [(-0.088, yb, 0.0), (0.088, yb, 0.0)], 0.021, "chrome", seg=12, caps=False)
    for sx in (-1, 1):
        m.lathe([(0.021, 0.0, "chrome", 0), (0.020, 0.006, "chrome", 0.5), (0.014, 0.013, "chrome", 0.8),
                 (0.0, 0.016, "chrome", 1.0)], 12, xf=T(0.088 * sx, yb, 0.0) @ rot("Y", 90 * sx))
    # переключатель на душ — кнопка-грибок спереди
    pf = T(0.0, yb - 0.018, 0.0) @ rot("X", 90)
    m.lathe([(0.011, 0.0, "chrome", 0), (0.011, 0.012, "chrome", 0.4), (0.005, 0.014, "chrome", 0.5),
             (0.005, 0.024, "chrome", 0.7), (0.010, 0.026, "chrome", 0.8), (0.010, 0.031, "chrome", 0.9),
             (0.0, 0.033, "chrome", 1.0)], 10, xf=pf)
    # поворотный нос: муфта снизу корпуса, длинная трубка вправо над раковиной, аэратор
    sw = T(0.02, yb, -0.012) @ rot("X", 180)
    m.lathe([(0.016, 0.0, "chrome", 0), (0.016, 0.018, "chrome", 0.6), (0.013, 0.022, "chrome", 1.0)], 12, xf=sw)
    sp = smooth([(0.02, yb, -0.030), (0.02, yb - 0.004, -0.044), (0.05, yb - 0.02, -0.056),
                 (0.18, yb - 0.08, -0.064), (0.30, yb - 0.135, -0.070), (0.318, yb - 0.144, -0.082),
                 (0.320, yb - 0.145, -0.094)], 3)
    tube(m, sp, 0.0095, "chrome", seg=10)
    m.lathe([(0.0115, 0.0, "chrome", 0), (0.0115, 0.014, "chrome", 1.0), (0.0085, 0.015, "dark", 0.5),
             (0.0, 0.015, "dark", 0.5)], 10, xf=T(0.320, yb - 0.145, -0.090) @ rot("X", 180))
    # выход на душ снизу слева: штуцер и гайка шланга
    tube(m, [(-0.05, yb, -0.012), (-0.05, yb, -0.032)], 0.0085, "chrome", seg=8, caps=False)
    m.lathe([(0.012, 0.0, "chrome", 0), (0.012, 0.016, "chrome", 1.0), (0.0, 0.016, "chrome", 1.0)], 6,
            xf=T(-0.05, yb, -0.034) @ rot("X", 180))
    return m


def shower():
    """Душ: металлический витой шланг с конусными гайками, провисает в ванну и поднимается
    к держателю на стене; лейка 9 см с дырочками (нарисованы) на держателе ≈ 1,45 м от пола, правее полки,
    в 9 см левее левого вентиля (фото 01)."""
    m = Model()
    yb = MX_Y
    UP = 0.08                  # смеситель опущен на 8 см, держатель с лейкой остались на прежней высоте
    DX = 0.06                  # смеситель сдвинут на 6 см левее, держатель с лейкой остались на месте
    hose = smooth([(-0.05, yb, -0.052), (-0.052, yb - 0.005, -0.10), (-0.065, yb - 0.03, -0.24),
                   (-0.10, -0.13, -0.40), (-0.15, -0.17, -0.48), (-0.19 + DX / 2, -0.15, -0.43), (-0.21 + DX, -0.10, -0.22),
                   (-0.215 + DX, -0.07, 0.02 + UP), (-0.216 + DX, -0.05, 0.15 + UP), (-0.217 + DX, -0.045, 0.213 + UP),
                   (-0.2197 + DX, -0.057, 0.267 + UP)], 4)
    tube(m, hose, 0.0075, "hose", seg=8)
    m.lathe([(0.011, 0.0, "chrome", 0), (0.011, 0.012, "chrome", 0.6), (0.008, 0.022, "chrome", 1.0)], 6,
            xf=along(hose[0], hose[3]))                                       # гайка у смесителя
    m.lathe([(0.0115, 0.0, "chrome", 0), (0.0115, 0.010, "chrome", 0.6), (0.008, 0.02, "chrome", 1.0)], 6,
            xf=along(hose[-1], hose[-4]))                                     # конус у лейки
    # держатель: круглая розетка на стене, кронштейн и кольцо-чашка
    hp = (-0.22 + DX, 0.0, 0.31 + UP)
    m.lathe([(0.022, 0.0, "chrome", 0), (0.022, 0.004, "chrome", 0.4), (0.012, 0.012, "chrome", 1.0),
             (0.0, 0.013, "chrome", 1.0)], 14, xf=T(*hp) @ rot("X", 90))
    tube(m, [(-0.22 + DX, -0.010, 0.31 + UP), (-0.22 + DX, -0.035, 0.305 + UP), (-0.22 + DX, -0.050, 0.29 + UP)], 0.007, "chrome", seg=8)
    h0, h1 = Vector((-0.22 + DX, -0.058, 0.272 + UP)), Vector((-0.23 + DX, -0.098, 0.455 + UP))
    cup = along(h0 + (h1 - h0) * 0.12, h1)
    m.lathe([(0.017, -0.012, "chrome", 0), (0.016, 0.004, "chrome", 0.5), (0.0135, 0.006, "chrome", 1.0)], 12, xf=cup)
    # ручка лейки: от конуса шланга вверх-вперёд, утолщается к лейке
    m.lathe([(0.010, 0.0, "chrome", 0), (0.0115, 0.04, "chrome", 0.3), (0.0125, 0.12, "chrome", 0.7),
             (0.015, 0.175, "chrome", 1.0), (0.016, (h1 - h0).length, "chrome", 1.0)], 12, xf=along(h0, h1))
    # лейка: чашка, кольцо, лицевая сторона с дырочками, отклонена от стены
    hd = T(-0.231 + DX, -0.112, 0.468 + UP) @ rot("X", 120)
    m.lathe([(0.016, -0.012, "chrome", 0), (0.030, -0.008, "chrome", 0.3), (0.042, 0.0, "chrome", 0.6),
             (0.047, 0.008, "chrome", 0.8), (0.046, 0.016, "chrome", 1.0), (0.040, 0.018, "shower_face", 1.0),
             (0.0, 0.019, "shower_face", 1.0)], 16, xf=hd, planar=("shower_face",))
    return m


ITEMS = [
    ("bt_door_frame", "BtDoorFrame", door_frame, None),
    ("bt_door", "BtDoor", door, None),
    ("bt_bath", "BtBath", bath, (0, BL, -BW, 0, 0, BH)),
    ("bt_sink", "BtSink", sink, (-0.25, 0.25, -0.42, 0, 0.62, 0.84)),
    ("bt_mixer", "BtMixer", mixer, None),
    ("bt_shower", "BtShower", shower, None),
]


def box_mesh(name, b):
    x0, x1, y0, y1, z0, z1 = b
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                       (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    bm.to_mesh(me)
    bm.free()
    return me


def material():
    mt = bpy.data.materials.get("BtFixtures") or bpy.data.materials.new("BtFixtures")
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


ONLY = ("bt_bath",)   # что пересобрать; None — всё


def build(only=None):
    sc = bpy.data.scenes.get("Bathroom") or bpy.data.scenes.new("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("BathroomFixtures")
    if not col:
        col = bpy.data.collections.new("BathroomFixtures")
        sc.collection.children.link(col)
    report, x_show = [], 0.0
    for fname, oname, fn, colbox in ITEMS:
        if only and fname not in only:
            x_show += 1.8
            continue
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
        if fname == "bt_bath":
            report.append(f"потёки: {len(bath_stains(ob))} путей")
        for o in sc.objects:
            o.select_set(o in sel)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        for o in sel:
            o.location = (x_show, 0, 0)
        for o in sel[1:]:
            o.hide_set(True)
        x_show += 1.8
    print("\n".join(report))


if __name__ == "__main__":
    build(ONLY)
