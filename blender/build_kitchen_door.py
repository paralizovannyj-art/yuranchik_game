"""Дверь кухни квартиры 47 (фото docs/references/kitchen/02_from_window_to_door.jpg).

Белое деревянное полотно, верх — тёмное рифлёное стекло, низ — филёнка,
деревянная ручка-кнопка с двух сторон. Проём 0,85 × 2,05 м, полотно 0,80 × 2,00 × 0,04.
Начало координат — нижний угол у петель (дверь поворачивается вокруг него).
Текстура — locations/apartment/textures/kt_door.png (верх — краска, низ — стекло).

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_kitchen_door.py", encoding="utf-8").read(), {"__name__": "__main__"})
Строит в отдельной сцене «Kitchen», чужие сцены не трогает.
"""
import os

import bmesh
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() \
    else r"C:\Users\mrs\Documents\yuranchik_game"
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_door.png")
OUT = os.path.join(ROOT, "locations", "apartment", "models", "kitchen_door.gltf")

W, H, T = 0.80, 2.00, 0.04          # полотно
STILE = 0.11                        # ширина бокового бруска
GLASS_Z = (0.80, 1.86)              # стекло по высоте
PANEL_Z = (0.16, 0.66)              # нижняя филёнка
KNOB_X, KNOB_Z = W - 0.07, 1.00


def scene():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    bpy.context.window.scene = sc
    return sc


def clear(sc, name):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    me = bpy.data.meshes.get(name)
    if me:
        bpy.data.meshes.remove(me)


def material(name, image=None, color=(1, 1, 1, 1)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Base Color"].default_value = color
    if image:
        img = bpy.data.images.load(image, check_existing=True)
        img.reload()
        tn = nt.nodes.get("KtTex") or nt.nodes.new("ShaderNodeTexImage")
        tn.name = "KtTex"
        tn.image = img
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def box(bm, x0, x1, y0, y1, z0, z1, region, mat):
    """Коробка; UV ложится в свою половину атласа: region 'paint' (верх) или 'glass' (низ)."""
    v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    uv = bm.loops.layers.uv.verify()
    lo, hi = (0.51, 0.99) if region == "paint" else (0.01, 0.49)
    for f in idx:
        face = bm.faces.new([v[i] for i in f])
        face.material_index = mat
        n = face.normal
        for loop in face.loops:
            x, y, z = loop.vert.co
            if abs(n.z) > 0.5:               # верх/низ
                u, w = x / W, y / T * 0.05
            elif abs(n.x) > 0.5:             # торцы
                u, w = 0.5 + y / T * 0.04, z / H
            else:                            # лицевые стороны
                u, w = x / W, z / H
            loop[uv].uv = (0.01 + 0.98 * max(0, min(1, u)), lo + (hi - lo) * max(0, min(1, w)))


def knob(bm, side, mat):
    """Деревянная ручка-кнопка: короткий стержень + шайба, 8 сегментов."""
    y = -T / 2 if side < 0 else T / 2
    for r, d0, d1 in ((0.012, 0.0, 0.045), (0.028, 0.045, 0.075), (0.035, 0.0, 0.006)):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r, depth=d1 - d0)
        mid = (d0 + d1) / 2 * side
        for vv in res["verts"]:
            vv.co.x, vv.co.y, vv.co.z = vv.co.x, vv.co.z, vv.co.y      # ось цилиндра — по Y
            vv.co.x += KNOB_X
            vv.co.y += y + mid
            vv.co.z += KNOB_Z
        for f in {f for vv in res["verts"] for f in vv.link_faces}:
            f.material_index = mat


def build():
    sc = scene()
    if bpy.context.scene != sc:
        # переключение сцены вступает в силу только после конца вызова
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    name = "KitchenDoor_nocol"
    clear(sc, name)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    t2 = T / 2
    # рама полотна
    box(bm, 0, STILE, -t2, t2, 0, H, "paint", 0)                         # бок у петель
    box(bm, W - STILE, W, -t2, t2, 0, H, "paint", 0)                     # бок у ручки
    box(bm, STILE, W - STILE, -t2, t2, GLASS_Z[1], H, "paint", 0)        # верхний брусок
    box(bm, STILE, W - STILE, -t2, t2, PANEL_Z[1], GLASS_Z[0], "paint", 0)  # средний
    box(bm, STILE, W - STILE, -t2, t2, 0, PANEL_Z[0], "paint", 0)        # нижний
    # филёнка (утоплена) и стекло (по центру толщины)
    box(bm, STILE, W - STILE, -0.012, 0.012, PANEL_Z[0], PANEL_Z[1], "paint", 0)
    box(bm, STILE, W - STILE, -0.003, 0.003, GLASS_Z[0], GLASS_Z[1], "glass", 0)
    # ручки с двух сторон
    knob(bm, -1, 1)
    knob(bm, 1, 1)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material("KtDoor", TEX))
    me.materials.append(material("KtKnob", color=(0.62, 0.40, 0.20, 1)))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = False
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print("kitchen_door tris:", tris)
    # экспорт только этой двери
    for o in sc.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLTF_SEPARATE", use_selection=True,
                              export_keep_originals=True, export_apply=True, export_yup=True,
                              use_active_scene=True)
    print("saved", OUT)
    return ob


if __name__ == "__main__":
    build()
