"""Бельё в барабане стиралки ванной: барабан «забит» мокрой одеждой (просьба автора 2026-12-13).

Каждая вещь — отдельный комок (свой объект), чтобы в Godot каждый кувыркался сам (world/washing_machine.gd):
поднимался по стенке барабана и падал, а на отжиме прилипал к стенке. Комки — мятые low-poly шары
(8 × 6 сегментов, сдвинуты шумом), прижаты внутрь барабана (радиус 0,18, глубина 0,27). Ткань — в текстуре
bt_laundry.png (build_bt_laundry_tex.py), отдельный материал BtLaundry, без бликов.

Заменяет старый комок BtWasherLaundry (одна «шапка» из атласа bt_misc): теперь BtWasherLaundry — пустой узел
на оси барабана, его дети BtLaundry_<вещь> с началом в центре своей вещи. Запуск в живом Blender
(файл blender/bathroom.blend), после него — экспорт из split_bt_washer.py:
    exec(open(r"<проект>/blender/build_bt_washer_laundry.py", encoding="utf-8").read(), {"__name__": "__main__"})

Оси — как у барабана в Blender: X вправо, Y вглубь машины (к стене), Z вверх; низ барабана — -Z.
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector, noise

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "bt_laundry.png")
BODY, LAUNDRY = "BtWasher_nocol", "BtWasherLaundry"
AXIS = (0.32, -0.435 + 0.20, 0.38)          # как в split_bt_washer.py
R_IN = 0.163                                # внутренний радиус барабана с запасом на дырочки
Y_MIN, Y_MAX = -0.115, 0.125                # глубина барабана от оси (перед — манжета, зад — дно)
ATLAS_W, ATLAS_H, TILE = 192, 128, 64
TILES = ["denim", "towel", "tee_stripe", "sweater", "tee_green", "sock"]

# вещь: (имя, ткань, угол от низа барабана в градусах (+ вправо), расстояние от оси, глубина, размеры x/y/z, поворот)
ITEMS = [
    # нижний слой — по дну барабана
    ("Jeans", "denim", 0, 0.10, 0.03, (0.15, 0.15, 0.085), 15),
    ("Towel", "towel", -50, 0.10, -0.01, (0.12, 0.13, 0.085), -30),
    ("TeeStripe", "tee_stripe", 48, 0.10, 0.01, (0.12, 0.13, 0.08), 40),
    ("SockBlack", "sock", 88, 0.12, 0.06, (0.05, 0.07, 0.04), 20),
    ("TowelSmall", "towel", -90, 0.12, 0.07, (0.06, 0.07, 0.05), 60),
    # передний слой — прижат к стеклу люка
    ("TeeGreen", "tee_green", 25, 0.085, -0.095, (0.11, 0.06, 0.08), 70),
    ("JeansLeg", "denim", -28, 0.09, -0.09, (0.12, 0.06, 0.075), -20),
    ("SweaterSleeve", "sweater", 70, 0.10, -0.085, (0.08, 0.055, 0.06), 10),
    # верх кучи — ближе к оси
    ("Sweater", "sweater", -15, 0.04, 0.06, (0.14, 0.09, 0.10), -10),
    ("TeeStripe2", "tee_stripe", 10, 0.03, -0.05, (0.11, 0.07, 0.08), -50),
    ("TowelTop", "towel", 35, 0.04, 0.04, (0.09, 0.09, 0.07), 25),
    ("TeeGreen2", "tee_green", -55, 0.05, 0.0, (0.08, 0.10, 0.06), -65),
]


def material():
    mt = bpy.data.materials.get("BtLaundry") or bpy.data.materials.new("BtLaundry")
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


def clump(name, fabric, ang, dist, depth, size, spin, seed):
    a = math.radians(ang)
    center = Vector((dist * math.sin(a), depth, -dist * math.cos(a)))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
    rot = math.radians(spin)
    off = Vector((seed * 1.7, seed * 0.9, seed * 2.3))
    for v in bm.verts:
        p = v.co.copy()
        n = noise.noise(p * 1.6 + off)                         # мятость
        p *= 1.0 + 0.32 * n
        p = Vector((p.x * size[0], p.y * size[1], p.z * size[2]))
        p = Vector((p.x * math.cos(rot) - p.z * math.sin(rot), p.y, p.x * math.sin(rot) + p.z * math.cos(rot)))
        w = center + p
        # внутрь барабана: не дальше стенки, не глубже дна, не ближе манжеты
        rr = math.hypot(w.x, w.z)
        if rr > R_IN:
            w.x *= R_IN / rr
            w.z *= R_IN / rr
        w.y = min(max(w.y, Y_MIN), Y_MAX)
        v.co = w - center
    # развёртка: плоская проекция по самой большой стороне в плитку своей ткани
    uv = bm.loops.layers.uv.new()
    ti = TILES.index(fabric)
    tx, ty = (ti % 3) * TILE, (ti // 3) * TILE
    span = 2.6 * max(size)
    for f in bm.faces:
        for l in f.loops:
            p = l.vert.co
            u = 0.5 + (p.x + p.y * 0.35) / span
            vv = 0.5 + (p.z - p.y * 0.35) / span
            u = min(max(u, 0.02), 0.98)
            vv = min(max(vv, 0.02), 0.98)
            l[uv].uv = ((tx + u * TILE) / ATLAS_W, 1.0 - (ty + (1.0 - vv) * TILE) / ATLAS_H)
    for f in bm.faces:
        f.smooth = True
    old = bpy.data.meshes.get(name)
    if old and old.users == 0:
        bpy.data.meshes.remove(old)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me, center


def build():
    sc = bpy.data.scenes["Bathroom"]
    if bpy.context.window:
        bpy.context.window.scene = sc
    body = bpy.data.objects[BODY]
    col = body.users_collection[0]
    old = bpy.data.objects.get(LAUNDRY)
    if old:
        for c in list(old.children):
            bpy.data.objects.remove(c, do_unlink=True)
        bpy.data.objects.remove(old, do_unlink=True)
    for m in list(bpy.data.meshes):                       # сетки прошлых комков — без хвостов «.001»
        if m.name.startswith("BtLaundry") and m.users == 0:
            bpy.data.meshes.remove(m)
    root = bpy.data.objects.new(LAUNDRY, None)
    root.empty_display_size = 0.05
    col.objects.link(root)
    root.parent = body
    root.location = AXIS
    mat = material()
    report = []
    total = 0
    for i, (n, fabric, ang, dist, depth, size, spin) in enumerate(ITEMS):
        me, center = clump("BtLaundry" + n, fabric, ang, dist, depth, size, spin, i + 1)
        me.materials.append(mat)
        ob = bpy.data.objects.new("BtLaundry" + n, me)
        col.objects.link(ob)
        ob.parent = root
        ob.location = center
        t = sum(len(p.vertices) - 2 for p in me.polygons)
        total += t
        report.append(f"{n}: {t}")
    return report + [f"всего {total} треуг."]


if __name__ == "__main__":
    print(build())
