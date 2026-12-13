"""Раковина в ванной квартиры 47 и то, что на ней лежит — по фото автора
docs/references/bathroom/01_sink_mirror.webp и 05_sink_closeup.webp (2026-12-13, «сделай качественнее»).

Каждая вещь — отдельная модель в locations/apartment/models/:
  bt_sink            — фаянсовая подвесная раковина (форма — bt_sink_shape.py): полочка у стены, толстый
                       скруглённый борт, овальная чаша, хромовый слив с решёткой, щель перелива нарисована;
                       снизу выпуск с гайкой и белый пластиковый сифон в стену. Атлас bt_sink.png.
  bt_soap_dish_mint  — мятная овальная мыльница с бортиком и рифлёным дном;
  bt_soap_dish_white — белая прямоугольная мыльница: корытце и вкладыш-решётка с прорезями;
  bt_soap_worn       — обмылок-«галька» (лежит в мятной);
  bt_soap_bar        — кусок мыла со скруглёнными краями (лежит в белой);
  bt_sponge          — губка: жёлтый поролон и чёрный абразивный слой сверху.
  Мелочи — атлас bt_sink_smalls.png. Текстуры рисует build_bt_sink_tex.py (запускать раньше).

Раньше раковина была в build_bathroom_fixtures.py, мыльницы и щётка — в build_bathroom_smalls.py.

Оси Blender: X = X Godot, -Y = +Z Godot (от стены к нам), Z вверх. Начало раковины — на полу у стены под
серединой; начало мелочей — центр дна. Узлы в Godot: Bathroom/Fixtures/Sink, Bathroom/Smalls/Sink/...
Запуск в живом Blender (Blender MCP Pro):
    exec(open(r"<проект>/blender/build_bt_sink.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import importlib
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
sys.path.insert(0, os.path.join(ROOT, "blender"))
import bt_sink_shape as S  # noqa: E402
importlib.reload(S)

MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures")


class Mesh:
    def __init__(self):
        self.bm = bmesh.new()
        self.uvl = self.bm.loops.layers.uv.new("UVMap")

    def face(self, pts, uvs):
        f = self.bm.faces.new([self.bm.verts.new(tuple(p)) for p in pts])
        for loop, q in zip(f.loops, uvs):
            loop[self.uvl].uv = q
        return f

    def finish(self, name, mat, sharp=55):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(sharp))
        me.materials.append(mat)
        return me


def material(name, tex):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
    t.image.reload()
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


# ================================================================ раковина
def ring_pts(z, f, n):
    a = S.angle(np.arange(n) / n)
    x, y = f(a)
    return [(float(x[k]), float(y[k]), z) for k in range(n)]


def sweep(m, section):
    rings, rv, n = S.SECTIONS[section], S.RING_V[section], S.N
    pts = [ring_pts(z, f, n) for z, f in rings]
    for j in range(len(rings) - 1):
        for k in range(n):
            k1 = (k + 1) % n
            q = [pts[j][k], pts[j][k1], pts[j + 1][k1], pts[j + 1][k]]
            if section == "deck":
                uvs = [S.deck_uv(p[0], p[1]) for p in q]
            elif section == "drain":
                uvs = [S.drain_uv(p[0], p[1]) for p in q]
            else:
                uvs = [S.uv_of(section, uu, vv) for uu, vv in
                       ((k / n, rv[j]), ((k + 1) / n, rv[j]), ((k + 1) / n, rv[j + 1]), (k / n, rv[j + 1]))]
            m.face(q, uvs)
    return pts


def tube(m, path, r, uvf, seg=8, caps=True):
    path = [Vector(p) for p in path]
    tang = [(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized() for i in range(len(path))]
    up = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tang[0].cross(up).normalized()
    rings = []
    for t, p in zip(tang, path):
        nrm = (nrm - t * nrm.dot(t)).normalized()
        b = t.cross(nrm)
        rings.append([p + (nrm * math.cos(2 * math.pi * s / seg) + b * math.sin(2 * math.pi * s / seg)) * r
                      for s in range(seg)])
    L = len(path) - 1
    for i in range(L):
        a, c = rings[i], rings[i + 1]
        for s in range(seg):
            s1 = (s + 1) % seg
            m.face([a[s], a[s1], c[s1], c[s]],
                   [uvf(s / seg, i / L), uvf((s + 1) / seg, i / L), uvf((s + 1) / seg, (i + 1) / L), uvf(s / seg, (i + 1) / L)])
    if caps:
        m.face(list(reversed(rings[0])), [uvf(0.5, 0.0)] * seg)
        m.face(rings[-1], [uvf(0.5, 1.0)] * seg)


def lathe(m, prof, seg, center, uvf):
    """Тело вращения вокруг вертикали через center; prof — [(r, z)] снизу вверх."""
    cx, cy = center
    for i in range(len(prof) - 1):
        (r0, z0), (r1, z1) = prof[i], prof[i + 1]
        for s in range(seg):
            a0, a1 = 2 * math.pi * s / seg, 2 * math.pi * (s + 1) / seg
            q = [(cx + r0 * math.cos(a0), cy + r0 * math.sin(a0), z0), (cx + r0 * math.cos(a1), cy + r0 * math.sin(a1), z0),
                 (cx + r1 * math.cos(a1), cy + r1 * math.sin(a1), z1), (cx + r1 * math.cos(a0), cy + r1 * math.sin(a0), z1)]
            uvs = [uvf(s / seg, i / (len(prof) - 1)), uvf((s + 1) / seg, i / (len(prof) - 1)),
                   uvf((s + 1) / seg, (i + 1) / (len(prof) - 1)), uvf(s / seg, (i + 1) / (len(prof) - 1))]
            if r0 < 1e-7:
                q, uvs = q[1:], uvs[1:]
            elif r1 < 1e-7:
                q, uvs = q[:3], uvs[:3]
            m.face(q, uvs)


def region_uv(reg, size=S.SIZE, table=None):
    x0, y0, x1, y1 = (table or S.REG)[reg]
    return lambda u, v: ((x0 + 2 + u * (x1 - x0 - 4)) / size, 1 - (y0 + 2 + v * (y1 - y0 - 4)) / size)


def sink():
    m = Mesh()
    for sec in ("under", "apron", "deck", "bowl", "drain"):
        pts = sweep(m, sec)
        if sec == "drain":                                        # решётка слива — крышка внутри кольца
            m.face(pts[-1], [S.drain_uv(p[0], p[1]) for p in pts[-1]])
    # снизу: гайка выпуска, труба, сифон в стену (белый пластик)
    dx, dy = S.D
    zb = S.ZB - 0.014
    lathe(m, [(0.0, zb - 0.035), (0.024, zb - 0.035), (0.026, zb - 0.02), (0.026, zb + 0.004), (0.05, zb + 0.004)],
          10, S.D, region_uv("nut"))
    tube(m, [(dx, dy, zb - 0.034), (dx, dy, 0.60), (dx, dy, 0.53), (dx, dy + 0.025, 0.475), (dx, dy + 0.09, 0.46),
             (dx, -0.06, 0.465), (dx, 0.0, 0.47)], 0.019, region_uv("pipe"), seg=8)
    return m


# ================================================================ мелочи
def ellipse_ring(rx, ry, z, n, cx=0.0, cy=0.0):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n), z) for k in range(n)]


def rrect_ring(hx, hy, r, z, per=3):
    pts = []
    for (cx, cy), a0 in (((hx - r, -hy + r), -90), ((hx - r, hy - r), 0), ((-hx + r, hy - r), 90), ((-hx + r, -hy + r), 180)):
        for k in range(per + 1):
            a = math.radians(a0 + 90 * k / per)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def loft(m, rings, uvf, close_top=True, close_bottom=False):
    """Кольца снизу вверх (одинаковой длины, против часовой сверху); грани наружу."""
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            k1 = (k + 1) % n
            q = [a[k], a[k1], b[k1], b[k]]
            m.face(q, [uvf(p) for p in q])
    if close_top:
        m.face(rings[-1], [uvf(p) for p in rings[-1]])
    if close_bottom:
        m.face(list(reversed(rings[0])), [uvf(p) for p in reversed(rings[0])])


def soap_dish_mint():
    """Овал 0,135 × 0,10: ножка, наружная стенка, скруглённый бортик, внутри неглубокое рифлёное дно."""
    m = Mesh()
    uvf = lambda p: S.small_uv("mint", p[0], p[1])
    rx, ry, n = 0.066, 0.049, 24
    prof = [(0.84, 0.0), (0.88, 0.003), (0.97, 0.012), (1.0, 0.016), (0.985, 0.0185), (0.955, 0.0185),
            (0.93, 0.015), (0.86, 0.0075), (0.78, 0.0055), (0.45, 0.0045)]
    rings = [ellipse_ring(rx * s, ry * s, z, n) for s, z in prof]
    loft(m, rings, uvf, close_bottom=True)
    return m


def soap_dish_white():
    """Прямоугольная 0,12 × 0,09: корытце со скруглёнными углами и вкладыш-решётка, приподнятый над дном."""
    m = Mesh()
    uvf = lambda p: S.small_uv("white", p[0], p[1])
    tray = [rrect_ring(0.052, 0.037, 0.010, 0.0), rrect_ring(0.056, 0.041, 0.012, 0.004),
            rrect_ring(0.060, 0.045, 0.014, 0.019), rrect_ring(0.0595, 0.0445, 0.014, 0.0225),
            rrect_ring(0.0565, 0.0415, 0.012, 0.0225), rrect_ring(0.0545, 0.0395, 0.011, 0.006),
            rrect_ring(0.050, 0.035, 0.009, 0.004)]
    loft(m, tray, uvf, close_bottom=True)
    grate = [rrect_ring(0.053, 0.038, 0.010, 0.006), rrect_ring(0.053, 0.038, 0.010, 0.0125),
             rrect_ring(0.0505, 0.0355, 0.009, 0.0135), rrect_ring(0.048, 0.033, 0.008, 0.011)]
    loft(m, grate, uvf)
    return m


def soap_worn():
    """Обмылок-«галька»: плоский овал, снизу почти плоский, сверху выпуклый."""
    m = Mesh()
    uvf = lambda p: S.small_uv("soap_worn", p[0], p[1])
    rx, ry, n = 0.039, 0.022, 16
    prof = [(0.80, 0.0), (0.95, 0.002), (1.0, 0.006), (0.93, 0.011), (0.72, 0.0155), (0.36, 0.0175)]
    loft(m, [ellipse_ring(rx * s, ry * s, z, n) for s, z in prof], uvf, close_bottom=True)
    return m


def soap_bar():
    """Кусок мыла 0,075 × 0,048 × 0,02 со скруглёнными краями (верх чуть выпуклый)."""
    m = Mesh()
    uvf = lambda p: S.small_uv("soap_bar", p[0], p[1])
    rings = [rrect_ring(0.034, 0.020, 0.012, 0.0), rrect_ring(0.0375, 0.0235, 0.015, 0.004),
             rrect_ring(0.0375, 0.0235, 0.015, 0.014), rrect_ring(0.034, 0.020, 0.012, 0.019),
             rrect_ring(0.026, 0.013, 0.008, 0.0205)]
    loft(m, rings, uvf, close_bottom=True)
    return m


def sponge():
    """Губка 0,10 × 0,068: жёлтый поролон 0,026 и чёрный абразив 0,007 сверху (чуть шире и неровно)."""
    m = Mesh()
    body = [rrect_ring(0.049, 0.032, 0.006, z, per=2) for z in (0.0, 0.026)]
    n = len(body[0])
    per = [0.0]
    for k in range(n):
        a, b = body[0][k], body[0][(k + 1) % n]
        per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    tot = per[-1]
    for k in range(n):
        k1 = (k + 1) % n
        q = [body[0][k], body[0][k1], body[1][k1], body[1][k]]
        u0, u1 = per[k] / tot, per[k + 1] / tot
        m.face(q, [S.small_unwrap("sponge", u0, 1.0), S.small_unwrap("sponge", u1, 1.0),
                   S.small_unwrap("sponge", u1, 0.0), S.small_unwrap("sponge", u0, 0.0)])
    m.face(list(reversed(body[0])), [S.small_unwrap("sponge", 0.5, 0.95)] * n)
    pad = [rrect_ring(0.0495, 0.0325, 0.006, z, per=2) for z in (0.0255, 0.033)]
    loft(m, pad, lambda p: S.small_uv("pad", p[0], p[1]))
    # абразив неровный: углы чуть приподняты/опущены
    for v in m.bm.verts:
        if v.co.z > 0.03:
            v.co.z += 0.0012 * math.sin(v.co.x * 90) * math.cos(v.co.y * 70)
    return m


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


ITEMS = [
    # файл, объект, функция, атлас, рамка коллизии
    ("bt_sink", "BtSink", sink, "sink", (-0.25, 0.25, -0.42, 0.0, 0.64, 0.84)),
    ("bt_soap_dish_mint", "BtSoapDishMint", soap_dish_mint, "smalls", None),
    ("bt_soap_dish_white", "BtSoapDishWhite", soap_dish_white, "smalls", None),
    ("bt_soap_worn", "BtSoapWorn", soap_worn, "smalls", None),
    ("bt_soap_bar", "BtSoapBar", soap_bar, "smalls", None),
    ("bt_sponge", "BtSponge", sponge, "smalls", None),
]


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def build():
    sc = bpy.data.scenes.get("Bathroom") or bpy.context.scene
    if bpy.context.window:
        bpy.context.window.scene = sc
    mats = {"sink": material("BtSink", "bt_sink.png"), "smalls": material("BtSinkSmalls", "bt_sink_smalls.png")}
    col = bpy.data.collections.get("BathroomSink")
    if not col:
        col = bpy.data.collections.new("BathroomSink")
        sc.collection.children.link(col)
    report = []
    for i, (fname, oname, fn, mk, colbox) in enumerate(ITEMS):
        vis, cn = oname + "_nocol", oname + "Col-colonly"
        for nm in (vis, cn):
            ob = bpy.data.objects.get(nm)
            if ob:
                bpy.data.objects.remove(ob)
        me = fn().finish(vis, mats[mk])
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        sel = [ob]
        if colbox:
            cob = bpy.data.objects.new(cn, box_mesh(cn, colbox))
            col.objects.link(cob)
            sel.append(cob)
        report.append(f"{fname}: {tris(me)}")
        for o in sc.objects:
            o.select_set(o in sel)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        x = 4.0 + (0.0 if i == 0 else 0.6 + 0.18 * i)
        for o in sel:
            o.location = (x, 12.0, 0.0)
        for o in sel[1:]:
            o.hide_set(True)
    print(", ".join(report))
    return report


if __name__ == "__main__":
    build()
