# -*- coding: utf-8 -*-
# ВАЗ-2109 «девятка» (задача YUR-52): пятидверный хэтчбек, четыре цвета кузова.
#
# Референс и исходные текстуры (из задачи) — docs/references/vaz2109/:
#   reference.png — вид сбоку, спереди, сзади, 3/4;
#   textures/paint_{lightgray,black,red,green}.png — краска кузова, plastic_matte — чёрный пластик,
#   dirt_decal — грязь (умножение), wheel_steel — штампованный диск, tire — протектор,
#   lights — рифлёные стёкла фар и фонарей, glass_black — непрозрачное тёмное стекло.
# Исходники 1024 px; в игру уходят атласы ≤ 512 (правило PS2-инструкции).
#
# Что получается (assets/models/props/vaz2109.gltf, отдельные объекты под общим корнем Vaz2109):
#   Vaz2109_Body          — кузов одним лофтом по сечениям; окна, фары, фонари, ручки, молдинги, швы дверей,
#                           грязь на порогах и ржавчина у арок — нарисованы в атласе 512×512
#                           (assets/textures/vaz2109_body_<цвет>.png — четыре атласа на одной развёртке);
#   Vaz2109_BumperFront / Vaz2109_BumperRear — чёрный пластик, спереди номер и прорези;
#   Vaz2109_Wheel_FL/FR/RL/RR_nocol — колёса (точка опоры — центр колеса, игра может их крутить);
#   Vaz2109_Mirror_L/R_nocol, Vaz2109_Mudflap_L/R_nocol, Vaz2109_Exhaust_nocol — мелочи.
# Пластик, резина, диски — общий атлас 256×256 assets/textures/vaz2109_parts.png.
# Цвет кузова в игре выбирается в scenes/props/vaz2109.tscn (скрипт scripts/world/vaz2109.gd, поле paint).
#
# Размеры как у настоящей: длина 4,0 м, ширина 1,65 м, высота 1,40 м, база 2,46 м, колесо Ø 0,56 м.
#
# Запуск — только через Blender MCP (живой Blender), строит в своей сцене «Vaz2109»:
#   exec(open(r"<корень>/tools/blender/build_vaz2109.py", encoding="utf-8").read(),
#        {"__file__": r"<корень>/tools/blender/build_vaz2109.py", "__name__": "__main__"})
# Blender: Z вверх, перёд машины — +Y (в Godot это −Z, «вперёд»), центр — между осями на земле.
import bpy, bmesh, os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for _m in ("tex_lib", "ps2_style", "ps2_budget", "photo_tex"):   # в живом Blender модули могли прийти из другой копии репо
    sys.modules.pop(_m, None)
import tex_lib, ps2_style, ps2_budget
import photo_tex as pt

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "docs", "references", "vaz2109", "textures")
OUT = os.path.join(ROOT, "assets", "models", "props")
PAINTS = ["lightgray", "black", "red", "green"]

# ------------------------------------------------------------------ форма кузова (м)
# Верх кузова по центру (капот → лобовое → крыша → стекло двери багажника → зад)
ZTOP = [(2.03, 0.70), (1.99, 0.76), (1.90, 0.795), (1.10, 0.875), (0.72, 0.905), (-0.08, 1.39), (-0.30, 1.405),
        (-0.95, 1.39), (-1.20, 1.345), (-1.80, 1.02), (-1.92, 0.985), (-2.00, 0.94), (-2.03, 0.86)]
# Линия плеча (нижний край окон)
BELT = [(2.03, 0.66), (1.99, 0.71), (1.90, 0.745), (1.10, 0.825), (0.72, 0.86), (-1.20, 0.95), (-1.80, 0.985),
        (-1.92, 0.94), (-2.03, 0.82)]
