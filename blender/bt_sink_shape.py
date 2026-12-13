"""Форма раковины в ванной (bt_sink) — общая для модели (build_bt_sink.py) и текстуры (build_bt_sink_tex.py).

Раковина по фото автора docs/references/bathroom/01_sink_mirror.webp и 05_sink_closeup.webp: советская
фаянсовая подвесная, 0,50 × 0,42, верх 0,82 м. Сзади у стены широкая плоская полочка (на ней мыльницы и
губка), спереди U-образный толстый скруглённый борт, чаша овальная, шире к нам, слив по центру с хромовым
кольцом и решёткой из шести дырочек, у задней стенки чаши — щель перелива.

Поверхность — один «профиль» колец, которые идут одним обходом: из-под низа чаши наружу к борту, вверх
по борту, через полочку в чашу и вниз к сливу. Каждое кольцо — замкнутый контур (вид сверху) на своей высоте.
Кольца поделены на участки; у каждого участка свой прямоугольник в атласе bt_sink.png:
  under — низ (под бортом и снаружи чаши), развёртка u — по кругу, v — по профилю;
  apron — внешний борт и скругление, развёртка;
  deck  — верх (полочка и борт сверху), проекция сверху;
  bowl  — чаша, развёртка;
  drain — хромовое кольцо слива и решётка, проекция сверху.
Модель берёт точки колец в N местах по кругу, текстура — в любой точке (линейно между кольцами), поэтому
всё нарисованное (потёки, налёт, перелив) ложится по настоящим 3D-координатам.

Оси Blender: X вправо, -Y — от стены к нам, Z вверх. Начало — на полу у стены под серединой раковины.
"""
import math

import numpy as np

Z1 = 0.82                       # верх полочки и борта
N = 40                          # точек по кругу
A0 = math.radians(130)          # шов развёртки — сзади слева у стены (не виден)
D = (0.0, -0.245)               # центр слива
RD = 0.036                      # радиус слива (хромовое кольцо)
DEPTH = 0.145                   # глубина чаши от края до слива
WALL = 0.012                    # толщина фаянса
ZB = Z1 - 0.012 - DEPTH         # дно чаши у слива

SIZE = 512                      # атлас bt_sink.png
# прямоугольники атласа в пикселях (x0, y0, x1, y1), y — сверху вниз
REG = {
    "deck": (0, 0, 256, 216),     # проекция сверху: x -0,25..0,25, y 0 (стена) .. -0,42
    "drain": (256, 0, 384, 128),  # проекция сверху: круг радиуса DR_UV вокруг D
    "pipe": (384, 0, 448, 64),    # сифон — белый пластик
    "nut": (448, 0, 512, 64),     # хромовая гайка выпуска
    "bowl": (0, 216, 512, 408),
    "apron": (0, 408, 512, 472),
    "under": (0, 472, 512, 512),
}
DECK_X, DECK_Y = (-0.25, 0.25), (0.0, -0.42)
DR_UV = 0.038


def sup(a, cx, cy, rx, ryf, ryb, nf, nb):
    """Суперэллипс, сзади (к стене, +y) и спереди со своими радиусом и «квадратностью»."""
    c, s = np.cos(a), np.sin(a)
    back = s > 0
    n = np.where(back, nb, nf)
    ry = np.where(back, ryb, ryf)
    x = cx + rx * np.sign(c) * np.abs(c) ** (2.0 / n)
    y = cy + ry * np.sign(s) * np.abs(s) ** (2.0 / n)
    return x, y


def outer(d):
    """Внешний контур, ужатый на d (сзади у стены не ужимается — там полочка вплотную к стене)."""
    return lambda a: sup(a, 0.0, -0.21, 0.25 - d, 0.21 - d, 0.21, 2.6, 10.0)


def opening(d):
    """Край чаши, раздутый на d."""
    return lambda a: sup(a, 0.0, -0.235, 0.19 + d, 0.15 + d, 0.12 + d, 2.4, 2.6)


def circle(r):
    return lambda a: (D[0] + r * np.cos(a), D[1] + r * np.sin(a))


def blend(f, g, w):
    """Кольцо между двумя контурами: w = 1 — f, w = 0 — g."""
    def h(a):
        fx, fy = f(a)
        gx, gy = g(a)
        return gx + (fx - gx) * w, gy + (fy - gy) * w
    return h


def bowl_ring(theta_deg, grow=0.0):
    """Чаша: сверху почти отвесно, к сливу полого. grow — наружная сторона фаянса (ниже и шире)."""
    t = math.radians(theta_deg)
    return (Z1 - 0.012 - grow - DEPTH * math.sin(t),
            blend(opening(grow), circle(RD + grow), math.cos(t)))


