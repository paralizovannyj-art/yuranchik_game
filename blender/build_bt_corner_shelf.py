"""Угловая полка над ванной и всё, что на ней, — заново по фото автора 2026-12-14 (полка крупно с трёх сторон,
плюс docs/references/bathroom/02_bath.webp).

Как устроена настоящая полка (по фото):
  * две хромовые трубки-стойки Ø11 мм — одна у стены за ванной, другая у стены с раковиной, в 4 см от стены;
  * каждая стойка держится на двух круглых настенных розетках (сверху над верхним ярусом и снизу под нижним):
    плоский купол Ø48 мм, на нём цилиндр-втулка, из втулки выходит штырь к стойке;
  * три яруса: на каждой стойке хомут-муфта, между муфтами — дуга-кант Ø9 мм, на канте лежит закалённое стекло
    6 мм (зеленоватое по торцу), под стеклом у муфт — лапки-держатели. Бортика над стеклом НЕТ;
  * стекло — четверть круга R 26 см, у стен прямые края, у стоек вырезы.
Вещи (каждая отдельной моделью bt_cs_*, начало — в центре дна, перед смотрит в -Y):
  верх: белая бутылка шампуня с большой золотой крышкой, баллончики лака красный / бордовый / золотой
        с узкими тёмно-серыми колпачками, белый рулончик и голубая тряпочка у правой стойки;
  середина: белая пластиковая миска с обёрткой от мыла и обмылками, пустая стеклянная банка, мятый целлофан,
        палочка-пилка вдоль края, тюбик с бирюзовой этикеткой на чёрной крышке у правой стойки;
  низ: тёмно-синяя бутылка с жёлтой этикеткой, белый мятый тюбик на крышке, чёрный баллончик «AIR DRY»,
        дозатор жидкого мыла, красный баллончик с красной крышкой, сложенная бумажка у правой стойки;
  сетка-мочалка перекинута через край нижнего стекла, розовая звезда-игрушка висит на шнурке у левой стойки.

Материалы (идут в glTF): хром — металл с блеском, стекло и банка — прозрачные, баллончики — металлизированная
краска, пластик бутылок — полуматовый, бумага и ткань — матовые, сетка — с дырками (alpha scissor).
Текстуры — blender/build_bt_corner_shelf_tex.py (запустить первым), регионы — blender/bt_corner_shelf_atlas.json.

Оси Blender: X = X Godot, -Y = +Z Godot, Z — вверх. Рамка полки — угол стен: x — вдоль стены с раковиной,
-y — вдоль стены за ванной. Узел полки в Godot: Bathroom/Decor/CornerShelf (-10.15, 8.40, -0.71), без поворота.
После сборки пишется blender/bt_corner_shelf_places.json — по нему вещи ставятся в Bathroom/Smalls/CornerShelf.

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_bt_corner_shelf.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEXD = os.path.join(ROOT, "locations", "apartment", "textures")
ATLAS = json.load(open(os.path.join(ROOT, "blender", "bt_corner_shelf_atlas.json"), encoding="utf-8"))
REG = ATLAS["items"]["regions"]
FRAME = (-10.15, 8.40, -0.71)                       # угол стен = начало узла полки в Godot

# ---------------------------------------------------------------- размеры полки
R = 0.26                                            # радиус дуги-канта (центр — угол стен)
D = 0.04                                            # ось стойки от стены
RP = math.sqrt(R * R - D * D)                       # стойка по стене от угла
TH_S = math.degrees(math.atan2(D, RP))              # угол стойки у раковины (от +X к -Y)
TH_B = 90.0 - TH_S                                  # угол стойки у ванны
PS = (RP, -D)                                       # стойка у стены с раковиной
PB = (D, -RP)                                       # стойка у стены за ванной
Z = (0.905, 1.13, 1.36)                             # верх стекла ярусов: по фото верхнее стекло на 14 см ниже края плитки
                                                    # (плитка до 1,50 м), ярусы через 22–23 см, нижний — в 30 см над бортом ванны
GT = 0.006                                          # толщина стекла
RR = 0.0045                                         # радиус канта
PR = 0.0055                                         # радиус стойки
ZB, ZT = Z[0] - 0.028, Z[2] + 0.04                  # розетки: нижние — сразу под муфтой нижнего яруса, верхние — на 4 см выше


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def polar(th, rho):
    return (rho * math.cos(math.radians(th)), -rho * math.sin(math.radians(th)))


# ---------------------------------------------------------------- сборщик меша
class M:
    """Грани с UV и материалом. Материал — ключ из MATS; регион — имя из атласа вещей (или None — вся текстура)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()
        self.mats = []

    def mat(self, key):
        if key not in self.mats:
            self.mats.append(key)
        return self.mats.index(key)

    def ruv(self, reg, u, t):
        if reg is None:
            return (u, t)
        x, y, w, h = REG[reg]
        s = ATLAS["items"]["size"]
        u = min(max(u, 0.0), 1.0)
        t = min(max(t, 0.0), 1.0)
        return ((x + 0.5 + u * (w - 1)) / s, 1.0 - (y + 0.5 + (1.0 - t) * (h - 1)) / s)

    def face(self, pts, uvs, mat, reg=None):
        vs = [self.bm.verts.new(Vector(p)) for p in pts]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = self.mat(mat)
        for lp, (u, t) in zip(f.loops, uvs):
            lp[self.uv].uv = self.ruv(reg, u, t)
        return f

    def lathe(self, prof, seg, mat, xf=None, sx=1.0, sy=1.0, a0=90.0, wob=None):
        """Тело вращения: prof = [(r, z, регион, t)] снизу вверх; грань k→k+1 берёт регион точки k+1.
        u идёт вокруг (u = 0.5 — перед, -Y, при a0 = 90). wob(a, z) → множитель радиуса (неровности)."""
        xf = xf or Matrix.Identity(4)

        def P(r, z, j):
            a = math.radians(a0 + 360.0 * j / seg)
            k = wob(a, z) if wob else 1.0
            return xf @ Vector((r * k * math.cos(a) * sx, r * k * math.sin(a) * sy, z))

        for k in range(len(prof) - 1):
            (r0, z0, _, t0), (r1, z1, reg, t1) = prof[k], prof[k + 1]
            for j in range(seg):
                q = [(P(r0, z0, j), (j / seg, t0)), (P(r0, z0, j + 1), ((j + 1) / seg, t0)),
                     (P(r1, z1, j + 1), ((j + 1) / seg, t1)), (P(r1, z1, j), (j / seg, t1))]
                pts, uvs = [], []
                for p, uv in q:
                    if any((p - o).length < 1e-7 for o in pts):
                        continue
                    pts.append(p)
                    uvs.append(uv)
                if len(pts) >= 3:
                    self.face(pts, uvs, mat, reg)

    def loft(self, rings, seg, mat, xf=None, a0=180.0):
        """Тело по кольцам-эллипсам [(z, rx, ry, регион, t, dx)] — тюбики. a0 = 180 → перед (-Y) при u = 0.25."""
        xf = xf or Matrix.Identity(4)
        for (z0, ax0, ay0, _, t0, d0), (z1, ax1, ay1, reg, t1, d1) in zip(rings, rings[1:]):
            for s in range(seg):
                a, b = math.radians(a0 + 360.0 * s / seg), math.radians(a0 + 360.0 * (s + 1) / seg)
                pts = [Vector((d0 + ax0 * math.cos(a), ay0 * math.sin(a), z0)), Vector((d0 + ax0 * math.cos(b), ay0 * math.sin(b), z0)),
                       Vector((d1 + ax1 * math.cos(b), ay1 * math.sin(b), z1)), Vector((d1 + ax1 * math.cos(a), ay1 * math.sin(a), z1))]
                self.face([xf @ p for p in pts], [(s / seg, t0), ((s + 1) / seg, t0), ((s + 1) / seg, t1), (s / seg, t1)],
                          mat, reg)

    def tube(self, path, r, mat, reg=None, seg=10, caps=True, xf=None, vlen=None):
        """Трубка по ломаной: кольца с переносом рамки (без перекручивания). u — вокруг, v — по длине."""
        xf = xf or Matrix.Identity(4)
        path = [Vector(p) for p in path]
        n = len(path)
        tang = []
        for i in range(n):
            a = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
            tang.append(a.normalized())
        ref = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
        nrm = tang[0].cross(ref).normalized()
        rings, L, acc = [], [0.0], 0.0
        for i in range(n):
            if i:
                acc += (path[i] - path[i - 1]).length
                L.append(acc)
                nrm = (nrm - tang[i] * nrm.dot(tang[i])).normalized()
            bi = tang[i].cross(nrm)
            rings.append([xf @ (path[i] + r * (math.cos(2 * math.pi * j / seg) * nrm + math.sin(2 * math.pi * j / seg) * bi))
                          for j in range(seg + 1)])
        total = vlen or max(acc, 1e-6)
        for i in range(n - 1):
            for j in range(seg):
                self.face([rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]],
                          [(j / seg, L[i] / total), (j / seg, L[i + 1] / total), ((j + 1) / seg, L[i + 1] / total),
                           ((j + 1) / seg, L[i] / total)], mat, reg)
        if caps:                                    # торцы — плоские «пробки»
            for i, sgn in ((0, -1), (n - 1, 1)):
                c = xf @ path[i]
                for j in range(seg):
                    a, b = rings[i][j], rings[i][j + 1]
                    tri = [c, b, a] if sgn < 0 else [c, a, b]
                    self.face(tri, [(0.5, 0.5)] * 3, mat, reg)

    def rbox(self, x0, x1, y0, y1, z0, z1, bev, mat, reg=None, xf=None, segs=1):
        """Брусок со скруглёнными рёбрами; UV — проекция по осям в регион."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
        if bev > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges) + list(tmp.verts), offset=bev, segments=segs, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
        tmp.normal_update()
        size = (max(x1 - x0, 1e-6), max(y1 - y0, 1e-6), max(z1 - z0, 1e-6))
        lo = (x0, y0, z0)
        xf = xf or Matrix.Identity(4)
        for f in tmp.faces:
            nn = f.normal
            ax = (0, 1) if abs(nn.z) > 0.6 else ((1, 2) if abs(nn.x) > abs(nn.y) else (0, 2))
            self.face([xf @ v.co for v in f.verts],
                      [((v.co[ax[0]] - lo[ax[0]]) / size[ax[0]], (v.co[ax[1]] - lo[ax[1]]) / size[ax[1]]) for v in f.verts],
                      mat, reg)
        tmp.free()

    def sheet(self, grid, mat, reg_front, reg_back=None, uv=None):
        """Лист (бумага, ткань, сетка) по сетке точек grid[i][k]; с обеих сторон, если задан reg_back."""
        ni, nk = len(grid), len(grid[0])
        for i in range(ni - 1):
            for k in range(nk - 1):
                q = [grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]]
                uvs = [uv(i, k), uv(i + 1, k), uv(i + 1, k + 1), uv(i, k + 1)] if uv else \
                    [(i / (ni - 1), k / (nk - 1)), ((i + 1) / (ni - 1), k / (nk - 1)),
                     ((i + 1) / (ni - 1), (k + 1) / (nk - 1)), (i / (ni - 1), (k + 1) / (nk - 1))]
                self.face(q, uvs, mat, reg_front)
                if reg_back is not None:
                    self.face(q[::-1], uvs[::-1], mat if reg_back != "same" else mat,
                              reg_front if reg_back == "same" else reg_back)

    def finish(self, name, sharp=40):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(sharp))
        for key in self.mats:
            me.materials.append(material(key))
        return me


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


# ---------------------------------------------------------------- материалы
MATS = {
    # ключ: (имя, текстура, металл, шероховатость, режим прозрачности, двусторонний, цвет)
    # хром без металла: в комнате нечего отражать (у ламп нет бликов, отражений нет) — металл выходит чёрным;
    # отражения нарисованы в текстуре, как в играх PS2
    "chrome": ("BtCsChrome", "bt_cs_chrome.png", 0.0, 0.3, None, False, None),
    "glass": ("BtCsGlass", "bt_cs_glass.png", 0.0, 0.05, "BLEND", False, None),
    "glass_edge": ("BtCsGlassEdge", None, 0.0, 0.1, "BLEND", False, (0.5, 0.72, 0.6, 0.7)),
    "jar": ("BtCsJar", "bt_cs_glass.png", 0.0, 0.08, "BLEND", False, None),
    "plastic": ("BtCsPlastic", "bt_cs_items.png", 0.0, 0.42, None, False, None),
    "paint": ("BtCsPaint", "bt_cs_items.png", 0.15, 0.32, None, False, None),
    "matte": ("BtCsMatte", "bt_cs_items.png", 0.0, 0.92, None, False, None),
    "net": ("BtCsNet", "bt_cs_net.png", 0.0, 0.95, "MASK", True, None),
}


def material(key):
    name, tex, metal, rough, alpha, double, col = MATS[key]
    mt = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mt.use_nodes = True
    mt.use_backface_culling = not double
    nt = mt.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if col:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Alpha"].default_value = col[3]
    if tex:
        img = bpy.data.images.load(os.path.join(TEXD, tex), check_existing=True)
        img.reload()
        tn = nt.nodes.get("BtTex") or nt.nodes.new("ShaderNodeTexImage")
        tn.name = "BtTex"
        tn.image = img
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha:
            nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
    if alpha:
        mt.surface_render_method = "BLENDED" if alpha == "BLEND" else "DITHERED"
    return mt


# ---------------------------------------------------------------- стойка
def flange(m, at, axis_xf):
    """Настенная розетка: плоский купол, втулка и штырь к стойке. axis_xf — локальная z от стены к стойке."""
    prof = [(0.0, 0.0, None, 0.0), (0.0238, 0.0, None, 0.05), (0.0242, 0.0018, None, 0.1), (0.0232, 0.0046, None, 0.2),
            (0.0200, 0.0068, None, 0.3), (0.0150, 0.0082, None, 0.4), (0.0112, 0.0088, None, 0.45),
            (0.0108, 0.0100, None, 0.5), (0.0108, 0.0230, None, 0.75), (0.0100, 0.0248, None, 0.8),
            (0.0060, 0.0256, None, 0.85), (0.0048, 0.0262, None, 0.9), (0.0048, D - 0.003, None, 1.0)]
    m.lathe(prof, 16, "chrome", xf=T(*at) @ axis_xf)


def corner_shelf():
    frame, glass = M(), M()
    walls = {PS: rot("X", 90), PB: rot("Y", 90)}                 # локальная z: от стены с раковиной к -Y / от ванны к +X
    wall_pt = {PS: (PS[0], 0.0), PB: (0.0, PB[1])}
    for P in (PS, PB):
        # стойка с закруглёнными концами
        prof = [(0.0, ZB - 0.016, None, 0.0), (PR * 0.6, ZB - 0.0152, None, 0.0), (PR * 0.92, ZB - 0.0128, None, 0.01),
                (PR, ZB - 0.010, None, 0.02), (PR, ZT + 0.010, None, 0.98), (PR * 0.92, ZT + 0.0128, None, 0.99),
                (PR * 0.6, ZT + 0.0152, None, 1.0), (0.0, ZT + 0.016, None, 1.0)]
        frame.lathe(prof, 12, "chrome", xf=T(P[0], P[1], 0))
        for zf in (ZB, ZT):
            flange(frame, (wall_pt[P][0], wall_pt[P][1], zf), walls[P])
        for z in Z:                                              # муфта на каждом ярусе и винт с наружной стороны
            zc = z - GT - RR
            frame.lathe([(0.0, zc - 0.011, None, 0), (0.0082, zc - 0.011, None, 0), (0.0088, zc - 0.009, None, 0.1),
                         (0.0088, zc + 0.008, None, 0.9), (0.0082, zc + 0.010, None, 1), (PR + 0.0002, zc + 0.010, None, 1)],
                        14, "chrome", xf=T(P[0], P[1], 0))
            out = Vector((P[0], P[1], 0)).normalized()
            s0 = Vector((P[0], P[1], zc)) + out * 0.0086
            frame.tube([s0, s0 + out * 0.004], 0.0028, "chrome", seg=8)
            # лапка под стеклом — от муфты к центру полки
            inward = -out
            ang = math.degrees(math.atan2(inward.y, inward.x))
            xf = T(P[0], P[1], z - GT) @ rot("Z", ang)
            frame.rbox(0.006, 0.034, -0.007, 0.007, -0.0032, -0.0002, 0.0012, "chrome", xf=xf)
    # дуги-канты под передним краем стекла
    n = 28
    for z in Z:
        zc = z - GT - RR
        pts = [(*polar(TH_S + (TH_B - TH_S) * k / n, R), zc) for k in range(n + 1)]
        frame.tube(pts, RR, "chrome", seg=10, caps=False)
    # стёкла
    c, RG = 0.012, R - 0.0015
    outline = [(c, -c), (RP - 0.021, -c)]
    outline += [polar(TH_S + 4.2 + (TH_B - TH_S - 8.4) * k / 22, RG) for k in range(23)]
    outline += [(c, -(RP - 0.021))]
    outline = outline[::-1]                                       # против часовой сверху
    span = 0.27
    guv = lambda x, y: (x / span, 1.0 + y / span)
    for z in Z:
        top = [(x, y, z) for x, y in outline]
        bot = [(x, y, z - GT) for x, y in outline]
        glass.face(top, [guv(x, y) for x, y in outline], "glass")
        glass.face(bot[::-1], [guv(x, y) for x, y in outline[::-1]], "glass")
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            glass.face([bot[i], bot[j], top[j], top[i]], [(0, 0), (1, 0), (1, 1), (0, 1)], "glass_edge")
    return frame, glass


# ---------------------------------------------------------------- баллончики
def spray_can(label, r, hb, cap="tall", cap_reg="cap_dark_side", cap_top="cap_dark_top", seg=20):
    m = M()
    prof = [(0.0, 0.0032, "metal", 0), (r * 0.74, 0.0016, "metal", 0), (r * 0.93, 0.0, "metal", 0),
            (r, 0.0028, "metal", 0), (r, 0.0065, label, 0.0), (r, hb * 0.865, label, 0.9),
            (r * 0.965, hb * 0.915, label, 0.95), (r * 0.84, hb * 0.957, label, 1.0), (r * 0.64, hb * 0.982, "metal", 0),
            (r * 0.52, hb * 0.99, "metal", 0), (r * 0.5, hb + 0.0015, "metal", 0), (r * 0.42, hb + 0.003, "metal", 0),
            (r * 0.18, hb + 0.0035, "metal", 0), (0.0, hb + 0.002, "metal", 0)]
    m.lathe(prof, seg, "paint")
    if cap == "tall":                                             # узкий колпачок лака с прорезью распылителя
        rc = r * 0.76
        z0 = hb * 0.93
        m.lathe([(rc * 0.97, z0, cap_reg, 0), (rc, z0 + 0.002, cap_reg, 0.05), (rc, hb + 0.028, cap_reg, 0.95),
                 (rc * 0.94, hb + 0.0325, cap_reg, 1.0), (rc * 0.82, hb + 0.0345, cap_top, 0),
                 (rc * 0.3, hb + 0.0352, cap_top, 0), (0.0, hb + 0.0352, cap_top, 0)], 16, "plastic")
        m.rbox(-0.0048, 0.0048, -rc - 0.0006, -rc + 0.010, hb + 0.019, hb + 0.0315, 0.0009, "plastic", "black")
        m.rbox(-0.0016, 0.0016, -rc - 0.0012, -rc + 0.002, hb + 0.024, hb + 0.027, 0.0004, "plastic", "grey")
    else:                                                         # колпак на всю ширину с куполом
        z0 = hb * 0.86
        m.lathe([(r + 0.0004, z0, cap_reg, 0), (r + 0.0011, z0 + 0.002, cap_reg, 0.1), (r + 0.0011, hb * 0.985, cap_reg, 0.7),
                 (r * 0.96, hb + 0.012, cap_reg, 0.85), (r * 0.8, hb + 0.022, cap_reg, 0.95), (r * 0.45, hb + 0.0275, cap_reg, 1),
                 (0.0, hb + 0.0285, cap_reg, 1)], 20, "plastic")
    return m


# ---------------------------------------------------------------- бутылки
def bottle_white():
    """Белая овальная бутылка шампуня, большая золотая крышка-купол (верхний ярус, сзади слева)."""
    m = M()
    r, h, sy = 0.034, 0.205, 0.62
    prof = [(0.0, 0.002, "white", 0), (r * 0.84, 0.0, "white", 0), (r * 0.97, 0.0035, "white", 0),
            (r, 0.011, "bottle_white", 0.0), (r * 1.01, h * 0.55, "bottle_white", 0.6), (r, h * 0.80, "bottle_white", 0.92),
            (r * 0.95, h * 0.87, "bottle_white", 1.0), (r * 0.84, h * 0.905, "white", 0), (r * 0.5, h * 0.95, "white", 0),
            (0.012, h * 0.97, "white", 0), (0.0, h * 0.97, "white", 0)]
    m.lathe(prof, 22, "plastic", sy=sy)
    zc = h * 0.895
    m.lathe([(r * 0.86, zc, "cap_gold_side", 0), (r * 0.885, zc + 0.002, "cap_gold_side", 0.1),
             (r * 0.885, zc + 0.026, "cap_gold_side", 0.9), (r * 0.84, zc + 0.033, "cap_gold", 0),
             (r * 0.66, zc + 0.039, "cap_gold", 0), (r * 0.3, zc + 0.0415, "cap_gold", 0), (0.0, zc + 0.042, "cap_gold", 0)],
            22, "paint", sy=sy * 1.06)
    m.rbox(-0.008, 0.008, -r * sy * 0.885 - 0.0012, -r * sy * 0.885 + 0.002, zc + 0.022, zc + 0.03, 0.0008, "paint",
           "cap_gold")                                           # выступ-«язычок» откидной крышки
    return m


def bottle_navy():
    """Тёмно-синяя бутылка с жёлтой этикеткой и чёрной откидной крышкой (нижний ярус слева)."""
    m = M()
    r, h, sy = 0.03, 0.15, 0.86
    prof = [(0.0, 0.002, "navy_cap", 0), (r * 0.85, 0.0, "navy_cap", 0), (r * 0.98, 0.004, "navy_cap", 0),
            (r, 0.01, "bottle_navy", 0.0), (r, h * 0.78, "bottle_navy", 0.88), (r * 0.93, h * 0.86, "bottle_navy", 0.95),
            (r * 0.7, h * 0.93, "bottle_navy", 1.0), (r * 0.45, h * 0.975, "navy_cap", 0), (0.0115, h, "navy_cap", 0),
            (0.0115, h + 0.004, "navy_cap", 0), (0.0, h + 0.004, "navy_cap", 0)]
    m.lathe(prof, 20, "plastic", sy=sy)
    zc = h + 0.002
    m.lathe([(0.0128, zc, "black", 0), (0.0136, zc + 0.002, "black", 0), (0.0136, zc + 0.020, "black", 0),
             (0.0126, zc + 0.0235, "black", 0), (0.0, zc + 0.024, "black", 0)], 16, "plastic")
    m.rbox(-0.0045, 0.0045, -0.0142, -0.0118, zc + 0.017, zc + 0.022, 0.0006, "plastic", "black")   # выступ крышки
    m.rbox(-0.0136, 0.0136, -0.0004, 0.0004, zc + 0.0195, zc + 0.0205, 0.0, "plastic", "grey")         # шов откидной части
    return m


def pump_bottle():
    """Дозатор жидкого мыла: мутно-белая овальная бутылка, серый ребристый воротник, белая головка с носиком."""
    m = M()
    r, h, sy = 0.032, 0.13, 0.74
    prof = [(0.0, 0.002, "white", 0), (r * 0.85, 0.0, "white", 0), (r * 0.98, 0.004, "white", 0),
            (r, 0.01, "pump", 0.0), (r, h * 0.76, "pump", 0.85), (r * 0.9, h * 0.86, "pump", 0.95),
            (r * 0.62, h * 0.93, "pump", 1.0), (0.0135, h * 0.975, "white", 0), (0.0135, h, "white", 0), (0.0, h, "white", 0)]
    m.lathe(prof, 20, "plastic", sy=sy)
    m.lathe([(0.0158, h - 0.002, "pump_collar", 0), (0.0162, h, "pump_collar", 0.1), (0.0162, h + 0.013, "pump_collar", 0.9),
             (0.0145, h + 0.0145, "grey", 0), (0.0055, h + 0.0148, "grey", 0), (0.0, h + 0.0148, "grey", 0)], 16, "plastic")
    m.lathe([(0.0042, h + 0.014, "white", 0), (0.0042, h + 0.034, "white", 0), (0.0, h + 0.034, "white", 0)], 8, "plastic")
    m.lathe([(0.0, h + 0.031, "white", 0), (0.0102, h + 0.031, "white", 0), (0.0108, h + 0.034, "white", 0),
             (0.0108, h + 0.046, "white", 0), (0.0095, h + 0.049, "white", 0), (0.0, h + 0.050, "white", 0)], 12, "plastic")
    m.tube([(0.0, -0.006, h + 0.043), (0.0, -0.03, h + 0.043), (0.0, -0.038, h + 0.040), (0.0, -0.041, h + 0.035)],
           0.0042, "plastic", "white", seg=8)
    return m


# ---------------------------------------------------------------- тюбики
def tube_standing(label, w, h, cap_r, cap_h, cap_reg, cap_oval=1.0, seed=1):
    """Тюбик стоит на крышке: круглый у крышки, к верху сплющен в шов. Немного помят."""
    m = M()
    rnd = random.Random(seed)
    m.lathe([(0.0, 0.0, cap_reg, 0), (cap_r * 0.94, 0.0, cap_reg, 0), (cap_r, 0.0015, cap_reg, 0),
             (cap_r, cap_h - 0.0015, cap_reg, 0), (cap_r * 0.92, cap_h, cap_reg, 0), (cap_r * 0.62, cap_h + 0.001, cap_reg, 0)],
            16, "plastic", sy=cap_oval)
    r0 = cap_r * 0.62
    zs = [cap_h + 0.001, cap_h + 0.006, cap_h + (h - cap_h) * 0.22, cap_h + (h - cap_h) * 0.5,
          cap_h + (h - cap_h) * 0.75, cap_h + (h - cap_h) * 0.92, h]
    wx = [r0, w * 0.34, w * 0.40, w * 0.44, w * 0.47, w * 0.49, w * 0.5]
    wy = [r0, w * 0.27, w * 0.27, w * 0.22, w * 0.14, w * 0.07, 0.0016]
    rings = []
    for k, (zz, ax, ay) in enumerate(zip(zs, wx, wy)):
        j = 1.0 + (rnd.uniform(-0.05, 0.05) if 1 < k < 6 else 0.0)            # помятость
        rings.append((zz, ax * j, ay * (2 - j), label, (zz - cap_h) / (h - cap_h), rnd.uniform(-0.001, 0.001) if 1 < k < 6 else 0))
    m.loft(rings, 16, "plastic")
    m.rbox(-w * 0.51, w * 0.51, -0.0018, 0.0018, h - 0.004, h + 0.009, 0.0008, "plastic", "crimp")   # шов с рифлением
    return m


# ---------------------------------------------------------------- миска, обёртка, обмылки
def bowl():
    m = M()
    prof = [(0.0, 0.0, "bowl_out", 0), (0.050, 0.0, "bowl_out", 0), (0.0545, 0.0035, "bowl_out", 0.05),
            (0.0675, 0.050, "bowl_out", 0.95), (0.0712, 0.0535, "white", 0), (0.0728, 0.0562, "white", 0),
            (0.0705, 0.0578, "white", 0), (0.0672, 0.0555, "bowl_in", 1.0), (0.0520, 0.0058, "bowl_in", 0.1),
            (0.044, 0.0042, "bowl_bottom", 1.0), (0.0, 0.0042, "bowl_bottom", 0.0)]
    m.lathe(prof, 28, "plastic")
    return m


def wrapper():
    """Мятая бумажная обёртка от мыла, лежит в миске и опирается на край (торчит над бортом)."""
    m = M()
    rnd = random.Random(7)
    ni, nk = 7, 5
    grid = []
    for i in range(ni):
        col = []
        for k in range(nk):
            u, v = i / (ni - 1), k / (nk - 1)
            x = -0.045 + 0.09 * u + 0.016 * (max(0.0, u - 0.5) * 2) ** 2   # задранный край ложится на борт
            y = -0.03 + 0.06 * v
            zz = 0.004 + 0.075 * (max(0.0, u - 0.5) * 2) ** 1.6          # правый край задран выше борта миски
            zz += 0.004 * math.sin(u * 9 + v * 3) + rnd.uniform(-0.0015, 0.0015)
            if abs(u - 0.4) < 0.08:
                zz += 0.003                                               # залом
            col.append(Vector((x, y, zz)))
        grid.append(col)
    m.sheet(grid, "matte", "wrapper", "white")
    return m


def soap_bits():
    """Обмылки: два плоских кусочка, края размыты водой."""
    m = M()
    for (x, y, sx, sy, hh, a) in ((0.0, 0.0, 0.028, 0.018, 0.007, 20), (0.026, 0.012, 0.016, 0.011, 0.005, -35)):
        m.rbox(-sx / 2, sx / 2, -sy / 2, sy / 2, 0.0, hh, min(sy, hh) * 0.45, "matte", "soap",
               xf=T(x, y, 0) @ rot("Z", a), segs=2)
    return m


# ---------------------------------------------------------------- банка, целлофан, палочка
def glass_jar():
    """Пустая стеклянная банка без крышки: пузатое тело, плечо, горло с резьбой (средний ярус)."""
    m = M()
    H = 0.112
    prof = [(0.0, 0.0025, None, 0.0), (0.036, 0.0, None, 0.02), (0.0418, 0.003, None, 0.04), (0.0444, 0.012, None, 0.1),
            (0.0458, 0.045, None, 0.4), (0.0452, 0.075, None, 0.68), (0.0428, 0.087, None, 0.78), (0.0385, 0.0945, None, 0.85),
            (0.0368, 0.0975, None, 0.88), (0.0378, 0.1, None, 0.9), (0.0378, 0.1025, None, 0.92), (0.0367, 0.1035, None, 0.93),
            (0.0378, 0.1055, None, 0.95), (0.0378, 0.108, None, 0.97), (0.0368, H - 0.001, None, 0.99),
            (0.0352, H, None, 1.0), (0.0338, H - 0.0015, None, 1.0), (0.0338, 0.097, None, 0.88), (0.0412, 0.088, None, 0.8),
            (0.0428, 0.075, None, 0.68), (0.0432, 0.045, None, 0.4), (0.0418, 0.012, None, 0.1), (0.037, 0.0065, None, 0.06),
            (0.0, 0.006, None, 0.05)]
    m.lathe(prof, 24, "jar")
    return m


def cellophane():
    """Мятый кусок прозрачного пакета."""
    m = M()

    def wob(a, z):                                                # без случайностей: соседние грани совпадают
        return 1.0 + 0.28 * math.sin(3 * a + 1.3) * math.cos(2 * a) + 0.08 * math.sin(a * 7.3 + z * 410)
    m.lathe([(0.0, 0.0005, None, 0), (0.016, 0.001, None, 0.3), (0.022, 0.006, None, 0.6), (0.017, 0.013, None, 0.8),
             (0.008, 0.016, None, 0.9), (0.0, 0.015, None, 1)], 12, "jar", sx=1.3, sy=0.9, wob=wob)
    return m


def stick():
    """Палочка-пилка вдоль переднего края среднего яруса: тонкая, к одному концу заострена."""
    m = M()
    path = [(-0.078 + 0.156 * k / 10, 0.0, 0.0042) for k in range(11)]
    m.tube(path, 0.0042, "matte", "stick", seg=8, caps=True)
    m.lathe([(0.0042, 0.0, "stick", 0), (0.0028, 0.008, "stick", 0.5), (0.0005, 0.016, "stick", 1), (0.0, 0.0165, "stick", 1)],
            8, "matte", xf=T(0.078, 0, 0.0042) @ rot("Y", 90))
    return m


# ---------------------------------------------------------------- рулончик, тряпочка, бумажка
def roll():
    """Белый рулончик (ватный/бинт) лежит вдоль края верхнего яруса."""
    m = M()
    r, L = 0.0185, 0.088
    wob = lambda a, z: 1.0 + 0.03 * math.sin(5 * a) + 0.02 * math.sin(z * 90)
    xf = T(-L / 2, 0, r) @ rot("Y", 90)
    m.lathe([(0.0, 0.0, "white", 0), (r * 0.7, 0.0, "white", 0), (r * 0.97, 0.0015, "roll", 0), (r, 0.004, "roll", 0.05),
             (r, L - 0.004, "roll", 0.95), (r * 0.97, L - 0.0015, "roll", 1), (r * 0.7, L, "white", 0), (0.0, L, "white", 0)],
            14, "matte", xf=xf, wob=wob)
    return m


def cloth_blue():
    """Голубая тряпочка, сложенная в несколько раз, лежит под рулончиком."""
    m = M()
    rnd = random.Random(5)
    grid = []
    for i in range(6):
        col = []
        for k in range(4):
            x, y = -0.05 + 0.1 * i / 5, -0.032 + 0.064 * k / 3
            col.append(Vector((x, y, 0.0035 + 0.0025 * math.sin(i * 1.7 + k) + rnd.uniform(-0.0008, 0.0008))))
        grid.append(col)
    m.sheet(grid, "matte", "cloth_blue")
    m.tube([(-0.05, -0.032, 0.0022), (0.05, -0.032, 0.0026)], 0.0022, "matte", "cloth_blue", seg=6)   # край складки
    return m


def leaflet():
    """Сложенная пополам бумажка-инструкция, одна половина приподнята."""
    m = M()
    grid = []
    for i in range(7):
        u = i / 6
        col = []
        for k in range(3):
            v = k / 2
            x = -0.04 + 0.08 * u
            zz = 0.001 + (0.016 * (u - 0.5) * 2 if u > 0.5 else 0.0) + 0.0015 * math.sin(v * 3 + u * 5)
            col.append(Vector((x if u <= 0.5 else -0.0 + 0.08 * (u - 0.5) * 0.96, -0.026 + 0.052 * v, zz)))
        grid.append(col)
    m.sheet(grid, "matte", "leaflet", "white")
    return m


# ---------------------------------------------------------------- сетка-мочалка
def net_cloth(seed=11):
    """Вязаная сетка перекинута через передний край нижнего стекла: кусок лежит на стекле, перегиб по канту,
    длинный конец висит до борта ванны; ниже середины — загнутый слой (складка), низ рваный.
    Начало — на переднем краю стекла (верх), -Y — наружу от полки, X — вдоль края."""
    m = M()
    rnd = random.Random(seed)
    # путь в плоскости (наружу, вверх): от стекла, через край, вниз
    path = [(-0.055, 0.0016), (-0.035, 0.0018), (-0.016, 0.002), (-0.004, 0.0024), (0.004, 0.0006), (0.0088, -0.006),
            (0.0102, -0.016), (0.0106, -0.03), (0.0112, -0.06), (0.0125, -0.09), (0.0175, -0.108), (0.0215, -0.122),
            (0.017, -0.136), (0.0135, -0.16), (0.0135, -0.2), (0.0145, -0.24), (0.016, -0.28), (0.0175, -0.32),
            (0.018, -0.35)]
    ni = 13
    grid = []
    lens = [0.0]
    for a, b in zip(path, path[1:]):
        lens.append(lens[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    tear = [rnd.uniform(0.0, 0.06) for _ in range(ni)]
    for i in range(ni):
        u = i / (ni - 1)
        col = []
        for k, (o, zz) in enumerate(path):
            s = lens[k] / lens[-1]
            half = 0.030 + 0.042 * min(1.0, max(0.0, s - 0.1) * 1.6)     # у канта собрана, к низу шире
            x = (u - 0.5) * 2 * half + 0.006 * math.sin(s * 7 + i) - 0.03 * s ** 2   # низ уходит влево, как на фото
            sway = 0.004 * math.sin(u * 6 + s * 9) * min(1.0, s * 3)
            sway += (0.009 * math.sin(u * math.pi * 3.0 + s * 2.5 + 0.7) + 0.004 * math.sin(u * 17 + s * 5)) * \
                min(1.0, max(0.0, s - 0.12) * 4)                          # вертикальные складки
            if k == len(path) - 1:
                zz += tear[i]                                             # рваный низ
            col.append(Vector((x, -o - sway, zz)))
        grid.append(col)
    uv = lambda i, k: (grid[i][k].x / 0.1, lens[k] / 0.1)
    m.sheet(grid, "net", None, None, uv=uv)
    return m


# ---------------------------------------------------------------- игрушка
def toy_star():
    """Розовая звезда-игрушка с лицом и зелёными шортами висит на светлом шнурке.
    Начало — ось стойки на высоте узла; петля шнурка обхватывает стойку, фигурка висит перед ней, лицом в -Y."""
    m = M()
    n = 40
    cz = -0.048                                                     # центр фигурки под узлом
    k = 1.3                                                         # фигурка ~6 см, как на фото
    fy = -(PR + 0.0145)                                             # фигурка перед стойкой
    out = []
    for j in range(n):
        ph = math.radians(90 + 360.0 * j / n)
        rr = (0.0175 + 0.0105 * math.cos(5 * (ph - math.radians(90)))) * k
        if math.sin(ph) < -0.3:
            rr *= 0.92                                                # «ноги» чуть короче
        out.append((rr * math.cos(ph), rr * math.sin(ph)))
    rings = [(1.0, 0.0), (0.82, -0.0052 * k), (0.5, -0.0082 * k), (0.18, -0.0092 * k)]
    tuv = lambda x, zz: (0.5 + x / (0.06 * k), 0.5 + zz / (0.06 * k))
    for side in (1, -1):                                              # перед (-Y) и зад
        for (s0, y0), (s1, y1) in zip(rings, rings[1:]):
            for j in range(n):
                a, b = out[j], out[(j + 1) % n]
                q = [(a[0] * s0, y0 * side, a[1] * s0), (b[0] * s0, y0 * side, b[1] * s0),
                     (b[0] * s1, y1 * side, b[1] * s1), (a[0] * s1, y1 * side, a[1] * s1)]
                q = [(x, y + fy, zz + cz) for x, y, zz in q]
                uvs = [tuv(x, zz - cz) for x, _, zz in q]
                if side < 0:
                    q, uvs = q[::-1], uvs[::-1]
                m.face(q, uvs, "plastic", "toy")
        cen = (0.0, rings[-1][1] * side + fy, cz)
        for j in range(n):
            a, b = out[j], out[(j + 1) % n]
            s1 = rings[-1][0]
            yy = rings[-1][1] * side + fy
            tri = [(a[0] * s1, yy, a[1] * s1 + cz), (b[0] * s1, yy, b[1] * s1 + cz), cen]
            uvs = [tuv(x, zz - cz) for x, _, zz in tri]
            if side < 0:
                tri, uvs = tri[::-1], uvs[::-1]
            m.face(tri, uvs, "plastic", "toy")
    top = cz + (0.0175 + 0.0105) * k
    rl = PR + 0.0014
    m.tube([(0.0, fy, top - 0.002), (0.001, fy + 0.002, top + 0.016), (0.0, -rl - 0.0035, -0.006), (0.0, -rl, 0.0)],
           0.0012, "matte", "cord", seg=5)
    m.tube([(rl * math.sin(2 * math.pi * k / 14), -rl * math.cos(2 * math.pi * k / 14), 0.0) for k in range(15)],
           0.0012, "matte", "cord", seg=5, caps=False)                              # петля вокруг стойки
    return m


# ---------------------------------------------------------------- список вещей и места
ITEMS = {
    "bt_cs_bottle_white": bottle_white,
    "bt_cs_can_red": lambda: spray_can("can_red", 0.0265, 0.186),
    "bt_cs_can_plum": lambda: spray_can("can_plum", 0.0265, 0.194),
    "bt_cs_can_gold": lambda: spray_can("can_gold", 0.0265, 0.19),
    "bt_cs_roll": roll,
    "bt_cs_cloth_blue": cloth_blue,
    "bt_cs_bowl": bowl,
    "bt_cs_wrapper": wrapper,
    "bt_cs_soap_bits": soap_bits,
    "bt_cs_jar": glass_jar,
    "bt_cs_cellophane": cellophane,
    "bt_cs_stick": stick,
    "bt_cs_tube_teal": lambda: tube_standing("tube_teal", 0.05, 0.15, 0.0125, 0.02, "black", 1.0, 3),
    "bt_cs_bottle_navy": bottle_navy,
    "bt_cs_tube_white": lambda: tube_standing("tube_white", 0.062, 0.168, 0.0215, 0.017, "white", 0.68, 4),
    "bt_cs_can_black": lambda: spray_can("can_black", 0.025, 0.168, cap="full", cap_reg="black"),
    "bt_cs_pump": pump_bottle,
    "bt_cs_can_gel": lambda: spray_can("can_gel", 0.0272, 0.188, cap="full", cap_reg="red_cap"),
    "bt_cs_leaflet": leaflet,
    "bt_cs_net": net_cloth,
    "bt_cs_toy_star": toy_star,
}


def face_out(th, tweak=0.0):
    """Поворот вещи по Z, чтобы её перед (-Y) смотрел наружу от угла (по радиусу) + небольшой разворот."""
    return 90.0 - th + tweak


# (узел, модель, x, y, z, поворот Z) в рамке полки. У миски, обёртки, обмылков, банки и сетки — места, которые
# автор поправил в редакторе 2026-12-14; остальное — по фото: вещи стоят вдоль переднего края, как на снимках.
U_BOWL = (0.0832, -0.1564)                       # миска (узел + сдвиг меша, поправленный автором)
U_JAR = (0.12, -0.0606)
PLACES = [
    # верхний ярус, слева (у стены за ванной) направо (к раковине)
    ("BottleWhite", "bt_cs_bottle_white", *polar(71, 0.158), Z[2], face_out(71, -12)),
    ("CanRed", "bt_cs_can_red", *polar(63, 0.206), Z[2], face_out(63, 8)),
    ("CanPlum", "bt_cs_can_plum", *polar(48.5, 0.207), Z[2], face_out(48.5, -6)),
    ("CanGold", "bt_cs_can_gold", *polar(34, 0.205), Z[2], face_out(34, 4)),
    ("ClothBlue", "bt_cs_cloth_blue", *polar(19, 0.19), Z[2], face_out(19, 6)),
    ("Roll", "bt_cs_roll", *polar(18, 0.196), Z[2] + 0.0055, face_out(18, -4)),
    # средний ярус
    ("Bowl", "bt_cs_bowl", *U_BOWL, Z[1], 0.0),
    ("Wrapper", "bt_cs_wrapper", U_BOWL[0] - 0.004, U_BOWL[1] + 0.004, Z[1] + 0.0042, 152.0),
    ("SoapBits", "bt_cs_soap_bits", U_BOWL[0] + 0.014, U_BOWL[1] - 0.02, Z[1] + 0.0042, 30.0),
    ("Jar", "bt_cs_jar", *U_JAR, Z[1], 0.0),
    ("Cellophane", "bt_cs_cellophane", *polar(42, 0.214), Z[1], 25.0),
    ("Stick", "bt_cs_stick", *polar(31, 0.236), Z[1], face_out(31, -3)),
    ("TubeTeal", "bt_cs_tube_teal", *polar(14.5, 0.2), Z[1], face_out(14.5, -20)),
    # нижний ярус
    ("BottleNavy", "bt_cs_bottle_navy", *polar(76.5, 0.192), Z[0], face_out(76.5, -15)),
    ("TubeWhite", "bt_cs_tube_white", *polar(63, 0.203), Z[0], face_out(63, 10)),
    ("CanBlack", "bt_cs_can_black", *polar(52, 0.15), Z[0], face_out(52, 10)),
    ("Pump", "bt_cs_pump", *polar(45.5, 0.205), Z[0], face_out(45.5, 32)),
    ("CanGel", "bt_cs_can_gel", *polar(31.5, 0.192), Z[0], face_out(31.5, -15)),
    ("Leaflet", "bt_cs_leaflet", *polar(16, 0.215), Z[0] + 0.0001, face_out(16, 25)),
    ("Net", "bt_cs_net", *polar(67.8, R - 0.0015), Z[0], face_out(67.8)),
    ("ToyStar", "bt_cs_toy_star", PB[0], PB[1], Z[0] - GT - RR - 0.014, face_out(TH_B, 0)),
]

B2G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))      # оси Blender → Godot


def godot_xf(x, y, z, rz):
    mb = T(x, y, z) @ rot("Z", rz)
    mg = B2G @ mb @ B2G.inverted()
    basis = [[mg[i][j] for j in range(3)] for i in range(3)]
    origin = [FRAME[0] + mg[0][3], FRAME[1] + mg[1][3], FRAME[2] + mg[2][3]]
    return basis, origin


def export(ob, sc, fname):
    for o in sc.objects:
        o.select_set(o is ob or o.parent is ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(MODELS, fname + ".gltf")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    patch_alpha(path)


def patch_alpha(path):
    """Экспортёр пишет любую прозрачность как BLEND; сетке нужен вырез по маске (alpha scissor) — правим JSON."""
    mask = {v[0] for v in MATS.values() if v[4] == "MASK"}
    d = json.load(open(path, encoding="utf-8"))
    hit = False
    for mt in d.get("materials", []):
        if mt.get("name") in mask:
            mt["alphaMode"], mt["alphaCutoff"] = "MASK", 0.5
            hit = True
    if hit:
        json.dump(d, open(path, "w", encoding="utf-8"), indent=1)


def camel(fname):
    return "Bt" + "".join(p.capitalize() for p in fname[3:].split("_"))


def build():
    sc = bpy.data.scenes.get("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    col = bpy.data.collections.get("BathroomCornerShelf")
    if not col:
        col = bpy.data.collections.new("BathroomCornerShelf")
        sc.collection.children.link(col)
    old = bpy.data.objects.get("BtCornerShelf_nocol")              # старая полка из build_bathroom_decor.py
    for name in [o.name for o in col.objects] + (["BtCornerShelf_nocol"] if old else []):
        o = bpy.data.objects.get(name)
        if o:
            me = o.data
            bpy.data.objects.remove(o)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)
    report = []
    show = Vector((-1.5, -1.5, 0))                                 # где показать собранную полку в Blender
    # полка: хром и стекло — одна модель из двух мешей
    fr, gl = corner_shelf()
    me_f, me_g = fr.finish("BtCornerShelf_nocol", 35), gl.finish("BtCornerShelfGlass_nocol", 20)
    ob_f = bpy.data.objects.new("BtCornerShelf_nocol", me_f)
    ob_g = bpy.data.objects.new("BtCornerShelfGlass_nocol", me_g)
    for o in (ob_f, ob_g):
        col.objects.link(o)
    for o in sc.objects:
        o.select_set(o in (ob_f, ob_g))
    bpy.context.view_layer.objects.active = ob_f
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "bt_corner_shelf.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    ob_f.location = ob_g.location = show
    report.append(f"bt_corner_shelf: {tris(me_f)} + стекло {tris(me_g)}")
    meshes = {}
    for fname, fn in ITEMS.items():
        vis = camel(fname) + "_nocol"
        me = fn().finish(vis, 40)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        export(ob, sc, fname)
        meshes[fname] = ob
        report.append(f"{fname}: {tris(me)}")
    places = []
    used = set()
    for node, model, x, y, z, rz in PLACES:
        ob = meshes[model]
        if model in used:
            ob = ob.copy()
            col.objects.link(ob)
        used.add(model)
        ob.matrix_world = T(*show) @ T(x, y, z) @ rot("Z", rz)
        basis, origin = godot_xf(x, y, z, rz)
        places.append({"name": node, "model": model, "basis": basis, "origin": origin})
    json.dump(places, open(os.path.join(ROOT, "blender", "bt_corner_shelf_places.json"), "w", encoding="utf-8"), indent=1)
    print("\n".join(report))
    print("всего треугольников:", sum(tris(o.data) for o in col.objects if o.type == "MESH" and o.users_collection))
    return report


if __name__ == "__main__":
    build()
