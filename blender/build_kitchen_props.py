"""Мелочи кухни квартиры 47: стояки, газовая труба со счётчиком, ножи, картинка, миски Хьюги,
шторы, цветок, люстра, розетки, вещи на столешнице, диване и столе, полотенце и пакет на двери
(фото docs/references/kitchen/).

Каждая вещь — отдельная модель locations/apartment/models/kt_<имя>.gltf на атласе
locations/apartment/textures/kt_props.png (прямоугольники — blender/kitchen_props_atlas.json).
Ножи, шторы и цветок — карточки с прозрачностью (материал KtPropsCut, alpha clip).

Вещи описаны прямо в координатах мира Godot (x, высота над полом кухни, z);
скрипт переносит начало модели в центр её низа и печатает, куда поставить узел.
Полотенце и пакет на двери — в координатах двери (узел KitchenDoor).

Запуск в живом Blender через Blender MCP (сцена «Kitchen»):
    exec(open(r"<проект>/blender/build_kitchen_props.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bpy
from mathutils import Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
lib = {"__name__": "kitchen_set_lib"}
exec(open(os.path.join(ROOT, "blender", "build_kitchen_set.py"), encoding="utf-8").read(), lib)
lib["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "kitchen_props_atlas.json"), encoding="utf-8"))
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_props.png")
Mesh = lib["Mesh"]
MODELS = lib["MODELS"]
PLACES = os.path.join(ROOT, "blender", "kitchen_props_places.json")


# ---------------------------------------------------------------- помощники в координатах Godot
def wbox(m, x0, x1, y0, y1, z0, z1, rect, side=None):
    """Коробка в координатах мира Godot; rect — на грани, что смотрит на +Z Godot."""
    m.box(x0, x1, -z1, -z0, y0, y1, front=rect, side=side or rect)


def wcyl(m, x, z, y0, y1, r, rect, seg=8, cap=True):
    m.cylinder(x, -z, y0, y1, r, rect, seg=seg, cap=cap)


def card_z(m, x0, x1, y0, y1, z, rect):
    """Карточка в плоскости XY (смотрит на +Z Godot) с прозрачностью."""
    f = m.quad([(x0, -z, y0), (x1, -z, y0), (x1, -z, y1), (x0, -z, y1)], rect)
    f.material_index = 1


def card_x(m, x, z0, z1, y0, y1, rect):
    """Карточка в плоскости ZY (смотрит на -X Godot)."""
    f = m.quad([(x, -z0, y0), (x, -z1, y0), (x, -z1, y1), (x, -z0, y1)], rect)
    f.material_index = 1


# ---------------------------------------------------------------- вещи
def risers():
    m = Mesh()
    for x in (-1.50, -1.57):
        wcyl(m, x, 0.30, 0.0, 2.70, 0.017, "white", seg=6, cap=False)
    return m


def gas_pipe():
    m = Mesh()
    wcyl(m, -1.49, 3.63, 0.95, 2.30, 0.012, "white", seg=6)
    wbox(m, -1.50, -1.478, 2.04, 2.064, 2.78, 3.63, "white")                 # по стене над холодильником
    wbox(m, -1.58, -1.46, 1.95, 2.17, 2.95, 3.20, "white")                  # счётчик
    m.quad([(-1.581, -2.95, 1.95), (-1.581, -3.20, 1.95), (-1.581, -3.20, 2.17), (-1.581, -2.95, 2.17)], "meter")
    return m


def knife_rack():
    m = Mesh()
    card_z(m, -2.55, -1.95, 1.20, 1.64, 0.253, "knives")
    return m


def picture():
    m = Mesh()
    wbox(m, -2.92, -2.80, 1.68, 1.84, 0.25, 0.262, "picture", side="black")
    return m


def dog_bowls():
    """Две миски Хьюги на подставке (фото 2)."""
    m = Mesh()
    wbox(m, -2.84, -2.36, 0.0, 0.03, 0.42, 0.48, "black")
    wbox(m, -2.61, -2.59, 0.0, 0.30, 0.44, 0.46, "black")
    wbox(m, -2.80, -2.40, 0.25, 0.27, 0.44, 0.46, "black")
    for x in (-2.72, -2.48):
        wcyl(m, x, 0.45, 0.25, 0.32, 0.10, "steel", seg=8)
    return m


def curtains():
    m = Mesh()
    wbox(m, -3.95, -1.95, 2.43, 2.46, 3.535, 3.565, "amber")                  # штанга
    card_z(m, -2.95, -2.05, 0.60, 2.43, 3.50, "curtain")                    # нити (у холодильника)
    card_z(m, -3.85, -2.95, 1.20, 2.43, 3.50, "macrame")                    # макраме (у дивана)
    return m


def plant():
    m = Mesh()
    wcyl(m, -2.45, 3.58, 0.91, 1.03, 0.07, "terracotta", seg=8)
    card_z(m, -2.62, -2.28, 1.00, 1.38, 3.58, "plant")
    card_x(m, -2.45, 3.43, 3.73, 1.00, 1.38, "plant")
    return m


def ceiling_lamp():
    m = Mesh()
    wcyl(m, -2.825, 1.95, 2.60, 2.65, 0.20, "lamp", seg=10, cap=False)
    ring = [(-2.825 + 0.20 * math.cos(2 * math.pi * i / 10), -1.95 + 0.20 * math.sin(2 * math.pi * i / 10), 2.60)
            for i in range(10)]
    f = m.bm.faces.new([m.bm.verts.new(p) for p in reversed(ring)])     # дно плафона смотрит вниз
    for loop in f.loops:
        loop[m.uv].uv = lib["rect_uv"]("lamp", 0.5, 0.5)
    wcyl(m, -2.825, 1.95, 2.65, 2.70, 0.015, "white", seg=6, cap=False)
    return m


def sockets():
    m = Mesh()
    wbox(m, -4.20, -4.185, 0.92, 1.00, 3.15, 3.23, "socket")                # над диваном
    wbox(m, -4.20, -4.185, 0.88, 0.96, 0.22, 0.30, "socket")                # у двери, над мультиваркой
    wbox(m, -3.88, -3.80, 0.96, 1.04, 3.685, 3.70, "socket")                # у окна
    return m


def dish_basket():
    m = Mesh()
    wbox(m, -1.62, -1.50, 0.88, 0.96, 0.75, 0.95, "blue")
    wbox(m, -1.60, -1.53, 0.96, 0.98, 0.78, 0.84, "yellow")                 # губка
    return m


def soap():
    m = Mesh()
    wcyl(m, -1.52, 1.02, 0.88, 1.03, 0.03, "white", seg=6)
    wcyl(m, -1.52, 1.02, 1.03, 1.07, 0.01, "blue", seg=6)
    return m


def utensil_crock():
    m = Mesh()
    wcyl(m, -1.56, 1.17, 0.88, 1.03, 0.06, "cream", seg=8)
    wbox(m, -1.58, -1.55, 0.98, 1.24, 1.14, 1.16, "orange")                 # лопатка
    wbox(m, -1.55, -1.53, 0.98, 1.22, 1.18, 1.20, "amber")                  # деревянная ложка
    wbox(m, -1.57, -1.555, 0.98, 1.27, 1.20, 1.21, "darkred")               # ножи
    return m


def spice_jars():
    m = Mesh()
    for i, (x, z, h) in enumerate(((-1.53, 1.32, 0.11), (-1.53, 1.42, 0.09), (-1.60, 1.37, 0.12), (-1.55, 1.52, 0.10))):
        wcyl(m, x, z, 0.88, 0.88 + h, 0.035, "amber", seg=6)
        wcyl(m, x, z, 0.88 + h, 0.90 + h, 0.03, "white" if i % 2 else "darkred", seg=6)
    return m


def mugs():
    m = Mesh()
    for x, z in ((-1.86, 1.40), (-1.92, 1.56)):
        wcyl(m, x, z, 0.88, 0.97, 0.04, "mug", seg=8)
        wbox(m, x - 0.01, x + 0.01, 0.90, 0.95, z + 0.04, z + 0.06, "mug")
    return m


def saucepans():
    m = Mesh()
    for x, z, r in ((-1.61, 1.785, 0.09), (-1.86, 1.785, 0.08)):
        wcyl(m, x, z, 0.88, 0.98, r, "steel", seg=8)
        wbox(m, x - 0.012, x + 0.012, 0.95, 0.965, z + r, z + r + 0.14, "black")
    return m


def sofa_bags():
    m = Mesh()
    wbox(m, -3.98, -3.72, 0.44, 0.66, 1.45, 1.75, "bag")
    wbox(m, -3.95, -3.70, 0.44, 0.62, 3.05, 3.35, "bag")
    return m


def blue_bag():
    m = Mesh()
    wbox(m, -4.00, -3.70, 0.44, 0.70, 2.25, 2.60, "navy")
    wbox(m, -3.87, -3.83, 0.70, 0.86, 2.27, 2.58, "black")                  # ручка
    return m


def sofa_pot():
    m = Mesh()
    wcyl(m, -3.80, 2.85, 0.44, 0.54, 0.10, "steel", seg=8)
    return m


def bowl_bottles():
    m = Mesh()
    wcyl(m, -3.35, 2.25, 0.753, 0.81, 0.13, "yellow", seg=10)
    for i, (dx, dz) in enumerate(((0.0, 0.0), (0.05, 0.04), (-0.04, 0.05))):
        wcyl(m, -3.35 + dx, 2.25 + dz, 0.76, 0.95, 0.025, "black" if i else "amber", seg=6)
    return m


def door_towel():
    """Розовое полотенце, перекинутое через верх двери (координаты двери)."""
    m = Mesh()
    wbox(m, 0.04, 0.34, 1.45, 2.03, -0.035, 0.035, "towelpink")
    return m


def door_bag():
    m = Mesh()
    wbox(m, 0.60, 0.80, 0.62, 0.98, -0.13, -0.04, "bag")
    return m


ITEMS = [  # файл, объект, функция, к чему привязан ("world" или "door")
    ("kt_risers", "KtRisers", risers, "world"),
    ("kt_gas_pipe", "KtGasPipe", gas_pipe, "world"),
    ("kt_knife_rack", "KtKnifeRack", knife_rack, "world"),
    ("kt_picture", "KtPicture", picture, "world"),
    ("kt_dog_bowls", "KtDogBowls", dog_bowls, "world"),
    ("kt_curtains", "KtCurtains", curtains, "world"),
    ("kt_plant", "KtPlant", plant, "world"),
    ("kt_ceiling_lamp", "KtCeilingLamp", ceiling_lamp, "world"),
    ("kt_sockets", "KtSockets", sockets, "world"),
    ("kt_dish_basket", "KtDishBasket", dish_basket, "world"),
    ("kt_soap", "KtSoap", soap, "world"),
    ("kt_utensil_crock", "KtUtensilCrock", utensil_crock, "world"),
    ("kt_spice_jars", "KtSpiceJars", spice_jars, "world"),
    ("kt_mugs", "KtMugs", mugs, "world"),
    ("kt_saucepans", "KtSaucepans", saucepans, "world"),
    ("kt_sofa_bags", "KtSofaBags", sofa_bags, "world"),
    ("kt_blue_bag", "KtBlueBag", blue_bag, "world"),
    ("kt_sofa_pot", "KtSofaPot", sofa_pot, "world"),
    ("kt_bowl_bottles", "KtBowlBottles", bowl_bottles, "world"),
    ("kt_door_towel", "KtDoorTowel", door_towel, "door"),
    ("kt_door_bag", "KtDoorBag", door_bag, "door"),
]


def materials():
    out = []
    for name, cut in (("KtProps", False), ("KtPropsCut", True)):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        img = bpy.data.images.load(TEX, check_existing=True)
        img.reload()
        tn = nt.nodes.get("KtTex") or nt.nodes.new("ShaderNodeTexImage")
        tn.name = "KtTex"
        tn.image = img
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        m.use_backface_culling = not cut             # карточки видны с обеих сторон
        if cut:
            rnd = nt.nodes.get("KtClip") or nt.nodes.new("ShaderNodeMath")
            rnd.name = "KtClip"
            rnd.operation = "ROUND"                  # экспортёр glTF понимает это как alpha clip
            nt.links.new(tn.outputs["Alpha"], rnd.inputs[0])
            nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
        out.append(m)
    return out


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    mats = materials()
    col = bpy.data.collections.get("KitchenProps")
    if not col:
        col = bpy.data.collections.new("KitchenProps")
        sc.collection.children.link(col)
    places, report = {}, []
    for fname, oname, fn, anchor in ITEMS:
        vis = oname + "_nocol"
        lib["remove"](vis)
        m = fn()
        me = m.finish(vis)
        # начало модели — центр низа (в Blender: x, y — центр, z — минимум)
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        piv = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
        for v in me.vertices:
            v.co -= piv
        for mt in mats:
            me.materials.append(mt)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        report.append(f"{fname}: {len(me.polygons) and sum(len(p.vertices) - 2 for p in me.polygons)} tris")
        for o in sc.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        ob.location = piv                      # в Blender стоит на своём месте
        # Godot: (x, высота, z) = (Bx, Bz, -By)
        places[fname] = {"anchor": anchor, "pos": [piv.x, piv.z, -piv.y]}
    json.dump(places, open(PLACES, "w", encoding="utf-8"), indent=1)
    print("\n".join(report))


if __name__ == "__main__":
    build()
