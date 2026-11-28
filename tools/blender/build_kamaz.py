# -*- coding: utf-8 -*-
# КамАЗ с контейнером (задача YUR-51): голубая кабина, серый 20-футовый контейнер на раме 6×4,
# правая задняя дверь контейнера открыта, к заду приставлен деревянный поддон-трап, внутри бутылка воды.
# Заметка автора: контейнер ровный, НЕ перекошенный, как на первом референсе.
#
# Референсы и исходные текстуры (из задачи) — docs/references/kamaz/:
#   ref_1.png (схема), ref_2.png / ref_3.png (фото с улицы);
#   textures/: cab_blue_paint, container_corrugated, white_peeling, grey_planks, tire_tread,
#              chassis_rust, curtain_fabric, container_interior, headlight_glass (по 1024 px).
# В игру уходят атласы ≤ 512 (правило PS2-инструкции), всё лишнее нарисовано в текстуре:
#   kamaz_cab.png 512        — кабина: краска, решётка с «КАМАЗ», фары, лобовое и боковые стёкла со шторками;
#   kamaz_container.png 512  — контейнер снаружи: гофра, рёйки, угловые фитинги, вентиляция, двери;
#   kamaz_container_in.png 256 — контейнер внутри: обшивка стен и пол;
#   kamaz_parts.png 512      — шины, диски, рама, бамперы, баки, брызговики, доски поддона, бутылка.
#
# Что получается (assets/models/props/kamaz.gltf, отдельные объекты, разложены по папкам под корнем Kamaz):
#   Cab/        Kamaz_Cab, Kamaz_Mirror_L/R_nocol, Kamaz_AirIntake_nocol
#   Chassis/    Kamaz_Frame, Kamaz_Subframe, Kamaz_BumperFront, Kamaz_BumperRear, Kamaz_FuelTank,
#               Kamaz_BatteryBox, Kamaz_Mudguard_L/R, Kamaz_Mudflap_L/R_nocol
#   Wheels/     Kamaz_Wheel_FL/FR, Kamaz_Wheel_RL1/RL2/RR1/RR2 (задние — сдвоенные; точка опоры — центр колеса)
#   Container/  Kamaz_Container_Wall_L/R, _Front, _Roof, _Floor, _Door_L (закрыта), _Door_R (открыта; точка
#               опоры — петля, игра может её поворачивать), Kamaz_Bottle_nocol
#   Ramp/       Kamaz_PalletRamp
#
# Размеры как у настоящего КамАЗ-53212 с 20-футовым контейнером: длина ≈ 8,1 м, кабина 2,5 м шириной,
# верх контейнера 3,8 м, колесо Ø 1,08 м, база 3,45 + 1,32 м.
#
# Запуск — только через Blender MCP (живой Blender), строит в своей сцене «Kamaz»:
#   exec(open(r"<корень>/tools/blender/build_kamaz.py", encoding="utf-8").read(),
#        {"__file__": r"<корень>/tools/blender/build_kamaz.py", "__name__": "__main__"})
# Blender: Z вверх, перёд машины — +Y (в Godot это −Z), начало координат — на земле посередине машины.
import bpy, bmesh, os, sys, math
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for _m in ("tex_lib", "ps2_style", "ps2_budget", "photo_tex"):   # в живом Blender модули могли прийти из другой копии репо
    sys.modules.pop(_m, None)
import tex_lib, ps2_style
import photo_tex as pt

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "docs", "references", "kamaz", "textures")
OUT = os.path.join(ROOT, "assets", "models", "props")
BUDGET = 4000          # план по треугольникам для всей машины (крупный предмет окружения)

# ------------------------------------------------------------------ размеры (м)
FRONT_AXLE = 2.75
REAR_AXLES = (-0.70, -2.02)
WHEEL_R = 0.54
FRONT_W, REAR_W = 0.38, 0.62          # ширина колеса: переднее одинарное, задние сдвоенные
FRONT_X, REAR_X = 1.03, 0.93          # центр колеса от оси машины
ARCH_R = 0.66                         # вырез арки в кабине

CAB_Y0, CAB_Y1 = 2.02, 3.78           # зад и перёд кабины
CAB_ZB = 0.98                         # низ кабины
CAB_HW, CAB_HWT = 1.24, 1.18          # полуширина кабины внизу и у крыши
CAB_TOP = [(2.02, 2.96), (3.42, 2.96), (3.56, 2.90), (3.64, 2.78), (3.78, 1.88)]
CAB_STATIONS = [2.02, 2.06, 2.12, 2.26, 2.40, 2.55, 2.75, 2.95, 3.10, 3.24, 3.38, 3.42, 3.50, 3.56, 3.64,
                3.71, 3.78]
WS_Z = (1.92, 2.74)                   # лобовое стекло по высоте

CY0, CY1 = -4.21, 1.85                # контейнер: зад и перёд (6,06 м)
CHW = 1.22                            # полуширина контейнера (2,44 м)
CZ0, CZ1 = 1.22, 3.81                 # низ и верх (2,59 м)
WALL = 0.04
FLOOR_T = 0.12
DOOR_OPEN_DEG = 105                   # насколько распахнута правая дверь


def f(tab, y):
    t = sorted(tab)
    return float(np.interp(y, [a for a, _ in t], [b for _, b in t]))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def outline(mask, px=1):
    m = mask.copy()
    for _ in range(px):
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        m = g
    return m & ~mask


# ------------------------------------------------------------------ исходники
def src(name):
    return pt.load(os.path.join(SRC, name + ".png"))


