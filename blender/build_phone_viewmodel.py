"""Телефон в руках (viewmodel) из Cry of Fear -> props/phone/phone_viewmodel.glb

Источник: models/weapons/mobile/v_mobile.mdl из Cry of Fear, распакованный Crowbar 0.74
в SMD (меш, скелет, 17 анимаций) и BMP (текстуры 512x512).

Запуск (без окна Blender):
  blender.exe -b --python blender/build_phone_viewmodel.py -- <папка_с_SMD>

Оси: координаты GoldSrc (X вперёд, Y влево, Z вверх) переносятся как есть, единицы
переводятся в метры (1 юнит = 0.0254 м). В Godot модель поворачивается на +90° по Y,
чтобы «вперёд» смотрело в -Z камеры.
"""
import bpy
import os
import subprocess
import sys
from mathutils import Matrix, Euler, Vector

UNIT = 0.0254
BLEND_FPS = 30
BONE_LEN = 0.02

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "props", "phone")
GLB = os.path.join(OUT_DIR, "phone_viewmodel.glb")
BLEND = os.path.join(ROOT, "blender", "phone_viewmodel.blend")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = argv[0] if argv else r"C:\Users\mrs\Desktop\tools\cof_extract\v_mobile\out"
# PNG-копии BMP нужны только Blender'у: текстуры встраиваются в .glb, а Godot сам
# достаёт их рядом с моделью (props/phone/phone_viewmodel_*.png).
TEX_DIR = os.path.join(SRC, "png")

# Скорость каждой анимации из v_mobile.qc (кадров в секунду)
ANIM_FPS = {
    "idle_sms": 15, "sms_looksms": 35, "draw_sms": 30, "holster_sms": 30,
    "smstoflash": 30, "idle_flash": 15, "flash_looksms": 35, "draw_flash": 30,
    "flashtosms": 30, "holster_flash": 60, "sms_punch": 30, "flash_punch": 30,
    "raise_sms": 30, "raise_flash": 30, "raise_idle": 30, "lower_sms": 30,
    "lower_flash": 30,
}
LOOPING = {"idle_sms", "idle_flash"}

# Части модели: SMD -> имя объекта в Godot
PARTS = {
    "fuck_butt": None,  # основной меш: делится по материалам (руки, рукава, телефон)
    "mobile_buttons": "PhoneButtonsGlow",
    "screen1": "Screen_Msg1", "screen2": "Screen_Msg2", "screen3": "Screen_Msg3",
    "screen4": "Screen_Msg4", "screen5": "Screen_Msg5", "screen6": "Screen_Msg6",
    "screen7": "Screen_Msg7", "screen_off": "Screen_Off", "screen_lowbat": "Screen_LowBattery",
}
MAT_OBJ_NAME = {
    "hand.bmp": "Hands", "glove.bmp": "Glove", "sleeve.bmp": "Sleeves",
    "tex1.bmp": "PhoneBody", "tex2.bmp": "PhoneBody2",
}


# ---------------------------------------------------------------- SMD reader
def read_smd(path):
    nodes, frames, tris = [], {}, []
    with open(path, encoding="latin-1") as f:
        lines = [l.strip() for l in f]
    i, section, cur = 0, None, None
    while i < len(lines):
        l = lines[i]
        i += 1
        if not l or l.startswith("//"):
            continue
        if section is None:
            if l in ("nodes", "skeleton", "triangles"):
                section = l
            continue
        if l == "end":
            section = None
            continue
        if section == "nodes":
            idx, rest = l.split(" ", 1)
            name = rest[rest.index('"') + 1:rest.rindex('"')]
            parent = int(rest[rest.rindex('"') + 1:])
            nodes.append((int(idx), name, parent))
        elif section == "skeleton":
            if l.startswith("time"):
                cur = int(l.split()[1])
                frames[cur] = {}
            else:
                p = l.split()
                frames[cur][int(p[0])] = [float(x) for x in p[1:7]]
        elif section == "triangles":
            mat = l
            vs = []
            for _ in range(3):
                p = lines[i].split()
                i += 1
                vs.append((int(p[0]), [float(x) for x in p[1:4]],
                           [float(x) for x in p[4:7]], [float(x) for x in p[7:9]]))
            tris.append((mat, vs))
    nodes.sort()
    return nodes, frames, tris


def local_matrix(v):
    m = Euler((v[3], v[4], v[5]), "XYZ").to_matrix().to_4x4()
    m.translation = Vector(v[0:3]) * UNIT
    return m


# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = BLEND_FPS
os.makedirs(TEX_DIR, exist_ok=True)

ref_nodes, ref_frames, ref_tris = read_smd(os.path.join(SRC, "fuck_butt.smd"))
names = [n[1] for n in ref_nodes]
parents = {n[1]: (names[n[2]] if n[2] >= 0 else None) for n in ref_nodes}
rest_local = {names[i]: local_matrix(v) for i, v in ref_frames[0].items()}
rest_world = {}
for n in names:  # родители всегда раньше детей
    p = parents[n]
    rest_world[n] = rest_local[n] if p is None else rest_world[p] @ rest_local[n]

