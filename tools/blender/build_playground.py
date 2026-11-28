# Детская площадка под окном Юрчика (YUR-49, этап 1) — одна модель на меню и на локацию.
#
# Референсы — вложения YUR-49: четыре фото площадки из окна Юрчика (осень, сверху), план и листы ассетов.
# Размеры и места сняты с фото: для каждого кадра восстановлена камера (окно на высоте 24.8 м, масштаб — машины на
# парковке и разметка мест через 2.5 м, бордюр проезда и тротуар 1.6 м), точки предметов пересчитаны на землю;
# кадры сшиты по общим предметам (заборчик, качели, клумбы) — расхождение между кадрами меньше 0.3 м.
# Что на площадке (зимой всё в снегу после метели):
#   • вдоль проезда — тротуар; у парковки он кончается, за второй клумбой — карман у проезда; на проезде — тумбы из
#     покрышек (жёлтая на зелёной);
#   • клумбы в решётчатых оградках: Г-образная у парковки — с большой туей и фонарём, Г-образная с деревом (в её угол
#     заходит резиновое покрытие), узкая с высоким деревом, за карманом — длинная с деревом; между клумбами — низкие
#     трубчатые ограждения;
#   • слева, у заднего заборчика, — две зелёные лавки боком к площадке и урна;
#   • качели: тёмная рама, стенка-скалодром, жёлтое сиденье; вплотную — домик-башня (жёлтые доски, красная крыша,
#     внизу песочница);
#   • справа площадка глубже: Г-образная лавка, песочница-беседка с плоской оцинкованной крышей, вдоль заднего края —
#     ряд вкопанных крашеных покрышек, синий столбик с покрышкой, вторые качели;
#   • за площадкой — ёлочка и туя за заборчиком, высокие деревья, тонкие деревья за лавками.
#
# Координаты — как в плане двора menu_yard_plan.py (Godot, метры): окно Юрчика в начале, фасад — плоскость x = 0,
# двор — в +x, фасад тянется вдоль z. Меню ставит модель как есть; локация — поворотом под свой дом
# (scenes/yard/playground.tscn, scenes/district/z2_home_yard.tscn).
#
# Запуск в живом Blender через Blender MCP (сначала playground_textures.py, если текстур ещё нет):
#   PG_ROOT = r"<папка проекта>"; exec(open(PG_ROOT + r"\tools\blender\build_playground.py", encoding="utf-8").read())
# Строит всё в своей сцене Playground и пишет два файла в assets/models/yard/:
#   playground.gltf       — общая часть меню и локации (до z = PG_SPLIT_Z);
#   playground_east.gltf  — продолжение за карманом (вторые качели, длинная клумба), только для меню: в локации там
#                           стоит крыло дома.
# Каждый предмет — отдельный объект со своим именем (Bench_1, Swing, Tower, Lamp_1, Tire_7, …), начало — в середине
# основания: в Godot это отдельные узлы, с каждым можно взаимодействовать. Коллизия при импорте (ps2_import.gd) — у всех,
# кроме «_nocol» (снег на асфальте, покрытие, кроны, туи, ёлочки). Предметы разложены по папкам (FOLDERS): Furniture,
# PlayEquipment, Tires, Fences, Lights, Nature, Ground; в playground_east.gltf — те же с «East» на конце. Дерево — пустышка BedTree_N / BackTree_N с кроной
# (_Crown_nocol) и невидимым стволом для коллизии (_Trunk); клумба — пустышка Bed_N с оградкой и землёй.
import bpy
import math
import os
import random
from mathutils import Vector

