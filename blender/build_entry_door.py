"""Входная дверь квартиры 47 и её стальная коробка (две отдельные модели).

Полотно 0,86 × 2,03 м, стальное, открывается наружу (в подъезд):
  • изнутри обито дерматином со стёжкой ромбами — ромбы вспучены геометрией (сетка: шляпки гвоздей
    внизу, середины ромбов на 1 см выше), рисунок и свет — в текстуре (blender/build_entry_door_tex.py);
  • снаружи — молотковая эмаль с выдавленной филёнкой, две петли-«бочонка», табличка «47»
    (отдельный объект — у соседской двери его можно спрятать);
  • глазок: снаружи хромированный ободок с линзой, изнутри латунный окуляр;
  • ручки-рычаги с двух сторон на длинных накладках, нижний замок (цилиндр), верхний замок —
    снаружи круглая накладка с личинкой, изнутри «вертушка».
Начало координат — ось петель: нижний угол полотна у петель на его наружной плоскости.
Оси Blender: X — по ширине (0 у петель → 0,86 у ручки), −Y — наружу (в подъезд), Z — вверх.
В Godot: +Z модели смотрит в подъезд.

Коробка (entry_door_frame) — в тех же осях, ставится в ту же точку, что и полотно:
стойки и перемычка через всю толщину стены, стальной порог, наличник-полоса по стене снаружи.

Глазок для Godot: точка PEEP (центр линзы) — её же берёт world/peephole.gd (через узел Peephole в сцене).

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_entry_door.py", encoding="utf-8").read(), {"__name__": "__main__"})
Строит в отдельной сцене «EntryDoor», чужие сцены не трогает.
"""
import math
import os

import bmesh
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() \
    else r"C:\Users\mrs\Documents\yuranchik_game"
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "ap_entry_door.png")
OUT_DOOR = os.path.join(ROOT, "locations", "apartment", "models", "entry_door.gltf")
OUT_FRAME = os.path.join(ROOT, "locations", "apartment", "models", "entry_door_frame.gltf")

# --- полотно (те же числа — в build_entry_door_tex.py)
W, H = 0.86, 2.03
Z0 = 0.012                  # зазор над порогом
T_STEEL = 0.060             # стальной короб полотна
T_PAD = 0.072               # плоскость дерматина
PUFF = 0.010                # вспучивание ромба
BORDER = 0.06
DIAM_X, DIAM_Z = 4, 8
PEEP = (W / 2, 1.52)        # глазок: x, высота от низа полотна
HANDLE = (W - 0.065, 1.00)  # ручка: x, высота
LOCK_LOW = 0.89             # личинка нижнего замка
LOCK_TOP = 1.30             # верхний замок

# --- атлас 512×512, прямоугольники в пикселях (x0, y0, x1, y1) от левого верхнего угла
S = 512.0
R_IN = (0, 0, 208, 512)
R_OUT = (216, 0, 424, 512)
SW = {n: (432, i * 64, 512, (i + 1) * 64) for i, n in
      enumerate(["edge", "brass", "chrome", "lens", "rubber", "plate", "cord", "sill"])}

# --- коробка: проём в стене 0,90 × 2,05, стена 0,15; наружная плоскость стены на Y = 0,075
JAMB = 0.04
OPEN_X = (-0.02, 0.88)
OPEN_TOP = 2.05
WALL_Y = (0.075, 0.225)     # стена по толщине (от наружной плоскости полотна внутрь)
FLANGE = 0.05               # наличник снаружи
FLANGE_Y = (0.055, 0.065)


def uv_rect(r, u, v):
    """u, v ∈ 0..1 внутри прямоугольника атласа (v = 0 внизу) → UV Blender."""
    x0, y0, x1, y1 = r
    return ((x0 + (x1 - x0) * u) / S, 1.0 - (y1 - (y1 - y0) * v) / S)


def scene():
    sc = bpy.data.scenes.get("EntryDoor") or bpy.data.scenes.new("EntryDoor")
    bpy.context.window.scene = sc
    return sc


