"""Полотенцесушитель и полотенца ванной квартиры 47 — по фото автора docs/references/bathroom/04 (и 01):
  bt_towel_rail   — хромовая штанга на двух кронштейнах с розетками у стены, концы скруглены;
  bt_towel_green  — мятное махровое полотенце, перекинуто через штангу (нижнее);
  bt_towel_grey   — тёмно-серое вафельное большое полотенце, наброшено поверх зелёного комом и чуть наискось:
                    правый передний угол свисает ниже (фото 04).

Полотенца не рисуются формулой, а «вешаются» симуляцией ткани Blender: прямоугольник ткани кладётся через
штангу, падает под своим весом на штангу, стену и (серое) на зелёное полотенце — получаются настоящие
провисы и складки. Потом сетка упрощается до бюджета PS2 и получает толщину ткани (видно кромку).

Штанга — на атласе locations/apartment/textures/bt_decor.png (регион chrome). У каждого полотенца своя
текстура на всё полотно (bt_towel_green.png, bt_towel_grey.png — делает build_bathroom_towels_tex.py):
в регион атласа 128 px мелкая вафельная клетка и петли махры не помещались. Раньше эти три вещи строил
build_bathroom_decor.py.

Оси Blender: X = X Godot, -Y = +Z Godot (перед вещи), Z — вверх. Начало — на стене у двери на уровне пола,
узлы в Godot: Bathroom/Decor/TowelRail, TowelGreen, TowelGrey в (-8.70, 8.40, -0.71), поворот -90.

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_bathroom_towels.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
dc = {"__name__": "bathroom_decor_lib"}
exec(open(os.path.join(ROOT, "blender", "build_bathroom_decor.py"), encoding="utf-8").read(), dc)
fx = dc["fx"]
Model, tris, remove, MODELS = dc["Model"], dc["tris"], dc["remove"], dc["MODELS"]
T, rot, tube = dc["T"], dc["rot"], dc["tube"]

RAIL_Z, RAIL_Y = 1.45, -0.075          # ось штанги: высота и вынос от стены
RAIL_R = 0.011                         # радиус штанги (Ø 22 мм)
BAR_X = (0.02, 0.66)                   # штанга от/до
POST_X = (0.07, 0.61)                  # кронштейны

# skew — насколько сзади справа короче, чем слева (полотенце брошено наискось); shear — низ спереди уезжает
# вправо (косые складки); wave — начальная волна вдоль ширины, из неё вырастают мягкие складки;
# gather — спереди ткань собрана по ширине (брошено комом): лишняя ширина уходит в складки
GREEN = dict(name="BtTowelGreen", file="bt_towel_green", tex="bt_towel_green.png", x0=0.02, w=0.50, L=1.20,
             back=0.50, skew=0.04, shear=0.02, wave=0.025, gather=0.08, lift=0.004, thick=0.006, tris=1100, seed=3)
GREY = dict(name="BtTowelGrey", file="bt_towel_grey", tex="bt_towel_grey.png", x0=0.04, w=0.70, L=1.40,
            back=0.52, skew=0.16, shear=0.0, wave=0.07, gather=0.28, lift=0.016, thick=0.005, tris=1500, seed=7)
FRAMES = 90
STEP = 0.015                           # шаг сетки ткани для симуляции, м


# ---------------------------------------------------------------- штанга
def towel_rail():
    m = Model()
    tube(m, [(BAR_X[0] + 0.006, RAIL_Y, RAIL_Z), (BAR_X[1] - 0.006, RAIL_Y, RAIL_Z)], RAIL_R, "chrome", seg=10,
         caps=False)
    for sx, x in ((-1, BAR_X[0]), (1, BAR_X[1])):                   # скруглённые торцы-заглушки
        m.lathe([(RAIL_R, 0.0, "chrome", 0), (RAIL_R * 0.85, 0.004, "chrome", 0.5), (0.0, 0.0065, "chrome", 1)], 10,
                xf=T(x - sx * 0.0065, RAIL_Y, RAIL_Z) @ rot("Y", 90 * sx))
    for x in POST_X:
        tube(m, [(x, -0.012, RAIL_Z), (x, RAIL_Y + 0.004, RAIL_Z)], 0.0085, "chrome", seg=8, caps=False)  # кронштейн
        m.lathe([(0.0135, -0.006, "chrome", 0), (0.0135, 0.006, "chrome", 1)], 10,                       # муфта на штанге
                xf=T(x, RAIL_Y, RAIL_Z) @ rot("Y", 90))
        m.lathe([(0.026, 0.0, "chrome", 0), (0.026, 0.006, "chrome", 0.4), (0.018, 0.012, "chrome", 0.8),
                 (0.0, 0.0125, "chrome", 1)], 12, xf=T(x, 0, RAIL_Z) @ rot("X", 90))                    # розетка
    return m


# ---------------------------------------------------------------- ткань
def towel_start(p, rr):
    """Прямоугольник ткани, сложенный через штангу: сзади вниз на back (+skew вдоль ширины), дуга через верх,
    спереди вниз остаток. v = 1 — нижний край сзади, v = 0 — нижний край спереди."""
    rnd = random.Random(p["seed"])
    nx = max(2, round(p["w"] / STEP))
    ny = max(2, round(p["L"] / STEP))
    arc = math.pi * rr
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    grid = []
    for i in range(nx + 1):
        u = i / nx
        back = p["back"] - p["skew"] * (u - 0.5)                  # справа сзади короче → спереди длиннее
        col = []
        for j in range(ny + 1):
            s = p["L"] * (1 - j / ny)                             # путь от нижнего края сзади
            if s < back:                                          # сзади, у стены
                y, z = RAIL_Y + rr, RAIL_Z - (back - s)
            elif s < back + arc:                                  # через верх штанги
                a = (s - back) / rr
                y, z = RAIL_Y + rr * math.cos(a), RAIL_Z + rr * math.sin(a)
            else:                                                 # спереди вниз, чуть отходит от штанги
                d = s - back - arc
                y, z = RAIL_Y - rr - 0.08 * d, RAIL_Z - d
            hang = max(0.0, RAIL_Z - z)
            front = 1.0 if y < RAIL_Y else -1.0
            g = p["gather"] * min(1.0, hang / 0.4) * (1.0 if front > 0 else 0.4)
            x = p["x0"] + p["w"] * (0.5 + (u - 0.5) * (1 - g)) + (p["shear"] * hang if front > 0 else 0.0)
            y -= front * p["wave"] * min(1.0, hang / 0.3) * (0.5 + 0.5 * math.sin(u * math.pi * 3 + p["seed"]))
            col.append(bm.verts.new((x + rnd.uniform(-1, 1) * 0.002, y + rnd.uniform(-1, 1) * 0.002, z)))
        grid.append(col)
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (ii / nx, jj / ny)            # вся текстура — всё полотенце
    bm.normal_update()
    return bm


def mesh_object(name, bm, col):
    remove(name)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def collider(ob, outer=0.003, friction=30.0):
    md = ob.modifiers.new("Collision", "COLLISION")
    ob.collision.thickness_outer = outer
    ob.collision.cloth_friction = friction
    ob.collision.damping = 0.5
    return md


def helper_box(name, col, x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                       (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    return mesh_object(name, bm, col)


def simulate(sc, ob, p):
    """Ткань падает под своим весом FRAMES кадров; результат — обычная сетка."""
    cl = ob.modifiers.new("Cloth", "CLOTH")
    s = cl.settings
    s.quality = 10
    s.mass = 0.35 if p is GREY else 0.25                     # кг/м² почти неважно — важны жёсткости
    s.air_damping = 2.0
    s.tension_stiffness = s.compression_stiffness = 20.0
    s.shear_stiffness = 8.0
    s.bending_stiffness = 0.3 if p is GREY else 1.2          # махра толще и упругее вафли
    s.tension_damping = s.compression_damping = s.shear_damping = 5.0
    s.bending_damping = 0.5
    c = cl.collision_settings
    c.collision_quality = 5
    c.distance_min = 0.003
    c.use_self_collision = True
    c.self_distance_min = 0.003
    c.self_friction = 8.0
    cl.point_cache.frame_start = 1
    cl.point_cache.frame_end = FRAMES
    sc.frame_start, sc.frame_end = 1, FRAMES
    for f in range(1, FRAMES + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    me.name = ob.name
    sc.frame_set(1)


def finish(ob, p):
    """Упростить до бюджета, дать толщину, сгладить."""
    target = p["tris"] / 2                                   # половина — лицо, половина — изнанка
    dm = ob.modifiers.new("Decimate", "DECIMATE")
    dm.ratio = min(1.0, target / tris(ob.data))
    dm.use_collapse_triangulate = True
    sd = ob.modifiers.new("Solidify", "SOLIDIFY")
    sd.thickness = p["thick"]
    sd.offset = 0.0
    sd.use_rim = True
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    me.name = ob.name
    for poly in me.polygons:
        poly.use_smooth = True


def towel_material(p):
    """Матовая ткань со своей текстурой — как BtDecor: без бликов и металла."""
    mt = bpy.data.materials.get(p["name"]) or bpy.data.materials.new(p["name"])
    mt.use_nodes = True
    mt.use_backface_culling = True
    nt = mt.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(os.path.join(ROOT, "locations", "apartment", "textures", p["tex"]), check_existing=True)
    img.reload()
    tn = nt.nodes.get("TowelTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "TowelTex"
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return mt


def export(sc, ob, fname):
    for o in sc.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)


def build():
    sc = bpy.data.scenes.get("BathroomTowels") or bpy.data.scenes.new("BathroomTowels")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена BathroomTowels не включилась — запустите скрипт ещё раз")
    sc.render.fps = 24
    mat = dc["material"]()
    col = bpy.data.collections.get("BathroomTowels")
    if not col:
        col = bpy.data.collections.new("BathroomTowels")
        sc.collection.children.link(col)
    report = []

    # штанга
    rail = "BtTowelRail_nocol"
    remove(rail)
    me = towel_rail().finish(rail, sharp=45)
    me.materials.append(mat)
    ob_rail = bpy.data.objects.new(rail, me)
    col.objects.link(ob_rail)
    report.append(f"bt_towel_rail: {tris(me)} tris")

    # помощники-столкновения: стена, корзина для белья, сама штанга (чуть толще — ткань не проваливается)
    helpers = [helper_box("_TwWall", col, -0.2, 1.0, 0.0, 0.05, 0.0, 2.2),
               helper_box("_TwBox", col, 0.025, 0.435, -0.345, -0.005, 0.0, 0.50)]
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=RAIL_R + 0.001, radius2=RAIL_R + 0.001,
                          depth=BAR_X[1] - BAR_X[0])
    for v in bm.verts:
        v.co = Vector(((BAR_X[0] + BAR_X[1]) / 2 + v.co.z, RAIL_Y + v.co.x, RAIL_Z + v.co.y))
    helpers.append(mesh_object("_TwBar", bm, col))
    for h in helpers:
        collider(h)
        h.hide_render = True
        h.display_type = "WIRE"

    built = []
    for p, rr in ((GREEN, RAIL_R + GREEN["lift"]), (GREY, RAIL_R + GREEN["thick"] + GREY["lift"] + 0.004)):
        ob = mesh_object(p["name"] + "_nocol", towel_start(p, rr), col)
        simulate(sc, ob, p)
        built.append((p, ob))
        if p is GREEN:
            # серое ложится на зелёное. Тонкая ткань как преграда «пробивается» и рвёт симуляцию,
            # поэтому преграда — сплошной объём по габаритам висящего зелёного, со скруглением на штанге
            vs = [v.co for v in ob.data.vertices]
            gx0, gx1 = min(v.x for v in vs), max(v.x for v in vs)
            gy0, gy1 = min(v.y for v in vs), max(v.y for v in vs)
            gz0 = min(v.z for v in vs)
            box = helper_box("_TwGreenProxy", col, gx0, gx1, gy0 - p["thick"] / 2, gy1 + p["thick"] / 2, gz0, RAIL_Z)
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=(gy1 - gy0) / 2 + p["thick"],
                                  radius2=(gy1 - gy0) / 2 + p["thick"], depth=gx1 - gx0)
            for v in bm.verts:
                v.co = Vector(((gx0 + gx1) / 2 + v.co.z, (gy0 + gy1) / 2 + v.co.x, RAIL_Z + v.co.y))
            top = mesh_object("_TwGreenTop", bm, col)
            for h in (box, top):
                collider(h, outer=0.004, friction=20.0)
                h.hide_render = True
                h.display_type = "WIRE"
                helpers.append(h)
    for p, ob in built:
        ob.modifiers.clear()
        finish(ob, p)
        ob.data.materials.clear()
        ob.data.materials.append(towel_material(p))
        report.append(f"{p['file']}: {tris(ob.data)} tris")

    export(sc, ob_rail, "bt_towel_rail")
    for p, ob in built:
        export(sc, ob, p["file"])
    for h in [h for h in helpers if h.name.startswith("_Tw")]:
        h.hide_viewport = True
    print("\n".join(report))
    return report


if __name__ == "__main__":
    build()