ROOT = globals().get("PG_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.join(ROOT, "tools", "blender")
OUT_DIR = os.path.join(ROOT, "assets", "models", "yard")
OUT = os.path.join(OUT_DIR, "playground.gltf")
OUT_EAST = os.path.join(OUT_DIR, "playground_east.gltf")
SCENE = "Playground"

# материалы, построитель, деревья — из кадра меню (тот же двор), без сборки самого кадра
MY = {"MENU_ROOT": ROOT, "MENU_NO_MAIN": True, "__name__": "menu_yard_lib"}
exec(compile(open(os.path.join(HERE, "build_menu_yard.py"), encoding="utf-8").read(), "build_menu_yard.py", "exec"), MY)
B, M, P, PL, tree3d, mat = MY["B"], MY["M"], MY["P"], MY["PL"], MY["tree3d"], MY["mat"]

# ------------------------------------------------------------------ план площадки (снято с фото, см. шапку)
SPLIT = PL["PG_SPLIT_Z"]
WALK, BAY, PAVE, BEDS = PL["PG_WALK"], PL["PG_BAY"], PL["PG_PAVE"], PL["PG_BEDS"]
BACK_FENCE = (20.9, -9.0, -2.5)                 # задний решётчатый заборчик слева: x, z от, z до
MAT = [(13.3, 15.7, -4.0, -2.9), (14.2, 15.7, -2.9, -0.1)]   # резиновое покрытие, Г-образно у первой клумбы
RAILS = [(11.95, -6.7, -5.4, "galv"), (11.95, -4.5, -3.1, "galv"), (12.1, 6.1, 16.5, "yellow")]  # x, z от, z до
BENCHES = [(15.6, -8.7, 57.0), (19.25, -8.6, 90.0)]           # (x, z, поворот): лицом во двор площадки (+z)
BIN = (17.1, -8.6)
SWING = (18.0, -7.0, -4.55)                     # рама вдоль z: x, начало, конец (конец — вплотную к домику)
TOWER = (18.7, -3.8)                            # домик-башня 1.3 × 1.3, лесенкой во двор (+z)
L_BENCH = (22.35, 7.0, 9.5, 20.1)               # угол (x, z), длинная сторона до z, короткая до x
SANDBOX = (21.45, 12.5, 1.0, 1.15)              # центр, полуширины по x и z
TIRES = [(23.7, 6.3, 14.0), (23.6, 14.7, 15.4), (23.3, 17.2, 23.6)]   # ряды вкопанных покрышек: x, z от, z до
BLUE_POST = (22.9, 16.0)
SWING2 = (21.0, 21.95)                          # вторые качели: центр, рама вдоль z
BOLLARDS = [(9.9, 3.3), (7.7, 3.9)]             # тумбы из покрышек на проезде
LAMPS = [(15.0, -11.9), (15.4, 27.4)]           # фонари: в клумбе у парковки и у длинной клумбы (свет — в кадре меню)
BUSH = (13.5, -10.2)                            # большая туя
CONIFER = (13.4, -1.6)                          # ёлочка в первой Г-клумбе
BED_TREES = [(15.0, 1.2, 9.5), (14.9, 5.1, 10.5), (13.6, 22.5, 8.0)]   # деревья в клумбах: x, z, высота
# за площадкой: (x, z, высота, вид) — «ель», «туя», «дерево», «тополь» (высокое и стройное)
BACK_TREES = [(22.1, -8.2, 2.2, "spruce"), (21.9, -5.2, 1.3, "thuja"), (23.5, -3.0, 9.5, "poplar"),
              (24.0, 5.3, 10.0, "poplar"), (18.0, -12.5, 6.5, "tree"), (19.2, -11.4, 5.5, "tree"),
              (20.5, -10.7, 6.0, "tree"), (16.4, -12.9, 5.0, "tree"), (21.7, -13.3, 10.5, "tree"),
              (25.2, 1.0, 8.5, "tree"), (25.0, 14.5, 8.0, "tree"), (24.6, 18.6, 7.0, "tree")]

# цвета краски металла и покрышек (умножают светлую текстуру); крашеное дерево — уже в цвете (WHITE)
YELLOW = (0.88, 0.68, 0.18)
GREEN = (0.24, 0.5, 0.28)
DARK_GREEN = (0.16, 0.24, 0.2)
FRAME = (0.13, 0.17, 0.16)
GALV = (0.85, 0.86, 0.86)
PALE_YELLOW = (0.86, 0.8, 0.45)
BLUE = (0.2, 0.36, 0.7)
POST_BROWN = (0.4, 0.3, 0.22)
TIRE_COLORS = [(0.9, 0.75, 0.2), (0.22, 0.4, 0.75), (0.62, 0.3, 0.6), (0.3, 0.6, 0.3), (0.82, 0.25, 0.2),
               (0.92, 0.5, 0.2)]
HOLD_COLORS = [(0.85, 0.2, 0.2), (0.95, 0.8, 0.2), (0.3, 0.7, 0.3), (0.92, 0.92, 0.9), (0.25, 0.45, 0.85)]
WHITE = (1.0, 1.0, 1.0)
UP = Vector((0.0, 1.0, 0.0))


class F:
    """Своя система координат предмета: начало (ox, oz) на земле, поворот yaw° вокруг Y (как rotation.y в Godot).
    Перед предмета — локальный −x."""
    def __init__(self, ox, oz, yaw=0.0, oy=0.0):
        a = math.radians(yaw)
        self.o = Vector((ox, oy, oz))
        self.c, self.s = math.cos(a), math.sin(a)

    def p(self, x, y, z):
        return Vector((self.o.x + x * self.c + z * self.s, self.o.y + y, self.o.z - x * self.s + z * self.c))

    def d(self, v):
        """Поворот направления."""
        return Vector((v[0] * self.c + v[2] * self.s, v[1], -v[0] * self.s + v[2] * self.c))


ID = F(0.0, 0.0)


def _normal(pts):
    n = Vector((0.0, 0.0, 0.0))
    for i, a in enumerate(pts):
        b2 = pts[(i + 1) % len(pts)]
        n.x += (a.y - b2.y) * (a.z + b2.z)
        n.y += (a.z - b2.z) * (a.x + b2.x)
        n.z += (a.x - b2.x) * (a.y + b2.y)
    return n.normalized() if n.length > 1e-9 else n


def _planar(pts, s):
    n = _normal(pts)
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    if ay >= ax and ay >= az:
        return [(p.x / s, -p.z / s) for p in pts]
    if ax >= az:
        return [(-p.z / s if n.x > 0 else p.z / s, p.y / s) for p in pts]
    return [(p.x / s if n.z > 0 else -p.x / s, p.y / s) for p in pts]


def face(b, f, pts, m, c, out=None, uvs=None, s=1.0):
    """Многоугольник по локальным точкам; out — куда (локально) должна смотреть лицевая сторона — порядок развернётся
    сам. UV — по мировым точкам: у соседних граней и повёрнутых предметов текстура не рвётся."""
    pts = [f.p(*p) for p in pts]
    if out is not None and _normal(pts).dot(f.d(out)) < 0:
        pts = pts[::-1]
        if uvs is not None:
            uvs = uvs[::-1]
    if uvs is None:
        uvs = _planar(pts, s)
    b.cur = c
    b.gquad([tuple(p) for p in pts], uvs, m)


def box(b, f, x0, x1, y0, y1, z0, z1, m, c, snow=True, s=1.0, skip=("down",), top=None):
    """Коробка в локальных координатах; верх — снег (если snow), низ по умолчанию не нужен."""
    sides = {
        "+x": ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (1, 0, 0)),
        "-x": ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
        "+z": ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
        "-z": ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0, 0, -1)),
        "up": ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (0, 1, 0)),
        "down": ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
    }
    for k, (pts, out) in sides.items():
        if k in skip:
            continue
        if k == "up" and (snow or top):
            face(b, f, pts, top or M["snow"], WHITE, out, s=s)
        else:
            face(b, f, pts, m, c, out, s=s)


def tube(b, f, a, z, r, m, c, segs=6):
    """Труба от точки a до z (локально)."""
    b.cur = c
    b.cyl(P(*f.p(*a)), P(*f.p(*z)), r, r, m, segs=segs)


def snow_ridge(b, f, a, z, r, t=0.05):
    """Снежный валик поверх горизонтальной трубы/бруса a → z (локально)."""
    a, z = f.p(*a), f.p(*z)
    d = (z - a).normalized()
    side = d.cross(UP)
    if side.length < 1e-3:
        return
    side.normalize()
    q = [(p + side * r * 1.05 + UP * r * 0.3, p + UP * (r + t), p - side * r * 1.05 + UP * r * 0.3) for p in (a, z)]
    for (i, j) in ((0, 1), (1, 2)):
        face(b, ID, [q[0][i], q[1][i], q[1][j], q[0][j]], M["snow"], WHITE, out=UP + (side if i == 0 else -side) * 0.5,
             uvs=[(0, 0), (1, 0), (1, 0.3), (0, 0.3)])


