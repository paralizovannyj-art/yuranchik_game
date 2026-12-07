# -*- coding: utf-8 -*-
# Марго: low-poly модель в стиле PS2, собранная так же, как Сергей и Юрчик (декабрь 2026).
#
# Референсы (docs/references/margo/):
#   margo_sheet.png      — ГЛАВНЫЙ: лист персонажа (спереди / сбоку / сзади, лицо крупно, образцы тканей);
#   margo_turnaround.png — старый разворот: телосложение совпадает с листом (сверено по силуэту ног и торса);
#   margo_photo.png      — фото (пирсинг с него убран по решению автора, 2026-12-07).
#
# Как устроено — пайплайн Юрчика и Сергея (blender/build_yurchik_v3.py — общие «детали»):
#   * сечения сняты с разворота в пикселях и переведены в метры; торс, рукава, джинсы, ботинки — кольца,
#     соединённые четырёхугольниками; черты лица — гладкие «бугры» на голове (как у Сергея);
#   * голова вытянута под пропорции листа (глаза 1.544, рот 1.482, подбородок 1.452, макушка 1.670);
#   * заколка — маленький отдельный объект, потом Join в общий меш;
#   * текстура 512 (один атлас): одежда — проекция видов листа по нормали + фото-образцы тканей с листа,
#     лицо и волосы — проекция крупного плана лица; свет, тени и AO нарисованы в атласе, палитра 256 цветов;
#     для лица крупный план сначала чистится: всё, что не кожа (пряди поверх щёк, водолазка под подбородком),
#     заменяется ровным тоном кожи — иначе волосы с листа ложатся на щёки грязными полосами.
# Скелет и анимации — отдельный шаг (blender/build_margo_gmod.py): женский скелет Garry's Mod и анимации GMod,
# как у Юрчика.
#
# Запуск — ТОЛЬКО в открытом Blender (Blender MCP Pro → execute_python или вкладка Scripting), без temp_override:
#   exec(open(r"<ROOT>\blender\build_margo.py", encoding="utf-8").read(),
#        {"YUR_ROOT": r"<ROOT>", "YUR_STAGE": "full"})
# YUR_STAGE: "geo" — только сетка; "tex" — + атлас characters/margo/margo.png; "full" — + сохранить
# исходную модель в blender/margo_src.blend (её открывает build_margo_gmod.py).
# Оси Blender: Z вверх, персонаж смотрит в -Y (в Godot это +Z), левая сторона персонажа — +X.
import bpy, os, math, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = globals().get("YUR_ROOT", r"C:\Users\mrs\Documents\yuranchik_game")
STAGE = globals().get("YUR_STAGE", "full")
HERE = os.path.join(ROOT, "blender")
REF_DIR = os.path.join(ROOT, "docs", "references", "margo")
OUT_DIR = os.path.join(ROOT, "characters", "margo")
SRC_BLEND = os.path.join(HERE, "margo_src.blend")
SCENE = NAME = "Margo"
ATLAS = 512

# --- лист персонажа: виды в полный рост — 1 px = T_S м, земля — строка T_GY; центры видов по X ---
T_S = 1.671 / 699.0
T_GY = 716.0
T_CXF, T_CXB = 247.5, 904.0
T_CXS = 581.5          # вид сбоку (правый бок): ось тела; фигура на листе стоит на 1.8 см ближе к зрителю
# --- крупный план лица: x центра лица, строка глаз, м/px (спереди); профиль: x при y = 0, строка глаз, м/px ---
FACE_F = (1218.75, 137.5, 0.00096)
FACE_P = (1416.0, 140.0, 0.00104)
SW = {"denim": (1163, 772, 1209, 972), "fur": (1222, 772, 1267, 972), "knit": (1281, 772, 1327, 972),
      "jeans": (1341, 772, 1391, 856), "hair": (1411, 934, 1435, 978)}   # образцы тканей (АЛЬБЕДО)
CLIP_REF = (108.5, 128.5, (0.541, 0.841), 1670.0, 1750.0)  # заколка на листе волос (вид спереди): центр, ось, px/м
# --- лист волос (docs/references/margo/margo_hair_sheet.png, декабрь 2026): прямое каре, пробор, пряди на лицо.
#     Верхний ряд: спереди / 3/4 / профиль (правый бок, лицом вправо) / сзади. Цвет волос берётся с него ---
HR_K = 0.00057                       # м на пиксель (глаза 109 px друг от друга, глаза-подбородок 163 px)
HR_F = (218.0, 212.5)                # вид спереди: x центра лица, строка глаз
HR_S = (967.0, 210.0)                # профиль: x, где y модели = 0 (кончик носа -0.093 -> 1130 px), строка глаз
HR_B = (1342.0, 212.5, 0.00066)      # вид сзади: x центра, строка глаз, м/px поперёк (на листе он уже)
HR_CLIPS = ((72, 80, 142, 182, "mirror"), (978, 82, 1078, 172, -100))   # заколка на листе -> закрасить волосами
HR_SW = (1170, 525, 1298, 775)       # крупный план прядей (образец для мелкой детали)
# линия волос по листу (вид спереди): от пробора посередине волосы расходятся «домиком» — |x| -> z; чёлки нет
HL_X = (0.0, 0.004, 0.012, 0.030, 0.042, 0.049, 0.052, 0.055, 0.060)
HL_Z = (1.634, 1.630, 1.624, 1.611, 1.598, 1.584, 1.564, 1.545, 1.500)
HR_DET = (1278, 20, 1408, 432)       # вид сзади, середина (пряди там отвесные, по краям косые — при повторе давали «ёлочку»)
STRIPE_P = 0.027                                           # период полосок водолазки
LUMW = np.array((0.299, 0.587, 0.114), np.float32)

# --- голова: строится в мерках старого разворота и увеличивается (HEAD_SCALE вокруг основания шеи), потом
#     вытягивается по высоте под лист: ZMAP — (z до, z после) ---
HEAD_SCALE = 1.10
PIV = Vector((0.0, -0.010, 1.400))
HYC = 0.0
ZMAP = ((1.300, 1.300), (1.380, 1.380), (1.4594, 1.433), (1.4759, 1.452), (1.4957, 1.482), (1.511, 1.500),
        (1.5474, 1.544), (1.567, 1.562), (1.6694, 1.670), (1.800, 1.801))
EYE_Z = 1.544                        # строка глаз крупного плана старого листа (для волос)


def load(name, cut):
    src = open(os.path.join(HERE, name), encoding="utf-8").read()
    ns = {"YUR_ROOT": ROOT, "__file__": os.path.join(HERE, name), "YUR_DETAILED_HANDS": False}
    exec(compile(src[:src.rindex(cut)] if cut else src, name, "exec"), ns)
    return ns


Y = load("build_yurchik_v3.py", "\nresult = main()")     # детали Юрчика (простые кисти, как у Сергея)
MB, loft, ngon, dark_cap, sellipse, mx = Y["MB"], Y["loft"], Y["ngon"], Y["dark_cap"], Y["sellipse"], Y["mx"]
rad, clamp, lerp, smooth = Y["rad"], Y["clamp"], Y["lerp"], Y["smooth"]
col, fbm, vnoise = Y["col"], Y["fbm"], Y["vnoise"]
Y["ATLAS"] = ATLAS
Y["TEX_DIR"] = OUT_DIR


def nsmooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(c, c2, k):
    k = np.asarray(k, np.float32)
    if k.ndim == 1:
        k = k[:, None]
    return c * (1 - k) + c2 * k


def zmap(z):
    return float(np.interp(z, [a for a, _ in ZMAP], [b for _, b in ZMAP]))


def hx(p, t=1.0):
    """Голова: увеличение вокруг основания шеи и вытягивание по высоте под лист (t — доля: 0 — без изменения)."""
    p = Vector(p)
    q = PIV + (p - PIV) * (1.0 + (HEAD_SCALE - 1.0) * t)
    q.z += (zmap(q.z) - q.z) * t
    return q


# =====================================================================================
#  Суставы (метры). Нужны рукавам/кистям и подгонке под скелет GMod (fit_margo_gmod.py)
# =====================================================================================
JS = Vector((0.150, 0.005, 1.315))                       # плечевой сустав (левый)
AD = Vector((0.175, 0.0, -0.475)).normalized()           # ось руки в A-позе (руки ближе к телу, чем у Юрчика)
AN = Vector((-AD.z, 0.0, AD.x))                          # перпендикуляр «вверх-наружу»
ELBOW_T, WRIST_T = 0.270, 0.455                          # запястье в рукаве: манжета закрывает полкисти


# =====================================================================================
#  Торс: бомбер нараспашку (колонки 'j') + водолазка, ремень и джинсы в просвете (колонки 'h')
# =====================================================================================
M_COLS = [("c0", 0, 'h'), ("hL", 22, 'h'), ("jL", 22, 'j'), ("L45", 45, 'j'), ("L67", 67.5, 'j'), ("L90", 90, 'j'),
          ("L112", 112.5, 'j'), ("L137", 137, 'j'), ("L160", 160, 'j'), ("b", 180, 'j'),
          ("R160", -160, 'j'), ("R137", -137, 'j'), ("R112", -112.5, 'j'), ("R90", -90, 'j'), ("R67", -67.5, 'j'),
          ("R45", -45, 'j'), ("jR", -22, 'j'), ("hR", -22, 'h')]
