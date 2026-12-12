"""Зеркало в ванной квартиры 47 — по фото автора docs/references/bathroom/01_sink_mirror.webp.
Двойное, как на фото: большое стекло 0,80 × 0,60 (5 мм, на клею в 8 мм от стены) с матовой
пескоструйной полосой 22 мм по краю и фаской, поверх наклеено зеркало 0,69 × 0,49 (4 мм) с фаской.
Три сетки:
  BtMirror_nocol      — «рама» (BtMirrorFrame, bt_mirror_frame.png): торцы стекла, полированные фаски,
                        тёмная подложка за стеклом;
  BtMirrorFrost_nocol — матовая пескоструйная полоса (тот же атлас; UV2 — в осях зеркальной части,
                        в Godot материал graphics/planar_mirror_frost.gdshader);
  BtMirrorGlass_nocol — всё, что отражает (BtMirrorGlass, bt_mirror_glass.png): лицо верхнего зеркала
                        и зеркальная полоса большого стекла вокруг него. UV — проекция спереди на всю
                        зеркальную часть 0,756 × 0,556 (u слева направо, v снизу вверх). В Godot сюда
                        ставится материал отражения (graphics/planar_mirror.gd), он берёт эти UV.
Раньше зеркало было плоской картинкой из build_bathroom_decor.py (mirror), теперь строится только здесь.

Текстуры делает blender/build_bt_mirror_tex.py (запускать раньше).
Оси Blender: X = X Godot, -Y = +Z Godot (от стены к нам), Z — вверх. Начало — на стене на уровне пола
(узел Bathroom/Decor/Mirror). Середина зеркала на высоте 1,50.
Запуск в живом Blender (Blender MCP Pro):
    exec(open(r"<проект>/blender/build_bt_mirror.py", encoding="utf-8").read(), {"__name__": "__main__"})
"""
import os

import bmesh
import bpy

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures")

CZ = 1.50                         # середина по высоте
OW, OH = 0.40, 0.30               # полуразмеры большого стекла
GAP, T1 = 0.008, 0.005            # от стены до стекла, толщина большого стекла
BEV1 = 0.003                      # фаска большого стекла
FROST = 0.022                     # ширина матовой полосы
TW, TH = 0.345, 0.245             # полуразмеры верхнего зеркала
T2, BEV2 = 0.004, 0.0025          # толщина и фаска верхнего зеркала
RW, RH = OW - FROST, OH - FROST   # зеркальная часть (окно отражения) 0,756 × 0,556
Y1 = -(GAP + T1)                  # лицо большого стекла
Y2 = Y1 - T2                      # лицо верхнего зеркала

# регионы атласа рамки (u0, v0, u1, v1), v снизу вверх
R_FACE = (0.0, 0.25, 1.0, 1.0)
R_EDGE = (0.0, 0.0, 0.375, 0.25)
R_FACET = (0.375, 0.0, 0.75, 0.25)
R_BACK = (0.75, 0.0, 1.0, 0.25)