def torus(b, c, axis, e1, R, rw, rh, ph0, ph1, nph, nth, color, m):
    """Покрышка: тор вокруг оси axis (e1 ⟂ axis), дуга от ph0 до ph1 (рад). Грани, смотрящие вверх, — в снегу."""
    c, axis, e1 = Vector(c), Vector(axis), Vector(e1)
    e2 = axis.cross(e1)
    def pt(ph, th):
        e = e1 * math.cos(ph) + e2 * math.sin(ph)
        return c + e * (R + rw * math.cos(th)) + axis * rh * math.sin(th), (e * math.cos(th) / rw + axis * math.sin(th) / rh).normalized()
    for i in range(nph):
        a0 = ph0 + (ph1 - ph0) * i / nph
        a1 = ph0 + (ph1 - ph0) * (i + 1) / nph
        for j in range(nth):
            t0, t1 = 2 * math.pi * j / nth, 2 * math.pi * (j + 1) / nth
            q = [pt(a0, t0), pt(a1, t0), pt(a1, t1), pt(a0, t1)]
            n = (q[0][1] + q[1][1] + q[2][1] + q[3][1]).normalized()
            snowy = n.y > 0.55
            u0, u1 = i / nph * 3, (i + 1) / nph * 3
            face(b, ID, [p for p, _ in q], M["snow"] if snowy else m, WHITE if snowy else color, out=n,
                 uvs=[(u0, j / nth), (u1, j / nth), (u1, (j + 1) / nth), (u0, (j + 1) / nth)])


def lathe(b, cx, cz, prof, segs, m_side, c_side, snow_y=0.5, jitter=None, uv_s=1.0):
    """Тело вращения по профилю [(радиус, высота)] снизу вверх; грани круче snow_y по нормали — в снегу.
    jitter = (random, доля) — бугристый край (туя, ёлка)."""
    k_r = [[1.0] * segs for _ in prof]
    if jitter:
        jr, amt = jitter
        k_r = [[1.0 + jr.uniform(-amt, amt) for _ in range(segs)] for _ in prof]
    for k in range(len(prof) - 1):
        (r0, y0), (r1, y1) = prof[k], prof[k + 1]
        for i in range(segs):
            i1 = (i + 1) % segs
            a0, a1 = 2 * math.pi * i / segs, 2 * math.pi * (i + 1) / segs
            ra0, ra1 = r0 * k_r[k][i], r0 * k_r[k][i1]
            rb0, rb1 = r1 * k_r[k + 1][i], r1 * k_r[k + 1][i1]
            pts = [Vector((cx + ra0 * math.cos(a0), y0, cz + ra0 * math.sin(a0))), Vector((cx + ra1 * math.cos(a1), y0, cz + ra1 * math.sin(a1))),
                   Vector((cx + rb1 * math.cos(a1), y1, cz + rb1 * math.sin(a1))), Vector((cx + rb0 * math.cos(a0), y1, cz + rb0 * math.sin(a0)))]
            mid = sum(pts, Vector()) / 4
            out = (mid - Vector((cx, (y0 + y1) / 2 - 0.3, cz))).normalized()
            n = _normal(pts)
            if n.dot(out) < 0:
                n = -n
            snowy = n.y > snow_y
            uvs = [(i / segs * 4 * uv_s, y0 * uv_s), ((i + 1) / segs * 4 * uv_s, y0 * uv_s),
                   ((i + 1) / segs * 4 * uv_s, y1 * uv_s), (i / segs * 4 * uv_s, y1 * uv_s)]
            if r1 < 1e-4:
                pts, uvs = pts[:3], uvs[:3]
            face(b, ID, pts, M["snow"] if snowy else m_side, WHITE if snowy else c_side, out=out,
                 uvs=None if snowy else uvs)


# ------------------------------------------------------------------ предметы площадки
def bench(b, f, length=1.8):
    """Зелёная лавка: сиденье и спинка из крашеных досок на тёмно-зелёных гнутых ножках. Лицом в −x."""
    hl = length / 2
    for z in (-hl + 0.15, hl - 0.15):
        tube(b, f, (-0.2, 0.0, z), (-0.2, 0.42, z), 0.025, M["pg_metal"], DARK_GREEN, segs=4)
        tube(b, f, (0.18, 0.0, z), (0.2, 0.42, z), 0.025, M["pg_metal"], DARK_GREEN, segs=4)
        tube(b, f, (-0.22, 0.4, z), (0.22, 0.4, z), 0.02, M["pg_metal"], DARK_GREEN, segs=4)
        tube(b, f, (0.2, 0.42, z), (0.28, 0.88, z), 0.02, M["pg_metal"], DARK_GREEN, segs=4)
    for i in range(3):
        x0 = -0.24 + i * 0.16
        box(b, f, x0, x0 + 0.13, 0.42, 0.46, -hl, hl, M["pg_wood_green"], WHITE, s=0.8)
    for i in range(3):
        y0 = 0.52 + i * 0.13
        x = 0.21 + (y0 - 0.42) * 0.17
        box(b, f, x, x + 0.035, y0, y0 + 0.1, -hl, hl, M["pg_wood_green"], WHITE, s=0.8)


def l_bench(b):
    """Г-образная лавка без спинки: доски сиденья на тёмно-зелёных брусках-ножках."""
    x, z, z1, x1 = L_BENCH
    runs = [(x - 0.2, x + 0.2, z - 0.2, z1), (x1, x + 0.2, z - 0.2, z + 0.2)]
    for (x0, xa, z0, za) in runs:
        alongz = (za - z0) > (xa - x0)
        n = 4
        for i in range(n):
            if alongz:
                zz = z0 + 0.15 + (za - z0 - 0.3) * (i / (n - 1))
                box(b, ID, x0 + 0.05, xa - 0.05, 0.0, 0.4, zz - 0.04, zz + 0.04, M["pg_metal"], DARK_GREEN, snow=False)
            else:
                xx = x0 + 0.15 + (xa - x0 - 0.3) * (i / (n - 1))
                box(b, ID, xx - 0.04, xx + 0.04, 0.0, 0.4, z0 + 0.05, za - 0.05, M["pg_metal"], DARK_GREEN, snow=False)
        for i in range(3):
            if alongz:
                a = x0 + i * 0.135
                box(b, ID, a, a + 0.12, 0.4, 0.45, z0, za, M["pg_wood_green"], WHITE, s=0.8)
            else:
                a = z0 + i * 0.135
                box(b, ID, x0, xa - 0.4, 0.4, 0.45, a, a + 0.12, M["pg_wood_green"], WHITE, s=0.8)


