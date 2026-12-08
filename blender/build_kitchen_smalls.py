"""Мелочи кухни, сделанные заново и подробнее — по фото автора docs/references/kitchen/02 и 04:
  kt_microwave     — чёрная микроволновка: дверца с окном, панель с часами справа, ручка, ножки;
  kt_breadbox      — стальная хлебница-купол с ручкой на деревянной доске (стоит на микроволновке);
  kt_kettle        — стеклянный чайник: стальные низ и крышка, чёрная ручка, подставка;
  kt_power_strip   — белый удлинитель на столешнице, две вилки, провод к стене;
  kt_saucepans     — латунный ковш и стальная кастрюля на решётках плиты, с длинными ручками;
  kt_mugs          — чашка с синим рисунком, кружка с листиками, тёмный стеклянный заварник;
  kt_spice_jars    — четыре стеклянные банки с крышками у стены;
  kt_utensil_crock — кремовая банка с наклейкой: оранжевая лопатка, деревянная ложка, ручки двух ножей;
  kt_dish_basket   — голубая корзинка с прорезями и губка в ней;
  kt_soap          — бутылка моющего с дозатором;
  kt_knife_rack    — рейлинг на стене: оранжевые половник и шумовка, тёрка, три ножа с красными ручками;
  kt_picture       — маленькая картинка с домиком в рамке;
  kt_plant         — цветок в горшке: длинные дугой листья (видны с обеих сторон);
  kt_ceiling_lamp  — люстра-тарелка из кремового стекла;
  kt_hood_light    — три лампочки под вытяжкой и тёплые пятна их света на плитке и боку шкафа
                     (карточки света; материалы в Godot: kt_hood_lamp.tres и kt_hood_glow.tres);
  kt_stove_lid     — стеклянная крышка плиты, откинута к стене, стальная кромка сверху (стекло — kt_stove_glass.tres);
  kt_sink          — стальная мойка: скруглённая чаша со сливом, сушилка с рёбрами, кран-водонагреватель,
                     в чаше коврик, миска с ложкой и тарелка (стоит на тумбе SinkCabinet).

Атлас locations/apartment/textures/kt_smalls.png (прямоугольники — blender/kitchen_smalls_atlas.json,
делает build_kitchen_textures.py → make_smalls). Модели собраны из помощников build_kitchen_details.py.

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх. Начало каждой модели — центр низа
(у вещей на стене — центр низа у самой стены). Куда ставить узел в Godot — PLACES ниже.

Запуск фоном: blender -b blender/kitchen.blend --python blender/build_kitchen_smalls.py
"""
import json
import math
import os