HW = [(2.03, 0.73), (1.97, 0.77), (1.85, 0.80), (-1.85, 0.80), (-1.98, 0.78), (-2.03, 0.75)]   # полуширина
HWT = [(0.72, 0.68), (-0.08, 0.62), (-1.20, 0.62), (-1.80, 0.66)]                               # крыша, полуширина
ZB = [(2.03, 0.45), (1.75, 0.40), (1.62, 0.30), (-1.66, 0.30), (-1.78, 0.40), (-2.03, 0.45)]    # низ кузова
GLASS_Y = (0.72, -1.80)          # где у кузова «стеклянная» надстройка
WHEELS_Y = (1.21, -1.25)         # оси
WHEEL_R, WHEEL_W, TRACK = 0.28, 0.17, 0.70
ARCH_R = 0.37
WINDSHIELD = ((0.72, 0.905), (-0.08, 1.39))
HATCH = ((-1.20, 1.345), (-1.80, 1.02))
STATIONS = [2.03, 1.99, 1.92, 1.80, 1.70, 1.58, 1.50, 1.40, 1.30, 1.21, 1.12, 1.02, 0.92, 0.84, 0.72, 0.50, 0.25,
            -0.08, -0.30, -0.60, -0.88, -0.97, -1.07, -1.20, -1.30, -1.40, -1.50, -1.62, -1.72, -1.80, -1.92, -2.00,
            -2.03]


def f(tab, y):
    t = sorted(tab)
    return float(np.interp(y, [a for a, _ in t], [b for _, b in t]))


def fa(tab, y):
    t = sorted(tab)
    return np.interp(y, [a for a, _ in t], [b for _, b in t])


def green(y):
    return GLASS_Y[1] < y < GLASS_Y[0] - 1e-6


def zbottom(y):
    z = f(ZB, y)
    for yc in WHEELS_Y:
        d = abs(y - yc)
        if d < ARCH_R:
            z = max(z, WHEEL_R + math.sqrt(ARCH_R ** 2 - d * d))
    return z


def section(y):
    """Половина сечения (x ≥ 0) снизу по центру → вверх по центру: 9 точек (x, z)."""
    zb, zt, hw = zbottom(y), f(ZTOP, y), f(HW, y)
    zbl = f(BELT, y)
    hwt = f(HWT, y) if green(y) else hw - 0.10
    z3 = max(0.60, zb + 0.09)
    return [(0.0, zb), (hw - 0.05, zb), (hw, zb + 0.05), (hw + 0.005, z3), (hw - 0.005, zbl - 0.04),
            (hw - 0.04, zbl), (hwt, zt - 0.035), (hwt - 0.07, zt), (0.0, zt + 0.012)]


# дуговая длина по верху кузова (развёртка капот-лобовое-крыша-багажник)
_YS = np.linspace(2.03, -2.03, 800)
_ZS = fa(ZTOP, _YS)
_S = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_YS), np.diff(_ZS)))])
S_TOTAL = float(_S[-1])


def s_of(y):
    return np.interp(-np.asarray(y), -_YS, _S)


def y_of(s):
    return np.interp(s, _S, _YS)


# ------------------------------------------------------------------ развёртка атласа кузова (512, пиксели, 0 — верх)
A = 512
SIDE_K, SIDE_Y0, SIDE_Z0, SIDE_R0 = 124.0, 2.06, 1.47, 10      # бок: col=(2.06−y)·124, row=10+(1.47−z)·124
TOP_R0, TOP_K = 175, 120.0                                     # верх: col=s/S·511, row=175+|x|·120
FR_R0, FR_K, FR_Z0 = 285, 150.0, 1.0                           # перед (0..255) и зад (256..511)
UNDER = (20, 470)


def uv_body(kind, x, y, z):
    if kind == "side":
        c, r = (SIDE_Y0 - y) * SIDE_K, SIDE_R0 + (SIDE_Z0 - z) * SIDE_K
    elif kind == "top":
        c, r = float(s_of(y)) / S_TOTAL * (A - 1), TOP_R0 + abs(x) * TOP_K
    elif kind == "front":
        c, r = 128 - x * FR_K, FR_R0 + (FR_Z0 - z) * FR_K
    elif kind == "rear":
        c, r = 384 + x * FR_K, FR_R0 + (FR_Z0 - z) * FR_K
    else:
        c, r = UNDER
    return (c / A, 1 - r / A)


# ------------------------------------------------------------------ текстуры
def src(name):
    return pt.load(os.path.join(SRC, name + ".png"))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def outline(mask, px=1):
    """Тонкая рамка снаружи маски (резиновый уплотнитель, щель)."""
    m = mask.copy()
    for _ in range(px):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m & ~mask