def litter_bin(b):
    """Урна — бетонная ваза на ножке, сверху снег."""
    x, z = BIN
    lathe(b, x, z, [(0.16, 0.0), (0.12, 0.12), (0.2, 0.22), (0.27, 0.5), (0.28, 0.6)], 8, M["plaster"], (0.62, 0.62, 0.6),
          snow_y=0.8)
    face(b, ID, [(x + 0.26 * math.cos(a), 0.56, z + 0.26 * math.sin(a)) for a in [2 * math.pi * i / 8 for i in range(8)]],
         M["snow"], WHITE, out=(0, 1, 0))


def tower(b):
    """Домик-башня 1.3 × 1.3: жёлтые доски, площадка на 1 м, перила, красная двускатная крыша, лесенка во двор,
    под домиком — песочница."""
    x, z = TOWER
    f = F(x, z, 90.0)                       # лицом (−x) — во двор, к Г-лавке
    h = 0.65
    fl = 1.0
    wy = M["pg_wood_yellow"]
    for (px, pz) in ((-h, -h), (h, -h), (-h, h), (h, h)):
        box(b, f, px - 0.05, px + 0.05, 0.0, 2.15, pz - 0.05, pz + 0.05, wy, WHITE, s=0.8)
    for (a, c2, e, g) in ((-h, h, -h, -h + 0.05), (-h, h, h - 0.05, h), (-h, -h + 0.05, -h, h), (h - 0.05, h, -h, h)):
        box(b, f, a, c2, 0.0, 0.22, e, g, wy, WHITE, s=0.8)                    # борт песочницы
    face(b, f, [(-h, 0.12, -h), (h, 0.12, -h), (h, 0.12, h), (-h, 0.12, h)], M["snow"], WHITE, out=(0, 1, 0))
    box(b, f, -h, h, fl, fl + 0.06, -h, h, wy, WHITE, s=0.8)                    # пол площадки
    box(b, f, -h, h, fl - 0.18, fl, -h, -h + 0.03, wy, WHITE, snow=False)
    box(b, f, -h, h, fl - 0.18, fl, h - 0.03, h, wy, WHITE, snow=False)
    top = fl + 1.05
    win = (fl + 0.4, fl + 0.8)
    for side in ("+x", "-z", "+z"):          # стены: зад и бока — доски, в каждой окно
        def wall(a0, a1, y0, y1):
            if side == "+x":
                box(b, f, h - 0.04, h, y0, y1, a0, a1, wy, WHITE, s=0.8)
            else:
                zz = -h if side == "-z" else h - 0.04
                box(b, f, a0, a1, y0, y1, zz, zz + 0.04, wy, WHITE, s=0.8)
        wall(-h, h, fl + 0.06, win[0])
        wall(-h, h, win[1], top)
        wall(-h, -0.25, win[0], win[1])
        wall(0.25, h, win[0], win[1])
    rail_y = fl + 0.6                        # перед: перила с балясинами, проход к лесенке
    for (z0, z1) in ((-h, -0.22), (0.22, h)):
        box(b, f, -h, -h + 0.05, rail_y, rail_y + 0.06, z0, z1, wy, WHITE, s=0.8)
        zz = z0 + 0.06
        while zz < z1 - 0.05:
            box(b, f, -h + 0.005, -h + 0.045, fl + 0.06, rail_y, zz, zz + 0.04, wy, WHITE, snow=False)
            zz += 0.12
    box(b, f, -h, -h + 0.05, top - 0.12, top, -h, h, wy, WHITE, s=0.8)
    e = 0.82                                 # крыша: конёк от входа назад, скаты на бока
    y0, y1 = top + 0.1, top + 0.72
    for sg in (-1, 1):
        pts = [(-e, y0, sg * e), (e, y0, sg * e), (e, y1, 0.0), (-e, y1, 0.0)]
        face(b, f, pts, M["pg_roof_red"], WHITE, out=(0, 1, sg * 0.8), s=0.8)
        face(b, f, pts, M["pg_roof_red"], (0.7, 0.7, 0.7), out=(0, -1, -sg * 0.8), s=0.8)
        k = 0.82                             # снег на скате — до кромки не доходит, красный край видно
        sp = [(-e + 0.06, y0 + (y1 - y0) * (1 - k) + 0.04, sg * e * k), (e - 0.06, y0 + (y1 - y0) * (1 - k) + 0.04, sg * e * k),
              (e - 0.06, y1 + 0.05, 0.0), (-e + 0.06, y1 + 0.05, 0.0)]
        face(b, f, sp, M["snow"], WHITE, out=(0, 1, sg * 0.8), s=0.7)
    for sx in (-h, h):
        for o in (1, -1):
            face(b, f, [(sx, top, -h), (sx, top, h), (sx, y1 - 0.08, 0.0)], wy, WHITE, out=(o, 0, 0), s=0.8)
    box(b, f, -h, h, top, top + 0.12, -h, -h + 0.04, wy, WHITE, snow=False)
    box(b, f, -h, h, top, top + 0.12, h - 0.04, h, wy, WHITE, snow=False)
    lx0, lx1 = -h - 0.85, -h                 # лесенка
    for zz in (-0.2, 0.2):
        tube(b, f, (lx0, 0.0, zz), (lx1, fl + 0.06, zz), 0.035, M["pg_metal"], YELLOW, segs=5)
        tube(b, f, (lx1 - 0.05, fl + 0.06, zz), (lx1 - 0.05, fl + 0.85, zz), 0.03, M["pg_metal"], YELLOW, segs=5)
    for k in range(1, 5):
        t = k / 5
        xr, yr = lx0 + (lx1 - lx0) * t, (fl + 0.06) * t
        box(b, f, xr - 0.06, xr + 0.06, yr - 0.03, yr, -0.2, 0.2, wy, WHITE, s=0.6)


