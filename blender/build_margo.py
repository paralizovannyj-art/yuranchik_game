# -*- coding: utf-8 -*-
# Марго — новая low-poly модель в PS2-стиле (переработка с нуля, декабрь 2026).
#
# Правила — скилл ps2-style (.claude/skills/ps2-style/SKILL.md). Референсы — docs/references/margo/:
#   margo_sheet.png      — ГЛАВНЫЙ: лист персонажа (спереди / сбоку / сзади, лицо крупно, ткани, глаз);
#   margo_turnaround.png — старый разворот (телосложение совпадает с листом);
#   margo_face_art.png   — старый рисунок лица;
#   margo_photo.png      — фото: пирсинг (септум-кольцо, штанга в левой брови), кожа.
#
# Бюджет ≤ 5000 треугольников (не главный герой), больше всего — лицу: петли вокруг глаз и рта, раздельные
# губы, рот открывает кость Jaw, зубы только в текстуре. Глаза — отдельные low-poly сферы с радужкой.
# Пирсинг и заколка — маленькие отдельные объекты, потом Join в общий меш. Швы, карманы, молния, складки —
# только в текстуре. Один атлас 512×512 (два материала на нём: тело — непрозрачное, волосы — с альфой,
# двусторонние). Материал матовый: specular 0, metallic 0, roughness 1.
# Скелет: те же 15 костей, что у старой Марго (одобренные Idle / Walk / Run переносятся как есть) + Jaw.
#
# Запуск — в открытом Blender (Blender MCP Pro → execute_python или вкладка Scripting), без temp_override:
#   exec(open(r"<ROOT>\blender\build_margo.py", encoding="utf-8").read(),
#        {"YUR_ROOT": r"<ROOT>", "YUR_STAGE": "full", "YUR_PREVIEW": r"<папка для превью>"})
# YUR_STAGE: "geo" — только сетка; "tex" — + атлас; "full" — + скелет, анимации, экспорт characters/margo/
# и blender/margo.blend; "before" — только превью уже открытой модели (кадры «до» для сравнения).
# Оси Blender: Z вверх, персонаж смотрит в -Y (в Godot это +Z), левая сторона персонажа — +X.
import bpy, os, math, shutil, tempfile
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree

ROOT = globals().get("YUR_ROOT", r"C:\Users\mrs\Documents\yuranchik_game")
STAGE = globals().get("YUR_STAGE", "full")
PREVIEW = globals().get("YUR_PREVIEW")
OUT_DIR = os.path.join(ROOT, "characters", "margo")
BLEND = os.path.join(ROOT, "blender", "margo.blend")
REF_DIR = os.path.join(ROOT, "docs", "references", "margo")
NAME = SCENE = "Margo"
ATLAS = 512
BUDGET = 5000
CLIPS = ("Idle", "Walk", "Run")


# =====================================================================================
#  Мелкая математика
# =====================================================================================
def clamp(x, a, b):
    return a if x < a else b if x > b else x


