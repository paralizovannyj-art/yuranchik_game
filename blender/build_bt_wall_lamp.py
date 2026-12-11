"""Светильник над зеркалом в ванной квартиры 47 — по фото автора docs/references/bathroom/01_sink_mirror.webp.
Круглая «ракушка» Ø 0,17: белое пластиковое основание на стене с патроном посередине и выпуклый
плафон из ребристого прессованного стекла. Внутри — лампочка-свеча (отдельная модель sconce_bulb.gltf,
в Godot уменьшена до 0,55 и смотрит от стены), свет идёт из неё (как у бра в прихожей и люстры в комнате).
Две сетки: BtWallLamp_nocol — пластик (BtLampBase), BtWallLampGlass_nocol — стекло (BtLampGlass,
в Godot заменяется материалом locations/apartment/materials/bt_lamp_glass.tres). Стекло отдельно,
потому что своя лампочка его не освещает (свет проходит сквозь стекло — это рисует свечение текстуры),
а фонарик и другие лампы освещают.

Текстуры делает blender/build_bt_wall_lamp_tex.py (запускать раньше). Раньше светильник был сплошной
«таблеткой» из build_bathroom_decor.py (wall_lamp), теперь строится только здесь.

Оси Blender: X = X Godot, -Y = +Z Godot (от стены к нам), Z — вверх. Начало — на стене на уровне пола,
середина светильника на высоте 2,02 (как у остальных вещей ванной, узел Bathroom/Lights/WallLamp).
Запуск в живом Blender (Blender MCP Pro):
    exec(open(r"<проект>/blender/build_bt_wall_lamp.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import math
import os

import bmesh
import bpy

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
H = 2.02          # высота середины над полом
R_UV = 0.0855     # радиус проекции текстуры стекла
SEG = 18

# профиль (радиус, расстояние от стены)
BASE = [(0.088, 0.0), (0.088, 0.007), (0.085, 0.012), (0.009, 0.012),     # пластина
        (0.009, 0.024), (0.0055, 0.024), (0.0055, 0.016), (0.0, 0.016)]   # патрон, гнездо под цоколь
GLASS = [(0.0845, 0.011), (0.0835, 0.028), (0.076, 0.048), (0.060, 0.065),
         (0.036, 0.076), (0.0, 0.080)]


def material(name, tex, glow=None, alpha=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
    t.image.reload()
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if glow:
        g = nt.nodes.new("ShaderNodeTexImage")
        g.image = bpy.data.images.load(os.path.join(TEX, glow), check_existing=True)
        g.image.reload()
        nt.links.new(g.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.0
    if alpha is not None:
        bsdf.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def lathe(bm, uv, profile, mat, planar):
    rings = []
    for r, d in profile:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * s / SEG), -d, H + r * math.sin(2 * math.pi * s / SEG)))
                      for s in range(SEG)])
    n = len(profile)
    for i in range(n - 1):
        for s in range(SEG):
            s2 = (s + 1) % SEG
            vs = (rings[i][s], rings[i + 1][s], rings[i + 1][s2], rings[i][s2])
            f = bm.faces.new(vs)
            f.material_index = mat
            f.smooth = True
            quv = ((s / SEG, i / (n - 1)), (s / SEG, (i + 1) / (n - 1)),
                   ((s + 1) / SEG, (i + 1) / (n - 1)), ((s + 1) / SEG, i / (n - 1)))
            for loop, q in zip(f.loops, quv):
                co = loop.vert.co
                loop[uv].uv = (0.5 + co.x / (2 * R_UV), 0.5 + (co.z - H) / (2 * R_UV)) if planar else q


def mesh(name, profile, mat):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    lathe(bm, uv, profile, 0, planar=(profile is GLASS))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)   # точки на оси сходятся в одну
    bm.normal_update()
    for f in bm.faces:                        # нормали наружу: от оси светильника и от стены (-Y)
        out = f.calc_center_median()
        out.z -= H
        if f.normal.dot(out) < 0:
            f.normal_flip()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def build():
    for o in [o for o in bpy.data.objects if o.name.startswith("BtWallLamp")]:
        bpy.data.objects.remove(o)
    for me in [me for me in bpy.data.meshes if me.name.startswith("BtWallLamp") and me.users == 0]:
        bpy.data.meshes.remove(me)
    mb = material("BtLampBase", "bt_lamp_base.png")
    mg = material("BtLampGlass", "bt_lamp_glass.png", glow="bt_lamp_glass_glow.png", alpha=0.55)
    obs = [mesh("BtWallLamp_nocol", BASE, mb), mesh("BtWallLampGlass_nocol", GLASS, mg)]
    tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, "bt_wall_lamp.gltf"),
        export_format="GLTF_SEPARATE", use_selection=True,
        export_texture_dir="../textures", export_yup=True, export_apply=True,
    )
    return tris


TRIS = build()
print("BtWallLamp tris:", TRIS)