M_IDX = {c[0]: i for i, c in enumerate(M_COLS)}
# z, полуширина a, вперёд bf, назад bb, центр yc, «квадратность» n, глубина водолазки/джинсов в просвете,
# полуширина просвета у края подкладки (лист: куртка ±0.17 у подола, плечи ±0.15, просвет ±0.06)
M_RINGS = [
    (1.400, 0.070, 0.060, 0.075, 0.005, 2.0, -0.052, 0.020),   # 0 ворот (под мехом капюшона)
    (1.360, 0.150, 0.085, 0.110, 0.020, 2.3, -0.074, 0.050),   # 1 плечи
    (1.300, 0.165, 0.105, 0.120, 0.025, 2.6, -0.094, 0.058),
    (1.250, 0.168, 0.112, 0.125, 0.028, 2.6, -0.103, 0.060),   # 3 грудь
    (1.195, 0.170, 0.115, 0.127, 0.030, 2.6, -0.098, 0.060),   # 4 подмышка
    (1.100, 0.172, 0.117, 0.128, 0.032, 2.6, -0.086, 0.060),
    (1.000, 0.176, 0.118, 0.130, 0.032, 2.6, -0.088, 0.062),   # 6 ремень
    (0.905, 0.185, 0.118, 0.128, 0.030, 2.6, -0.096, 0.064),   # 7 верх резинки
    (0.850, 0.172, 0.110, 0.118, 0.025, 2.6, -0.100, 0.062),   # 8 подол
]


def build_torso(mb):
    rings = []
    for i, (z, a, bf, bb, yc, n, yin, hw) in enumerate(M_RINGS):
        ids = []
        for name, deg, layer in M_COLS:
            th = rad(deg)
            x, y = sellipse(a, bf, bb, yc, th, n)
            zz = z
            if i == 8:
                zz = z - 0.008 * max(0.0, math.cos(th)) ** 1.2
            if layer == 'h':
                x = 0.0 if name == "c0" else math.copysign(hw, x)
                y = yin + (0.004 if name != "c0" else 0.0)
            ids.append(mb.vert((x, y, zz), {"Spine": 1.0}))
        rings.append(ids)
    hole = {(M_IDX[a], M_IDX[b]) for a, b in (("L67", "L90"), ("L90", "L112"), ("R112", "R90"), ("R90", "R67"))}

    def skip(i, j0, j1):
        return i in (1, 2, 3) and (j0, j1) in hole

    def tagfn(i, j0, j1):
        la, lb = M_COLS[j0][2], M_COLS[j1][2]
        if la == 'h' and lb == 'h':
            return "inner"
        if la != lb:
            return "lining"
        return "jacket"

    loft(mb, rings, "torso", "jacket", seam=M_IDX["R90"], skip=skip, tagfn=tagfn, inside=Vector((0, 0.02, 1.15)))
    dark_cap(mb, rings[8], (0, 0.020, 0.86), 0.5, (0, 0, 0.03), (0, 0, -1))
    dark_cap(mb, rings[0], (0, 0.000, 1.40), 0.55, (0, 0, -0.010), (0, 0, 1))
    return rings


# =====================================================================================
#  Рукава (объёмные, с резинкой на манжете) и кисти — строители Юрчика с суставами Марго
# =====================================================================================
SLEEVE_M = [  # t и h верхней кромки, t и h нижней кромки (вдоль оси руки / поперёк), радиус по глубине, сдвиг по Y
    (0.060, 0.058, 0.150, -0.072, 0.066, 0.000),
    (0.150, 0.062, 0.250, -0.074, 0.070, 0.004),
    (0.255, 0.068, 0.320, -0.074, 0.071, 0.006),
    (0.350, 0.072, 0.390, -0.072, 0.069, 0.004),
    (0.425, 0.070, 0.445, -0.066, 0.064, 0.000),   # напуск над манжетой
    (0.452, 0.050, 0.462, -0.050, 0.050, -0.004),  # верх резинки манжеты
    (0.505, 0.047, 0.508, -0.047, 0.047, -0.008),  # край манжеты (кисть видна наполовину)
]
HAND_K = 0.80                                  # женская кисть меньше
HAND_M = [  # l, p, угол сгиба, полуширина, толщина к ладони / к тыльной стороне — расслабленная кисть
    (-0.030, 0.000, 0, 0.026, 0.016, 0.016),
    (0.020, 0.000, 0, 0.039, 0.014, 0.015),
    (0.062, 0.002, 0, 0.045, 0.013, 0.014),
    (0.094, 0.003, 6, 0.043, 0.011, 0.0125),
    (0.128, 0.010, 25, 0.040, 0.009, 0.0105),
    (0.158, 0.026, 50, 0.035, 0.008, 0.0085),
    (0.175, 0.045, 78, 0.030, 0.007, 0.007),
]


def setup_arm_globals():
    Y["JS"], Y["AD"], Y["AN"] = JS, AD, AN
    Y["ELBOW_T"], Y["WRIST_T"] = ELBOW_T, WRIST_T
    Y["SLEEVE"] = SLEEVE_M
    Y["T_COLS"] = M_COLS
    Y["T_IDX"] = M_IDX
    hw = JS + AD * WRIST_T + Vector((0, -0.012, 0))
    hl = Vector((0.24, -0.06, -0.97)).normalized()
    hwd = Vector((-0.82, 0.57, 0.0)).cross(hl).normalized()
    Y["HAND_W"], Y["HAND_L"], Y["HAND_WD"], Y["HAND_PN"] = hw, hl, hwd, hl.cross(hwd).normalized()
    Y["HAND"] = [(l * HAND_K, p * HAND_K, a, w * HAND_K, tp * HAND_K, tb * HAND_K) for l, p, a, w, tp, tb in HAND_M]
    Y["THUMB"] = [(tuple(c * HAND_K for c in cc), r * HAND_K) for cc, r in
                  [((0.026, 0.036, 0.006), 0.0140), ((0.056, 0.054, 0.018), 0.0128), ((0.084, 0.050, 0.034), 0.0110)]]
    Y["THUMB_TIP"] = tuple(c * HAND_K for c in (0.100, 0.038, 0.044))


def hand_tips(sx=1):
    """Кончики пальцев и большого пальца (метры) — для подгонки кисти под GMod."""
    hp = Y["hand_pt"]
    l, p, al = Y["HAND"][-1][0], Y["HAND"][-1][1], rad(Y["HAND"][-1][2])
    tip = Vector(hp(l + math.cos(al) * 0.012, 0, p + math.sin(al) * 0.012))
    th = Vector(hp(*Y["THUMB_TIP"]))
    return mx(tip, sx), mx(th, sx)


