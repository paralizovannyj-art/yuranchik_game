"""Диван, стол, скатерть, доска, стул, табурет и мультиварка кухни квартиры 47
(фото docs/references/kitchen/01, 02, 03).

Каждая вещь — отдельная модель locations/apartment/models/kt_<имя>.gltf, все на атласе
locations/apartment/textures/kt_soft.png (прямоугольники — blender/kitchen_soft_atlas.json).
Помощники (Mesh, коробки, цилиндры) берутся из build_kitchen_set.py.

Оси Blender: X = X мира Godot, -Y = +Z Godot (вперёд), Z — вверх.
Диван построен от заднего угла у западной стены со стороны окна (мир Godot -4.20, пол, 3.30):
длина уходит к двери (+Y Blender = -Z Godot).
У остальных вещей начало — центр низа, перед смотрит на -Y Blender (= +Z Godot).

Запуск в живом Blender через Blender MCP (сцена «Kitchen»):
    exec(open(r"<проект>/blender/build_kitchen_soft.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bpy

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
lib = {"__name__": "kitchen_set_lib"}
exec(open(os.path.join(ROOT, "blender", "build_kitchen_set.py"), encoding="utf-8").read(), lib)
lib["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "kitchen_soft_atlas.json"), encoding="utf-8"))
lib["TEX"] = os.path.join(ROOT, "locations", "apartment", "textures", "kt_soft.png")
Mesh = lib["Mesh"]
MODELS = lib["MODELS"]

SEAT = 0.42       # высота сиденья дивана
LONG = 1.60       # длина дивана вдоль западной стены, с подлокотниками (по просьбе автора — прямой и короткий)
ARM = 0.12        # подлокотник
D = 0.62          # глубина дивана


def sofa():
    """Прямой бежевый диван вдоль западной стены (2026-12-08: угол, синяя рама и вещи убраны).
    Начало — задний угол у стены со стороны окна; длина уходит к двери (+Y Blender = -Z Godot)."""
    m = Mesh()
    fb = "fabric"
    m.box(0, D, ARM, LONG - ARM, 0, SEAT - 0.06, front=fb, side=fb)                  # основа
    for y0 in (0, LONG - ARM):                                                     # подлокотники
        m.box(0, D, y0, y0 + ARM, 0, 0.62, front=fb, side=fb)
    m.box(0, 0.14, ARM, LONG - ARM, SEAT - 0.06, 0.72, front=fb, side=fb)            # рама спинки
    m.box(0.14, D, ARM, LONG - ARM, SEAT - 0.06, SEAT + 0.02, front=fb, side=fb)     # сиденье
    mid = LONG / 2                                                                 # две подушки спинки
    for y0, y1 in ((ARM, mid), (mid, LONG - ARM)):
        m.box(0.12, 0.32, y0 + 0.01, y1 - 0.01, SEAT + 0.02, 0.90, front=fb, side=fb)
    m.box(0.30, 0.42, ARM + 0.05, ARM + 0.43, SEAT + 0.02, SEAT + 0.36, front="pillow", side="pillow")
    return m, [(0, D, 0, LONG, 0, 0.90)]


TW, TD, TH = 0.70, 1.00, 0.75   # стол: ширина (X), длина (Y), высота


def table():
    m = Mesh()
    m.box(-TW / 2, TW / 2, -TD / 2, TD / 2, TH - 0.03, TH, front="wood", side="wood")
    m.box(-TW / 2 + 0.05, TW / 2 - 0.05, -TD / 2 + 0.05, TD / 2 - 0.05, TH - 0.11, TH - 0.03,
          front="wood", side="wood", skip=("top",))
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (TW / 2 - 0.07), sy * (TD / 2 - 0.07)
            m.cylinder(x, y, 0, 0.30, 0.022, "wood", seg=6, cap=False)
            m.cylinder(x, y, 0.30, 0.38, 0.030, "wood", seg=6, cap=False)   # точёное утолщение
            m.cylinder(x, y, 0.38, TH - 0.11, 0.024, "wood", seg=6, cap=False)
    return m, [(-TW / 2, TW / 2, -TD / 2, TD / 2, 0, TH)]


def tablecloth():
    m = Mesh()
    hw, hd, z, drop = TW / 2 + 0.06, TD / 2 + 0.06, TH + 0.003, 0.17
    m.quad([(-hw, -hd, z), (hw, -hd, z), (hw, hd, z), (-hw, hd, z)], "cloth_top")
    # свисающие края: четыре полосы, рисунок — снаружи
    sides = [((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))]
    for (x0, y0), (x1, y1) in sides:
        m.quad([(x0, y0, z - drop), (x1, y1, z - drop), (x1, y1, z), (x0, y0, z)], "cloth_side")
    return m, []


def cutting_board():
    m = Mesh()
    m.box(-0.15, 0.15, -0.22, 0.22, 0, 0.015, front="wood", side="wood", top="board")
    return m, []


def chair():
    """Стул в синем чехле до пола (фото 2) и жёлтое полотенце на спинке."""
    m = Mesh()
    c = "chairblue"
    m.box(-0.21, 0.21, -0.21, 0.21, 0, 0.46, front=c, side=c)                 # сиденье в чехле
    m.box(-0.21, 0.21, 0.17, 0.21, 0.46, 0.92, front=c, side=c)               # спинка
    m.box(-0.18, 0.12, 0.13, 0.25, 0.70, 0.93, front="towel", side="towel")   # полотенце
    return m, [(-0.21, 0.21, -0.21, 0.21, 0, 0.92)]


def stool():
    m = Mesh()
    m.box(-0.16, 0.16, -0.16, 0.16, 0.42, 0.45, front="wood", side="wood")
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 0.12, sy * 0.12
            m.box(x - 0.018, x + 0.018, y - 0.018, y + 0.018, 0, 0.42, front="wood", side="wood")
    m.box(-0.12, 0.12, -0.13, -0.11, 0.12, 0.16, front="wood", side="wood")    # перекладины
    m.box(-0.12, 0.12, 0.11, 0.13, 0.12, 0.16, front="wood", side="wood")
    return m, [(-0.16, 0.16, -0.16, 0.16, 0, 0.45)]


def multicooker():
    m, r, seg = Mesh(), 0.15, 8
    ring = [(r * math.cos(2 * math.pi * (i + 0.5) / seg - math.pi / 2),
             r * math.sin(2 * math.pi * (i + 0.5) / seg - math.pi / 2)) for i in range(seg)]
    for i in range(seg):
        j = (i + 1) % seg
        (x0, y0), (x1, y1) = ring[i], ring[j]
        rect = "cooker" if i == seg - 1 else "cookerw"     # панель — на грани, что смотрит вперёд (-Y)
        m.quad([(x0, y0, 0), (x1, y1, 0), (x1, y1, 0.22), (x0, y0, 0.22)], rect)
    m.cylinder(0, 0, 0.22, 0.27, 0.14, "black", seg=8)        # крышка
    m.box(-0.03, 0.03, -0.16, -0.12, 0.20, 0.25, front="black", side="black")    # кнопка крышки
    return m, []


ITEMS = [
    ("kt_sofa", "KtSofa", sofa),
    ("kt_table", "KtTable", table),
    ("kt_tablecloth", "KtTablecloth", tablecloth),
    ("kt_cutting_board", "KtCuttingBoard", cutting_board),
    ("kt_chair", "KtChair", chair),
    ("kt_stool", "KtStool", stool),
    ("kt_multicooker", "KtMulticooker", multicooker),
]


def material():
    m = bpy.data.materials.get("KtSoft") or bpy.data.materials.new("KtSoft")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(lib["TEX"], check_existing=True)
    img.reload()
    tn = nt.nodes.get("KtTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "KtTex"
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    if bpy.context.window:                 # в фоновом Blender (-b) окна нет
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    mat = material()
    col = bpy.data.collections.get("KitchenSoft")
    if not col:
        col = bpy.data.collections.new("KitchenSoft")
        sc.collection.children.link(col)
    report, x_show = [], 0.0
    for fname, oname, fn in ITEMS:
        vis = oname + "_nocol"
        lib["remove"](vis)
        for i in range(3):
            lib["remove"](f"{oname}Col{i}-colonly")
        m, cols = fn()
        me = m.finish(vis)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        objs = [ob]
        for i, b in enumerate(cols):
            cm = Mesh()
            cm.box(*b, front="black", side="black")
            cob = bpy.data.objects.new(f"{oname}Col{i}-colonly", cm.finish(f"{oname}Col{i}-colonly"))
            col.objects.link(cob)
            objs.append(cob)
        report.append(f"{fname}: {sum(len(p.vertices) - 2 for p in me.polygons)} tris")
        for o in sc.objects:
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, fname + ".gltf"), export_format="GLTF_SEPARATE",
                                  use_selection=True, use_active_scene=True, export_keep_originals=True,
                                  export_apply=True, export_yup=True)
        for o in objs:
            o.location = (x_show, -6.0, 0)
            if o is not ob:
                o.hide_set(True)
        x_show += 1.4 if fname == "kt_sofa" else 1.0
    print("\n".join(report))


if __name__ == "__main__":
    build()