import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
lib = {"__name__": "kitchen_details_lib"}
exec(open(os.path.join(ROOT, "blender", "build_kitchen_details.py"), encoding="utf-8").read(), lib)
lib["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "kitchen_smalls_atlas.json"), encoding="utf-8"))
Model, tris, remove = lib["Model"], lib["tris"], lib["remove"]
MODELS = lib["MODELS"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_smalls.png")

# узел в Godot: (путь в Kitchen, позиция x, y, z, поворот по Y в градусах);
# -90 — перед смотрит в комнату (-X Godot), ширина модели идёт вдоль +Z
PLACES = {
    "kt_microwave": ("Appliances/Microwave", (-1.145, 9.28, 2.515), -90),
    "kt_breadbox": ("Appliances/Breadbox", (-1.13, 9.54, 2.515), -90),
    "kt_kettle": ("Appliances/Kettle", (-1.40, 9.28, 2.215), -90),
    "kt_power_strip": ("Appliances/PowerStrip", (-1.12, 9.28, 2.20), 0),
    "kt_saucepans": ("Props/Saucepans", (-1.25, 9.294, 1.90), -90),
    "kt_mugs": ("Props/Mugs", (-1.30, 9.28, 1.45), -90),
    "kt_spice_jars": ("Props/SpiceJars", (-1.05, 9.28, 1.42), -90),
    "kt_utensil_crock": ("Props/UtensilCrock", (-1.06, 9.28, 1.17), -90),
    "kt_dish_basket": ("Props/DishBasket", (-1.06, 9.28, 0.85), -90),
    "kt_soap": ("Props/Soap", (-1.03, 9.285, 0.93), -90),
    "kt_knife_rack": ("Decor/KnifeRack", (-2.0, 9.6, 0.253), 0),
    "kt_picture": ("Decor/Picture", (-2.61, 10.08, 0.256), 0),
    "kt_plant": ("Decor/Plant", (-2.2, 9.31, 3.58), 0),
    "kt_ceiling_lamp": ("Lights/CeilingLamp", (-2.575, 11.0, 1.95), 0),
    "kt_hood_light": ("Lights/HoodLight", (-0.95, 10.1, 1.65), -90),     # там же, где вытяжка
    "kt_stove_lid": ("Appliances/StoveLid", (-0.95, 8.4, 1.65), -90),    # там же, где плита
    "kt_sink": ("Furniture/Sink", (-0.95, 8.4, 0.25), -90),             # там же, где тумба под мойку
}


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def tube(m, pts, r, reg, seg=6, caps=True, rv=None):
    """Трубка по точкам (ручки, провод, черенки). rv — свой радиус в каждой точке."""
    pts = [Vector(p) for p in pts]
    tang = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
    up = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
    n = tang[0].cross(up).normalized()
    rings = []
    for i, t in enumerate(tang):
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        rr = rv[i] if rv else r
        rings.append([pts[i] + (n * math.cos(2 * math.pi * s / seg) + b * math.sin(2 * math.pi * s / seg)) * rr
                      for s in range(seg)])
    last = len(pts) - 1
    for i in range(last):
        a, c = rings[i], rings[i + 1]
        for s in range(seg):
            s1 = (s + 1) % seg
            m.face([a[s], a[s1], c[s1], c[s]], reg,
                   [(s / seg, i / last), ((s + 1) / seg, i / last), ((s + 1) / seg, (i + 1) / last), (s / seg, (i + 1) / last)])
    if caps:
        m.face(list(reversed(rings[0])), reg, [(0.5, 0.5)] * seg)
        m.face(rings[-1], reg, [(0.5, 0.5)] * seg)


def cup(m, x, y, r0, r1, h, out, inside, handle_reg, wall=0.004, seg=12, handle=True):
    """Чашка/кружка: снаружи фото, внутри светлая, ручка сбоку (+X)."""
    prof = [(0.0, 0.0, out, 0.0), (r0 - 0.004, 0.0, out, 0.0), (r0, 0.004, out, 0.03), (r1, h, out, 1.0),
            (r1 - wall, h, inside, 1.0), (r0 - wall, 0.012, inside, 0.1), (0.0, 0.012, inside, 0.0)]
    m.lathe(prof, seg, xf=T(x, y, 0), planar=(inside,))
    if handle:
        rm = (r0 + r1) / 2
        tube(m, [(x + rm - 0.004, y, h * 0.80), (x + rm + 0.022, y, h * 0.78), (x + rm + 0.030, y, h * 0.52),
                 (x + rm + 0.018, y, h * 0.27), (x + rm - 0.004, y, h * 0.25)], 0.0055, handle_reg, seg=5, caps=False)


# ---------------------------------------------------------------- микроволновка
def microwave():
    m, w, d, h = Model(), 0.45, 0.33, 0.26
    m.rbox(-w / 2, w / 2, -d / 2, d / 2, 0.012, h, 0.008, "micro_side", front="micro_front")
    for x in (-w / 2 + 0.03, w / 2 - 0.05):
        for y in (-d / 2 + 0.03, d / 2 - 0.05):
            m.rbox(x, x + 0.02, y, y + 0.02, 0.0, 0.012, 0.0, "black")
    hx = -w / 2 + w * 0.76                                    # ручка-скоба у края дверцы
    m.rbox(hx - 0.010, hx + 0.004, -d / 2 - 0.022, -d / 2, 0.04, h - 0.03, 0.004, "black")
    return m


# ---------------------------------------------------------------- хлебница
def breadbox():
    m = Model()
    m.rbox(-0.23, 0.23, -0.16, 0.16, 0.0, 0.018, 0.003, "wood")         # доска под хлебницей
    w, back, y0, z0, ry, rz, n = 0.19, 0.13, -0.13, 0.018, 0.26, 0.18, 8
    arc = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n                                         # от низа спереди к верху сзади
        arc.append((back - ry * math.cos(a), z0 + rz * math.sin(a)))
    for i in range(n):
        (ya, za), (yb, zb) = arc[i], arc[i + 1]
        m.face([(-w, ya, za), (w, ya, za), (w, yb, zb), (-w, yb, zb)], "bread",
               [(0, i / n), (1, i / n), (1, (i + 1) / n), (0, (i + 1) / n)])
    yt, zt = arc[-1]
    m.face([(-w, yt, zt), (w, yt, zt), (w, back, zt), (-w, back, zt)], "steel", [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.face([(w, back, z0), (-w, back, z0), (-w, back, zt), (w, back, zt)], "steel", [(0, 0), (1, 0), (1, 1), (0, 1)])
    for sx in (-1, 1):                                                  # боковины-четверть круга
        pts = [(sx * w, back, z0)] + [(sx * w, y, z) for y, z in arc]  # последняя точка дуги — верх сзади
        if sx > 0:
            pts = list(reversed(pts))                                   # лицом наружу с обеих сторон
        m.face(pts, "steel", [((p[1] - y0) / (back - y0), (p[2] - z0) / (zt - z0)) for p in pts])
    # простая ручка: прямая планка на двух ножках у нижнего края крышки
    m.rbox(-0.050, 0.050, y0 - 0.022, y0 - 0.012, 0.040, 0.050, 0.003, "steel")
    for x in (-0.042, 0.042):
        m.rbox(x - 0.005, x + 0.005, y0 - 0.014, y0 + 0.006, 0.041, 0.049, 0.0, "steel")
    return m


# ---------------------------------------------------------------- чайник
def kettle():
    m = Model()
    m.lathe([(0.088, 0.0, "black", 0), (0.088, 0.016, "black", 1), (0.0, 0.016, "black", 1)], 14)   # подставка
    S, G = "kettle_steel", "kettle_glass"
    body = [(0.0, 0.018, S, 0.0), (0.070, 0.018, S, 0.0), (0.074, 0.024, S, 0.2), (0.074, 0.050, G, 0.0),
            (0.073, 0.185, S, 1.0), (0.073, 0.212, S, 1.0), (0.066, 0.222, "steel", 0.0), (0.030, 0.230, "black", 0.0),
            (0.016, 0.242, "black", 0.0), (0.0, 0.242, "black", 0.0)]
    m.lathe(body, 14, planar=("steel", "black"))
    tube(m, [(0.066, 0, 0.198), (0.112, 0, 0.192), (0.124, 0, 0.150), (0.118, 0, 0.080), (0.100, 0, 0.060),
             (0.070, 0, 0.058)], 0.011, "black", seg=6)
    m.rbox(-0.092, -0.068, -0.016, 0.016, 0.168, 0.186, 0.004, "kettle_steel")      # носик
    return m


# ---------------------------------------------------------------- удлинитель
def power_strip():
    m = Model()
    m.rbox(-0.15, 0.15, -0.026, 0.026, 0.0, 0.036, 0.008, "white", top="strip")
    for x in (-0.09, 0.01):                                             # две вилки, провода уходят к стене
        m.rbox(x - 0.016, x + 0.016, -0.016, 0.016, 0.036, 0.066, 0.006, "black")
        tube(m, [(x, 0.0, 0.062), (x + 0.02, 0.03, 0.07), (0.16, 0.05, 0.02), (0.17, 0.05, 0.0)], 0.0035, "black",
             seg=4, caps=False)
    tube(m, [(0.15, 0.0, 0.018), (0.168, 0.0, 0.02), (0.172, 0.0, 0.10), (0.172, 0.01, 0.30)], 0.004, "white",
         seg=4, caps=False)
    return m


# ---------------------------------------------------------------- ковш и кастрюля
def pot(m, x, y, r, h, out, inside, handle_reg, handle_len):
    prof = [(0.0, 0.0, out, 0.0), (r - 0.012, 0.0, out, 0.0), (r - 0.002, 0.010, out, 0.1), (r, h - 0.006, out, 0.93),
            (r + 0.004, h, out, 1.0), (r - 0.003, h, inside, 1.0), (r - 0.006, h - 0.01, inside, 0.9),
            (r - 0.014, 0.010, inside, 0.15), (0.0, 0.008, inside, 0.0)]
    m.lathe(prof, 16, xf=T(x, y, 0), planar=(inside,))
    # длинная ручка: заклёпанная пластина у края и прут, чуть поднят
    xf = T(x + r - 0.004, y, h * 0.78) @ rot("Y", -12)
    m.rbox(0.0, 0.03, -0.012, 0.012, -0.010, 0.006, 0.003, handle_reg, xf=xf)
    m.rbox(0.025, handle_len, -0.008, 0.008, -0.006, 0.004, 0.003, handle_reg, xf=xf)


def saucepans():
    m = Model()
    pot(m, -0.12, -0.14, 0.085, 0.085, "brass_out", "brass_in", "steel", 0.20)      # латунный ковш спереди
    pot(m, 0.12, 0.14, 0.078, 0.080, "pan_out", "pan_in", "steel", 0.18)           # стальная кастрюля сзади
    return m


# ---------------------------------------------------------------- чашки и заварник
def mugs():
    m = Model()
    cup(m, 0.12, 0.0, 0.034, 0.042, 0.085, "cup_blue", "white", "white")
    cup(m, -0.03, -0.13, 0.036, 0.038, 0.105, "mug_dots", "white", "white")
    # заварник: тёмное стекло, белая крышка с шишечкой, носик и ручка
    tp = [(0.0, 0.0, "teapot", 0.0), (0.048, 0.0, "teapot", 0.0), (0.064, 0.030, "teapot", 0.35),
          (0.062, 0.070, "teapot", 0.75), (0.046, 0.095, "teapot", 1.0), (0.044, 0.098, "lid_white", 0.0),
          (0.040, 0.112, "lid_white", 0.5), (0.010, 0.118, "lid_white", 1.0), (0.010, 0.130, "lid_white", 1.0),
          (0.0, 0.132, "lid_white", 1.0)]
    m.lathe(tp, 12, xf=T(-0.12, 0.13, 0), planar=("lid_white",))
    tube(m, [(-0.17, 0.13, 0.035), (-0.20, 0.13, 0.065), (-0.215, 0.13, 0.090)], 0.010, "teapot", seg=6,
         rv=[0.014, 0.009, 0.006])
    tube(m, [(-0.065, 0.13, 0.085), (-0.040, 0.13, 0.090), (-0.035, 0.13, 0.050), (-0.060, 0.13, 0.030)], 0.007,
         "black", seg=5, caps=False)
    return m


# ---------------------------------------------------------------- банки
def spice_jars():
    m = Model()
    for x, y, r, h, reg in ((-0.13, 0.0, 0.034, 0.085, "jar_brown"), (-0.04, 0.005, 0.042, 0.115, "jar_white"),
                            (0.06, 0.0, 0.048, 0.125, "jar_brown"), (0.15, -0.01, 0.030, 0.080, "jar_white")):
        prof = [(0.0, 0.0, reg, 0.0), (r - 0.004, 0.0, reg, 0.0), (r, 0.006, reg, 0.05), (r, h - 0.020, reg, 0.85),
                (r - 0.008, h - 0.008, reg, 1.0), (r - 0.002, h - 0.008, "jar_lid", 0.0), (r - 0.002, h + 0.014, "jar_lid", 1.0),
                (r - 0.006, h + 0.018, "jar_lid", 1.0), (0.0, h + 0.018, "jar_lid", 1.0)]
        m.lathe(prof, 12, xf=T(x, y, 0), planar=())
    return m


# ---------------------------------------------------------------- банка с лопатками
def utensil_crock():
    m = Model()
    prof = [(0.0, 0.0, "crock", 0.0), (0.058, 0.0, "crock", 0.0), (0.064, 0.008, "crock", 0.05), (0.064, 0.140, "crock", 0.95),
            (0.060, 0.150, "cream", 1.0), (0.054, 0.150, "dark", 1.0), (0.054, 0.020, "dark", 0.0), (0.0, 0.020, "dark", 0.0)]
    m.lathe(prof, 14, planar=("dark",))
    # оранжевая лопатка-шумовка: черенок и лопасть, наклонена вперёд-влево
    xf = T(-0.020, -0.010, 0.05) @ rot("Y", -14) @ rot("X", 10)
    m.rbox(-0.006, 0.006, -0.004, 0.004, 0.0, 0.20, 0.002, "orange", xf=xf)
    m.rbox(-0.032, 0.032, -0.006, 0.006, 0.20, 0.30, 0.010, "orange", xf=xf)
    # деревянная ложка: черенок и овальная головка
    xf = T(0.015, 0.012, 0.05) @ rot("Y", 6) @ rot("X", -6)
    tube(m, [(xf @ Vector((0, 0, 0)))[:], (xf @ Vector((0, 0, 0.21)))[:]], 0.006, "wood", seg=5)
    m.rbox(-0.022, 0.022, -0.007, 0.007, 0.20, 0.27, 0.010, "wood", xf=xf)
    # ручки ножей (лезвия внутри банки)
    for x, y, a, b in ((0.028, 0.025, 12, -8), (0.035, -0.005, 20, 4)):
        xf = T(x, y, 0.10) @ rot("Y", a) @ rot("X", b)
        m.rbox(-0.008, 0.008, -0.012, 0.012, 0.05, 0.17, 0.006, "red", xf=xf)
    return m


# ---------------------------------------------------------------- корзинка и губка
def dish_basket():
    m, L, D, H, t = Model(), 0.125, 0.06, 0.075, 0.005
    m.rbox(-L, L, -D, D, 0.0, t, 0.002, "basket")
    m.rbox(-L, L, -D, -D + t, 0.0, H, 0.002, "basket")
    m.rbox(-L, L, D - t, D, 0.0, H, 0.002, "basket")
    m.rbox(-L, -L + t, -D, D, 0.0, H, 0.002, "basket")
    m.rbox(L - t, L, -D, D, 0.0, H, 0.002, "basket")
    m.rbox(-0.11, -0.04, -0.050, -0.012, t, t + 0.025, 0.006, "sponge")          # губка
    m.rbox(-0.11, -0.04, -0.050, -0.012, t + 0.025, t + 0.033, 0.003, "leaf")
    return m


def soap():
    m = Model()
    m.rbox(-0.032, 0.032, -0.020, 0.020, 0.0, 0.150, 0.012, "soap")
    m.lathe([(0.012, 0.150, "white", 0), (0.012, 0.170, "white", 1), (0.006, 0.172, "white", 1),
             (0.006, 0.185, "white", 1), (0.016, 0.185, "white", 1), (0.016, 0.200, "white", 1),
             (0.0, 0.200, "white", 1)], 8)
    tube(m, [(0.0, 0.0, 0.195), (0.0, -0.035, 0.192)], 0.005, "white", seg=5)
    return m


# ---------------------------------------------------------------- рейлинг с ножами
def knife_rack():
    m, y = Model(), -0.022
    tube(m, [(-0.21, y, 0.36), (0.21, y, 0.36)], 0.006, "steel", seg=6)
    for x in (-0.19, 0.19):                                              # крепления к стене
        m.lathe([(0.012, 0.0, "steel", 0), (0.012, 0.022, "steel", 1), (0.0, 0.022, "steel", 1)], 8,
                xf=T(x, 0, 0.36) @ rot("X", 90))
    def hook(x, z_end):
        tube(m, [(x, y, 0.37), (x, y - 0.008, 0.365), (x, y - 0.008, z_end)], 0.002, "black", seg=4, caps=False)
    # половник
    hook(-0.17, 0.335)
    m.rbox(-0.177, -0.163, y - 0.012, y - 0.004, 0.13, 0.34, 0.002, "orange")
    m.lathe([(0.0, 0.0, "orange", 0), (0.035, 0.012, "orange", 0.5), (0.042, 0.035, "orange", 1),
             (0.0, 0.035, "orange", 1)], 10, xf=T(-0.17, y - 0.030, 0.10) @ rot("X", 90))
    # шумовка
    hook(-0.115, 0.335)
    m.rbox(-0.122, -0.108, y - 0.012, y - 0.004, 0.14, 0.34, 0.002, "orange")
    m.rbox(-0.140, -0.090, y - 0.014, y - 0.002, 0.06, 0.14, 0.010, "orange")
    # тёрка
    hook(-0.05, 0.33)
    m.rbox(-0.08, -0.02, y - 0.05, y - 0.005, 0.12, 0.31, 0.004, "steel")
    m.rbox(-0.06, -0.04, y - 0.035, y - 0.020, 0.31, 0.335, 0.004, "black")
    # три ножа ручкой вверх: топорик, широкий и узкий
    for x, bw, bl in ((0.03, 0.055, 0.15), (0.10, 0.040, 0.16), (0.165, 0.028, 0.14)):
        hook(x, 0.33)
        m.rbox(x - 0.012, x + 0.012, y - 0.016, y - 0.002, 0.23, 0.33, 0.005, "red")
        m.rbox(x - bw / 2, x + bw / 2, y - 0.011, y - 0.007, 0.23 - bl, 0.235, 0.002, "blade")
    return m


def picture():
    m = Model()
    m.rbox(-0.06, 0.06, -0.012, 0.0, 0.0, 0.16, 0.002, "frame", front="picture")
    return m


# ---------------------------------------------------------------- цветок
def plant():
    m = Model()
    pot_prof = [(0.0, 0.0, "terracotta", 0), (0.052, 0.0, "terracotta", 0), (0.068, 0.105, "terracotta", 0.85),
                (0.076, 0.108, "terracotta", 0.9), (0.076, 0.125, "terracotta", 1.0), (0.068, 0.125, "terracotta", 1.0),
                (0.064, 0.110, "soil", 0.0), (0.0, 0.110, "soil", 0.0)]
    m.lathe(pot_prof, 12, planar=("soil",))
    import random
    rnd = random.Random(7)
    for i in range(26):                                    # куст: внутренние листья выше, внешние клонятся
        a = 2 * math.pi * i / 26 * 3.0 + rnd.uniform(-0.3, 0.3)
        inner = i % 3 == 0
        ln = rnd.uniform(0.30, 0.42) if inner else rnd.uniform(0.20, 0.34)
        lean = rnd.uniform(0.15, 0.35) if inner else rnd.uniform(0.5, 0.9)
        wid = rnd.uniform(0.016, 0.024)
        d, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        n = 6
        pts = []
        for k in range(n + 1):
            t = k / n
            up = ln * (t - lean * 0.75 * t * t)            # лист поднимается и загибается вниз
            out = 0.015 + ln * lean * t
            c = Vector((0, 0, 0.11)) + d * out + Vector((0, 0, up))
            hw = wid * (1 - t) ** 0.6 + 0.001
            pts.append((c - side * hw, c + side * hw, t))
        for k in range(n):
            (a0, b0, t0), (a1, b1, t1) = pts[k], pts[k + 1]
            q = [a0, b0, b1, a1]
            uvq = [(0, t0), (1, t0), (1, t1), (0, t1)]
            m.face(q, "leaf", uvq)
            nrm = (b0 - a0).cross(a1 - a0).normalized() * 0.0008      # изнанка чуть сдвинута, иначе
            m.face([p - nrm for p in reversed(q)], "leaf", list(reversed(uvq)))   # склеится с лицом
    return m


# ---------------------------------------------------------------- люстра
def ceiling_lamp():
    m = Model()
    prof = [(0.0, 0.0, "plafond", 0), (0.10, 0.008, "plafond", 0), (0.17, 0.030, "plafond", 0),
            (0.205, 0.058, "plafond", 0), (0.200, 0.062, "white", 1), (0.0, 0.062, "white", 1)]
    m.lathe(prof, 16, planar=("plafond", "white"))
    m.lathe([(0.045, 0.062, "steel", 0), (0.045, 0.090, "steel", 1), (0.035, 0.100, "steel", 1),
             (0.0, 0.100, "steel", 1)], 10, planar=())
    m.lathe([(0.0, -0.006, "steel", 0), (0.008, -0.006, "steel", 0), (0.008, 0.001, "steel", 1),
             (0.0, 0.001, "steel", 1)], 6)                                   # винт снизу
    return m


# ---------------------------------------------------------------- лампочки вытяжки и их свет
def hood_light():
    """Три круглые лампочки под вытяжкой у стены и две карточки света: на плитке под вытяжкой и на боку
    шкафа со стеклом. Начало — как у вытяжки (левый задний нижний угол, ставится в ту же точку).
    Материал 0 — лампочки (в Godot светятся, без теней), 1 — карточки (складываются со сценой)."""
    import bmesh
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()

    def face(pts, uvs, mat):
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        f.material_index = mat
        for lp, t in zip(f.loops, uvs):
            lp[uvl].uv = t
        return f

    for x in (0.10, 0.25, 0.40):
        ring = [(x + 0.018 * math.cos(2 * math.pi * k / 8), -0.08 + 0.018 * math.sin(2 * math.pi * k / 8))
                for k in range(8)]
        for k in range(8):                                   # бортик
            (xa, ya), (xb, yb) = ring[k], ring[(k + 1) % 8]
            face([(xa, ya, -0.006), (xb, yb, -0.006), (xb, yb, 0.0), (xa, ya, 0.0)], [(0.5, 0.5)] * 4, 0)
        face([(px, py, -0.006) for px, py in reversed(ring)], [(0.5, 0.5)] * 8, 0)   # стекло смотрит вниз
    yw = -0.012                                              # плитка под вытяжкой (стена чуть позади)
    face([(0.0, yw, -0.45), (0.5, yw, -0.45), (0.5, yw, 0.0), (0.0, yw, 0.0)],
         [(0.0, 0.0), (0.496, 0.0), (0.496, 1.0), (0.0, 1.0)], 1)
    xs = 0.497                                               # бок шкафа со стеклом (справа от вытяжки)
    face([(xs, yw, -0.22), (xs, -0.32, -0.22), (xs, -0.32, 0.0), (xs, yw, 0.0)],
         [(0.504, 0.0), (1.0, 0.0), (1.0, 1.0), (0.504, 1.0)], 1)
    me = bpy.data.meshes.new("KtHoodLight_nocol")
    bm.to_mesh(me)
    bm.free()
    return me


def build_hood_light():
    vis = "KtHoodLight_nocol"
    remove(vis)
    me = hood_light()
    for name in ("KtHoodLamp", "KtHoodGlow"):
        mt = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        me.materials.append(mt)
    ob = bpy.data.objects.new(vis, me)
    bpy.data.collections["KitchenSmalls"].objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "kt_hood_light.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    ob.location = (0, -15.0, 0)
    print(f"kt_hood_light: {tris(me)} tris")

# ---------------------------------------------------------------- стеклянная крышка плиты
def stove_lid():
    """Крышка плиты откинута и стоит у стены (фото автора): стекло, сверху стальная кромка, внизу петли.
    Начало — как у плиты (левый задний нижний угол), ставится в ту же точку. Материал 0 — сталь (атлас),
    1 — стекло (в Godot прозрачное, kt_stove_glass.tres)."""
    m = Model()
    w, top, ln, lean = 0.50, 0.89, 0.47, 3.0               # ширина, верх плиты, длина крышки, наклон к стене
    xf = T(0, -0.042, top + 0.03) @ rot("X", -lean)          # петли на заднем бортике, верх крышки у самой плитки
    for x0, x1 in ((0.03, 0.07), (w - 0.07, w - 0.03)):     # петли
        m.rbox(x0, x1, -0.006, 0.006, -0.004, 0.03, 0.002, "steel", xf=xf)
    m.rbox(0.004, w - 0.004, -0.007, 0.007, ln - 0.024, ln, 0.003, "steel", xf=xf)   # стальная кромка сверху
    for x0, x1 in ((0.004, 0.010), (w - 0.010, w - 0.004)):  # тонкие бока
        m.rbox(x0, x1, -0.004, 0.004, 0.01, ln - 0.024, 0.0, "steel", xf=xf)
    g = [xf @ Vector(p) for p in ((0.010, 0.0, 0.01), (w - 0.010, 0.0, 0.01), (w - 0.010, 0.0, ln - 0.024),
                                  (0.010, 0.0, ln - 0.024))]
    f = m.face(g, "white", [(0, 0), (1, 0), (1, 1), (0, 1)])
    f.material_index = 1
    f = m.face([p + Vector((0, 0.0005, 0)) for p in reversed(g)], "white", [(0, 1), (1, 1), (1, 0), (0, 0)])
    f.material_index = 1                                     # стекло видно с обеих сторон
    return m


def build_stove_lid():
    vis = "KtStoveLid_nocol"
    remove(vis)
    me = stove_lid().finish(vis, sharp=50)
    me.materials.append(material())
    glass = bpy.data.materials.get("KtStoveGlass") or bpy.data.materials.new("KtStoveGlass")
    me.materials.append(glass)
    ob = bpy.data.objects.new(vis, me)
    bpy.data.collections["KitchenSmalls"].objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "kt_stove_lid.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    ob.location = (0.6, -15.0, 0)
    print(f"kt_stove_lid: {tris(me)} tris")


# ---------------------------------------------------------------- мойка
def rrect(x0, x1, y0, y1, r, n=4, grow=0.0, square=False):
    """Скруглённый прямоугольник против часовой (вид сверху). grow — раздуть наружу;
    square — те же точки, но спроецированы на углы прямоугольника (для перехода к плоскости)."""
    pts = []
    for (cx, cy), a0 in (((x1 - r, y0 + r), -90), ((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90), ((x0 + r, y0 + r), 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            c, sn = math.cos(a), math.sin(a)
            rr = r + grow
            if square:
                rr /= max(abs(c), abs(sn))
            pts.append((cx + rr * c, cy + rr * sn))
    return pts


def sink():
    """Стальная мойка на тумбу 1 м (фото автора): скруглённая чаша слева со сливом и наклонными стенками,
    отбортовка вокруг чаши, справа сушилка с выдавленными рёбрами, бортик у стены, завёрнутый передний край;
    белый кран-водонагреватель; в чаше плетёный коврик, миска с ложкой и тарелка.
    Начало — как у тумбы SinkCabinet (левый задний нижний угол), ставится в ту же точку."""
    m, w, d, z1 = Model(), 1.00, 0.60, 0.88
    yf = -d - 0.01                                           # передний край мойки
    bx0, bx1, by0, by1, br, bd = 0.07, 0.50, -0.51, -0.11, 0.07, 0.17

    def top(x0, x1, y0, y1, reg="sink_steel", z=z1):
        m.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], reg,
               [((x0) / w, (y0 - yf) / -yf), (x1 / w, (y0 - yf) / -yf), (x1 / w, (y1 - yf) / -yf), (x0 / w, (y1 - yf) / -yf)])

    # чаша: кольца сверху вниз, стенки смотрят внутрь
    fl = 0.025                                               # отбортовка вокруг чаши
    rings = [(z1 + 0.004, rrect(bx0, bx1, by0, by1, br)),
             (z1 - 0.012, rrect(bx0, bx1, by0, by1, br)),
             (z1 - bd + 0.025, rrect(bx0 + 0.012, bx1 - 0.012, by0 + 0.012, by1 - 0.012, br - 0.012)),
             (z1 - bd, rrect(bx0 + 0.03, bx1 - 0.03, by0 + 0.03, by1 - 0.03, br - 0.03))]
    vs = [0.0, 0.1, 0.85, 1.0]
    for (za, ra), (zb, rb), va, vb in zip(rings, rings[1:], vs, vs[1:]):
        n = len(ra)
        for k in range(n):
            k1 = (k + 1) % n
            u0, u1 = k / n, (k + 1) / n
            m.face([(ra[k][0], ra[k][1], za), (ra[k1][0], ra[k1][1], za), (rb[k1][0], rb[k1][1], zb), (rb[k][0], rb[k][1], zb)],
                   "sink_bowl", [(u0, 1 - va), (u1, 1 - va), (u1, 1 - vb), (u0, 1 - vb)])
    zb_, rb_ = rings[-1]
    xs = [p[0] for p in rb_]
    ys = [p[1] for p in rb_]
    m.face([(x, y, zb_) for x, y in rb_], "sink_drain",
           [((x - min(xs)) / (max(xs) - min(xs)), (y - min(ys)) / (max(ys) - min(ys))) for x, y in rb_])
    # отбортовка: от края чаши (чуть выпуклая) к прямоугольнику
    r0 = rings[0][1]
    mid = rrect(bx0, bx1, by0, by1, br, grow=fl * 0.5)
    sq = rrect(bx0, bx1, by0, by1, br, grow=fl, square=True)
    for ra, za, rb, zb in ((r0, z1 + 0.004, mid, z1 + 0.006), (mid, z1 + 0.006, sq, z1)):
        n = len(ra)
        for k in range(n):
            k1 = (k + 1) % n
            pts = [(rb[k][0], rb[k][1], zb), (rb[k1][0], rb[k1][1], zb), (ra[k1][0], ra[k1][1], za), (ra[k][0], ra[k][1], za)]
            m.face(pts, "sink_steel", [(p[0] / w, (p[1] - yf) / -yf) for p in pts])
    qx0, qx1, qy0, qy1 = bx0 - fl, bx1 + fl, by0 - fl, by1 + fl
    top(0, qx0, yf, 0)                                       # слева от чаши
    top(qx0, qx1, yf, qy0)                                   # перед чашей
    top(qx0, qx1, qy1, 0)                                    # за чашей
    # сушилка справа: вдавленная площадка с рёбрами
    dx0, dx1, dy0, dy1, dd = 0.57, 0.96, -0.52, -0.10, 0.006
    top(qx1, dx0, yf, 0)
    top(dx1, w, yf, 0)
    top(dx0, dx1, yf, dy0)
    top(dx0, dx1, dy1, 0)
    m.face([(dx0, dy0, z1 - dd), (dx1, dy0, z1 - dd), (dx1, dy1, z1 - dd), (dx0, dy1, z1 - dd)], "sink_drainer",
           [(0, 0), (1, 0), (1, 1), (0, 1)])
    for a, b in (((dx0, dy0), (dx1, dy0)), ((dx1, dy0), (dx1, dy1)), ((dx1, dy1), (dx0, dy1)), ((dx0, dy1), (dx0, dy0))):
        m.face([(b[0], b[1], z1 - dd), (a[0], a[1], z1 - dd), (a[0], a[1], z1), (b[0], b[1], z1)], "sink_bowl",
               [(0, 0), (1, 0), (1, 1), (0, 1)])
    for k in range(9):                                       # рёбра сушилки
        y = dy0 + 0.03 + k * (dy1 - dy0 - 0.06) / 8
        m.rbox(dx0 + 0.03, dx1 - 0.03, y - 0.006, y + 0.006, z1 - dd, z1 - dd + 0.004, 0.002, "sink_steel")
    # кромки: завёрнутый передний край, бортик у стены, правый торец
    m.rbox(0, w, yf - 0.018, yf + 0.002, z1 - 0.04, z1 + 0.004, 0.008, "sink_steel")
    m.rbox(0, w, -0.022, 0, z1, z1 + 0.035, 0.008, "sink_steel")
    m.face([(w, yf, z1 - 0.03), (w, 0, z1 - 0.03), (w, 0, z1), (w, yf, z1)], "sink_steel", [(0, 0), (1, 0), (1, 1), (0, 1)])
    # кран-водонагреватель: белый корпус на ножке, изогнутый носик над чашей, ручка сверху, серая ручка сбоку
    fx, fy = 0.285, -0.075
    m.lathe([(0.026, 0.0, "white", 0), (0.026, 0.010, "white", 0.1), (0.016, 0.022, "white", 0.2),
             (0.016, 0.035, "white", 0.3), (0.032, 0.045, "white", 0.4), (0.034, 0.120, "white", 0.9),
             (0.026, 0.138, "white", 1.0), (0.0, 0.142, "white", 1.0)], 12, xf=T(fx, fy, z1))
    tube(m, [(fx, fy - 0.02, z1 + 0.115), (fx, fy - 0.06, z1 + 0.125), (fx - 0.01, fy - 0.10, z1 + 0.118),
             (fx - 0.02, fy - 0.125, z1 + 0.09)], 0.010, "white", seg=6, rv=[0.012, 0.011, 0.010, 0.008])
    m.rbox(fx - 0.008, fx + 0.008, fy - 0.02, fy + 0.035, z1 + 0.138, z1 + 0.150, 0.004, "white",
           xf=T(0, 0, 0) @ Matrix.Identity(4))
    tube(m, [(fx + 0.032, fy - 0.005, z1 + 0.075), (fx + 0.055, fy - 0.005, z1 + 0.075)], 0.010, "steel", seg=8)
    # в чаше: коврик, миска с ложкой, тарелка
    zf = z1 - bd
    m.rbox(bx0 + 0.07, bx1 - 0.07, by0 + 0.06, by1 - 0.06, zf, zf + 0.004, 0.0, "mat")
    bowl_xf = T(0.25, -0.29, zf + 0.004) @ rot("Y", 18) @ rot("X", -10)
    m.lathe([(0.0, 0.0, "plate", 0), (0.035, 0.0, "plate", 0), (0.040, 0.008, "plate", 0.2), (0.080, 0.050, "plate", 0.8),
             (0.088, 0.062, "plate", 1.0), (0.083, 0.062, "plate", 1.0), (0.075, 0.052, "plate", 0.8),
             (0.032, 0.012, "plate", 0.2), (0.0, 0.012, "plate", 0)], 14, xf=bowl_xf, planar=())
    tube(m, [(bowl_xf @ Vector((0.0, 0.0, 0.015)))[:], (bowl_xf @ Vector((0.08, 0.02, 0.07)))[:],
             (bowl_xf @ Vector((0.16, 0.035, 0.11)))[:]], 0.004, "steel", seg=4)
    m.lathe([(0.0, 0.0, "plate", 0), (0.05, 0.0, "plate", 0), (0.095, 0.014, "plate", 1.0), (0.090, 0.016, "plate", 1.0),
             (0.0, 0.006, "plate", 0)], 14, xf=T(0.36, -0.42, zf + 0.012) @ rot("X", 12), planar=())
    return m


def build_sink():
    vis = "KtSink_nocol"
    remove(vis)
    me = sink().finish(vis, sharp=50)
    me.materials.append(material())
    ob = bpy.data.objects.new(vis, me)
    bpy.data.collections["KitchenSmalls"].objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "kt_sink.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    ob.location = (1.2, -15.0, 0)
    print(f"kt_sink: {tris(me)} tris")



ITEMS = [
    ("kt_microwave", "KtMicrowave", microwave),
    ("kt_breadbox", "KtBreadbox", breadbox),
    ("kt_kettle", "KtKettle", kettle),
    ("kt_power_strip", "KtPowerStrip", power_strip),
    ("kt_saucepans", "KtSaucepans", saucepans),
    ("kt_mugs", "KtMugs", mugs),
    ("kt_spice_jars", "KtSpiceJars", spice_jars),
    ("kt_utensil_crock", "KtUtensilCrock", utensil_crock),
    ("kt_dish_basket", "KtDishBasket", dish_basket),
    ("kt_soap", "KtSoap", soap),
    ("kt_knife_rack", "KtKnifeRack", knife_rack),
    ("kt_picture", "KtPicture", picture),
    ("kt_plant", "KtPlant", plant),
    ("kt_ceiling_lamp", "KtCeilingLamp", ceiling_lamp),
]


def material():
    mt = bpy.data.materials.get("KtSmalls") or bpy.data.materials.new("KtSmalls")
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


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    if bpy.context.window:
        bpy.context.window.scene = sc
    mat = material()
    col = bpy.data.collections.get("KitchenSmalls")
    if not col:
        col = bpy.data.collections.new("KitchenSmalls")
        sc.collection.children.link(col)
    report = []
    for i, (fname, oname, fn) in enumerate(ITEMS):
        vis = oname + "_nocol"
        remove(vis)
        me = fn().finish(vis, sharp=50)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        report.append(f"{fname}: {tris(me)} tris")
        for o in bpy.context.scene.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        ob.location = (i * 0.6, -14.0, 0)
    print("\n".join(report))
    build_hood_light()
    build_stove_lid()
    build_sink()


if __name__ == "__main__":
    build()