# =====================================================================================
#  Джинсы (узкие) и ботинки на платформе
# =====================================================================================
PYC = -0.018
P_RINGS_M = [(0.995, 0.138, 0.066, 0.082), (0.905, 0.158, 0.076, 0.098), (0.830, 0.168, 0.094, 0.106)]
CROTCH_Z = 0.778
LEG_M = [  # z, центр x, центр y, радиус по x, радиус по y (лист: спереди — левая нога, сбоку — профиль)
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


def build_jeans(mb):
    rings = []
    for z, a, bf, bb in P_RINGS_M:
        pts = []
        for j in range(16):
            x, y = sellipse(a, bf, bb, PYC, rad(22.5 * j), 2.4)
            pts.append((x, y, z))
        rings.append(mb.ring(pts, {"Pelvis": 1.0}))
    loft(mb, rings, "pelvis", "jeans", seam=8)
    C = mb.vert((0, PYC, CROTCH_Z), {"Pelvis": 1.0})
    P2 = rings[-1]
    for sx in (1, -1):
        s = "L" if sx > 0 else "R"
        loop = ([P2[j] for j in range(9)] if sx > 0 else [P2[(16 - j) % 16] for j in range(9)]) + [C]
        lr = [loop]
        for z, cx, cy, rx, ry in LEG_M:
            pts = []
            for j in range(10):
                ph = rad(-54 + 36 * j)
                pts.append((sx * (cx + rx * math.sin(ph)), cy - ry * math.cos(ph), z))
            lr.append(mb.ring(pts, {"Thigh" + s: 1.0}))
        loft(mb, lr, "leg" + s, "jeans", seam=9)
        z, cx, cy = LEG_M[-1][0], LEG_M[-1][1], LEG_M[-1][2]
        dark_cap(mb, lr[-1], (sx * cx, cy, z), 0.5, (0, 0, 0.03), (0, 0, -1))


def setup_boot_globals():
    ang = rad(8)
    Y["BOOT_A"] = Vector((0.118, -0.022, 0.0))
    Y["BOOT_ANG"] = ang
    Y["BOOT_F"] = Vector((math.sin(ang), -math.cos(ang), 0))
    Y["BOOT_O"] = Vector((math.cos(ang), math.sin(ang), 0))
    Y["SOLE_Z"] = 0.040                                                       # толстая платформа
    Y["SOLE_SPEC"] = (0.022, 0.140, 0.140, 0.062, 0.052, 3.0)                  # носок -0.182, пятка +0.095
    Y["BOOT_SPEC"] = [
        (0.041, 0.022, 0.132, 0.134, 0.057, 0.047, 3.0),
        (0.060, 0.021, 0.130, 0.133, 0.057, 0.048, 3.0),     # борт
        (0.078, 0.012, 0.120, 0.126, 0.054, 0.047, 2.6),     # верх носка
        (0.095, -0.004, 0.098, 0.110, 0.050, 0.047, 2.4),    # подъём
        (0.112, -0.018, 0.068, 0.084, 0.046, 0.046, 2.3),    # шнуровка
        (0.128, -0.026, 0.048, 0.056, 0.042, 0.042, 2.2),    # верх ботинка (под краем джинсов)
        (0.165, -0.028, 0.040, 0.046, 0.036, 0.036, 2.0),
    ]


# =====================================================================================
#  Голова — по листу головы (docs/references/margo/margo_head_sheet.png, декабрь 2026): лысая голова
#  спереди / 3/4 / в профиль / сзади. Строится сразу в готовых координатах (без hx): ширина по высоте —
#  с вида спереди, глубина (лоб, нос, губы, подбородок, затылок) — с профиля. Профиль на листе по высоте
#  чуть короче переднего вида, поэтому строки профиля подтянуты к переднему по точкам-ориентирам (PMAP).
#  Волосы, водолазка и заколка — по-прежнему в мерках разворота (hx), голова для них — head_params().
# =====================================================================================
HS_K = 0.000500                      # м на пиксель листа головы (голова от подбородка до макушки — 0.21 м)
HS_EYE_Z, HS_EYE_ROW = 1.548, 202.5  # высота глаз на модели и строка глаз на виде спереди
HS_CX = 207.0                        # центр лица на виде спереди (x)
HS_PX = 960.0                        # профиль: x листа, где y модели = 0 (центр головы)
HS_EYE_X = 0.033                     # глаза на виде спереди: 142.5 и 275 px
HS_EYE_IN = 0.003                    # глаза на модели ближе к носу на столько (с каждой стороны): на листе они
                                     # широко посажены; текстура вокруг глаз сдвигается (eye_pull), глазницы тоже
# строка вида спереди -> строка профиля: макушка, глаза, под носом, щель рта, низ подбородка
PMAP = ((2.0, 8.5), (202.5, 205.0), (297.0, 277.0), (346.0, 320.0), (419.0, 386.0))
# полуширина головы на виде спереди (px); уши не в счёт (их закрывают волосы) — по ушам интерполяция
FW = ((2, 0), (5, 40), (8, 52), (14, 66), (20, 77), (26, 86.5), (32, 95.5), (38, 101.5), (44, 108.5),
      (50, 111.5), (56, 114), (62, 117.5), (74, 127), (80, 132), (92, 134), (104, 137), (116, 137.5),
      (128, 138.5), (150, 138), (180, 136), (210, 131), (240, 126), (270, 121), (300, 117), (320, 112),
      (340, 104), (350, 100), (360, 93), (370, 87), (380, 80), (390, 73), (400, 62), (410, 47), (415, 32),
      (419, 0))
# профиль: передний (лицо) и задний (затылок) край силуэта, x листа по строкам профиля
PF = ((8.5, 952), (14, 1009), (20, 1027), (26, 1041), (32, 1052), (38, 1063), (44, 1070), (50, 1078),
      (56, 1084), (62, 1089), (68, 1094), (74, 1098), (80, 1101), (86, 1104), (92, 1107), (98, 1109),
      (104, 1111), (110, 1113), (116, 1114), (122, 1115), (128, 1116), (134, 1117), (140, 1118), (146, 1119),
      (152, 1120), (158, 1119), (164, 1121), (170, 1119), (188, 1114), (194, 1115),
      (200, 1114), (206, 1116), (212, 1119), (218, 1123), (224, 1127), (230, 1129), (236, 1133), (242, 1138),
      (248, 1144), (254, 1147), (260, 1146), (266, 1145), (272, 1139), (278, 1125), (284, 1123), (290, 1121),
      (296, 1127), (302, 1129), (308, 1128), (314, 1124), (320, 1117), (326, 1121), (332, 1121), (338, 1119),
      (344, 1107), (350, 1105), (356, 1105), (362, 1106), (368, 1105), (374, 1104), (380, 1100), (386, 1093))
PB = ((8.5, 952), (14, 908), (20, 890), (26, 878), (32, 869), (38, 861), (44, 853), (50, 848), (56, 844),
      (62, 838), (68, 830), (74, 826), (80, 822), (86, 819), (92, 815), (98, 813), (104, 811), (110, 808),
      (116, 807), (122, 805), (128, 803), (134, 802), (140, 801), (146, 800), (152, 799), (164, 799), (176, 800),
      (188, 802), (200, 805), (212, 810), (224, 815), (236, 822), (248, 828), (260, 836), (272, 842), (284, 848),
      (296, 852), (308, 855))
# кольца головы: строки вида спереди сверху вниз (лицо — часто)
HEAD_ROWS = [6, 11, 18, 27, 38, 52, 68, 86, 106, 126, 144, 158, 168, 177, 186, 194, 202, 210, 218, 226, 234,
             242, 250, 258, 266, 274, 282, 290, 298, 306, 314, 322, 330, 338, 346, 354, 362, 371, 380, 389,
             398, 406, 412, 416]
HEAD_COLS = [0, 5, 10, 15, 20, 26, 32, 39, 47, 56, 66, 78, 92, 108, 126, 146, 168, 180,
             -168, -146, -126, -108, -92, -78, -66, -56, -47, -39, -32, -26, -20, -15, -10, -5]


def _ip(t, tab):
    return float(np.interp(t, [a for a, _ in tab], [b for _, b in tab]))


# Лицо короче и шире листа (автор: «слишком вытянутое лицо»): ниже глаз всё по высоте ×HS_LOW,
# щёки и челюсть шире до ×(1+HS_WIDE). Текстура с листа растягивается так же (proj_face).
HS_LOW = 0.88
HS_WIDE = 0.07


def hs_z(row):
    d = row - HS_EYE_ROW
    return HS_EYE_Z - d * HS_K * (HS_LOW if d > 0 else 1.0)


def hs_row(z):
    d = (HS_EYE_Z - z) / HS_K
    return HS_EYE_ROW + (d / HS_LOW if d > 0 else d)


def hs_wx(row):
    """Во сколько раз голова шире листа на этой строке: от глаз к скулам и челюсти — шире."""
    return 1.0 + HS_WIDE * smooth((row - HS_EYE_ROW) / 130.0)


def hs_prow(row):
    """Строка вида спереди -> строка профиля (кусочно-линейно, за краями — продолжение)."""
    xs = [a for a, _ in PMAP]
    ys = [b for _, b in PMAP]
    if row < xs[0]:
        return ys[0] + (row - xs[0]) * (ys[1] - ys[0]) / (xs[1] - xs[0])
    if row > xs[-1]:
        return ys[-1] + (row - xs[-1]) * (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
    return float(np.interp(row, xs, ys))


def hs_front(row):
    """y переднего края профиля (лицо по центру) на строке вида спереди; минус — вперёд."""
    return (HS_PX - _ip(hs_prow(row), PF)) * HS_K


def hs_back(row):
    return (HS_PX - _ip(hs_prow(row), PB)) * HS_K


def hs_env(row):
    """Передний край лица без носа и губ: по носу и по губам — прямая между краями (для поперечного сечения)."""
    if 214 < row < 300:
        t = (row - 214) / 86.0
        return lerp(hs_front(214), hs_front(300), t)
    if 300 <= row < 396:
        t = (row - 300) / 96.0
        return lerp(hs_front(300), hs_front(396), t)
    return hs_front(row)


def g(x, s):
    return math.exp(-(x / s) ** 2)


def face_detail(x, z):
    """Вынос вперёд поверх сечения: нос и губы — разница профиля и огибающей, глазницы и скулы — «бугры»."""
    row = hs_row(z)
    ax = abs(x) / hs_wx(row)                              # нос и губы расширяются вместе с лицом и текстурой
    fwd = 0.0
    d = hs_env(row) - hs_front(row)                       # > 0 — нос/губы впереди огибающей
    if 214 < row < 300:                                   # нос: узкий у переносицы, шире у крыльев
        w = lerp(0.0065, 0.0150, nsmooth((row - 214) / 80.0))
        fwd += d * g(ax, w)
    elif 300 <= row < 396:                                # губы и ямка под губой
        w = 0.024 if d > 0 else 0.020
        fwd += d * math.exp(-(ax / w) ** 4)
    zc = HS_EYE_Z
    fwd -= 0.005 * g(ax - (HS_EYE_X - HS_EYE_IN), 0.014) * g(z - zc, 0.010)          # глазницы
    fwd += 0.003 * g(ax - 0.046, 0.012) * g(z - (zc - 0.024), 0.012)    # скулы
    return fwd


def head_ring(row):
    """Кольцо головы на строке вида спереди: сзади кольцо выше (снизу — по линии челюсти к затылку)."""
    brow = row - max(0.0, row - 250.0) * (89.0 / 169.0)   # низ: подбородок спереди -> затылок над шеей
    pts = []
    for deg in HEAD_COLS:
        th = rad(deg)
        c = math.cos(th)
        rr = row + (brow - row) * (1 - c) / 2
        side = (row + brow) / 2
        a = _ip(side, FW) * HS_K * hs_wx(side)
        bf = -hs_env(row)
        bb = hs_back(brow)
        x, y = sellipse(a, bf, bb, 0.0, th, 2.3 if c >= 0 else 2.0)
        z = hs_z(rr)
        if c > 0:
            y -= face_detail(x, z) * c ** 1.5
        pts.append(Vector((x, y, z)))
    return pts


def build_head(mb):
    W = {"Head": 1.0}
    rings = [mb.ring(head_ring(r), W) for r in reversed(HEAD_ROWS)]          # снизу вверх
    top = hs_z(2.0)
    pole = mb.vert(Vector((0.0, (hs_front(4.0) + hs_back(4.0)) / 2, top)), W)

    def useg(j0, j1):                                  # затылок под волосами — меньше текселей
        back = lambda j: math.cos(rad(HEAD_COLS[j])) < 0.0
        return 0.3 if back(j0) and back(j1) else 1.0

    loft(mb, rings, "head", "face", seam=HEAD_COLS.index(180), useg=useg, pole=pole)
    # шея: от линии челюсти вниз внутрь горла водолазки (без неё снизу под челюстью была видна тёмная «крышка»)
    neck = []
    for (zf, zb, a, bf, bb, yc), w in (((1.404, 1.426, 0.027, 0.029, 0.032, -0.014), {"Head": 0.5, "Spine": 0.5}),
                                        ((1.446, 1.470, 0.028, 0.031, 0.033, -0.014), {"Head": 1.0})):
        pts = []
        for deg in HEAD_COLS:
            th = rad(deg)
            x, y = sellipse(a, bf, bb, yc, th, 2.1)
            pts.append(Vector((x, y, zf + (zb - zf) * (1 - math.cos(th)) / 2)))
        neck.append(mb.ring(pts, w))
    loft(mb, neck + [rings[0]], "throat", "face", seam=HEAD_COLS.index(180))
    ngon(mb, neck[0], "dark", "dark", (0, 0, -1))              # низ шеи закрыт глубоко в горле водолазки


def head_params(z, back=False):
    """Голова для волос в мерках разворота (до hx): полуширина и глубины вперёд/назад от HYC на высоте z."""
    q = hx((0.0, 0.0, z))
    row = hs_row(q.z)
    a = _ip(row, FW) * HS_K * hs_wx(row) / HEAD_SCALE
    yf = PIV.y + (hs_env(row) - PIV.y) / HEAD_SCALE
    yb = PIV.y + (hs_back(min(row, 300.0)) - PIV.y) / HEAD_SCALE
    return a, HYC - yf, yb - HYC


def build_turtleneck(mb):
    """Высокое горло водолазки (как на листе): внизу плавно расходится в плечи свитера под воротом куртки
    (одна поверхность, без щели и тёмного верха куртки за шеей) и доходит до линии челюсти.
    Верх — толстый подвёрнутый край (наружное кольцо + внутреннее чуть ниже), без тонкой плоской кромки;
    сзади горло выше и уходит под волосы. Низ спрятан в груди свитера, тёмная крышка торса — внутри горла."""
    spec = [  # z спереди, z сзади, a, bf, bb, yc — горло по шее (лист: ±0.044 м после масштаба головы)
        (1.380, 1.384, 0.068, 0.058, 0.072, 0.004),    # плечи свитера: край под воротом куртки и мехом капюшона
        (1.398, 1.404, 0.064, 0.054, 0.068, 0.002),    # свитер под воротом куртки (закрывает тёмный верх куртки)
        (1.410, 1.418, 0.054, 0.050, 0.058, -0.002),   # мягкий переход плеч в горло
        (1.425, 1.436, 0.045, 0.046, 0.050, -0.006),
        (1.449, 1.467, 0.039, 0.042, 0.045, -0.012),
        (1.465, 1.488, 0.039, 0.043, 0.045, -0.014),   # подвёрнутый край — чуть толще, прижат к челюсти
        (1.462, 1.484, 0.032, 0.035, 0.038, -0.014),   # верх края
        (1.435, 1.455, 0.030, 0.033, 0.036, -0.014),   # внутренняя стенка вниз — изнутри горло не пустое
    ]
    rings = []
    for zf, zb, a, bf, bb, yc in spec:
        pts = []
        for j in range(12):
            th = rad(30 * j)
            x, y = sellipse(a, bf, bb, yc, th, 2.1)
            z = zf + (zb - zf) * ((1 - math.cos(th)) / 2) ** 0.8
            pts.append(hx((x, y, z), smooth((z - 1.395) / 0.05)))
        rings.append(mb.ring(pts, {"Spine": 1.0}))
    loft(mb, rings, "neck", "neck", seam=6)
    ngon(mb, rings[-1], "dark", "dark", (0, 0, 1))             # заглушка: сквозь горло ничего не видно


# --- волосы: платиновое каре до плеч, прямой пробор; «шапочка» на черепе + «занавес» до плеч + пряди ---
HAIR_COLS = [0, 15, 30, 45, 60, 80, 105, 130, 155, 180, -155, -130, -105, -80, -60, -45, -30, -15]
CUR_COLS = [46, 58, 72, 88, 106, 128, 154, 180, -154, -128, -106, -88, -72, -58, -46]   # от 46°: волосы обрамляют лицо, как на листе
CUR_ROWS = [  # z, вынос от головы (низ — у плеч, волосы ложатся на мех капюшона)
    (1.606, 0.013), (1.556, 0.020), (1.520, 0.031), (1.482, 0.045), (1.442, 0.058), (1.400, 0.066)]


def hairline_z(th):
    """Нижний край «шапочки»: прямой пробор — по центру лба линия волос выше, к вискам спадает дугой."""
    ad = abs(math.degrees(th))
    if ad < 42:                                        # дугой, как на листе волос: пряди от пробора падают на углы лба
        return 1.548 + 0.041 * math.sqrt(1.0 - (ad / 42.0) ** 2)
    return 1.548


def hair_pt(th, z, off):
    """Точка волос (до hx): над головой — по её форме, ниже подбородка — вокруг шеи (эллипс)."""
    zz = max(z, 1.478)
    a, bf, bb = head_params(zz)
    k = smooth((1.478 - z) / 0.06)
    a = lerp(a, 0.056, k)
    bf = lerp(bf, 0.058, k)
    bb = lerp(bb, 0.074, k)
    x, y = sellipse(a + off, bf + off, bb + off, HYC, th, 2.2 if math.cos(th) > 0 else 2.0)
    return (x, y, z)


def build_hair(mb):
    W = {"Head": 1.0}
    top = PIV.z + (hs_z(2.0) - PIV.z) / HEAD_SCALE + 0.009          # макушка новой головы (до hx) + толщина волос
    levels = [None] + [(1.596 + (top - 1.596) * t, f) for t, f in ((0.0, 0.0), (0.38, 0.37), (0.69, 0.67), (0.90, 0.87))]
    rings = []
    for lv in levels:
        ids = []
        for deg in HAIR_COLS:
            th = rad(deg)
            if lv is None:
                z = hairline_z(th)
                off = 0.007 + 0.004 * smooth((abs(deg) - 28) / 20.0)   # плавно, без ступеньки у виска
                x, y, _ = hair_pt(th, z, off)
            else:
                z, f = lv
                x0, y0, _ = hair_pt(th, 1.596, 0.012)
                k = math.sqrt(max(1.0 - f * f, 0.0))
                x, y = x0 * k, HYC + 0.004 + (y0 - HYC - 0.004) * k
            ids.append(mb.vert(hx((x, y, z)), W))
        rings.append(ids)
    pole = mb.vert(hx((0, HYC + 0.004, top)), W)
    loft(mb, rings, "hair_cap", "hair_cap", mat=1, pole=pole, seam=HAIR_COLS.index(180), inside=hx((0, HYC, 1.56)))
    rows = []
    for z, off in CUR_ROWS:
        ids = []
        for deg in CUR_COLS:
            th = rad(deg)
            ad = abs(deg)
            o = off * (1.0 if ad > 80 else (0.75 if ad > 55 else 0.45))   # у лица пряди прилегают к щекам
            zz = z - (0.010 if abs(deg) > 150 and z < 1.45 else 0.0)
            ids.append(mb.vert(hx(hair_pt(th, zz, o)), W))
        rows.append(ids)
    loft(mb, rows, "hair_cur", "hair_cur", closed=False, mat=1, inside=hx((0, HYC, 1.52)))
    # отдельных прядей-«карточек» у лица нет: занавес сам обрамляет лицо, а узкие карточки с альфой
    # на расстоянии рассыпались и давали светлые квадраты у висков


def on_hair(x, z, off=0.024):
    """Точка на внешней поверхности волос правого виска с заданными (готовыми) x и z."""
    zr = z
    for _ in range(30):                               # z до hx: подбор, чтобы после hx получилось z
        zr -= (hx(hair_pt(rad(-50), zr, off)).z - z)
    lo_, hi_ = rad(-95), rad(-5)
    for _ in range(40):
        mid = (lo_ + hi_) / 2
        if hx(hair_pt(mid, zr, off)).x < x:
            lo_ = mid
        else:
            hi_ = mid
    th = (lo_ + hi_) / 2
    return hx(hair_pt(th, zr, off)), th


# контур заколки (вдоль, поперёк): по листу волос широкий скруглённый конец — вверху снаружи, узкий — внизу у лба
CLIP_OUT = [(-0.026, 0.0085), (-0.013, 0.0100), (0.012, 0.0070), (0.026, 0.0035), (0.026, -0.0035),
            (0.012, -0.0070), (-0.013, -0.0100), (-0.026, -0.0085)]
CLIP_A, CLIP_B = 0.026, 0.0100       # полудлина и полуширина (5 x 2 см, как на листе)


def build_clip(mb):
    """Заколка (серебро, гравировка) на правом виске — отдельный объект, потом Join.
    Концы — по листу волос: широкий вверху снаружи, узкий ниже, ближе к лицу."""
    mb.obj = 1
    # волосы модели у виска чуть уже, чем на листе: концы — на 0.9 x листа
    pn, thn = on_hair(-0.075 * 0.9, 1.629, 0.018)
    pw, thw = on_hair(-0.056 * 0.9, 1.587, 0.018)
    c = (pn + pw) / 2
    th = (thn + thw) / 2
    up = Vector((0, 0, 1))
    n = Vector((-0.45, -1.0, 0.30)).normalized()              # лицом вперёд и чуть вбок/вверх: спереди видна вся, как на листах
    ax = pw - pn
    ax = (ax - n * ax.dot(n)).normalized()
    sd = ax.cross(n).normalized()
    # заколка повёрнута к зрителю сильнее, чем лежат волосы у виска: поднять её над волосами, чтобы не тонула
    hf = [f for f in range(len(mb.faces)) if mb.fmat[f] == 1]
    bvh = BVHTree.FromPolygons(mb.co, [mb.faces[f] for f in hf])
    lift = 0.0
    for a, b in CLIP_OUT + [(0.0, 0.0)]:
        q = c + ax * a + sd * b
        hit = bvh.ray_cast(q + n * 0.05, -n, 0.10)
        if hit[0] is not None:
            lift = max(lift, 0.05 - hit[3] + 0.0025)
    c = c + n * lift
    W = {"Head": 1.0}
    front = [mb.vert(c + ax * a + sd * b, W) for a, b in CLIP_OUT]
    backv = [mb.vert(c + ax * a * 0.97 + sd * b * 0.9 - n * 0.0022, W) for a, b in CLIP_OUT]
    m = len(CLIP_OUT)
    fids = [mb.face((front[0], front[k], front[k + 1]), (CLIP_OUT[0], CLIP_OUT[k], CLIP_OUT[k + 1]), "clip", "clip")
            for k in range(1, m - 1)]
    mb.orient(fids, direction=n)
    side = []
    for k in range(m):
        k1 = (k + 1) % m
        side.append(mb.face((front[k], backv[k], backv[k1], front[k1]),
                            ((k * 0.004, 0), (k * 0.004, -0.002), (k * 0.004 + 0.004, -0.002), (k * 0.004 + 0.004, 0)),
                            "clip_edge", "clip_edge"))
    mb.orient(side, inside=c - n * 0.001)
    mb.obj = 0


# --- капюшон, лежащий на спине; внутренний край — серый мех, он же меховой воротник спереди ---
HOOD_M = [  # угол вокруг шеи; профиль (радиус, z): внутренний край (мех), гребень, наружная часть, низ, кромка
    (30, [(0.060, 1.390), (0.074, 1.402), (0.092, 1.392), (0.100, 1.372), (0.096, 1.352)]),
    (60, [(0.066, 1.398), (0.092, 1.422), (0.122, 1.404), (0.134, 1.374), (0.132, 1.350)]),
    (90, [(0.070, 1.404), (0.104, 1.438), (0.138, 1.412), (0.150, 1.370), (0.146, 1.336)]),
    (125, [(0.072, 1.405), (0.112, 1.446), (0.148, 1.404), (0.154, 1.330), (0.144, 1.280)]),
    (155, [(0.072, 1.403), (0.116, 1.452), (0.150, 1.394), (0.152, 1.292), (0.140, 1.214)]),
    (180, [(0.072, 1.402), (0.118, 1.454), (0.150, 1.390), (0.150, 1.282), (0.136, 1.185)]),
]


def build_hood(mb):
    yc = 0.020
    stations = []
    seq = HOOD_M + [(-d, p) for d, p in reversed(HOOD_M[:-1])]
    for deg, prof in seq:
        th = rad(deg)
        stations.append(mb.ring([(r * math.sin(th), yc - r * math.cos(th), z) for r, z in prof], {"Spine": 1.0}))

    def tagfn(i, j0, j1):
        return "fur" if min(j0, j1) == 0 else "hood"

    # изнанку капюшона видно сзади за шеей: материал тела в игре двусторонний (margo_body.tres, cull_mode = 2)
    loft(mb, stations, "hood", "hood", closed=False, tagfn=tagfn, inside=Vector((0, yc, 1.36)))
    ngon(mb, stations[0], "hood_cap", "fur", (-math.cos(rad(30)), -math.sin(rad(30)), 0))
    ngon(mb, stations[-1], "hood_cap", "fur", (math.cos(rad(30)), -math.sin(rad(30)), 0))


def build_all():
    mb = MB()
    T = build_torso(mb)
    setup_arm_globals()
    for sx in (1, -1):
        Y["build_arm"](mb, T, sx)
    build_jeans(mb)
    setup_boot_globals()
    for sx in (1, -1):
        Y["build_boot"](mb, sx)
    build_turtleneck(mb)
    build_head(mb)
    build_hair(mb)
    build_hood(mb)
    build_clip(mb)
    return mb


# =====================================================================================
#  Сцена (без temp_override: окно переключается на нашу сцену, операторы — напрямую)
# =====================================================================================
def get_scene():
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    bpy.context.window.scene = sc
    sc.unit_settings.system = 'METRIC'
    return sc


def ensure_ctx(sc, obs=(), active=None):
    if bpy.context.window.scene is not sc:
        bpy.context.window.scene = sc
    ob = bpy.context.view_layer.objects.active
    if ob is not None and ob.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    for o in sc.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = active


def clear_scene(sc):
    """Сцена Margo — только наша: всё из неё удаляем, данные без пользователей — тоже."""
    ensure_ctx(sc)
    for ob in list(sc.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for blk in (bpy.data.meshes, bpy.data.armatures, bpy.data.cameras, bpy.data.actions):
        for d in list(blk):
            if d.users == 0:
                blk.remove(d)


# =====================================================================================
#  Текстура
# =====================================================================================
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
    """Заполнить пустые пиксели средним соседей (passes раз)."""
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
        if not new.any():
            break
        out[new] = acc[new] / cnt[new][:, None]
        filled |= new
    return out


def prep_refs():
    sheet = load_rgb(os.path.join(REF_DIR, "margo_sheet.png"))
    bg = np.median(np.concatenate([sheet[:, 430:470], sheet[:, 700:735], sheet[:, 1060:1090]], axis=1), axis=1)
    fg = np.abs(sheet - bg[:, None, :]).max(axis=2) > 0.075
    for _ in range(2):                                   # без светлого ореола по контуру
        fg = fg & np.roll(fg, 1, 0) & np.roll(fg, -1, 0) & np.roll(fg, 1, 1) & np.roll(fg, -1, 1)
    body = grow(sheet, fg, 40)

    def patch(x0, y0, x1, y1):
        return np.median(sheet[y0:y1, x0:x1].reshape(-1, 3), axis=0)
    fx, fy, k = FACE_F
    tones = {
        "skin": patch(int(fx + 0.030 / k) - 5, int(fy + 0.028 / k) - 5, int(fx + 0.030 / k) + 5, int(fy + 0.028 / k) + 5),
        "skin2": patch(int(fx - 0.030 / k) - 5, int(fy + 0.028 / k) - 5, int(fx - 0.030 / k) + 5, int(fy + 0.028 / k) + 5),
        "hair": patch(885, 40, 925, 95),            # волосы на виде сзади: ровный пепельный блонд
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
    head = load_rgb(os.path.join(REF_DIR, "margo_head_sheet.png"))
    hp = lambda x, y: np.median(head[y - 6:y + 6, x - 6:x + 6].reshape(-1, 3), axis=0)
    tones["skin"], tones["skin2"] = hp(165, 270), hp(250, 270)          # щёки на листе головы
    hair = load_rgb(os.path.join(REF_DIR, "margo_hair_sheet.png"))
    hair_raw = hair.copy()                              # с заколкой — для текстуры самой заколки
    for x0, y0, x1, y1, src in HR_CLIPS:               # заколка на листе: у модели своя, на волосах её не рисуем
        ys, xs = np.mgrid[y0:y1, x0:x1]
        sx = (2 * HR_F[0] - xs) if src == "mirror" else xs + src
        patch_ = hair[ys, sx.astype(int)]
        if src == "mirror":
            patch_ = patch_.copy()
        e = np.minimum.reduce([xs - x0, x1 - 1 - xs, ys - y0, y1 - 1 - ys]).astype(np.float32)
        k = np.clip(e / 6.0, 0, 1)[..., None]
        hair[y0:y1, x0:x1] = hair[y0:y1, x0:x1] * (1 - k) + patch_ * k
    tones["hair"] = np.median(hair[200:320, 1300:1390].reshape(-1, 3), axis=0)   # волосы сзади на листе волос
    x0, y0, x1, y1 = HR_SW
    sw["hair"] = hair[y0:y1, x0:x1].copy()
    lo = box_blur(hair, 7)                              # цвет волос с листа — крупно (корни, светлые и тёмные пряди)
    x0, y0, x1, y1 = HR_DET                             # тонкие пряди — с вида сзади, только перепады яркости
    det = hair[y0:y1, x0:x1] @ LUMW
    det = np.clip(det / (box_blur(det[..., None], 6)[..., 0] + 1e-3), 0.55, 1.5)
    det = np.cumsum(np.pad(det, ((5, 4), (0, 0)), mode="edge"), axis=0)   # вдоль прядей сгладить: в атласе тексель
    det = (det[9:] - det[:-9]) / 9.0                                       # крупнее волоска, иначе пряди рябят «косичкой»
    det = (np.roll(det, 1, 1) + 2 * det + np.roll(det, -1, 1)) / 4.0
    return {"sheet": sheet, "body": body, "tones": tones, "sw": sw, "head": head, "hair": lo, "hair_det": det, "hair_raw": hair_raw}


def box_blur(img, r):
    """Размытие квадратом (2r+1) по обеим осям, края — повтором."""
    out = img
    for ax in (0, 1):
        pad = [(0, 0)] * out.ndim
        pad[ax] = (r + 1, r)
        c = np.cumsum(np.pad(out, pad, mode="edge"), axis=ax, dtype=np.float64)
        n = out.shape[ax]
        out = ((np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, range(0, n), axis=ax))
               / (2 * r + 1)).astype(np.float32)
    return out


def proj_body(R, P, N, front=1.0, back=1.0, side=1.0):
    """Цвет с видов листа в полный рост: смешиваем спереди / сзади / сбоку по нормали."""
    wf = np.clip(-N[:, 1], 0, 1) ** 2 * front + 0.02 * front
    wb = np.clip(N[:, 1], 0, 1) ** 2 * back + 0.02 * back
    ws = N[:, 0] ** 2 * side
    py = T_GY - P[:, 2] / T_S
    img = R["body"]
    c = (bilinear(img, T_CXF + P[:, 0] / T_S, py) * wf[:, None] +
         bilinear(img, T_CXB - P[:, 0] / T_S, py) * wb[:, None] +
         bilinear(img, T_CXS - P[:, 1] / T_S, py) * ws[:, None])
    return c / (wf + wb + ws + 1e-6)[:, None]


def eye_pull(u, row):
    """Сдвиг x на виде спереди (px от центра): глаза с бровями сводятся ближе к носу на HS_EYE_IN.
    У переносицы и у края лица сдвига нет, ниже носа и выше бровей он плавно сходит на нет."""
    a = np.abs(u)
    half = 131.0                                          # полуширина лица на строке глаз
    h = np.where(a < half, np.sin(np.pi * np.clip(a, 0, half) / half), 0.0)
    v = np.exp(-((row - HS_EYE_ROW) / 38.0) ** 2)
    return u + np.sign(u) * (HS_EYE_IN / HS_K) * h * v


def proj_face(R, P, N, side=1.0):
    """Цвет лица с листа головы: вид спереди + профиль (правый бок; левый — зеркально), смесь по нормали."""
    img = R["head"]
    d = (HS_EYE_Z - P[:, 2]) / HS_K
    row = HS_EYE_ROW + np.where(d > 0, d / HS_LOW, d)
    wx = 1.0 + HS_WIDE * nsmooth((row - HS_EYE_ROW) / 130.0)
    xs = [a for a, _ in PMAP]
    ys = [b for _, b in PMAP]
    xs = [xs[0] - 400.0] + xs + [xs[-1] + 400.0]
    ys = [ys[0] - 400.0 * (ys[1] - ys[0]) / (xs[2] - xs[1])] + ys +          [ys[-1] + 400.0 * (ys[-1] - ys[-2]) / (xs[-2] - xs[-3])]
    prow = np.interp(row, xs, ys)
    wf = np.clip(-N[:, 1], 0, 1) ** 2 + 1e-3
    ws = N[:, 0] ** 2 * side * nsmooth((P[:, 1] + 0.050) / 0.025)   # профиль — только бока за лицом (иначе макияж с профиля течёт на скулы)
    c = (bilinear(img, HS_CX + eye_pull(P[:, 0] / (HS_K * wx), row), row) * wf[:, None] +
         bilinear(img, HS_PX - P[:, 1] / HS_K, prow) * ws[:, None])
    return c / (wf + ws)[:, None]


def tone(c, base, amount=0.65, shift=3.0, sat=1.0):
    """Один доминирующий тон на зону: цвет тянется к базовому, тень/свет сдвинуты по кругу на пару градусов."""
    lum = c @ LUMW
    lb = float(base @ LUMW) + 1e-4
    t = np.clip(lum / lb, 0.0, 3.0)
    tgt = base[None, :] * t[:, None]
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


def flat_uv(P, N):
    """Плоские метрические координаты для образцов ткани: по ширине — x (спереди/сзади) или y (бока), по высоте — z."""
    side = np.abs(N[:, 0]) > np.abs(N[:, 1])
    return np.where(side, P[:, 1], P[:, 0]), P[:, 2]


def hair_uv(P):
    """Для волос: u — дуга вокруг головы, v — высота."""
    return np.arctan2(P[:, 0], -(P[:, 1] - HYC)) * 0.09, P[:, 2]


def vertex_ao(mb, dist=0.10, nd=48):
    tris = []
    for ids in mb.faces:
        for k in range(1, len(ids) - 1):
            tris.append((ids[0], ids[k], ids[k + 1]))
    bvh = BVHTree.FromPolygons([tuple(c) for c in mb.co], tris, all_triangles=True)
    vn = [Vector((0, 0, 0)) for _ in mb.co]
    for fi, ids in enumerate(mb.faces):
        n = mb.fnormal(fi)
        for i in ids:
            vn[i] += n
    ga = math.pi * (3 - math.sqrt(5))
    dirs = []
    for i in range(nd):
        z = 1 - 2 * (i + 0.5) / nd
        r = math.sqrt(1 - z * z)
        dirs.append(Vector((r * math.cos(ga * i), r * math.sin(ga * i), z)))
    ao = np.ones(len(mb.co), np.float32)
    for i, p in enumerate(mb.co):
        if vn[i].length < 1e-12:
            continue
        n = vn[i].normalized()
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


def paint(tag, R, P, N, A, LUV):
    t = R["tones"]
    n = len(P)
    alpha = np.ones(n, np.float32)
    u, v = LUV[:, 0], LUV[:, 1]
    top = 0.88 + 0.12 * np.clip(N[:, 2], -1, 1)                    # свет сверху
    occ = 0.52 + 0.48 * A                                            # AO
    skin = t["skin"] * 0.5 + t["skin2"] * 0.5
    fu, fv = flat_uv(P, N)
    if tag == "face":
        c = proj_face(R, P, N)
        back = nsmooth((N[:, 1] - 0.15) / 0.4)                       # затылок (под волосами) — кожа в тени
        c = mix(c, (skin * 0.55)[None, :], back)
        under = nsmooth((1.461 - P[:, 2]) / 0.010) * nsmooth((-N[:, 2] - 0.2) / 0.4)   # под подбородком
        c = mix(c, (skin * 0.55)[None, :], under * 0.6)
        c = tone(c, skin, amount=0.30, shift=2.0)
        front = np.clip(-N[:, 1], 0, 1) * nsmooth((P[:, 2] - 1.455) / 0.01)   # на лице свет и тени уже есть в фото
        aof = A + (1.0 - A) * front
        c = c * (0.72 + 0.28 * aof)[:, None]
    elif tag.startswith("hair"):
        img = R["hair"]                        # лист волос: спереди, профиль (оба бока), сзади — смесь по нормали
        dz = (HS_EYE_Z - P[:, 2]) / HR_K
        bx, by, kb = HR_B
        cf = bilinear(img, HR_F[0] + P[:, 0] / HR_K, HR_F[1] + dz)
        cs = bilinear(img, HR_S[0] - P[:, 1] / HR_K, HR_S[1] + dz)
        cb = bilinear(img, bx - P[:, 0] / kb, by + dz)
        ws_ = []
        for cc, w in ((cf, np.clip(-N[:, 1], 0, 1) ** 2), (cs, N[:, 0] ** 2), (cb, np.clip(N[:, 1], 0, 1) ** 2)):
            # где на листе не волосы (кожа лица, фон, водолазка), этот вид почти не берём
            skn = nsmooth((((cc[:, 0] - cc[:, 1]) - (cc[:, 1] - cc[:, 2])) - 0.015) / 0.02)
            yel = nsmooth(((cc[:, 0] - cc[:, 2]) - 0.035) / 0.04)
            ws_.append(w * (0.03 + 0.97 * yel * (1 - skn)))
        w0 = 0.02
        c = (cf * ws_[0][:, None] + cs * ws_[1][:, None] + cb * ws_[2][:, None] + t["hair"][None, :] * w0) / \
            (ws_[0] + ws_[1] + ws_[2] + w0)[:, None]
        c = tone(c, t["hair"], amount=0.30, shift=2.0)
        hu, hv = hair_uv(P)
        if tag in ("hair_cur", "hair_cap"):    # пряди — вдоль колонок сетки (сверху вниз по самим волосам), а не по углу
            hu = u * (0.42 if tag == "hair_cur" else 0.50)
        det = R["hair_det"]                    # пряди всегда сверху вниз: по дуге головы, зеркальный повтор без шва
        dw = det.shape[1] - 1
        m = np.mod(hu / kb, 2 * dw)
        dx = np.where(m > dw, 2 * dw - m, m)
        # на макушке пряди идут от темени вниз по поверхности: высота — по дуге от макушки, а не по z
        r_ = np.hypot(P[:, 0], P[:, 1] - HYC)
        z_arc = 1.668 - np.arctan2(r_, P[:, 2] - 1.55) * 0.105
        z_d = P[:, 2] + (z_arc - P[:, 2]) * nsmooth((N[:, 2] - 0.20) / 0.40)
        dy = np.clip(by + (HS_EYE_Z - z_d) / HR_K - HR_DET[1], 140.0, det.shape[0] - 1.001)   # выше — пряди на листе сходятся к темени
        streak = bilinear(det[..., None].repeat(3, 2), dx, dy)[:, 0]
        c = c * (streak ** 0.9)[:, None]
        tri = lambda x: 1 - np.abs((x % 1.0) - 0.5) * 2
        if tag == "hair_cap":
            part = np.exp(-(P[:, 0] / 0.0028) ** 2) * (P[:, 1] < -0.02)       # прямой пробор
            c = c * (1 - 0.25 * part)[:, None] * (0.93 + 0.07 * nsmooth(v / 0.15))[:, None]
            cut = 0.025 * tri(u * 23 + 0.3 * np.sin(u * 11.0))                              # край — лёгкая волна
            ang = np.degrees(np.abs(np.arctan2(P[:, 0], -(P[:, 1] - HYC))))
            wisp = 0.02 + 0.10 * vnoise(u * 160.0, 0.5, 21) ** 2                             # надо лбом — тонкие пряди, как на листе
            cut = np.maximum(cut, wisp * nsmooth((55.0 - ang) / 15.0))
            # пробор посередине: спереди ниже линии волос с листа шапочки нет (под ней — лоб), край — тонкими прядями
            zt = np.interp(np.abs(P[:, 0]), HL_X, HL_Z) - 0.005 * vnoise(P[:, 0] * 450.0, 0.5, 23) ** 2
            bare = (P[:, 2] < zt) & (P[:, 1] < -0.02)
            alpha = ((v > cut) & ~bare).astype(np.float32)
        elif tag == "hair_cur":
            # концы как на листе: прямой срез, рваный мелкими прядями
            length = 0.83 + 0.17 * (0.45 * vnoise(u * 22.0, 0.5, 5) + 0.55 * vnoise(u * 95.0, 0.5, 9))
            ang = np.degrees(np.abs(np.arctan2(P[:, 0], -(P[:, 1] - HYC))))
            length = 1.0 - (1.0 - length) * nsmooth((ang - 75.0) / 30.0)   # у лица кончики ровные: за ними пусто, не просвечивать
            start = 0.10 * vnoise(u * 90.0, 3.5, 13) ** 1.5          # верх занавеса — рваными прядями поверх шапочки, без ступеньки
            alpha = ((v < length) & (v > start)).astype(np.float32)
            c = c * (1 - 0.12 * nsmooth((v - 0.55) / 0.45))[:, None]
        else:
            alpha = (np.abs(u - 0.5) * 2 < (0.95 - 0.75 * v ** 1.6)).astype(np.float32)
        aok = np.maximum(A, 0.88)            # тени уже в цвете с листа; без тёмной полосы, где занавес начинается на шапочке
        c = c * (0.72 + 0.28 * aok)[:, None]
    elif tag == "clip":
        cx_, cy_, (dx, dy), ka, kb = CLIP_REF
        cu = -CLIP_A + u * 2 * CLIP_A                                  # метры вдоль заколки / поперёк
        cv = CLIP_B - v * 2 * CLIP_B
        c = bilinear(R["hair_raw"], cx_ + cu * ka * dx + cv * kb * dy, cy_ + cu * ka * dy - cv * kb * dx)
        c = tone(c, col((0.55, 0.55, 0.58)), amount=0.35, shift=1.0, sat=0.6)
        rim = nsmooth((np.maximum(np.abs(cu) / CLIP_A, np.abs(cv) / CLIP_B) - 0.80) / 0.2)
        c = c * (1 - 0.45 * rim)[:, None] * top[:, None]
    elif tag == "clip_edge":
        c = col((0.36, 0.36, 0.39))[None, :] * (0.7 + 0.3 * np.clip(N[:, 2] * 0.5 + 0.5, 0, 1))[:, None]
    elif tag in ("neck", "inner"):
        ph = np.mod((1.452 - P[:, 2]) / STRIPE_P + 0.25, 1.0)
        stripe = nsmooth((np.abs(ph - 0.5) - 0.12) / 0.06)               # 1 — розовая полоса
        knit = tile(R["sw"]["knit"], fu, P[:, 2] * -1.0, 0.00125)
        c = col(t["stripe_dark"])[None, :] * (1 - stripe[:, None]) + col(t["pink"])[None, :] * stripe[:, None]
        c = c * (1.0 + 0.55 * knit)[:, None]
        if tag == "neck":
            c = c * (1 - 0.40 * np.clip(N[:, 1] * 1.5, 0, 1))[:, None]   # сзади — в тени волос
            c = c * (1 - 0.30 * np.clip(N[:, 2], 0, 1))[:, None]
            c = c * (0.60 + 0.40 * nsmooth((1.456 - P[:, 2]) / 0.012))[:, None]   # под подбородком тень
            c = c * (0.62 + 0.38 * nsmooth((P[:, 2] - 1.394) / 0.020))[:, None]   # плечи свитера — в тени ворота
        else:
            low = P[:, 2] < 1.030                                    # ремень и джинсы в просвете — с листа
            pb = proj_body(R, P, N, back=0.0, side=0.0)
            c[low] = pb[low]
            c = c * (0.70 + 0.30 * nsmooth((1.36 - P[:, 2]) / 0.05))[:, None]   # у ворота — тень меха
        c = c * occ[:, None] * top[:, None]
    elif tag in ("jacket", "sleeve", "hood"):
        if tag == "sleeve":
            c = proj_body(R, P, N, side=0.15)          # сбоку рукав на листе перекрыт кистью и мехом
        elif tag == "hood":
            c = proj_body(R, P, N, front=0.3, back=1.0, side=0.5)
        else:
            c = proj_body(R, P, N, side=0.35)
        c = tone(c, t["jacket"], amount=0.55, shift=3.0)
        c = c * (1.0 + 0.45 * tile(R["sw"]["denim"], fu, fv, 0.0011))[:, None]
        c = c * occ[:, None] * top[:, None]
    elif tag in ("fur", "lining"):
        fur = col(t["fur"])[None, :] * (1.0 + 0.9 * tile(R["sw"]["fur"], fu, fv, 0.0011))[:, None]
        if tag == "lining":
            pb = proj_body(R, P, N, back=0.0, side=0.3)
            c = mix(pb, fur, nsmooth((P[:, 2] - 1.12) / 0.06))
        else:
            c = fur
        c = tone(c, col(t["fur"]), amount=0.45, shift=2.0)
        c = c * occ[:, None] * top[:, None]
    elif tag == "jeans":
        c = proj_body(R, P, N, side=0.5)
        c = c * (0.55 + 0.45 * nsmooth((0.86 - P[:, 2]) / 0.06))[:, None]        # тень под курткой
        c = tone(c, t["jeans"], amount=0.5, shift=3.0)
        c = c * (1.0 + 0.40 * tile(R["sw"]["jeans"], fu, fv, 0.0012))[:, None]
        c = c * occ[:, None] * top[:, None]
    elif tag == "boot":
        c = proj_body(R, P, N, side=1.0)
        c = tone(c, t["boot"], amount=0.45, shift=2.0)
        c = c * occ[:, None] * top[:, None]
    elif tag == "sole":
        c = proj_body(R, P, N, side=1.0) * 0.85
        c = np.where((N[:, 2] < -0.6)[:, None], col((0.05, 0.05, 0.05)), c)
        c = c * occ[:, None]
    elif tag in ("hand", "thumb"):
        c = skin[None, :] * col((0.95, 0.88, 0.94))[None, :] * (0.78 + 0.18 * vnoise(P[:, 0] * 900, P[:, 2] * 900, 51))[:, None]
        c = c * (0.75 + 0.25 * nsmooth((np.abs(P[:, 0]) - 0.30) / 0.03))[:, None]      # у манжеты — тень рукава
        c = c * (0.70 + 0.30 * np.clip(-N[:, 1] * 0.5 + 0.5, 0, 1))[:, None]
        c = mix(c, col((0.14, 0.07, 0.10))[None, :], nsmooth((v - 0.86) / 0.06) * 0.8)   # тёмный лак на ногтях
        c = c * occ[:, None] * top[:, None]
    else:  # dark — изнанка, крышки
        c = np.tile(col((0.035, 0.035, 0.04)), (n, 1))
    return np.clip(c, 0, 1), alpha


def bake_atlas(mb, me_by_obj, R, ao):
    """Растеризует грани в атлас, запоминая для текселя позицию / нормаль / AO, затем красит по тегам."""
    W = H = ATLAS
    Pb = np.zeros((H, W, 3), np.float32)
    Nb = np.zeros((H, W, 3), np.float32)
    Lb = np.zeros((H, W, 2), np.float32)
    Ab = np.zeros((H, W), np.float32)
    Tb = np.full((H, W), -1, np.int32)
    tags = sorted(set(mb.ftag))
    tid = {t: i for i, t in enumerate(tags)}
    for obj_id, (me, fsel) in me_by_obj.items():
        cn = np.empty(len(me.loops) * 3, np.float32)
        me.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3)
        for pi, fi in enumerate(fsel):
            if not mb.fbake[fi]:
                continue
            ls = me.polygons[pi].loop_start
            ids = mb.faces[fi]
            t = tid[mb.ftag[fi]]
            px = np.array(mb.fpx[fi], np.float32)
            pos = np.array([mb.co[i] for i in ids], np.float32)
            nrm = cn[ls:ls + len(ids)]
            luv = np.array(mb.fluv[fi], np.float32)
            aov = ao[list(ids)][:, None]
            for k in range(1, len(ids) - 1):
                tri = (0, k, k + 1)
                (x0, y0), (x1, y1), (x2, y2) = px[tri[0]], px[tri[1]], px[tri[2]]
                den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
                if abs(den) < 1e-9:
                    continue
                xa = max(int(math.floor(min(x0, x1, x2))) - 1, 0)
                xb = min(int(math.ceil(max(x0, x1, x2))) + 1, W - 1)
                ya = max(int(math.floor(min(y0, y1, y2))) - 1, 0)
                yb = min(int(math.ceil(max(y0, y1, y2))) + 1, H - 1)
                X, Yg = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
                w0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Yg - y2)) / den
                w1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Yg - y2)) / den
                w2 = 1 - w0 - w1
                m = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
                if not m.any():
                    continue
                yy, xx = np.nonzero(m)
                wa, wb_, wc = w0[m][:, None], w1[m][:, None], w2[m][:, None]
                Pb[ya + yy, xa + xx] = pos[tri[0]] * wa + pos[tri[1]] * wb_ + pos[tri[2]] * wc
                Nb[ya + yy, xa + xx] = nrm[tri[0]] * wa + nrm[tri[1]] * wb_ + nrm[tri[2]] * wc
                Lb[ya + yy, xa + xx] = luv[tri[0]] * wa + luv[tri[1]] * wb_ + luv[tri[2]] * wc
                Ab[ya + yy, xa + xx] = (aov[tri[0]] * wa + aov[tri[1]] * wb_ + aov[tri[2]] * wc)[:, 0]
                Tb[ya + yy, xa + xx] = t
    rgb = np.zeros((H, W, 3), np.float32)
    alp = np.zeros((H, W), np.float32)
    for t, i in tid.items():
        m = Tb == i
        if not m.any():
            continue
        Nn = Nb[m]
        Nn = Nn / (np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9)
        c, a = paint(t, R, Pb[m], Nn, np.clip(Ab[m], 0, 1), Lb[m])
        rgb[m] = c
        alp[m] = a
    valid = Tb >= 0
    rgb = quantize(rgb, valid)
    full = grow(np.concatenate([rgb, alp[..., None]], 2), valid, 6)
    near = valid | (np.abs(full).sum(2) > 0)
    full = grow(full, near, 60)                     # пустые места атласа — цветом соседей
    full[..., 3] = np.where(valid, alp, (full[..., 3] > 0.5).astype(np.float32))
    return full, valid