def smooth(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def rad(d):
    return math.radians(d)


def g(x, s):
    return math.exp(-(x / s) ** 2)


def interp(x, table):
    """Кусочно-линейная таблица [(x, y), ...]."""
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return lerp(y0, y1, (x - x0) / (x1 - x0))
    return table[-1][1]


def sellipse(a, bf, bb, th, n=2.2, yc=0.0):
    """Суперэллипс сечения: th = 0 — вперёд (-Y), th > 0 — к +X (левая сторона персонажа)."""
    s, c = math.sin(th), math.cos(th)
    x = a * math.copysign(abs(s) ** (2.0 / n), s)
    b = bf if c > 0 else bb
    y = yc - b * math.copysign(abs(c) ** (2.0 / n), c)
    return x, y


def swap_side(name):
    return name[:-1] + ("R" if name[-1] == "L" else "L") if name[-1] in "LR" else name


# =====================================================================================
#  Построитель меша: вершины с весами костей, грани с UV острова, зоной (tag) и островом атласа
# =====================================================================================
class MB:
    def __init__(s):
        s.co, s.w = [], []
        s.faces, s.fuv, s.ftag, s.fisl, s.fmat, s.fmir, s.fobj = [], [], [], [], [], [], []
        s.obj = "body"

    def v(s, p, w):
        s.co.append(Vector(p))
        s.w.append(dict(w))
        return len(s.co) - 1

    def f(s, ids, uvs, tag, isl, mat=0, mir=False, obj=None):
        ids = tuple(ids)
        uvs = tuple(tuple(u) for u in uvs)
        # вырожденный квад (полюс) -> треугольник
        if len(ids) == 4 and len(set(ids)) == 3:
            k = [i for i in range(4) if ids[i] == ids[(i + 1) % 4]][0]
            keep = [i for i in range(4) if i != (k + 1) % 4]
            ids = tuple(ids[i] for i in keep)
            uvs = tuple(uvs[i] for i in keep)
        s.faces.append(ids)
        s.fuv.append(uvs)
        s.ftag.append(tag)
        s.fisl.append(isl)
        s.fmat.append(mat)
        s.fmir.append(mir)
        s.fobj.append(obj or s.obj)
        return len(s.faces) - 1

    def normal(s, fi):
        P = [s.co[i] for i in s.faces[fi]]
        n = Vector()
        for k in range(len(P)):
            a, b = P[k], P[(k + 1) % len(P)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        return n

    def center(s, fi):
        P = [s.co[i] for i in s.faces[fi]]
        return sum(P, Vector()) / len(P)

    def flip(s, fi):
        s.faces[fi] = tuple(reversed(s.faces[fi]))
        s.fuv[fi] = tuple(reversed(s.fuv[fi]))

    def orient(s, fids, inside=None, toward=None, direction=None):
        """Нормали наружу от точки inside (или функции центр -> точка), к точке toward или по направлению."""
        for fi in fids:
            n, c = s.normal(fi), s.center(fi)
            if inside is not None:
                ip = inside(c) if callable(inside) else Vector(inside)
                bad = n.dot(c - ip) < 0
            elif toward is not None:
                bad = n.dot(Vector(toward) - c) < 0
            else:
                bad = n.dot(Vector(direction)) < 0
            if bad:
                s.flip(fi)

    def unify(s):
        """Проход очистки: согласовать обход граней внутри каждого связного куска (рот, глазницы, капюшон).
        Направление куска — то, за которое «голосует» большинство граней (по площади) после orient()."""
        edges = {}
        for fi, ids in enumerate(s.faces):
            for k in range(len(ids)):
                a, b = ids[k], ids[(k + 1) % len(ids)]
                edges.setdefault((min(a, b), max(a, b)), []).append(fi)

        def fwd(fi, a, b):
            ids = s.faces[fi]
            k = ids.index(a)
            return ids[(k + 1) % len(ids)] == b
        seen = [False] * len(s.faces)
        fixed = 0
        for seed in range(len(s.faces)):
            if seen[seed]:
                continue
            comp, flipme, stack = [seed], {seed: False}, [seed]
            seen[seed] = True
            while stack:
                fi = stack.pop()
                ids = s.faces[fi]
                for k in range(len(ids)):
                    a, b = ids[k], ids[(k + 1) % len(ids)]
                    nb = edges[(min(a, b), max(a, b))]
                    if len(nb) != 2:
                        continue                     # неманифолдные рёбра не связывают
                    g = nb[0] if nb[1] == fi else nb[1]
                    if seen[g]:
                        continue
                    # согласованные соседи проходят общее ребро в разные стороны
                    same = fwd(fi, a, b) ^ flipme[fi]
                    flipme[g] = (fwd(g, a, b) == same)
                    seen[g] = True
                    comp.append(g)
                    stack.append(g)
            vote = sum(s.normal(fi).length * (-1 if flipme[fi] else 1) for fi in comp)
            for fi in comp:
                if flipme[fi] != (vote < 0):
                    s.flip(fi)
                    fixed += 1
        return fixed

    def mirror(s, fids):
        """Зеркальная копия граней (x -> -x): вершины на оси общие, веса L <-> R, UV те же (общий остров)."""
        key = lambda p: (round(p.x, 6), round(p.y, 6), round(p.z, 6))
        index = {}
        for i, p in enumerate(s.co):
            index.setdefault(key(p), i)
        vmap, out = {}, []
        for fi in fids:
            ids = []
            for i in s.faces[fi]:
                if i not in vmap:
                    p = s.co[i]
                    q = Vector((-p.x, p.y, p.z))
                    j = index.get(key(q))
                    if j is None:
                        j = s.v(q, {swap_side(k): x for k, x in s.w[i].items()})
                        index[key(q)] = j
                    vmap[i] = j
                ids.append(vmap[i])
            out.append(s.f(tuple(reversed(ids)), tuple(reversed(s.fuv[fi])), s.ftag[fi], s.fisl[fi], s.fmat[fi],
                           True, s.fobj[fi]))
        return out


def loft(mb, rings, tag, isl, closed=True, mat=0, skip=None, tagfn=None, inside=None, toward=None):
    """Полоса граней между кольцами вершин. UV острова: u — длина по кольцу, v — расстояние между кольцами (м)."""
    n = len(rings[0])
    cols = n if closed else n - 1
    U = []
    for r in rings:
        u = [0.0]
        for j in range(cols):
            u.append(u[-1] + (mb.co[r[(j + 1) % n]] - mb.co[r[j]]).length)
        U.append(u)
    ubar = [sum(U[i][j] for i in range(len(rings))) / len(rings) for j in range(cols + 1)]
    V = [0.0]
    for i in range(len(rings) - 1):
        V.append(V[-1] + sum((mb.co[rings[i + 1][j]] - mb.co[rings[i][j]]).length for j in range(n)) / n)
    fids = []
    for i in range(len(rings) - 1):
        for j in range(cols):
            if skip and skip(i, j):
                continue
            j1 = (j + 1) % n
            ids = (rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j])
            if len(set(ids)) < 3:
                continue
            uv = ((ubar[j], -V[i]), (ubar[j + 1], -V[i]), (ubar[j + 1], -V[i + 1]), (ubar[j], -V[i + 1]))
            fids.append(mb.f(ids, uv, tagfn(i, j) if tagfn else tag, isl, mat))
    if inside is not None or toward is not None:
        mb.orient(fids, inside=inside, toward=toward)
    return fids


def ngon(mb, ids, tag, isl, direction, mat=0):
    """Крышка-веер из центра многоугольника (UV — плоская проекция)."""
    P = [mb.co[i] for i in ids]
    c = sum(P, Vector()) / len(P)
    d = Vector(direction).normalized()
    ax = d.orthogonal().normalized()
    ay = d.cross(ax)
    w = {}
    for i in ids:
        for k, x in mb.w[i].items():
            w[k] = w.get(k, 0.0) + x / len(ids)
    ci = mb.v(c, w)
    uv = lambda p: ((p - c).dot(ax), (p - c).dot(ay))
    fids = []
    for k in range(len(ids)):
        a, b = ids[k], ids[(k + 1) % len(ids)]
        fids.append(mb.f((a, b, ci), (uv(mb.co[a]), uv(mb.co[b]), (0, 0)), tag, isl, mat))
    mb.orient(fids, direction=d)
    return fids


# =====================================================================================
#  Скелет — как у старой Марго (анимации переносятся без изменений) + кость челюсти Jaw
# =====================================================================================
BONES = [  # имя, родитель, голова, хвост, ось Z кости (задаёт крен)
    ("Pelvis", None, (0, -0.015, 0.875), (0, -0.015, 0.985), (0, -1, 0)),
    ("Spine", "Pelvis", (0, -0.012, 0.985), (0, -0.006, 1.36), (0, -0.9999, 0.016)),
    ("Head", "Spine", (0, -0.0122, 1.4055), (0, -0.0034, 1.653), (0, -0.9994, 0.0355)),
    ("UpperArmL", "Spine", (0.15, 0.005, 1.315), (0.2433, 0.009, 1.0616), (0.3196, 0.9382, 0.1326)),
    ("ForearmL", "UpperArmL", (0.2433, 0.009, 1.0616), (0.3073, -0.013, 0.8881), (0.3627, 0.9318, 0.0155)),
    ("HandL", "ForearmL", (0.3073, -0.013, 0.8881), (0.3313, -0.025, 0.7981), (0.2808, 0.9583, -0.0529)),
    ("UpperArmR", "Spine", (-0.15, 0.005, 1.315), (-0.2433, 0.009, 1.0616), (-0.3196, 0.9382, 0.1326)),
    ("ForearmR", "UpperArmR", (-0.2433, 0.009, 1.0616), (-0.3073, -0.013, 0.8881), (-0.3627, 0.9318, 0.0155)),
    ("HandR", "ForearmR", (-0.3073, -0.013, 0.8881), (-0.3313, -0.025, 0.7981), (-0.2808, 0.9583, -0.0529)),
    ("ThighL", "Pelvis", (0.085, -0.02, 0.865), (0.093, -0.008, 0.475), (0.0199, 0.9993, 0.0312)),
    ("ShinL", "ThighL", (0.093, -0.008, 0.475), (0.113, 0.018, 0.105), (0.0501, 0.9961, 0.0727)),
    ("FootL", "ShinL", (0.113, 0.018, 0.105), (0.135, -0.115, 0.035), (0.5365, 0.4608, -0.707)),
    ("ThighR", "Pelvis", (-0.085, -0.02, 0.865), (-0.093, -0.008, 0.475), (-0.0199, 0.9993, 0.0312)),
    ("ShinR", "ThighR", (-0.093, -0.008, 0.475), (-0.113, 0.018, 0.105), (-0.0501, 0.9961, 0.0727)),
    ("FootR", "ShinR", (-0.113, 0.018, 0.105), (-0.135, -0.115, 0.035), (-0.5365, 0.4608, -0.707)),
    # челюсть: шарнир у височно-нижнечелюстного сустава, хвост — к подбородку; вращение вокруг X открывает рот
    ("Jaw", "Head", (0, -0.004, 1.515), (0, -0.062, 1.470), None),
]


# =====================================================================================
#  ГОЛОВА: форма черепа (суперэллипсы по высоте) + рельеф лица; топология — развёртка половины головы,
#  на ней заданы петли вокруг глаза и рта, раздельные губы, контур носа; остальное — треугольники CDT.
# =====================================================================================
HY = 0.0                                       # центр головы по Y
HEAD_T = [  # z спереди, z сзади, полуширина, глубина вперёд, глубина назад
    (1.448, 1.492, 0.024, 0.040, 0.052),     # под подбородком (внутри горла водолазки)
    (1.458, 1.497, 0.034, 0.056, 0.056),
    (1.466, 1.502, 0.042, 0.066, 0.060),     # низ подбородка
    (1.478, 1.508, 0.050, 0.070, 0.064),
    (1.492, 1.515, 0.056, 0.072, 0.069),     # рот
    (1.506, 1.523, 0.061, 0.073, 0.074),
    (1.519, 1.532, 0.065, 0.073, 0.078),     # кончик носа
    (1.536, 1.544, 0.068, 0.073, 0.083),     # скулы
    (1.557, 1.560, 0.070, 0.073, 0.086),     # глаза
    (1.575, 1.576, 0.071, 0.074, 0.087),     # брови
    (1.600, 1.600, 0.070, 0.072, 0.086),     # лоб
    (1.622, 1.622, 0.065, 0.066, 0.080),
    (1.640, 1.640, 0.054, 0.052, 0.066),
    (1.652, 1.652, 0.038, 0.034, 0.046),
    (1.658, 1.658, 0.020, 0.018, 0.026),
]
Z_BOT, Z_TOP = HEAD_T[0][0], HEAD_T[-1][0]
EYE_X, EYE_Z = 0.030, 1.557                    # центр левого глаза (лист: глаза 62 px при 0.00096 м/px)
RE = 0.0120                                    # радиус глазного яблока
EC = Vector((EYE_X, -0.054, EYE_Z))            # центр глазного яблока: передняя точка y = -0.066
MZ = 1.4955                                    # линия смыкания губ
NZ = 0.004                                     # нос выше исходной разметки (сверка с листом)
S_BACK = 0.175                                 # развёртка: s = доля полуокружности × S_BACK

NOSE_PROF = [(1.5085, 0.0), (1.512, 0.005), (1.5165, 0.012), (1.523, 0.0165), (1.530, 0.0135), (1.544, 0.0085),
             (1.557, 0.0042), (1.568, 0.0016), (1.580, 0.0)]
NOSE_W = [(1.509, 0.0065), (1.519, 0.0085), (1.530, 0.0068), (1.548, 0.0055), (1.570, 0.0075)]


def head_row(zf):
    rows = HEAD_T
    if zf <= rows[0][0]:
        return rows[0][1:]
    for r0, r1 in zip(rows, rows[1:]):
        if zf <= r1[0]:
            t = (zf - r0[0]) / (r1[0] - r0[0])
            return tuple(lerp(r0[k], r1[k], t) for k in range(1, 5))
    return rows[-1][1:]


def head_n(th):
    return 2.3 if math.cos(th) > 0 else 2.0


def head_base(th, zf, off=0.0):
    zb, a, bf, bb = head_row(zf)
    x, y = sellipse(a + off, bf + off, bb + off, th, head_n(th), HY)
    return Vector((x, y, zf + (zb - zf) * (1 - math.cos(th)) / 2))


def theta_of(x, zf):
    """Обратная к head_base для передней половины: угол по координате x."""
    zb, a, bf, bb = head_row(zf)
    r = min(abs(x) / a, 0.9999)
    return math.copysign(math.asin(r ** (2.3 / 2)), x)


_ARC = {}


def half_arc(zf):
    k = round(zf, 5)
    if k not in _ARC:
        _ARC[k] = arc_len(math.pi, zf)
    return _ARC[k]


def arc_len(th, zf, steps=40):
    tot, prev = 0.0, head_base(0.0, zf)
    for k in range(1, steps + 1):
        p = head_base(th * k / steps, zf)
        tot += math.hypot(p.x - prev.x, p.y - prev.y)
        prev = p
    return tot


def chart_s(th, zf):
    return arc_len(abs(th), zf) / half_arc(zf) * S_BACK


def face_fwd(x, z):
    """Рельеф лица: насколько точка выдвинута вперёд (м) относительно черепа."""
    ax = abs(x)
    f = 0.0
    f -= 0.0058 * g(ax - EYE_X, 0.0145) * g(z - EYE_Z, 0.0105)                      # глазницы
    f += 0.0026 * g(z - 1.5745, 0.0065) * (1 - smooth((ax - 0.046) / 0.014))         # надбровья
    f += interp(z, NOSE_PROF) * g(ax, interp(z, NOSE_W))                              # переносица и нос
    f += 0.0050 * g(ax - 0.0105, 0.0045) * g(z - 1.5175, 0.0042)                     # крылья носа
    f += 0.0042 * g(ax - 0.043, 0.013) * g(z - 1.534, 0.012)                         # скулы
    f -= 0.0018 * g(ax - 0.040, 0.012) * g(z - 1.508, 0.010)                         # под скулами
    lip = 1 - smooth((ax - 0.0165) / 0.0065)
    f += 0.0058 * g(z - (MZ + 0.0052), 0.0042) * lip                                  # верхняя губа
    f += 0.0070 * g(z - (MZ - 0.0058), 0.0048) * lip                                  # нижняя губа (полнее)
    f -= 0.0026 * g(ax - 0.0225, 0.0042) * g(z - MZ, 0.0045)                         # уголки рта
    f -= 0.0011 * g(ax, 0.0028) * g(z - (MZ + 0.010), 0.004)                         # желобок над губой
    f -= 0.0020 * g(ax, 0.012) * g(z - 1.4775, 0.0035)                               # ямка под губой
    f += 0.0036 * g(ax, 0.013) * g(z - 1.4695, 0.0070)                               # подбородок
    return f


def head_point(th, zf):
    p = head_base(th, zf)
    fr = smooth((math.cos(th) - 0.10) / 0.45)
    p.y -= face_fwd(p.x, p.z) * fr
    return p


def face_xyz(x, z):
    return head_point(theta_of(x, z), z)


def eye_sphere_y(dx, dz, r):
    return EC.y - math.sqrt(max(0.0, r * r - dx * dx - dz * dz))


def jaw_w(x, z, th=0.0):
    """Вес кости челюсти для кожи лица (подбородок и низ лица ниже рта)."""
    if math.cos(th) < 0.2:
        return 0.0
    return smooth((MZ - 0.004 - z) / 0.012) * (1 - smooth((abs(x) - 0.036) / 0.026))


class Chart:
    """Точки развёртки половины головы (x >= 0): s — доля полуокружности, z — высота спереди."""

    def __init__(s):
        s.pts, s.pos, s.w, s.role = [], [], [], []
        s.edges = []

    def add(s, th, zf, pos=None, w=None, role=None):
        s.pts.append((chart_s(th, zf), zf, th))
        s.pos.append(pos)
        s.w.append(w)
        s.role.append(role)
        return len(s.pts) - 1

    def add_xz(s, x, z, pos=None, w=None, role=None):
        return s.add(theta_of(x, z), z, pos, w, role)

    def chain(s, ids, closed=False):
        for a, b in zip(ids, ids[1:] + (ids[:1] if closed else [])):
            s.edges.append((a, b))


def eye_loop(k, sx=1.0, sz_up=1.0, sz_lo=1.0, sx_in=None):
    """Точка k (0..9) миндалевидной петли вокруг левого глаза; 0 — наружный уголок."""
    hw, hu, hl = 0.0122, 0.0058, 0.0042
    ph = 2 * math.pi * k / 10
    c, s = math.cos(ph), math.sin(ph)
    dx = hw * c * (sx if c >= 0 or sx_in is None else sx_in)
    if s > 0:
        dx -= 0.0014 * s                                       # верхнее веко выше ближе к носу
        dz = hu * s * sz_up
    else:
        dz = hl * s * sz_lo
    return dx, dz


LIP_X = [0.0, 0.0045, 0.0115, 0.0180, 0.0215]               # линия смыкания губ: центр .. уголок
LIP_UP = [(0.0, MZ + 0.0066), (0.0045, MZ + 0.0077), (0.0115, MZ + 0.0063), (0.0180, MZ + 0.0031),
          (0.0248, MZ - 0.0010)]                              # контур верхней губы (лук Купидона)
LIP_LO = [(0.0180, MZ - 0.0050), (0.0115, MZ - 0.0088), (0.0045, MZ - 0.0101), (0.0, MZ - 0.0103)]
AROUND = [(0.0, MZ + 0.0125), (0.0070, MZ + 0.0122), (0.0165, MZ + 0.0105), (0.0265, MZ + 0.0058),
          (0.0315, MZ - 0.0015), (0.0265, MZ - 0.0095), (0.0165, MZ - 0.0148), (0.0070, MZ - 0.0168),
          (0.0, MZ - 0.0172)]
CORNER_DZ = -0.0012                                           # уголки рта чуть опущены (хмурая)


def build_head_chart():
    C = Chart()
    feat = []          # точки особенностей (для зазора сетки)
    polys = []         # многоугольники, внутри которых сетки нет
    holes = []         # дыры (разрез глаза, щель рта)

    # --- глаз: три петли по 10 точек + радиальные рёбра ---
    L = []
    for li, (sx, su, sl, sxi, rr, mixk) in enumerate([(1.0, 1.0, 1.0, None, RE + 0.0010, 1.0),
                                                     (1.32, 1.75, 1.55, 1.22, RE + 0.0042, 0.55),
                                                     (1.95, 2.65, 2.35, 1.62, None, 0.0)]):
        ids = []
        for k in range(10):
            dx, dz = eye_loop(k, sx, su, sl, sxi)
            x, z = EYE_X + dx, EYE_Z + dz
            fp = face_xyz(x, z)
            if rr is not None:
                ys = eye_sphere_y(dx, dz, rr)
                y = lerp(fp.y, ys, mixk) if li else ys
                fp = Vector((fp.x, y, fp.z)) if li else Vector((x, y, z))
            ids.append(C.add_xz(x, z, pos=fp, w={"Head": 1.0}, role=("eye", li, k)))
        C.chain(ids, closed=True)
        L.append(ids)
        feat += ids
    for k in range(10):
        C.edges += [(L[0][k], L[1][k]), (L[1][k], L[2][k])]
    holes.append(L[0])
    polys.append(L[2])

    # --- рот: линия смыкания (верх / низ отдельно), контур губ, кольцо вокруг рта ---
    gap = 0.0010
    up = []
    for k, x in enumerate(LIP_X[:-1]):
        zc = MZ + gap * (1 - k / 4)
        p = face_xyz(x, MZ)
        p.z = MZ + CORNER_DZ * (x / 0.0215) ** 2
        up.append(C.add_xz(x, zc, pos=p, w={"Head": 1.0}, role=("lip_up", k)))
    pc = face_xyz(LIP_X[-1], MZ)
    pc.z = MZ + CORNER_DZ
    corner = C.add_xz(LIP_X[-1], MZ, pos=pc, w={"Head": 0.55, "Jaw": 0.45}, role=("lip_corner",))
    lo = []
    for k, x in enumerate(LIP_X[:-1]):
        zc = MZ - gap * (1 - k / 4)
        p = face_xyz(x, MZ)
        p.z = MZ + CORNER_DZ * (x / 0.0215) ** 2
        lo.append(C.add_xz(x, zc, pos=p, w={"Jaw": 1.0}, role=("lip_lo", k)))
    line = up + [corner] + list(reversed(lo))                  # 9 точек: центр-верх .. уголок .. центр-низ
    C.chain(line)
    holes.append(line)
    m1 = []
    for k, (x, z) in enumerate(LIP_UP + LIP_LO):
        w = {"Head": 1.0} if k < 4 else ({"Head": 0.6, "Jaw": 0.4} if k == 4 else {"Jaw": 1.0})
        m1.append(C.add_xz(x, z + (CORNER_DZ if k == 4 else 0.0), w=w, role=("lip_border", k)))
    C.chain(m1)
    m2 = []
    for k, (x, z) in enumerate(AROUND):
        w = {"Head": 1.0} if k < 4 else ({"Head": 0.6, "Jaw": 0.4} if k == 4 else {"Head": 0.1, "Jaw": 0.9})
        m2.append(C.add_xz(x, z, w=w, role=("mouth_ring", k)))
    C.chain(m2)
    for k in range(9):
        C.edges += [(line[k], m1[k]), (m1[k], m2[k])]
    feat += line + m1 + m2
    polys.append(m2)

    # --- нос: контур крыльев и спинки, точки на оси ---
    nose = [(0.0, 1.567), (0.0055, 1.560), (0.0063, 1.548), (0.0072, 1.535), (0.0102, 1.5255), (0.0132, 1.5175),
            (0.0104, 1.5118), (0.0046, 1.5122), (0.0, 1.5102)]
    nids = [C.add_xz(x, z, role=("nose", k)) for k, (x, z) in enumerate(nose)]
    C.chain(nids)
    inner = [C.add_xz(x, z, role=("nose_in", k)) for k, (x, z) in
             enumerate([(0.0, 1.554), (0.0, 1.541), (0.0, 1.531), (0.0, 1.5235), (0.0, 1.5165), (0.0046, 1.5215),
                        (0.0040, 1.5325), (0.0034, 1.5445)])]
    feat += nids + inner
    polys.append(nids)

    # --- брови, скулы, линия челюсти (просто точки, задают силуэт) ---
    for x, z in [(0.012, 1.5705), (0.022, 1.5755), (0.033, 1.5772), (0.043, 1.5745), (0.052, 1.5690),
                 (0.044, 1.5330), (0.012, 1.4665), (0.024, 1.4700), (0.036, 1.4770), (0.047, 1.4870),
                 (0.0555, 1.4990), (0.0615, 1.5130)]:
        feat.append(C.add_xz(x, z, role=("feat",)))

    # --- фоновая сетка: спереди часто (≈ 8.5 мм), сзади и сверху редко (под волосами) ---
    rows = [1.448, 1.456, 1.464] + [round(1.4725 + 0.0085 * i, 4) for i in range(19)] + [1.632, 1.645, 1.658]
    feat_xy = [C.pts[i][:2] for i in feat]

    def inside(poly, p):
        P = [C.pts[i][:2] for i in poly]
        # замыкаем по оси симметрии (s = 0), если многоугольник открыт к оси
        if P[0][0] < 1e-9 and P[-1][0] < 1e-9:
            P = P + [(0.0, P[-1][1])]
        x, y = p
        c = False
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                c = not c
        return c

    for zf in rows:
        top = zf > 1.63
        ths = []
        if top:
            ths = [rad(d) for d in range(0, 181, 30)]
        else:
            s80 = chart_s(rad(80), zf)
            ns = max(1, round(s80 / 0.0088))
            # шаг по s спереди — переводим в угол поиском
            for k in range(ns + 1):
                target = s80 * k / ns
                lo_, hi_ = 0.0, rad(80)
                for _ in range(30):
                    mid = (lo_ + hi_) / 2
                    if chart_s(mid, zf) < target:
                        lo_ = mid
                    else:
                        hi_ = mid
                ths.append((lo_ + hi_) / 2)
            ths += [rad(d) for d in (105, 130, 155, 180)] if zf > 1.53 else [rad(d) for d in (110, 145, 180)]
        for ci, th in enumerate(ths):
            p = (chart_s(th, zf), zf)
            edge = th < 1e-6 or th > math.pi - 1e-6
            # под волосами сетка редкая: каждый третий столбец и через ряд
            if not top and not edge and zf > hairline_z(th) + 0.012 and (ci % 3 or rows.index(zf) % 2):
                continue
            if not edge or zf not in (rows[0], rows[-1]):
                if any(inside(poly, p) for poly in polys):
                    continue
                if any(math.hypot(p[0] - q[0], p[1] - q[1]) < 0.0052 for q in feat_xy):
                    continue
            C.add(th, zf, role=("grid", zf))
    return C, holes


def build_head(mb):
    C, holes = build_head_chart()
    verts = [Vector((s, z)) for s, z, th in C.pts]
    out = delaunay_2d_cdt(verts, C.edges, [], 0, 1e-7, True)
    ov, oe, of, orig_v = out[0], out[1], out[2], out[3]
    if len(ov) != len(verts):
        raise RuntimeError("CDT добавил точки (пересечение рёбер): %d -> %d" % (len(verts), len(ov)))
    omap = [o[0] if o else None for o in orig_v]

    def inpoly(poly, p):
        P = [C.pts[i][:2] for i in poly]
        if P[0][0] < 1e-9 and P[-1][0] < 1e-9:
            P = P + [(0.0, P[-1][1])]
        x, y = p
        c = False
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                c = not c
        return c

    tris = []
    for f in of:
        ids = [omap[i] for i in f]
        cs = sum(C.pts[i][0] for i in ids) / 3, sum(C.pts[i][1] for i in ids) / 3
        if any(inpoly(h, cs) for h in holes):
            continue
        if all(C.pts[i][0] < 1e-9 for i in ids) or all(C.pts[i][0] > S_BACK - 1e-9 for i in ids):
            continue                                 # «плавник» на оси: зеркалится сам в себя
        tris.append(ids)

    # 3D-вершины половины + зеркальная половина (общие точки на оси s = 0 и s = S_BACK)
    vid, vidm = {}, {}
    for i, (s, z, th) in enumerate(C.pts):
        p = C.pos[i] if C.pos[i] is not None else head_point(th, z)
        if C.w[i] is not None:
            w = C.w[i]
        else:
            wj = jaw_w(p.x, p.z, th)
            w = {"Head": 1 - wj, "Jaw": wj} if wj > 0.001 else {"Head": 1.0}
        if s < 1e-9 or s > S_BACK - 1e-9:
            p = Vector((0.0, p.y, p.z))
            vid[i] = vidm[i] = mb.v(p, w)
        else:
            vid[i] = mb.v(p, w)
            vidm[i] = mb.v(Vector((-p.x, p.y, p.z)), {swap_side(k): x for k, x in w.items()})
    fids = []
    for ids in tris:
        uv = [C.pts[i][:2] for i in ids]
        ang = max(abs(C.pts[i][2]) for i in ids)
        isl = "face" if sum(C.pts[i][0] for i in ids) / 3 < 0.115 else "scalp"
        a = mb.f([vid[i] for i in ids], uv, "face" if isl == "face" else "scalp", isl)
        b = mb.f([vidm[i] for i in reversed(ids)], [(-u, v) for u, v in reversed(uv)],
                 "face" if isl == "face" else "scalp", isl)
        fids += [a, b]
    # макушка — веер к полюсу
    toprow = sorted([i for i, (s, z, th) in enumerate(C.pts) if abs(z - Z_TOP) < 1e-6], key=lambda i: C.pts[i][0])
    pole = mb.v((0.0, HY + 0.002, Z_TOP + 0.0035), {"Head": 1.0})
    for a, b in zip(toprow, toprow[1:]):
        sa, sb = C.pts[a][0], C.pts[b][0]
        uv = ((sa, Z_TOP), (sb, Z_TOP), ((sa + sb) / 2, Z_TOP + 0.006))
        fids.append(mb.f((vid[a], vid[b], pole), uv, "scalp", "scalp"))
        fids.append(mb.f((vidm[b], vidm[a], pole), ((-sb, Z_TOP), (-sa, Z_TOP), (-(sa + sb) / 2, Z_TOP + 0.006)),
                         "scalp", "scalp"))
    mb.orient(fids, inside=(0, HY, 1.55))

    # --- линия смыкания губ (полное кольцо 16 точек) -> «мешок» рта внутрь (зубы — в текстуре) ---
    role_id = {C.role[i]: i for i in range(len(C.pts)) if C.role[i]}
    half = [role_id[("lip_up", k)] for k in range(4)] + [role_id[("lip_corner",)]] + \
           [role_id[("lip_lo", k)] for k in (3, 2, 1, 0)]
    ring = [vid[i] for i in half] + [vidm[i] for i in reversed(half[1:-1])]
    mc = Vector((0.0, -0.066, MZ - 0.001))
    rings = [ring]
    for depth, sc in ((0.007, 0.80), (0.017, 0.50)):
        r = []
        for i in ring:
            p = mb.co[i]
            q = Vector((p.x * sc, p.y + depth, mc.z + (p.z - mc.z) * sc * 1.6))
            r.append(mb.v(q, dict(mb.w[i])))
        rings.append(r)
    mf = loft(mb, rings, "mouth", "mouth", toward=(0.0, -0.10, MZ))
    back = rings[-1]
    cidx = mb.v((0.0, mb.co[back[0]].y + 0.004, mc.z), {"Head": 0.5, "Jaw": 0.5})
    for k in range(len(back)):
        a, b = back[k], back[(k + 1) % len(back)]
        mf.append(mb.f((a, b, cidx), ((k * 0.004, 0), ((k + 1) * 0.004, 0), ((k + 0.5) * 0.004, 0.01)),
                       "mouth", "mouth_back"))
    mb.orient(mf[-len(back):], toward=(0.0, -0.10, MZ))

    # --- веко-обод -> короткий «карман» глазницы внутрь (чтобы не просвечивало мимо яблока) ---
    lid = [role_id[("eye", 0, k)] for k in range(10)]
    for side, vmap in ((1, vid), (-1, vidm)):
        r0 = [vmap[i] for i in lid]
        ec = Vector((side * EC.x, EC.y, EC.z))
        r1 = []
        for i in r0:
            p = mb.co[i]
            q = ec + (p - ec) * 0.62 + Vector((0, 0.004, 0))
            r1.append(mb.v(q, {"Head": 1.0}))
        sf = loft(mb, [r0, r1], "socket", "socket", toward=(side * EC.x, EC.y - 0.05, EC.z))
        if side < 0:
            for fi in sf:
                mb.fmir[fi] = True
    return {"chart_pts": len(C.pts), "role_id": role_id, "vid": vid, "vidm": vidm}


def build_eyes(mb):
    """Глазные яблоки — отдельные low-poly сферы (передняя часть, 10 сегментов) с радужкой в текстуре."""
    mb.obj = "eyes"
    rings_deg = [18, 33, 55, 80, 102]
    fids = []
    for side in (1, -1):
        c = Vector((side * EC.x, EC.y, EC.z))
        pole = mb.v(c + Vector((0, -RE, 0)), {"Head": 1.0})
        rings = []
        for d in rings_deg:
            r = []
            for k in range(10):
                ph = 2 * math.pi * k / 10
                st, ct = math.sin(rad(d)), math.cos(rad(d))
                r.append(mb.v(c + Vector((RE * st * math.cos(ph) * side, -RE * ct, RE * st * math.sin(ph))),
                              {"Head": 1.0}))
            rings.append(r)
        uv = lambda i: ((mb.co[i].x - c.x) * side, mb.co[i].z - c.z)
        sf = []
        for k in range(10):
            a, b = rings[0][k], rings[0][(k + 1) % 10]
            sf.append(mb.f((pole, a, b), (uv(pole), uv(a), uv(b)), "eye", "eye"))
        for i in range(len(rings) - 1):
            for k in range(10):
                k1 = (k + 1) % 10
                ids = (rings[i][k], rings[i][k1], rings[i + 1][k1], rings[i + 1][k])
                sf.append(mb.f(ids, [uv(j) for j in ids], "eye", "eye"))
        mb.orient(sf, inside=c)
        if side < 0:
            for fi in sf:
                mb.fmir[fi] = True
        fids += sf
    mb.obj = "body"
    return fids


# =====================================================================================
#  ВОЛОСЫ: «шапочка» на черепе, «занавес» до плеч (каре), пряди-карточки у лица; заколка
# =====================================================================================
def head_z_bottom(th):
    zb, a, bf, bb = head_row(Z_BOT)
    return Z_BOT + (zb - Z_BOT) * (1 - math.cos(th)) / 2


def hair_pt(th, z, off):
    """Точка волос на высоте z: над челюстью — по форме головы, ниже — по эллипсу вокруг шеи."""
    zz = max(z, 1.476)
    lo_, hi_ = Z_BOT, Z_TOP                        # ищем zf, при котором head_base(th, zf).z == zz
    for _ in range(30):
        mid = (lo_ + hi_) / 2
        if head_base(th, mid).z < zz:
            lo_ = mid
        else:
            hi_ = mid
    zf = (lo_ + hi_) / 2
    zb, a, bf, bb = head_row(zf)
    k = smooth((1.476 - z) / 0.05)
    a, bf, bb = lerp(a, 0.064, k), lerp(bf, 0.062, k), lerp(bb, 0.080, k)
    x, y = sellipse(a + off, bf + off, bb + off, th, head_n(th), HY)
    return Vector((x, y, z))


def hairline_z(th):
    d = abs(math.degrees(th))
    if d < 50:
        return 1.622 - 0.050 * smooth((d - 3) / 36)                # пробор по центру, волосы закрывают углы лба
    return 1.572


HAIR_COLS = [0, 18, 36, 54, 72, 90, 108, 126, 144, 162, 180, -162, -144, -126, -108, -90, -72, -54, -36, -18]
CUR_COLS = [54, 68, 86, 106, 126, 152, 180, -152, -126, -106, -86, -68, -54]
CUR_ROWS = [(1.638, 0.002), (1.590, 0.019), (1.540, 0.026), (1.498, 0.033), (1.458, 0.042), (1.416, 0.050)]


def build_hair(mb):
    W = {"Head": 1.0}
    rings = []
    for lv in range(5):
        ids = []
        for d in HAIR_COLS:
            th = rad(d)
            if lv == 0:
                z = hairline_z(th)
                p = hair_pt(th, z, 0.0045 if abs(d) < 45 else 0.012)
            else:
                z, f = [(1.633, 0.40), (1.648, 0.68), (1.659, 0.86), (1.667, 0.97)][lv - 1]
                p0 = hair_pt(th, 1.612, 0.016)
                k = math.sqrt(max(1 - f * f, 0.0))
                p = Vector((p0.x * k, HY + 0.003 + (p0.y - HY - 0.003) * k, z))
            ids.append(mb.v(p, W))
        rings.append(ids)
    pole = mb.v((0.0, HY + 0.003, 1.671), W)
    rings.append([pole] * len(HAIR_COLS))
    fids = loft(mb, rings, "hair_cap", "hair_cap", mat=1, inside=(0, HY, 1.56))
    cur = []
    for z, off in CUR_ROWS:
        ids = []
        for d in CUR_COLS:
            o = off * (0.78 if abs(d) < 60 else 1.0)
            zz = z - (0.008 if abs(d) > 140 and z < 1.47 else 0.0)
            ids.append(mb.v(hair_pt(rad(d), zz, o), W))
        cur.append(ids)
    fids += loft(mb, cur, "hair_cur", "hair_cur", closed=False, mat=1, inside=(0, HY, 1.52))
    # пряди у лица (с альфой): спадают от пробора вдоль щёк
    cards = [
        [(26, 1.622, 0.007), (44, 1.590, 0.011), (52, 1.542, 0.016), (55, 1.492, 0.025), (57, 1.440, 0.040)],
        [(40, 1.614, 0.010), (54, 1.578, 0.016), (60, 1.532, 0.022), (62, 1.482, 0.032), (64, 1.428, 0.046)],
    ]
    for ci, pts in enumerate(cards):
        for side in (1, -1):
            rws, v, prev = [], 0.0, None
            for k, (d, z, off) in enumerate(pts):
                th = rad(d * side)
                c = hair_pt(th, z, off)
                tang = Vector((math.cos(th), math.sin(th), 0)).normalized()
                hw = 0.013 * (1.0 if k < len(pts) - 1 else 0.7)
                if prev is not None:
                    v += (c - prev).length
                prev = c
                rws.append((mb.v(c - tang * hw, W), mb.v(c + tang * hw, W), v))
            cf = []
            for k in range(len(rws) - 1):
                a0, a1, va = rws[k]
                b0, b1, vb = rws[k + 1]
                cf.append(mb.f((a0, b0, b1, a1), ((0, -va), (0, -vb), (0.026, -vb), (0.026, -va)),
                               "hair_card", "hair_card%d" % ci, 1, mir=side < 0))
            mb.orient(cf, inside=(0, HY, 1.52))
            fids += cf
    return fids


def build_clip(mb):
    """Заколка (серебро, стразы) на правом виске: отдельный объект, потом Join."""
    mb.obj = "clip"
    # концы — по панели лица: узкий вверху снаружи (x -0.075, z 1.629), широкий ниже ближе к лицу (-0.056, 1.587)
    def on_hair(x, z, off=0.024):
        lo_, hi_ = rad(-95), rad(-5)
        for _ in range(40):
            mid = (lo_ + hi_) / 2
            if hair_pt(mid, z, off).x < x:
                lo_ = mid
            else:
                hi_ = mid
        return hair_pt((lo_ + hi_) / 2, z, off), (lo_ + hi_) / 2
    pn, thn = on_hair(-0.075, 1.629)
    pw, thw = on_hair(-0.056, 1.587)
    c = (pn + pw) / 2
    th = (thn + thw) / 2
    up = Vector((0, 0, 1))
    n = Vector((math.sin(th), -math.cos(th), 0.0)).normalized()     # наружу
    n = (n * math.cos(rad(25)) + up * math.sin(rad(25))).normalized()  # голова тут уже скругляется к макушке
    ax = pw - pn                                                        # от узкого конца к широкому
    ax = (ax - n * ax.dot(n)).normalized()
    sd = ax.cross(n).normalized()
    outline = [(0.032, 0.0072), (0.016, 0.0078), (-0.014, 0.0052), (-0.031, 0.0024), (-0.031, -0.0024),
               (-0.014, -0.0052), (0.016, -0.0078), (0.032, -0.0072)]
    W = {"Head": 1.0}
    front = [mb.v(c + ax * a + sd * b, W) for a, b in outline]
    backv = [mb.v(c + ax * a * 0.97 + sd * b * 0.9 - n * 0.0022, W) for a, b in outline]
    uv = lambda a, b: (a, b)
    fids = []
    m = len(outline)
    # лицевая сторона — веер-лента (без центральной вершины: 6 треугольников)
    for k in range(1, m - 1):
        fids.append(mb.f((front[0], front[k], front[k + 1]),
                         (uv(*outline[0]), uv(*outline[k]), uv(*outline[k + 1])), "clip", "clip"))
    mb.orient(fids, direction=n)
    side = []
    for k in range(m):
        k1 = (k + 1) % m
        side.append(mb.f((front[k], backv[k], backv[k1], front[k1]),
                         ((0.03 + k * 0.004, 0), (0.03 + k * 0.004, 0.002), (0.034 + k * 0.004, 0.002),
                          (0.034 + k * 0.004, 0)), "clip_edge", "clip"))
    mb.orient(side, inside=c - n * 0.001)
    mb.obj = "body"
    return fids + side


def build_piercing(mb):
    """Септум-кольцо и штанга в левой брови (фото): маленькие отдельные объекты, потом Join."""
    mb.obj = "piercing"
    W = {"Head": 1.0}
    fids = []
    # септум: тор в плоскости XZ под кончиком носа
    nose_tip = face_xyz(0.0, 1.5165)
    cen = Vector((0.0, nose_tip.y + 0.0042, 1.5108))
    R, r, NS, NR = 0.0042, 0.00075, 8, 3
    ring = []
    for i in range(NS):
        a = 2 * math.pi * i / NS
        d = Vector((math.sin(a), 0.0, -math.cos(a)))
        ring.append([mb.v(cen + d * (R + r * math.cos(2 * math.pi * j / NR)) +
                          Vector((0, r * math.sin(2 * math.pi * j / NR), 0)), W) for j in range(NR)])
    tf = []
    for i in range(NS):
        for j in range(NR):
            ids = (ring[i][j], ring[(i + 1) % NS][j], ring[(i + 1) % NS][(j + 1) % NR], ring[i][(j + 1) % NR])
            tf.append(mb.f(ids, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)), "metal", "pierce_ring"))

    def tor_inside(c):
        d = c - cen
        d.y = 0
        return cen + d.normalized() * R if d.length > 1e-9 else cen
    mb.orient(tf, inside=tor_inside)
    fids += tf
    # штанга в левой брови: две бусины-октаэдра над и под внешним краем брови
    for z in (1.5818, 1.5668):
        x = 0.0445
        p = face_xyz(x, z)
        nrm = Vector((0.45, -1.0, 0.0)).normalized()
        cc = p + nrm * 0.0014
        rr = 0.00135
        v = [mb.v(cc + Vector(d) * rr, W) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        of = []
        for a, b in ((0, 2), (2, 1), (1, 3), (3, 0)):
            for t in (4, 5):
                of.append(mb.f((v[a], v[b], v[t]), ((0, 0), (1, 0), (0.5, 1)), "metal", "pierce_bead"))
        mb.orient(of, inside=cc)
        fids += of
    mb.obj = "body"
    return fids


# =====================================================================================
#  ТЕЛО: бомбер нараспашку (+ водолазка и ремень в просвете), капюшон с мехом, горло водолазки
# =====================================================================================
J_COLS = [("c", 0, 'i'), ("iL", 1, 'i'), ("eL", 1, 'e'), ("L40", 40, 'j'), ("L70", 70, 'j'), ("L90", 90, 'j'),
          ("L110", 110, 'j'), ("L140", 140, 'j'), ("L165", 165, 'j'), ("B", 180, 'j'), ("R165", -165, 'j'),
          ("R140", -140, 'j'), ("R110", -110, 'j'), ("R90", -90, 'j'), ("R70", -70, 'j'), ("R40", -40, 'j'),
          ("eR", -1, 'e'), ("iR", -1, 'i')]
J_IDX = {c[0]: i for i, c in enumerate(J_COLS)}
# z, полуширина, вперёд, назад, центр по Y, «квадратность», глубина водолазки в просвете, полуширина просвета
J_RINGS = [
    (1.400, 0.072, 0.062, 0.075, 0.005, 2.0, -0.054, 0.024),   # 0 ворот (под мехом капюшона)
    (1.360, 0.152, 0.086, 0.110, 0.020, 2.3, -0.075, 0.048),   # 1 плечи (верх проймы)
    (1.300, 0.166, 0.106, 0.120, 0.025, 2.6, -0.094, 0.056),   # 2
    (1.245, 0.169, 0.113, 0.125, 0.028, 2.6, -0.103, 0.058),   # 3 грудь (низ проймы)
    (1.170, 0.170, 0.116, 0.127, 0.030, 2.6, -0.096, 0.058),
    (1.075, 0.174, 0.118, 0.129, 0.032, 2.6, -0.087, 0.060),
    (0.995, 0.178, 0.118, 0.130, 0.032, 2.6, -0.089, 0.062),   # 6 ремень
    (0.905, 0.186, 0.118, 0.128, 0.030, 2.6, -0.097, 0.064),   # 7 верх резинки
    (0.850, 0.173, 0.110, 0.118, 0.025, 2.6, -0.100, 0.062),   # 8 подол
]
JS = Vector((0.150, 0.005, 1.315))                       # плечевой сустав (левый)
AD = Vector((0.175, 0.0, -0.475)).normalized()           # ось руки в A-позе
AN = Vector((-AD.z, 0.0, AD.x))                          # «верх» руки (наружу-вверх)


def torso_w(z, x, col=None, ring=None):
    if z >= 1.10:
        w = {"Spine": 1.0}
    elif z >= 0.90:
        wp = 0.8 * smooth((1.10 - z) / 0.20)
        w = {"Spine": 1 - wp, "Pelvis": wp}
    else:
        wp = 0.8 * smooth((1.10 - z) / 0.20)
        k = 0.35 * smooth((0.92 - z) / 0.08)
        side = clamp(x / 0.08, -1, 1)
        w = {"Spine": (1 - wp) * (1 - k), "Pelvis": wp * (1 - k), "ThighL": k * (0.5 + 0.5 * side),
             "ThighR": k * (0.5 - 0.5 * side)}
    if ring in (1, 2, 3) and col in ("L70", "L90", "L110", "R70", "R90", "R110"):
        ua = {1: 0.45, 2: 0.55, 3: 0.30}[ring] * (1.0 if col[1:] == "90" else 0.7)
        s = "L" if col[0] == "L" else "R"
        w = {k: v * (1 - ua) for k, v in w.items()}
        w["UpperArm" + s] = ua
    return w


def build_torso(mb):
    rings = []
    for i, (z, a, bf, bb, yc, n, yin, gap) in enumerate(J_RINGS):
        ids = []
        for name, deg, layer in J_COLS:
            if layer == 'j':
                x, y = sellipse(a, bf, bb, rad(deg), n, yc)
            else:
                sg = 0.0 if name == "c" else (1.0 if name[-1] == "L" else -1.0)
                x = gap * sg
                if layer == 'i':
                    y = yin + (0.003 if name != "c" else 0.0)
                else:
                    sn = min((abs(x) / a), 0.999) ** (n / 2)
                    y = yc - bf * (1 - sn * sn) ** (1.0 / n)
            zz = z - (0.008 * max(0.0, -y / bf) ** 1.2 if i == 8 else 0.0)
            ids.append(mb.v((x, y, zz), torso_w(zz, x, name, i)))
        rings.append(ids)
    hole = {(J_IDX[a], J_IDX[b]) for a, b in (("L70", "L90"), ("L90", "L110"), ("R110", "R90"), ("R90", "R70"))}

    def skip(i, j):
        return i in (1, 2) and (j, (j + 1) % len(J_COLS)) in hole

    def tagfn(i, j):
        la, lb = J_COLS[j][2], J_COLS[(j + 1) % len(J_COLS)][2]
        if la == 'i' and lb == 'i':
            return "inner"
        if la != lb and 'i' in (la, lb):
            return "lining"
        return "jacket"
    fids = loft(mb, rings, "jacket", "torso", skip=skip, tagfn=tagfn,
                inside=lambda c: Vector((0.0, 0.0 if c.y > -0.04 else 0.02, c.z)))
    fids += ngon(mb, rings[8], "dark", "torso_bot", (0, 0, -1))
    fids += ngon(mb, rings[0], "dark", "torso_top", (0, 0, 1))
    return rings


def armhole(rings, s):
    c = lambda name, i: rings[i][J_IDX[s + name]]
    return [c("70", 1), c("90", 1), c("110", 1), c("110", 2), c("110", 3), c("90", 3), c("70", 3), c("70", 2)]


# рукав: t и h верхней кромки, t и h нижней кромки (вдоль оси руки / поперёк), радиус по глубине, сдвиг по Y
SLEEVE = [
    (0.060, 0.058, 0.150, -0.072, 0.066, 0.000),
    (0.150, 0.062, 0.250, -0.074, 0.070, 0.004),
    (0.255, 0.068, 0.320, -0.074, 0.071, 0.006),
    (0.350, 0.072, 0.390, -0.072, 0.069, 0.004),
    (0.425, 0.070, 0.445, -0.066, 0.064, 0.000),   # напуск над манжетой
    (0.452, 0.050, 0.462, -0.050, 0.050, -0.004),  # верх резинки манжеты
    (0.505, 0.047, 0.508, -0.047, 0.047, -0.008),  # край манжеты
]
ARM_DIRS = [(1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1)]   # (вдоль AN, вдоль Y)


def sleeve_w(t):
    wf = smooth((t - 0.22) / 0.10)
    wu = 1 - wf
    ws = 0.45 * (1 - smooth((t - 0.04) / 0.14))
    wh = 0.25 * smooth((t - 0.48) / 0.03)
    return {"Spine": ws, "UpperArmL": wu * (1 - ws), "ForearmL": wf * (1 - wh), "HandL": wh}


def build_arm(mb, torso_rings):
    """Левый рукав (8 вершин в сечении) от проймы куртки + кисть; правый — зеркалом."""
    first = armhole(torso_rings, "L")
    rings = [first]
    for t0, h0, t1, h1, r, yo in SLEEVE:
        ids = []
        for a, b in ARM_DIRS:
            k = (1 - a) / 2 if a != 0 else 0.5
            tt = lerp(t0, t1, k)
            hm, hh = (h0 + h1) / 2, (h0 - h1) / 2
            ca = a / math.hypot(a, b) if (a or b) else 0
            sb = b / math.hypot(a, b) if (a or b) else 0
            p = JS + AD * tt + AN * (hm + hh * ca) + Vector((0, yo + r * sb, 0))
            ids.append(mb.v(p, sleeve_w(tt)))
        rings.append(ids)
    fids = loft(mb, rings, "sleeve", "sleeve", inside=lambda c: JS + AD * max(0.0, (c - JS).dot(AD)))
    # изнанка манжеты — короткий тёмный «карман» внутрь, туда входит кисть
    last = rings[-1]
    inner = []
    for i in last:
        p = mb.co[i]
        ax = JS + AD * (p - JS).dot(AD)
        inner.append(mb.v(ax + (p - ax) * 0.62 - AD * 0.03, sleeve_w(0.49)))
    cf = loft(mb, [last, inner], "dark", "cuff_in", toward=JS + AD * 0.47)
    hf = build_hand(mb)
    return fids + cf + hf


HAND_K = 0.86
HW = JS + AD * 0.455 + Vector((0, -0.012, 0))
HL = Vector((0.24, -0.06, -0.97)).normalized()
HWD = Vector((-0.82, 0.57, 0.0)).cross(HL).normalized()     # поперёк ладони (к указательному — вперёд)
HPN = HL.cross(HWD).normalized()                            # сторона ладони (к бедру)
PALM = [  # l вдоль кисти, полуширина, толщина к ладони, к тыльной стороне
    (-0.028, 0.024, 0.015, 0.015),
    (0.012, 0.034, 0.013, 0.014),
    (0.050, 0.040, 0.012, 0.013),
    (0.078, 0.038, 0.009, 0.011),
]
FINGERS = [  # смещение поперёк, длины фаланг, толщина
    (0.0135, (0.028, 0.021, 0.017), 0.0050),
    (0.0045, (0.031, 0.023, 0.018), 0.0052),
    (-0.0045, (0.029, 0.021, 0.017), 0.0050),
    (-0.0135, (0.023, 0.017, 0.015), 0.0043),
]


def hand_frame(l, p=0.0, w=0.0):
    return HW + (HL * l + HPN * p + HWD * w) * HAND_K


def build_hand(mb):
    fids = []
    rings = []
    for k, (l, hw, tp, tb) in enumerate(PALM):
        ids = []
        for j in range(8):
            a = 2 * math.pi * j / 8 + math.pi / 8
            ca, sa = math.cos(a), math.sin(a)
            wv = hw * math.copysign(abs(ca) ** 0.7, ca)
            pv = (tp if sa > 0 else tb) * math.copysign(abs(sa) ** 0.7, sa)
            w = {"HandL": 1.0} if k else {"ForearmL": 0.5, "HandL": 0.5}
            ids.append(mb.v(hand_frame(l, pv, wv), w))
        rings.append(ids)
    axis = lambda c: HW + HL * max(-0.03, min(0.08, (c - HW).dot(HL)))
    fids += loft(mb, rings, "hand", "hand", inside=axis)
    fids += ngon(mb, rings[-1], "hand", "hand_cap", HL)
    W = {"HandL": 1.0}
    for fi, (off, segs, th) in enumerate(FINGERS):
        fids += finger(mb, hand_frame(0.068, 0.0, off), HL, segs, th, [8, 24, 30], "finger%d" % fi, W)
    tdir = (HL * 0.55 + HWD * 0.55 + HPN * 0.62).normalized()
    fids += finger(mb, hand_frame(0.012, 0.006, 0.024), tdir, (0.026, 0.021), 0.0062, [12, 18], "thumb", W)
    return fids


def finger(mb, base, d0, segs, th, bends, isl, W):
    """Палец: сечение — треугольник (две точки с тыльной стороны, одна — к ладони)."""
    pts, d = [base], Vector(d0)
    for L, b in zip(segs, bends):
        d = Matrix.Rotation(rad(b), 3, HWD) @ d
        pts.append(pts[-1] + d * L * HAND_K)
    rings = []
    for k, p in enumerate(pts[:-1]):
        dd = (pts[k + 1] - p).normalized()
        side = HWD - dd * HWD.dot(dd)
        side.normalize()
        nrm = dd.cross(side).normalized()           # в сторону ладони (по построению HPN)
        if nrm.dot(HPN) < 0:
            nrm = -nrm
        t = th * HAND_K * (1 - 0.18 * k)
        rings.append([mb.v(p + side * t - nrm * t * 0.55, W), mb.v(p - side * t - nrm * t * 0.55, W),
                      mb.v(p + nrm * t * 0.75, W)])
    tip = mb.v(pts[-1], W)
    rings.append([tip, tip, tip])
    fids = loft(mb, rings, "finger", isl, inside=lambda c: min(pts, key=lambda q: (q - c).length))
    for fi in fids[-3:]:
        mb.ftag[fi] = "nail" if mb.normal(fi).dot(HPN) < 0 else "finger"
    return fids


# =====================================================================================
#  Джинсы (узкие) и ботинки на толстой подошве
# =====================================================================================
PYC = -0.018
P_RINGS = [(0.905, 0.158, 0.070, 0.098), (0.830, 0.168, 0.094, 0.106)]
CROTCH_Z = 0.778
LEG = [  # z, центр x, центр y, радиус по x, радиус по y
    (0.735, 0.087, -0.027, 0.078, 0.083),
    (0.660, 0.089, -0.026, 0.068, 0.078),
    (0.590, 0.089, -0.023, 0.058, 0.068),
    (0.530, 0.089, -0.017, 0.052, 0.062),
    (0.472, 0.093, -0.008, 0.049, 0.060),   # колено
    (0.420, 0.100, 0.008, 0.053, 0.062),
    (0.374, 0.107, 0.019, 0.056, 0.064),    # икра
    (0.275, 0.112, 0.020, 0.044, 0.054),
    (0.200, 0.112, 0.016, 0.038, 0.050),    # щиколотка
    (0.150, 0.113, 0.013, 0.043, 0.056),
    (0.118, 0.114, 0.012, 0.047, 0.061),    # край джинсов на ботинке
]


def thigh_w(x, z):
    k = 0.9 * smooth((0.95 - z) / 0.2) * smooth(abs(x) / 0.1)
    if k <= 0:
        return {"Pelvis": 1.0}
    return {"Pelvis": 1 - k, ("ThighL" if x > 0 else "ThighR"): k}


def build_jeans(mb):
    rings = []
    for z, a, bf, bb in P_RINGS:
        ids = []
        for j in range(16):
            x, y = sellipse(a, bf, bb, rad(22.5 * j), 2.4, PYC)
            ids.append(mb.v((x, y, z), thigh_w(x, z)))
        rings.append(ids)
    fids = loft(mb, rings, "jeans", "pelvis", inside=(0, PYC, 0.87))
    C = mb.v((0, PYC, CROTCH_Z), {"Pelvis": 0.6, "ThighL": 0.2, "ThighR": 0.2})
    P2 = rings[-1]
    loop = [P2[j] for j in range(9)] + [C]
    lr = [loop]
    for k, (z, cx, cy, rx, ry) in enumerate(LEG):
        wk = smooth((0.56 - z) / 0.15)
        ids = []
        for j in range(10):
            ph = rad(-54 + 36 * j)
            if k == 0:
                w = {"ThighL": 0.75, "Pelvis": 0.25} if j in (0, 8, 9) else {"ThighL": 1.0}
            else:
                w = {"ThighL": 1 - wk, "ShinL": wk}
            ids.append(mb.v((cx + rx * math.sin(ph), cy - ry * math.cos(ph), z), w))
        lr.append(ids)
    axis = lambda c: Vector((interp(c.z, [(r[0], r[1]) for r in reversed(LEG)] + [(0.9, 0.08)]),
                             interp(c.z, [(r[0], r[2]) for r in reversed(LEG)] + [(0.9, -0.02)]), c.z))
    lf = loft(mb, lr, "jeans", "leg", inside=axis)
    # изнанка штанины у ботинка — короткий тёмный «карман» вверх
    last = lr[-1]
    z, cx, cy = LEG[-1][0], LEG[-1][1], LEG[-1][2]
    inner = [mb.v(Vector((cx, cy, z + 0.02)) + (mb.co[i] - Vector((cx, cy, z))) * 0.75, dict(mb.w[i])) for i in last]
    hf = loft(mb, [last, inner], "dark", "hem_in", toward=(cx, cy, z + 0.01))
    return fids, lf + hf


BOOT_A = Vector((0.118, -0.022, 0.0))
BANG = rad(8)
BF = Vector((math.sin(BANG), -math.cos(BANG), 0))         # вперёд по стопе (носок чуть наружу)
BO = Vector((math.cos(BANG), math.sin(BANG), 0))          # наружу
BOOT = [  # z, сдвиг центра вдоль стопы, длина вперёд, назад, полуширина, «квадратность»
    (0.000, -0.044, 0.137, 0.137, 0.052, 3.0),    # низ подошвы
    (0.040, -0.044, 0.140, 0.139, 0.055, 3.0),    # верх рифлёной подошвы (рант)
    (0.044, -0.043, 0.133, 0.133, 0.051, 2.8),
    (0.078, -0.036, 0.117, 0.124, 0.049, 2.6),    # верх носка
    (0.108, -0.014, 0.084, 0.100, 0.047, 2.4),    # подъём
    (0.138, 0.002, 0.054, 0.072, 0.045, 2.2),     # шнуровка у щиколотки
    (0.172, 0.006, 0.046, 0.051, 0.043, 2.0),     # верх ботинка (под джинсами)
]


def build_boot(mb):
    rings = []
    for z, c, lf, lb, w, n in BOOT:
        ids = []
        for j in range(12):
            th = 2 * math.pi * j / 12
            x, y = sellipse(w, lf, lb, th, n)      # x — наружу, -y — вперёд
            p = BOOT_A + BF * (c - y) + BO * x + Vector((0, 0, z))
            wf = 1 - smooth((z - 0.10) / 0.06)
            ids.append(mb.v(p, {"FootL": wf, "ShinL": 1 - wf}))
        rings.append(ids)

    def tagfn(i, j):
        return "sole" if i == 0 else "boot"
    fids = loft(mb, rings, "boot", "boot", tagfn=tagfn,
                inside=lambda c: BOOT_A + BF * (-0.03 if c.z < 0.09 else 0.0) + Vector((0, 0, c.z)))
    fids += ngon(mb, rings[0], "sole", "sole", (0, 0, -1))
    return fids


# --- горло водолазки: от ворота куртки до подбородка ---
NECK = [  # z спереди, z сзади, полуширина, вперёд, назад, центр Y, вес Head
    (1.386, 1.386, 0.056, 0.056, 0.058, -0.004, 0.0),
    (1.412, 1.416, 0.048, 0.048, 0.052, -0.008, 0.25),
    (1.440, 1.455, 0.045, 0.046, 0.050, -0.012, 0.70),
    (1.462, 1.488, 0.046, 0.049, 0.051, -0.014, 1.0),   # отворот под подбородком
]


def build_neck(mb):
    rings = []
    for zf, zb, a, bf, bb, yc, wh in NECK:
        ids = []
        for j in range(12):
            th = rad(30 * j)
            x, y = sellipse(a, bf, bb, th, 2.1, yc)
            z = zf + (zb - zf) * ((1 - math.cos(th)) / 2) ** 0.8
            ids.append(mb.v((x, y, z), {"Head": wh, "Spine": 1 - wh}))
        rings.append(ids)
    return loft(mb, rings, "neck", "neck", inside=(0, -0.01, 1.43))


# --- капюшон на спине; внутренний край — серый мех (он же меховой воротник спереди) ---
HOOD = [  # угол вокруг шеи; профиль (радиус, z): внутренний край (мех), гребень, наружная часть, низ, кромка
    (30, [(0.060, 1.390), (0.074, 1.402), (0.092, 1.392), (0.100, 1.372), (0.096, 1.352)]),
    (60, [(0.066, 1.398), (0.092, 1.422), (0.122, 1.404), (0.134, 1.374), (0.132, 1.350)]),
    (90, [(0.070, 1.404), (0.104, 1.438), (0.138, 1.412), (0.150, 1.370), (0.146, 1.336)]),
    (125, [(0.072, 1.405), (0.112, 1.446), (0.148, 1.404), (0.154, 1.330), (0.144, 1.280)]),
    (155, [(0.072, 1.403), (0.116, 1.452), (0.150, 1.394), (0.152, 1.292), (0.140, 1.214)]),
    (180, [(0.072, 1.402), (0.118, 1.454), (0.150, 1.390), (0.150, 1.282), (0.136, 1.185)]),
]


def build_hood(mb):
    yc = 0.020
    st = []
    seq = HOOD + [(-d, p) for d, p in reversed(HOOD[:-1])]
    for d, prof in seq:
        th = rad(d)
        st.append([mb.v((r * math.sin(th), yc - r * math.cos(th), z), {"Spine": 1.0}) for r, z in prof])
    # кольца — станции вокруг шеи, столбцы — точки профиля
    fids = loft(mb, st, "hood", "hood", closed=False, tagfn=lambda i, j: "fur" if j == 0 else "hood",
                inside=(0, yc, 1.36))
    fids += ngon(mb, st[0], "fur", "hood_capL", (math.cos(rad(30)), -math.sin(rad(30)), 0))
    fids += ngon(mb, st[-1], "fur", "hood_capR", (-math.cos(rad(30)), -math.sin(rad(30)), 0))
    return fids


def build_all():
    mb = MB()
    info = {}
    info.update(build_head(mb))
    build_eyes(mb)
    build_hair(mb)
    build_clip(mb)
    build_piercing(mb)
    build_neck(mb)
    T = build_torso(mb)
    build_hood(mb)
    n0 = len(mb.faces)
    build_arm(mb, T)
    mb.mirror(list(range(n0, len(mb.faces))))
    _, legf = build_jeans(mb)
    n0 = len(mb.faces)
    build_boot(mb)
    mb.mirror(legf + list(range(n0, len(mb.faces))))
    info["winding_fixed"] = mb.unify()
    return mb, info


# =====================================================================================
#  UV: острова раскладываются полками в атлас 512 (плотность текселей — по важности)
# =====================================================================================
DENS = {"face": 2.0, "scalp": 0.30, "eye": 2.6, "socket": 0.5, "mouth": 0.6, "mouth_back": 0.15,
        "hair_cap": 0.8, "hair_cur": 0.9, "hair_card0": 0.9, "hair_card1": 0.9, "clip": 2.0,
        "pierce_ring": 0.004, "pierce_bead": 0.002, "torso": 1.0, "torso_bot": 0.15, "torso_top": 0.15,
        "hood": 0.8, "hood_capL": 0.4, "hood_capR": 0.4, "neck": 1.0, "sleeve": 1.0, "cuff_in": 0.3,
        "hand": 1.25, "hand_cap": 0.8, "finger0": 1.1, "finger1": 1.1, "finger2": 1.1, "finger3": 1.1,
        "thumb": 1.1, "pelvis": 0.8, "leg": 0.85, "hem_in": 0.3, "boot": 1.0, "sole": 0.4}
MARGIN = 3.0 / ATLAS


def pack_uv(mb):
    isl = {}
    for fi, name in enumerate(mb.fisl):
        isl.setdefault(name, []).append(fi)
    boxes = {}
    for name, fids in isl.items():
        d = DENS.get(name, 1.0)
        us = [uv for fi in fids for uv in mb.fuv[fi]]
        u0, u1 = min(u for u, v in us), max(u for u, v in us)
        v0, v1 = min(v for u, v in us), max(v for u, v in us)
        w, h = (u1 - u0) * d, (v1 - v0) * d
        boxes[name] = (u0, v0, u1, v1, d, None, (w, h))

    def attempt(k):
        # MaxRects (best short side fit), каждый остров можно повернуть на 90°
        free = [(0.0, 0.0, 1.0, 1.0)]
        items = sorted(boxes.items(), key=lambda kv: -max(kv[1][6]) * min(kv[1][6]) - 1e-3 * max(kv[1][6]))
        pos = {}
        for name, b in items:
            best = None
            for rot in (False, True):
                W, H = b[6][0] * k + MARGIN, b[6][1] * k + MARGIN
                if rot:
                    W, H = H, W
                for fx, fy, fw, fh in free:
                    if W <= fw + 1e-9 and H <= fh + 1e-9:
                        sc_ = (min(fw - W, fh - H), max(fw - W, fh - H), fy, fx)
                        if best is None or sc_ < best[0]:
                            best = (sc_, fx, fy, W, H, rot)
            if best is None:
                return None
            _, x, y, W, H, rot = best
            pos[name] = (x + MARGIN / 2, y + MARGIN / 2, rot)
            nf = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + W <= fx or y >= fy + fh or y + H <= fy:
                    nf.append((fx, fy, fw, fh))
                    continue
                if x > fx:
                    nf.append((fx, fy, x - fx, fh))
                if x + W < fx + fw:
                    nf.append((x + W, fy, fx + fw - x - W, fh))
                if y > fy:
                    nf.append((fx, fy, fw, y - fy))
                if y + H < fy + fh:
                    nf.append((fx, y + H, fw, fy + fh - y - H))
            free = [r for i, r in enumerate(nf) if not any(
                j != i and o[0] <= r[0] + 1e-12 and o[1] <= r[1] + 1e-12 and
                o[0] + o[2] >= r[0] + r[2] - 1e-12 and o[1] + o[3] >= r[1] + r[3] - 1e-12 and
                (o != r or j < i) for j, o in enumerate(nf))]
        return pos
    lo_, hi_ = 0.1, 400.0
    for _ in range(40):
        mid = (lo_ + hi_) / 2
        if attempt(mid):
            lo_ = mid
        else:
            hi_ = mid
    k = lo_
    pos = attempt(k)
    auv = []
    for fi in range(len(mb.faces)):
        name = mb.fisl[fi]
        u0, v0, u1, v1, d, _, _ = boxes[name]
        px, py, rot = pos[name]
        out = []
        for u, v in mb.fuv[fi]:
            a, b = (u - u0) * d * k, (v1 - v) * d * k          # b — вниз от верхнего края острова
            if rot:
                a, b = (v1 - v) * d * k, (u - u0) * d * k
            out.append((px + a, 1.0 - (py + b)))
        auv.append(out)
    return auv, k, {n: (pos[n], boxes[n]) for n in boxes}


# =====================================================================================
#  Сцена / объекты (без temp_override: окно переключается на нашу сцену, операторы — напрямую)
# =====================================================================================
def win():
    return bpy.context.window or bpy.context.window_manager.windows[0]


def ensure_ctx(sc, obs=(), active=None):
    if win().scene is not sc:
        win().scene = sc
    ob = bpy.context.view_layer.objects.active
    if ob is not None and ob.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    for o in sc.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = active


def make_objects(mb, auv, coll, mats):
    """Отдельные объекты: тело, глаза, заколка, пирсинг (потом Join в MargoMesh)."""
    objs = {}
    for oname in ("body", "eyes", "clip", "piercing"):
        fsel = [fi for fi in range(len(mb.faces)) if mb.fobj[fi] == oname]
        used = sorted({i for fi in fsel for i in mb.faces[fi]})
        remap = {v: k for k, v in enumerate(used)}
        title = {"body": "MargoMesh", "eyes": "MargoEyes", "clip": "MargoClip", "piercing": "MargoPiercing"}[oname]
        me = bpy.data.meshes.new(title)
        me.from_pydata([tuple(mb.co[i]) for i in used], [], [tuple(remap[i] for i in mb.faces[fi]) for fi in fsel])
        uvl = me.uv_layers.new(name="UVMap")
        for poly, fi in zip(me.polygons, fsel):
            poly.material_index = mb.fmat[fi]
            for k, li in enumerate(poly.loop_indices):
                uvl.data[li].uv = auv[fi][k]
        for m in mats:
            me.materials.append(m)
        me.validate()
        me.update()
        me.shade_smooth()
        ob = bpy.data.objects.new(title, me)
        coll.objects.link(ob)
        groups = {}
        for vi in used:
            ws = mb.w[vi]
            items = sorted(((k, x) for k, x in ws.items() if x > 1e-4), key=lambda kv: -kv[1])[:4]
            tot = sum(x for k, x in items)
            for k, x in items:
                if k not in groups:
                    groups[k] = ob.vertex_groups.new(name=k)
                groups[k].add([remap[vi]], x / tot, 'REPLACE')
        objs[oname] = (ob, fsel, used)
    return objs


def make_material(name, img, hair):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Metallic"].default_value = 0.0
    bs.inputs["Roughness"].default_value = 1.0
    bs.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if img is not None:
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = img
        tx.interpolation = 'Linear'
        nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
        if hair:
            rnd = nt.nodes.new("ShaderNodeMath")
            rnd.operation = 'ROUND'
            nt.links.new(tx.outputs["Alpha"], rnd.inputs[0])
            nt.links.new(rnd.outputs[0], bs.inputs["Alpha"])
    else:
        bs.inputs["Base Color"].default_value = (0.6, 0.6, 0.6, 1) if not hair else (0.8, 0.78, 0.7, 1)
    m.use_backface_culling = not hair
    try:
        m.surface_render_method = 'DITHERED'
    except Exception:
        pass
    return m


# =====================================================================================
#  ТЕКСТУРА: проекция листа персонажа (виды и крупный план лица) + фото-образцы тканей с листа;
#  свет, AO и тени нарисованы в атласе (база -> тень -> свет), тон по зонам, палитра 256 цветов (CLUT)
# =====================================================================================
SHEET = "margo_sheet.png"
BODY_S = 1.671 / 699.0                  # м на пиксель листа (макушка — строка 17, земля — 716)
BODY_GY = 716.0
VIEW_CX = {"front": 247.5, "side": 589.0, "back": 904.0}
FACE_F = (1218.75, 137.5, 0.00096)      # панель «лицо спереди»: x центра лица, строка глаз, м/px
FACE_P = (1416.0, 140.0, 0.00104)       # панель «профиль» (правый бок): x при y = 0, строка глаз, м/px
SW = {"denim": (1163, 772, 1209, 972), "fur": (1222, 772, 1267, 972), "knit": (1281, 772, 1327, 972),
      "jeans": (1341, 772, 1391, 856), "hair": (1411, 934, 1435, 978)}   # образцы (АЛЬБЕДО): x0, y0, x1, y1
SW_EYE = (1405, 765, 1520, 865)         # крупный план глаза (радужка)
CLIP_REF = (1150.4, 84.0, (0.409, 0.913), 760.0, 1590.0)   # заколка на панели лица: центр, ось, px/м вдоль/поперёк
STRIPE_P = 0.027                        # период полосок водолазки (лист: ≈ 13 полос на 0.36 м)
LUMW = np.array((0.299, 0.587, 0.114), np.float32)


def load_rgb(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[::-1, :, :3].copy()          # строка 0 — верх картинки


def bilinear(img, px, py):
    h, w = img.shape[:2]
    px = np.clip(px, 0, w - 1.001)
    py = np.clip(py, 0, h - 1.001)
    x0 = px.astype(np.int32)
    y0 = py.astype(np.int32)
    fx = (px - x0)[:, None]
    fy = (py - y0)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) +
            img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


def grow(out, filled, passes):
    """Заполнить пустые пиксели средним соседей (по кругу passes раз)."""
    out = out.copy()
    filled = filled.copy()
    for _ in range(passes):
        m = filled.astype(np.float32)
        c = out * m[..., None]
        acc = np.zeros_like(c)
        cnt = np.zeros_like(m)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            acc += np.roll(np.roll(c, dy, 0), dx, 1)
            cnt += np.roll(np.roll(m, dy, 0), dx, 1)
        new = (~filled) & (cnt > 0)
        out[new] = acc[new] / cnt[new][:, None]
        filled |= new
    return out


def vnoise(x, y, seed=0):
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    fx = x - xi
    fy = y - yi

    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 982451653) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return (n & 0xFFFF) / 65535.0
    sx = fx * fx * (3 - 2 * fx)
    sy = fy * fy * (3 - 2 * fy)
    a = h(xi, yi) + (h(xi + 1, yi) - h(xi, yi)) * sx
    b = h(xi, yi + 1) + (h(xi + 1, yi + 1) - h(xi, yi + 1)) * sx
    return a + (b - a) * sy