def tiled(t, h, w):
    th, tw = t.shape[:2]
    return np.tile(t, (h // th + 1, w // tw + 1, 1))[:h, :w]


def samp(img, xs, ys):
    """Выборка с повтором: xs, ys — доли размера картинки (любые, заворачиваются)."""
    h, w = img.shape[:2]
    return pt.sample(img, (np.asarray(xs) % 1.0) * (w - 1), (np.asarray(ys) % 1.0) * (h - 1))


def grid(c0, r0, c1, r1):
    rows, cols = np.mgrid[r0:r1, c0:c1].astype(np.float32)
    return rows, cols


def gray(v):
    return np.array((v, v, v), np.float32)


# --- буквы «КАМАЗ» на решётке (5×7, как tex_lib.FONT; М и З там нет)
GLYPHS = {
    'К': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'А': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'М': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'З': ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
}


def text_mask(s, z, text, s0, ztop, step, lw, lh):
    """Маска букв: s — горизонталь картинки (м), z — высота (м)."""
    m = np.zeros(s.shape, bool)
    for i, ch in enumerate(text):
        g = GLYPHS[ch]
        left = s0 + i * step
        c = np.floor((s - left) / (lw / 5)).astype(int)
        r = np.floor((ztop - z) / (lh / 7)).astype(int)
        ok = (c >= 0) & (c < 5) & (r >= 0) & (r < 7)
        for rr in range(7):
            for cc in range(5):
                if g[rr][cc] == "1":
                    m |= ok & (c == cc) & (r == rr)
    return m


def window_view(u, v, curtain):
    """Окно кабины изнутри: шторки по бокам и сверху, между ними тёмный салон; поверх — стекло.
    u — 0..1 поперёк стекла, v — 0..1 сверху вниз."""
    out = np.full(u.shape + (3,), 0.055, np.float32)
    out *= (0.8 + 0.4 * v)[..., None]
    gather = 0.25 + 0.04 * v + 0.015 * np.sin(v * 9.0)                    # шторки раздвинуты, висят почти прямо
    left = u < gather
    right = u > 1 - gather
    cl = samp(curtain, u / np.maximum(gather, 0.05) * 0.9, v * 0.9) * (0.95 - 0.35 * smooth(0.6, 1.0, u / gather))[..., None]
    cr = samp(curtain, (1 - u) / np.maximum(gather, 0.05) * 0.9 + 0.37, v * 0.9) * \
        (0.95 - 0.35 * smooth(0.6, 1.0, (1 - u) / gather))[..., None]
    out = np.where(left[..., None], cl, out)
    out = np.where(right[..., None], cr, out)
    val = v < 0.13                                                          # ламбрекен сверху
    cv = samp(curtain, u * 2.5, v * 0.5 + 0.2) * (0.9 - 0.3 * smooth(0.08, 0.13, v))[..., None]
    out = np.where(val[..., None], cv, out)
    out *= 0.74                                                             # стекло: пыль, полумрак
    out += 0.06 * np.exp(-((u + v * 0.6 - 0.75) / 0.09) ** 2)[..., None]   # косой отсвет на стекле
    return out


# ------------------------------------------------------------------ атлас кабины 512
A = 512
SIDE_K = 150.0      # бок: c = (3.80 − y)·150 + 2, r = (3.0 − z)·150 + 2   → cols 0..272, rows 0..365
FR_K = 94.0         # перёд: c = 392 − x·94, r = (2.98 − z)·94 + 2           → cols 274..510, rows 0..195
REAR_R0 = 200       # зад: c = 392 + x·94, r = 200 + (2.98 − z)·94           → rows 200..395
TOP_K, TOP_R0 = 60.0, 370   # крыша: c = 75 + x·60, r = 370 + (3.70 − y)·60  → cols 0..150, rows 370..471
UNDER = (220, 470)


def uv_cab(kind, x, y, z):
    if kind == "side":
        c, r = (3.80 - y) * SIDE_K + 2, (3.0 - z) * SIDE_K + 2
    elif kind == "front":
        c, r = 392 - x * FR_K, (2.98 - z) * FR_K + 2
    elif kind == "rear":
        c, r = 392 + x * FR_K, REAR_R0 + (2.98 - z) * FR_K
    elif kind == "top":
        c, r = 75 + x * TOP_K, TOP_R0 + (3.70 - y) * TOP_K
    else:
        c, r = UNDER
    return (c / A, 1 - r / A)


def cab_tex():
    out = np.full((A, A, 3), 0.05, np.float32)
    paint = tiled(pt.resize(src("cab_blue_paint"), 256, 256), A, A)
    white = tiled(pt.resize(src("white_peeling"), 256, 256), A, A)
    curtain = pt.resize(src("curtain_fabric"), 192, 192)
    glass = src("headlight_glass")
    rust = tiled(pt.resize(src("chassis_rust"), 256, 256), A, A)

    # ---------- бок
    rows, cols = grid(0, 0, 274, 368)
    sl = (slice(0, 368), slice(0, 274))
    Y = 3.80 - (cols - 2) / SIDE_K
    Z = 3.0 - (rows - 2) / SIDE_K
    col = paint[sl] * (0.74 + 0.30 * smooth(1.0, 2.7, Z))[..., None]
    col *= (1 - 0.10 * np.exp(-((Z - 2.80) / 0.05) ** 2))[..., None]               # тень под закруглением крыши
    # дверь: швы, ручка, окно со шторками
    door = (Y > 2.62) & (Y < 3.46) & (Z > 1.12) & (Z < 2.80)
    col[outline(door)] *= 0.35
    col[outline(door, 2) & ~outline(door)] *= 1.10
    win = (Y > 2.72) & (Y < 3.38) & (Z > 1.98) & (Z < 2.66)
    u = (3.38 - Y) / 0.66
    v = (2.66 - Z) / 0.68
    wv = window_view(u, v, curtain)
    col = np.where(win[..., None], wv, col)
    col[outline(win, 2)] = 0.05                                                       # резиновый уплотнитель
    handle = (Y > 2.66) & (Y < 2.78) & (Z > 1.84) & (Z < 1.89)
    col[handle] = 0.10
    col[(Y > 2.66) & (Y < 2.78) & (Z >= 1.89) & (Z < 1.90)] *= 1.2
    # решётка-жалюзи за дверью
    louv = (Y > 2.12) & (Y < 2.50) & (Z > 1.55) & (Z < 2.55)
    slat = (((Z - 1.55) / 0.06) % 1.0) < 0.35
    col[louv & slat] *= 0.40
    col[louv & ~slat] *= 1.06
    col[outline(louv)] *= 0.5
    # повторитель поворота
    col[(Y > 3.58) & (Y < 3.68) & (Z > 1.62) & (Z < 1.68)] = np.array((0.75, 0.38, 0.08), np.float32)
    # арка: чёрное крыло-кромка и ржавчина вокруг
    d = np.hypot(Y - FRONT_AXLE, Z - WHEEL_R)
    col[(d < ARCH_R + 0.10)] = 0.06 + 0.04 * rust[sl][(d < ARCH_R + 0.10)]
    rr = np.exp(-np.maximum(d - ARCH_R - 0.10, 0) / 0.06) * (d > ARCH_R + 0.10)
    col = col * (1 - rr[..., None] * 0.5) + rust[sl] * rr[..., None] * 0.5
    # низ кабины — грязь и ржавые потёки
    low = 1 - smooth(1.0, 1.45, Z)
    col = col * (1 - 0.45 * low[..., None]) + rust[sl] * 0.45 * low[..., None]
    out[sl] = col

    # ---------- перёд
    rows, cols = grid(274, 0, 512, 198)
    sl = (slice(0, 198), slice(274, 512))
    X = (392 - cols) / FR_K
    S = -X                                    # горизонталь картинки (вправо)
    Z = 2.98 - (rows - 2) / FR_K
    col = paint[sl] * (0.82 + 0.22 * smooth(1.6, 2.9, Z))[..., None]
    grille = (Z < 1.62) & (np.abs(X) < 1.22)
    wcol = white[sl] * 0.92
    col = np.where(grille[..., None], wcol, col)
    col[outline(grille)] *= 0.45
    slats = grille & (np.abs(X) < 0.70) & (Z > 1.10) & (Z < 1.46)
    gap = (((Z - 1.10) / 0.052) % 1.0) < 0.42
    col[slats & gap] = 0.06
    col[slats & ~gap] *= 0.9
    col[outline(slats)] *= 0.4
    band = grille & (Z > 1.475) & (Z < 1.615) & (np.abs(X) < 0.80)      # чистая полоса под буквами
    col[band] = col[band] * 0.35 + 0.55
    letters = text_mask(S, Z, "КАМАЗ", -0.63, 1.600, 0.28, 0.14, 0.115)
    col[letters] = np.array((0.06, 0.07, 0.09), np.float32)
    for sx in (-1, 1):                         # круглые фары в хромированных ободах
        cx, cz, R = sx * 0.97, 1.30, 0.125
        dd = np.hypot(X - cx, Z - cz)
        lamp = dd < R
        g = pt.sample(glass, (512 + (X - cx) / R * 420).clip(0, 1022), (512 - (Z - cz) / R * 420).clip(0, 1022))
        col = np.where(lamp[..., None], g * (1.0 - 0.3 * (dd / R))[..., None], col)
        rim = (dd >= R) & (dd < R + 0.025)
        col[rim] = 0.55
        col[(dd >= R + 0.025) & (dd < R + 0.04)] = 0.08
        turn = (np.abs(X - cx) < 0.07) & (Z > 1.48) & (Z < 1.56)
        col[turn] = np.array((0.78, 0.42, 0.10), np.float32)
        col[outline(turn)] = 0.08
    # лобовое: две половины, стойка посередине
    for s0, s1 in ((-1.10, -0.04), (0.04, 1.10)):
        pane = (S > s0) & (S < s1) & (Z > WS_Z[0]) & (Z < WS_Z[1])
        u = (S - s0) / (s1 - s0)
        v = (WS_Z[1] - Z) / (WS_Z[1] - WS_Z[0])
        col = np.where(pane[..., None], window_view(u, v, curtain), col)
        col[outline(pane, 2)] = 0.05
        wip = pane & (np.abs((Z - WS_Z[0] - 0.04) - (S - s0 - 0.08) * 0.35) < 0.012) & (S > s0 + 0.08) & \
            (S < s0 + 0.78)                     # дворник
        col[wip] = 0.03
    for mx in (-0.35, 0.0, 0.35):              # три фонаря на крыше
        m = (np.abs(X - mx) < 0.05) & (Z > 2.84) & (Z < 2.90)
        col[m] = np.array((0.82, 0.50, 0.15), np.float32)
        col[outline(m)] = 0.1
    low = 1 - smooth(0.98, 1.25, Z)
    col = col * (1 - 0.5 * low[..., None]) + rust[sl] * 0.4 * low[..., None]
    out[sl] = col

    # ---------- зад кабины
    rows, cols = grid(274, REAR_R0, 512, REAR_R0 + 198)
    sl = (slice(REAR_R0, REAR_R0 + 198), slice(274, 512))
    X = (cols - 392) / FR_K
    Z = 2.98 - (rows - REAR_R0) / FR_K
    col = paint[sl] * (0.62 + 0.18 * smooth(1.2, 2.9, Z))[..., None]
    rw = (np.abs(X) < 0.34) & (Z > 2.25) & (Z < 2.55)
    col[rw] = 0.04
    col[outline(rw, 2)] = 0.07
    low = 1 - smooth(0.98, 1.6, Z)
    col = col * (1 - 0.5 * low[..., None]) + rust[sl] * 0.4 * low[..., None]
    out[sl] = col

    # ---------- крыша
    rows, cols = grid(0, TOP_R0, 152, TOP_R0 + 108)
    sl = (slice(TOP_R0, TOP_R0 + 108), slice(0, 152))
    X = (cols - 75) / TOP_K
    col = paint[sl] * (1.02 - 0.15 * smooth(0.9, 1.2, np.abs(X)))[..., None]
    col = col * 0.85 + rust[sl] * 0.12
    out[sl] = col

    out[400:512, 160:274] = 0.05             # низ кабины
    out = ps2_style.quantize(ps2_style.soften(out, 1.2))
    return tex_lib.save("kamaz_cab", np.clip(out, 0, 1))


# ------------------------------------------------------------------ атлас контейнера 512 (снаружи)
CK = 84.0
DOOR_C0, DOOR_IN_C0, FRAME_C0 = 208, 314, 420
FRONT_R0, ROOF_R0 = 220, 440


def uv_cont(kind, a, z):
    """kind: side (a = y), front (a = x), door / door_in (a — поперёк двери 0..1.22), frame, roof (a = y, z = x)."""
    if kind == "side":
        c, r = (CY1 - a) * CK, (CZ1 - z) * CK
    elif kind == "front":
        c, r = 102.5 - a * CK, FRONT_R0 + (CZ1 - z) * CK
    elif kind == "door":
        c, r = DOOR_C0 + a * CK, FRONT_R0 + (CZ1 - z) * CK
    elif kind == "door_in":
        c, r = DOOR_IN_C0 + a * CK, FRONT_R0 + (CZ1 - z) * CK
    elif kind == "roof":
        c, r = (CY1 - a) * CK, ROOF_R0 + (z + CHW) * 29.5
    else:
        c, r = FRAME_C0 + 40 + a * 10, FRONT_R0 + 100 + z * 10
    return (np.clip(c, 0.5, A - 0.5) / A, 1 - np.clip(r, 0.5, A - 0.5) / A)


def container_tex():
    out = np.full((A, A, 3), 0.1, np.float32)
    corr = pt.resize(src("container_corrugated"), 210, 218)
    white = pt.resize(src("white_peeling"), 256, 256)
    inner = src("container_interior")
    rust = tiled(pt.resize(src("chassis_rust"), 256, 256), A, A)
    rng = np.random.default_rng(51)
    rust_col = np.array((0.42, 0.24, 0.13), np.float32)

    def walls(col, along, Z, length, ends=True):
        """Общие детали стенки: верхняя и нижняя балки, угловые стойки и фитинги, потёки."""
        col[Z > CZ1 - 0.10] *= 0.62
        col[(Z > CZ1 - 0.11) & (Z <= CZ1 - 0.10)] *= 0.5
        bot = Z < CZ0 + 0.16
        col[bot] = col[bot] * 0.55
        if ends:
            post = (along < 0.12) | (along > length - 0.12)
            col[post] *= 0.68
            for zc in (CZ1 - 0.09, CZ0 + 0.09):
                for ac in (0.09, length - 0.09):
                    fit = (np.abs(along - ac) < 0.085) & (np.abs(Z - zc) < 0.07)
                    col[fit] = col[fit] * 0.35 + rust_col * 0.35
                    col[outline(fit)] = 0.05
        return col

    # ---------- бок (обе стенки на одной развёртке)
    rows, cols = grid(0, 0, A, 219)
    sl = (slice(0, 219), slice(0, A))
    Y = CY1 - cols / CK
    Z = CZ1 - rows / CK
    along = CY1 - Y
    col = tiled(corr, 219, A).copy()
    col = walls(col, along, Z, CY1 - CY0)
    # вентиляционные решётки и люк у переднего края (как на фото и схеме)
    for a0 in (0.85, 1.35):
        vent = (along > a0) & (along < a0 + 0.32) & (Z > 3.42) & (Z < 3.64)
        sl_ = vent & ((((Z - 3.42) / 0.045) % 1.0) < 0.45)
        col[vent] = 0.55
        col[sl_] = 0.08
        col[outline(vent)] = 0.06
    hatch = (along > 0.22) & (along < 0.58) & (Z > 3.28) & (Z < 3.62)
    col[hatch] = 0.04
    col[outline(hatch, 2)] = 0.35
    # табличка у заднего края
    plate = (along > CY1 - CY0 - 0.55) & (along < CY1 - CY0 - 0.30) & (Z > 1.55) & (Z < 1.70)
    col[plate] = 0.62
    col[outline(plate)] = 0.1
    drip = ps2_style.drips(219, A, rng, density=1.2, length=0.55, strength=1.0)
    col = col * (1 - drip[..., None] * 0.45) + rust_col * drip[..., None] * 0.30
    low = 1 - smooth(CZ0 + 0.1, CZ0 + 0.7, Z)
    col = col * (1 - 0.3 * low[..., None]) + rust[sl] * 0.25 * low[..., None]
    out[sl] = col

    # ---------- перёд контейнера (смотрит на кабину)
    rows, cols = grid(0, FRONT_R0, 206, FRONT_R0 + 219)
    sl = (slice(FRONT_R0, FRONT_R0 + 219), slice(0, 206))
    X = (102.5 - cols) / CK
    Z = CZ1 - (rows - FRONT_R0) / CK
    col = tiled(corr, 219, 206).copy()
    col = walls(col, X + CHW, Z, 2 * CHW)
    for xc in (-0.7, 0.0, 0.7):
        vent = (np.abs(X - xc) < 0.22) & (Z > 3.40) & (Z < 3.64)
        col[vent] = 0.55
        col[vent & ((((Z - 3.40) / 0.045) % 1.0) < 0.45)] = 0.08
        col[outline(vent)] = 0.06
    drip = ps2_style.drips(219, 206, rng, density=1.0, length=0.5)
    col = col * (1 - drip[..., None] * 0.4) + rust_col * drip[..., None] * 0.25
    out[sl] = col

    # ---------- двери: снаружи белые облупленные, запорные штанги, рёбра
    H = 219
    rows, cols = grid(DOOR_C0, FRONT_R0, DOOR_C0 + 104, FRONT_R0 + H)
    sl = (slice(FRONT_R0, FRONT_R0 + H), slice(DOOR_C0, DOOR_C0 + 104))
    U = (cols - DOOR_C0) / CK
    Z = CZ1 - (rows - FRONT_R0) / CK
    col = tiled(white, H, 104).copy() * 0.9
    for zr in np.arange(CZ0 + 0.45, CZ1 - 0.2, 0.42):          # горизонтальные выштамповки
        col[np.abs(Z - zr) < 0.03] *= 0.82
        col[(Z - zr >= 0.03) & (Z - zr < 0.05)] *= 1.08
    for uc in (0.30, 0.92):                                       # запорные штанги и ручки
        bar = np.abs(U - uc) < 0.018
        col[bar] = 0.22
        col[np.abs(U - uc - 0.022) < 0.006] *= 0.5
        for zc in (CZ0 + 0.35, CZ1 - 0.35):
            col[(np.abs(U - uc) < 0.045) & (np.abs(Z - zc) < 0.05)] = 0.12
        hnd = (U > uc) & (U < uc + 0.22) & (np.abs(Z - 2.15) < 0.025)
        col[hnd] = 0.15
    col[(U < 0.04) | (U > 1.18) | (Z > CZ1 - 0.08) | (Z < CZ0 + 0.20)] *= 0.55
    sticker = (U > 0.45) & (U < 0.78) & (Z > 2.25) & (Z < 2.45)   # след сорванной наклейки (как на фото)
    col[sticker] = col[sticker] * 0.6 + np.array((0.35, 0.25, 0.18), np.float32) * 0.4
    drip = ps2_style.drips(H, 104, rng, density=1.5, length=0.6)
    col = col * (1 - drip[..., None] * 0.5) + rust_col * drip[..., None] * 0.35
    out[sl] = col
    # изнанка двери — ржавый тёмный металл
    sl = (slice(FRONT_R0, FRONT_R0 + H), slice(DOOR_IN_C0, DOOR_IN_C0 + 104))
    col = pt.resize(inner[0:600, 0:300], 104, H) * 0.75
    col = col * 0.7 + rust[sl] * 0.3
    out[sl] = col
    # торцы стенок, рама — тёмно-серый металл
    out[FRONT_R0:FRONT_R0 + H, FRAME_C0:A] = tiled(corr, H, A - FRAME_C0) * 0.45

    # ---------- крыша
    sl = (slice(ROOF_R0, A), slice(0, A))
    rows, cols = grid(0, ROOF_R0, A, A)
    rib = np.rot90(corr).copy()
    col = tiled(pt.resize(rib, 72, 72), A - ROOF_R0, A) * 0.85
    col = col * 0.8 + rust[sl] * 0.2
    out[sl] = col

    out = ps2_style.quantize(ps2_style.soften(out, 1.2))
    return tex_lib.save("kamaz_container", np.clip(out, 0, 1))


# ------------------------------------------------------------------ атлас контейнера изнутри 256
IA = 256


def uv_in(kind, a, b):
    """wall: a, b — доли 0..1 по стенке (по длине, по высоте снизу); floor: a — по ширине, b — по длине."""
    if kind == "wall":
        c, r = a * (IA - 1), 158 - b * 156
    else:
        c, r = a * (IA - 1), 162 + b * 92
    return (np.clip(c, 0.5, IA - 0.5) / IA, 1 - np.clip(r, 0.5, IA - 0.5) / IA)


def container_in_tex():
    inner = src("container_interior")
    out = np.zeros((IA, IA, 3), np.float32)
    wall = pt.resize(inner[0:620], IA, 160)
    rows = np.arange(160, dtype=np.float32)[:, None, None]
    out[0:160] = wall * (0.55 + 0.25 * (rows / 160))               # вниз светлее: свет из двери падает на пол
    floor = pt.resize(inner[700:1024], IA, 96)
    out[160:256] = floor * 0.85
    out = ps2_style.quantize(ps2_style.soften(out, 1.1))
    return tex_lib.save("kamaz_container_in", np.clip(out, 0, 1))


# ------------------------------------------------------------------ атлас деталей 512
P = 512
R_TREAD = (0, 0, P, 64)
R_DISC = (0, 64, 128, 192)
R_INNER = (128, 64, 192, 192)
R_BLACK = (192, 64, 320, 192)
R_RLIGHT = (320, 64, 512, 128)
R_MGLASS = (320, 128, 384, 192)
R_RUST = (0, 192, 256, 448)
R_PLANK = (256, 192, 512, 448)
R_BOTTLE = (0, 448, 64, 512)
R_DARK = (64, 448, 512, 512)


def parts_tex():
    out = np.zeros((P, P, 3), np.float32)
    tire = src("tire_tread")
    rust = src("chassis_rust")
    # протектор: грунтозацепы тянутся по окружности
    tr = pt.resize(np.rot90(tire).copy(), 128, 64) * 0.55
    out[0:64] = tiled(tr, 64, P)
    # лицо колеса: боковина шины + тёмный стальной диск с отверстиями и гайками
    rows, cols = grid(0, 64, 128, 192)
    cy, cx, R = 128.0, 64.0, 63.0
    r = np.hypot(rows - cy, cols - cx) / R
    side = pt.resize(tire, 128, 128) * 0.30
    disc = ps2_style.desat(pt.resize(rust, 128, 128), 0.25) * 0.55
    face = np.where((r > 0.64)[..., None], side * (0.85 + 0.3 * np.exp(-((r - 0.82) / 0.06) ** 2))[..., None], disc)
    face *= np.where(((r > 0.58) & (r <= 0.64))[..., None], 1.25, 1.0)
    face *= np.where((np.abs(r - 0.30) < 0.02)[..., None], 0.5, 1.0)
    for i in range(8):                                   # отверстия в диске
        a = i * math.pi / 4 + math.pi / 8
        hole = np.hypot(rows - (cy + math.sin(a) * 0.45 * R), cols - (cx + math.cos(a) * 0.45 * R)) < 0.07 * R
        face[hole] = 0.03
    for i in range(10):                                  # гайки
        a = i * math.pi / 5
        nut = np.hypot(rows - (cy + math.sin(a) * 0.22 * R), cols - (cx + math.cos(a) * 0.22 * R)) < 0.035 * R
        face[nut] *= 0.45
    face *= np.where((r < 0.13)[..., None], 0.6, 1.0)
    face *= (1.05 - 0.15 * np.clip((rows - cy + cols - cx) / (2 * R), -1, 1))[..., None]
    face[r > 1.0] = 0.04
    out[64:192, 0:128] = face
    out[64:192, 128:192] = 0.04
    # чёрное (брызговики, крылья, зеркала): ржавчина, обесцвеченная почти до черноты
    out[64:192, 192:320] = ps2_style.desat(pt.resize(rust, 128, 128), 0.2) * 0.32
    # лицо заднего бампера: ржавый брус, красные фонари по краям
    rows, cols = grid(320, 64, 512, 128)
    bar = pt.resize(rust[300:700], 192, 64) * 0.8
    u = (cols - 320) / 191.0
    for uc in (0.08, 0.92):
        lamp = (np.abs(u - uc) < 0.06) & (rows > 76) & (rows < 116)
        bar[lamp] = np.array((0.55, 0.06, 0.04), np.float32)
        bar[outline(lamp)] = 0.05
    out[64:128, 320:512] = bar
    rows, cols = grid(320, 128, 384, 192)                # стекло зеркала
    out[128:192, 320:384] = (0.12 + 0.10 * (1 - (rows - 128) / 64))[..., None] * np.array((0.8, 0.9, 1.0), np.float32)
    out[128:192, 384:512] = 0.05
    # рама, баки, бампер: ржавый тёмный металл
    out[192:448, 0:256] = ps2_style.desat(pt.resize(rust, 256, 256), 0.6) * 0.62
    # доски поддона
    out[192:448, 256:512] = pt.resize(src("grey_planks"), 256, 256) * 0.72
    # бутылка: мутный пластик, этикетка, синяя крышка
    rows, cols = grid(0, 448, 64, 512)
    v = (rows - 448) / 63.0
    b = np.full((64, 64, 3), 1.0, np.float32) * np.array((0.55, 0.62, 0.62), np.float32)
    b[(v > 0.35) & (v < 0.60)] = np.array((0.20, 0.35, 0.65), np.float32)
    b[v < 0.08] = np.array((0.10, 0.25, 0.70), np.float32)
    b *= (0.75 + 0.3 * np.sin((cols - 0) / 63.0 * math.pi))[..., None]
    out[448:512, 0:64] = b
    out[448:512, 64:512] = 0.04
    out = ps2_style.quantize(ps2_style.soften(out, 1.1))
    return tex_lib.save("kamaz_parts", np.clip(out, 0, 1))


def puv(c, r):
    return (c / P, 1 - r / P)


# ------------------------------------------------------------------ геометрия: общие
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


def finish(ob, me, bm, mats, smooth_deg=None):
    bm.to_mesh(me)
    bm.free()
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if smooth_deg:
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    return ob


def add_box(bm, uv, lo, hi, region, taper=1.0, face_region=None, stretch=False):
    """Ящик lo..hi (с сужением верха taper) в общий bmesh. Каждая грань проецируется в область атласа деталей:
    по умолчанию с сохранением пропорций (по большей стороне ящика), stretch — растянуть на всю область.
    face_region: {"-y": (c0, r0, c1, r1), ...} — своя область для отдельных граней."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    v = []
    for z in (z0, z1):
        k = 1.0 if z == z0 else taper
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            v.append(bm.verts.new((cx + (x - cx) * k, cy + (y - cy) * k, z)))
    faces = {"-z": (3, 2, 1, 0), "+z": (4, 5, 6, 7), "-y": (0, 1, 5, 4), "+x": (1, 2, 6, 5),
             "+y": (2, 3, 7, 6), "-x": (3, 0, 4, 7)}
    size = (x1 - x0, y1 - y0, z1 - z0)
    m = max(size)
    for key, q in faces.items():
        fc = bm.faces.new([v[i] for i in q])
        c0, r0, c1, r1 = (face_region or {}).get(key, region)
        ax = key[1]
        own = face_region and key in face_region
        for lp in fc.loops:
            x, y, z = lp.vert.co
            if ax == "x":
                a, b, da, db, a0, b1 = y, z, size[1], size[2], y0, z1
            elif ax == "y":
                a, b, da, db, a0, b1 = x, z, size[0], size[2], x0, z1
            else:
                a, b, da, db, a0, b1 = x, y, size[0], size[1], x0, y1
            if stretch or own:
                uu, vv = (a - a0) / max(da, 1e-6), (b1 - b) / max(db, 1e-6)
            else:
                uu, vv = (a - a0) / m, (b1 - b) / m
            lp[uv].uv = puv(c0 + uu * (c1 - c0), r0 + vv * (r1 - r0))
    return v


def box_obj(coll, parent, mat, name, boxes, region=R_RUST, loc=(0, 0, 0), **kw):
    """Объект из одного или нескольких ящиков (координаты — относительно loc)."""
    ob, me = new_obj(name, coll, parent)
    ob.location = loc
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UV")
    for lo, hi in boxes:
        add_box(bm, uv, lo, hi, region, **kw)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(ob, me, bm, mat)


def cyl_obj(coll, parent, mat, name, loc, radius, depth, region, segs=8, axis="Z", cap=True, top_r=None):
    ob, me = new_obj(name, coll, parent)
    ob.location = loc
    bm = bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=cap, segments=segs, radius1=radius,
                                radius2=radius if top_r is None else top_r, depth=depth)
    if axis == "Y":
        bmesh.ops.rotate(bm, verts=res["verts"], cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"))
    uv = bm.loops.layers.uv.new("UV")
    c0, r0, c1, r1 = region
    for fc in bm.faces:
        for lp in fc.loops:
            x, y, z = lp.vert.co
            h = y if axis == "Y" else z
            a = (math.atan2(x, (z if axis == "Y" else y)) / (2 * math.pi)) % 1.0
            lp[uv].uv = puv(c0 + a * (c1 - c0), r0 + (0.5 - h / depth) * (r1 - r0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(ob, me, bm, mat, 50)


# ------------------------------------------------------------------ кабина
def cab_section(y):
    """Половина сечения кабины (x ≥ 0) снизу по центру → вверх по центру."""
    zb = CAB_ZB
    d = abs(y - FRONT_AXLE)
    if d < ARCH_R:
        zb = max(zb, WHEEL_R + math.sqrt(ARCH_R ** 2 - d * d))
    zt = f(CAB_TOP, y)
    k = (y - CAB_Y0) / (CAB_Y1 - CAB_Y0)
    hw = CAB_HW - 0.02 * k
    hwt = CAB_HWT - 0.03 * k
    zr = min(zt - 0.14, max(zb + 0.1, 2.70))
    return [(0.0, zb), (hw - 0.05, zb), (hw, zb + 0.05), (hw, max(zb + 0.08, min(1.70, zr - 0.05))),
            (hwt, zr), (hwt - 0.08, zt - 0.015), (0.0, zt)]


def build_cab(coll, parent, mat):
    ob, me = new_obj("Kamaz_Cab", coll, parent)
    bm = bmesh.new()
    rings = []
    for y in CAB_STATIONS:
        sec = cab_section(y)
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
            lp[uv].uv = uv_cab(kind, x, y, z)
    return finish(ob, me, bm, mat, 40)


def build_mirror(coll, parent, mat, side):
    x = side * 1.40
    boxes = [((min(side * 1.22, x), 3.50, 2.40), (max(side * 1.22, x), 3.54, 2.43)),      # кронштейн
             ((x - 0.035, 3.48, 2.18), (x + 0.035, 3.58, 2.56))]                             # корпус
    ob = box_obj(coll, parent, mat, "Kamaz_Mirror_%s_nocol" % ("R" if side > 0 else "L"), boxes, R_BLACK,
                 face_region={"-y": R_MGLASS})
    return ob


# ------------------------------------------------------------------ колёса
def build_wheel(coll, parent, mat, name, x, y, width):
    ob, me = new_obj(name, coll, parent)
    ob.location = (x, y, WHEEL_R)
    side = 1 if x > 0 else -1
    N = 14
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UV")
    outer, inner = [], []
    for i in range(N):
        a = 2 * math.pi * i / N
        cy, cz = math.cos(a) * WHEEL_R, math.sin(a) * WHEEL_R
        outer.append(bm.verts.new((side * width / 2, cy, cz)))
        inner.append(bm.verts.new((-side * width / 2, cy, cz)))
    for i in range(N):
        j = (i + 1) % N
        fc = bm.faces.new((outer[i], outer[j], inner[j], inner[i]))
        for lp in fc.loops:
            k = i if lp.vert in (outer[i], inner[i]) else i + 1
            r = 0 if lp.vert in (outer[i], outer[j]) else 63
            lp[uv].uv = puv(k / N * (P - 1), r)
    fc = bm.faces.new(outer)
    for lp in fc.loops:
        _, cy, cz = lp.vert.co
        lp[uv].uv = puv(64 + cy / WHEEL_R * 63 * side, 128 - cz / WHEEL_R * 63)
    fc = bm.faces.new(inner)
    for lp in fc.loops:
        _, cy, cz = lp.vert.co
        lp[uv].uv = puv(160 + cy / WHEEL_R * 28, 128 - cz / WHEEL_R * 28)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(ob, me, bm, mat, 35)


# ------------------------------------------------------------------ контейнер
def cont_panel(coll, parent, mats, name, lo, hi, outer_axis, outer_kind, inner_kind, loc=(0, 0, 0), door=False):
    """Стенка-ящик: наружная грань — атлас контейнера, внутренняя — атлас обшивки, торцы — тёмная рама.
    mats = [снаружи, внутри]; outer_axis — '+x', '-x', '+y', '-y', '+z', '-z'."""
    ob, me = new_obj(name, coll, parent)
    ob.location = loc
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UV")
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [bm.verts.new(p) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))]
    faces = {"-z": (3, 2, 1, 0), "+z": (4, 5, 6, 7), "-y": (0, 1, 5, 4), "+x": (1, 2, 6, 5),
             "+y": (2, 3, 7, 6), "-x": (3, 0, 4, 7)}
    inner_axis = ("-" if outer_axis[0] == "+" else "+") + outer_axis[1]
    gx0, gy0 = loc[0], loc[1]
    for key, q in faces.items():
        fc = bm.faces.new([v[i] for i in q])
        if key == outer_axis:
            fc.material_index = 0
            kind = outer_kind
        elif key == inner_axis:
            fc.material_index = 1
            kind = inner_kind
        else:
            fc.material_index = 0
            kind = "frame"
        for lp in fc.loops:
            x, y, z = lp.vert.co
            wx, wy, wz = x + gx0, y + gy0, z + loc[2]
            if kind == "side":
                lp[uv].uv = uv_cont("side", wy, wz)
            elif kind == "front":
                lp[uv].uv = uv_cont("front", wx, wz)
            elif kind == "roof":
                lp[uv].uv = uv_cont("roof", wy, wx)
            elif kind in ("door", "door_in"):
                a = abs(x) if door else 0.0
                lp[uv].uv = uv_cont(kind, a if kind == "door" else 1.22 - a, wz)
            elif kind == "wall_y":                # внутренняя сторона боковой стенки: по длине
                lp[uv].uv = uv_in("wall", (CY1 - wy) / (CY1 - CY0), (wz - CZ0) / (CZ1 - CZ0))
            elif kind == "wall_x":                # внутренняя сторона передней стенки / потолок
                lp[uv].uv = uv_in("wall", (wx + CHW) / (2 * CHW), (wz - CZ0) / (CZ1 - CZ0))
            elif kind == "ceiling":
                lp[uv].uv = uv_in("wall", (CY1 - wy) / (CY1 - CY0), 0.95)
            elif kind == "floor":
                lp[uv].uv = uv_in("floor", (wx + CHW) / (2 * CHW), (CY1 - wy) / (CY1 - CY0))
            else:
                lp[uv].uv = uv_cont("frame", (x - x0) / max(x1 - x0, 1e-3), (z - z0) / max(z1 - z0, 1e-3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(ob, me, bm, mats)


def build_container(coll, parent, mout, min_):
    mats = [mout, min_]
    zf = CZ0 + FLOOR_T
    cont_panel(coll, parent, mats, "Kamaz_Container_Wall_L", (-CHW, CY0, CZ0), (-CHW + WALL, CY1, CZ1),
               "-x", "side", "wall_y")
    cont_panel(coll, parent, mats, "Kamaz_Container_Wall_R", (CHW - WALL, CY0, CZ0), (CHW, CY1, CZ1),
               "+x", "side", "wall_y")
    cont_panel(coll, parent, mats, "Kamaz_Container_Front", (-CHW + WALL, CY1 - WALL, CZ0), (CHW - WALL, CY1, CZ1),
               "+y", "front", "wall_x")
    cont_panel(coll, parent, mats, "Kamaz_Container_Roof", (-CHW + WALL, CY0, CZ1 - WALL), (CHW - WALL, CY1 - WALL, CZ1),
               "+z", "roof", "ceiling")
    cont_panel(coll, parent, mats, "Kamaz_Container_Floor", (-CHW + WALL, CY0, CZ0), (CHW - WALL, CY1 - WALL, zf),
               "-z", "frame", "floor")
    # двери: точка опоры — петля у боковой стенки; левая закрыта, правая распахнута наружу
    dl = cont_panel(coll, parent, mats, "Kamaz_Container_Door_L", (0, -WALL, 0), (CHW, 0, CZ1 - zf),
                    "-y", "door", "door_in", loc=(-CHW, CY0, zf), door=True)
    dr = cont_panel(coll, parent, mats, "Kamaz_Container_Door_R", (-CHW, -WALL, 0), (0, 0, CZ1 - zf),
                    "-y", "door", "door_in", loc=(CHW, CY0, zf), door=True)
    dr.rotation_euler = (0, 0, math.radians(DOOR_OPEN_DEG))
    return zf


def build_ramp(coll, parent, mat):
    """Деревянный поддон 1,2 × 0,8 м, приставлен к заднему бамперу под открытой дверью."""
    L, W = 1.20, 0.80
    boxes = []
    for x in (-W / 2, -0.04, W / 2 - 0.08):                         # три бруска вдоль
        boxes.append(((x, 0.0, -0.09), (x + 0.08, L, 0.0)))
    for i in range(6):                                              # шесть досок поперёк
        y = 0.02 + i * (L - 0.14) / 5
        boxes.append(((-W / 2 - 0.01, y, -0.112), (W / 2 + 0.01, y + 0.10, -0.09)))   # доски снизу: после поворота смотрят наружу
    ob = box_obj(coll, parent, mat, "Kamaz_PalletRamp", boxes, R_PLANK)
    top = (-4.18, 1.02)                                             # верх лежит на заднем бампере
    ang = math.asin(min(top[1] / L, 0.99))
    ob.rotation_euler = (math.pi + ang, 0, 0)        # локальный +Y (длина) смотрит вниз-назад
    ob.location = (0.52, top[0], top[1])
    return ob


# ------------------------------------------------------------------ сборка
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


def folder(coll, parent, name):
    e = bpy.data.objects.new(name, None)
    coll.objects.link(e)
    e.parent = parent
    return e


def build(export=True):
    sc = bpy.data.scenes.get("Kamaz") or bpy.data.scenes.new("Kamaz")
    bpy.context.window.scene = sc
    coll = sc.collection
    for o in list(coll.all_objects):
        bpy.data.objects.remove(o, do_unlink=True)

    cab_tex(); container_tex(); container_in_tex(); parts_tex()
    mcab = material("KamazCab", "kamaz_cab")
    mcont = material("KamazContainer", "kamaz_container")
    min_ = material("KamazContainerIn", "kamaz_container_in")
    mparts = material("KamazParts", "kamaz_parts")

    root = bpy.data.objects.new("Kamaz", None)
    coll.objects.link(root)
    f_cab, f_ch, f_wh, f_co, f_rp = (folder(coll, root, n) for n in ("Cab", "Chassis", "Wheels", "Container", "Ramp"))

    # кабина
    build_cab(coll, f_cab, mcab)
    build_mirror(coll, f_cab, mparts, -1)
    build_mirror(coll, f_cab, mparts, 1)
    cyl_obj(coll, f_cab, mparts, "Kamaz_AirIntake_nocol", (0.95, 1.94, 2.55), 0.08, 1.10, R_BLACK, segs=8)
    cyl_obj(coll, f_cab, mparts, "Kamaz_AirIntakeCap_nocol", (0.95, 1.94, 3.16), 0.15, 0.14, R_BLACK, segs=8, top_r=0.10)

    # рама и навесное
    rail = lambda x: ((x - 0.045, -4.08, 0.78), (x + 0.045, 3.70, 1.05))
    cross = lambda y: ((-0.45, y - 0.05, 0.84), (0.45, y + 0.05, 1.00))
    box_obj(coll, f_ch, mparts, "Kamaz_Frame", [rail(-0.45), rail(0.45)] + [cross(y) for y in (3.4, 1.2, -1.36, -3.98)])
    box_obj(coll, f_ch, mparts, "Kamaz_Subframe",
            [((-0.60, CY0, 1.05), (-0.48, CY1, CZ0)), ((0.48, CY0, 1.05), (0.60, CY1, CZ0))])
    box_obj(coll, f_ch, mparts, "Kamaz_BumperFront", [((-1.26, 3.80, 0.50), (1.26, 3.98, 0.86))],
            face_region={"+y": R_RUST})
    box_obj(coll, f_ch, mparts, "Kamaz_BumperRear",
            [((-1.10, -4.16, 0.82), (1.10, -4.04, 1.00)),
             ((-0.50, -4.10, 0.98), (-0.40, -4.04, 1.05)), ((0.40, -4.10, 0.98), (0.50, -4.04, 1.05))],
            face_region={"-y": R_RLIGHT})
    box_obj(coll, f_ch, mparts, "Kamaz_FuelTank", [((0.55, 0.45, 0.52), (1.12, 1.85, 1.00))], taper=0.97)
    box_obj(coll, f_ch, mparts, "Kamaz_BatteryBox", [((-1.05, 0.70, 0.62), (-0.55, 1.45, 1.00))])
    for s, nm in ((-1, "L"), (1, "R")):
        x0, x1 = sorted((s * 0.60, s * 1.26))
        box_obj(coll, f_ch, mparts, "Kamaz_Mudguard_" + nm, [((x0, -2.78, 1.13), (x1, 0.06, 1.19))], R_BLACK)
        box_obj(coll, f_ch, mparts, "Kamaz_Mudflap_%s_nocol" % nm, [((x0 + 0.04, -2.76, 0.30), (x1 - 0.04, -2.74, 1.13))],
                R_BLACK)

    # колёса
    build_wheel(coll, f_wh, mparts, "Kamaz_Wheel_FL", -FRONT_X, FRONT_AXLE, FRONT_W)
    build_wheel(coll, f_wh, mparts, "Kamaz_Wheel_FR", FRONT_X, FRONT_AXLE, FRONT_W)
    for i, ya in enumerate(REAR_AXLES, 1):
        build_wheel(coll, f_wh, mparts, "Kamaz_Wheel_RL%d" % i, -REAR_X, ya, REAR_W)
        build_wheel(coll, f_wh, mparts, "Kamaz_Wheel_RR%d" % i, REAR_X, ya, REAR_W)

    # контейнер
    zf = build_container(coll, f_co, mcont, min_)
    cyl_obj(coll, f_co, mparts, "Kamaz_Bottle_nocol", (0.75, CY0 + 0.40, zf + 0.15), 0.045, 0.30, R_BOTTLE, segs=8)

    # поддон-трап
    build_ramp(coll, f_rp, mparts)

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.all_objects if o.type == "MESH")
    info = {"tris": tris, "budget_ok": tris <= BUDGET,
            "objects": sorted(o.name for o in coll.all_objects if o.type == "MESH")}
    if tris > BUDGET:
        print("!!! PS2 BUDGET: КамАЗ %d треугольников, план ≤ %d" % (tris, BUDGET))
    if export:
        os.makedirs(OUT, exist_ok=True)
        for o in coll.all_objects:            # view_layer.objects после remove() может отдавать None
            o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "kamaz.gltf"), use_selection=True,
                                  use_active_scene=True, export_format="GLTF_SEPARATE", export_apply=True,
                                  export_yup=True, export_keep_originals=True)
        info["out"] = os.path.join(OUT, "kamaz.gltf")
    return info


if __name__ == "__main__":
    RESULT = build()