def quantize(img, valid, k=256, iters=10):
    """Палитра 256 цветов без дизеринга (как 8-битные CLUT-текстуры PS2)."""
    X = img[valid]
    rng = np.random.default_rng(7)
    cent = X[rng.choice(len(X), k, replace=False)].copy()

    def assign(Yv):
        lab = np.empty(len(Yv), np.int32)
        for s in range(0, len(Yv), 16384):
            d = ((Yv[s:s + 16384, None, :] - cent[None]) ** 2).sum(-1)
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


def save_atlas(full):
    path = os.path.join(OUT_DIR, "margo.png")
    old = bpy.data.images.get("margo")
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new("margo", ATLAS, ATLAS, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(full[::-1]).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.alpha_mode = 'STRAIGHT'
    img.save()
    img.filepath = path
    img.reload()
    return img


def make_material(name, img, alpha):
    """Матовый материал: без бликов и металла (в Godot — свои .tres с specular 0)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = 'Linear'
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha:
            rnd = nt.nodes.new("ShaderNodeMath")
            rnd.operation = 'ROUND'
            nt.links.new(tex.outputs["Alpha"], rnd.inputs[0])
            nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
        nt.nodes.active = tex
    m.use_backface_culling = not alpha
    return m


ISL_DENS_M = {"head": 3.6, "throat": 1.2, "neck": 0.6, "hair_cap": 1.7, "hair_cur": 2.0, "hair_strand": 1.2, "clip": 2.5,
              "clip_edge": 0.3, "hood": 0.85, "hood_cap": 0.4, "torso": 1.0, "sleeve": 1.0,
              "hand": 1.3, "thumb": 1.3, "pelvis": 0.35, "legL": 0.85, "legR": 0.85, "boot": 1.1, "sole": 0.6,
              "sole_cap": 0.3, "dark": 0.3}


# =====================================================================================
def main():
    sc = get_scene()
    clear_scene(sc)
    mb = build_all()
    Y["ISL_DENS"].clear()
    Y["ISL_DENS"].update(ISL_DENS_M)
    D, pos = Y["pack_islands"](mb, size=ATLAS)
    mats = [make_material("MargoBody", None, False), make_material("MargoHair", None, True)]
    parts = {}
    for oid, name in ((0, NAME + "Mesh"), (1, NAME + "Clip")):
        parts[oid] = Y["make_object"](mb, oid, name, sc.collection, mats)
    body = parts[0][0]
    tri = lambda pred: sum(len(mb.faces[f]) - 2 for f in range(len(mb.faces)) if pred(f))
    info = {"stage": STAGE, "height": round(max(p.z for p in mb.co), 3), "tris": tri(lambda f: True),
            "head_tris": tri(lambda f: mb.fisl[f] in ("head", "throat")), "hair_tris": tri(lambda f: mb.fisl[f].startswith("hair")),
            "verts": len(mb.co), "density_px_per_m": round(D, 1)}
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import ps2_budget
    info["budget"] = ps2_budget.check(NAME, info["tris"], "character",
                                      free=info["head_tris"] + info["hair_tris"])   # голова и волосы — без лимита
    if STAGE in ("tex", "full"):
        R = prep_refs()
        ao = vertex_ao(mb)
        full, valid = bake_atlas(mb, {oid: (p[0].data, p[1]) for oid, p in parts.items()}, R, ao)
        img = save_atlas(full)
        make_material("MargoBody", img, False)
        make_material("MargoHair", img, True)
        info["atlas_fill"] = round(float(valid.mean()), 3)
        info["ao_min"] = round(float(ao.min()), 3)
    # заколка — отдельный объект, теперь Join в общий меш
    ensure_ctx(sc, [parts[0][0], parts[1][0]], body)
    bpy.ops.object.join()
    body.data.name = NAME + "Mesh"
    if STAGE == "full":
        ensure_ctx(sc)
        bpy.ops.wm.save_as_mainfile(filepath=SRC_BLEND, copy=True, relative_remap=True)
    return info


result = main()
