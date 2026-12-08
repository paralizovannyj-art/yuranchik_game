"""Холодильник и газовая плита кухни квартиры 47 — подробнее, по фото автора docs/references/kitchen/04.

kt_fridge — белый двухкамерный холодильник: корпус со скруглёнными рёбрами, две двери (верхняя с магнитами
            с фото, нижняя чистая), щель-ручка между дверями, тёмный цоколь.
kt_stove  — газовая плита: стальной корпус, ящик внизу, чёрная дверца духовки со стеклом и ручкой-скобой,
            панель с шестью ручками (геометрия), стол с четырьмя конфорками (рассекатели и крышки) и двумя
            чугунными решётками, бортик сзади.

Атлас locations/apartment/textures/kt_appliances.png (прямоугольники — blender/kitchen_appliances_atlas.json,
делает build_kitchen_textures.py → make_appliances). Помощники (Model: rbox, lathe) — из build_kitchen_details.py.

Оси Blender: X — вправо (если смотреть на фасад), -Y — вперёд (фасад, = +Z Godot), Z — вверх.
Начало — левый задний нижний угол (ставится спиной к стене), размеры прежние (уже стоят в сцене).

Запуск фоном: blender -b blender/kitchen.blend --python blender/build_kitchen_appliances.py
"""
import json
import os