def swing(b):
    """Качели: тёмная рама на А-стойках вдоль z; в первом пролёте — стенка-скалодром с цветными зацепами,
    во втором — жёлтое сиденье на цепях. Второй конец рамы — вплотную к домику."""
    x, z0, z1 = SWING
    f = F(x, 0.0)
    pm = M["pg_metal"]
    H = 2.3
    for zz in (z0, z1):
        tube(b, f, (-0.75, 0.0, zz), (0.0, H, zz), 0.045, pm, FRAME)
        tube(b, f, (0.75, 0.0, zz), (0.0, H, zz), 0.045, pm, FRAME)
        tube(b, f, (-0.45, 0.8, zz), (0.45, 0.8, zz), 0.03, pm, FRAME, segs=5)
    tube(b, f, (0.0, H, z0 - 0.08), (0.0, H, z1 + 0.08), 0.05, pm, FRAME)
    snow_ridge(b, f, (0.0, H, z0 - 0.08), (0.0, H, z1 + 0.08), 0.05)
    pz = z0 + 1.0                            # стойка между скалодромом и качелями
    tube(b, f, (0.0, 0.0, pz), (0.0, H, pz), 0.04, pm, FRAME)
    za, zb = z0 + 0.12, pz - 0.08
    box(b, f, -0.03, 0.03, 0.22, 1.92, za, zb, M["pg_climb"], WHITE, s=1.7)
    r = random.Random(49)
    for k in range(10):
        hy = 0.38 + (k // 2) * 0.32 + r.uniform(-0.05, 0.05)
        hz = za + 0.2 + (k % 2) * ((zb - za) - 0.4) + r.uniform(-0.08, 0.08)
        c = HOLD_COLORS[r.randrange(len(HOLD_COLORS))]
        for sx in (-1, 1):
            box(b, f, sx * 0.03, sx * 0.075, hy, hy + 0.07, hz - 0.05, hz + 0.05, pm, c, snow=False,
                skip=("down", "+x" if sx < 0 else "-x"))
    sz = (pz + z1) / 2                       # сиденье на цепях
    for dz in (-0.22, 0.22):
        tube(b, f, (0.0, H - 0.03, sz + dz), (0.0, 0.46, sz + dz * 0.92), 0.008, M["dark"], WHITE, segs=3)
    box(b, f, -0.13, 0.13, 0.41, 0.46, sz - 0.23, sz + 0.23, pm, YELLOW, s=0.5)
    box(b, f, 0.1, 0.13, 0.46, 0.6, sz - 0.23, sz + 0.23, pm, YELLOW, snow=False)


def swing2(b):
    """Вторые качели в глубине справа: зелёные стойки с подкосами, деревянное сиденье на цепях."""
    x, z = SWING2
    f = F(x, z)
    pm = M["pg_metal"]
    H = 2.1
    for zz in (-0.95, 0.95):
        tube(b, f, (0.0, 0.0, zz), (0.0, H, zz), 0.045, pm, GREEN)
        tube(b, f, (-0.55, 0.0, zz), (0.0, 1.3, zz), 0.03, pm, GREEN, segs=5)
        tube(b, f, (0.55, 0.0, zz), (0.0, 1.3, zz), 0.03, pm, GREEN, segs=5)
    tube(b, f, (0.0, H, -1.0), (0.0, H, 1.0), 0.045, pm, GREEN)
    snow_ridge(b, f, (0.0, H, -1.0), (0.0, H, 1.0), 0.045)
    for dz in (-0.22, 0.22):
        tube(b, f, (0.0, H - 0.03, dz), (0.0, 0.48, dz * 0.92), 0.008, M["dark"], WHITE, segs=3)
    box(b, f, -0.12, 0.12, 0.44, 0.48, -0.25, 0.25, M["pg_wood_yellow"], (0.75, 0.68, 0.6), s=0.5)


def sandbox(b):
    """Песочница-беседка 2.0 × 2.3: зелёные дощатые борта, жёлтые сиденья по краю, стойки, плоская оцинкованная
    крыша с наклоном к дому, внутри — снег вместо песка."""
    x, z, hx, hz = SANDBOX
    f = F(x, z)
    wg, wy = M["pg_wood_green"], M["pg_wood_yellow"]
    for (a, c2, e, g) in ((-hx, hx, -hz, -hz + 0.05), (-hx, hx, hz - 0.05, hz), (-hx, -hx + 0.05, -hz, hz), (hx - 0.05, hx, -hz, hz)):
        box(b, f, a, c2, 0.0, 0.45, e, g, wg, WHITE, snow=False, s=0.8)
    for (a, c2, e, g) in ((-hx, hx, -hz, -hz + 0.22), (-hx, hx, hz - 0.22, hz), (-hx, -hx + 0.22, -hz + 0.22, hz - 0.22),
                          (hx - 0.22, hx, -hz + 0.22, hz - 0.22)):
        box(b, f, a, c2, 0.45, 0.49, e, g, wy, WHITE, s=0.8)
    face(b, f, [(-hx + 0.05, 0.3, -hz + 0.05), (hx - 0.05, 0.3, -hz + 0.05), (hx - 0.05, 0.3, hz - 0.05), (-hx + 0.05, 0.3, hz - 0.05)],
         M["snow"], WHITE, out=(0, 1, 0))
    ya, yb = 1.95, 2.1
    for (px, pz) in ((-hx + 0.05, -hz + 0.05), (hx - 0.05, -hz + 0.05), (-hx + 0.05, hz - 0.05), (hx - 0.05, hz - 0.05)):
        ytop = ya if px < 0 else yb
        box(b, f, px - 0.045, px + 0.045, 0.0, 0.49, pz - 0.045, pz + 0.045, wg, WHITE, snow=False)
        box(b, f, px - 0.045, px + 0.045, 0.49, ytop, pz - 0.045, pz + 0.045, wy, WHITE, snow=False)
    for zz in (-hz + 0.05, hz - 0.05):
        tube(b, f, (-hx, ya - 0.04, zz), (hx, yb - 0.04, zz), 0.035, M["pg_metal"], GREEN, segs=4)
    ex, ez = hx + 0.25, hz + 0.2
    face(b, f, [(-ex, ya, -ez), (-ex, ya, ez), (ex, yb, ez), (ex, yb, -ez)], M["pg_roof"], WHITE, out=(-0.08, -1, 0), s=1.0)
    face(b, f, [(-ex, ya + 0.03, -ez), (-ex, ya + 0.03, ez), (ex, yb + 0.03, ez), (ex, yb + 0.03, -ez)], M["pg_roof"], WHITE,
         out=(-0.08, 1, 0), s=1.0)
    k = 0.08
    face(b, f, [(-ex + k, ya + 0.1, -ez + k), (-ex + k, ya + 0.1, ez - k), (ex - k, yb + 0.1, ez - k), (ex - k, yb + 0.1, -ez + k)],
         M["snow"], WHITE, out=(-0.08, 1, 0), s=1.0)
    for (a, b2, s2) in (((-ex, ya, -ez), (ex, yb, -ez), -1), ((-ex, ya, ez), (ex, yb, ez), 1)):
        face(b, f, [a, b2, (b2[0], b2[1] + 0.1, b2[2] - s2 * k), (a[0], a[1] + 0.1, a[2] - s2 * k)], M["snow"], WHITE,
             out=(0, 0.3, s2))
    face(b, f, [(-ex, ya, ez), (-ex, ya, -ez), (-ex + k, ya + 0.1, -ez + k), (-ex + k, ya + 0.1, ez - k)], M["snow"], WHITE, out=(-1, 0.3, 0))
    face(b, f, [(ex, yb, -ez), (ex, yb, ez), (ex - k, yb + 0.1, ez - k), (ex - k, yb + 0.1, -ez + k)], M["snow"], WHITE, out=(1, 0.3, 0))


def lattice_run(b, xa, za, xb, zb, H=0.5):
    """Отрезок решётчатой оградки: рейки — альфа-текстурой на двусторонней грани, бруски через ~1.3 м."""
    L = math.hypot(xb - xa, zb - za)
    face(b, ID, [(xa, 0.0, za), (xb, 0.0, zb), (xb, H, zb), (xa, H, za)], M["pg_lattice"], WHITE,
         uvs=[(0, 0), (L, 0), (L, 1), (0, 1)])
    k = max(1, round(L / 1.3))
    for j in range(k + 1):
        t = j / k
        px, pz = xa + (xb - xa) * t, za + (zb - za) * t
        box(b, ID, px - 0.04, px + 0.04, 0.0, H + 0.08, pz - 0.04, pz + 0.04, M["pg_metal"], POST_BROWN, s=0.5)


def bed_fence(b, poly):
    n = len(poly)
    for i in range(n):
        (xa, za), (xb, zb) = poly[i], poly[(i + 1) % n]
        lattice_run(b, xa, za, xb, zb)


def bed_soil(bt, poly):
    """Земля клумбы под снегом — чуть выше асфальта."""
    face(bt, ID, [(px, 0.12, pz) for (px, pz) in poly], M["snow"], WHITE, out=(0, 1, 0), s=1.5)


def thuja(bt, x, z, r, scale=1.0):
    """Туя: главный ком и два боковых, бугристые, снег на верхних гранях."""
    s = scale
    prof = [(0.75 * s, 0.05), (1.25 * s, 0.4 * s), (1.4 * s, 0.9 * s), (1.3 * s, 1.4 * s), (0.95 * s, 1.85 * s), (0.45 * s, 2.15 * s), (0.0, 2.3 * s)]
    lathe(bt, x, z, prof, 12, M["pg_thuja"], WHITE, snow_y=0.6, jitter=(r, 0.14), uv_s=1.2)
    for (dx, dz, k) in ((0.7, 0.8, 0.55), (-0.6, -0.9, 0.5)):
        pr = [(a * k, y * k) for (a, y) in prof]
        lathe(bt, x + dx * s, z + dz * s, pr, 9, M["pg_thuja"], WHITE, snow_y=0.6, jitter=(r, 0.15), uv_s=1.2)


def spruce(bt, x, z, h, r):
    """Ёлочка: три яруса конусом, снег на ярусах."""
    lathe(bt, x, z, [(0.06, 0.0), (0.06, h * 0.15)], 5, M["bark"], WHITE, snow_y=2.0)
    for (y0, rr) in ((0.15, 0.55), (0.42, 0.42), (0.66, 0.28)):
        prof = [(0.05, h * y0), (h * rr * 0.75, h * (y0 + 0.02)), (h * rr * 0.3, h * (y0 + 0.28)), (0.0, h * (y0 + 0.34))]
        lathe(bt, x, z, prof, 8, M["pg_thuja"], (0.8, 0.95, 0.85), snow_y=0.45, jitter=(r, 0.12), uv_s=1.5)


def trunk_col(b, x, z, h, poplar=False):
    """Ствол для коллизии: тонкий шестигранник внутри настоящего ствола (его не видно)."""
    rad = h * (0.018 if poplar else 0.024) * 0.7
    b.cur = WHITE
    b.cyl(P(x, 0.0, z), P(x, 2.2, z), rad, rad, M["bark"], segs=5)


def rubber_mat(bg):
    for (x0, x1, z0, z1) in MAT:
        face(bg, ID, [(x0, 0.035, z1), (x1, 0.035, z1), (x1, 0.035, z0), (x0, 0.035, z0)], M["pg_mat"], WHITE, out=(0, 1, 0), s=2.0)


def rail(b, x, z0, z1, kind):
    """Низкое трубчатое ограждение вдоль тротуара: стойки через ~1.4 м, верхняя труба на 0.45 м, снег сверху."""
    c = GALV if kind == "galv" else PALE_YELLOW
    f = F(x, 0.0)
    H = 0.45
    n = max(1, round((z1 - z0) / 1.4))
    for i in range(n + 1):
        zz = z0 + (z1 - z0) * i / n
        tube(b, f, (0.0, 0.0, zz), (0.0, H, zz), 0.025, M["pg_metal"], c, segs=5)
    tube(b, f, (0.0, H, z0), (0.0, H, z1), 0.025, M["pg_metal"], c, segs=5)
    snow_ridge(b, f, (0.0, H, z0), (0.0, H, z1), 0.025, 0.03)
    if kind == "galv":                       # низ крайней стойки выкрашен жёлтым (видно на фото)
        tube(b, f, (0.0, 0.0, z0), (0.0, 0.2, z0), 0.03, M["pg_metal"], YELLOW, segs=5)


def tire_rows(b_of):
    r = random.Random(7)
    i = 0
    for (x, z0, z1) in TIRES:
        z = z0
        while z <= z1 + 1e-6:
            c = TIRE_COLORS[i % len(TIRE_COLORS)]
            torus(b_of(z), (x + r.uniform(-0.05, 0.05), 0.02, z), (1, 0, 0), (0, 0, 1), 0.27, 0.07, 0.1,
                  math.radians(-12), math.radians(192), 8, 6, c, M["pg_tire"])
            z += 0.72
            i += 1


def blue_post(b):
    """Синий столбик и зелёная покрышка, лежащая рядом."""
    x, z = BLUE_POST
    tube(b, ID, (x, 0.0, z), (x, 1.0, z), 0.05, M["pg_metal"], BLUE, segs=6)
    face(b, ID, [(x + 0.05 * math.cos(a), 1.01, z + 0.05 * math.sin(a)) for a in [2 * math.pi * i / 6 for i in range(6)]],
         M["snow"], WHITE, out=(0, 1, 0))
    torus(b, (x - 0.1, 0.1, z + 0.45), (0, 1, 0), (1, 0, 0), 0.27, 0.08, 0.1, 0.0, 2 * math.pi, 10, 6, GREEN, M["pg_tire"])


def bollard(b, x, z):
    """Тумба на проезде: зелёная покрышка, на ней жёлтая, в середине столбик."""
    torus(b, (x, 0.1, z), (0, 1, 0), (1, 0, 0), 0.25, 0.12, 0.1, 0.0, 2 * math.pi, 10, 6, (0.3, 0.55, 0.32), M["pg_tire"])
    torus(b, (x, 0.3, z), (0, 1, 0), (1, 0, 0), 0.25, 0.12, 0.1, 0.0, 2 * math.pi, 10, 6, (0.9, 0.76, 0.2), M["pg_tire"])
    face(b, ID, [(x + 0.2 * math.cos(a), 0.34, z + 0.2 * math.sin(a)) for a in [2 * math.pi * i / 8 for i in range(8)]],
         M["snow"], WHITE, out=(0, 1, 0))
    tube(b, ID, (x, 0.0, z), (x, 0.75, z), 0.045, M["pg_metal"], (0.55, 0.55, 0.55))
    face(b, ID, [(x + 0.05 * math.cos(a), 0.76, z + 0.05 * math.sin(a)) for a in [2 * math.pi * i / 6 for i in range(6)]],
         M["snow"], WHITE, out=(0, 1, 0))


def lamp(b, x, z):
    """Фонарь: серая стойка 6.3 м, рожок к проезду (−x) 1.6 м, плафон снизу светится."""
    b.cur = (0.55, 0.56, 0.56)
    b.cyl(P(x, 0.0, z), P(x, 6.3, z), 0.11, 0.07, M["pg_metal"], segs=6)
    b.cyl(P(x, 6.2, z), P(x - 1.6, 6.45, z), 0.04, 0.04, M["pg_metal"], segs=4)
    b.cur = WHITE
    b.gbox(x - 1.85, x - 1.35, 6.1, 6.3, z - 0.14, z + 0.14,
           {"down": M["lamp_o"], "up": M["snow"], "+x": M["dark"], "-x": M["dark"], "+z": M["dark"], "-z": M["dark"]})


def ground(b_of):
    """Снег на асфальте: тротуар, площадка, карман у проезда; бордюры проезда и кармана, поребрик тротуара."""
    def parts(z0, z1):
        return [(za, zb) for (za, zb) in ((z0, min(z1, SPLIT)), (max(z0, SPLIT), z1)) if zb - za > 1e-3]

    def quad(x0, x1, z0, z1, y=0.02):
        for (za, zb) in parts(z0, z1):
            face(b_of(za + 0.01), ID, [(x0, y, zb), (x1, y, zb), (x1, y, za), (x0, y, za)], M["pg_pad"], WHITE,
                 out=(0, 1, 0), s=4.0)

    def kerb(x0, x1, z0, z1, h=0.15):
        for (za, zb) in parts(z0, z1):
            box(b_of(za + 0.01), ID, x0, x1, 0.0, h, za, zb, M["plaster"], (0.78, 0.78, 0.76))

    for r in WALK + PAVE:
        quad(*r)
    quad(*BAY, y=0.005)
    bx0, bx1, bz0, bz1 = BAY
    for (x0, x1, z0, z1) in WALK:            # бордюр проезда
        kerb(x0 - 0.15, x0, z0, z1)
    kerb(bx0, bx1, bz0 - 0.15, bz0)          # карман: бока и дальний край
    kerb(bx0, bx1, bz1, bz1 + 0.15)
    kerb(bx1 - 0.12, bx1, bz0, bz1)
    kerb(10.25, 15.2, WALK[0][2] - 0.15, WALK[0][2])          # торец у парковки
    # поребрик тротуара — там, где вдоль тротуара нет оградки клумбы
    for (za, zb) in ((-6.7, -2.9), (2.25, 3.8), (6.0, bz0), (bz1, 18.7), (27.0, WALK[1][3])):
        kerb(11.94, 12.06, za, zb, h=0.06)


# ------------------------------------------------------------------ сборка
def materials():
    MY["materials"]()
    for name, tex, rough in (("PgWoodYellow", "pg_wood_yellow", 0.8), ("PgWoodGreen", "pg_wood_green", 0.8),
                             ("PgMetal", "pg_metal", 0.55), ("PgClimb", "pg_climb", 0.7), ("PgTire", "pg_tire", 0.85),
                             ("PgMat", "pg_mat", 0.95), ("PgPad", "pg_pad", 0.9), ("PgThuja", "pg_thuja", 0.9)):
        M[tex] = mat(name, tex, rough=rough)
    M["pg_roof"] = MY["two_sided"](mat("PgRoof", "pg_roof", rough=0.5))
    M["pg_roof_red"] = MY["two_sided"](mat("PgRoofRed", "pg_roof_red", rough=0.6))
    M["pg_lattice"] = MY["amat"]("PgLattice", "pg_lattice")


def export(obs, path):
    for ob in bpy.context.scene.objects:
        ob.select_set(ob in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_format='GLTF_SEPARATE', export_apply=True, export_yup=True,
                              export_vertex_color='ACTIVE', export_animations=False)


class Parts:
    """Каждый предмет — свой объект (своя модель в Godot, с ним можно взаимодействовать отдельно).
    part: core — общая часть меню и локации, east — продолжение за карманом (только меню).
    group: имя пустышки-родителя (дерево = крона без коллизии + ствол с коллизией; клумба = оградка + земля)."""
    def __init__(self):
        self.items = []
        self.names = set()

    def new(self, name, z=None, group=None):
        assert name not in self.names, name
        self.names.add(name)
        b = B()
        self.items.append((name, b, "core" if z is None or z < SPLIT else "east", group))
        return b

    def counter(self, prefix, suffix=""):
        n = [0]

        def nxt(z):
            n[0] += 1
            return self.new("%s_%d%s" % (prefix, n[0], suffix), z)
        return nxt


# папки в иерархии: (папка, начала имён предметов) — первая подходящая
FOLDERS = [("Furniture", ("Bench_", "LBench", "Bin")),                          # лавки, урна
           ("PlayEquipment", ("Swing", "Tower", "Gazebo", "BluePost")),        # качели, домик, беседка-песочница
           ("Tires", ("Tire_",)),                                              # вкопанные покрышки
           ("Fences", ("Rail_", "BackFence", "Bollard_")),                     # перила, заборчик, тумбы на проезде
           ("Lights", ("Lamp_",)),                                             # фонари
           ("Nature", ("Bed", "Thuja", "Spruce", "BackSpruce", "BackThuja", "BackTree")),   # клумбы, деревья, туи
           ("Ground", ("PgGround", "RubberMat"))]                              # снег на асфальте, покрытие


def _folder(name):
    for (folder, prefixes) in FOLDERS:
        if name.startswith(prefixes):
            return folder
    raise RuntimeError("нет папки для " + name)


def _origin_to_base(ob):
    """Начало объекта — в середину его основания (узел в Godot стоит там, где стоит предмет)."""
    from mathutils import Matrix
    me = ob.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    me.transform(Matrix.Translation(-c))
    ob.location = c


def main():
    sc = bpy.data.scenes.get(SCENE) or bpy.data.scenes.new(SCENE)
    for ob in list(sc.collection.all_objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(sc.collection.children):
        bpy.data.collections.remove(c)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    coll = bpy.data.collections.new("Playground")
    sc.collection.children.link(coll)
    materials()
    pt = Parts()
    g_core, g_east = pt.new("PgGround_nocol"), pt.new("PgGroundEast_nocol", SPLIT + 1)

    ground(lambda z: g_core if z < SPLIT else g_east)
    rubber_mat(pt.new("RubberMat_nocol"))
    for i, (x, z, yaw) in enumerate(BENCHES):
        bench(pt.new("Bench_%d" % (i + 1)), F(x, z, yaw))
    litter_bin(pt.new("Bin"))
    swing(pt.new("Swing"))
    tower(pt.new("Tower"))
    l_bench(pt.new("LBench"))
    sandbox(pt.new("Gazebo"))
    for i, (x, z0, z1, kind) in enumerate(RAILS):
        for j, (za, zb) in enumerate(((z0, min(z1, SPLIT)), (max(z0, SPLIT), z1))):
            if zb - za > 0.3:
                rail(pt.new("Rail_%d%s" % (i + 1, "_East" if j else ""), za), x, za, zb, kind)
    tire_rows(pt.counter("Tire"))
    blue_post(pt.new("BluePost", BLUE_POST[1]))
    swing2(pt.new("Swing2", SWING2[1]))
    for i, (x, z) in enumerate(BOLLARDS):
        bollard(pt.new("Bollard_%d" % (i + 1)), x, z)
    for i, (x, z) in enumerate(LAMPS):
        lamp(pt.new("Lamp_%d" % (i + 1), z), x, z)
    fx, fz0, fz1 = BACK_FENCE
    lattice_run(pt.new("BackFence"), fx, fz0, fx, fz1)
    r = random.Random(4949)
    for i, (_kind, poly) in enumerate(BEDS):
        zc = sum(p[1] for p in poly) / len(poly)
        g = "Bed_%d" % (i + 1)
        bed_fence(pt.new(g + "_Fence", zc, g), poly)
        bed_soil(pt.new(g + "_Soil_nocol", zc, g), poly)
    thuja(pt.new("Thuja_nocol"), BUSH[0], BUSH[1], r, 1.0)
    spruce(pt.new("Spruce_nocol"), CONIFER[0], CONIFER[1], 1.1, r)

    def tree(g, x, z, h, poplar):
        tree3d(pt.new(g + "_Crown_nocol", z, g), x, z, h, poplar, r)
        trunk_col(pt.new(g + "_Trunk", z, g), x, z, h, poplar)
    for i, (x, z, h) in enumerate(BED_TREES):
        tree("BedTree_%d" % (i + 1), x, z, h, False)
    for i, (x, z, h, kind) in enumerate(BACK_TREES):
        if kind == "spruce":
            spruce(pt.new("BackSpruce_nocol", z), x, z, h, r)
        elif kind == "thuja":
            thuja(pt.new("BackThuja_nocol", z), x, z, r, h / 2.3)
        else:
            tree("BackTree_%d" % (i + 1), x, z, h, kind == "poplar")

    top = {"core": [], "east": []}           # предметы и пустышки деревьев/клумб — до раскладки по папкам
    groups = {}
    for (name, b, part, group) in pt.items:
        if not b.col:
            continue
        ob = b.build(name, coll)
        if ob.name != name:                  # имя занято объектом другой сцены (кадр меню) — в Godot ушло бы «.001»
            raise RuntimeError("имя занято: " + name)
        _origin_to_base(ob)
        if group:
            groups.setdefault((group, part), []).append(ob)
        else:
            top[part].append(ob)
    kids = []
    for (group, part), obs in groups.items():
        e = bpy.data.objects.new(group, None)
        coll.objects.link(e)
        if e.name != group:
            raise RuntimeError("имя занято: " + group)
        e.location = sum((o.location for o in obs), Vector()) / len(obs)
        e.location.z = min(o.location.z for o in obs)
        for o in obs:
            loc = o.location - e.location
            o.parent = e
            o.location = loc
        top[part].append(e)
        kids += obs
    # папки: в playground.gltf — Furniture, Nature, …; в playground_east.gltf — FurnitureEast, NatureEast, …
    # (имена в Blender общие на весь файл)
    out = {"core": [], "east": []}
    for part in ("core", "east"):
        folders = {}
        for ob in sorted(top[part], key=lambda o: o.name):
            f = _folder(ob.name)
            if f not in folders:
                fname = f + ("East" if part == "east" else "")
                e = bpy.data.objects.new(fname, None)
                coll.objects.link(e)
                if e.name != fname:
                    raise RuntimeError("имя занято: " + fname)
                folders[f] = e
            ob.parent = folders[f]
        out[part] = list(folders.values()) + top[part] + [k for k in kids if k.parent in top[part]]

    os.makedirs(OUT_DIR, exist_ok=True)
    if bpy.context.window:
        bpy.context.window.scene = sc
    export(out["core"], OUT)
    export(out["east"], OUT_EAST)
    meshes = [o for o in out["core"] + out["east"] if o.type == 'MESH']
    return {"objects": {k: len([o for o in v if o.type == 'MESH']) for k, v in out.items()},
            "polys": sum(len(o.data.polygons) for o in meshes)}


result = main()
print(result)
