"""Мелочи ванной квартиры 47 — каждая отдельной моделью, по фото автора docs/references/bathroom/01–04,
но текстура НАРИСОВАНА (атлас locations/apartment/textures/bt_smalls.png, make_smalls в
build_bathroom_textures.py), без вырезок из фото — решение автора 2026-12-09.

Что есть: баллончики (красный, бордовый, золотой, чёрные), бутылки шампуня и геля, дозатор мыла, тюбики
(крем стоймя, паста лёжа), банки крема, банка ватных дисков, кружки, стаканы, зубные щётки пяти цветов,
бокал, свеча в красном стакане, стакан с ручками, мыльницы с мылом, пачка салфеток, коробка таблеток,
косметичка, мочалки-«пионы», сетка-авоська, пульверизатор, таз-сушилка, плетёная корзинка с проводами,
тряпка в тазу.

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх; начало — в центре дна вещи.
Где стоят — PLACES: (группа, имя узла, модель, рамка, позиция в рамке (оси Blender), поворот XYZ в градусах).
Рамка — начало и поворот по Y узла полки/стиралки в Godot. После сборки пишется
blender/bathroom_smalls_places.json — по нему узлы расставляются в Godot (Bathroom/Smalls/...).

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_bathroom_smalls.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
fx = {"__name__": "bathroom_fixtures_lib"}
exec(open(os.path.join(ROOT, "blender", "build_bathroom_fixtures.py"), encoding="utf-8").read(), fx)
fx["lib"]["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bathroom_smalls_atlas.json"), encoding="utf-8"))
Model, tris, remove, MODELS = fx["Model"], fx["tris"], fx["remove"], fx["MODELS"]
T, rot, tube, rrect, strip, cap = fx["T"], fx["rot"], fx["tube"], fx["rrect"], fx["strip"], fx["cap"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "bt_smalls.png")


def S(sx, sy, sz=1.0):
    return Matrix.Diagonal(Vector((sx, sy, sz, 1.0)))


def revolve(m, f, nt, na, reg, xf=None):
    """Поверхность по сетке (t снизу вверх, a по кругу): f(t, a) → точка. Полюса склеиваются."""
    for i in range(nt):
        for j in range(na):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            pts, uvs = [], []
            for ti, aj in q:
                p = Vector(f(ti / nt, 2 * math.pi * aj / na))
                if any((p - o).length < 1e-7 for o in pts):
                    continue
                pts.append(p)
                uvs.append((aj / na, ti / nt))
            if len(pts) < 3:
                continue
            if xf:
                pts = [xf @ p for p in pts]
            m.face(pts, reg, uvs)


def loft(m, rings, seg, xf=None):
    """Тело по кольцам-эллипсам [(z, rx, ry, регион, v)] — для тюбиков и плоских бутылок."""
    for (z0, ax0, ay0, reg, v0), (z1, ax1, ay1, _, v1) in zip(rings, rings[1:]):
        for s in range(seg):
            a0, a1 = 2 * math.pi * s / seg, 2 * math.pi * (s + 1) / seg
            pts = [Vector((ax0 * math.cos(a0), ay0 * math.sin(a0), z0)), Vector((ax0 * math.cos(a1), ay0 * math.sin(a1), z0)),
                   Vector((ax1 * math.cos(a1), ay1 * math.sin(a1), z1)), Vector((ax1 * math.cos(a0), ay1 * math.sin(a0), z1))]
            if xf:
                pts = [xf @ p for p in pts]
            m.face(pts, reg, [(s / seg, v0), ((s + 1) / seg, v0), ((s + 1) / seg, v1), (s / seg, v1)])


# ---------------------------------------------------------------- баллончики, бутылки, банки
def spray_can(label, capr, r=0.026, h=0.19, seg=10):
    m = Model()
    m.lathe([(0.0, 0.0, "s_grey", 0), (r * 0.9, 0.0, "s_grey", 0), (r, 0.006, label, 0.0), (r, h * 0.80, label, 1.0),
             (r * 0.82, h * 0.86, "s_chrome", 0), (r * 0.40, h * 0.88, "s_chrome", 1)], seg)
    m.lathe([(r * 0.40, h * 0.88, capr, 0), (r * 0.96, h * 0.875, capr, 0), (r * 0.96, h, capr, 1),
             (r * 0.5, h + 0.004, capr, 1), (0.0, h + 0.004, capr, 1)], seg)
    return m


def bottle(label, capr, r=0.032, h=0.20, flat=0.6, neck=0.011, seg=10, flip=True):
    """Бутылка шампуня/геля: овальное тело, плечи, горлышко, крышка-«флип»."""
    m = Model()
    xf = S(1.0, flat)
    m.lathe([(0.0, 0.0, "s_grey", 0), (r * 0.9, 0.0, label, 0), (r, 0.012, label, 0.03), (r, h * 0.70, label, 0.85),
             (r * 0.85, h * 0.80, label, 1.0), (neck * 1.4, h * 0.86, label, 1.0)], seg, xf=xf)
    ch = 0.035 if flip else 0.022
    m.lathe([(neck * 1.4, h * 0.86, capr, 0), (neck * 1.9, h * 0.86, capr, 0), (neck * 1.9, h * 0.86 + ch, capr, 1),
             (0.0, h * 0.86 + ch + 0.003, capr, 1)], 8)
    if flip:
        m.rbox(-neck * 0.6, neck * 0.6, -neck * 2.1, -neck * 1.5, h * 0.86 + ch - 0.012, h * 0.86 + ch, 0.002, capr)
    return m


def pump_bottle(label, r=0.03, h=0.15):
    m = Model()
    m.lathe([(0.0, 0.0, "s_grey", 0), (r * 0.92, 0.0, label, 0), (r, 0.01, label, 0.02), (r, h * 0.80, label, 0.9),
             (r * 0.6, h * 0.92, label, 1.0), (0.012, h * 0.95, label, 1.0)], 10, xf=S(1.0, 0.85))
    m.lathe([(0.012, h * 0.95, "s_white", 0), (0.014, h * 0.95, "s_white", 0), (0.014, h + 0.012, "s_white", 1),
             (0.006, h + 0.012, "s_white", 1), (0.006, h + 0.04, "s_white", 1), (0.0, h + 0.04, "s_white", 1)], 8)
    m.rbox(-0.008, 0.008, -0.045, 0.008, h + 0.035, h + 0.05, 0.003, "s_white")             # носик к нам
    return m


def jar(label, lid, r=0.035, h=0.05, lidh=0.018, seg=12):
    m = Model()
    m.lathe([(0.0, 0.0, "s_grey", 0), (r * 0.92, 0.0, label, 0), (r, 0.006, label, 0.0), (r, h, label, 1.0),
             (r * 0.95, h, lid, 0)], seg)
    m.lathe([(r * 0.95, h, lid, 0), (r * 1.04, h, lid, 0), (r * 1.04, h + lidh, lid, 1), (r * 0.9, h + lidh + 0.003, lid, 1),
             (0.0, h + lidh + 0.003, lid, 1)], seg)
    return m


def cup(label, r0=0.03, r1=0.034, h=0.09, wall=0.003, seg=12, inner="s_grey"):
    """Открытый стакан: снаружи этикетка, внутри — тёмный пластик."""
    m = Model()
    m.lathe([(0.0, 0.0, label, 0), (r0, 0.0, label, 0), (r1, h, label, 1.0), (r1 - wall, h, inner, 1.0),
             (r0 - wall, wall * 2, inner, 0.0), (0.0, wall * 2, inner, 0.0)], seg)
    return m


def mug(label, r=0.04, h=0.095):
    m = cup(label, r, r, h, 0.004, 12, "s_white")
    tube(m, [(r - 0.002, 0, h * 0.78), (r + 0.026, 0, h * 0.72), (r + 0.03, 0, h * 0.42), (r + 0.024, 0, h * 0.28),
             (r - 0.002, 0, h * 0.24)], 0.006, label, seg=5, caps=False)
    return m


def tube_standing(label, capr, r=0.02, h=0.15):
    """Тюбик крема на крышке: круглый у крышки, сплющенный шов сверху."""
    m = Model()
    m.lathe([(0.0, 0.0, capr, 0), (r * 1.05, 0.0, capr, 0), (r * 1.05, 0.022, capr, 1), (r * 0.6, 0.026, capr, 1)], 10)
    rings = [(0.026, r * 0.6, r * 0.6, label, 0.0), (0.03, r, r, label, 0.05), (h * 0.45, r * 1.12, r * 0.85, label, 0.45),
             (h * 0.80, r * 1.30, r * 0.45, label, 0.85), (h, r * 1.38, 0.002, label, 1.0)]
    loft(m, rings, 10)
    m.rbox(-r * 1.42, r * 1.42, -0.003, 0.003, h - 0.002, h + 0.008, 0.001, capr)          # шов
    return m


def tube_lying(label, capr, r=0.016, ln=0.17):
    """Тюбик пасты лёжа вдоль X: крышка слева, шов справа."""
    m = Model()
    xf = T(0, 0, r) @ rot("Y", 90)
    m.lathe([(0.0, -0.02, capr, 0), (r * 0.7, -0.02, capr, 0), (r * 0.7, 0.0, capr, 1), (r * 0.5, 0.0, capr, 1)], 8,
            xf=T(-ln / 2, 0, 0) @ xf)
    rings = [(0.0, r * 0.5, r * 0.5, label, 0.0), (0.006, r, r, label, 0.05), (ln * 0.5, r * 1.08, r * 0.95, label, 0.5),
             (ln * 0.85, r * 1.25, r * 0.40, label, 0.9), (ln, r * 1.35, 0.002, label, 1.0)]
    loft(m, rings, 8, xf=T(-ln / 2, 0, 0) @ xf @ rot("Z", 90))
    return m


def candle_glass():
    m = cup("candle", 0.045, 0.047, 0.09, 0.004, 12, "candle")
    tube(m, [(0, 0, 0.055), (0.002, 0, 0.068)], 0.0015, "s_black", seg=3, caps=False)
    # верх воска — диск лицом вверх
    ring = [(0.042 * math.cos(2 * math.pi * s / 12), 0.042 * math.sin(2 * math.pi * s / 12)) for s in range(12)]
    m.face([(x, y, 0.056) for x, y in ring], "s_wax", [(0.5, 0.5)] * 12)
    return m


def wine_glass():
    m = Model()
    m.lathe([(0.0, 0.0, "glass", 0), (0.035, 0.0, "glass", 0), (0.035, 0.003, "glass", 0.05), (0.006, 0.008, "glass", 0.1),
             (0.004, 0.09, "glass", 0.45), (0.025, 0.11, "glass", 0.55), (0.040, 0.15, "glass", 0.8),
             (0.036, 0.20, "glass", 1.0), (0.034, 0.20, "glass", 1.0), (0.037, 0.15, "glass", 0.8),
             (0.022, 0.115, "glass", 0.55), (0.0, 0.112, "glass", 0.5)], 10)
    return m


def pen_cup():
    m = cup("cup_orange", 0.032, 0.035, 0.10, 0.003, 10, "s_black")
    for (dx, dy, tx, ty, h, col) in ((0.008, 0.0, 0.02, -0.01, 0.15, "s_blue"), (-0.01, 0.006, -0.025, 0.02, 0.14, "s_black"),
                                     (0.0, -0.012, 0.005, -0.03, 0.16, "s_red"), (-0.006, -0.004, -0.01, -0.015, 0.13, "s_purple")):
        tube(m, [(dx, dy, 0.01), (tx, ty, h)], 0.004, col, seg=4)
    return m


def toothbrush(col):
    """Щётка ручкой вниз, головкой вверх; щетина смотрит к нам (-Y)."""
    m = Model()
    tube(m, [(0, 0, 0.0), (0, 0.002, 0.10), (0, 0.004, 0.16), (0, 0.0, 0.185)], 0.0055, col, seg=5)
    m.rbox(-0.006, 0.006, -0.004, 0.003, 0.17, 0.205, 0.002, col)
    m.rbox(-0.005, 0.005, -0.014, -0.004, 0.172, 0.202, 0.001, "s_white")
    return m


def soap_dish(dish="soap_red", bar="soap_bar", w=0.12, d=0.085):
    m = Model()
    m.rbox(-w / 2, w / 2, -d / 2, d / 2, 0.0, 0.006, 0.004, dish)
    for x0, x1, y0, y1 in ((-w / 2, w / 2, -d / 2, -d / 2 + 0.006), (-w / 2, w / 2, d / 2 - 0.006, d / 2),
                           (-w / 2, -w / 2 + 0.006, -d / 2, d / 2), (w / 2 - 0.006, w / 2, -d / 2, d / 2)):
        m.rbox(x0, x1, y0, y1, 0.0, 0.02, 0.002, dish)
    if bar:
        m.rbox(-0.04, 0.04, -0.025, 0.025, 0.006, 0.028, 0.009, bar)
    return m


def pill_box():
    m = Model()
    m.rbox(-0.045, 0.045, -0.015, 0.015, 0.0, 0.055, 0.002, "s_white", front="pills")
    return m


def cosmetic_bag():
    m = Model()
    m.rbox(-0.065, 0.065, -0.05, 0.05, 0.0, 0.09, 0.03, "s_black")
    tube(m, [(-0.06, -0.035, 0.085), (0.06, -0.035, 0.085)], 0.003, "s_grey", seg=4, caps=False)   # молния
    m.rbox(0.045, 0.055, -0.042, -0.036, 0.06, 0.084, 0.001, "s_chrome")                              # бегунок
    return m


# ---------------------------------------------------------------- мочалки, сетка
def loofah(reg, r, string_to, lumps=6):
    """Мочалка-«пион»: неровный шар из складок + верёвочка к крючку (string_to — от центра)."""
    m = Model()

    def f(t, a):
        k = 1 + 0.16 * math.sin(lumps * a + 3 * t) * math.sin(math.pi * t) + 0.08 * math.sin(3 * math.pi * t)
        rr = r * math.sin(math.pi * t) * k
        return (rr * math.cos(a), rr * math.sin(a), -r * 0.85 * math.cos(math.pi * t))
    revolve(m, f, 6, 10, reg)
    sx, sy, sz = string_to
    tube(m, [(0, 0, r * 0.8), (sx * 0.5, sy * 0.5, r * 0.8 + (sz - r * 0.8) * 0.55), (sx, sy, sz)], 0.0025, "s_white",
         seg=3, caps=False)
    return m


def net_bag():
    """Сетка-авоська с мочалками, висит на бортике нижнего яруса угловой полки."""
    m = Model()

    def f(t, a):
        # плоская сетка-тряпочка (фото 01, 02): широкая внизу, стянута у бортика полки, длиной ~0,3 м
        rr = (0.065 * math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.5) * (1 + 0.12 * math.sin(4 * a + 5 * t))
        return (rr * math.cos(a), rr * 0.3 * math.sin(a), -0.32 * (1 - t))
    revolve(m, f, 6, 8, "net_brown")
    tube(m, [(0, 0, 0.0), (0.0, 0.0, 0.03)], 0.003, "s_brown", seg=3, caps=False)
    return m


# ---------------------------------------------------------------- вещи на стиралке
def spray_bottle():
    """Пульверизатор: белая бутылка, синяя этикетка, красный курок."""
    m = Model()
    m.lathe([(0.0, 0.0, "s_grey", 0), (0.034, 0.0, "spray_white", 0), (0.036, 0.01, "spray_white", 0.03),
             (0.036, 0.15, "spray_white", 0.85), (0.022, 0.18, "spray_white", 1.0), (0.013, 0.19, "spray_white", 1.0)], 10,
            xf=S(1.0, 0.75))
    m.lathe([(0.013, 0.19, "s_red", 0), (0.017, 0.19, "s_red", 0), (0.017, 0.205, "s_red", 1), (0.0, 0.206, "s_red", 1)], 8)
    m.rbox(-0.013, 0.013, -0.065, 0.012, 0.205, 0.235, 0.005, "s_red")                    # голова
    m.rbox(-0.004, 0.004, -0.075, -0.064, 0.214, 0.226, 0.001, "s_black")                 # сопло
    m.rbox(-0.007, 0.007, -0.05, -0.04, 0.16, 0.206, 0.003, "s_red")                      # курок
    tube(m, [(0.0, 0.0, 0.19), (0.004, 0.006, 0.08), (0.0, 0.0, 0.01)], 0.002, "s_white", seg=3, caps=False)
    return m


def drying_basin():
    """Пластиковый таз-сушилка с прорезями по борту (прорези — в цвете борта)."""
    m = Model()
    m.lathe([(0.0, 0.0, "plastic", 0), (0.11, 0.0, "plastic", 0), (0.15, 0.10, "plastic", 1.0), (0.155, 0.105, "plastic", 1.0),
             (0.143, 0.105, "plastic", 1.0), (0.103, 0.01, "plastic", 0.1), (0.0, 0.01, "plastic", 0)], 12)
    return m


def wicker_basket():
    """Плетёная корзинка: витые стенки, внутри смотанный провод, коробочка, свёрток."""
    m = Model()
    w, d, h = 0.11, 0.10, 0.12
    top = rrect(-w / 2, w / 2, -d / 2, d / 2, 0.02, n=2)
    bot = rrect(-w / 2 + 0.01, w / 2 - 0.01, -d / 2 + 0.01, d / 2 - 0.01, 0.015, n=2)
    strip(m, top, h, bot, 0.0, "wicker", 1.0, 0.0, outward=True)
    strip(m, top, h, bot, 0.005, "wicker", 1.0, 0.0, outward=False)
    cap(m, bot, 0.006, "wicker", lambda x, y: (0.5 + x / w, 0.5 + y / d))
    tube(m, [(-0.03, -0.02, 0.07), (0.02, -0.03, 0.10), (0.035, 0.01, 0.08), (0.0, 0.03, 0.10), (-0.035, 0.0, 0.09),
             (-0.01, -0.025, 0.11), (0.03, -0.01, 0.13)], 0.004, "s_white", seg=4, caps=False)
    m.rbox(-0.01, 0.04, 0.005, 0.04, 0.05, 0.14, 0.003, "s_white", front="pills")
    tube(m, [(-0.02, 0.02, 0.06), (-0.03, 0.03, 0.15), (-0.015, 0.035, 0.19)], 0.003, "s_black", seg=4)
    return m


def rag():
    """Скомканная тряпка в тазу: неровный лист, двусторонний."""
    m = Model()
    n = 4
    pts = {}
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = -0.09 + 0.18 * i / n, -0.07 + 0.14 * j / n
            pts[i, j] = Vector((x + 0.01 * math.sin(j * 2.1), y + 0.01 * math.cos(i * 1.7),
                                0.012 + 0.018 * math.sin(i * 1.9 + 0.5) * math.cos(j * 1.3 + 0.2)))
    for i in range(n):
        for j in range(n):
            q = [pts[i, j], pts[i + 1, j], pts[i + 1, j + 1], pts[i, j + 1]]
            uvs = [(i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n)]
            m.face(q, "rag", uvs)
            m.face(q[::-1], "rag", uvs[::-1])
    return m


# ---------------------------------------------------------------- добавлено по фото 2026-12-09
def brush_holder():
    """Белая подставка с двумя стаканчиками для щёток (фото 01, нижний ярус над раковиной)."""
    m = Model()
    m.rbox(-0.085, 0.085, -0.04, 0.04, 0.0, 0.02, 0.012, "s_white")
    for x in (-0.045, 0.045):
        m.lathe([(0.0, 0.02, "cup_white", 0), (0.024, 0.02, "cup_white", 0), (0.03, 0.10, "cup_white", 1.0),
                 (0.026, 0.10, "s_grey", 1.0), (0.020, 0.03, "s_grey", 0.0), (0.0, 0.03, "s_grey", 0.0)], 10, xf=T(x, 0, 0))
    return m


def open_box(reg, w, d, h, inside="s_black"):
    """Открытая коробочка (стенки с двух сторон, дно) и тряпьё внутри."""
    m = Model()
    top = rrect(-w / 2, w / 2, -d / 2, d / 2, 0.01, n=2)
    strip(m, top, h, top, 0.0, reg, 1.0, 0.0, outward=True)
    strip(m, top, h, top, 0.004, reg, 1.0, 0.0, outward=False)
    cap(m, top, 0.004, reg, lambda x, y: (0.5 + x / w, 0.5 + y / d))
    m.rbox(-w / 2 + 0.01, w / 2 - 0.01, -d / 2 + 0.01, d / 2 - 0.01, 0.004, h * 0.8, 0.02, inside)
    tube(m, [(-0.02, 0.0, h * 0.8), (0.0, -0.02, h + 0.04), (0.02, 0.01, h + 0.07)], 0.003, "s_black", seg=4)
    return m


def wipes_pack():
    m = Model()
    m.rbox(-0.055, 0.055, -0.035, 0.035, 0.0, 0.045, 0.015, "wipes", front="wipes", top="wipes")
    return m


def small_box():
    m = Model()
    m.rbox(-0.03, 0.03, -0.025, 0.025, 0.0, 0.09, 0.002, "cardboard", front="cardboard")
    return m


def scrub_brush():
    """Щётка-«утюжок»: чёрная колодка, рыжая щетина снизу (фото 01, лежит на раковине у смесителя)."""
    m = Model()
    m.rbox(-0.08, 0.08, -0.025, 0.025, 0.012, 0.035, 0.008, "s_black")
    m.rbox(-0.075, 0.075, -0.022, 0.022, 0.0, 0.012, 0.003, "s_orange")
    return m


def bucket(label, inner, r0, r1, h, handle=True):
    m = cup(label, r0, r1, h, 0.004, 12, inner)
    if handle:
        tube(m, [(-r1, 0, h - 0.02), (-r1 * 0.7, 0, h + 0.06), (0, 0, h + 0.09), (r1 * 0.7, 0, h + 0.06), (r1, 0, h - 0.02)],
             0.003, "s_grey", seg=3, caps=False)
    return m


def plunger():
    """Вантуз: чёрная резиновая чаша, деревянная ручка (фото 04, на полу у корзины)."""
    m = Model()
    m.lathe([(0.065, 0.0, "s_black", 0), (0.06, 0.04, "s_black", 0.5), (0.03, 0.07, "s_black", 1.0),
             (0.012, 0.075, "s_black", 1.0)], 10)
    tube(m, [(0.0, 0.0, 0.07), (0.0, 0.0, 0.52)], 0.012, "s_brown", seg=6)
    return m


# ---------------------------------------------------------------- список моделей
ITEMS = {
    "bt_can_red": lambda: spray_can("can_red", "s_white", 0.026, 0.19),
    "bt_can_plum": lambda: spray_can("can_plum", "s_gold", 0.027, 0.20),
    "bt_can_gold": lambda: spray_can("can_gold", "s_gold", 0.026, 0.18),
    "bt_can_black": lambda: spray_can("can_black", "s_black", 0.023, 0.16),
    "bt_can_foam": lambda: spray_can("can_black2", "s_black", 0.033, 0.17),
    "bt_shampoo_navy": lambda: bottle("bottle_navy", "s_navy", 0.034, 0.20),
    "bt_gel_red": lambda: bottle("bottle_red", "s_white", 0.03, 0.17, 0.65),
    "bt_bottle_teal": lambda: bottle("bottle_teal", "s_teal", 0.026, 0.14, 0.8, flip=False),
    "bt_soap_pump": lambda: pump_bottle("pump_white"),
    "bt_cream_tube": lambda: tube_standing("tube_white", "s_white"),
    "bt_toothpaste": lambda: tube_lying("tube_paste", "s_red"),
    "bt_cream_jar": lambda: jar("jar_cream", "s_white", 0.035, 0.04),
    "bt_cream_tub": lambda: jar("jar_cream", "s_white", 0.05, 0.10, 0.02),
    "bt_cream_jar_pink": lambda: jar("jar_pink", "s_pink", 0.028, 0.04),
    "bt_glass_jar": lambda: cup("glass", 0.036, 0.04, 0.10, 0.003, 10, "glass"),
    "bt_hairspray_white": lambda: spray_can("can_white", "s_gold", 0.03, 0.23),
    "bt_brush_holder": brush_holder,
    "bt_mug_black": lambda: mug("mug_black", 0.04, 0.10),
    "bt_wipes_pack": wipes_pack,
    "bt_small_box": small_box,
    "bt_perforated_box": lambda: open_box("perforated", 0.12, 0.09, 0.20),
    "bt_scrub_brush": scrub_brush,
    "bt_soap_dish_mint": lambda: soap_dish("s_mint", "soap_bar", 0.12, 0.08),
    "bt_trash_bin": lambda: bucket("cup_white", "s_grey", 0.10, 0.12, 0.28, handle=False),
    "bt_bucket_blue": lambda: bucket("blue_bucket", "s_navy", 0.10, 0.12, 0.24),
    "bt_plunger": plunger,
    "bt_cleaner_bottle": lambda: bottle("bottle_blue", "s_white", 0.045, 0.26, 0.7, flip=False),
    "bt_cup_mint": lambda: cup("cup_mint"),
    "bt_mug_picture": lambda: mug("mug_pic"),
    "bt_mug_blue": lambda: mug("mug_blue", 0.038, 0.09),
    "bt_wine_glass": wine_glass,
    "bt_candle_glass": candle_glass,
    "bt_pen_cup": pen_cup,
    "bt_toothbrush_blue": lambda: toothbrush("s_blue"),
    "bt_toothbrush_mint": lambda: toothbrush("s_mint"),
    "bt_toothbrush_pink": lambda: toothbrush("s_pink"),
    "bt_toothbrush_yellow": lambda: toothbrush("s_yellow"),
    "bt_toothbrush_red": lambda: toothbrush("s_red"),
    "bt_soap_dish_white": lambda: soap_dish("s_white", "soap_bar", 0.11, 0.075),
    "bt_soap_dish_red": lambda: soap_dish("soap_red", None, 0.13, 0.09),
    "bt_pill_box": pill_box,
    "bt_cosmetic_bag": cosmetic_bag,
    "bt_loofah_white": lambda: loofah("loofah_white", 0.065, (0.03, 0.035, 0.16)),
    "bt_loofah_pink": lambda: loofah("loofah_pink", 0.055, (-0.045, 0.04, 0.12)),
    "bt_net_bag": net_bag,
    "bt_spray_bottle": spray_bottle,
    "bt_drying_basin": drying_basin,
    "bt_wicker_basket": wicker_basket,
    "bt_rag": rag,
}

# рамки: начало и поворот по Y узла в Godot (те же, что у полок/стиралки/крючка/таза)
FRAMES = {
    "corner": ((-10.45, 8.40, -0.71), 0), "sink": ((-9.40, 8.40, -0.71), 0), "wood": ((-8.70, 8.40, 1.34), 180),
    "hook": ((-10.45, 8.40, 0.05), 90), "basin": ((-10.12, 8.40, 1.07), 0), "door": ((-8.70, 8.40, -0.71), -90),
}
Z1, Z2, Z3 = 0.956, 1.166, 1.376                   # ярусы угловой полки
S1, S2 = 0.916, 1.096                              # ярусы полочки над раковиной
WS, WT, SK = 1.10, 0.85, 0.82                      # деревянная полка, крышка стиралки, край раковины

# Порядок и места — по фото 01–04 (2026-12-09, сверка с референсами). В угловой рамке x — вдоль стены
# с раковиной, -y — вдоль стены за ванной; в рамке «wood» x — от угла у двери вдоль стены со стиралкой.
PLACES = [
    # угловая полка (фото 02, слева направо): белый лак, красный, бордовый, золотой баллончики
    ("CornerShelf", "HairsprayWhite", "bt_hairspray_white", "corner", (0.035, -0.20, Z3), (0, 0, 10)),
    ("CornerShelf", "CanRed", "bt_can_red", "corner", (0.075, -0.14, Z3), (0, 0, 20)),
    ("CornerShelf", "CanPlum", "bt_can_plum", "corner", (0.12, -0.09, Z3), (0, 0, -30)),
    ("CornerShelf", "CanGold", "bt_can_gold", "corner", (0.175, -0.04, Z3), (0, 0, 60)),
    # средний ярус: пластиковая мыльница-миска, пустая стеклянная банка, коробочка
    ("CornerShelf", "SoapDish", "bt_soap_dish_white", "corner", (0.05, -0.17, Z2), (0, 0, -40)),
    ("CornerShelf", "GlassJar", "bt_glass_jar", "corner", (0.12, -0.09, Z2), (0, 0, 0)),
    ("CornerShelf", "SmallBox", "bt_small_box", "corner", (0.185, -0.035, Z2), (0, 0, 35)),
    # нижний ярус: шампунь с жёлтой этикеткой, белый тюбик, дозатор, красная бутылка
    ("CornerShelf", "Shampoo", "bt_shampoo_navy", "corner", (0.035, -0.19, Z1), (0, 0, -10)),
    ("CornerShelf", "CreamTube", "bt_cream_tube", "corner", (0.075, -0.135, Z1), (0, 0, 25)),
    ("CornerShelf", "SoapPump", "bt_soap_pump", "corner", (0.115, -0.085, Z1), (0, 0, -20)),
    ("CornerShelf", "Gel", "bt_gel_red", "corner", (0.17, -0.04, Z1), (0, 0, 40)),
    ("CornerShelf", "NetBag", "bt_net_bag", "corner", (0.10, -0.245, Z1 + 0.035), (0, 0, 0)),
    # полочка над раковиной (фото 01): внизу подставка с двумя стаканчиками и щётками, паста спереди слева
    ("SinkShelf", "BrushHolder", "bt_brush_holder", "sink", (0.0, -0.06, S1), (0, 0, 0)),
    ("SinkShelf", "BrushBlue", "bt_toothbrush_blue", "sink", (-0.05, -0.055, S1 + 0.03), (-8, 12, 0)),
    ("SinkShelf", "BrushMint", "bt_toothbrush_mint", "sink", (-0.04, -0.066, S1 + 0.03), (12, -6, 30)),
    ("SinkShelf", "BrushYellow", "bt_toothbrush_yellow", "sink", (0.04, -0.056, S1 + 0.03), (6, 12, 10)),
    ("SinkShelf", "BrushRed", "bt_toothbrush_red", "sink", (0.05, -0.064, S1 + 0.03), (10, -12, -25)),
    ("SinkShelf", "BrushPink", "bt_toothbrush_pink", "sink", (0.045, -0.05, S1 + 0.03), (-6, 4, -40)),
    ("SinkShelf", "Toothpaste", "bt_toothpaste", "sink", (-0.06, -0.112, S1), (0, 0, 12)),
    # верх: чёрный баллончик, тёмный баллончик, белый тюбик на крышке, розовая баночка, большой чёрный
    ("SinkShelf", "CanBlack1", "bt_can_black", "sink", (-0.13, -0.06, S2), (0, 0, 30)),
    ("SinkShelf", "CanBlack2", "bt_can_black", "sink", (-0.085, -0.065, S2), (0, 0, -50)),
    ("SinkShelf", "CreamTube", "bt_cream_tube", "sink", (-0.03, -0.07, S2), (0, 0, -15)),
    ("SinkShelf", "CreamJarPink", "bt_cream_jar_pink", "sink", (0.03, -0.06, S2), (0, 0, 0)),
    ("SinkShelf", "CanFoam", "bt_can_foam", "sink", (0.115, -0.06, S2), (0, 0, 15)),
    # раковина (фото 01): мятная мыльница слева, белая с мылом справа, щётка у смесителя; под ней мусорка и ведро
    ("Sink", "SoapDishMint", "bt_soap_dish_mint", "sink", (-0.175, -0.065, SK), (0, 0, 20)),
    ("Sink", "SoapDishWhite", "bt_soap_dish_white", "sink", (0.165, -0.06, SK), (0, 0, -6)),
    ("Sink", "ScrubBrush", "bt_scrub_brush", "sink", (-0.06, -0.045, SK + 0.004), (0, 0, 14)),
    ("Sink", "TrashBin", "bt_trash_bin", "sink", (-0.15, -0.20, 0.0), (0, 0, 0)),
    ("Sink", "BucketBlue", "bt_bucket_blue", "sink", (0.15, -0.17, 0.0), (0, 0, 30)),
    # деревянная полка над стиралкой (фото 03), слева направо от угла у двери
    ("WoodShelf", "CosmeticBag", "bt_cosmetic_bag", "wood", (0.085, -0.075, WS), (0, 0, 8)),
    ("WoodShelf", "Candle", "bt_candle_glass", "wood", (0.05, -0.16, WS), (0, 0, 0)),
    ("WoodShelf", "SoapDishRed", "bt_soap_dish_red", "wood", (0.195, -0.155, WS), (0, 0, -12)),
    ("WoodShelf", "SmallBox", "bt_small_box", "wood", (0.19, -0.045, WS), (0, 0, 5)),
    ("WoodShelf", "CreamJar", "bt_cream_jar", "wood", (0.255, -0.075, WS), (0, 0, 20)),
    ("WoodShelf", "CupTeal", "bt_cup_mint", "wood", (0.30, -0.03, WS), (0, 0, 0)),
    ("WoodShelf", "MugPicture", "bt_mug_picture", "wood", (0.335, -0.115, WS), (0, 0, -35)),
    ("WoodShelf", "MugBlue", "bt_mug_blue", "wood", (0.395, -0.05, WS), (0, 0, 120)),
    ("WoodShelf", "SoapPump", "bt_soap_pump", "wood", (0.45, -0.035, WS), (0, 0, 30)),
    ("WoodShelf", "PillBox", "bt_pill_box", "wood", (0.455, -0.14, WS), (0, 0, -10)),
    ("WoodShelf", "CanBlack", "bt_can_black", "wood", (0.51, -0.04, WS), (0, 0, 0)),
    ("WoodShelf", "WineGlass", "bt_wine_glass", "wood", (0.55, -0.125, WS), (0, 0, 0)),
    ("WoodShelf", "MugBlack", "bt_mug_black", "wood", (0.605, -0.065, WS), (0, 0, 70)),
    ("WoodShelf", "WipesPack", "bt_wipes_pack", "wood", (0.625, -0.16, WS), (0, 0, 4)),
    ("WoodShelf", "CreamTub", "bt_cream_tub", "wood", (0.715, -0.125, WS), (0, 0, 20)),
    ("WoodShelf", "PenCup", "bt_pen_cup", "wood", (0.72, -0.035, WS), (0, 0, 0)),
    # крышка стиралки (фото 03): таз-сушилка спереди у двери, за ним корзинка, пульверизатор, коробочка с дырками
    ("Washer", "DryingBasin", "bt_drying_basin", "wood", (0.175, -0.28, WT), (0, 8, 0)),
    ("Washer", "WickerBasket", "bt_wicker_basket", "wood", (0.24, -0.075, WT), (0, 0, 8)),
    ("Washer", "SprayBottle", "bt_spray_bottle", "wood", (0.37, -0.10, WT), (0, 0, -25)),
    ("Washer", "PerforatedBox", "bt_perforated_box", "wood", (0.52, -0.11, WT), (0, 0, -6)),
    # крючок над ванной
    ("Hook", "LoofahWhite", "bt_loofah_white", "hook", (-0.03, -0.07, 0.97), (0, 0, 0)),
    ("Hook", "LoofahPink", "bt_loofah_pink", "hook", (0.045, -0.075, 1.01), (0, 0, 0)),
    # таз на вёдрах
    ("Basin", "Rag", "bt_rag", "basin", (0.0, 0.0, 0.435), (0, 0, 25)),
    # пол у корзины для белья (фото 04): синяя бутылка и вантуз
    ("Floor", "CleanerBottle", "bt_cleaner_bottle", "door", (0.50, -0.10, 0.0), (0, 0, 30)),
    ("Floor", "Plunger", "bt_plunger", "door", (0.60, -0.07, 0.0), (10, 0, 0)),
]

B2G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))    # оси Blender → Godot


def godot_local(pos, eul):
    mb = T(*pos) @ Euler([math.radians(a) for a in eul], "XYZ").to_matrix().to_4x4()
    mg = B2G @ mb @ B2G.inverted()
    return [list(mg[i][:3]) for i in range(3)], [mg[0][3], mg[1][3], mg[2][3]]


def material():
    mt = bpy.data.materials.get("BtSmalls") or bpy.data.materials.new("BtSmalls")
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


def camel(fname):
    return "Bt" + "".join(p.capitalize() for p in fname[3:].split("_"))


def build():
    sc = bpy.data.scenes.get("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("BathroomSmalls")
    if not col:
        col = bpy.data.collections.new("BathroomSmalls")
        sc.collection.children.link(col)
    report = []
    for i, (fname, fn) in enumerate(ITEMS.items()):
        vis = camel(fname) + "_nocol"
        remove(vis)
        me = fn().finish(vis, sharp=50)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        report.append(f"{fname}: {tris(me)}")
        for o in sc.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        ob.location = ((i % 10) * 0.25, 9.0 + (i // 10) * 0.25, 0)
    places = []
    for grp, name, model, frame, pos, eul in PLACES:
        basis, origin = godot_local(pos, eul)
        o, ry = FRAMES[frame]
        places.append({"group": grp, "name": name, "model": model, "frame_origin": list(o), "frame_rot": ry,
                       "basis": basis, "origin": origin})
    json.dump(places, open(os.path.join(ROOT, "blender", "bathroom_smalls_places.json"), "w", encoding="utf-8"), indent=1)
    print(", ".join(report))
    print("всего треугольников:", sum(int(r.split(": ")[1]) for r in report))


if __name__ == "__main__":
    build()
