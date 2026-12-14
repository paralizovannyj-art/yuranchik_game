"""Навесное ванной квартиры 47 — по фото автора docs/references/bathroom/01, 02:
  (зеркало bt_mirror теперь строит blender/build_bt_mirror.py: двойное стекло, матовая полоса, отражение в Godot);
  (светильник над зеркалом bt_wall_lamp теперь строит blender/build_bt_wall_lamp.py: основание, стекло, лампочка внутри);
  bt_vent_grille   — решётка вентиляции вверху стены с раковиной;
  (угловую полку над ванной bt_corner_shelf и вещи на ней теперь строит blender/build_bt_corner_shelf.py);
  (полочку над раковиной bt_sink_shelf и вещи на ней теперь строит blender/build_bt_sink_shelf.py);
  (штангу и полотенца bt_towel_rail, bt_towel_green, bt_towel_grey теперь строит blender/build_bathroom_towels.py:
   полотенца висят по симуляции ткани);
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
    "bt_vent_grille": ("Decor/VentGrille", (-9.82, 8.40, -0.71), 0),
    "bt_hook_sponges": ("Decor/HookSponges", (-10.15, 8.40, 0.05), 90),
}


def panel(m, x0, x1, z0, z1, d, reg, side="white"):
    """Плоская вещь на стене: лицо в -Y с рисунком, торцы — другим регионом."""
    m.face([(x0, -d, z0), (x1, -d, z0), (x1, -d, z1), (x0, -d, z1)], reg, [(0, 0), (1, 0), (1, 1), (0, 1)])
    for pts in ([(x0, 0, z0), (x0, -d, z0), (x0, -d, z1), (x0, 0, z1)], [(x1, -d, z0), (x1, 0, z0), (x1, 0, z1), (x1, -d, z1)],
                [(x0, -d, z1), (x1, -d, z1), (x1, 0, z1), (x0, 0, z1)], [(x0, 0, z0), (x1, 0, z0), (x1, -d, z0), (x0, -d, z0)]):
        m.face(pts, side, [(0, 0), (1, 0), (1, 1), (0, 1)])


# ---------------------------------------------------------------- решётка
def vent_grille():
    m = Model()
    panel(m, -0.09, 0.09, 2.115, 2.385, 0.012, "vent", side="c_white")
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
    ("bt_vent_grille", "BtVentGrille", vent_grille),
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