arm_data = bpy.data.armatures.new("PhoneRig")
arm = bpy.data.objects.new("PhoneRig", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for n in names:
    eb = arm_data.edit_bones.new(n)
    eb.head = (0, 0, 0)
    eb.tail = (0, BONE_LEN, 0)
    eb.matrix = rest_world[n]
for n in names:
    if parents[n]:
        arm_data.edit_bones[n].parent = arm_data.edit_bones[parents[n]]
bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------- materials
_mats = {}
# Руки и рукава Саймона -> руки и куртка Юрчика (текстуры делает phone_yurchik_textures.py)
YURCHIK_TEX = {"hand", "glove", "sleeve"}


def bmp_to_png(tex):
    png = os.path.join(TEX_DIR, os.path.splitext(tex)[0] + ".png")
    img = bpy.data.images.load(os.path.join(SRC, tex))
    _ = img.pixels[0]  # заставить Blender прочитать BMP до сохранения в PNG
    img.filepath_raw = png
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


os.makedirs(TEX_DIR, exist_ok=True)
for f in os.listdir(SRC):
    if f.lower().endswith(".bmp"):
        bmp_to_png(f)
subprocess.run(["python", os.path.join(ROOT, "blender", "phone_yurchik_textures.py"), SRC], check=True)


def material(tex):
    if tex in _mats:
        return _mats[tex]
    base = os.path.splitext(tex)[0]
    name = ("yurchik_" + base) if base in YURCHIK_TEX else base
    img = bpy.data.images.load(os.path.join(TEX_DIR, name + ".png"))
    img.name = name
    mat = bpy.data.materials.new(base)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    node.interpolation = "Linear"
    mat.node_tree.links.new(node.outputs["Color"], bsdf.inputs["Base Color"])
    _mats[tex] = mat
    return mat


# ---------------------------------------------------------------- meshes
def build_mesh(obj_name, tris, tex):
    verts, vkey, bone_of, faces, uvs, norms = [], {}, [], [], [], []
    for _, vs in tris:
        face = []
        for b, pos, nrm, uv in vs:
            key = (b, round(pos[0], 4), round(pos[1], 4), round(pos[2], 4))
            if key not in vkey:
                vkey[key] = len(verts)
                verts.append(Vector(pos) * UNIT)
                bone_of.append(b)
            face.append(vkey[key])
            uvs.append(uv)
            norms.append(Vector(nrm).normalized())
        faces.append(face)
    me = bpy.data.meshes.new(obj_name)
    me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in enumerate(uvs):
        uvl.data[li].uv = uv
    me.materials.append(material(tex))
    me.normals_split_custom_set(norms)
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(obj_name, me)
    scene.collection.objects.link(ob)
    ob.parent = arm
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    groups = {}
    for vi, b in enumerate(bone_of):
        bn = names[b]
        if bn not in groups:
            groups[bn] = ob.vertex_groups.new(name=bn)
        groups[bn].add([vi], 1.0, "REPLACE")
    return ob


total = 0
for smd, obj_name in PARTS.items():
    _, _, tris = read_smd(os.path.join(SRC, smd + ".smd"))
    by_mat = {}
    for t in tris:
        by_mat.setdefault(t[0], []).append(t)
    for tex, ts in by_mat.items():
        nm = obj_name or MAT_OBJ_NAME.get(tex, os.path.splitext(tex)[0])
        if obj_name and len(by_mat) > 1:
            nm = obj_name + "_" + os.path.splitext(tex)[0]
        build_mesh(nm, ts, tex)
        total += len(ts)
print("PHONE TRIS", total)


# ---------------------------------------------------------------- animations
pb = arm.pose.bones
for n in names:
    pb[n].rotation_mode = "QUATERNION"
arm.animation_data_create()
anim_dir = os.path.join(SRC, "v_mobile_anims")
for anim, fps in ANIM_FPS.items():
    a_nodes, a_frames, _ = read_smd(os.path.join(anim_dir, anim + ".smd"))
    a_names = {i: nm for i, nm, _ in a_nodes}
    act = bpy.data.actions.new(anim)
    act.use_fake_user = True
    arm.animation_data.action = act
    for t in sorted(a_frames):
        frame = 1 + t * BLEND_FPS / fps
        for i, v in a_frames[t].items():
            n = a_names[i]
            basis = rest_local[n].inverted() @ local_matrix(v)
            loc, rot, _ = basis.decompose()
            pb[n].location = loc
            pb[n].rotation_quaternion = rot
            pb[n].keyframe_insert("location", frame=frame, group=n)
            pb[n].keyframe_insert("rotation_quaternion", frame=frame, group=n)
    track = arm.animation_data.nla_tracks.new()
    track.name = anim
    track.strips.new(anim, 1, act)
    arm.animation_data.action = None
    print("ANIM", anim, len(a_frames), "frames @", fps)

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
bpy.ops.export_scene.gltf(
    filepath=GLB,
    export_format="GLB",
    export_animation_mode="NLA_TRACKS",
    export_force_sampling=True,
    export_image_format="AUTO",
    export_yup=True,
)
print("EXPORTED", GLB)
