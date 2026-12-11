"""Полотенце, перекинутое через верх кухонной двери (референс автора — фото полотенца на двери).

Махровое полотенце ~0,44 × 1,5 м лежит на верхнем углу двери у свободного края, как на фото:
часть ткани свисает через угол наискось. Длинный конец висит спереди почти до середины двери,
собран в мягкие вертикальные складки и чуть отходит от полотна внизу; короткий конец — сзади.
Узор как на фото: светлое поле с розовыми «ромбиками»-кольцами, полоса коричнево-бежевая
с тем же узором, светлая кромка и подрубленные концы. Тени складок нарисованы в текстуре.

Модель — locations/apartment/models/kt_door_towel.gltf (начало — центр низа),
текстура — locations/apartment/textures/kt_door_towel.png (256 × 512).
Координаты — координаты двери (узел KitchenDoor): полотно x 0…0,80, высота 0…2,00, толщина z ±0,02.
Дверь стоит открытой к стене стороной +Z, поэтому длинный конец висит на стороне -Z (её видно из коридора).

Запуск в живом Blender через Blender MCP (сцена «Kitchen»):
    exec(open(r"<проект>/blender/build_kitchen_door_towel.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_door_towel.png")
OUT = os.path.join(ROOT, "locations", "apartment", "models", "kt_door_towel.gltf")
PLACES = os.path.join(ROOT, "blender", "kitchen_props_places.json")

TW, TH = 256, 512          # текстура
X0, X1 = 0.56, 1.00        # полотенце на верхнем углу у свободного края (петли — x 0)
EDGE_X = 0.80              # свободный край двери: дальше ткань свисает через угол
DOOR_T = 0.02              # половина толщины двери
TOP = 2.00
FRONT_END = 0.98           # низ переднего конца
BACK_END = 1.56            # низ заднего конца
SEG_U = 14                 # сегментов поперёк
THICK = 0.006              # толщина ткани
FOLDS = 2.5                # число складок поперёк
FRONT_SIDE = -1            # длинный конец — на стороне двери -Z (дверь открыта к стене стороной +Z)


# ---------------------------------------------------------------- путь по длине (в плоскости «высота, z»)
def centerline():
    """Точки (s, высота, z, где) по длине: спереди снизу вверх, через верх, сзади вниз."""
    pts = []
    n_front = 14
    for i in range(n_front):
        t = i / (n_front - 1)
        y = FRONT_END + (TOP - 0.02 - FRONT_END) * t
        bulge = 0.045 * (1 - t) ** 1.6           # низ отходит от двери
        pts.append((y, DOOR_T + 0.004 + bulge, "front", 1 - t))
    for i in range(1, 6):                       # перегиб через верх
        a = math.pi * i / 6
        pts.append((TOP - 0.02 + (DOOR_T + 0.004) * math.sin(a) * 0.9,
                    (DOOR_T + 0.004) * math.cos(a), "top", 0.0))
    n_back = 7
    for i in range(n_back):
        t = i / (n_back - 1)
        y = TOP - 0.02 - (TOP - 0.02 - BACK_END) * t
        pts.append((y, -(DOOR_T + 0.004 + 0.012 * t ** 2), "back", t))
    out, s = [], 0.0
    for i, (y, z, part, k) in enumerate(pts):
        if i:
            s += math.hypot(y - pts[i - 1][0], z - pts[i - 1][1])
        out.append((s, y, z, part, k))
    return out


def width_at(part, k):
    """Края полотенца на этой высоте: у верха двери ткань собрана уже, внизу раскрыта."""
    mid = (X0 + X1) / 2
    half = (X1 - X0) / 2
    if part == "top":
        return mid - half * 0.62, mid + half * 0.62
    g = 0.62 + 0.38 * k ** 0.7                   # ткань собрана у верха и расходится книзу
    return mid - half * g, mid + half * g


def fold(u, part, k):
    """Глубина складки (отход от двери) в точке поперёк u (0…1)."""
    if part == "top":
        return 0.0
    amp = 0.034 * (0.30 + 0.70 * k) if part == "front" else 0.010 * k
    main = 0.5 - 0.5 * math.cos(2 * math.pi * FOLDS * u + 0.6)
    # неровные, помятые складки: вторая частота плывёт по длине
    crumple = 0.5 - 0.5 * math.cos(2 * math.pi * 4.3 * u + 5.0 * k + 1.3)
    return amp * (0.70 * main + 0.45 * crumple)


def build_mesh():
    line = centerline()
    L = line[-1][0]
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.verify()
    rows = []
    for s, y, z, part, k in line:
        xa, xb = width_at(part, k)
        z *= FRONT_SIDE
        side = 1 if z >= 0 else -1
        row = []
        for j in range(SEG_U + 1):
            u = j / SEG_U
            x = xb - (xb - xa) * u                  # u идёт от ручки к петлям: розовое поле ближе к ручке
            dz = fold(u, part, k) * side
            yy = y + (0.018 * k ** 3 * math.sin(2 * math.pi * FOLDS * u + 0.6) if part == "front" else 0.0)
            # край чуть заворачивается к двери
            edge = (abs(u - 0.5) * 2) ** 4 * 0.010 * k * side
            zz = z
            over = x - EDGE_X
            if over > 0:                            # за краем двери опоры нет: ткань сползает через угол
                hang = 1 - k if part != "top" else 1.0
                yy -= 1.25 * over * hang ** 0.8
                squeeze = min(1.0, over / 0.10)
                zz = z * (1 - 0.55 * squeeze)
                dz *= 1 - 0.5 * squeeze
                x = EDGE_X + over * (1 - 0.35 * hang)  # свисающий угол чуть подтягивается к двери
            # Blender: (x, y = -z Godot, z = высота)
            row.append((bm.verts.new((x, -(zz + dz - edge), yy)), u, s / L))
        rows.append(row)
    for r in range(len(rows) - 1):
        for j in range(SEG_U):
            a, b = rows[r][j], rows[r][j + 1]
            c, d = rows[r + 1][j + 1], rows[r + 1][j]
            f = bm.faces.new((a[0], b[0], c[0], d[0]))
            for loop, src in zip(f.loops, (a, b, c, d)):
                loop[uvl].uv = (src[1], src[2])
    bm.normal_update()
    # лицо наружу (от двери): сетка с одинаковым обходом — проверяем по первой (передней) грани
    f0 = rows[0][0][0].link_faces[0]
    if f0.normal.y * FRONT_SIDE > 0:
        for f in bm.faces:
            f.normal_flip()
    me = bpy.data.meshes.new("KtDoorTowel_nocol")
    bm.to_mesh(me)
    bm.free()
    return me, line, L


# ---------------------------------------------------------------- текстура
def texture(line, L):
    rng = np.random.default_rng(47)
    u = (np.arange(TW) + 0.5) / TW
    v = (np.arange(TH) + 0.5) / TH
    U, V = np.meshgrid(u, v)                    # V: 0 — низ переднего конца, 1 — низ заднего
    width_m = X1 - X0
    xm, ym = U * width_m, V * L                 # метры по ткани

    cream = np.array([226, 206, 190]) / 255
    pinkbg = np.array([228, 184, 178]) / 255
    rose = np.array([196, 92, 104]) / 255
    taupe = np.array([128, 104, 92]) / 255
    taupe_ring = np.array([206, 170, 160]) / 255

    # зоны поперёк: розовое поле | коричневая полоса | светлая кромка
    zone_brown = (U > 0.56) & (U < 0.90)
    zone_edge = U >= 0.90
    base = np.where(zone_brown[..., None], taupe, pinkbg)
    base = np.where(zone_edge[..., None], cream, base)

    # узор: кольца-«ромбики» в шахматном порядке
    cw, ch = 0.068, 0.068
    gx = xm / cw
    gy = ym / ch
    row = np.floor(gy)
    gx2 = gx + 0.5 * (row % 2)
    fx = gx2 - np.floor(gx2) - 0.5
    fy = gy - row - 0.5
    d = (np.abs(fx) ** 1.15 + np.abs(fy) ** 1.15) ** (1 / 1.15)    # скруглённый ромб
    ring = np.clip(1 - np.abs(d - 0.32) / 0.07, 0, 1)
    dot = np.clip(1 - d / 0.09, 0, 1)
    pat = np.clip(ring + dot, 0, 1)[..., None]
    ring_col = np.where(zone_brown[..., None], taupe_ring, rose)
    ring_col = np.where(zone_edge[..., None], rose * 1.05, ring_col)
    col = base * (1 - pat * 0.9) + ring_col * pat * 0.9

    # подрубленные концы: светлые полосы с тонкой розовой линией
    endpos = np.minimum(ym, L - ym)
    hem = endpos < 0.045
    col = np.where(hem[..., None], cream * 0.97, col)
    line_m = (endpos > 0.030) & (endpos < 0.038)
    col = np.where(line_m[..., None], rose, col)
    # тонкая кромка по длинным краям
    side_hem = (U < 0.025) | (U > 0.975)
    col = np.where(side_hem[..., None], cream * 0.92, col)

    # тени, нарисованные в текстуре (база → тень → свет)
    s_line = np.array([p[0] for p in line]) / L
    parts = [p[3] for p in line]
    ks = np.array([p[4] for p in line])
    kv = np.interp(V, s_line, ks)
    front = V < s_line[parts.index("top")]
    back = V > s_line[len(parts) - 1 - parts[::-1].index("top")]
    ph = 2 * np.pi * FOLDS * U + 0.6
    crum = 0.5 - 0.5 * np.cos(2 * np.pi * 4.3 * U + 5.0 * kv + 1.3)
    fold_sh = np.clip((0.70 * (0.5 - 0.5 * np.cos(ph)) + 0.45 * crum) / 1.15, 0, 1)   # 1 — гребень складки
    shade = 0.74 + 0.34 * fold_sh * np.where(front | back, 0.4 + 0.6 * kv, 0.2)
    shade = np.where(back, shade * 0.86, shade)            # задний конец в тени двери
    edge_sh = 1 - 0.18 * np.clip(1 - np.minimum(U, 1 - U) / 0.08, 0, 1)
    shade *= edge_sh
    # махра: мелкий шум + неровность цвета
    noise = rng.normal(0, 0.035, (TH, TW))
    coarse = rng.normal(0, 1, (TH // 32 + 2, TW // 32 + 2))
    yi, xi = np.arange(TH) / 32, np.arange(TW) / 32
    y0, x0 = np.floor(yi).astype(int), np.floor(xi).astype(int)
    ty, tx = (yi - y0)[:, None], (xi - x0)[None, :]
    blot = (coarse[y0][:, x0] * (1 - ty) * (1 - tx) + coarse[y0 + 1][:, x0] * ty * (1 - tx)
            + coarse[y0][:, x0 + 1] * (1 - ty) * tx + coarse[y0 + 1][:, x0 + 1] * ty * tx)
    col = col * (shade + noise + blot * 0.02)[..., None]
    col = np.clip(col, 0, 1)
    # чуть сдвинутый к тёплому тон в тенях (одна зона — один тон)
    col[..., 0] = np.clip(col[..., 0] * 1.01, 0, 1)

    rgba = np.ones((TH, TW, 4), dtype=np.float32)
    rgba[..., :3] = col
    img = bpy.data.images.get("kt_door_towel.png")
    if img:
        bpy.data.images.remove(img)
    img = bpy.data.images.new("kt_door_towel.png", TW, TH, alpha=False)
    img.colorspace_settings.name = "sRGB"
    # данные изображения Blender линейны в float-буфере — передаём sRGB-значения как есть (8 бит)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = TEX
    img.file_format = "PNG"
    img.save()
    return bpy.data.images.load(TEX, check_existing=True)


def material(img):
    m = bpy.data.materials.get("KtDoorTowel") or bpy.data.materials.new("KtDoorTowel")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img.reload()
    tn = nt.nodes.get("KtTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "KtTex"
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    m.use_backface_culling = True
    return m


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    col = bpy.data.collections.get("KitchenProps")
    if not col:
        col = bpy.data.collections.new("KitchenProps")
        sc.collection.children.link(col)
    old = bpy.data.objects.get("KtDoorTowel_nocol")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    oldm = bpy.data.meshes.get("KtDoorTowel_nocol")
    if oldm:
        bpy.data.meshes.remove(oldm)

    me, line, L = build_mesh()
    img = texture(line, L)
    me.materials.append(material(img))
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    piv = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
    for v in me.vertices:
        v.co -= piv
    ob = bpy.data.objects.new("KtDoorTowel_nocol", me)
    col.objects.link(ob)
    sol = ob.modifiers.new("Thick", "SOLIDIFY")       # толщина ткани, внутрь (к двери)
    sol.thickness = THICK
    sol.offset = -1
    sol.use_even_offset = True
    for o in sc.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth()
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    ob.location = piv
    places = json.load(open(PLACES, encoding="utf-8"))
    places["kt_door_towel"] = {"anchor": "door", "pos": [piv.x, piv.z, -piv.y]}
    json.dump(places, open(PLACES, "w", encoding="utf-8"), indent=1)
    dg = bpy.context.evaluated_depsgraph_get()
    tris = sum(len(p.vertices) - 2 for p in ob.evaluated_get(dg).data.polygons)
    return {"tris": tris, "pos_godot": [round(piv.x, 4), round(piv.z, 4), round(-piv.y, 4)], "length": round(L, 3)}


if __name__ == "__main__":
    print(build())
