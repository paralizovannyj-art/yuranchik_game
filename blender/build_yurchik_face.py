"""Юрчик: лицо для озвучки (глаза, веки, раздельные губы, рот, кость челюсти).

Работает поверх blender/yurchik_gmod.blend (после build_yurchik_gmod.py). Тело, одежду,
шапку, волосы, бинт и анимации не перестраивает — меняет только кожу головы.

Запуск в живом Blender (Blender MCP):
    ns = {"__name__": "f", "__file__": r"<repo>/blender/build_yurchik_face.py"}
    exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["build"]()
    # текстура — снаружи Blender: python blender/build_yurchik_face_tex.py
    exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["finish"]()   # сохранить .blend + glTF

Что делает build():
1. старую кожу головы (без шапки, волос, бинта) прячет в объект YurchikHeadSkinSrc
   (коллекция glTF_not_exported) — по ней снимается форма и старая текстура;
2. строит новую кожу: сетка вокруг головы по форме старой, по листу
   docs/references/yurchik/yurchik_head_sheet.png (глаза 1.702 м, низ носа 1.651, рот 1.624,
   подбородок 1.604); кольца вокруг глаз (3) и рта (4), петли по носу и по линии челюсти;
3. губы верхняя и нижняя — раздельные полосы, сходятся только в уголках; за щелью рта —
   закрытый тёмный «мешок» рта (снаружи не видно изнанки, когда рот открыт);
4. глаза — отдельные low-poly сферы (10 сегментов), утоплены на 2 мм; веки поверх сферы,
   край века заворачивается за сферу (щелей нет);
5. кость челюсти ValveBiped.Bip01_Jaw (deform, ребёнок головы): нижняя губа, подбородок
   и низ бинта идут за ней, верхняя губа стоит;
6. развёртка: лицо в прежнем прямоугольнике атласа с плотностью ~470 px/м (тело ~236),
   глаза и рот — в свободном углу атласа; выгружает треугольники для build_yurchik_face_tex.py.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    r"C:\Users\mrs\Documents\yuranchik_game\blender"
ROOT = os.path.dirname(HERE)
OUT_BLEND = os.path.join(HERE, "yurchik_gmod.blend")
OUT_GLTF = os.path.join(ROOT, "characters", "yurchik", "yurchik.gltf")
DUMP = os.path.join(HERE, "yurchik_face_uv.json")       # для build_yurchik_face_tex.py

VB = "ValveBiped."
HEAD_BONE = VB + "Bip01_Head1"
JAW_BONE = VB + "Bip01_Jaw"
HEAD, RIG, SRC = "YurchikHead", "YurchikRig", "YurchikHeadSkinSrc"
HIDDEN = "glTF_not_exported"

# --- размеры с листа головы (3.42 мм на пиксель концепта) ---------------------------
YC = -0.020                     # ось головы (вперёд = -Y)
EYE_X, EYE_Z = 0.031, 1.702     # центр глаза
EYE_R = 0.0125                  # радиус глазного яблока
EYE_SINK = 0.002                # глаз утоплен за поверхность лица
MOUTH_Z = 1.624
JAW_HEAD = Vector((0.0, 0.000, 1.668))   # шарнир челюсти — перед ухом
JAW_TAIL = Vector((0.0, -0.085, 1.606))  # к подбородку

# сетка: углы вокруг головы (0 — нос) и высоты рядов спереди
TH = [0, 7, 14, 21, 28, 36, 46, 58, 72, 90, 110, 135, 160]
COLS = [-t for t in reversed(TH[1:])] + TH + [180]
ROWS = [1.596, 1.604, 1.611, 1.6175, 1.624, 1.6305, 1.637, 1.644, 1.651, 1.660, 1.670, 1.680,
        1.690, 1.702, 1.713, 1.723, 1.735, 1.750, 1.765, 1.780, 1.792]
JAW_LOW, JAW_TOP, JAW_BACK = 1.596, 1.660, 1.628  # нижние ряды поднимаются к уху — линия челюсти
EYE_BLOCK = (7, 58, 11, 15)      # колонки (градусы) и ряды (индексы) блока вокруг глаза
MOUTH_BLOCK = (-28, 28, 1, 7)

# --- атлас (512, v вверх) -------------------------------------------------------
ATLAS = 512
FACE_PX_M = 470.0                # плотность лица, px/м (тело ~236 — вдвое меньше)
EYE_RECT = (2, 334, 34, 366)     # px, y сверху: глазное яблоко (оба глаза в одном месте)
MOUTH_RECT = (38, 334, 118, 374)  # внутренность рта
LINING_RECT = (2, 370, 34, 386)  # изнанка век


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def rect_uv(r, s, t):
    """точка (s, t) 0..1 внутри прямоугольника r (px, y сверху) -> uv"""
    x = r[0] + (r[2] - r[0]) * s
    y = r[1] + (r[3] - r[1]) * (1 - t)
    return (x / ATLAS, 1 - y / ATLAS)


# =============================================================================
# 1. старая кожа -> YurchikHeadSkinSrc
# =============================================================================
def _components(bm):
    seen, comps = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        st, comp = [v], {v}
        seen.add(v)
        while st:
            x = st.pop()
            for e in x.link_edges:
                o = e.other_vert(x)
                if o not in seen:
                    seen.add(o)
                    comp.add(o)
                    st.append(o)
        comps.append(comp)
    return comps


def source_skin():
    src = bpy.data.objects.get(SRC)
    if src:
        return src
    head = bpy.data.objects[HEAD]
    bm = bmesh.new()
    bm.from_mesh(head.data)
    skin = None
    for comp in _components(bm):
        fs = {f for v in comp for f in v.link_faces}
        if any(f.material_index != 0 for f in fs):
            continue
        zs = [v.co.z for v in comp]
        ys = [v.co.y for v in comp]
        if max(zs) < 1.80 and min(zs) > 1.59 and min(ys) < -0.115:
            skin = comp
    if skin is None:
        raise RuntimeError("старая кожа головы не найдена")
    me = head.data.copy()
    me.name = SRC
    bsrc = bm.copy()
    keep = {v.index for v in skin}
    bmesh.ops.delete(bsrc, geom=[v for v in bsrc.verts if v.index not in keep], context="VERTS")
    bsrc.to_mesh(me)
    bsrc.free()
    src = bpy.data.objects.new(SRC, me)
    coll = bpy.data.collections.get(HIDDEN) or bpy.data.collections.new(HIDDEN)
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    coll.objects.link(src)
    src.hide_render = True
    src.hide_viewport = True
    # убрать старую кожу из головы
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v in skin], context="VERTS")
    bm.to_mesh(head.data)
    bm.free()
    return src


# =============================================================================
# 2. форма
# =============================================================================
class Surf:
    def __init__(self, src):
        bm = bmesh.new()
        bm.from_mesh(src.data)
        self.bvh = BVHTree.FromBMesh(bm)
        bm.free()

    def ray(self, o, d):
        hit = self.bvh.ray_cast(o, d)
        if hit[0] is None:
            hit = self.bvh.find_nearest(o + d * 0.075)
        return hit[0]

    def cyl(self, th, z):
        """точка поверхности по лучу от оси головы под углом th (градусы), симметрично"""
        a = math.radians(th)
        d = Vector((math.sin(a), -math.cos(a), 0.0))
        p = self.ray(Vector((0, YC, z)), d)
        q = self.ray(Vector((0, YC, z)), Vector((-d.x, d.y, 0.0)))
        r = ((p - Vector((0, YC, z))).length + (q - Vector((0, YC, z))).length) / 2
        return Vector((0, YC, z)) + d * r

    def front(self, x, z):
        """глубина лица (y) в точке x, z — луч спереди назад, среднее с зеркальной точкой"""
        ys = []
        for sx in (x, -x):
            h = self.bvh.ray_cast(Vector((sx, -0.4, z)), Vector((0, 1, 0)))
            if h[0] is None:
                h = self.bvh.find_nearest(Vector((sx, -0.11, z)))
            ys.append(h[0].y)
        return sum(ys) / 2


def row_z(r, th):
    """ряды ниже носа сбоку и сзади сжимаются вверх (от подбородка к углу челюсти), порядок рядов сохраняется"""
    z = ROWS[r]
    if z >= JAW_TOP:
        return z
    zb = JAW_BACK + (z - JAW_LOW) * (JAW_TOP - JAW_BACK) / (JAW_TOP - JAW_LOW)
    return z + (zb - z) * smooth((abs(th) - 40) / 60.0)


def build_grid(bm, surf):
    grid = {}
    for r in range(len(ROWS)):
        for c, th in enumerate(COLS):
            if th < 0:
                continue
            p = surf.cyl(th, row_z(r, th))
            if r == 0:                                   # под подбородком — назад к шее
                k = max(math.cos(math.radians(th)), 0.0) ** 2
                p = p + Vector((0, 0.028 * k, -0.004 * k))
            grid[r, th] = p
    verts = {}
    for r in range(len(ROWS)):
        for c, th in enumerate(COLS):
            p = grid[r, abs(th)]
            co = Vector((p.x if th >= 0 else -p.x, p.y, p.z))
            if th in (0, 180):
                co.x = 0.0
            verts[r, c] = bm.verts.new(co)
    faces = {}
    n = len(COLS)
    for r in range(len(ROWS) - 1):
        for c in range(n):
            c2 = (c + 1) % n
            f = bm.faces.new((verts[r, c], verts[r + 1, c], verts[r + 1, c2], verts[r, c2]))
            faces[r, c] = f
    return verts, faces


def block_faces(faces, block):
    t0, t1, r0, r1 = block
    out = []
    for (r, c), f in faces.items():
        th = COLS[c]
        th2 = COLS[(c + 1) % len(COLS)]
        if r0 <= r < r1 and t0 <= th and th2 <= t1 and th2 > th:
            out.append(f)
    return out


def boundary_loop(faces):
    fs = set(faces)
    edges = [e for f in fs for e in f.edges if sum(1 for lf in e.link_faces if lf in fs) == 1]
    edges = list(dict.fromkeys(edges))
    adj = {}
    for e in edges:
        for v in e.verts:
            adj.setdefault(v, []).append(e)
    start = edges[0].verts[0]
    loop, cur, e = [start], start, adj[start][0]
    while True:
        nxt = e.other_vert(cur)
        if nxt is start:
            break
        loop.append(nxt)
        e = [x for x in adj[nxt] if x is not e][0]
        cur = nxt
    return loop


def inset_rings(bm, faces, count):
    """count раз inset блока; кольца — списки вершин в одном порядке (ring[0] — граница блока)"""
    made = []
    for _ in range(count):
        res = bmesh.ops.inset_region(bm, faces=faces, thickness=0.0015, depth=0.0, use_even_offset=True)
        made.append(res["faces"])
    regions = []
    for k in range(count + 1):
        regions.append(list(faces) + [f for fs in made[k:] for f in fs])
    rings = [boundary_loop(regions[0])]
    for k in range(1, count + 1):
        inner = set(boundary_loop(regions[k]))
        nxt = []
        for v in rings[-1]:
            cand = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in inner]
            nxt.append(cand[0])
        rings.append(nxt)
    return rings


def kill_inside(bm, faces):
    """удалить середину блока (остаётся дыра по последнему кольцу)"""
    edge_in = {e for f in faces for e in f.edges if all(lf in faces for lf in e.link_faces)}
    vin = {v for f in faces for v in f.verts if all(lf in faces for lf in v.link_faces)}
    bmesh.ops.delete(bm, geom=list(faces), context="FACES_ONLY")
    bmesh.ops.delete(bm, geom=[e for e in edge_in if e.is_valid], context="EDGES")
    bmesh.ops.delete(bm, geom=[v for v in vin if v.is_valid], context="VERTS")


def ring_angles(ring, cx, cz, hw, hh, sx=1.0):
    """угол каждой вершины кольца в блоке: 0 — наружу (к уху / правый уголок), pi/2 — вверх"""
    out = []
    for v in ring:
        u = (v.co.x - cx) * sx / hw
        w = (v.co.z - cz) / hh
        out.append(math.atan2(w, u))
    return out


# --- глаз ---------------------------------------------------------------------
EYE_RINGS = [  # (a, верх, низ, сдвиг вглубь) для колец 1..3; 3 — край века
    (0.0172, 0.0128, 0.0108, None),
    (0.0143, 0.0086, 0.0070, "lid"),
    (0.0128, 0.0049, 0.0041, "rim"),
]


def eye_center(surf, sx):
    yf = surf.front(EYE_X, EYE_Z) + EYE_SINK
    return Vector((sx * EYE_X, yf + EYE_R, EYE_Z))


def sphere_y(c, x, z, extra=0.0):
    r = EYE_R + extra
    d2 = (x - c.x) ** 2 + (z - c.z) ** 2
    return c.y - math.sqrt(max(r * r - d2, (0.3 * r) ** 2))


def almond(a, up, lo, ang):
    s, co = math.sin(ang), math.cos(ang)
    x = a * co
    z = (up if s > 0 else lo) * math.copysign(abs(s) ** 0.85, s)
    if s > 0:                                   # тяжёлое верхнее веко: пик ближе к носу
        z *= 1.0 + 0.10 * co * -1
    z -= 0.0009 * co                            # внешние уголки чуть вниз (усталый взгляд)
    return x, z


def build_eye(bm, faces, surf, sx):
    t0, t1, r0, r1 = EYE_BLOCK
    blk = block_faces(faces, (t0, t1, r0, r1) if sx > 0 else (-t1, -t0, r0, r1))
    rings = inset_rings(bm, blk, 3)
    c = eye_center(surf, sx)
    xs = [v.co.x for v in rings[0]]
    zs = [v.co.z for v in rings[0]]
    cx = (max(xs) + min(xs)) / 2
    ang = ring_angles(rings[0], cx, (max(zs) + min(zs)) / 2, (max(xs) - min(xs)) / 2,
                      (max(zs) - min(zs)) / 2, sx)
    for k, (a, up, lo, kind) in enumerate(EYE_RINGS, start=1):
        for v, al in zip(rings[k], ang):
            lx, lz = almond(a, up, lo, al)
            x, z = c.x + sx * lx, c.z + lz
            ys = surf.front(x, z)
            if kind == "rim":
                y = sphere_y(c, x, z, 0.0006)
            elif kind == "lid":
                y = min(sphere_y(c, x, z, 0.0024), ys + 0.0008)
            else:
                y = ys + (0.0012 if math.sin(al) > 0 else 0.0)
            v.co = Vector((x, y, z))
    kill_inside(bm, set(blk))
    # край века заворачивается за глаз — изнанка века лежит на сфере
    rim = rings[3]
    lining = [rim]
    for back in (0.0025, 0.0060):
        ring = []
        for v in lining[0]:
            d = (v.co - c)
            d.y += back
            ring.append(bm.verts.new(c + d.normalized() * (EYE_R + 0.0003)))
        lining.append(ring)
    lf = []
    n = len(rim)
    for a, b in zip(lining, lining[1:]):
        for j in range(n):
            j2 = (j + 1) % n
            lf.append(bm.faces.new((a[j], a[j2], b[j2], b[j])))
    return {"rings": rings, "angles": ang, "lining": lining, "lining_faces": lf, "center": c}


# --- рот ----------------------------------------------------------------------
# формы губ: (a, верх, низ, вперёд) для колец 1..4 (4 — щель), опускание уголков, вдавленность уголков,
# степень (1 — губа сужается к уголкам «линзой», меньше 1 — пухлая «сосиска»)
LIPS = {
    "full": dict(rings=[(0.0290, 0.0150, 0.0150, 0.0000), (0.0236, 0.0080, 0.0094, 0.0005),
                        (0.0224, 0.0043, 0.0050, 0.0021), (0.0214, 0.0002, 0.0002, -0.0012)],
                 drop=(0.0006, 0.0012, 0.0018, 0.0022), recess=0.0018, power=0.7),
    "thin": dict(rings=[(0.0285, 0.0140, 0.0140, 0.0000), (0.0226, 0.0055, 0.0066, 0.0002),
                        (0.0216, 0.0030, 0.0035, 0.0009), (0.0208, 0.0002, 0.0002, -0.0009)],
                 drop=(0.0006, 0.0012, 0.0016, 0.0020), recess=0.0008, power=1.0),
    "flat": dict(rings=[(0.0285, 0.0140, 0.0140, 0.0000), (0.0222, 0.0062, 0.0072, -0.0003),
                        (0.0212, 0.0034, 0.0040, 0.0003), (0.0204, 0.0002, 0.0002, -0.0007)],
                 drop=(0.0004, 0.0008, 0.0011, 0.0013), recess=0.0004, power=1.35),
    "tired": dict(rings=[(0.0275, 0.0130, 0.0130, 0.0000), (0.0205, 0.0040, 0.0048, -0.0002),
                         (0.0197, 0.0021, 0.0025, 0.0003), (0.0190, 0.0002, 0.0002, -0.0005)],
                  drop=(0.0012, 0.0024, 0.0032, 0.0036), recess=0.0005, power=1.2),
}
# «orig» — рот прорезан точно по губам, нарисованным на старой текстуре (замерено по атласу до лица):
# щель — по границе тёмной верхней и светлой нижней губы (1.6275, к уголкам чуть ниже, сами уголки
# приподняты), верх губы до +10 мм с луком купидона, низ до −8 мм, уголки на x ±25.5 мм
LIPS["orig"] = dict(rings=[(0.0310, 0.0135, 0.0145, 0.0000), (0.0255, 1.0, 1.0, 0.0000),
                           (0.0248, 0.55, 0.55, 0.0007), (0.0242, 0.0002, 0.0002, -0.0010)],
                    drop=(0.0004, 0.0, 0.0, 0.0), recess=0.0004, power=1.0, z=1.6275,
                    up_x=(0.0, 0.004, 0.010, 0.016, 0.021, 0.0242),
                    up=(0.0090, 0.0095, 0.0100, 0.0085, 0.0060, 0.0),
                    lo=(-0.0080, -0.0080, -0.0079, -0.0074, -0.0055, 0.0),
                    seam=(0.0004, 0.0, -0.0004, -0.0012, -0.0010, -0.0002))
LIP_STYLE = "orig"
MOUTH_RINGS = LIPS[LIP_STYLE]["rings"]
CORNER_DROP = LIPS[LIP_STYLE]["drop"]


def _interp(x, xs, ys):
    x = min(abs(x), xs[-1])
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + (ys[i] - ys[i - 1]) * t
    return ys[-1]


def lip_z(a, up, lo, ang, k):
    s = math.sin(ang)
    st = LIPS[LIP_STYLE]
    if "up_x" in st and k >= 2:               # контур губ и щель по замеру старой текстуры
        x = a * math.cos(ang)
        seam = _interp(x, [v * a / st["up_x"][-1] for v in st["up_x"]], st["seam"])
        if k == 4:
            return seam + math.copysign(up * abs(s), s)
        xb = [v * 0.0255 / st["up_x"][-1] for v in st["up_x"]]          # контур губ (кольцо 2)
        border = _interp(x, xb, st["up"] if s > 0 else st["lo"])
        border *= min(1.0, abs(s) * 4) if k == 3 else 1.0
        if k == 2:
            return border
        return seam + (border - seam) * (up if s > 0 else lo)
    z = (up if s > 0 else lo) * math.copysign(abs(s) ** LIPS[LIP_STYLE]["power"], s)
    if k == 2 and s > 0:                       # «лук купидона» на верхней губе
        x = a * math.cos(ang)
        z -= 0.0011 * math.exp(-(x / 0.0035) ** 2)
        z += 0.0006 * math.exp(-((abs(x) - 0.0055) / 0.003) ** 2)
    return z


def build_mouth(bm, faces, surf):
    blk = block_faces(faces, MOUTH_BLOCK)
    rings = inset_rings(bm, blk, 4)
    zs = [v.co.z for v in rings[0]]
    xs = [v.co.x for v in rings[0]]
    ang = ring_angles(rings[0], 0.0, (max(zs) + min(zs)) / 2, max(xs), (max(zs) - min(zs)) / 2)
    for k, (a, up, lo, fwd) in enumerate(MOUTH_RINGS, start=1):
        for v, al in zip(rings[k], ang):
            co = math.cos(al)
            x = a * co
            z = MOUTH_Z + lip_z(a, up, lo, al, k) - CORNER_DROP[k - 1] * co * co   # уголки чуть вниз
            corner = smooth((abs(co) - 0.80) / 0.2)
            f = fwd * (1 - corner) - LIPS[LIP_STYLE]["recess"] * corner * (k >= 2)
            if k == 3 and math.sin(al) < 0:
                f *= 0.85
            v.co = Vector((x, surf.front(x, z) - f, z))
    kill_inside(bm, set(blk))
    # мешок рта: щель -> внутренняя сторона губ -> полость -> задняя стенка
    seam = rings[4]
    layers = [seam]
    for back, sx, dz in ((0.004, 0.95, 0.0022), (0.016, 0.75, 0.0065)):
        ring = []
        for v, al in zip(seam, ang):
            s = math.sin(al)
            z = MOUTH_Z + (v.co.z - MOUTH_Z) + math.copysign(dz, s) * min(abs(s) * 3, 1.0)
            ring.append(bm.verts.new(Vector((v.co.x * sx, v.co.y + back, z))))
        layers.append(ring)
    cf = []
    n = len(seam)
    for a, b in zip(layers, layers[1:]):
        for j in range(n):
            j2 = (j + 1) % n
            cf.append(bm.faces.new((a[j], a[j2], b[j2], b[j])))
    last = layers[-1]
    cen = bm.verts.new(sum((v.co for v in last), Vector()) / n + Vector((0, 0.006, 0)))
    for j in range(n):
        cf.append(bm.faces.new((last[j], last[(j + 1) % n], cen)))
    return {"rings": rings, "angles": ang, "cavity": layers, "cap": cen, "cavity_faces": cf}


def build_eyeball(bm, c):
    res = bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=EYE_R)
    vs = res["verts"]
    for v in vs:                                  # полюс смотрит вперёд (-Y): зрачок в полюсе
        x, y, z = v.co
        v.co = Vector((x, -z, y)) + c
    return vs


# =============================================================================
# 3. веса: челюсть
# =============================================================================
def jaw_field(co):
    th = math.degrees(math.atan2(co.x, -(co.y - YC)))
    side = 1.0 - smooth((abs(th) - 45) / 50.0)
    zm = MOUTH_Z + 0.004 + 0.022 * smooth((abs(th) - 30) / 60.0)
    return smooth((zm - co.z) / 0.016 + 0.5) * side


# =============================================================================
# 4. развёртка
# =============================================================================
def face_rect(src):
    uv = src.data.uv_layers.active.data
    us = [d.uv.x for d in uv]
    vs = [d.uv.y for d in uv]
    return min(us), min(vs), max(us), max(vs)


def cyl_uv(co, rect, side=1.0):
    th = math.degrees(math.atan2(co.x, -(co.y - YC)))
    if abs(th) > 175:                          # шов на затылке: вершина берёт сторону своей грани
        th = math.copysign(abs(th), side)
    r = 0.072
    k = FACE_PX_M / ATLAS
    front = math.radians(90) * r
    a = math.radians(abs(th)) * r
    s = a if abs(th) <= 90 else front + (a - front) * 0.5
    u = math.copysign(s, th) * k
    z = co.z if co.z < 1.760 else 1.760 + (co.z - 1.760) * 0.5    # под шапкой — вполовину
    v = (z - 1.586) * k
    u0, v0, u1, v1 = rect
    w_total = (2 * front + 2 * front * 0.5) * k
    return (u0 + (u1 - u0 - w_total) / 2 + w_total / 2 + u, v0 + 2.0 / ATLAS + v)


# =============================================================================
# сборка
# =============================================================================
def clear_previous(head):
    """повторный запуск: убрать прошлую сборку лица из головы"""
    a = head.data.attributes.get("face_new")
    if not a:
        return
    bm = bmesh.new()
    bm.from_mesh(head.data)
    lay = bm.faces.layers.int.get("face_new")
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] == 1], context="FACES")
    bm.to_mesh(head.data)
    bm.free()


def add_jaw_bone(rig):
    bpy.context.view_layer.objects.active = rig
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig.select_set(True)
    rig.hide_viewport = False
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    b = eb.get(JAW_BONE) or eb.new(JAW_BONE)
    b.head, b.tail = JAW_HEAD, JAW_TAIL
    b.roll = 0.0
    b.parent = eb[HEAD_BONE]
    b.use_deform = True
    b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")


def build(lips=None):
    global LIP_STYLE, MOUTH_RINGS, CORNER_DROP, MOUTH_Z
    if lips:
        LIP_STYLE = lips
    MOUTH_RINGS, CORNER_DROP = LIPS[LIP_STYLE]["rings"], LIPS[LIP_STYLE]["drop"]
    MOUTH_Z = LIPS[LIP_STYLE].get("z", 1.624)
    rig = bpy.data.objects[RIG]
    head = bpy.data.objects[HEAD]
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    src = source_skin()
    clear_previous(head)
    rect = face_rect(src)
    surf = Surf(src)

    bm = bmesh.new()
    # слои — до геометрии: новый слой после создания граней ломает ссылки на них
    part = bm.faces.layers.int.new("part")
    new = bm.faces.layers.int.new("face_new")
    bm.loops.layers.uv.new("UVMap")
    verts, faces = build_grid(bm, surf)
    eyes = [build_eye(bm, faces, surf, sx) for sx in (1.0, -1.0)]
    mouth = build_mouth(bm, faces, surf)
    balls = [build_eyeball(bm, e["center"]) for e in eyes]
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces])

    # --- метки частей: 0 кожа, 1 изнанка век, 2 рот внутри, 3 глаз; face_new — пересборка
    for f in bm.faces:
        f[new] = 1
    lining = {f for e in eyes for f in e["lining_faces"]}
    cav = set(mouth["cavity_faces"])
    ball = {f for vs in balls for v in vs for f in v.link_faces}
    for f in bm.faces:
        f[part] = 1 if f in lining else 2 if f in cav else 3 if f in ball else 0
        f.smooth = True
    # нормали согласованы по связности (изнанка век и мешок рта продолжают кожу через
    # край века и щель рта, поэтому смотрят внутрь, к зрителю); кожа целиком — наружу
    skin = [f for f in bm.faces if f[part] == 0]
    out = sum(f.normal.dot(f.calc_center_median() - Vector((0, YC, 1.69))) * f.calc_area() for f in skin)
    if out < 0:
        for f in bm.faces:
            if f[part] != 3:
                f.normal_flip()
    for f in bm.faces:
        if f[part] == 3:
            c = (eyes[0] if f.calc_center_median().x > 0 else eyes[1])["center"]
            if f.normal.dot(f.calc_center_median() - c) < 0:
                f.normal_flip()

    # --- UV
    uvl = bm.loops.layers.uv["UVMap"]
    cav_layers = mouth["cavity"]
    lay_of = {}
    for li, ring in enumerate(cav_layers):
        for j, v in enumerate(ring):
            lay_of[v] = (li, j)
    n_m = len(cav_layers[0])
    for f in bm.faces:
        side = f.calc_center_median().x
        for lp in f.loops:
            co = lp.vert.co
            if f[part] == 0:
                lp[uvl].uv = cyl_uv(co, rect, side)
            elif f[part] == 3:
                c = (eyes[0] if co.x > 0 else eyes[1])["center"]
                d = (co - c) / EYE_R
                s = 0.5 + 0.5 * d.x * (1 if co.x > 0 else -1) * 0.98
                t = 0.5 + 0.5 * d.z * 0.98
                lp[uvl].uv = rect_uv(EYE_RECT, s, t)
            elif f[part] == 1:
                c = (eyes[0] if co.x > 0 else eyes[1])["center"]
                d = co - c
                s = 0.5 + 0.5 * math.atan2(d.z, abs(d.x)) / math.pi
                t = min(max(-(d.y) / EYE_R * 0.5 + 0.5, 0), 1)
                lp[uvl].uv = rect_uv(LINING_RECT, s, t)
            else:
                if lp.vert == mouth["cap"]:
                    lp[uvl].uv = rect_uv(MOUTH_RECT, 0.5, 0.5)
                    continue
                li, j = lay_of[lp.vert]
                al = mouth["angles"][j]
                s = 0.5 + 0.5 * math.cos(al) * (0.97 - 0.25 * li)
                up = math.sin(al) >= 0
                t = 0.5 + (0.5 - 0.16 * li) * (1 if up else -1) * min(abs(math.sin(al)) * 3, 1) \
                    if li > 0 else (0.92 if up else 0.08)
                lp[uvl].uv = rect_uv(MOUTH_RECT, s, t)

    # --- в объект головы
    me = bpy.data.meshes.new("YurchikFaceTmp")
    bm.to_mesh(me)
    tmp = bpy.data.objects.new("YurchikFaceTmp", me)
    bpy.context.scene.collection.objects.link(tmp)
    tmp.data.materials.append(head.data.materials[0])
    vg_h = tmp.vertex_groups.new(name=HEAD_BONE)
    vg_j = tmp.vertex_groups.new(name=JAW_BONE)
    bm.verts.ensure_lookup_table()
    eyeset = {v for vs in balls for v in vs} | {v for e in eyes for r in e["rings"] for v in r} | \
             {v for e in eyes for r in e["lining"] for v in r}
    # губы: середина нижней губы целиком на челюсти, к уголкам вес плавно уходит к 0.5 —
    # рот открывается овалом; середина верхней губы стоит
    lip_w = {}
    for k in range(1, 5):
        for v, al in zip(mouth["rings"][k], mouth["angles"]):
            s = math.sin(al)
            w = 0.5 * (1.0 - math.copysign(abs(s) ** 0.5, s))
            lip_w[v] = w * (0.75 if k == 1 and s > 0 else 1.0)
    for li, ring in enumerate(cav_layers[1:]):
        for v, al in zip(ring, mouth["angles"]):
            s = math.sin(al)
            lip_w[v] = 0.5 * (1.0 - math.copysign(abs(s) ** 0.5, s))
    for v in bm.verts:
        if v in eyeset:
            w = 0.0
        elif v in lip_w:
            w = lip_w[v]
        elif v == mouth["cap"]:
            w = 0.5
        else:
            w = jaw_field(v.co)
        if w < 1.0:
            vg_h.add([v.index], 1.0 - w, "REPLACE")
        if w > 0.0:
            vg_j.add([v.index], w, "REPLACE")
    lines = {"eye_center": [list(e["center"]) for e in eyes]}
    for k in range(1, 4):
        lines["eye_ring%d" % k] = [[list(v.co) + [math.sin(a)] for v, a in zip(e["rings"][k], e["angles"])]
                                   for e in eyes]
    for k in range(1, 5):
        lines["mouth_ring%d" % k] = [list(v.co) + [math.sin(a)]
                                     for v, a in zip(mouth["rings"][k], mouth["angles"])]
    bm.free()

    # бинт на подбородке идёт за челюстью
    vg_hh = head.vertex_groups.get(HEAD_BONE)
    vg_hj = head.vertex_groups.get(JAW_BONE) or head.vertex_groups.new(name=JAW_BONE)
    hb = bmesh.new()
    hb.from_mesh(head.data)
    for comp in _components(hb):
        mats = {f.material_index for v in comp for f in v.link_faces}
        if mats == {0} and min(v.co.z for v in comp) < 1.59:      # бинт
            for v in comp:
                w = jaw_field(v.co) * smooth((v.co.z - 1.584) / 0.012) * smooth((-v.co.y - 0.02) / 0.04)
                vg_hh.add([v.index], 1.0 - w, "REPLACE")
                if w > 0:
                    vg_hj.add([v.index], w, "REPLACE")
                else:
                    vg_hj.remove([v.index])
    hb.free()

    add_jaw_bone(rig)

    for o in bpy.context.selected_objects:
        o.select_set(False)
    head.hide_viewport = False
    tmp.select_set(True)
    head.select_set(True)
    bpy.context.view_layer.objects.active = head
    bpy.ops.object.join()
    dump(lines)
    return report()


def report():
    head = bpy.data.objects[HEAD]
    me = head.data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    return {"head_tris": tris, "verts": len(me.vertices)}


def dump(lines):
    """треугольники для текстуры: новая кожа/глаза/рот и старая кожа (uv + 3D) + контуры век и губ"""
    out = {"lines": lines}
    for name in (HEAD, SRC):
        o = bpy.data.objects[name]
        me = o.data
        me.calc_loop_triangles()
        uv = me.uv_layers.active.data
        part = me.attributes.get("part")
        new = me.attributes.get("face_new")
        tris = []
        for t in me.loop_triangles:
            p = part.data[t.polygon_index].value if part else 0
            if me.polygons[t.polygon_index].material_index != 0:
                continue
            if new is not None and not new.data[t.polygon_index].value:
                continue
            tris.append([p, [list(uv[li].uv) for li in t.loops],
                         [list(me.vertices[me.loops[li].vertex_index].co) for li in t.loops]])
        out[name] = tris
    out["eye_r"] = EYE_R
    out["lip_style"] = LIP_STYLE
    out["rects"] = {"eye": EYE_RECT, "mouth": MOUTH_RECT, "lining": LINING_RECT}
    with open(DUMP, "w") as f:
        json.dump(out, f)


def set_material():
    for m in (bpy.data.materials["Yur3Body"], bpy.data.materials["Yur3Hair"]):
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Metallic"].default_value = 0.0
        b.inputs["Roughness"].default_value = 1.0
        b.inputs["Specular IOR Level"].default_value = 0.0


def finish():
    """сохранить .blend и выгрузить glTF (только деформирующие кости)"""
    set_material()
    img = bpy.data.images.get("yur3_atlas.png")
    if img:
        img.reload()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig = bpy.data.objects[RIG]
    for o in (rig, bpy.data.objects["YurchikMesh"], bpy.data.objects[HEAD]):
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLTF, export_format="GLTF_SEPARATE", use_selection=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_skins=True, export_def_bones=True,
        export_all_influences=False, export_animations=True, export_animation_mode="NLA_TRACKS",
        export_force_sampling=True, export_frame_step=1, export_anim_slide_to_zero=True,
        export_optimize_animation_size=False, export_reset_pose_bones=True,
        export_rest_position_armature=True, export_yup=True, export_apply=False,
        export_attributes=False,
    )