def material(name, tex, alpha=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
    t.image.reload()
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def face_uv(x, z):
    """Лицо большого стекла: проекция спереди в регион R_FACE."""
    u0, v0, u1, v1 = R_FACE
    return (u0 + (x + OW) / (2 * OW) * (u1 - u0), v0 + (z - CZ + OH) / (2 * OH) * (v1 - v0))


def glass_uv(x, z):
    return ((x + RW) / (2 * RW), (z - CZ + RH) / (2 * RH))


class Mesh:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def quad(self, pts, uvs):
        """pts — 4 точки (x, y, z); лицевая сторона — та, с которой обход против часовой стрелки."""
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        for loop, q in zip(f.loops, uvs):
            loop[self.uv].uv = q
        return f

    def finish(self, mat):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        self.bm.normal_update()
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def region_uv(reg, a, b):
    """Точка (a, b) 0..1 внутри региона атласа."""
    u0, v0, u1, v1 = reg
    return (u0 + a * (u1 - u0), v0 + b * (v1 - v0))


def rect(hw, hh):
    """Углы прямоугольника против часовой стрелки, если смотреть спереди (из -Y): лево-низ, право-низ…"""
    return [(-hw, CZ - hh), (hw, CZ - hh), (hw, CZ + hh), (-hw, CZ + hh)]


def ring(m, outer, inner, y_out, y_in, uvf):
    """Кольцо между двумя прямоугольниками (вид спереди), 4 трапеции. uvf(i, x, z, is_inner) → uv."""
    for i in range(4):
        j = (i + 1) % 4
        (ax, az), (bx, bz) = outer[i], outer[j]
        (cx, cz), (dx, dz) = inner[j], inner[i]
        pts = [(ax, y_out, az), (bx, y_out, bz), (cx, y_in, cz), (dx, y_in, dz)]
        m.quad(pts, [uvf(i, ax, az, False), uvf(i, bx, bz, False), uvf(i, cx, cz, True), uvf(i, dx, dz, True)])


def sides(m, r, y_back, y_front, reg):
    """Торцы прямоугольной пластины от y_back до y_front."""
    for i in range(4):
        j = (i + 1) % 4
        (ax, az), (bx, bz) = r[i], r[j]
        m.quad([(bx, y_back, bz), (ax, y_back, az), (ax, y_front, az), (bx, y_front, bz)],
               [region_uv(reg, 1, 0), region_uv(reg, 0, 0), region_uv(reg, 0, 1), region_uv(reg, 1, 1)])


def facet_uv(reg):
    return lambda i, x, z, inner: region_uv(reg, ((x + OW) / (2 * OW)) if i % 2 == 0 else ((z - CZ + OH) / (2 * OH)),
                                            1.0 if inner else 0.0)


def build():
    for o in [o for o in bpy.data.objects if o.name.startswith("BtMirror")]:
        bpy.data.objects.remove(o)
    for me in [me for me in bpy.data.meshes if me.name.startswith("BtMirror") and me.users == 0]:
        bpy.data.meshes.remove(me)
    mf = material("BtMirrorFrame", "bt_mirror_frame.png")
    mg = material("BtMirrorGlass", "bt_mirror_glass.png")

    f = Mesh("BtMirror_nocol")
    outer = rect(OW, OH)
    bev = rect(OW - BEV1, OH - BEV1)
    frost_in = rect(RW, RH)
    # подложка (клей) — тёмная коробка чуть меньше стекла, видна только сбоку в щели у стены
    back = rect(OW - 0.02, OH - 0.02)
    sides(f, back, 0.0, -GAP, R_BACK)
    # задняя сторона стекла (видна в щели сбоку, тёмная)
    ring(f, [(x, z) for x, z in reversed(outer)], [(x, z) for x, z in reversed(back)], -GAP, -GAP,
         lambda i, x, z, inner: region_uv(R_BACK, 0.5, 0.5))
    # торцы большого стекла и фаска
    sides(f, outer, -GAP, Y1 + BEV1, R_EDGE)
    ring(f, outer, bev, Y1 + BEV1, Y1, facet_uv(R_FACET))
    # матовая полоса — отдельная сетка (см. ниже)
    # верхнее зеркало: торцы и фаска
    top = rect(TW, TH)
    top_bev = rect(TW - BEV2, TH - BEV2)
    sides(f, top, Y1, Y2 + BEV2, R_EDGE)
    ring(f, top, top_bev, Y2 + BEV2, Y2, facet_uv(R_FACET))

    g = Mesh("BtMirrorGlass_nocol")
    # зеркальная полоса большого стекла вокруг верхнего зеркала
    ring(g, frost_in, top, Y1, Y1, lambda i, x, z, inner: glass_uv(x, z))
    # лицо верхнего зеркала
    tb = top_bev
    g.quad([(tb[0][0], Y2, tb[0][1]), (tb[1][0], Y2, tb[1][1]), (tb[2][0], Y2, tb[2][1]), (tb[3][0], Y2, tb[3][1])],
           [glass_uv(x, z) for x, z in tb])

    # матовая полоса: UV — атлас рамки, UV2 — те же оси, что у зеркальной части (выходит за 0..1):
    # в Godot полоса светится размытым отражением комнаты, как настоящий пескоструй на зеркале
    s_ = Mesh("BtMirrorFrost_nocol")
    uv2 = s_.bm.loops.layers.uv.new("UVWindow")
    ring(s_, bev, frost_in, Y1, Y1, lambda i, x, z, inner: face_uv(x, z))
    for fc in s_.bm.faces:
        for loop in fc.loops:
            loop[uv2].uv = glass_uv(loop.vert.co.x, loop.vert.co.z)

    obs = [f.finish(mf), g.finish(mg), s_.finish(mf)]
    # лицевые стороны смотрят от стены (-Y); торцы — наружу от середины
    for ob in obs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for fc in bm.faces:
            c = fc.calc_center_median()
            n = fc.normal
            want = (c.x, 0.0, c.z - CZ) if abs(n.y) < 0.5 else (0.0, -1.0, 0.0)
            if abs(n.y) >= 0.5 and abs(c.y + GAP) < 1e-4:     # задняя сторона стекла смотрит в стену
                want = (0.0, 1.0, 0.0)
            if n.dot(want) < 0:
                fc.normal_flip()
        bm.to_mesh(ob.data)
        bm.free()
    tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    for o in bpy.context.scene.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(MODELS, "bt_mirror.gltf"),
        export_format="GLTF_SEPARATE", use_selection=True,
        export_texture_dir="../textures", export_yup=True, export_apply=True,
    )
    return tris


TRIS = build()
print("BtMirror tris:", TRIS)
