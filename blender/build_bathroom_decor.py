"""Навесное ванной квартиры 47 — по фото автора docs/references/bathroom/01, 02:
  bt_mirror        — зеркало 0,80 × 0,60 в матовой рамке (отражения нет — тёмное стекло с бликом);
  bt_wall_lamp     — круглый плафон-«ракушка» над зеркалом (выключен; свет — вместе со светом квартиры);
  bt_vent_grille   — решётка вентиляции вверху стены с раковиной;
  bt_corner_shelf  — угловая хромовая полка, 3 стеклянных яруса над изголовьем ванны: мелочи на ней —
                     отдельные модели (build_bathroom_smalls.py);
  bt_sink_shelf    — хромовая полочка в два яруса над раковиной: мелочи — отдельные модели;
  bt_towel_rail    — хромовая штанга на стене у двери;
  bt_towel_green   — мятное махровое полотенце на штанге;
  bt_towel_grey    — тёмно-серое вафельное полотенце поверх него, длиннее;
  bt_hook_sponges  — крючок на плитке над ванной (мочалки — отдельные модели, build_bathroom_smalls.py).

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
    "bt_wall_lamp": ("Lights/WallLamp", (-9.33, 8.40, -0.71), 0),
    "bt_vent_grille": ("Decor/VentGrille", (-10.01, 8.40, -0.71), 0),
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


# ---------------------------------------------------------------- зеркало, плафон, решётка
def mirror():
    m = Model()
    panel(m, -0.45, 0.45, 1.165, 1.835, 0.022, "mirror", side="c_white")   # 0,90 × 0,67, середина на верхе плитки (фото 01)
    return m


def wall_lamp():
    m = Model()
    xf = T(0, 0, 2.02) @ rot("X", 90)                       # ось плафона — от стены к нам (-Y); Ø 0,17 (фото 01)
    m.lathe([(0.0, 0.0, "c_white", 0), (0.085, 0.0, "c_white", 0), (0.085, 0.012, "lamp", 0.0),
             (0.078, 0.034, "lamp", 0.4), (0.055, 0.056, "lamp", 0.8), (0.0, 0.066, "lamp", 1.0)], 14,
            xf=xf, planar=("lamp",))
    return m


def vent_grille():
    m = Model()
    panel(m, -0.09, 0.09, 2.115, 2.385, 0.012, "vent", side="c_white")
    return m


# ---------------------------------------------------------------- угловая полка над ванной
def corner_shelf():
    m = Model()
    r, seg = 0.26, 6
    arc = lambda rr, a: (rr * math.cos(a), -rr * math.sin(a))      # четверть круга от стены 2 (+X) к стене 1 (-Y)
    tiers = (0.95, 1.16, 1.37)                                   # по фото 01, 02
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
    # баллончики, бутылки, банка, мыльница, сетка — отдельные модели (build_bathroom_smalls.py)
    return m


# ---------------------------------------------------------------- полочка над раковиной
def sink_shelf():
    """Хромированная этажерка над раковиной (фото 01): две толстые стойки с шарами сверху, каждая держится
    на двух кронштейнах с круглыми розетками у стены; между стойками два стеклянных яруса с выпуклым передом,
    по переду каждого — хромовый кант и поручень-бортик на столбиках."""
    m = Model()
    w, d, ds = 0.36, 0.14, 0.06                                 # ширина, вынос середины переда, вынос боков
    py = -0.035                                                 # стойки отстоят от стены
    tiers = (0.91, 1.09)
    n = 8

    def front(off=0.0):
        return [(-w / 2 + w * k / n, -(ds + (d - ds) * math.sin(math.pi * k / n)) - off) for k in range(n + 1)]

    for z in tiers:
        ring = [(-w / 2, 0.0)] + front() + [(w / 2, 0.0)]       # против часовой, вид сверху
        cap(m, ring, z + 0.006, "glass", lambda x, y: (0.5 + x / w, 1.0 + y / d))
        cap(m, ring, z, "glass", lambda x, y: (0.5, 0.5), down=True)
        tube(m, [(x, y, z + 0.003) for x, y in front(0.004)], 0.0045, "chrome", seg=4, caps=False)   # кант стекла
        rail = [(x, y, z + 0.045) for x, y in front(0.006)]
        tube(m, rail, 0.0035, "chrome", seg=4, caps=False)                                       # бортик
        for k in (2, n // 2, n - 2):
            x, y, _ = rail[k]
            tube(m, [(x, y, z + 0.006), (x, y, z + 0.045)], 0.0028, "chrome", seg=4, caps=False)
    for sx in (-1, 1):
        x = sx * (w / 2 + 0.008)
        tube(m, [(x, py, tiers[0] - 0.045), (x, py, tiers[1] + 0.055)], 0.0065, "chrome", seg=6)   # стойка
        m.lathe([(0.0, -0.013, "chrome", 0), (0.010, -0.010, "chrome", 0.25), (0.014, 0.0, "chrome", 0.5),
                 (0.010, 0.010, "chrome", 0.75), (0.0, 0.013, "chrome", 1)], 8,
                xf=T(x, py, tiers[1] + 0.068))                                                   # шар сверху
        m.lathe([(0.0, -0.009, "chrome", 0), (0.009, -0.006, "chrome", 0.3), (0.009, 0.0, "chrome", 0.7),
                 (0.0, 0.003, "chrome", 1)], 6, xf=T(x, py, tiers[0] - 0.048))                  # заглушка снизу
        for zb in (tiers[0] - 0.02, tiers[1] + 0.035):                                          # кронштейн и розетка
            tube(m, [(x, 0.0, zb), (x, py, zb)], 0.0045, "chrome", seg=5, caps=False)
            m.lathe([(0.016, 0.0, "chrome", 0), (0.016, 0.006, "chrome", 0.5), (0.010, 0.012, "chrome", 1),
                     (0.0, 0.013, "chrome", 1)], 8, xf=T(x, 0, zb) @ rot("X", 90))
    # стаканы, щётки, паста, баллончики, тюбик, баночка — отдельные модели (build_bathroom_smalls.py)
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
    drape(m, 0.10, 0.66, 0.55, 0.95, 0.030, "towel_grey", phase=1.7)   # широкое, почти от угла (фото 04)
    return m


# ---------------------------------------------------------------- крючок с мочалками
def hook_sponges():
    m = Model()
    z = 1.13                                                  # крючок на шве плитки (фото 02)
    m.lathe([(0.018, 0.0, "chrome", 0), (0.018, 0.006, "chrome", 1), (0.0, 0.008, "chrome", 1)], 8,
            xf=T(0, 0, z) @ rot("X", 90))
    tube(m, [(0, -0.008, z), (0, -0.03, z - 0.005), (0, -0.04, z + 0.015)], 0.004, "chrome", seg=4)
    # мочалки — отдельные модели bt_loofah_* (build_bathroom_smalls.py)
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
