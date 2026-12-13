"""Стиралка ванной (bt_washer): отделить барабан, бельё и стекло люка от корпуса, чтобы в Godot барабан крутился.

Внешний вид не меняется: грани только переносятся в отдельные объекты (без новой геометрии, тот же материал
и те же UV). Запускать после build_bathroom_misc.py (он собирает стиралку одним куском):
    exec(open(r"<проект>/blender/split_bt_washer.py", encoding="utf-8").read(), {"__name__": "__main__"})

Что получается в glTF (дети — внутри корпуса, поэтому дрожат вместе с ним):
  BtWasher_nocol          — корпус, пульт, люк (рамка, ручка, петля), манжета;
    BtWasherDrum          — барабан (стенка с дырочками и дно), начало — на оси барабана;
    BtWasherLaundry       — бельё в барабане: с 2026-12-13 пустой узел на оси, в нём комки одежды
                            BtLaundry<вещь> (build_bt_washer_laundry.py);
    BtWasherGlass         — стекло люка (отдельно, чтобы в Godot можно было сделать его прозрачным);
  BtWasherCol-colonly     — коллизия, как была.
Ось барабана в координатах модели Blender: X = 0,32, Z = 0,38 (центр люка DC), вдоль -Y (к нам).
"""
import os

import bmesh
import bpy

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
OUT = os.path.join(ROOT, "locations", "apartment", "models", "bt_washer.gltf")
BODY, COL = "BtWasher_nocol", "BtWasherCol-colonly"
AXIS = (0.32, -0.435 + 0.20, 0.38)          # центр люка; по Y — середина барабана (перед корпуса WY = -0,435)
ATLAS = 512
# прямоугольники атласа bt_misc.png (blender/bathroom_misc_atlas.json): x0, y0, x1, y1 в пикселях
PARTS = [
    ("BtWasherDrum", (96, 240, 128, 272)),     # w_drum
    ("BtWasherLaundry", (160, 240, 192, 272)),  # w_laundry
    ("BtWasherGlass", (128, 240, 160, 272)),    # w_glass
]


def _region_faces(bm, rect):
    uv = bm.loops.layers.uv.active
    x0, y0, x1, y1 = rect
    out = []
    for f in bm.faces:
        us = [l[uv].uv for l in f.loops]
        cx = sum(u.x for u in us) / len(us) * ATLAS
        cy = (1.0 - sum(u.y for u in us) / len(us)) * ATLAS
        if x0 <= cx <= x1 and y0 <= cy <= y1:
            out.append(f)
    return out


def split():
    sc = bpy.data.scenes["Bathroom"]
    if bpy.context.window:
        bpy.context.window.scene = sc
    body = bpy.data.objects[BODY]
    if any(c.name == PARTS[0][0] for c in body.children):
        return "уже разделено"
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    made = []
    for name, rect in PARTS:
        for o in sc.objects:
            o.select_set(False)
        body.select_set(True)
        bpy.context.view_layer.objects.active = body
        bpy.ops.object.mode_set(mode="EDIT")
        bm = bmesh.from_edit_mesh(body.data)
        for f in bm.faces:
            f.select_set(False)
        faces = _region_faces(bm, rect)
        for f in faces:
            f.select_set(True)
        bm.select_flush_mode()
        bmesh.update_edit_mesh(body.data)
        bpy.ops.mesh.separate(type="SELECTED")
        bpy.ops.object.mode_set(mode="OBJECT")
        part = [o for o in bpy.context.selected_objects if o != body][0]
        part.name = name
        part.data.name = name
        # начало объекта — на ось барабана (меш сдвигается обратно, в мире ничего не двигается)
        part.data.transform(__import__("mathutils").Matrix.Translation((-AXIS[0], -AXIS[1], -AXIS[2])))
        part.parent = body
        part.matrix_parent_inverse.identity()
        part.location = AXIS
        made.append(f"{name}: {len(faces)} граней")
    return made


def export():
    sc = bpy.data.scenes["Bathroom"]
    body, col = bpy.data.objects[BODY], bpy.data.objects[COL]
    keep = {body: tuple(body.location), col: tuple(col.location)}
    hidden = col.hide_get()
    col.hide_set(False)
    body.location = (0, 0, 0)
    col.location = (0, 0, 0)
    sel = [body, col] + list(body.children_recursive)
    for o in sc.objects:
        o.select_set(o in sel)
    bpy.context.view_layer.objects.active = body
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLTF_SEPARATE", use_selection=True, use_active_scene=True,
                              export_keep_originals=True, export_apply=True, export_yup=True)
    for o, loc in keep.items():
        o.location = loc
    col.hide_set(hidden)


if __name__ == "__main__":
    print(split())
    export()
