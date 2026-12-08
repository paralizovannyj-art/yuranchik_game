"""Мелочи кухни квартиры 47: стояки, газовая труба со счётчиком, шторы, полотенце и пакет на двери
(фото docs/references/kitchen/). Посуда, банки, ножи, картинка, цветок, люстра и мелкая техника —
в build_kitchen_smalls.py.

Каждая вещь — отдельная модель locations/apartment/models/kt_<имя>.gltf на атласе
locations/apartment/textures/kt_props.png (прямоугольники — blender/kitchen_props_atlas.json).
Шторы — карточки с прозрачностью (материал KtPropsCut, alpha clip).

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


def curtains():
    m = Mesh()
    wbox(m, -3.95, -1.95, 2.43, 2.46, 3.535, 3.565, "amber")                  # штанга
    card_z(m, -2.95, -2.05, 0.60, 2.43, 3.50, "curtain")                    # нити (у холодильника)
    card_z(m, -3.85, -2.95, 1.20, 2.43, 3.50, "macrame")                    # макраме (у дивана)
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
    ("kt_curtains", "KtCurtains", curtains, "world"),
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
