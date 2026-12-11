# Лампочка для бра в прихожей (над входной дверью квартиры 47).
# Маленькая лампа-«свеча» с цоколем E14: сидит в патроне внутри плафона-тюльпана.
# Запуск в живом Blender (Blender MCP Pro): exec(open(r"...\blender\build_sconce_bulb.py").read())
# Сохраняет locations/apartment/models/sconce_bulb.gltf и текстуры в locations/apartment/textures/.
# Начало координат — верх патрона, лампа смотрит вверх (+Z в Blender = +Y в Godot).
import bpy, bmesh, math, os

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
SEG = 10          # граней по кругу — для лампочки размером 3 см хватает
TS = 64           # текстура 64×64 (мелкий предмет)
SPLIT = 0.25      # низ атласа (v < 0.25) — цоколь, остальное — стекло

# Профиль (радиус, высота) снизу вверх. Цоколь утоплен в патрон, стекло — над ним.
BASE = [(0.0, -0.016), (0.006, -0.016), (0.0105, -0.012), (0.0105, 0.006)]
GLASS = [(0.0105, 0.006), (0.012, 0.012), (0.020, 0.028), (0.024, 0.044),
         (0.023, 0.058), (0.017, 0.072), (0.008, 0.081), (0.0, 0.083)]


def clamp(x):
    return max(0.0, min(1.0, x))


def make_images():
    """Цвет: латунный цоколь с тёмными витками резьбы и чёрным изолятором, матовое тёплое стекло.
    Свечение: цоколь чёрный, стекло тёплое, у нити накала (середина колбы) — ярче."""
    col, glow = [], []
    for y in range(TS):
        v = (y + 0.5) / TS
        for x in range(TS):
            if v < SPLIT:
                t = v / SPLIT                       # 0 — низ цоколя, 1 — край у стекла
                if t < 0.22:                        # контакт и чёрный изолятор
                    c = (0.08, 0.07, 0.06) if t > 0.08 else (0.55, 0.47, 0.30)
                else:
                    band = math.sin((t - 0.22) / 0.78 * math.pi * 4.0)   # 4 витка резьбы
                    k = 0.62 + 0.25 * band          # тень — свет внутри одного латунного тона
                    c = (0.78 * k, 0.64 * k, 0.36 * k * 0.92)
                col.append(c)
                glow.append((0.0, 0.0, 0.0))
            else:
                t = (v - SPLIT) / (1.0 - SPLIT)     # 0 — горлышко, 1 — макушка
                hot = math.exp(-((t - 0.45) / 0.28) ** 2)   # нить накала посередине колбы
                c = (0.93 + 0.05 * hot, 0.88 + 0.06 * hot, 0.74 + 0.08 * hot)
                g = (clamp(0.80 + 0.20 * hot), clamp(0.58 + 0.30 * hot), clamp(0.30 + 0.32 * hot))
                col.append(c)
                glow.append(g)
    out = []
    for name, data in (("sconce_bulb", col), ("sconce_bulb_glow", glow)):
        img = bpy.data.images.get(name) or bpy.data.images.new(name, TS, TS)
        img.scale(TS, TS)
        px = []
        for c in data:
            px += [c[0], c[1], c[2], 1.0]
        img.pixels = px
        img.filepath_raw = os.path.join(TEX, name + ".png")
        img.file_format = "PNG"
        img.save()
        out.append(img)
    return out


def make_material(img, glow_img):
    m = bpy.data.materials.get("SconceBulb") or bpy.data.materials.new("SconceBulb")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    outn = nt.nodes.new("ShaderNodeOutputMaterial")
    t1 = nt.nodes.new("ShaderNodeTexImage"); t1.image = img
    t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = glow_img
    nt.links.new(t1.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t2.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    nt.links.new(bsdf.outputs["BSDF"], outn.inputs["Surface"])
    return m


def lathe(bm, uv, profile, v0, v1):
    """Тело вращения по профилю; v профиля раскладывается в полосу атласа [v0, v1]."""
    n = len(profile)
    rings = []
    for i, (r, h) in enumerate(profile):
        ring = []
        for s in range(SEG):
            a = 2 * math.pi * s / SEG
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), h)))
        rings.append(ring)
    for i in range(n - 1):
        va = v0 + (v1 - v0) * i / (n - 1)
        vb = v0 + (v1 - v0) * (i + 1) / (n - 1)
        for s in range(SEG):
            s2 = (s + 1) % SEG
            f = bm.faces.new((rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]))
            us, us2 = s / SEG, (s + 1) / SEG
            for loop, (u, v) in zip(f.loops, ((us, va), (us2, va), (us2, vb), (us, vb))):
                loop[uv].uv = (u, v)


def build():
    for o in [o for o in bpy.data.objects if o.name.startswith("SconceBulb")]:
        bpy.data.objects.remove(o)
    img, glow = make_images()
    mat = make_material(img, glow)
    me = bpy.data.meshes.new("SconceBulb_nocol")
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    lathe(bm, uv, BASE, 0.0, SPLIT)
    lathe(bm, uv, GLASS, SPLIT, 1.0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new("SconceBulb_nocol", me)
    bpy.context.scene.collection.objects.link(ob)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print("SconceBulb tris:", tris)

    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, "sconce_bulb.gltf"),
        export_format="GLTF_SEPARATE", use_selection=True,
        export_texture_dir="../textures", export_yup=True, export_apply=True,
    )
    return tris


TRIS = build()