import bmesh
import bpy
from mathutils import Matrix

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
lib = {"__name__": "kitchen_details_lib"}
exec(open(os.path.join(ROOT, "blender", "build_kitchen_details.py"), encoding="utf-8").read(), lib)
lib["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "kitchen_appliances_atlas.json"), encoding="utf-8"))
Model = lib["Model"]
MODELS = lib["MODELS"]
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_appliances.png")


# ---------------------------------------------------------------- холодильник
def fridge():
    m, w, d, h = Model(), 0.60, 0.58, 1.85
    m.rbox(0.03, w - 0.03, -d + 0.03, -0.03, 0.0, 0.04, 0.0, "dark")                  # цоколь
    m.rbox(0, w, -d, 0, 0.04, h, 0.02, "fr_side", top="fr_white")                      # корпус
    yf = -d
    for z0, z1, reg in ((0.05, 0.78, "fr_bottom"), (0.80, h - 0.01, "fr_top")):
        m.rbox(0.004, w - 0.004, yf - 0.045, yf + 0.002, z0, z1, 0.018, "fr_side", front=reg)
    m.rbox(0.03, w - 0.03, yf - 0.02, yf, 0.78, 0.80, 0.0, "dark")                    # щель-ручка
    m.rbox(0.02, w - 0.02, yf - 0.047, yf - 0.03, 0.776, 0.786, 0.003, "fr_white")      # козырёк ручки
    return m, w


# ---------------------------------------------------------------- плита
def stove():
    m, w, d = Model(), 0.50, 0.60
    top = 0.86
    for x in (0.04, w - 0.04):                                                          # ножки
        for y in (-d + 0.05, -0.05):
            m.lathe([(0.016, 0, "black", 0), (0.016, 0.03, "black", 1), (0, 0.03, "black", 1)], 8,
                    xf=Matrix.Translation((x, y, 0)))
    m.rbox(0, w, -d + 0.02, 0, 0.03, top - 0.012, 0.004, "steel")                       # корпус
    yf = -d + 0.02
    m.rbox(0.008, w - 0.008, yf - 0.015, yf, 0.035, 0.135, 0.004, "steel", front="st_drawer")   # ящик
    m.rbox(0.006, w - 0.006, yf - 0.026, yf, 0.14, 0.72, 0.006, "black", front="st_door")      # дверца
    for x in (0.06, w - 0.06):                                                          # ручка-скоба
        m.rbox(x - 0.006, x + 0.006, yf - 0.05, yf - 0.026, 0.675, 0.69, 0.0, "steel")
    m.rbox(0.04, w - 0.04, yf - 0.062, yf - 0.048, 0.672, 0.692, 0.005, "steel")
    m.rbox(0.004, w - 0.004, yf - 0.012, yf, 0.725, 0.80, 0.003, "steel", front="st_panel")   # панель
    for x in (0.075, 0.13, 0.24, 0.30, 0.36, 0.42):                                    # ручки конфорок
        xf = Matrix.Translation((x, yf - 0.012, 0.758)) @ Matrix.Rotation(1.5708, 4, "X")
        m.lathe([(0.017, 0, "black", 0), (0.017, 0.012, "black", 0.5), (0.013, 0.022, "black", 1),
                 (0, 0.022, "black", 1)], 10, xf=xf)
        m.rbox(x - 0.003, x + 0.003, yf - 0.036, yf - 0.030, 0.746, 0.770, 0.0, "black")   # «флажок»
    # стол плиты: сталь с копотью вокруг конфорок, бортик сзади
    m.rbox(0, w, -d, 0, top - 0.012, top, 0.003, "steel", top="hob")
    m.rbox(0, w, -0.03, 0, top, top + 0.03, 0.004, "steel")
    burners = [(0.13, -0.16, 0.040), (0.37, -0.16, 0.034), (0.13, -0.44, 0.034), (0.37, -0.44, 0.030)]
    for cx, cy, r in burners:
        xf = Matrix.Translation((cx, cy, top))
        m.lathe([(r, 0, "burner", 0), (r, 0.014, "burner", 0.5), (r * 0.75, 0.016, "black", 0.8),
                 (r * 0.75, 0.020, "black", 0.9), (0, 0.022, "black", 1)], 12, xf=xf)
    # две чугунные решётки: рамка и перекладины над конфорками
    gz0, gz1, t = top + 0.022, top + 0.034, 0.008
    for x0, x1 in ((0.015, 0.245), (0.255, 0.485)):
        y0, y1 = -d + 0.03, -0.045
        m.rbox(x0, x1, y0, y0 + t, gz0, gz1, 0.0, "black")
        m.rbox(x0, x1, y1 - t, y1, gz0, gz1, 0.0, "black")
        m.rbox(x0, x0 + t, y0, y1, gz0, gz1, 0.0, "black")
        m.rbox(x1 - t, x1, y0, y1, gz0, gz1, 0.0, "black")
        m.rbox(x0, x1, (y0 + y1) / 2 - t / 2, (y0 + y1) / 2 + t / 2, gz0, gz1, 0.0, "black")
        xm = (x0 + x1) / 2
        m.rbox(xm - t / 2, xm + t / 2, y0, y1, gz0, gz1, 0.0, "black")
        for yy in (y0, y1 - t, (y0 + y1) / 2 - t / 2):                                  # ножки решёток
            for xx in (x0, x1 - t):
                m.rbox(xx, xx + t, yy, yy + t, top, gz0, 0.0, "black")
    return m, w


ITEMS = [
    ("kt_fridge", "KtFridge", fridge),
    ("kt_stove", "KtStove", stove),
]


def material():
    mt = bpy.data.materials.get("KtAppliances") or bpy.data.materials.new("KtAppliances")
    mt.use_nodes = True
    mt.use_backface_culling = True
    nt = mt.node_tree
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
    return mt


def box_mesh(name, b):
    x0, x1, y0, y1, z0, z1 = b
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = ((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                (z0 + z1) / 2 + v.co.z * (z1 - z0))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("KitchenAppliances")
    if not col:
        col = bpy.data.collections.new("KitchenAppliances")
        sc.collection.children.link(col)
    report, x_show = [], 0.0
    for fname, oname, fn in ITEMS:
        vis, cn = oname + "_nocol", oname + "Col-colonly"
        lib["remove"](vis)
        lib["remove"](cn)
        m, w = fn()
        me = m.finish(vis)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        bb = [v.co for v in me.vertices]                    # блок столкновений по габаритам, как раньше
        lo = [min(c[k] for c in bb) for k in range(3)]
        hi = [max(c[k] for c in bb) for k in range(3)]
        cob = bpy.data.objects.new(cn, box_mesh(cn, (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])))
        col.objects.link(cob)
        report.append(f"{fname}: {lib['tris'](me)} tris")
        for o in sc.objects:
            o.select_set(o in (ob, cob))
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        for o in (ob, cob):
            o.location = (x_show, -18.0, 0)
        cob.hide_set(True)
        x_show += w + 0.3
    print("\n".join(report))


if __name__ == "__main__":
    build()
