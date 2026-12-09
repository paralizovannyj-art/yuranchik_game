"""Дверь и сантехника ванной квартиры 47 — по фото автора docs/references/bathroom/01, 02, 04:
  bt_door_frame — деревянная коробка проёма 0,80 × 2,05: обшивка по толщине стены (0,25 м), наличники
                  с обеих сторон, тёмно-коричневый порог;
  bt_door       — белое полотно 0,745 × 2,02 × 0,04: филёнки (верхняя с аркой) нарисованы, круглая
                  коричневая ручка с двух сторон. Начало — низ у петель, полотно идёт по +X;
  bt_bath       — стальная ванна 1,5 × 0,7: широкий борт, чаша со спинкой у ног, слив и перелив у изголовья,
                  под бортом видно «брюхо» и ножки. Начало — угол у стены у ног (x = 0), ванна по +X,
                  перед — к -Y; изголовье (слив) на x = 1,5;
  bt_sink       — подвесная раковина 0,50 × 0,42, верх 0,82 м; слив нарисован в чаше; сифон. Начало — у стены
                  под серединой раковины, на полу;
  bt_mixer      — советский смеситель на стене: корпус, эксцентрики, два вентиля-«барашка», длинный
                  поворотный нос над раковиной, переключатель на душ. Начало — у стены в центре корпуса;
  bt_shower     — шланг от смесителя, провисает в ванну и поднимается к держателю, лейка на держателе.
                  Начало — то же, что у смесителя.

Атлас locations/apartment/textures/bt_fixtures.png (прямоугольники — blender/bathroom_fixtures_atlas.json,
делает build_bathroom_textures.py → make_fixtures). Помощники (Model) — из build_kitchen_details.py.

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх. Куда ставить узлы — PLACES ниже.

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_bathroom_fixtures.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
lib = {"__name__": "kitchen_details_lib"}
exec(open(os.path.join(ROOT, "blender", "build_kitchen_details.py"), encoding="utf-8").read(), lib)
lib["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bathroom_fixtures_atlas.json"), encoding="utf-8"))
lib["SIZE"] = 512.0
Model, tris, remove = lib["Model"], lib["tris"], lib["remove"]
MODELS = lib["MODELS"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "bt_fixtures.png")

# узел в Godot: (путь в Bathroom, позиция x, y, z, поворот по Y в градусах)
MIXER_AT = (-9.50, 9.45, -0.71)               # над краем ванны, излив до середины раковины (фото 01)
PLACES = {
    "bt_door_frame": ("Doors/DoorFrame", (-8.45, 8.40, 0.47), -90),
    "bt_door": ("Doors/Door", (-8.47, 8.42, 0.8425), 20),        # 90 — закрыта, 75 — прикрыта (щель), 20 — открыта наружу на 70° (фото 04)
    "bt_bath": ("Fixtures/Bath", (-10.15, 8.40, 0.79), 90),
    "bt_sink": ("Fixtures/Sink", (-9.20, 8.40, -0.71), 0),       # край раковины над корзиной для белья (фото 01)
    "bt_mixer": ("Fixtures/Mixer", MIXER_AT, 0),
    "bt_shower": ("Fixtures/Shower", MIXER_AT, 0),
}


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def rrect(x0, x1, y0, y1, r, n=4):
    """Скруглённый прямоугольник против часовой (вид сверху), 4·(n+1) точек."""
    pts = []
    for (cx, cy), a0 in (((x1 - r, y0 + r), -90), ((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90), ((x0 + r, y0 + r), 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def strip(m, ra, za, rb, zb, reg, va, vb, outward=False):
    """Полоса между двумя кольцами одинаковой длины. outward=False — грани смотрят внутрь кольца/вверх."""
    n = len(ra)
    for k in range(n):
        k1 = (k + 1) % n
        u0, u1 = k / n, (k + 1) / n
        pa, pa1 = (ra[k][0], ra[k][1], za), (ra[k1][0], ra[k1][1], za)
        pb, pb1 = (rb[k][0], rb[k][1], zb), (rb[k1][0], rb[k1][1], zb)
        if outward:
            m.face([pb, pb1, pa1, pa], reg, [(u0, vb), (u1, vb), (u1, va), (u0, va)])
        else:
            m.face([pa, pa1, pb1, pb], reg, [(u0, va), (u1, va), (u1, vb), (u0, vb)])


def cap(m, ring, z, reg, uvf, down=False):
    pts = [(x, y, z) for x, y in ring]
    if down:
        pts = list(reversed(pts))
    m.face(pts, reg, [uvf(p[0], p[1]) for p in pts])


def tube(m, pts, r, reg, seg=6, caps=True):
    pts = [Vector(p) for p in pts]
    tang = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
    up = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
    n = tang[0].cross(up).normalized()
    rings = []
    for t, p in zip(tang, pts):
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        rings.append([p + (n * math.cos(2 * math.pi * s / seg) + b * math.sin(2 * math.pi * s / seg)) * r
                      for s in range(seg)])
    last = len(pts) - 1
    for i in range(last):
        a, c = rings[i], rings[i + 1]
        for s in range(seg):
            s1 = (s + 1) % seg
            m.face([a[s], a[s1], c[s1], c[s]], reg,
                   [(0.0, s / seg), (0.0, (s + 1) / seg), (1.0, (s + 1) / seg), (1.0, s / seg)])
    if caps:
        m.face(list(reversed(rings[0])), reg, [(0.5, 0.5)] * seg)
        m.face(rings[-1], reg, [(0.5, 0.5)] * seg)


def disc(m, c, normal, r, reg, seg=10, depth=0.004):
    """Плоский диск (слив, перелив) с коротким бортиком."""
    nrm = Vector(normal).normalized()
    a = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
    e1 = nrm.cross(a).normalized()
    e2 = nrm.cross(e1)
    c = Vector(c)
    ring = [c + (e1 * math.cos(2 * math.pi * s / seg) + e2 * math.sin(2 * math.pi * s / seg)) * r for s in range(seg)]
    top = [p + nrm * depth for p in ring]
    m.face(top, reg,
           [(0.5 + 0.5 * math.cos(2 * math.pi * s / seg), 0.5 + 0.5 * math.sin(2 * math.pi * s / seg)) for s in range(seg)])
    for s in range(seg):
        s1 = (s + 1) % seg
        m.face([ring[s], ring[s1], top[s1], top[s]], reg, [(0, 0), (1, 0), (1, 1), (0, 1)])


# ---------------------------------------------------------------- коробка двери
def door_frame():
    m = Model()
    hw, d, h = 0.40, 0.25, 2.05           # полупроём, толщина стены, высота проёма
    j, cw, ct = 0.025, 0.07, 0.015        # обшивка, ширина и толщина наличника
    m.rbox(-hw, -hw + j, -d, 0, 0, h, 0.0, "frame")
    m.rbox(hw - j, hw, -d, 0, 0, h, 0.0, "frame")
    m.rbox(-hw, hw, -d, 0, h - j, h, 0.0, "frame")
    for y0, y1 in ((0.0, ct), (-d - ct, -d)):                 # коридор (+Y) и ванная (-Y)
        m.rbox(-hw - cw, -hw, y0, y1, 0, h + cw, 0.003, "frame")
        m.rbox(hw, hw + cw, y0, y1, 0, h + cw, 0.003, "frame")
        m.rbox(-hw - cw, hw + cw, y0, y1, h, h + cw, 0.003, "frame")
    m.rbox(-hw + j, hw - j, -d, 0, 0, 0.018, 0.004, "threshold", top="threshold")
    return m


# ---------------------------------------------------------------- полотно
DW, DH, DT = 0.745, 2.02, 0.04


def door():
    m = Model()
    t2 = DT / 2
    # лицевые стороны: рисунок филёнок с обеих сторон (на обратной — зеркально, чтобы ручка совпала)
    m.face([(0, -t2, 0), (DW, -t2, 0), (DW, -t2, DH), (0, -t2, DH)], "door",
           [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    m.face([(DW, t2, 0), (0, t2, 0), (0, t2, DH), (DW, t2, DH)], "door",
           [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)])
    for pts in ([(0, t2, 0), (0, -t2, 0), (0, -t2, DH), (0, t2, DH)],
                [(DW, -t2, 0), (DW, t2, 0), (DW, t2, DH), (DW, -t2, DH)],
                [(0, -t2, DH), (DW, -t2, DH), (DW, t2, DH), (0, t2, DH)],
                [(0, t2, 0), (DW, t2, 0), (DW, -t2, 0), (0, -t2, 0)]):
        m.face(pts, "white", [(0, 0), (1, 0), (1, 1), (0, 1)])
    kx, kz = DW - 0.065, 1.00
    for side in (-1, 1):                  # ручка-кнопка: шейка и шар-«гриб»
        y = side * t2
        m.lathe([(0.026, 0.0, "knob", 0), (0.026, 0.006, "knob", 0.1), (0.009, 0.008, "knob", 0.2),
                 (0.009, 0.040, "knob", 0.5), (0.024, 0.050, "knob", 0.7), (0.026, 0.065, "knob", 0.9),
                 (0.0, 0.072, "knob", 1.0)], 8, xf=T(kx, y, kz) @ rot("X", -90 * side))
    # петли
    for z in (0.25, 1.75):
        tube(m, [(0.0, t2 + 0.004, z), (0.0, t2 + 0.004, z + 0.10)], 0.007, "chrome", seg=6)
    return m


# ---------------------------------------------------------------- ванна
BL, BW, BH = 1.50, 0.70, 0.60


def bath():
    m = Model()
    outer = rrect(0, BL, -BW, 0, 0.05)
    inner = rrect(0.055, BL - 0.055, -BW + 0.055, -0.055, 0.12)
    ruv = lambda x, y: (x / BL, (y + BW) / BW)
    strip(m, outer, BH, inner, BH, "bath_rim", 0.0, 1.0)                     # плоский борт
    lip = rrect(0, BL, -BW, 0, 0.05)
    strip(m, outer, BH, lip, BH - 0.04, "bath_rim", 1.0, 0.6, outward=True)   # отогнутый край борта
    belly = rrect(0.16, BL - 0.08, -BW + 0.10, -0.06, 0.16)
    strip(m, lip, BH - 0.04, belly, 0.20, "enamel_out", 1.0, 0.0, outward=True)
    cap(m, belly, 0.20, "enamel_out", ruv, down=True)
    # чаша: у ног (x = 0) пологая спинка, у изголовья (x = BL) стенка круче
    rings = [(BH, inner),
             (BH - 0.03, rrect(0.06, BL - 0.06, -BW + 0.06, -0.06, 0.12)),
             (0.42, rrect(0.17, BL - 0.09, -BW + 0.09, -0.09, 0.14)),
             (0.24, rrect(0.36, BL - 0.13, -BW + 0.13, -0.13, 0.11))]
    vs = [1.0, 0.95, 0.55, 0.1]
    for (za, ra), (zb, rb), va, vb in zip(rings, rings[1:], vs, vs[1:]):
        strip(m, ra, za, rb, zb, "enamel_in", va, vb)
    cap(m, rings[-1][1], 0.24, "enamel_in", lambda x, y: (x / BL, (y + BW) / BW))
    disc(m, (BL - 0.22, -BW / 2, 0.24), (0, 0, 1), 0.035, "drain", seg=10)       # слив
    disc(m, (BL - 0.095, -BW / 2, 0.47), (-1, 0, 0.15), 0.03, "drain", seg=10)   # перелив
    tube(m, [(BL - 0.10, -BW / 2 + 0.06, 0.40), (BL - 0.14, -BW / 2 + 0.07, 0.40)], 0.006, "chrome", seg=5)
    for x in (0.30, BL - 0.22):            # ножки под «брюхом»
        for y in (-BW + 0.16, -0.12):
            m.rbox(x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.0, 0.21, 0.005, "dark")
    return m


# ---------------------------------------------------------------- раковина
def sink():
    m = Model()
    z1 = 0.82
    outer = rrect(-0.25, 0.25, -0.42, 0.0, 0.13)
    inner = rrect(-0.215, 0.215, -0.385, -0.03, 0.10)
    suv = lambda x, y: (0.47 + x, min(1.0, max(0.0, 0.25 + (y + 0.20) * 1.6)))
    strip(m, outer, z1, inner, z1, "white", 0, 1)
    lip = rrect(-0.25, 0.25, -0.42, 0.0, 0.13)
    strip(m, outer, z1, lip, z1 - 0.03, "sink_out", 1.0, 0.8, outward=True)
    under = rrect(-0.17, 0.17, -0.30, -0.02, 0.10)
    strip(m, lip, z1 - 0.03, under, 0.64, "sink_out", 0.8, 0.0, outward=True)
    cap(m, under, 0.64, "white", lambda x, y: (0.5, 0.5), down=True)
    rings = [(z1, inner), (z1 - 0.02, rrect(-0.21, 0.21, -0.38, -0.035, 0.10)),
             (z1 - 0.09, rrect(-0.15, 0.15, -0.32, -0.08, 0.09)), (z1 - 0.14, rrect(-0.07, 0.07, -0.27, -0.13, 0.06))]
    for (za, ra), (zb, rb) in zip(rings, rings[1:]):
        n = len(ra)
        for k in range(n):
            k1 = (k + 1) % n
            pts = [(ra[k][0], ra[k][1], za), (ra[k1][0], ra[k1][1], za), (rb[k1][0], rb[k1][1], zb), (rb[k][0], rb[k][1], zb)]
            m.face(pts, "sink_in", [suv(p[0], p[1]) for p in pts])
    cap(m, rings[-1][1], z1 - 0.14, "sink_in", suv)
    # сифон: вниз из-под чаши и назад в стену
    tube(m, [(0.0, -0.20, 0.66), (0.0, -0.20, 0.50), (0.0, -0.17, 0.44), (0.0, -0.10, 0.44), (0.0, 0.0, 0.46)],
         0.018, "white", seg=6)
    return m


# ---------------------------------------------------------------- смеситель
def mixer():
    m = Model()
    yb = -0.065                               # ось корпуса от стены
    tube(m, [(-0.085, yb, 0.0), (0.085, yb, 0.0)], 0.020, "chrome", seg=8)
    for x in (-0.075, 0.075):
        tube(m, [(x, 0.0, 0.0), (x, yb + 0.01, 0.0)], 0.011, "chrome", seg=6, caps=False)
        m.lathe([(0.030, 0.0, "chrome", 0), (0.030, 0.006, "chrome", 0.3), (0.0, 0.012, "chrome", 1.0)], 10,
                xf=T(x, 0.0, 0.0) @ rot("X", 90))                                # чашка-отражатель у стены
        tube(m, [(x, yb, 0.0), (x, yb - 0.012, 0.045)], 0.014, "chrome", seg=8)  # головка вентиля, чуть к нам
        hx = T(x, yb - 0.014, 0.055) @ rot("X", -15)
        for a in (0, 90):                                                    # «барашек» крестом
            m.rbox(-0.028, 0.028, -0.006, 0.006, 0.0, 0.010, 0.003, "chrome", xf=hx @ rot("Z", a))
        m.lathe([(0.010, 0.0, "chrome", 0), (0.010, 0.016, "chrome", 0.8), (0.0, 0.018, "chrome", 1.0)], 8, xf=hx)
    # переключатель на душ спереди
    tube(m, [(0.0, yb - 0.018, 0.0), (0.0, yb - 0.040, 0.0)], 0.008, "chrome", seg=6)
    m.rbox(-0.004, 0.004, yb - 0.045, yb - 0.036, -0.02, 0.02, 0.002, "chrome")
    # длинный нос: вниз из корпуса, потом над раковиной
    tube(m, [(0.02, yb, -0.015), (0.025, yb - 0.005, -0.045), (0.08, yb - 0.04, -0.055),
             (0.30, yb - 0.135, -0.068), (0.32, yb - 0.145, -0.085)], 0.010, "chrome", seg=6)
    tube(m, [(0.32, yb - 0.145, -0.085), (0.32, yb - 0.145, -0.098)], 0.012, "chrome", seg=6)
    # выход на шланг снизу слева
    tube(m, [(-0.05, yb, -0.015), (-0.05, yb, -0.040)], 0.009, "chrome", seg=6)
    return m


def shower():
    m = Model()
    yb = -0.065
    hose = [(-0.05, yb, -0.040), (-0.055, yb - 0.01, -0.12), (-0.08, yb - 0.05, -0.30), (-0.12, -0.15, -0.44),
            (-0.16, -0.17, -0.49), (-0.21, -0.14, -0.40), (-0.25, -0.10, -0.20), (-0.28, -0.07, 0.02),
            (-0.36, -0.055, 0.18), (-0.39, -0.05, 0.30)]           # лейка на держателе ≈ 1,45 м от пола (фото 01)
    tube(m, hose, 0.0075, "hose", seg=6)
    # держатель на стене и ручка лейки
    m.rbox(-0.405, -0.375, -0.035, 0.0, 0.29, 0.35, 0.005, "chrome")
    tube(m, [(-0.39, -0.045, 0.30), (-0.395, -0.06, 0.37), (-0.40, -0.075, 0.45)], 0.012, "chrome", seg=6)
    hx = T(-0.405, -0.085, 0.495) @ rot("X", -35)
    m.lathe([(0.0, 0.0, "drain", 0.5), (0.050, 0.0, "drain", 1.0), (0.052, 0.012, "chrome", 0.3),
             (0.040, 0.030, "chrome", 0.8), (0.0, 0.034, "chrome", 1.0)], 12, xf=hx, planar=("drain",))
    return m


ITEMS = [
    ("bt_door_frame", "BtDoorFrame", door_frame, None),
    ("bt_door", "BtDoor", door, None),
    ("bt_bath", "BtBath", bath, (0, BL, -BW, 0, 0, BH)),
    ("bt_sink", "BtSink", sink, (-0.25, 0.25, -0.42, 0, 0.62, 0.84)),
    ("bt_mixer", "BtMixer", mixer, None),
    ("bt_shower", "BtShower", shower, None),
]


def box_mesh(name, b):
    x0, x1, y0, y1, z0, z1 = b
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                       (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    bm.to_mesh(me)
    bm.free()
    return me


def material():
    mt = bpy.data.materials.get("BtFixtures") or bpy.data.materials.new("BtFixtures")
    mt.use_nodes = True
    mt.use_backface_culling = True
    nt = mt.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(TEX, check_existing=True)
    img.reload()
    tn = nt.nodes.get("BtTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "BtTex"
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return mt


def build():
    sc = bpy.data.scenes.get("Bathroom") or bpy.data.scenes.new("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("BathroomFixtures")
    if not col:
        col = bpy.data.collections.new("BathroomFixtures")
        sc.collection.children.link(col)
    report, x_show = [], 0.0
    for fname, oname, fn, colbox in ITEMS:
        vis, cn = oname + "_nocol", oname + "Col-colonly"
        remove(vis)
        remove(cn)
        me = fn().finish(vis, sharp=45)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        sel = [ob]
        if colbox:
            cob = bpy.data.objects.new(cn, box_mesh(cn, colbox))
            col.objects.link(cob)
            sel.append(cob)
        report.append(f"{fname}: {tris(me)} tris")
        for o in sc.objects:
            o.select_set(o in sel)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        for o in sel:
            o.location = (x_show, 0, 0)
        for o in sel[1:]:
            o.hide_set(True)
        x_show += 1.8
    print("\n".join(report))


if __name__ == "__main__":
    build()