def body_layers():
    """Всё, кроме самой краски: множитель светотени/грязи и накладки (стекло, фары, пластик) с маской."""
    rows, cols = np.mgrid[0:A, 0:A].astype(np.float32)
    mult = np.ones((A, A, 3), np.float32)
    over = np.zeros((A, A, 3), np.float32)
    om = np.zeros((A, A), bool)
    plastic = pt.resize(src("plastic_matte"), 128, 128)
    plastic = np.tile(plastic, (4, 4, 1))[:A, :A] * 0.9
    glass = np.tile(pt.resize(src("glass_black"), 256, 256), (2, 2, 1))
    lights = src("lights")
    clear = pt.resize(lights[0:256, 0:256], 64, 64)
    red = pt.resize(lights[128:256, 512:768], 128, 64)
    orange = pt.resize(lights[128:256, 768:1024], 128, 64)
    dirt = src("dirt_decal")

    def put(mask, rgb):
        nonlocal over, om
        over[mask] = rgb[mask] if rgb.ndim == 3 else rgb
        om |= mask

    def tiled(t):
        h, w = t.shape[:2]
        return np.tile(t, (A // h + 1, A // w + 1, 1))[:A, :A]

    # ---------- бок
    side = rows < 172
    Y = SIDE_Y0 - cols / SIDE_K
    Z = SIDE_Z0 - (rows - SIDE_R0) / SIDE_K
    belt = fa(BELT, Y)
    top = fa(ZTOP, Y)
    shade = 0.78 + 0.27 * smooth(0.30, 0.85, Z) + 0.07 * np.exp(-((Z - (belt - 0.07)) / 0.035) ** 2)
    shade = np.where(Z > belt, 0.97, shade)
    mult[side] *= shade[side][:, None]
    # грязь на порогах: нижняя часть декали (белое — чисто), растянута по длине
    drow = np.clip(1023 - (Z - 0.25) / 0.55 * 480, 0, 1023).astype(int)
    dcol = (cols * 2).astype(int) % 1024
    dmap = dirt[drow, dcol]
    k = (0.9 * (1 - smooth(0.55, 0.80, Z)))[..., None]
    mult[side] *= (1 - k + k * dmap)[side]
    # арки: тёмная щель и рыжая ржавчина вокруг
    for yc in WHEELS_Y:
        d = np.hypot(Y - yc, Z - WHEEL_R)
        gap = side & (d > ARCH_R - 0.005) & (d < ARCH_R + 0.022)
        mult[gap] *= 0.42
        rust = np.exp(-np.maximum(d - ARCH_R - 0.02, 0) / 0.035) * (d > ARCH_R + 0.02) * side
        mult *= (1 - rust[..., None] * np.array((0.30, 0.45, 0.60), np.float32))
    # швы дверей и низ дверей
    for yy, z0, z1 in ((0.74, 0.33, 0.87), (-0.27, 0.33, 1.40), (-1.13, 0.64, 0.95)):
        seam = side & (np.abs(Y - yy) < 0.5 / SIDE_K) & (Z > z0) & (Z < z1)
        mult[seam] *= 0.45
        lit = side & (np.abs(Y - yy - 1.2 / SIDE_K) < 0.5 / SIDE_K) & (Z > z0) & (Z < z1)
        mult[lit] *= 1.12
    doorbot = side & (np.abs(Z - 0.335) < 0.5 / SIDE_K) & (Y < 0.74) & (Y > -1.13) & (Z < 0.4)
    mult[doorbot] *= 0.5
    # молдинг (чёрный пластик) на дверях
    mold = side & (Z > 0.40) & (Z < 0.47) & (Y < 0.82) & (Y > -0.86)
    m = plastic * (0.8 + 0.4 * smooth(0.40, 0.47, Z))[..., None]
    put(mold, m)
    # ручки дверей
    for y0 in (-0.20, -1.06):
        h = side & (Y > y0) & (Y < y0 + 0.12) & (Z > 0.855) & (Z < 0.88)
        put(h, plastic * 0.7)
        mult[side & (Y > y0) & (Y < y0 + 0.12) & (Z >= 0.88) & (Z < 0.89)] *= 1.15   # блик над ручкой
        mult[side & (Y > y0) & (Y < y0 + 0.12) & (Z > 0.845) & (Z <= 0.855)] *= 0.7
    # повторитель поворота на крыле
    rep = side & (Y > 1.42) & (Y < 1.49) & (Z > 0.70) & (Z < 0.73)
    put(rep, tiled(orange))
    # окна
    t_a = (Z - WINDSHIELD[0][1]) / (WINDSHIELD[1][1] - WINDSHIELD[0][1])
    ya = WINDSHIELD[0][0] + t_a * (WINDSHIELD[1][0] - WINDSHIELD[0][0])
    t_h = (HATCH[0][1] - Z) / (HATCH[0][1] - HATCH[1][1])
    yh = HATCH[0][0] + t_h * (HATCH[1][0] - HATCH[0][0])
    win = side & (Z > belt + 0.02) & (Z < top - 0.05) & (Y < ya - 0.07) & (Y > yh + 0.06)
    bpil = win & (Y > -0.31) & (Y < -0.23)
    cpil = win & (Y > -1.21) & (Y < -1.10)
    win = win & ~bpil & ~cpil
    gl = tiled(glass) * (0.85 + 0.35 * smooth(0.95, 1.35, Z))[..., None]
    put(win, gl)
    put(bpil, plastic * 0.6)
    rub = outline(win) & side & ~bpil
    put(rub, np.full((A, A, 3), 0.05, np.float32))

    # ---------- верх (капот, лобовое, крыша, заднее стекло)
    topm = (rows >= TOP_R0 - 3) & (rows < 280)
    S = cols / (A - 1) * S_TOTAL
    Yt = y_of(S)
    X = np.abs(rows - TOP_R0) / TOP_K
    hwt = np.where((Yt < GLASS_Y[0]) & (Yt > GLASS_Y[1]), fa(HWT, Yt), fa(HW, Yt) - 0.10)
    mult[topm] *= (1.06 - 0.18 * smooth(0.45, 0.75, X))[topm][:, None]
    k = 0.35
    dtop = dirt[np.clip((rows - TOP_R0) * 4 + 200, 0, 1023).astype(int), dcol]
    mult[topm] *= (1 - k + k * dtop)[topm]
    ws = topm & (S > s_of(0.72) + 0.03) & (S < s_of(-0.08) - 0.04) & (X < hwt - 0.08)
    rw = topm & (S > s_of(-1.20) + 0.04) & (S < s_of(-1.80) - 0.03) & (X < hwt - 0.08)
    for g in (ws, rw):
        put(g, tiled(glass) * (0.9 + 0.25 * (1 - X / 0.7))[..., None])
        put(outline(g) & topm, np.full((A, A, 3), 0.05, np.float32))
    # дворники: две тёмные палки у низа лобового
    s0 = s_of(0.72) + 0.06
    for x0 in (0.08, 0.50):
        wip = topm & (np.abs(S - s0 - (X - x0) * 0.25) < 0.8 / 119) & (X > x0) & (X < x0 + 0.38)
        put(wip, np.full((A, A, 3), 0.04, np.float32))
    for yy in (1.97, 0.745, -1.17):      # щели капота и двери багажника
        line = topm & (np.abs(S - s_of(yy)) < 0.6 / 119) & (X < hwt + 0.05)
        mult[line] *= 0.5

    # ---------- перед и зад
    fr = (rows >= FR_R0 - 4) & (rows < 410)
    Zf = FR_Z0 - (rows - FR_R0) / FR_K
    front = fr & (cols < 256)
    rear = fr & (cols >= 256)
    Xf = np.where(cols < 256, (128 - cols) / FR_K, (cols - 384) / FR_K)
    ax = np.abs(Xf)
    mult[fr] *= (0.82 + 0.16 * smooth(0.45, 0.75, Zf))[fr][:, None]
    dd = dirt[np.clip(1023 - (Zf - 0.40) / 0.45 * 420, 0, 1023).astype(int), (cols * 3).astype(int) % 1024]
    k = (0.7 * (1 - smooth(0.6, 0.85, Zf)))[..., None]
    mult[fr] *= (1 - k + k * dd)[fr]
    # фары, поворотники, решётка
    head = front & (ax > 0.36) & (ax < 0.655) & (Zf > 0.52) & (Zf < 0.675)
    put(head, tiled(clear) * 1.05)
    turn = front & (ax >= 0.665) & (ax < 0.755) & (Zf > 0.52) & (Zf < 0.675)
    put(turn, tiled(orange))
    grille = front & (ax < 0.34) & (Zf > 0.55) & (Zf < 0.665)
    slats = 0.45 + 0.55 * (np.abs(((Zf - 0.55) / 0.023) % 1 - 0.5) < 0.18)
    put(grille, plastic * slats[..., None])
    badge = front & (ax < 0.035) & (Zf > 0.588) & (Zf < 0.627)
    put(badge, np.full((A, A, 3), 0.62, np.float32))
    put(outline(head | turn | grille) & front, np.full((A, A, 3), 0.06, np.float32))
    # фонари: снаружи оранжевый, потом красный, внутри — верх красный, низ белый (задний ход)
    rz = rear & (Zf > 0.53) & (Zf < 0.72)
    put(rz & (ax > 0.68) & (ax < 0.77), tiled(orange))
    put(rz & (ax > 0.48) & (ax <= 0.68), tiled(red))
    put(rz & (ax > 0.40) & (ax <= 0.48) & (Zf >= 0.63), tiled(red))
    put(rz & (ax > 0.40) & (ax <= 0.48) & (Zf < 0.63), tiled(clear))
    put(outline(rz & (ax > 0.40) & (ax < 0.77)) & rear, np.full((A, A, 3), 0.06, np.float32))
    plate = rear & (ax < 0.26) & (Zf > 0.56) & (Zf < 0.67)
    put(plate, np.full((A, A, 3), 0.72, np.float32) * (0.9 + 0.1 * dd))
    put(outline(plate, 2) & rear, np.full((A, A, 3), 0.08, np.float32))
    lada = rear & (Xf > -0.62) & (Xf < -0.47) & (Zf > 0.765) & (Zf < 0.785)
    put(lada, np.full((A, A, 3), 0.55, np.float32))
    for i in range(4):                                  # «LADA» — четыре тёмные буквы-штриха
        xl = -0.61 + i * 0.037
        put(lada & (Xf > xl) & (Xf < xl + 0.02) & (Zf > 0.769) & (Zf < 0.781), np.full((A, A, 3), 0.15, np.float32))
    hatch = rear & (np.abs(Zf - 0.735) < 0.5 / FR_K) & (ax < 0.74)
    mult[hatch] *= 0.5

    # ---------- низ и арки изнутри
    under = rows >= 415
    put(under, np.full((A, A, 3), 0.05, np.float32))
    return mult, over, om


def paint_tex(color, layers):
    mult, over, om = layers
    p = pt.resize(src("paint_" + color), 256, 256)
    p = np.tile(p, (2, 2, 1))
    out = np.where(om[..., None], over, p * mult)
    out = ps2_style.soften(out, 1.3)
    out = ps2_style.quantize(out)
    return tex_lib.save("vaz2109_body_" + color, np.clip(out, 0, 1))


P = 256      # атлас деталей


def parts_tex():
    rows, cols = np.mgrid[0:P, 0:P].astype(np.float32)
    out = np.zeros((P, P, 3), np.float32)
    tire = src("tire")
    # протектор: полосы тянутся по окружности
    tr = pt.resize(np.rot90(tire).copy(), P, 48) * 0.8
    out[0:48] = tr
    # лицо колеса: боковина шины + штампованный диск
    steel = pt.resize(src("wheel_steel"), 128, 128)
    side = pt.resize(tire, 128, 128) * 0.45
    cy, cx, R = 112.0, 64.0, 63.0
    r = np.hypot(rows - cy, cols - cx) / R
    ang = np.arctan2(rows - cy, cols - cx)
    reg = (rows >= 48) & (rows < 176) & (cols < 128)
    sub = (slice(48, 176), slice(0, 128))
    face = np.where((r > 0.66)[..., None], 0, 0).astype(np.float32) + 0
    disk = np.zeros((P, P, 3), np.float32)
    disk[sub] = steel
    tside = np.zeros((P, P, 3), np.float32)
    tside[sub] = side
    face = np.where((r > 0.66)[..., None], tside * (0.85 + 0.3 * np.exp(-((r - 0.84) / 0.05) ** 2))[..., None],
                    disk * 0.62)
    face *= np.where(((r > 0.60) & (r < 0.66))[..., None], 1.15, 1.0)          # обод
    face *= np.where((np.abs(r - 0.46) < 0.02)[..., None], 0.55, 1.0)         # ступенька штамповки
    face *= np.where((np.abs(r - 0.49) < 0.02)[..., None], 1.12, 1.0)
    for i in range(6):                                                          # вентиляционные отверстия
        a = i * math.pi / 3
        hx, hy = cx + math.cos(a) * 0.34 * R, cy + math.sin(a) * 0.34 * R
        hole = np.hypot(rows - hy, cols - hx) < 0.075 * R
        face[hole] = 0.04
    face *= np.where((r < 0.15)[..., None], 1.15, 1.0)                          # колпачок
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        nut = np.hypot(rows - (cy + math.sin(a) * 0.10 * R), cols - (cx + math.cos(a) * 0.10 * R)) < 0.035 * R
        face[nut] *= 0.5
    face *= (1.05 - 0.15 * np.clip((rows - cy + cols - cx) / (2 * R), -1, 1))[..., None]   # свет сверху-слева
    face[r > 1.0] = 0.05
    out[reg] = face[reg]
    # чёрный пластик (бамперы, зеркала, брызговики)
    plastic = pt.resize(src("plastic_matte"), 128, 128)
    out[48:176, 128:256] = plastic * (0.95 + 0.15 * np.linspace(1, -1, 128)[:, None, None])
    # лицо переднего бампера: номер и прорези
    bx = (64 - cols) / 74.0
    bz = 0.52 - (rows - 176) / 63.0 * 0.28
    breg = (rows >= 176) & (rows < 240) & (cols < 128)
    bump = np.zeros((P, P, 3), np.float32)
    bump[176:240, 0:128] = plastic[0:64] * 0.9
    bump *= (0.8 + 0.3 * smooth(0.24, 0.45, bz))[..., None]
    plate = (np.abs(bx) < 0.26) & (bz > 0.38) & (bz < 0.49)
    bump[plate] = 0.74
    bump[outline(plate & breg, 1)] = 0.08
    slot = (np.abs(bx) > 0.30) & (np.abs(bx) < 0.62) & (bz > 0.285) & (bz < 0.32)
    bump[slot] = 0.03
    out[breg] = bump[breg]
    out[176:240, 128:192] = 0.05                                   # низ, изнанка
    out[176:240, 192:256] = np.array((0.22, 0.18, 0.15), np.float32)   # глушитель — ржавое железо
    out[240:256] = 0.05
    out = ps2_style.quantize(ps2_style.soften(out, 1.2))
    return tex_lib.save("vaz2109_parts", np.clip(out, 0, 1))


def puv(c, r):
    return (c / P, 1 - r / P)


# ------------------------------------------------------------------ геометрия
def new_obj(name, coll, parent):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    oldm = bpy.data.meshes.get(name)
    if oldm:
        bpy.data.meshes.remove(oldm)
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = parent
    return ob, me


def finish(ob, me, bm, mat, smooth_deg=None):
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    if smooth_deg:
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    return ob


def build_body(coll, root, mat):
    ob, me = new_obj("Vaz2109_Body", coll, root)
    bm = bmesh.new()
    rings = []
    for y in STATIONS:
        sec = section(y)
        right = [bm.verts.new((x, y, z)) for x, z in sec]
        left = [bm.verts.new((-x, y, z)) for x, z in sec[1:-1]]
        rings.append([right[0]] + right[1:-1] + [right[-1]] + left[::-1])
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UV")
    for fc in bm.faces:
        nx, ny, nz = fc.normal
        ax = max(abs(nx), abs(ny), abs(nz))
        if ax == abs(nx):
            kind = "side"
        elif ax == abs(ny):
            kind = "front" if ny > 0 else "rear"
        else:
            kind = "top" if nz > 0 else "under"
        if kind == "side" and nz < -0.5:
            kind = "under"
        for lp in fc.loops:
            x, y, z = lp.vert.co
            lp[uv].uv = uv_body(kind, x, y, z)
    return finish(ob, me, bm, mat, 40)


def build_bumper(coll, root, mat, rear):
    name = "Vaz2109_BumperRear" if rear else "Vaz2109_BumperFront"
    ob, me = new_obj(name, coll, root)
    sy = -1 if rear else 1
    plan = [(-0.86, 1.62), (-0.86, 1.90), (-0.74, 2.07), (0.74, 2.07), (0.86, 1.90), (0.86, 1.62)]
    plan = [(x, sy * y) for x, y in plan]
    # нормали плана (наружу)
    nrm = []
    for i, (x, y) in enumerate(plan):
        p0 = plan[max(i - 1, 0)]
        p1 = plan[min(i + 1, len(plan) - 1)]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        l = math.hypot(tx, ty)
        nx, ny = ty / l, -tx / l
        if nx * x + ny * (y - sy * 1.0) < 0:
            nx, ny = -nx, -ny
        nrm.append((nx, ny))
    levels = [(0.24, 0.0), (0.38, 0.025), (0.52, 0.0), (0.52, -0.07)]    # (z, вынос наружу)
    bm = bmesh.new()
    grid = [[bm.verts.new((x + nx * o, y + ny * o, z)) for z, o in levels] for (x, y), (nx, ny) in zip(plan, nrm)]
    uv = bm.loops.layers.uv.new("UV")
    plen = [0.0]
    for a, b in zip(plan, plan[1:]):
        plen.append(plen[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for i in range(len(plan) - 1):
        for j in range(len(levels) - 1):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            fc = bm.faces.new(q)
            for lp in fc.loops:
                ii = i if lp.vert in (grid[i][j], grid[i][j + 1]) else i + 1
                jj = j if lp.vert in (grid[i][j], grid[i + 1][j]) else j + 1
                x, y, z = lp.vert.co
                if i == 2 and not rear and jj <= 2 and j < 2:
                    lp[uv].uv = puv(64 - x * 74, 176 + (0.52 - z) / 0.28 * 63)
                else:
                    lp[uv].uv = puv(128 + (plen[ii] / plen[-1]) * 127, 48 + (jj / 3) * 127)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # нормали — наружу от центра машины
    for fc in bm.faces:
        c = fc.calc_center_median()
        if fc.normal.x * c.x + fc.normal.y * (c.y - sy * 1.0) + fc.normal.z * (c.z - 0.2) < 0:
            fc.normal_flip()
    return finish(ob, me, bm, mat, 50)


def build_wheel(coll, root, mat, name, x, y):
    ob, me = new_obj(name, coll, root)
    ob.location = (x, y, WHEEL_R)
    side = 1 if x > 0 else -1
    N = 12
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UV")
    outer, inner = [], []
    for i in range(N):
        a = 2 * math.pi * i / N
        cy, cz = math.cos(a) * WHEEL_R, math.sin(a) * WHEEL_R
        outer.append(bm.verts.new((side * WHEEL_W / 2, cy, cz)))
        inner.append(bm.verts.new((-side * WHEEL_W / 2, cy, cz)))
    for i in range(N):
        j = (i + 1) % N
        fc = bm.faces.new((outer[i], outer[j], inner[j], inner[i]))
        for lp in fc.loops:
            k = i if lp.vert in (outer[i], inner[i]) else i + 1
            r = 0 if lp.vert in (outer[i], outer[j]) else 47
            lp[uv].uv = puv(k / N * (P - 1), r)
    fc = bm.faces.new(outer)
    for lp in fc.loops:
        _, cy, cz = lp.vert.co
        lp[uv].uv = puv(64 + cy / WHEEL_R * 63 * side, 112 - cz / WHEEL_R * 63)
    fc = bm.faces.new(inner)                      # изнанка колеса — тёмная, диск рисуем только снаружи
    for lp in fc.loops:
        _, cy, cz = lp.vert.co
        lp[uv].uv = puv(160 + cy / WHEEL_R * 28, 208 - cz / WHEEL_R * 28)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(ob, me, bm, mat, 35)


def box_part(coll, root, mat, name, center, size, taper=1.0, uvreg=(128, 48, 256, 176)):
    """Ящик (низ шире верха на taper) с проекцией по большей стороне в область атласа деталей."""
    ob, me = new_obj(name, coll, root)
    ob.location = center
    sx, sy, sz = (s / 2 for s in size)
    bm = bmesh.new()
    v = []
    for z in (-sz, sz):
        k = 1.0 if z < 0 else taper
        for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            v.append(bm.verts.new((x * k, y * k, z)))
    for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("UV")
    c0, r0, c1, r1 = uvreg
    m = max(size)
    for fc in bm.faces:
        n = fc.normal
        for lp in fc.loops:
            x, y, z = lp.vert.co
            a, b = (y, z) if abs(n.x) > 0.5 else ((x, z) if abs(n.y) > 0.5 else (x, y))
            lp[uv].uv = puv(c0 + (a / m + 0.5) * (c1 - c0), r0 + (0.5 - b / m) * (r1 - r0))
    return finish(ob, me, bm, mat)


def build_exhaust(coll, root, mat):
    ob, me = new_obj("Vaz2109_Exhaust_nocol", coll, root)
    ob.location = (-0.45, -2.02, 0.22)
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=False, segments=8, radius1=0.026, radius2=0.026, depth=0.24)
    bmesh.ops.rotate(bm, verts=res["verts"], cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.pi / 2, 3, "X"))
    uv = bm.loops.layers.uv.new("UV")
    for fc in bm.faces:
        for lp in fc.loops:
            lp[uv].uv = puv(200 + (lp.vert.co.y + 0.12) * 200, 190 + (lp.vert.co.z + 0.03) * 400)
    return finish(ob, me, bm, mat, 60)


def material(name, image):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    t = nt.nodes.get("Tex") or nt.nodes.new("ShaderNodeTexImage")
    t.name = "Tex"
    t.image = bpy.data.images[image]
    t.interpolation = "Linear"
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def build(paint="lightgray", export=True):
    sc = bpy.data.scenes.get("Vaz2109") or bpy.data.scenes.new("Vaz2109")
    bpy.context.window.scene = sc
    coll = sc.collection
    for o in list(coll.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)

    layers = body_layers()
    for c in PAINTS:
        paint_tex(c, layers)
    parts_tex()
    mbody = material("Vaz2109Paint", "vaz2109_body_" + paint)
    mparts = material("Vaz2109Parts", "vaz2109_parts")

    root = bpy.data.objects.new("Vaz2109", None)
    coll.objects.link(root)
    build_body(coll, root, mbody)
    build_bumper(coll, root, mparts, False)
    build_bumper(coll, root, mparts, True)
    for nm, x, y in (("FL", -TRACK, WHEELS_Y[0]), ("FR", TRACK, WHEELS_Y[0]),
                     ("RL", -TRACK, WHEELS_Y[1]), ("RR", TRACK, WHEELS_Y[1])):
        build_wheel(coll, root, mparts, "Vaz2109_Wheel_%s_nocol" % nm, x, y)
    for nm, s in (("L", -1), ("R", 1)):
        box_part(coll, root, mparts, "Vaz2109_Mirror_%s_nocol" % nm, (s * 0.85, 0.60, 0.98), (0.07, 0.13, 0.09), 0.85)
        box_part(coll, root, mparts, "Vaz2109_Mudflap_%s_nocol" % nm, (s * 0.69, -1.66, 0.25), (0.20, 0.012, 0.28))
    build_exhaust(coll, root, mparts)

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.all_objects if o.type == "MESH")
    info = {"tris": tris, "budget_ok": tris <= 3000, "objects": sorted(o.name for o in coll.all_objects)}
    if tris > 3000:
        print("!!! PS2 BUDGET: девятка %d треугольников, план ≤ 3000" % tris)
    if export:
        os.makedirs(OUT, exist_ok=True)
        for o in coll.all_objects:            # view_layer.objects после remove() может отдавать None
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "vaz2109.gltf"), use_selection=True,
                                  use_active_scene=True, export_format="GLTF_SEPARATE", export_apply=True,
                                  export_yup=True, export_keep_originals=True)
        info["out"] = os.path.join(OUT, "vaz2109.gltf")
    return info


if __name__ == "__main__":
    RESULT = build()
