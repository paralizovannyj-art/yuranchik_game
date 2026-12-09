"""Навесное ванной квартиры 47 — по фото автора docs/references/bathroom/01, 02:
  bt_mirror        — зеркало 0,80 × 0,60 в матовой рамке (отражения нет — тёмное стекло с бликом);
  bt_wall_lamp     — круглый плафон-«ракушка» над зеркалом (выключен; свет — вместе со светом квартиры);
  bt_vent_grille   — решётка вентиляции вверху стены с раковиной;
  bt_corner_shelf  — угловая хромовая полка, 3 стеклянных яруса над изголовьем ванны: баллончики,
                     бутылки, банка, мыльница, сетка-мочалка висит с нижнего яруса;
  bt_sink_shelf    — хромовая полочка в два яруса над раковиной: стаканы со щётками, паста, баллончики;
  bt_towel_rail    — хромовая штанга на стене у двери;
  bt_towel_green   — мятное махровое полотенце на штанге;
  bt_towel_grey    — тёмно-серое вафельное полотенце поверх него, длиннее;
  bt_hook_sponges  — крючок на плитке над ванной, белая и розовая мочалки.

Атлас locations/apartment/textures/bt_decor.png (прямоугольники — blender/bathroom_decor_atlas.json,
делает build_bathroom_textures.py → make_decor). Помощники — из build_bathroom_fixtures.py.

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх. У вещей на стене начало — на стене
на уровне пола. Куда ставить узлы — PLACES ниже.

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_bathroom_decor.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bpy
from mathutils import Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
fx = {"__name__": "bathroom_fixtures_lib"}
exec(open(os.path.join(ROOT, "blender", "build_bathroom_fixtures.py"), encoding="utf-8").read(), fx)
fx["lib"]["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bathroom_decor_atlas.json"), encoding="utf-8"))
Model, tris, remove, MODELS = fx["Model"], fx["tris"], fx["remove"], fx["MODELS"]
T, rot, tube, rrect, strip, cap, disc = fx["T"], fx["rot"], fx["tube"], fx["rrect"], fx["strip"], fx["cap"], fx["disc"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "bt_decor.png")

# узел в Godot: (путь в Bathroom, позиция x, y, z, поворот по Y). 0 — на стене с раковиной (смотрит в +Z),
# 90 — на стене за ванной (смотрит в +X), -90 — на стене у двери (смотрит в -X)
PLACES = {
    "bt_mirror": ("Decor/Mirror", (-9.40, 8.40, -0.71), 0),
    "bt_wall_lamp": ("Lights/WallLamp", (-9.40, 8.40, -0.71), 0),
    "bt_vent_grille": ("Decor/VentGrille", (-10.12, 8.40, -0.71), 0),
    "bt_corner_shelf": ("Decor/CornerShelf", (-10.45, 8.40, -0.71), 0),
    "bt_sink_shelf": ("Decor/SinkShelf", (-9.40, 8.40, -0.71), 0),
    "bt_towel_rail": ("Decor/TowelRail", (-8.70, 8.40, -0.71), -90),
    "bt_towel_green": ("Decor/TowelGreen", (-8.70, 8.40, -0.71), -90),
    "bt_towel_grey": ("Decor/TowelGrey", (-8.70, 8.40, -0.71), -90),
    "bt_hook_sponges": ("Decor/HookSponges", (-10.45, 8.40, 0.05), 90),
}


def panel(m, x0, x1, z0, z1, d, reg, side="white"):
    """Плоская вещь на стене: лицо в -Y с рисунком, торцы — другим регионом."""
    m.face([(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], reg, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for pts in ([(x0, 0, z0), (x0, -d, z0), (x0, -d, z1), (x0, 0, z1)], [(x1, -d, z0), (x1, 0, z0), (x1, 0, z1), (x1, -d, z1)],
                [(x0, -d, z1), (x1, -d, z1), (x1, 0, z1), (x0, 0, z1)], [(x0, 0, z0), (x1, 0, z0), (x1, -d, z0), (x0, -d, z0)]):
        m.face(pts, side, [(0, 0), (1, 0), (1, 1), (0, 1)])


def cyl(m, x, y, z, r, h, reg, seg=8, top=None):
    """Цилиндр стоймя: бок — фото по кругу, верх — свой регион."""
    prof = [(0.0, 0.0, top or reg, 0), (r, 0.0, reg, 0.0), (r, h, top or reg, 1.0), (0.0, h, top or reg, 1.0)]
    m.lathe(prof, seg, xf=T(x, y, z), planar=(top,) if top else ())


def can_strip(m, x, y, z, r, h, k, n=3, seg=8):
    """Баллончик/бутылка с полосой фото: k-я из n полос региона по ширине."""
    rows = []
    for s in range(seg + 1):
        a = 2 * math.pi * s / seg
        rows.append((x + r * math.cos(a), y + r * math.sin(a)))
    u0, u1 = k / n, (k + 1) / n
    for s in range(seg):
        (xa, ya), (xb, yb) = rows[s], rows[s + 1]
        # перед (к -Y) — фото, зад — тоже фото (на полке крутят как угодно)
        m.face([(xa, ya, z), (xb, yb, z), (xb, yb, z + h), (xa, ya, z + h)], "cans" if n == 3 else "bottles",
               [(u0 + (u1 - u0) * s / seg, 0), (u0 + (u1 - u0) * (s + 1) / seg, 0),
                (u0 + (u1 - u0) * (s + 1) / seg, 1), (u0 + (u1 - u0) * s / seg, 1)])
    m.face([(x + r * math.cos(2 * math.pi * s / seg), y + r * math.sin(2 * math.pi * s / seg), z + h) for s in range(seg)],
           "c_grey", [(0.5, 0.5)] * seg)


# ---------------------------------------------------------------- зеркало, плафон, решётка
def mirror():
    m = Model()
    panel(m, -0.40, 0.40, 1.35, 1.95, 0.022, "mirror", side="chrome")
    return m


def wall_lamp():
    m = Model()
    xf = T(0, 0, 2.22) @ rot("X", 90)                       # ось плафона — от стены к нам (-Y)
    m.lathe([(0.0, 0.0, "c_white", 0), (0.115, 0.0, "c_white", 0), (0.115, 0.015, "lamp", 0.0),
             (0.105, 0.045, "lamp", 0.4), (0.075, 0.075, "lamp", 0.8), (0.0, 0.088, "lamp", 1.0)], 14,
            xf=xf, planar=("lamp",))
    return m


def vent_grille():
    m = Model()
    panel(m, -0.075, 0.075, 2.30, 2.55, 0.012, "vent", side="c_white")
    return m


# ---------------------------------------------------------------- угловая полка над ванной
def corner_shelf():
    m = Model()
    r, seg = 0.26, 6
    arc = lambda rr, a: (rr * math.cos(a), -rr * math.sin(a))      # четверть круга от стены 2 (+X) к стене 1 (-Y)
    tiers = (1.00, 1.20, 1.40)
    for z in tiers:
        pts = [(0.0, 0.0)] + [arc(r, math.pi / 2 * s / seg) for s in range(seg + 1)]
        top = [(x, y, z + 0.006) for x, y in pts]
        m.face(top[::-1], "glass", [(0.5 + x / (2 * r), 0.5 + y / (2 * r)) for x, y, _ in top[::-1]])
        m.face([(x, y, z) for x, y in pts], "glass", [(0.5, 0.5)] * len(pts))
        for s in range(seg):                                     # край стекла
            (xa, ya), (xb, yb) = arc(r, math.pi / 2 * s / seg), arc(r, math.pi / 2 * (s + 1) / seg)
            m.face([(xb, yb, z), (xa, ya, z), (xa, ya, z + 0.006), (xb, yb, z + 0.006)], "glass",
                   [(0, 0), (0.1, 0), (0.1, 1), (0, 1)])
        tube(m, [(*arc(r + 0.008, math.pi / 2 * s / seg), z + 0.03) for s in range(seg + 1)], 0.004, "chrome",
             seg=4, caps=False)
        for s in (0, seg // 2, seg):                             # стойки бортика
            x, y = arc(r + 0.008, math.pi / 2 * s / seg)
            tube(m, [(x, y, z), (x, y, z + 0.03)], 0.003, "chrome", seg=4, caps=False)
    for a in (0.0, math.pi / 2):                                 # стойки у стен
        x, y = arc(r * 0.92, a)
        x, y = (x, -0.012) if a == 0 else (0.012, y)
        tube(m, [(x, y, tiers[0] - 0.05), (x, y, tiers[-1] + 0.08)], 0.007, "chrome", seg=6)
    # верхний ярус: три баллончика (фото 02); средний: банка и мыльница; нижний: бутылки
    z = tiers[2] + 0.006
    for k, (x, y) in enumerate(((0.06, -0.15), (0.11, -0.09), (0.16, -0.04))):
        can_strip(m, x, y, z, 0.027, 0.19, k)
    z = tiers[1] + 0.006
    cyl(m, 0.07, -0.08, z, 0.04, 0.09, "glass", top="glass")
    m.rbox(0.12, 0.20, -0.16, -0.10, z, z + 0.025, 0.006, "c_white")
    z = tiers[0] + 0.006
    for k, (x, y, h) in enumerate(((0.05, -0.16, 0.17), (0.10, -0.10, 0.13), (0.16, -0.05, 0.15), (0.06, -0.06, 0.20))):
        can_strip(m, x, y, z, 0.022, h, k, n=4)
    # сетка-мочалка висит с нижнего яруса (фото 01, 02)
    tube(m, [(0.20, -0.16, 1.00), (0.21, -0.17, 0.90), (0.20, -0.16, 0.78), (0.19, -0.15, 0.70)], 0.035, "c_net",
         seg=5, caps=True)
    return m


# ---------------------------------------------------------------- полочка над раковиной
def sink_shelf():
    m = Model()
    w, d = 0.36, 0.13
    for z in (1.12, 1.30):
        ring = rrect(-w / 2, w / 2, -d, 0.0, 0.05, n=3)
        cap(m, ring, z + 0.005, "glass", lambda x, y: (0.5 + x / w, 0.5 + y / d))
        cap(m, ring, z, "glass", lambda x, y: (0.5, 0.5), down=True)
        tube(m, [(x, y, z + 0.035) for x, y in ring[1:-2]], 0.0035, "chrome", seg=4, caps=False)
    for x in (-w / 2 - 0.01, w / 2 + 0.01):                    # боковые стойки и держатели к стене
        tube(m, [(x, -d + 0.03, 1.08), (x, -d + 0.03, 1.38)], 0.006, "chrome", seg=6)
        tube(m, [(x, 0.0, 1.36), (x, -d + 0.03, 1.36)], 0.006, "chrome", seg=6)
        m.lathe([(0.018, 0.0, "chrome", 0), (0.018, 0.012, "chrome", 1), (0.0, 0.014, "chrome", 1)], 8,
                xf=T(x, 0, 1.36) @ rot("X", 90))
    # нижний ярус: два стакана со щётками и паста
    z = 1.125
    for cx, brushes in ((-0.07, ("c_blue", "c_mint", "c_pink")), (0.06, ("c_yellow", "c_red"))):
        cyl(m, cx, -0.06, z, 0.032, 0.085, "c_white", seg=10, top="c_grey")
        for k, col in enumerate(brushes):
            a = 2 * math.pi * k / len(brushes)
            bx, by = cx + 0.012 * math.cos(a), -0.06 + 0.012 * math.sin(a)
            tube(m, [(bx, by, z + 0.03), (bx + 0.03 * math.cos(a), by + 0.03 * math.sin(a), z + 0.19)], 0.005, col,
                 seg=4)
    m.rbox(-0.03, 0.15, -0.115, -0.09, z, z + 0.022, 0.008, "c_white")    # тюбик пасты спереди
    m.rbox(0.13, 0.155, -0.115, -0.09, z, z + 0.022, 0.004, "c_red")
    # верхний ярус: чёрные баллончики, тюбик стоймя, баночка (фото 01)
    z = 1.305
    for k, (x, h) in enumerate(((-0.13, 0.17), (-0.09, 0.15))):
        cyl(m, x, -0.06, z, 0.025, h, "c_black", seg=8, top="c_grey")
    cyl(m, 0.12, -0.06, z, 0.035, 0.16, "c_black", seg=8, top="c_black")
    m.rbox(-0.02, 0.02, -0.08, -0.05, z, z + 0.14, 0.006, "c_white")
    cyl(m, 0.05, -0.05, z, 0.03, 0.045, "c_jar", seg=8, top="c_jar")
    return m


# ---------------------------------------------------------------- полотенца
RAIL_Z, RAIL_Y, RAIL_X = 1.45, -0.07, (0.05, 0.62)


def towel_rail():
    m = Model()
    tube(m, [(RAIL_X[0], RAIL_Y, RAIL_Z), (RAIL_X[1], RAIL_Y, RAIL_Z)], 0.011, "chrome", seg=8)
    for x in RAIL_X:
        tube(m, [(x, 0.0, RAIL_Z), (x, RAIL_Y, RAIL_Z)], 0.009, "chrome", seg=6)
        m.lathe([(0.025, 0.0, "chrome", 0), (0.025, 0.01, "chrome", 1), (0.0, 0.012, "chrome", 1)], 8,
                xf=T(x, 0, RAIL_Z) @ rot("X", 90))
    return m


def drape(m, x0, x1, back, front, rr, reg, phase=0.0, nx=6):
    """Полотенце через штангу: сечение (y, z) — сзади вниз на back, через верх, спереди вниз на front.
    Волны вдоль ширины — складки. Двусторонняя поверхность."""
    sec = []
    for k in range(5):                                       # задняя часть: от низа к штанге
        t = k / 4
        sec.append((RAIL_Y + rr - 0.01 * (1 - t), RAIL_Z - back * (1 - t)))
    for k in range(1, 6):                                    # дуга через верх штанги
        a = math.pi * k / 6
        sec.append((RAIL_Y + rr * math.cos(a), RAIL_Z + rr * math.sin(a)))
    for k in range(6):                                       # передняя часть вниз
        t = k / 5
        sec.append((RAIL_Y - rr - 0.012 * t, RAIL_Z - front * t))
    ln = [0.0]
    for a, b in zip(sec, sec[1:]):
        ln.append(ln[-1] + math.dist(a, b))
    grid = []
    for i in range(nx + 1):
        u = i / nx
        x = x0 + (x1 - x0) * u
        col = []
        for j, (y, z) in enumerate(sec):
            hang = max(0.0, RAIL_Z - z) / max(front, back)
            wave = 0.018 * math.sin(u * math.pi * 3 + phase) * hang          # складки сильнее книзу
            sag = 0.012 * math.sin(u * math.pi) * hang
            col.append(Vector((x + 0.01 * math.sin(j * 0.7 + phase) * hang, y + wave - sag * (1 if y < RAIL_Y else -1), z)))
        grid.append(col)
    for i in range(nx):
        for j in range(len(sec) - 1):
            a, b, c, d = grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]
            uv = [(i / nx, ln[j] / ln[-1]), ((i + 1) / nx, ln[j] / ln[-1]), ((i + 1) / nx, ln[j + 1] / ln[-1]), (i / nx, ln[j + 1] / ln[-1])]
            m.face([a, b, c, d], reg, uv)
            m.face([d, c, b, a], reg, uv[::-1])


def towel_green():
    m = Model()
    drape(m, 0.06, 0.46, 0.45, 0.80, 0.016, "towel_green", phase=0.4)
    return m


def towel_grey():
    m = Model()
    drape(m, 0.20, 0.64, 0.55, 0.98, 0.030, "towel_grey", phase=1.7)
    return m


# ---------------------------------------------------------------- крючок с мочалками
def hook_sponges():
    m = Model()
    z = 1.25
    m.lathe([(0.018, 0.0, "chrome", 0), (0.018, 0.006, "chrome", 1), (0.0, 0.008, "chrome", 1)], 8,
            xf=T(0, 0, z) @ rot("X", 90))
    tube(m, [(0, -0.008, z), (0, -0.03, z - 0.005), (0, -0.04, z + 0.015)], 0.004, "chrome", seg=4)
    for (x, y, zz, r, reg) in ((-0.03, -0.07, z - 0.16, 0.065, "sponges"), (0.045, -0.075, z - 0.12, 0.055, "c_pink")):
        tube(m, [(0, -0.035, z), (x * 0.5, y * 0.7, zz + r * 0.9)], 0.002, "c_white", seg=3, caps=False)
        # мочалка-«пион»: приплюснутый неровный шар
        prof = [(0.0, -r * 0.8, reg, 0.0)] + [(r * math.sin(math.pi * k / 5) * (1 + 0.15 * (k % 2)),
                                                -r * 0.8 * math.cos(math.pi * k / 5), reg, k / 5) for k in range(1, 5)] \
            + [(0.0, r * 0.8, reg, 1.0)]
        m.lathe(prof, 7, xf=T(x, y, zz) @ rot("X", 90), planar=())
    return m


ITEMS = [
    ("bt_mirror", "BtMirror", mirror),
    ("bt_wall_lamp", "BtWallLamp", wall_lamp),
    ("bt_vent_grille", "BtVentGrille", vent_grille),
    ("bt_corner_shelf", "BtCornerShelf", corner_shelf),
    ("bt_sink_shelf", "BtSinkShelf", sink_shelf),
    ("bt_towel_rail", "BtTowelRail", towel_rail),
    ("bt_towel_green", "BtTowelGreen", towel_green),
    ("bt_towel_grey", "BtTowelGrey", towel_grey),
    ("bt_hook_sponges", "BtHookSponges", hook_sponges),
]


def material():
    mt = bpy.data.materials.get("BtDecor") or bpy.data.materials.new("BtDecor")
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
    col = bpy.data.collections.get("BathroomDecor")
    if not col:
        col = bpy.data.collections.new("BathroomDecor")
        sc.collection.children.link(col)
    report = []
    for i, (fname, oname, fn) in enumerate(ITEMS):
        vis = oname + "_nocol"
        remove(vis)
        me = fn().finish(vis, sharp=45)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        report.append(f"{fname}: {tris(me)} tris")
        for o in sc.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        ob.location = (i * 1.0, 3.0, 0)
    print("\n".join(report))


if __name__ == "__main__":
    build()
