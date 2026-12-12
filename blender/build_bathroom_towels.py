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

# Ширина w — настоящая ширина ткани (по ней длины «пружин» симуляции). Сзади и сверху штанги ткань должна
# лечь МЕЖДУ кронштейнами (POST_X), поэтому там она в начале собрана в ширину back_w с серединой back_cx
# и при симуляции сама расходится складками, упираясь в кронштейны. Спереди — front_cx, front_w.
# skew — насколько сзади справа короче, чем слева (брошено наискось); wave — начальная волна вдоль ширины.
GREEN = dict(name="BtTowelGreen", file="bt_towel_green", tex="bt_towel_green.png", w=0.46, L=1.20,
             back_cx=0.335, back_w=0.44, front_cx=0.335, front_w=0.44,
             back=0.50, skew=0.04, wave=0.025, lift=0.004, thick=0.006, tris=1100, seed=3)
# серое сложено вдвое по длине (0,60 → 0,30 м, толщина двух слоёв) и висит справа между кронштейнами —
# слева видно зелёное (просьба автора 2026-12-12). Сгиб — справа: там на текстуре нет каймы.
GREY = dict(name="BtTowelGrey", file="bt_towel_grey", tex="bt_towel_grey.png", w=0.30, L=1.40,
            back_cx=0.415, back_w=0.30, front_cx=0.415, front_w=0.30, tex_w=0.70, tex_l=1.40,
            back=0.52, skew=0.10, wave=0.05, lift=0.016, thick=0.010, tris=1300, seed=7)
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
    rests = []                                                  # полная ширина без сборки — длины пружин
    top = []                                                    # вершины на верху штанги — держатся трением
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
            k = min(1.0, hang / 0.15) if front > 0 else 0.0       # спереди за 15 см переходит к front_*
            cx = p["back_cx"] + (p["front_cx"] - p["back_cx"]) * k
            bw = p["back_w"] + (p["front_w"] - p["back_w"]) * k
            x = cx + (u - 0.5) * bw
            rest = Vector((p["back_cx"] + (u - 0.5) * p["w"], y, z))
            y -= front * p["wave"] * min(1.0, hang / 0.3) * (0.5 + 0.5 * math.sin(u * math.pi * 3 + p["seed"]))
            v = bm.verts.new((x + rnd.uniform(-1, 1) * 0.002, y + rnd.uniform(-1, 1) * 0.002, z))
            rests.append(rest)
            if back <= s <= back + arc:
                top.append(len(rests) - 1)
            col.append(v)
        grid.append(col)
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (ii / nx * p["w"] / p.get("tex_w", p["w"]),   # текстура — всё полотенце;
                              1 - (1 - jj / ny) * p["L"] / p.get("tex_l", p["L"]))  # сложенное — его часть
    bm.normal_update()
    return bm, rests, top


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
    s.rest_shape_key = ob.data.shape_keys.key_blocks["Rest"]
    if ob.vertex_groups.get("Pin"):
        s.vertex_group_mass = "Pin"
        s.pin_stiffness = 0.5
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


def push_out(ob, p):
    """Симуляция для тонких кронштейнов неточная: ребро ткани между вершинами проскакивает сквозь них.
    Каждую вершину, попавшую внутрь кронштейна (или в его розетку), выталкиваем наружу — ткань огибает."""
    r = 0.0085 + p["thick"] / 2 + 0.003
    moved = 0
    for v in ob.data.vertices:
        co = v.co
        for px in POST_X:
            if RAIL_Y + RAIL_R * 0.5 < co.y < 0.0:
                dx, dz = co.x - px, co.z - RAIL_Z
                d = math.hypot(dx, dz)
                if d < r:
                    if d < 1e-6:
                        dx, dz, d = 0.0, -1.0, 1.0
                    co.x, co.z = px + dx / d * r, RAIL_Z + dz / d * r
                    moved += 1
            if co.y > -0.0135 - p["thick"] and math.hypot(co.x - px, co.z - RAIL_Z) < 0.027:
                co.y = -0.0135 - p["thick"]
                moved += 1
    ob.data.update()
    return moved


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
    for i, x in enumerate(POST_X):                               # кронштейны и розетки: ткань их обходит
        for nm, r, y0, y1 in (("Post", 0.0085 + 0.006, -0.004, RAIL_Y + 0.006), ("Rose", 0.027, 0.0, -0.0135)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=r, radius2=r, depth=abs(y1 - y0))
            for v in bm.verts:
                v.co = Vector((x + v.co.x, (y0 + y1) / 2 + v.co.z, RAIL_Z + v.co.y))
            helpers.append(mesh_object(f"_Tw{nm}{i}", bm, col))
            if nm == "Post":
                helpers[-1]["outer"] = 0.006                     # тонкий кронштейн — толще зона отталкивания
    for h in helpers:
        collider(h, outer=h.get("outer", 0.003))
        h.hide_render = True
        h.display_type = "WIRE"

    built = []
    for p, rr in ((GREEN, RAIL_R + GREEN["lift"]), (GREY, RAIL_R + GREEN["thick"] + GREY["lift"] + 0.004)):
        bm, rests, top = towel_start(p, rr)
        ob = mesh_object(p["name"] + "_nocol", bm, col)
        stop = None
        if "stop_x" in p:
            # серое сдвинуто к правому кронштейну и собрано на штанге складками; чтобы симуляция не
            # растащила его обратно, слева на время симуляции стоит невидимый упор (в жизни держит трение)
            bm2 = bmesh.new()
            bmesh.ops.create_cone(bm2, cap_ends=True, segments=16, radius1=0.05, radius2=0.05, depth=0.01)
            for v in bm2.verts:
                v.co = Vector((p["stop_x"] + v.co.z, RAIL_Y + v.co.x, RAIL_Z + v.co.y))
            stop = mesh_object("_TwStop", bm2, col)
            collider(stop, outer=0.004)
        if p.get("pin", True):
            vg = ob.vertex_groups.new(name="Pin")               # верх лежит на штанге и не съезжает вбок
            vg.add(top, 1.0, "REPLACE")
        ob.shape_key_add(name="Basis")
        key = ob.shape_key_add(name="Rest")
        for kp, co in zip(key.data, rests):
            kp.co = co
        simulate(sc, ob, p)
        if stop:
            remove(stop.name)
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
                                  radius2=(gy1 - gy0) / 2 + p["thick"], depth=POST_X[1] - POST_X[0])
            for v in bm.verts:
                # верх — на всю штангу между кронштейнами: иначе справа от зелёного «ступенька» вниз,
                # и серое по ней сползает на кронштейн
                v.co = Vector(((POST_X[0] + POST_X[1]) / 2 + v.co.z, (gy0 + gy1) / 2 + v.co.x, RAIL_Z + v.co.y))
            top = mesh_object("_TwGreenTop", bm, col)
            for h in (box, top):
                collider(h, outer=0.004, friction=20.0)
                h.hide_render = True
                h.display_type = "WIRE"
                helpers.append(h)
    for p, ob in built:
        ob.modifiers.clear()
        n = push_out(ob, p)
        finish(ob, p)
        n += push_out(ob, p)                                     # после толщины — ещё раз
        report.append(f"{p['file']}: вытолкнуто из кронштейнов {n} вершин")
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
