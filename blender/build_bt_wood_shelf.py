"""Полка над стиралкой и всё, что на ней, — заново по фото автора 2026-12-14 (полка крупно)
и docs/references/bathroom/03_washer_shelf.webp (полка целиком над стиралкой).

Полка: доска ЛДСП «светлая сосна» 78 × 20 см, толщина 22 мм, верх на 1,18 м (по фото: пульверизатор на стиралке почти
упирается в полку, просвет над крышкой стиралки ~30 см; поднято 2026-12-14), от угла у двери
вдоль стены; под ней два серых уголка-кронштейна с саморезами. Кромка в сколах, на доске круги от кружек.
Вещи (каждая отдельной моделью bt_ws_*, начало — в центре дна, перед смотрит в -Y), слева (угол) направо:
  сзади: чёрная нейлоновая косметичка, на ней серая тряпка (свисает влево), за ней голубая коробка;
         крафтовая коробка; белая пиала с бирюзовой мыльницей; голубая кружка, в ней светло-жёлтая бутылка
         и чёрная бритва; прозрачная бутылка с зелёной крышкой; чёрный и серый баллончики; белые бумаги;
         оранжевый стакан с картонкой, кистью, розовым спонжем, ножницами, карандашами и белым «яйцом»;
  середина: свеча в стекле (красный воск); коричневая жестянка; на красной щётке-массажёре — белая баночка
         крема; жёлтая кружка с рисунком; открытая коробка таблеток с мятыми блистерами; бокал с водой;
         чёрная кружка; большая белая банка Farmona с маленькой чёрной щёточкой на крышке;
  спереди: чёрные заколки; красный прозрачный лист (свешивается) с ситечком; пакетики; леопардовая заколка;
         стеклянный шарик; LED-лампочка лёжа цоколем к нам; прозрачный пакетик с бело-голубыми штучками.

Сборщик меша и экспорт — из build_bt_corner_shelf.py; текстуры — build_bt_wood_shelf_tex.py (запустить первым).
Оси Blender: X = X Godot, -Y = +Z Godot, Z — вверх. Рамка полки — угол у двери на уровне пола: x — вдоль стены,
-y — от стены. Узел в Godot: Bathroom/Decor/WoodShelf (-8.70, 8.40, 1.34), поворот 180°.
После сборки пишется blender/bt_wood_shelf_places.json — по нему вещи ставятся в Bathroom/Smalls/WoodShelf.

Запуск в живом Blender через Blender MCP:
    g = {"__name__": "bt_ws"}; exec(open(r"<проект>/blender/build_bt_wood_shelf.py", encoding="utf-8").read(), g)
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
cs["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bt_wood_shelf_atlas.json"), encoding="utf-8"))
cs["REG"] = cs["ATLAS"]["items"]["regions"]
cs["MATS"] = {
    "plastic": ("BtWsPlastic", "bt_ws_items.png", 0.0, 0.5, None, False, None),
    "matte": ("BtWsMatte", "bt_ws_items.png", 0.0, 0.92, None, False, None),
    "cloth": ("BtWsCloth", "bt_ws_items.png", 0.0, 1.0, None, True, None),
    "paint": ("BtWsPaint", "bt_ws_items.png", 0.15, 0.35, None, False, None),
    "glass": ("BtWsGlass", "bt_cs_glass.png", 0.0, 0.08, "BLEND", False, None),
    "water": ("BtWsWater", None, 0.0, 0.1, "BLEND", False, (0.80, 0.82, 0.68, 0.62)),
    # бокал плотнее стекла свечи: тонкое прозрачное стекло в тёмной ванной иначе пропадает (просьба автора 2026-12-14)
    "flute": ("BtWsFlute", None, 0.0, 0.12, "BLEND", False, (0.6, 0.67, 0.65, 0.3)),
    "red_sheet": ("BtWsRedSheet", "bt_ws_items.png", 0.0, 0.3, None, True, None),
}
M, T, rot, tris, export, camel = (cs[k] for k in ("M", "T", "rot", "tris", "export", "camel"))
MODELS = cs["MODELS"]
FRAME = (-8.70, 8.40, 1.34)
FRAME_ROT = 180.0
L, D, WS, TH = 0.78, 0.20, 1.18, 0.022              # длина, глубина, верх, толщина доски
I4 = Matrix.Identity(4)


def tilt(rz, rx=0.0, ry=0.0):
    return rot("X", rx) @ rot("Y", ry) @ rot("Z", rz)


# ---------------------------------------------------------------- помощники
def slab(m, rx, ry, h, top, side, mat="plastic", n=28, bev=0.003, xf=I4, bottom=None, wob=None):
    """Плоская овальная вещь: овал rx × ry, высота h, скруглённые края; верх — регион с плоской развёрткой."""
    def ring(s, z):
        pts = []
        for j in range(n):
            a = 2 * math.pi * j / n
            k = wob(a) if wob else 1.0
            pts.append((rx * s * k * math.cos(a), ry * s * k * math.sin(a), z))
        return pts
    bx = min(bev / max(rx, 1e-6), 0.3)
    rings = [ring(1 - bx, 0.0), ring(1.0, bev), ring(1.0, h - bev), ring(1 - bx, h)]
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            m.face([xf @ Vector(r0[j]), xf @ Vector(r0[k]), xf @ Vector(r1[k]), xf @ Vector(r1[j])],
                   [(j / n, 0), ((j + 1) / n, 0), ((j + 1) / n, 1), (j / n, 1)], mat, side)
    m.face([xf @ Vector(p) for p in rings[-1]], [(0.5 + p[0] / (2 * rx), 0.5 + p[1] / (2 * ry)) for p in rings[-1]], mat, top)
    m.face([xf @ Vector(p) for p in rings[0][::-1]], [(0.5, 0.5)] * n, mat, bottom or side)


def disc(m, r, z, reg, mat="plastic", n=24, xf=I4):
    pts = [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for j in range(n)]
    m.face([xf @ Vector(p) for p in pts], [(0.5 + p[0] / (2 * r), 0.5 + p[1] / (2 * r)) for p in pts], mat, reg)


def cup(m, r0, r1, h, wall, out_reg, in_reg, rim_reg, mat="plastic", seg=20, xf=I4, out_t=(0.0, 1.0)):
    m.lathe([(0.0, 0.0, rim_reg, 0), (r0 * 0.92, 0.0, rim_reg, 0), (r0, 0.004, out_reg, out_t[0]),
             (r1, h - 0.002, out_reg, out_t[1]), (r1 - 0.0008, h, rim_reg, 0), (r1 - wall + 0.0006, h, rim_reg, 0),
             (r1 - wall, h - 0.003, in_reg, 0), (r0 - wall, wall + 0.002, in_reg, 1), (0.0, wall + 0.002, in_reg, 1)],
            seg, mat, xf=xf)


def handle(m, r, h, reg, mat="plastic", t=0.006):
    """Ручка кружки сбоку (+X): дуга-«ухо»."""
    pts = [(r - 0.002, 0.0, h * 0.82)]
    for k in range(9):
        a = math.pi / 2 - math.pi * k / 8
        pts.append((r + 0.004 + 0.022 * math.cos(a), 0.0, h * 0.5 + h * 0.3 * math.sin(a)))
    pts.append((r - 0.002, 0.0, h * 0.2))
    m.tube(pts, t, mat, reg, seg=6, caps=False)


# ---------------------------------------------------------------- доска и кронштейны
def board():
    m = M()
    z0, z1 = WS - TH, WS
    tuv = lambda x, y: (x / L, 1.0 + y / D)
    m.face([(0, -D, z1), (L, -D, z1), (L, 0, z1), (0, 0, z1)], [tuv(0, -D), tuv(L, -D), tuv(L, 0), tuv(0, 0)], "matte", "board_top")
    m.face([(0, 0, z0), (L, 0, z0), (L, -D, z0), (0, -D, z0)], [(0, 1), (1, 1), (1, 0), (0, 0)], "matte", "board_bottom")
    m.face([(0, -D, z0), (L, -D, z0), (L, -D, z1), (0, -D, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], "matte", "board_edge")
    m.face([(L, -D, z0), (L, 0, z0), (L, 0, z1), (L, -D, z1)], [(0, 0), (0.25, 0), (0.25, 1), (0, 1)], "matte", "board_edge")
    m.face([(0, 0, z0), (0, -D, z0), (0, -D, z1), (0, 0, z1)], [(0, 0), (0.25, 0), (0.25, 1), (0, 1)], "matte", "board_edge")
    for x in (0.12, L - 0.12):                                       # уголки: полка под доской, стойка по стене, ребро
        m.rbox(x - 0.01, x + 0.01, -0.15, 0.0, z0 - 0.003, z0, 0.0005, "paint", "grey")
        m.rbox(x - 0.01, x + 0.01, -0.003, 0.0, z0 - 0.15, z0, 0.0005, "paint", "grey")
        m.tube([(x, -0.003, z0 - 0.1), (x, -0.1, z0 - 0.003)], 0.0025, "paint", "grey", seg=5)
        for zz in (z0 - 0.04, z0 - 0.12):
            m.lathe([(0.0035, 0.0, "silver", 0), (0.0035, 0.0012, "silver", 0), (0.0, 0.0018, "silver", 0)], 8, "paint",
                    xf=T(x, -0.003, zz) @ rot("X", 90))
        for yy in (-0.05, -0.12):
            m.lathe([(0.0035, 0.0, "silver", 0), (0.0035, 0.0012, "silver", 0), (0.0, 0.0018, "silver", 0)], 8, "paint",
                    xf=T(x, yy, z0 - 0.003) @ rot("X", 180))
    return m


# ---------------------------------------------------------------- левая часть
def bag():
    """Чёрная нейлоновая косметичка: мягкая, бока продавлены; молния сверху."""
    m = M()
    wob = lambda a, z: 1.0 + 0.04 * math.sin(3 * a + z * 25) + 0.025 * math.sin(7 * a + 1.0)
    prof = [(0.0, 0.0, "bag", 0), (0.9, 0.0, "bag", 0.0), (0.98, 0.012, "bag", 0.1), (1.02, 0.05, "bag", 0.35),
            (1.0, 0.10, "bag", 0.6), (0.94, 0.135, "bag", 0.8), (0.78, 0.155, "bag", 0.92), (0.45, 0.163, "bag", 0.98),
            (0.0, 0.165, "bag", 1.0)]
    m.lathe(prof, 24, "matte", sx=0.098, sy=0.052, wob=wob)
    m.rbox(0.06, 0.072, -0.004, 0.004, 0.146, 0.168, 0.002, "paint", "silver")        # бегунок молнии
    return m


def bag_cloth():
    """Серая трикотажная тряпка: лежит на косметичке и свисает с левого края до доски."""
    m = M()
    # профиль по X: поверх косметички и вниз по её левому боку до доски
    path = [(0.035, 0.168), (0.0, 0.170), (-0.04, 0.167), (-0.07, 0.160), (-0.088, 0.145), (-0.100, 0.115),
            (-0.106, 0.075), (-0.110, 0.035), (-0.116, 0.004)]
    nk = 6
    grid = []
    for i, (x, z) in enumerate(path):
        col = []
        for k in range(nk):
            v = k / (nk - 1)
            y = -0.046 + 0.092 * v
            fold = 0.006 * math.sin(i * 1.7 + v * 5.0) + 0.004 * math.sin(v * 13.0)
            out = 0.004 + (0.006 if i >= 4 else 0.0)
            col.append(Vector((x - (out + fold if i >= 4 else 0.0), y, z + (out + fold if i < 4 else 0.0))))
        grid.append(col)
    m.sheet(grid, "cloth", "cloth", None)
    return m


def box_blue():
    m = M()
    m.rbox(-0.05, 0.05, -0.03, 0.03, 0.0, 0.18, 0.003, "plastic", "blue_light")
    m.rbox(-0.052, 0.052, -0.032, 0.032, 0.165, 0.182, 0.002, "plastic", "blue_light")          # крышка
    return m


def candle():
    """Свеча в толстом стакане: красный воск, ямка у фитиля, стекло с налётом."""
    m = M()
    r, h = 0.052, 0.095
    m.lathe([(0.0, 0.0, "wax_red", 0), (r - 0.006, 0.0, "wax_red", 0), (r - 0.004, 0.006, "wax_red", 0),
             (r - 0.004, 0.066, "wax_red", 0), (r - 0.012, 0.068, "wax_red", 0)], 24, "matte")
    disc(m, r - 0.012, 0.0668, "candle_wax", "matte")
    m.tube([(0.0, 0.0, 0.062), (0.0005, 0.0, 0.07)], 0.0012, "matte", "black", seg=4)
    m.lathe([(0.0, 0.0, None, 0), (r - 0.002, 0.0, None, 0.02), (r, 0.003, None, 0.05), (r, h - 0.002, None, 0.95),
             (r - 0.001, h, None, 1), (r - 0.0035, h, None, 1), (r - 0.0035, 0.009, None, 0.1), (0.0, 0.009, None, 0.1)],
            24, "glass")
    return m


def hair_clips():
    """Две чёрные заколки-«крабики»."""
    m = M()
    for (x, y, a) in ((0.0, 0.0, 15), (0.022, -0.01, -30)):
        xf = T(x, y, 0) @ rot("Z", a)
        m.rbox(-0.016, 0.016, -0.005, 0.005, 0.0, 0.006, 0.002, "plastic", "black", xf=xf)
        for k in range(5):
            xx = -0.012 + k * 0.006
            m.rbox(xx - 0.0012, xx + 0.0012, -0.011, -0.004, 0.0, 0.004, 0.0005, "plastic", "black", xf=xf)
        m.tube([(-0.01, 0.004, 0.006), (0.0, 0.009, 0.012), (0.01, 0.004, 0.006)], 0.0015, "plastic", "dark_grey", seg=4, xf=xf)
    return m


def kraft_box():
    m = M()
    m.rbox(-0.045, 0.045, -0.025, 0.025, 0.0, 0.15, 0.0015, "matte", "kraft")
    m.rbox(-0.044, 0.044, -0.004, 0.004, 0.149, 0.152, 0.0005, "matte", "kraft_sw")          # клапан
    return m


def tin_brown():
    m = M()
    r = 0.028
    m.lathe([(0.0, 0.0, "brown", 0), (r, 0.0, "brown", 0), (r, 0.035, "brown", 0), (r * 1.02, 0.036, "brown", 0),
             (r * 1.02, 0.046, "brown", 0), (r, 0.047, "brown", 0)], 20, "paint")
    disc(m, r, 0.047, "tin_top", "paint")
    return m


def brush_red():
    """Красная резиновая щётка-массажёр: овал с шипиками, бортик."""
    m = M()
    slab(m, 0.072, 0.043, 0.014, "brush_red", "red", "matte", n=28, bev=0.004)
    pts = [(0.072 * math.cos(2 * math.pi * j / 28), 0.043 * math.sin(2 * math.pi * j / 28), 0.0135) for j in range(29)]
    m.tube(pts, 0.0022, "matte", "red", seg=5, caps=False)
    return m


def cream_jar():
    """Белая баночка крема: картинка на крышке, этикетка сбоку."""
    m = M()
    r = 0.029
    m.lathe([(0.0, 0.0, "white", 0), (r * 0.94, 0.0, "white", 0), (r, 0.003, "jar_label", 0), (r, 0.024, "jar_label", 1),
             (r * 0.97, 0.025, "white", 0)], 22, "plastic")
    m.lathe([(r * 1.02, 0.023, "white", 0), (r * 1.03, 0.025, "white", 0), (r * 1.03, 0.037, "white", 0),
             (r * 1.0, 0.0385, "white", 0)], 22, "plastic")
    disc(m, r, 0.0385, "jar_lid", "plastic")
    return m


def bowl_white():
    m = M()
    cup(m, 0.026, 0.037, 0.05, 0.004, "white", "white_dirty", "white")
    return m


def soapbox_teal():
    """Бирюзовая мыльница-коробочка с рёбрами (стоит в пиале на боку)."""
    m = M()
    m.rbox(-0.048, 0.048, -0.032, 0.032, 0.0, 0.02, 0.008, "plastic", "teal_ridges", segs=2)
    m.rbox(-0.049, 0.049, -0.033, 0.033, 0.02, 0.04, 0.008, "plastic", "teal_ridges", segs=2)
    m.rbox(-0.05, 0.05, -0.0335, 0.0335, 0.018, 0.022, 0.001, "plastic", "teal_dark")
    return m


def mug(r, h, reg, inner, hreg):
    m = M()
    cup(m, r * 0.95, r, h, 0.004, reg, inner, inner, seg=22)
    handle(m, r, h, hreg)
    return m


def yellow_bottle():
    m = M()
    r, h = 0.024, 0.15
    m.lathe([(0.0, 0.0, "beige", 0), (r * 0.9, 0.0, "beige", 0), (r, 0.004, "yellow_bottle", 0),
             (r, h * 0.82, "yellow_bottle", 0.95), (r * 0.8, h * 0.92, "beige", 0), (0.012, h, "beige", 0),
             (0.012, h + 0.012, "white", 0), (0.0, h + 0.013, "white", 0)], 18, "plastic")
    return m


def razor_black():
    m = M()
    m.tube([(0, 0, 0.0), (0, 0.002, 0.06), (0, 0.004, 0.11), (0, 0.0, 0.125)], 0.0055, "plastic", "black", seg=6)
    m.rbox(-0.02, 0.02, -0.006, 0.004, 0.124, 0.136, 0.002, "plastic", "black")
    m.rbox(-0.018, 0.018, -0.0065, -0.005, 0.126, 0.134, 0.0005, "plastic", "silver")
    return m


def bottle_green():
    """Прозрачно-мутная бутылка с зелёной этикеткой и зелёной крышкой."""
    m = M()
    r, h = 0.026, 0.13
    m.lathe([(0.0, 0.0, "frost", 0), (r * 0.9, 0.0, "frost", 0), (r, 0.005, "frost", 0), (r, 0.03, "green_label", 0),
             (r, 0.085, "green_label", 1), (r, h * 0.8, "frost", 0), (r * 0.7, h * 0.92, "frost", 0),
             (0.0115, h, "frost", 0), (0.0, h, "frost", 0)], 20, "plastic")
    m.lathe([(0.0125, h - 0.001, "green", 0), (0.013, h + 0.02, "green", 0), (0.012, h + 0.022, "green", 0),
             (0.0, h + 0.022, "green", 0)], 14, "plastic")
    return m


def spray_can(label, cap_reg, r=0.024, h=0.16, nozzle="black"):
    m = M()
    m.lathe([(0.0, 0.002, "silver", 0), (r * 0.9, 0.0, "silver", 0), (r, 0.004, label, 0), (r, h * 0.88, label, 1),
             (r * 0.82, h * 0.95, "silver", 0), (r * 0.5, h, "silver", 0), (0.0, h, "silver", 0)], 20, "paint")
    m.lathe([(r * 0.82, h * 0.94, cap_reg, 0), (r * 0.85, h + 0.01, cap_reg, 0), (r * 0.62, h + 0.035, cap_reg, 0),
             (r * 0.45, h + 0.045, cap_reg, 0), (0.0, h + 0.046, cap_reg, 0)], 16, "plastic")
    m.rbox(-0.004, 0.004, -r * 0.8, -r * 0.3, h + 0.025, h + 0.036, 0.001, "plastic", nozzle)
    return m


def medbox():
    """Открытая коробка таблеток: стенки, дно, задняя крышка откинута вверх."""
    m = M()
    w, d, h, t = 0.04, 0.0225, 0.068, 0.0012
    m.rbox(-w, w, -d, d, 0.0, t, 0.0, "matte", "medbox")
    m.rbox(-w, w, -d, -d + t, 0.0, h, 0.0, "matte", "medbox")
    m.rbox(-w, w, d - t, d, 0.0, h, 0.0, "matte", "medbox")
    m.rbox(-w, -w + t, -d, d, 0.0, h, 0.0, "matte", "medbox")
    m.rbox(w - t, w, -d, d, 0.0, h, 0.0, "matte", "medbox")
    lid = T(0, d, h) @ rot("X", -12)
    m.rbox(-w, w, 0.0, t, 0.0, 2 * d, 0.0, "matte", "white", xf=lid)
    m.rbox(-w * 0.5, w * 0.5, 0.0, t, 2 * d, 2 * d + 0.014, 0.0, "matte", "white", xf=lid)            # язычок
    for sx in (-1, 1):                                                      # боковые клапаны торчат вверх
        m.rbox(sx * w - (t if sx > 0 else 0), sx * w + (0 if sx > 0 else t), -d + 0.004, d - 0.004, h, h + 0.016, 0.0,
               "matte", "white", xf=T(0, 0, 0) @ rot("Y", 0))
    return m


def blisters():
    """Мятые блистеры и фольга торчат из коробки."""
    m = M()
    for k, (x, a, hh) in enumerate(((-0.018, 20, 0.085), (0.0, -10, 0.09), (0.02, 35, 0.08))):
        grid = []
        for i in range(5):
            col = []
            for j in range(4):
                u, v = i / 4, j / 3
                xx = -0.016 + 0.032 * u + 0.004 * math.sin(v * 5 + k)
                zz = 0.008 + (hh - 0.008) * v
                yy = 0.006 * math.sin(u * 6 + v * 4 + k)
                col.append(Vector((xx, yy, zz)))
            grid.append(col)
        g2 = [[(T(x, 0, 0) @ rot("Z", a) @ rot("X", 12 - k * 8)) @ p for p in c] for c in grid]
        m.sheet(g2, "cloth", "blister", "silver")
    return m


def sachets():
    m = M()
    m.rbox(-0.025, 0.025, -0.015, 0.015, 0.0, 0.002, 0.001, "matte", "sachet", xf=rot("Z", 20))
    m.rbox(-0.02, 0.02, -0.012, 0.012, 0.002, 0.004, 0.001, "matte", "sachet", xf=T(0.015, -0.01, 0) @ rot("Z", -35))
    m.tube([(-0.03, 0.012, 0.005), (0.0, 0.012, 0.005)], 0.005, "plastic", "white", seg=8)
    m.lathe([(0.0045, 0.0, "blue_light", 0), (0.0045, 0.008, "blue_light", 0), (0.0, 0.008, "blue_light", 0)], 8, "plastic",
            xf=T(0.0, 0.012, 0.005) @ rot("Y", 90))
    return m


def red_sheet():
    """Красный прозрачный лист-подложка: свешивается с края доски (перед — -Y)."""
    m = M()
    grid = []
    for i in range(7):
        col = []
        for k in range(5):
            u, v = i / 6, k / 4
            x = -0.075 + 0.15 * u
            y = 0.038 - 0.084 * v
            zz = 0.001
            if y < -0.039:                                                   # за краем доски (автор сдвинул лист на 9 мм
                zz -= abs(y + 0.039) * 2.5                                   # вперёд) загибается на кромку, ~1,5 см
            col.append(Vector((x, y, zz + 0.001 * math.sin(u * 7))))
        grid.append(col)
    m.sheet(grid, "red_sheet", "red", "same")
    return m


def strainer():
    """Ситечко: сетчатая чашка, ободок и ручка."""
    m = M()
    r = 0.036
    m.lathe([(0.0, 0.002, "silver", 0), (r * 0.6, 0.004, "silver", 0), (r, 0.012, "silver", 0)], 20, "paint")
    disc(m, r, 0.0121, "strainer", "paint")
    pts = [(r * math.cos(2 * math.pi * j / 24), r * math.sin(2 * math.pi * j / 24), 0.012) for j in range(25)]
    m.tube(pts, 0.0016, "paint", "silver", seg=5, caps=False)
    m.tube([(r, 0, 0.012), (r + 0.03, 0.002, 0.008), (r + 0.065, 0.004, 0.0025)], 0.0022, "paint", "silver", seg=5)
    return m


def leopard_clip():
    """Длинная заколка-«банан» с леопардовым узором."""
    m = M()
    path = [(-0.055 + 0.11 * k / 10, 0.006 * math.sin(math.pi * k / 10), 0.005 + 0.003 * math.sin(math.pi * k / 10))
            for k in range(11)]
    m.tube(path, 0.006, "plastic", "leopard", seg=8)
    m.tube([(x, y - 0.009, z - 0.002) for x, y, z in path], 0.0025, "plastic", "brown", seg=5)
    return m


def glass_ball():
    m = M()
    r = 0.012
    prof = [(r * math.sin(math.pi * k / 8), r - r * math.cos(math.pi * k / 8), None, k / 8) for k in range(9)]
    m.lathe(prof, 12, "glass")
    return m


# ---------------------------------------------------------------- правая часть
def bulb():
    """LED-лампочка E27 лёжа: матовая колба сзади, белое горло, цоколь с резьбой к нам."""
    m = M()
    R, Ln = 0.03, 0.11
    xf = T(0, Ln / 2, R) @ rot("X", 90)
    prof = [(0.0, 0.0, "frost", 0)]
    for k in range(1, 9):
        a = math.pi / 2 * k / 8
        prof.append((R * math.sin(a), R - R * math.cos(a), "frost", 0))
    prof += [(R, 0.036, "frost", 0), (0.024, 0.055, "white", 0), (0.019, 0.07, "bulb_label", 0), (0.017, 0.078, "white", 0),
             (0.0135, 0.079, "thread", 0), (0.0135, 0.1, "thread", 1), (0.011, 0.103, "black", 0), (0.006, 0.106, "silver", 0),
             (0.0, 0.107, "silver", 0)]
    m.lathe(prof, 18, "plastic", xf=xf)
    return m


def glass_flute():
    """Бокал-флюте: ножка, высокая чаша, на дне немного воды."""
    m = M()
    prof = [(0.0, 0.0, None, 0), (0.033, 0.0, None, 0.02), (0.033, 0.0025, None, 0.04), (0.012, 0.005, None, 0.06),
            (0.004, 0.012, None, 0.1), (0.0035, 0.085, None, 0.4), (0.008, 0.095, None, 0.45), (0.022, 0.12, None, 0.55),
            (0.03, 0.16, None, 0.75), (0.032, 0.21, None, 1.0), (0.0305, 0.21, None, 1.0), (0.0285, 0.16, None, 0.75),
            (0.0205, 0.122, None, 0.55), (0.006, 0.099, None, 0.46), (0.0, 0.098, None, 0.45)]
    m.lathe(prof, 20, "flute")
    rim = [(0.0312 * math.cos(2 * math.pi * j / 20), 0.0312 * math.sin(2 * math.pi * j / 20), 0.2095) for j in range(21)]
    m.tube(rim, 0.0011, "plastic", "frost", seg=4, caps=False)          # ободок ловит свет
    m.tube([(0, 0, 0.012), (0, 0, 0.085)], 0.0026, "plastic", "frost", seg=6, caps=False)   # ножка видна
    disc(m, 0.0255, 0.135, None, "water")
    m.lathe([(0.008, 0.1, None, 0), (0.025, 0.135, None, 1)], 20, "water")
    return m


def papers():
    """Пачка белых бумаг и сложенный конверт, задние края загибаются вверх по стене."""
    m = M()
    for k in range(3):
        grid = []
        for i in range(6):
            col = []
            for j in range(5):
                u, v = i / 5, j / 4
                x = -0.05 + 0.1 * u + k * 0.004
                y = -0.03 + 0.06 * v - k * 0.003
                zz = 0.002 + k * 0.004 + 0.06 * max(0.0, v - 0.6) ** 2 * 4 + 0.003 * math.sin(u * 5 + k)
                col.append(Vector((x, y, zz)))
            grid.append(col)
        m.sheet(grid, "matte", "papers", "white")
    return m


def pen_cup():
    m = M()
    cup(m, 0.036, 0.038, 0.12, 0.003, "pen_cup", "dark_grey", "orange", seg=20)
    return m


def card():
    m = M()
    m.rbox(-0.022, 0.022, -0.001, 0.001, 0.0, 0.215, 0.0005, "matte", "card")
    return m


def makeup_brush():
    m = M()
    m.tube([(0, 0, 0.0), (0, 0, 0.13)], 0.004, "plastic", "black", seg=6)
    m.lathe([(0.0045, 0.13, "silver", 0), (0.0055, 0.15, "silver", 0), (0.0, 0.15, "silver", 0)], 8, "paint")
    m.rbox(-0.014, 0.014, -0.005, 0.005, 0.148, 0.2, 0.003, "matte", "bristle_black", segs=2)
    return m


def sponge_pink():
    m = M()
    prof = [(0.0, 0.0, "pink", 0), (0.012, 0.004, "pink", 0), (0.02, 0.02, "pink", 0), (0.019, 0.035, "pink", 0),
            (0.012, 0.048, "pink", 0), (0.0, 0.052, "pink", 0)]
    m.lathe(prof, 14, "matte")
    return m


def scissors():
    m = M()
    for sx in (-1, 1):
        c = (sx * 0.012, 0.0, 0.012)
        pts = [(c[0] + 0.01 * math.cos(2 * math.pi * k / 12), 0.0, c[2] + 0.009 * math.sin(2 * math.pi * k / 12)) for k in range(13)]
        m.tube(pts, 0.0028, "plastic", "teal", seg=5, caps=False)
        m.rbox(-0.0025, 0.0025, -0.001, 0.001, 0.02, 0.15, 0.0005, "paint", "silver",
               xf=T(sx * 0.003, sx * 0.0012, 0) @ rot("Y", -sx * 4))
    return m


def pencil():
    m = M()
    m.tube([(0, 0, 0.0), (0, 0, 0.18)], 0.0036, "matte", "pencil", seg=6)
    m.lathe([(0.0036, 0.18, "beige", 0), (0.0008, 0.195, "dark_grey", 0), (0.0, 0.196, "dark_grey", 0)], 6, "matte")
    return m


def egg_white():
    m = M()
    prof = [(0.011 * math.sin(math.pi * k / 8), 0.016 - 0.016 * math.cos(math.pi * k / 8) * (1.0 if k < 4 else 1.25), "white", 0)
            for k in range(9)]
    m.lathe(prof, 12, "plastic")
    return m


def tub_white():
    """Большая белая банка Farmona с крышкой."""
    m = M()
    r, h = 0.057, 0.125
    m.lathe([(0.0, 0.0, "white", 0), (r * 0.95, 0.0, "white", 0), (r, 0.005, "tub", 0), (r * 1.01, h, "tub", 1)], 28, "plastic")
    m.lathe([(r * 1.04, h - 0.002, "white", 0), (r * 1.05, h, "white", 0), (r * 1.05, h + 0.016, "white", 0),
             (r * 1.03, h + 0.019, "white", 0)], 28, "plastic")
    disc(m, r * 1.03, h + 0.019, "white_dirty", "plastic", n=28)
    return m


def small_brush():
    """Маленькая чёрная щёточка лёжа (на крышке банки)."""
    m = M()
    m.tube([(-0.03, 0, 0.004), (0.015, 0, 0.004)], 0.004, "plastic", "black", seg=6)
    for k in range(7):
        a = -0.6 + 1.2 * k / 6
        m.tube([(0.015, 0, 0.004), (0.015 + 0.03 * math.cos(a), 0.03 * math.sin(a), 0.006)], 0.0018, "matte", "bristle_black",
               seg=4)
    return m


def pack():
    """Прозрачный пакетик с бело-голубыми штучками, мягкий."""
    m = M()
    m.rbox(-0.05, 0.05, -0.03, 0.03, 0.0, 0.024, 0.009, "plastic", "pack", segs=2)
    m.rbox(-0.053, 0.053, -0.002, 0.002, 0.004, 0.02, 0.0, "plastic", "frost", xf=T(0, 0.03, 0))          # шов
    return m


ITEMS = {
    "bt_wood_shelf": board,
    "bt_ws_bag": bag, "bt_ws_cloth": bag_cloth, "bt_ws_box_blue": box_blue, "bt_ws_candle": candle,
    "bt_ws_hair_clips": hair_clips, "bt_ws_kraft_box": kraft_box, "bt_ws_tin": tin_brown, "bt_ws_brush_red": brush_red,
    "bt_ws_cream_jar": cream_jar, "bt_ws_bowl": bowl_white, "bt_ws_soapbox": soapbox_teal,
    "bt_ws_mug_picture": lambda: mug(0.04, 0.095, "mug_picture", "white", "mug_picture"),
    "bt_ws_mug_blue": lambda: mug(0.038, 0.09, "blue_light", "white_dirty", "blue_light"),
    "bt_ws_mug_black": lambda: mug(0.041, 0.092, "dark_grey", "dark_grey", "dark_grey"),
    "bt_ws_bottle_yellow": yellow_bottle, "bt_ws_razor": razor_black, "bt_ws_bottle_green": bottle_green,
    "bt_ws_can_black": lambda: spray_can("can_black", "black", 0.024, 0.15, "dark_grey"),
    "bt_ws_can_grey": lambda: spray_can("can_grey", "grey", 0.023, 0.16, "dark_grey"),
    "bt_ws_medbox": medbox, "bt_ws_blisters": blisters, "bt_ws_sachets": sachets, "bt_ws_red_sheet": red_sheet,
    "bt_ws_strainer": strainer, "bt_ws_leopard_clip": leopard_clip, "bt_ws_glass_ball": glass_ball,
    "bt_ws_bulb": bulb, "bt_ws_glass": glass_flute, "bt_ws_papers": papers, "bt_ws_pen_cup": pen_cup,
    "bt_ws_card": card, "bt_ws_makeup_brush": makeup_brush, "bt_ws_sponge": sponge_pink, "bt_ws_scissors": scissors,
    "bt_ws_pencil": pencil, "bt_ws_egg": egg_white, "bt_ws_tub": tub_white, "bt_ws_small_brush": small_brush,
    "bt_ws_pack": pack,
}

PEN = (0.735, -0.04)
MUGB = (0.418, -0.045)
TUB = (0.722, -0.135)
BRUSH = (0.235, -0.15)
BAG = (0.11, -0.068)
# (узел, модель, x, y, z, поворот Z, наклон X, наклон Y) в рамке полки — всё по фото, слева (угол у двери) направо
PLACES = [
    ("BoxBlue", "bt_ws_box_blue", 0.07, -0.032, WS, 4.0, 0, 0),
    ("Bag", "bt_ws_bag", *BAG, WS, 6.0, 0, 0),
    ("Cloth", "bt_ws_cloth", *BAG, WS, 6.0, 0, 0),
    ("Candle", "bt_ws_candle", 0.07, -0.152, WS, 0.0, 0, 0),
    ("HairClips", "bt_ws_hair_clips", 0.148, -0.175, WS, 10.0, 0, 0),
    ("KraftBox", "bt_ws_kraft_box", 0.246, -0.03, WS, -4.0, 0, 0),
    ("Tin", "bt_ws_tin", 0.252, -0.08, WS, 0.0, 0, 0),
    ("BrushRed", "bt_ws_brush_red", *BRUSH, WS, -8.0, 0, 0),
    ("CreamJar", "bt_ws_cream_jar", BRUSH[0] + 0.01, BRUSH[1] + 0.004, WS + 0.016, 15.0, 0, 0),
    ("Bowl", "bt_ws_bowl", 0.325, -0.05, WS, 0.0, 0, 0),
    ("Soapbox", "bt_ws_soapbox", 0.305, -0.05, WS + 0.058, 0.0, 0, 90),
    ("MugPicture", "bt_ws_mug_picture", 0.345, -0.132, WS, 200.0, 0, 0),
    ("MugBlue", "bt_ws_mug_blue", *MUGB, WS, 120.0, 0, 0),
    ("BottleYellow", "bt_ws_bottle_yellow", MUGB[0] - 0.008, MUGB[1] + 0.004, WS + 0.006, 0.0, 4, -10),
    ("Razor", "bt_ws_razor", MUGB[0] + 0.014, MUGB[1] - 0.012, WS + 0.006, -10.0, 14, 12),
    ("BottleGreen", "bt_ws_bottle_green", 0.465, -0.038, WS, 0.0, 0, 0),
    ("MedBox", "bt_ws_medbox", 0.47, -0.106, WS, -6.0, 0, 0),
    ("Blisters", "bt_ws_blisters", 0.47, -0.106, WS + 0.001, -6.0, 0, 0),
    ("Sachets", "bt_ws_sachets", 0.405, -0.142, WS + 0.002, -20.0, 0, 0),
    ("RedSheet", "bt_ws_red_sheet", 0.415, -0.17, WS, 0.0, 0, 0),
    ("Strainer", "bt_ws_strainer", 0.392, -0.18, WS + 0.002, -5.0, 0, 0),
    ("LeopardClip", "bt_ws_leopard_clip", 0.49, -0.19, WS + 0.001, -6.0, 0, 0),
    ("GlassBall", "bt_ws_glass_ball", 0.465, -0.152, WS, 0.0, 0, 0),
    ("CanBlack", "bt_ws_can_black", 0.515, -0.035, WS, 10.0, 0, 0),
    ("CanGrey", "bt_ws_can_grey", 0.563, -0.04, WS, -20.0, 0, 0),
    ("Glass", "bt_ws_glass", 0.575, -0.11, WS, 0.0, 0, 0),
    ("Bulb", "bt_ws_bulb", 0.548, -0.162, WS, -37.0, 0, 0),
    ("Papers", "bt_ws_papers", 0.645, -0.03, WS, 3.0, 0, 0),
    ("MugBlack", "bt_ws_mug_black", 0.64, -0.098, WS, 150.0, 0, 0),
    ("PenCup", "bt_ws_pen_cup", *PEN, WS, 0.0, 0, 0),
    ("Card", "bt_ws_card", PEN[0] - 0.004, PEN[1] + 0.008, WS + 0.004, 15.0, 8, -18),
    ("MakeupBrush", "bt_ws_makeup_brush", PEN[0] + 0.008, PEN[1] + 0.004, WS + 0.004, 30.0, 6, 10),
    ("Sponge", "bt_ws_sponge", PEN[0] + 0.016, PEN[1] - 0.006, WS + 0.115, 0.0, -10, 20),
    ("Scissors", "bt_ws_scissors", PEN[0] - 0.01, PEN[1] - 0.012, WS + 0.004, 10.0, -8, -6),
    ("Pencil1", "bt_ws_pencil", PEN[0] - 0.016, PEN[1] + 0.002, WS + 0.004, 0.0, 4, -20),
    ("Pencil2", "bt_ws_pencil", PEN[0] + 0.02, PEN[1] + 0.006, WS + 0.004, 0.0, 6, 22),
    ("Egg", "bt_ws_egg", PEN[0] + 0.004, PEN[1] - 0.02, WS + 0.11, 0.0, -20, 0),
    ("Tub", "bt_ws_tub", *TUB, WS, 25.0, 0, 0),
    ("SmallBrush", "bt_ws_small_brush", TUB[0] - 0.01, TUB[1] + 0.01, WS + 0.144, 30.0, 0, 0),
    ("Pack", "bt_ws_pack", 0.628, -0.168, WS, 6.0, 0, 0),
]

B2G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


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
    col = bpy.data.collections.get("BathroomWoodShelf")
    if not col:
        col = bpy.data.collections.new("BathroomWoodShelf")
        sc.collection.children.link(col)
    for name in [o.name for o in col.objects] + ["BtWoodShelf_nocol"]:
        o = bpy.data.objects.get(name)
        if o:
            me = o.data
            bpy.data.objects.remove(o)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)
    report, meshes = [], {}
    show = Vector((-1.5, -4.5, 0))
    for fname, fn in ITEMS.items():
        vis = camel(fname) + "_nocol"
        me = fn().finish(vis, 40)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        export(ob, sc, fname)
        meshes[fname] = ob
        report.append(f"{fname}: {tris(me)}")
    meshes["bt_wood_shelf"].matrix_world = T(*show)
    places, used = [], set()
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
    json.dump(places, open(os.path.join(ROOT, "blender", "bt_wood_shelf_places.json"), "w", encoding="utf-8"), indent=1)
    total = sum(tris(o.data) for o in col.objects if o.type == "MESH")
    print("\n".join(report))
    return report + [f"всего {total}"]


if __name__ == "__main__":
    build()