def material():
    m = bpy.data.materials.get("ApEntryDoor") or bpy.data.materials.new("ApEntryDoor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(TEX, check_existing=True)
    img.reload()
    tn = nt.nodes.get("DoorTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "DoorTex"
    tn.image = img
    tn.interpolation = "Linear"
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return m


class Mesh:
    """Набор граней с UV в атлас; каждая грань — список (вершина, uv)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()

    def face(self, pts, uvs):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        for loop, uv in zip(f.loops, uvs):
            loop[self.uv].uv = uv
        return f

    def box(self, x0, x1, y0, y1, z0, z1, region, faces=None, mode="swatch"):
        """Коробка; region — ключ SW (плашка) или ('out'/'in'). faces — какие стороны строить."""
        c = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        sides = {
            "-y": (0, 4, 5, 1), "+y": (2, 3, 7, 6), "-x": (0, 1, 3, 2),
            "+x": (4, 6, 7, 5), "-z": (0, 2, 6, 4), "+z": (1, 5, 7, 3),
        }
        for k, idx in sides.items():
            if faces and k not in faces:
                continue
            pts = [c[i] for i in idx]
            uvs = []
            for p in pts:
                if mode == "face":
                    r = R_OUT if region == "out" else R_IN
                    uvs.append(uv_rect(r, p[0] / W, (p[2] - Z0) / H))
                else:
                    # плашка: проекция по самой длинной стороне грани
                    ax = [i for i in range(3) if "xyz"[i] not in k]
                    a = (p[ax[0]] - (x0, y0, z0)[ax[0]]) / max(1e-6, (x1, y1, z1)[ax[0]] - (x0, y0, z0)[ax[0]])
                    b = (p[ax[1]] - (x0, y0, z0)[ax[1]]) / max(1e-6, (x1, y1, z1)[ax[1]] - (x0, y0, z0)[ax[1]])
                    uvs.append(uv_rect(SW[region], 0.1 + 0.8 * a, 0.1 + 0.8 * b))
            self.face(pts, uvs)

    def cyl(self, cx, cz, y0, y1, r, region, seg=10, cap0=True, cap1=True, cap_region=None):
        """Цилиндр вдоль Y (глазок, накладки, ручки)."""
        ring0, ring1 = [], []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring0.append((cx + r * math.cos(a), y0, cz + r * math.sin(a)))
            ring1.append((cx + r * math.cos(a), y1, cz + r * math.sin(a)))
        for i in range(seg):
            j = (i + 1) % seg
            self.face([ring0[i], ring0[j], ring1[j], ring1[i]],
                      [uv_rect(SW[region], 0.1 + 0.8 * i / seg, 0.2), uv_rect(SW[region], 0.1 + 0.8 * (i + 1) / seg, 0.2),
                       uv_rect(SW[region], 0.1 + 0.8 * (i + 1) / seg, 0.8), uv_rect(SW[region], 0.1 + 0.8 * i / seg, 0.8)])
        cr = cap_region or region
        cuv = lambda p: uv_rect(SW[cr], 0.5 + 0.4 * (p[0] - cx) / r, 0.5 + 0.4 * (p[2] - cz) / r)
        if cap0:
            self.face(ring0, [cuv(p) for p in ring0])
        if cap1:
            pts = list(reversed(ring1))
            self.face(pts, [cuv(p) for p in pts])

    def finish(self, name, sc, mat):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        me = bpy.data.meshes.get(name) or bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.clear()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        return ob


def quilt(m):
    """Дерматин изнутри: сетка по линиям ромбов, середины ромбов вспучены; рёбра сетки — по шнуру."""
    dx = (W - 2 * BORDER) / DIAM_X
    dz = (H - 2 * BORDER) / DIAM_Z
    xs = [0.0] + [BORDER + i * dx / 2 for i in range(DIAM_X * 2 + 1)] + [W]
    zs = [0.0] + [BORDER + j * dz / 2 for j in range(DIAM_Z * 2 + 1)] + [H]
    nx, nz = len(xs), len(zs)

    def y_at(i, j):
        if 1 <= i <= nx - 2 and 1 <= j <= nz - 2 and (i - 1 + j - 1) % 2 == 1:
            return T_PAD + PUFF
        return T_PAD

    bm = m.bm
    verts = [[bm.verts.new((xs[i], y_at(i, j), Z0 + zs[j])) for j in range(nz)] for i in range(nx)]
    for i in range(nx - 1):
        for j in range(nz - 1):
            a, b, c, d = verts[i][j], verts[i + 1][j], verts[i + 1][j + 1], verts[i][j + 1]
            # диагональ — та, что соединяет шляпки (низкие вершины): по ней идёт шнур
            nail_ac = (i - 1 + j - 1) % 2 == 0
            tris = [(a, b, c), (a, c, d)] if nail_ac else [(a, b, d), (b, c, d)]
            for t in tris:
                # смотрит внутрь квартиры (+Y): обход против часовой при взгляде с +Y
                f = bm.faces.new((t[0], t[2], t[1]))
                for loop in f.loops:
                    p = loop.vert.co
                    loop[m.uv].uv = uv_rect(R_IN, p.x / W, (p.z - Z0) / H)
    # торцы подбивки: от стали до дерматина по периметру
    for (x0, x1, z0, z1) in ((0, W, 0, 0), (0, W, H, H), (0, 0, 0, H), (W, W, 0, H)):
        pts = [(x0, T_STEEL, Z0 + z0), (x1, T_STEEL, Z0 + z1), (x1, T_PAD, Z0 + z1), (x0, T_PAD, Z0 + z0)]
        m.face(pts, [uv_rect(SW["cord"], 0.1, 0.1), uv_rect(SW["cord"], 0.9, 0.1),
                     uv_rect(SW["cord"], 0.9, 0.9), uv_rect(SW["cord"], 0.1, 0.9)])


def lever(m, y_face, side):
    """Ручка-рычаг: шток от накладки, рычаг к петлям, кончик загнут к двери. side = −1 снаружи, +1 изнутри."""
    hx, hz = HANDLE
    out = lambda d: y_face + side * d
    m.cyl(hx, hz, out(0.008), out(0.045), 0.011, "brass", seg=8)
    y0, y1 = sorted((out(0.040), out(0.058)))
    m.box(hx - 0.125, hx + 0.012, y0, y1, hz - 0.009, hz + 0.009, "brass")
    y2, y3 = sorted((out(0.022), out(0.058)))
    m.box(hx - 0.140, hx - 0.120, y2, y3, hz - 0.011, hz + 0.008, "brass")


def build_door(sc, mat):
    m = Mesh()
    # стальной короб: наружная сторона — лицо в атласе, торцы — тёмная сталь
    m.box(0, W, 0, T_STEEL, Z0, Z0 + H, "out", faces=["-y"], mode="face")
    m.box(0, W, 0, T_STEEL, Z0, Z0 + H, "edge", faces=["-x", "+x", "-z", "+z"])
    quilt(m)
    # --- глазок
    px, pz = PEEP[0], Z0 + PEEP[1]
    m.cyl(px, pz, -0.006, 0.0, 0.016, "chrome", seg=12, cap0=True, cap1=False)      # ободок снаружи
    m.cyl(px, pz, -0.008, -0.006, 0.008, "lens", seg=10, cap0=True, cap1=False)     # линза снаружи
    m.cyl(px, pz, T_PAD, T_PAD + 0.004, 0.019, "brass", seg=12, cap0=False, cap1=True)   # шайба изнутри
    m.cyl(px, pz, T_PAD + 0.004, T_PAD + 0.022, 0.0125, "brass", seg=12, cap0=False, cap1=True,
          cap_region="lens")                                                         # окуляр
    # --- накладки ручки и нижнего замка с двух сторон
    hx, hz = HANDLE
    for y_face, side in ((0.0, -1), (T_PAD, 1)):
        y0, y1 = sorted((y_face, y_face + side * 0.008))
        m.box(hx - 0.026, hx + 0.026, y0, y1, LOCK_LOW - 0.07, hz + 0.08, "brass")
        lever(m, y_face, side)
        # личинка нижнего замка
        ly0, ly1 = sorted((y_face + side * 0.008, y_face + side * 0.014))
        m.cyl(hx, LOCK_LOW, ly0, ly1, 0.010, "chrome", seg=8, cap0=side < 0, cap1=side > 0)
        m.box(hx - 0.0015, hx + 0.0015, ly0 - 0.0008, ly1 + 0.0008, LOCK_LOW - 0.007, LOCK_LOW + 0.004, "rubber")
    # --- верхний замок: снаружи накладка с личинкой, изнутри вертушка
    lx = HANDLE[0]
    m.cyl(lx, LOCK_TOP, -0.006, 0.0, 0.024, "chrome", seg=12, cap0=True, cap1=False)
    m.box(lx - 0.0015, lx + 0.0015, -0.0068, -0.0058, LOCK_TOP - 0.010, LOCK_TOP + 0.010, "rubber")
    m.cyl(lx, LOCK_TOP, T_PAD, T_PAD + 0.006, 0.022, "brass", seg=12, cap0=False, cap1=True)
    m.box(lx - 0.006, lx + 0.006, T_PAD + 0.006, T_PAD + 0.024, LOCK_TOP - 0.022, LOCK_TOP + 0.022, "brass")
    door = m.finish("EntryDoor_nocol", sc, mat)
    hinges = Mesh()
    for z in (0.25, 1.72):
        # цилиндр вдоль Z: строим как вдоль Y и поворачиваем
        seg, r, h = 8, 0.011, 0.13
        ring0 = [(r * math.cos(2 * math.pi * i / seg) - 0.002, -0.012 + r * math.sin(2 * math.pi * i / seg), Z0 + z)
                 for i in range(seg)]
        ring1 = [(p[0], p[1], p[2] + h) for p in ring0]
        for i in range(seg):
            j = (i + 1) % seg
            hinges.face([ring0[i], ring0[j], ring1[j], ring1[i]],
                        [uv_rect(SW["edge"], 0.1 + 0.8 * i / seg, 0.1), uv_rect(SW["edge"], 0.1 + 0.8 * (i + 1) / seg, 0.1),
                         uv_rect(SW["edge"], 0.1 + 0.8 * (i + 1) / seg, 0.9), uv_rect(SW["edge"], 0.1 + 0.8 * i / seg, 0.9)])
        hinges.face(list(reversed(ring0)), [uv_rect(SW["edge"], 0.5, 0.5)] * seg)
        hinges.face(ring1, [uv_rect(SW["edge"], 0.5, 0.5)] * seg)
    hinge_ob = hinges.finish("EntryDoorHinges_nocol", sc, mat)
    # --- табличка «47» снаружи (отдельный объект)
    p = Mesh()
    pw, ph = 0.09, 0.072
    pz0 = Z0 + 1.64
    p.box(W / 2 - pw / 2, W / 2 + pw / 2, -0.003, 0.0, pz0, pz0 + ph, "plate", faces=["-y"])
    p.box(W / 2 - pw / 2, W / 2 + pw / 2, -0.003, 0.0, pz0, pz0 + ph, "brass", faces=["-x", "+x", "-z", "+z"])
    plate_ob = p.finish("EntryDoorNumber_nocol", sc, mat)
    # UV таблички: лицо — вся плашка «47», а не середина (box кладёт 0.1..0.9) — перекладываем
    me = plate_ob.data
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        if poly.normal.y < -0.5:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                u = (v.x - (W / 2 - pw / 2)) / pw
                uvl[li].uv = uv_rect(SW["plate"], u, (v.z - pz0) / ph)
    # петли и табличка — дети полотна (ворочаются вместе с ним)
    for ob in (hinge_ob, plate_ob):
        ob.parent = door
    return door


def build_frame(sc, mat):
    m = Mesh()
    y0, y1 = WALL_Y[0] - 0.01, WALL_Y[1]
    # стойки и перемычка — через всю толщину стены (видны изнутри как откосы)
    m.box(OPEN_X[0], OPEN_X[0] + JAMB, y0, y1, 0.0, OPEN_TOP, "edge")
    m.box(OPEN_X[1] - JAMB, OPEN_X[1], y0, y1, 0.0, OPEN_TOP, "edge")
    m.box(OPEN_X[0] + JAMB, OPEN_X[1] - JAMB, y0, y1, OPEN_TOP - JAMB, OPEN_TOP, "edge")
    # порог
    m.box(OPEN_X[0] + JAMB, OPEN_X[1] - JAMB, y0, y1, 0.0, 0.02, "sill")
    # наличник снаружи по стене
    f0, f1 = FLANGE_Y
    m.box(OPEN_X[0] - FLANGE, OPEN_X[0], f0, f1, 0.0, OPEN_TOP + FLANGE, "edge")
    m.box(OPEN_X[1], OPEN_X[1] + FLANGE, f0, f1, 0.0, OPEN_TOP + FLANGE, "edge")
    m.box(OPEN_X[0], OPEN_X[1], f0, f1, OPEN_TOP, OPEN_TOP + FLANGE, "edge")
    # уплотнитель (чёрная резина) по четверти — виден в щели
    m.box(OPEN_X[0] + JAMB, OPEN_X[0] + JAMB + 0.006, y0 - 0.002, y0 + 0.012, 0.02, OPEN_TOP - JAMB, "rubber")
    m.box(OPEN_X[1] - JAMB - 0.006, OPEN_X[1] - JAMB, y0 - 0.002, y0 + 0.012, 0.02, OPEN_TOP - JAMB, "rubber")
    return m.finish("EntryDoorFrame_nocol", sc, mat)


def export(sc, obs, path):
    for o in sc.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE", use_selection=True,
                              export_keep_originals=True, export_apply=True, export_yup=True,
                              use_active_scene=True)
    print("saved", path)


def build():
    sc = scene()
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена EntryDoor включена — запустите скрипт ещё раз")
    mat = material()
    door = build_door(sc, mat)
    frame = build_frame(sc, mat)
    frame.location.x = 0.0
    tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    kids = [c for c in door.children]
    print("entry_door tris:", tris(door) + sum(tris(c) for c in kids), " frame tris:", tris(frame))
    export(sc, [door] + kids, OUT_DOOR)
    export(sc, [frame], OUT_FRAME)
    return door, frame


if __name__ == "__main__":
    build()