def nsm(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def col(c):
    return np.array(c, np.float32)


def prep_refs():
    sheet = load_rgb(os.path.join(REF_DIR, SHEET))
    # маска фигуры на видах: отличие от фона строки (фон — промежутки между видами)
    bg = np.median(np.concatenate([sheet[:, 470:500], sheet[:, 700:735]], axis=1), axis=1)
    fg = np.abs(sheet - bg[:, None, :]).max(axis=2) > 0.075
    for _ in range(2):
        fg = fg & np.roll(fg, 1, 0) & np.roll(fg, -1, 0) & np.roll(fg, 1, 1) & np.roll(fg, -1, 1)
    body = grow(sheet, fg, 40)

    def patch(x0, y0, x1, y1):
        return np.median(sheet[y0:y1, x0:x1].reshape(-1, 3), axis=0)
    fx, fy, k = FACE_F
    tones = {
        "skin": patch(int(fx + 0.030 / k) - 5, int(fy + 0.028 / k) - 5, int(fx + 0.030 / k) + 5, int(fy + 0.028 / k) + 5),
        "skin2": patch(int(fx - 0.030 / k) - 5, int(fy + 0.028 / k) - 5, int(fx - 0.030 / k) + 5, int(fy + 0.028 / k) + 5),
        "forehead": patch(int(fx) - 8, int(fy - 0.045 / k) - 4, int(fx) + 8, int(fy - 0.045 / k) + 4),
        "hair": patch(885, 40, 925, 95),            # волосы на виде сзади: ровный пепельный блонд без теней лица
        "jacket": patch(150, 220, 175, 280),
        "jeans": patch(195, 420, 215, 480),
        "boot": patch(160, 680, 185, 700),
    }
    sw = {n: sheet[y0:y1, x0:x1].copy() for n, (x0, y0, x1, y1) in SW.items()}
    kn = sw["knit"]
    pink = kn[(kn[..., 0] - kn[..., 1]) > 0.12]
    dark = kn[((kn[..., 0] - kn[..., 1]) < 0.05) & (kn.mean(axis=2) < 0.35)]
    tones["pink"] = np.median(pink, axis=0) if len(pink) > 30 else col((0.55, 0.22, 0.33))
    tones["stripe_dark"] = np.median(dark, axis=0) if len(dark) > 30 else col((0.17, 0.16, 0.17))
    tones["fur"] = np.median(sw["fur"].reshape(-1, 3), axis=0)
    # радужка: центр зрачка — самое тёмное пятно крупного плана глаза
    ex0, ey0, ex1, ey1 = SW_EYE
    eye = sheet[ey0:ey1, ex0:ex1]
    lum = eye @ LUMW
    yy, xx = np.mgrid[0:lum.shape[0], 0:lum.shape[1]]
    dk = lum < np.percentile(lum, 1.5)
    tones["_eye_c"] = (float(xx[dk].mean() + ex0), float(yy[dk].mean() + ey0))
    return {"sheet": sheet, "body": body, "fg": fg, "tones": tones, "sw": sw}


def proj_body(R, P, N, front=1.0, back=1.0, side=1.0):
    """Цвет с видов листа: смешиваем спереди / сзади / сбоку по нормали."""
    wf = np.clip(-N[:, 1], 0, 1) ** 2 * front + 0.02 * front
    wb = np.clip(N[:, 1], 0, 1) ** 2 * back + 0.02 * back
    ws = N[:, 0] ** 2 * side
    py = BODY_GY - P[:, 2] / BODY_S
    img = R["body"]
    c = (bilinear(img, VIEW_CX["front"] + P[:, 0] / BODY_S, py) * wf[:, None] +
         bilinear(img, VIEW_CX["back"] - P[:, 0] / BODY_S, py) * wb[:, None] +
         bilinear(img, VIEW_CX["side"] - P[:, 1] / BODY_S, py) * ws[:, None])
    return c / (wf + wb + ws + 1e-6)[:, None]


def proj_face(R, P, N, side=0.8):
    fx, fy, kf = FACE_F
    px_, py_, kp = FACE_P
    wf = np.clip(-N[:, 1], 0, 1) ** 2 + 1e-3
    ws = N[:, 0] ** 2 * side
    img = R["sheet"]
    c = (bilinear(img, fx + P[:, 0] / kf, fy + (EYE_Z - P[:, 2]) / kf) * wf[:, None] +
         bilinear(img, px_ - P[:, 1] / kp, py_ + (EYE_Z - P[:, 2]) / kp) * ws[:, None])
    return c / (wf + ws)[:, None]


def tone(c, base, amount=0.65, shift=3.0, sat=1.0):
    """Один доминирующий тон на зону: цвет тянется к базовому, тень/свет сдвинуты по кругу на пару градусов."""
    lum = c @ LUMW
    lb = float(base @ LUMW) + 1e-4
    t = np.clip(lum / lb, 0.0, 3.0)
    tgt = base[None, :] * t[:, None]
    # YIQ: поворот цветности (тень — в одну сторону, свет — в другую), тень чуть насыщеннее
    M = np.array([[0.299, 0.587, 0.114], [0.596, -0.274, -0.322], [0.211, -0.523, 0.312]], np.float32)
    Mi = np.linalg.inv(M)
    yiq = tgt @ M.T
    a = np.radians(shift) * np.clip((t - 1.0) * 2.0, -1, 1)
    s = (1.0 + 0.18 * np.clip(1.0 - t, 0, 1)) * sat
    i2 = (yiq[:, 1] * np.cos(a) - yiq[:, 2] * np.sin(a)) * s
    q2 = (yiq[:, 1] * np.sin(a) + yiq[:, 2] * np.cos(a)) * s
    tgt = np.stack([yiq[:, 0], i2, q2], 1) @ Mi.T
    return c * (1 - amount) + tgt * amount


def tile(sw, u, v, mpp):
    """Деталь образца ткани (только перепады яркости вокруг среднего), плоско по (u, v) в метрах."""
    h, w = sw.shape[:2]
    lum = sw @ LUMW
    lum = lum - lum.mean()
    px = np.mod(u / mpp, w - 1)
    py = np.mod(-v / mpp, h - 1)
    return bilinear(lum[..., None].repeat(3, 2), px, py)[:, 0]


def vertex_normals(mb):
    vn = np.zeros((len(mb.co), 3), np.float64)
    for fi, ids in enumerate(mb.faces):
        n = mb.normal(fi)
        for i in ids:
            vn[i] += (n.x, n.y, n.z)
    ln = np.linalg.norm(vn, axis=1)
    return (vn / np.maximum(ln, 1e-12)[:, None]).astype(np.float32)


def vertex_ao(mb, vn, dist=0.10, nd=64):
    tris = []
    for ids in mb.faces:
        for k in range(1, len(ids) - 1):
            tris.append((ids[0], ids[k], ids[k + 1]))
    bvh = BVHTree.FromPolygons([tuple(c) for c in mb.co], tris, all_triangles=True)
    ga = math.pi * (3 - math.sqrt(5))
    dirs = []
    for i in range(nd):
        z = 1 - 2 * (i + 0.5) / nd
        r = math.sqrt(1 - z * z)
        dirs.append(Vector((r * math.cos(ga * i), r * math.sin(ga * i), z)))
    ao = np.ones(len(mb.co), np.float32)
    for i, p in enumerate(mb.co):
        n = Vector(vn[i])
        o = p + n * 0.0015
        tot = occ = 0.0
        for d in dirs:
            c = d.dot(n)
            if c <= 0.05:
                continue
            tot += c
            hit = bvh.ray_cast(o, d, dist)
            if hit[0] is not None:
                occ += c * (1 - hit[3] / dist) ** 0.5
        ao[i] = 1 - occ / max(tot, 1e-6)
    return ao


def rasterize(mb, auv, size=ATLAS):
    fid = np.full((size, size), -1, np.int32)
    bw = np.zeros((size, size, 3), np.float32)
    cor = np.zeros((size, size, 3), np.int32)
    for fi in range(len(mb.faces)):
        if mb.fmir[fi]:
            continue
        n = len(mb.faces[fi])
        uv = auv[fi]
        for a, b, c in [(0, k, k + 1) for k in range(1, n - 1)]:
            T = np.array([(uv[i][0] * size - 0.5, (1 - uv[i][1]) * size - 0.5) for i in (a, b, c)])
            x0 = max(int(np.floor(T[:, 0].min() - 1)), 0)
            x1 = min(int(np.ceil(T[:, 0].max() + 1)), size - 1)
            y0 = max(int(np.floor(T[:, 1].min() - 1)), 0)
            y1 = min(int(np.ceil(T[:, 1].max() + 1)), size - 1)
            if x1 < x0 or y1 < y0:
                continue
            d = (T[1, 1] - T[2, 1]) * (T[0, 0] - T[2, 0]) + (T[2, 0] - T[1, 0]) * (T[0, 1] - T[2, 1])
            if abs(d) < 1e-10:
                continue
            ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            l0 = ((T[1, 1] - T[2, 1]) * (xs - T[2, 0]) + (T[2, 0] - T[1, 0]) * (ys - T[2, 1])) / d
            l1 = ((T[2, 1] - T[0, 1]) * (xs - T[2, 0]) + (T[0, 0] - T[2, 0]) * (ys - T[2, 1])) / d
            l2 = 1 - l0 - l1
            # допуск в пол-текселя от края: l_i >= -0.7 / высота_i
            area2 = abs(d)
            hs = [area2 / max(np.hypot(*(T[(i + 2) % 3] - T[(i + 1) % 3])), 1e-6) for i in range(3)]
            m = (l0 >= -0.7 / hs[0]) & (l1 >= -0.7 / hs[1]) & (l2 >= -0.7 / hs[2])
            ins = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            cur = fid[ys, xs]
            wr = m & ((cur == -1) | ins)
            if not wr.any():
                continue
            L = np.clip(np.stack([l0, l1, l2], -1), 0, None)
            L /= L.sum(-1, keepdims=True)
            yy, xx = ys[wr], xs[wr]
            fid[yy, xx] = fi
            bw[yy, xx] = L[wr]
            cor[yy, xx] = (a, b, c)
    return fid, bw, cor


def bake_atlas(mb, auv, R):
    vn = vertex_normals(mb)
    ao = vertex_ao(mb, vn)
    fid, bw, cor = rasterize(mb, auv)
    S = ATLAS
    valid = fid >= 0
    F = np.full((len(mb.faces), 4), 0, np.int64)
    FU = np.zeros((len(mb.faces), 4, 2), np.float32)
    for fi, ids in enumerate(mb.faces):
        F[fi, :len(ids)] = ids
        FU[fi, :len(ids)] = mb.fuv[fi]
    co = np.array([tuple(c) for c in mb.co], np.float32)
    yy, xx = np.nonzero(valid)
    f = fid[yy, xx]
    w = bw[yy, xx]
    cc = cor[yy, xx]
    vids = F[f[:, None], cc]
    P = (co[vids] * w[..., None]).sum(1)
    N = (vn[vids] * w[..., None]).sum(1)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    A = (ao[vids] * w).sum(1)
    LUV = (FU[f[:, None], cc] * w[..., None]).sum(1)
    tags = np.array(mb.ftag, dtype=object)[f]
    isls = np.array(mb.fisl, dtype=object)[f]
    rgb = np.zeros((len(f), 3), np.float32)
    alpha = np.ones(len(f), np.float32)
    isl_v = {}
    for name in set(mb.fisl):
        vs = [v for fi in range(len(mb.faces)) if mb.fisl[fi] == name for _, v in mb.fuv[fi]]
        isl_v[name] = (min(vs), max(vs))
    t = R["tones"]
    for tag in sorted(set(tags)):
        sel = tags == tag
        c, a = paint(tag, R, P[sel], N[sel], A[sel], LUV[sel], isls[sel], isl_v)
        rgb[sel] = c
        alpha[sel] = a
    img = np.zeros((S, S, 3), np.float32)
    alp = np.zeros((S, S), np.float32)
    img[yy, xx] = np.clip(rgb, 0, 1)
    alp[yy, xx] = alpha
    img = quantize(img, valid)
    full = grow(np.concatenate([img, alp[..., None]], 2), valid, 6)
    # пустые места атласа — тоже цветом соседей (без белых дыр на дальних мип-уровнях)
    near = valid | (np.abs(full).sum(2) > 0)
    full = grow(full, near, 60)
    full[..., 3] = np.where(valid, alp, (full[..., 3] > 0.5).astype(np.float32))
    full[..., 3] = np.where(np.isnan(full[..., 3]), 1.0, full[..., 3])
    return full, valid, {"atlas_fill": round(float(valid.mean()), 3), "ao_min": round(float(ao.min()), 3)}


def quantize(img, valid, k=256, iters=10):
    """Палитра 256 цветов без дизеринга (как 8-битные CLUT-текстуры PS2)."""
    X = img[valid]
    rng = np.random.default_rng(7)
    cent = X[rng.choice(len(X), k, replace=False)].copy()

    def assign(Y):
        lab = np.empty(len(Y), np.int32)
        for s in range(0, len(Y), 16384):
            d = ((Y[s:s + 16384, None, :] - cent[None]) ** 2).sum(-1)
            lab[s:s + 16384] = d.argmin(1)
        return lab
    for _ in range(iters):
        lab = assign(X)
        cnt = np.bincount(lab, minlength=k)
        for ch in range(3):
            sm = np.bincount(lab, weights=X[:, ch], minlength=k)
            cent[:, ch] = np.where(cnt > 0, sm / np.maximum(cnt, 1), cent[:, ch])
    out = img.copy()
    out[valid] = cent[assign(X)]
    return out


def paint(tag, R, P, N, A, LUV, isls, isl_v):
    t = R["tones"]
    n = len(P)
    alpha = np.ones(n, np.float32)
    u, v = LUV[:, 0], LUV[:, 1]
    top = 0.88 + 0.12 * np.clip(N[:, 2], -1, 1)                    # свет сверху
    occ = (0.52 + 0.48 * A)                                          # AO
    skin = (t["skin"] * 0.5 + t["skin2"] * 0.5)
    if tag == "face":
        c = proj_face(R, P, N)
        # пряди волос, нарисованные поверх лица на листе, -> кожа
        hue = c[:, 0] - c[:, 2]
        hair = nsm((hue - 0.075) / 0.04) * nsm((c @ LUMW - 0.40) / 0.08)
        sk = skin[None, :] * (0.85 + 0.25 * np.clip(N[:, 2] * 0.5 + 0.5, 0, 1))[:, None]
        c = c * (1 - hair[:, None]) + sk * hair[:, None]
        # бока и низ головы (под волосами и в горле водолазки) — кожа в тени
        back = nsm((N[:, 1] + 0.15) / 0.4)
        c = c * (1 - back[:, None]) + (skin * 0.55)[None, :] * back[:, None]
        # родинка / растёкшаяся подводка под правым глазом (фото)
        d = np.hypot((P[:, 0] + EYE_X + 0.004) / 0.0011, (P[:, 2] - EYE_Z + 0.0105) / 0.0011)
        c = c * (1 - 0.55 * nsm(1.2 - d))[:, None]
        c = tone(c, skin, amount=0.30, shift=2.0)
        c = c * (0.72 + 0.28 * A)[:, None]
    elif tag == "scalp":
        c = np.tile(t["hair"] * 0.42, (n, 1))
    elif tag == "socket":
        c = np.tile(skin * 0.30, (n, 1))
    elif tag == "mouth":
        c = np.tile(col((0.16, 0.06, 0.07)), (n, 1))
        front = P[:, 1] < -0.060
        zz = P[:, 2] - MZ
        upper = front & (zz > 0.0004) & (zz < 0.0045) & (np.abs(P[:, 0]) < 0.0175)
        lower = front & (zz < -0.0004) & (zz > -0.0040) & (np.abs(P[:, 0]) < 0.0150)
        gapx = np.abs(np.mod(P[:, 0] / 0.0034 + 0.5, 1.0) - 0.5) > 0.42
        teeth = (upper | lower) & ~gapx
        c[teeth] = col((0.50, 0.47, 0.42)) * (0.75 + 0.25 * nsm((np.abs(zz) - 0.0008) / 0.002))[teeth, None]
        c = c * (0.55 + 0.45 * nsm((-P[:, 1] - 0.058) / 0.01))[:, None]
    elif tag == "eye":
        ex, ey = R["tones"]["_eye_c"]
        RI = RE * math.sin(rad(33))
        r = np.hypot(u, v)
        iris = bilinear(R["sheet"], ex + u / RI * 15.0, ey - v / RI * 15.0)
        iris = tone(iris, col((0.40, 0.46, 0.50)), amount=0.35)
        limb = nsm((r / RI - 0.82) / 0.18)
        iris = iris * (1 - 0.45 * limb)[:, None]
        scl = col((0.66, 0.63, 0.62))[None, :] * (1 - 0.35 * nsm((r / RE - 0.50) / 0.45))[:, None]
        scl = scl * (1 - 0.50 * nsm((v / RE + 0.1) / 0.6))[:, None]        # тень от верхнего века
        k = nsm((RI - r) / 0.0004)
        c = scl * (1 - k[:, None]) + iris * k[:, None]
        hl = nsm(1.0 - np.hypot((u + 0.0022) / 0.0011, (v - 0.0024) / 0.0011))
        c = c * (1 - hl[:, None]) + col((0.95, 0.95, 0.95))[None, :] * hl[:, None]
    elif tag.startswith("hair"):
        # спереди — панель лица; сбоку — профиль, но только позади лица (иначе на прядь ложится
        # профиль носа/губ) и без заколки на левом боку (на листе она только справа); сзади — вид со спины
        fx, fy, kf = FACE_F
        px_, py_, kp = FACE_P
        img = R["sheet"]
        wf = np.clip(-N[:, 1], 0, 1) ** 2
        ws = N[:, 0] ** 2 * nsm((P[:, 1] + 0.030) / 0.025)
        ws = ws * (1 - (P[:, 0] > 0) * nsm((P[:, 2] - 1.575) / 0.01) * nsm((0.06 - P[:, 1]) / 0.02))
        wb = np.clip(N[:, 1], 0, 1) ** 2 * 0.0     # вид сзади на листе пятнистый (капюшон, фон) — сзади базовый тон
        w0 = 0.10
        cf = bilinear(img, fx + P[:, 0] / kf, fy + (EYE_Z - P[:, 2]) / kf)
        cs = bilinear(img, px_ - P[:, 1] / kp, py_ + (EYE_Z - P[:, 2]) / kp)
        cb = proj_body(R, P, N, front=0.0, back=1.0, side=0.0)
        c = (cf * wf[:, None] + cs * ws[:, None] + cb * wb[:, None] + t["hair"][None, :] * w0) / \
            (wf + ws + wb + w0)[:, None]
        c = tone(c, t["hair"], amount=0.55, shift=3.0)
        # пряди — образец волос с листа («доп. детали»), вдоль развёртки v
        streak = 1.0 + 0.85 * tile(R["sw"]["hair"], u, v, 0.0011) + 0.10 * (vnoise(u * 160.0, v * 6.0, 11) - 0.5)
        c = c * streak[:, None]
        if tag == "hair_cap":
            part = np.exp(-(P[:, 0] / 0.0028) ** 2) * (P[:, 1] < -0.02)
            c = c * (1 - 0.40 * part)[:, None] * (0.86 + 0.14 * nsm((-v) / 0.02))[:, None]
            fr = 0.0055 * (0.5 + 0.5 * np.sin(u * 900.0 + 3 * np.sin(u * 230.0)))
            alpha = ((-v) > fr * (np.abs(P[:, 0]) < 0.06)).astype(np.float32)
        elif tag == "hair_cur":
            vmin, vmax = min(isl_v[i][0] for i in set(isls)), max(isl_v[i][1] for i in set(isls))
            tt = (vmax - v) / (vmax - vmin)
            tri = lambda x: 1 - np.abs(np.mod(x, 1.0) - 0.5) * 2
            length = 0.84 + 0.16 * (0.6 * tri(u * 60 + 0.3 * np.sin(u * 170.0)) ** 0.7 + 0.4 * tri(u * 140 + 0.4))
            alpha = (tt < length).astype(np.float32)
            c = c * (1 - 0.22 * nsm((tt - 0.55) / 0.45))[:, None]
        else:
            vmin = np.array([isl_v[i][0] for i in isls])
            vmax = np.array([isl_v[i][1] for i in isls])
            tt = (vmax - v) / (vmax - vmin)
            half = np.abs(u - 0.013) / 0.013
            split = 0.65 + 0.35 * np.abs(np.sin(u * 480.0))
            alpha = (half < (0.98 - 0.80 * tt ** 1.5) * np.where(tt > 0.5, split, 1.0)).astype(np.float32)
        c = c * (0.62 + 0.38 * A)[:, None]
    elif tag == "clip":
        # рисунок — сама заколка с панели лица (серебро со стразами), по её оси
        cx_, cy_, (dx, dy), ka, kb = CLIP_REF
        c = bilinear(R["sheet"], cx_ + u * ka * dx + v * kb * dy, cy_ + u * ka * dy - v * kb * dx)
        c = tone(c, col((0.55, 0.55, 0.58)), amount=0.35, shift=1.0, sat=0.6)
        rim = nsm((np.maximum(np.abs(u) / 0.032, np.abs(v) / 0.0078) - 0.80) / 0.2)
        c = c * (1 - 0.45 * rim)[:, None] * top[:, None]
    elif tag == "clip_edge":
        c = col((0.36, 0.36, 0.39))[None, :] * (0.7 + 0.3 * np.clip(N[:, 2] * 0.5 + 0.5, 0, 1))[:, None]
    elif tag == "metal":
        c = col((0.70, 0.70, 0.74))[None, :] * (0.55 + 0.55 * np.clip(N[:, 2] * 0.5 + 0.5 - 0.2 * N[:, 1], 0, 1))[:, None]
    elif tag == "neck" or tag == "inner":
        ph = np.mod((1.452 - P[:, 2]) / STRIPE_P + 0.25, 1.0)
        stripe = nsm((np.abs(ph - 0.5) - 0.12) / 0.06)               # 1 — розовая полоса
        knit = tile(R["sw"]["knit"], LUV[:, 0], P[:, 2] * -1.0 + 0.0, 0.00125)
        c = (col(t["stripe_dark"])[None, :] * (1 - stripe[:, None]) + col(t["pink"])[None, :] * stripe[:, None])
        c = c * (1.0 + 0.55 * knit)[:, None]
        if tag == "neck":
            c = c * (1 - 0.40 * np.clip(N[:, 1] * 1.5, 0, 1))[:, None]   # сзади — в тени волос
            c = c * (1 - 0.30 * np.clip(N[:, 2], 0, 1))[:, None]
            c = c * (0.60 + 0.40 * nsm((1.452 - P[:, 2]) / 0.012))[:, None]  # под подбородком тень
        else:
            low = P[:, 2] < 1.030
            pb = proj_body(R, P, N, back=0.0, side=0.0)
            c[low] = pb[low]
            c = c * (0.70 + 0.30 * nsm((1.36 - P[:, 2]) / 0.05))[:, None]  # у ворота — тень меха
        c = c * occ[:, None] * top[:, None]
    elif tag in ("jacket", "sleeve", "hood"):
        if tag == "sleeve":
            c = proj_body(R, P, N, side=0.15)
        elif tag == "hood":
            c = proj_body(R, P, N, front=0.3, back=1.0, side=0.5)
        else:
            c = proj_body(R, P, N, side=0.35)
        c = tone(c, t["jacket"], amount=0.55, shift=3.0)
        c = c * (1.0 + 0.45 * tile(R["sw"]["denim"], LUV[:, 0], LUV[:, 1], 0.0011))[:, None]
        c = c * occ[:, None] * top[:, None]
    elif tag in ("fur", "lining"):
        fur = col(t["fur"])[None, :] * (1.0 + 0.9 * tile(R["sw"]["fur"], LUV[:, 0], LUV[:, 1], 0.0011))[:, None]
        if tag == "lining":
            pb = proj_body(R, P, N, back=0.0, side=0.3)
            k = nsm((P[:, 2] - 1.12) / 0.06)[:, None]
            c = pb * (1 - k) + fur * k
        else:
            c = fur
        c = tone(c, col(t["fur"]), amount=0.45, shift=2.0)
        c = c * occ[:, None] * top[:, None]
    elif tag == "jeans":
        c = proj_body(R, P, N, side=0.5)
        c = c * (0.55 + 0.45 * nsm((0.86 - P[:, 2]) / 0.06))[:, None]        # тень под курткой
        c = tone(c, t["jeans"], amount=0.5, shift=3.0)
        c = c * (1.0 + 0.40 * tile(R["sw"]["jeans"], LUV[:, 0], LUV[:, 1], 0.0012))[:, None]
        c = c * occ[:, None] * top[:, None]
    elif tag == "boot":
        c = proj_body(R, P, N, side=1.0)
        c = tone(c, t["boot"], amount=0.45, shift=2.0)
        c = c * occ[:, None] * top[:, None]
    elif tag == "sole":
        c = proj_body(R, P, N, side=1.0) * 0.85
        c = np.where((N[:, 2] < -0.6)[:, None], col((0.05, 0.05, 0.05)), c)
        c = c * occ[:, None]
    elif tag in ("hand", "finger"):
        c = skin[None, :] * col((0.95, 0.88, 0.94))[None, :] * (0.78 + 0.18 * vnoise(P[:, 0] * 900, P[:, 2] * 900, 51))[:, None]
        c = c * (0.70 + 0.30 * np.clip(-N[:, 1] * 0.5 + 0.5, 0, 1))[:, None]
        c = c * occ[:, None] * top[:, None]
    elif tag == "nail":
        c = np.tile(col((0.16, 0.08, 0.11)), (n, 1)) * top[:, None]
    else:  # dark — изнанка, крышки
        c = np.tile(col((0.035, 0.035, 0.04)), (n, 1))
    return np.clip(c, 0, 1), alpha


def save_atlas(full, path):
    S = full.shape[0]
    img = bpy.data.images.get("margo") or bpy.data.images.new("margo", S, S, alpha=True)
    if tuple(img.size) != (S, S):
        img.scale(S, S)
    img.pixels.foreach_set(np.ascontiguousarray(full[::-1]).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.alpha_mode = 'STRAIGHT'
    img.save()
    img.filepath = path
    img.reload()
    return img


# =====================================================================================
#  Превью: ортографические кадры Workbench (Flat + Texture — свет только тот, что нарисован в текстуре)
# =====================================================================================
SHOTS = [  # имя, направление взгляда камеры -> на модель, разрешение, ширина кадра (м), центр
    ("front", (0, 1, 0), (640, 960), 1.86, (0, 0, 0.88)),
    ("side", (1, 0, 0), (640, 960), 1.86, (0, 0, 0.88)),       # её правый бок (как на листе)
    ("back", (0, -1, 0), (640, 960), 1.86, (0, 0, 0.88)),
    ("face", (0, 1, 0), (640, 640), 0.30, (0, -0.03, 1.548)),
    ("face34", (-0.62, 1, -0.06), (640, 640), 0.30, (0, -0.03, 1.548)),
    ("faceside", (1, 0, 0), (640, 640), 0.30, (0, -0.03, 1.548)),
]


def preview(sc, objs, tag, outdir, modes=("flat",)):
    if not outdir:
        return []
    os.makedirs(outdir, exist_ok=True)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.show_specular_highlight = False
    sh.show_backface_culling = False
    sh.show_shadows = False
    sh.show_cavity = False
    sh.show_object_outline = False
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    if sc.world is None:
        sc.world = bpy.data.worlds.new("MgPrevWorld")
    keep = {o: o.hide_render for o in sc.objects}
    for o in sc.objects:
        o.hide_render = o not in objs
    arms = [o for o in objs if o.type == 'ARMATURE']
    pp = {a: a.data.pose_position for a in arms}
    for a in arms:
        a.data.pose_position = 'REST'
    cam_d = bpy.data.cameras.new("MgPrevCam")
    cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new("MgPrevCam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    outs = []
    for mode in modes:
        if mode == "flat":
            sh.light, sh.color_type = 'FLAT', 'TEXTURE'
            sc.world.color = (0.30, 0.30, 0.31)
        elif mode == "studio":
            sh.light, sh.color_type = 'STUDIO', 'TEXTURE'
            sc.world.color = (0.30, 0.30, 0.31)
        elif mode == "clay":
            sh.light, sh.color_type = 'STUDIO', 'SINGLE'
            sh.single_color = (0.62, 0.60, 0.58)
            sc.world.color = (0.30, 0.30, 0.31)
        elif mode == "wire":
            sh.light, sh.color_type = 'STUDIO', 'SINGLE'
            sh.single_color = (0.62, 0.60, 0.58)
            sc.world.color = (0.30, 0.30, 0.31)
        else:  # silhouette
            sh.light, sh.color_type = 'FLAT', 'SINGLE'
            sh.single_color = (0.0, 0.0, 0.0)
            sc.world.color = (1.0, 1.0, 1.0)
        for name, d, (rw, rh), scale, c in SHOTS:
            if mode == "silhouette" and name.startswith("face") and name != "faceside":
                continue
            d = Vector(d).normalized()
            sc.render.resolution_x, sc.render.resolution_y = rw, rh
            sc.render.resolution_percentage = 100
            cam_d.ortho_scale = scale
            cam.location = Vector(c) - d * 6
            cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = os.path.join(outdir, "%s_%s_%s.png" % (tag, mode, name))
            bpy.ops.render.render(write_still=True)
            outs.append(sc.render.filepath)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_d)
    for o, h in keep.items():
        o.hide_render = h
    for a, p in pp.items():
        a.data.pose_position = p
    return outs


# =====================================================================================
# =====================================================================================
#  Скелет, перенос одобренных анимаций, экспорт
# =====================================================================================
FPS = 30


def build_armature(sc):
    ad = bpy.data.armatures.new(NAME + "Rig")
    arm = bpy.data.objects.new(NAME, ad)           # имя объекта «Margo» — под него слот действий OBMargo
    sc.collection.objects.link(arm)
    ensure_ctx(sc, [arm], arm)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = {}
    for name, par, h, t, z in BONES:
        b = ad.edit_bones.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        if z is None:                                # Jaw: локальная X = мировая X (рот открывается вокруг X)
            d = (Vector(t) - Vector(h)).normalized()
            z = Vector((1, 0, 0)).cross(d)
        b.align_roll(Vector(z))
        b.use_deform = True
        b.use_connect = False
        if par:
            b.parent = eb[par]
        eb[name] = b
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return arm


def load_clips(sc, arm):
    """Одобренные Idle / Walk / Run из старого blender/margo.blend — без изменений, как NLA-дорожки."""
    sc.render.fps, sc.render.fps_base = FPS, 1.0
    tmp = os.path.join(tempfile.gettempdir(), "margo_old_clips.blend")
    shutil.copy2(BLEND, tmp)                        # BLEND потом перезаписывается — читаем копию
    want = [NAME + "_" + c for c in CLIPS]
    with bpy.data.libraries.load(tmp, link=False) as (src, dst):
        missing = [a for a in want if a not in src.actions]
        dst.actions = [a for a in want if a in src.actions]
    if missing:
        raise RuntimeError("нет действий в старом margo.blend: %s" % missing)
    acts = {a.name: a for a in dst.actions}
    ad = arm.animation_data or arm.animation_data_create()
    for tr in list(ad.nla_tracks):
        ad.nla_tracks.remove(tr)
    ad.action = None
    bones = {b.name for b in arm.data.bones}
    out = {}
    for clip in CLIPS:
        act = acts[NAME + "_" + clip]
        act.use_fake_user = False
        paths = set()
        for lay in act.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        paths.add(fc.data_path.split('"')[1] if '"' in fc.data_path else fc.data_path)
        lost = sorted(p for p in paths if p not in bones)
        if lost:
            raise RuntimeError("%s: кости не найдены %s" % (clip, lost))
        tr = ad.nla_tracks.new()
        tr.name = clip
        f0 = int(round(act.frame_range[0]))
        st = tr.strips.new(clip, f0, act)
        if act.slots:
            st.action_slot = act.slots[0]
        st.blend_type = 'REPLACE'
        st.extrapolation = 'HOLD'
        tr.mute = False
        out[clip] = (f0, int(round(act.frame_range[1])), len(paths))
    try:
        os.remove(tmp)
    except OSError:
        pass
    return out


def foot_check(sc, arm):
    """Самая низкая точка стоп по каждому клипу (сравнить со старой моделью: должно совпасть)."""
    ad = arm.animation_data
    out = {}
    solo = {tr: tr.mute for tr in ad.nla_tracks}
    for tr in ad.nla_tracks:
        for o in ad.nla_tracks:
            o.mute = o is not tr
        st = tr.strips[0]
        lo = 9.0
        for f in range(int(st.frame_start), int(st.frame_end) + 1, 2):
            sc.frame_set(f)
            for s in ("L", "R"):
                pb = arm.pose.bones["Foot" + s]
                lo = min(lo, (arm.matrix_world @ pb.tail).z, (arm.matrix_world @ pb.head).z)
        out[tr.name] = round(lo, 4)
    for tr, m in solo.items():
        tr.mute = m
    sc.frame_set(0)
    return out


def join_and_skin(sc, objs, arm):
    body = objs["body"][0]
    parts = [objs[k][0] for k in ("eyes", "clip", "piercing")]
    ensure_ctx(sc, [body] + parts, body)
    bpy.ops.object.join()
    body.name = body.data.name = NAME + "Mesh"
    body.parent = arm
    body.matrix_parent_inverse = Matrix.Identity(4)
    mod = body.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    return body


def export_gltf(sc, arm, body):
    arm.data.pose_position = 'POSE'
    ensure_ctx(sc, [arm, body], arm)
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(OUT_DIR, "margo.gltf"), use_selection=True, use_active_scene=True,
        export_format='GLTF_SEPARATE', export_keep_originals=True, export_apply=False, export_skins=True,
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_frame_step=1, export_optimize_animation_size=True, export_anim_single_armature=True,
        export_def_bones=True, export_reset_pose_bones=True, export_bake_animation=False,
        export_yup=True, export_texcoords=True, export_normals=True, export_materials='EXPORT')


def gltf_summary():
    import json
    with open(os.path.join(OUT_DIR, "margo.gltf"), encoding="utf-8") as fh:
        g = json.load(fh)
    return {"nodes": len(g["nodes"]), "joints": [g["nodes"][j]["name"] for j in g["skins"][0]["joints"]],
            "meshes": [(m["name"], len(m["primitives"])) for m in g["meshes"]],
            "materials": [(m["name"], m.get("alphaMode", "OPAQUE"), m.get("doubleSided", False)) for m in g["materials"]],
            "anims": [(a["name"], len(a["channels"])) for a in g.get("animations", [])],
            "images": [i.get("uri") for i in g.get("images", [])]}


def tri_count(mb, fsel=None):
    fsel = range(len(mb.faces)) if fsel is None else fsel
    return sum(len(mb.faces[f]) - 2 for f in fsel)


def stats(mb):
    by = {}
    for fi in range(len(mb.faces)):
        k = mb.fisl[fi]
        k = "hair" if k.startswith("hair") else "hand" if k.startswith(("hand", "finger", "thumb")) else k
        by[k] = by.get(k, 0) + len(mb.faces[fi]) - 2
    return dict(sorted(by.items(), key=lambda kv: -kv[1]))


def main_before():
    sc = win().scene
    objs = [o for o in sc.objects if o.name in ("MargoMesh", "Margo")]
    return {"previews": preview(sc, objs, "before", PREVIEW, ("flat", "studio", "silhouette"))}


def fresh_scene():
    """Пустая сцена. Не через read_homefile: после него в том же вызове у контекста нет окна и
    режимные операторы (Edit Mode для костей) не работают — поэтому чистим текущий файл сами."""
    sc = win().scene
    ob = bpy.context.view_layer.objects.active
    if ob is not None and ob.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for s in list(bpy.data.scenes):
        if s is not sc:
            bpy.data.scenes.remove(s)
    ids = []
    for blk in ("objects", "meshes", "armatures", "materials", "images", "actions", "cameras", "lights",
                "curves", "collections", "worlds", "node_groups", "textures"):
        ids += list(getattr(bpy.data, blk))
    bpy.data.batch_remove(ids)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    sc.name = SCENE
    sc.unit_settings.system = 'METRIC'
    return sc


def main():
    if STAGE == "before":
        return main_before()
    sc = fresh_scene()
    mb, info = build_all()
    auv, k, layout = pack_uv(mb)
    info["tris"] = tri_count(mb)
    info["by_island"] = stats(mb)
    info["uv_scale_px_per_m"] = round(k * ATLAS, 1)
    info["verts"] = len(mb.co)
    if info["tris"] > BUDGET:
        print("!!! PS2 BUDGET: Margo %d > %d" % (info["tris"], BUDGET))
    img = None
    if STAGE in ("tex", "full"):
        R = prep_refs()
        full, valid, tinfo = bake_atlas(mb, auv, R)
        info.update(tinfo)
        info["eye_c"] = R["tones"]["_eye_c"]
        os.makedirs(OUT_DIR, exist_ok=True)
        img = save_atlas(full, os.path.join(OUT_DIR, "margo.png"))
    mats = [make_material(NAME + "Body", img, False), make_material(NAME + "Hair", img, True)]
    objs = make_objects(mb, auv, sc.collection, mats)
    modes = ("clay", "silhouette") if STAGE == "geo" else ("flat", "studio", "silhouette")
    if STAGE == "full":
        arm = build_armature(sc)
        info["clips"] = load_clips(sc, arm)
        body = join_and_skin(sc, objs, arm)
        info["feet_min_z"] = foot_check(sc, arm)
        info["previews"] = preview(sc, [arm, body], "after", PREVIEW, modes)
        export_gltf(sc, arm, body)
        info["gltf"] = gltf_summary()
        ensure_ctx(sc, [], arm)
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
        bpy.ops.file.make_paths_relative()               # текстура — как //../characters/margo/margo.png
        bpy.ops.wm.save_mainfile()
        info["blend_image"] = img.filepath if img else None
        return info
    info["previews"] = preview(sc, [o for o, f, u in objs.values()], STAGE, PREVIEW, modes)
    globals()["_MB"], globals()["_AUV"], globals()["_LAYOUT"] = mb, auv, layout
    return info


result = main()