def _sections():
    ext = [bowl_ring(th, WALL) for th in (90, 72, 54, 36, 18.5)]
    under = ext + [(Z1 - 0.072, outer(0.016))]
    apron = [(Z1 - 0.072, outer(0.016)), (Z1 - 0.068, outer(0.006)), (Z1 - 0.052, outer(0.0)),
             (Z1 - 0.012, outer(0.0)), (Z1 - 0.003, outer(0.004)), (Z1, outer(0.012))]
    deck = [(Z1, outer(0.012)), (Z1, opening(0.012))]
    bowl = [(Z1, opening(0.012)), (Z1 - 0.003, opening(0.005))] + \
        [bowl_ring(th) for th in (0, 12, 26, 40, 54, 68, 80, 90)]
    drain = [(ZB, circle(RD)), (ZB + 0.002, circle(RD - 0.001)), (ZB + 0.002, circle(0.031)),
             (ZB - 0.002, circle(0.029))]
    return {"under": under, "apron": apron, "deck": deck, "bowl": bowl, "drain": drain}


SECTIONS = _sections()
GRATE_Z = ZB - 0.002
GRATE_R = 0.029


def angle(u):
    return A0 + 2 * np.pi * np.asarray(u)


def ring_v(rings, samples=64):
    """v каждого кольца 0..1 — по средней длине профиля (чтобы развёртка не тянулась)."""
    a = angle(np.arange(samples) / samples)
    pts = []
    for z, f in rings:
        x, y = f(a)
        pts.append(np.stack([x, y, np.full_like(x, z)], -1))
    d = [np.linalg.norm(p1 - p0, axis=-1).mean() for p0, p1 in zip(pts, pts[1:])]
    acc = np.concatenate([[0.0], np.cumsum(d)])
    return acc / acc[-1]


RING_V = {k: ring_v(v) for k, v in SECTIONS.items()}


def point(section, u, v):
    """3D-точка участка по развёртке (u, v), массивы numpy одной формы."""
    rings, rv = SECTIONS[section], RING_V[section]
    u, v = np.asarray(u, float), np.asarray(v, float)
    a = angle(u)
    j = np.clip(np.searchsorted(rv, v, side="right") - 1, 0, len(rings) - 2)
    out = np.zeros(u.shape + (3,))
    for i in range(len(rings) - 1):
        m = j == i
        if not m.any():
            continue
        (z0, f0), (z1, f1) = rings[i], rings[i + 1]
        t = ((v[m] - rv[i]) / max(rv[i + 1] - rv[i], 1e-9))[..., None]
        x0, y0 = f0(a[m])
        x1, y1 = f1(a[m])
        p0 = np.stack([x0, y0, np.full_like(x0, z0)], -1)
        p1 = np.stack([x1, y1, np.full_like(x1, z1)], -1)
        out[m] = p0 + (p1 - p0) * t
    return out


def uv_of(section, u, v):
    """Развёрточные (u, v) участка → UV атласа (v снизу вверх)."""
    x0, y0, x1, y1 = REG[section]
    return ((x0 + u * (x1 - x0)) / SIZE, 1 - (y0 + v * (y1 - y0)) / SIZE)


def deck_uv(x, y):
    x0, y0, x1, y1 = REG["deck"]
    px = x0 + (x - DECK_X[0]) / (DECK_X[1] - DECK_X[0]) * (x1 - x0)
    py = y0 + (y - DECK_Y[0]) / (DECK_Y[1] - DECK_Y[0]) * (y1 - y0)
    return px / SIZE, 1 - py / SIZE


def drain_uv(x, y):
    x0, y0, x1, y1 = REG["drain"]
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - 2
    return (cx + (x - D[0]) / DR_UV * r) / SIZE, 1 - (cy - (y - D[1]) / DR_UV * r) / SIZE


# ---------------------------------------------------------------- мелочи на раковине (атлас bt_sink_smalls.png)
SMALL = 256
SREG = {
    "mint": (0, 0, 128, 96),        # мятная овальная мыльница, сверху: x ±0,07, y ±0,052
    "white": (128, 0, 256, 96),     # белая прямоугольная мыльница с решёткой, сверху: x ±0,062, y ±0,047
    "soap_worn": (0, 96, 64, 160),  # обмылок в мятной, сверху: x ±0,042, y ±0,025
    "soap_bar": (64, 96, 128, 160), # кусок в белой, сверху: x ±0,04, y ±0,026
    "sponge": (128, 96, 256, 160),  # жёлтый поролон, развёртка по периметру
    "pad": (0, 160, 128, 256),      # чёрный абразив, сверху: x ±0,05, y ±0,034
}
SEXT = {"mint": (0.07, 0.052), "white": (0.062, 0.047), "soap_worn": (0.042, 0.025), "soap_bar": (0.04, 0.026),
        "pad": (0.05, 0.034)}


def small_uv(reg, x, y):
    """Проекция сверху в прямоугольник мелочей (x, y — метры от центра вещи)."""
    x0, y0, x1, y1 = SREG[reg]
    ex, ey = SEXT[reg]
    px = x0 + (x / ex * 0.5 + 0.5) * (x1 - x0)
    py = y0 + (0.5 - y / ey * 0.5) * (y1 - y0)
    return px / SMALL, 1 - py / SMALL


def small_unwrap(reg, u, v):
    x0, y0, x1, y1 = SREG[reg]
    return (x0 + u * (x1 - x0)) / SMALL, 1 - (y0 + v * (y1 - y0)) / SMALL
