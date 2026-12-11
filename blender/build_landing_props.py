"""Модели площадки подъезда у квартиры 47 (каждая — отдельный glTF в locations/apartment/models/):

  landing_railing.gltf  перила лестничного марша: деревянный поручень, крашеные стальные балясины через
                        15 см, нижняя полоса по косоуру, столбик наверху. Марш 2,70 м по длине, 1,40 м
                        по высоте (9 ступеней 30 × 15,6 см). Начало — верх марша у края площадки, марш
                        уходит вниз по +X (вверх идущий марш — тот же, повёрнутый на 180°).
  landing_bulb.gltf     голая лампочка на проводе в карболитовом патроне. Начало — точка на потолке.
                        Колба — отдельный объект LandingBulbGlass_nocol (в Godot — светящийся материал).
  landing_doormat.gltf  резиновый коврик у двери 60 × 40 см. Начало — середина, на полу.
Атлас — locations/apartment/textures/ls_props.png (blender/build_landing_textures.py).

Запуск в живом Blender через Blender MCP:
    exec(open(r"<проект>/blender/build_landing_props.py", encoding="utf-8").read(), {"__name__": "__main__"})
Строит в отдельной сцене «Landing».
"""
import math
import os

import bmesh
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() \
    else r"C:\Users\mrs\Documents\yuranchik_game"
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "ls_props.png")
MODELS = os.path.join(ROOT, "locations", "apartment", "models")

RUN, RISE, STEPS = 0.30, 1.40 / 9, 9
RAIL_H = 0.90
S = 128.0
SW = {"wood": (0, 0, 32, 32), "paint": (32, 0, 64, 32), "glass": (64, 0, 96, 32), "bakelite": (96, 0, 128, 32),
      "wire": (0, 32, 32, 64), "rust": (32, 32, 64, 64), "mat": (0, 64, 128, 128)}


def uv(r, u, v):
    x0, y0, x1, y1 = r
    return ((x0 + (x1 - x0) * u) / S, 1.0 - (y1 - (y1 - y0) * v) / S)


def scene():
    sc = bpy.data.scenes.get("Landing") or bpy.data.scenes.new("Landing")
    bpy.context.window.scene = sc
    return sc


def material():
    m = bpy.data.materials.get("LsProps") or bpy.data.materials.new("LsProps")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = bpy.data.images.load(TEX, check_existing=True)
    img.reload()
    tn = nt.nodes.get("LsTex") or nt.nodes.new("ShaderNodeTexImage")
    tn.name = "LsTex"
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    return m


class M:
    def __init__(self):
        self.bm = bmesh.new()
        self.uvl = self.bm.loops.layers.uv.verify()

    def quad(self, pts, region, uvs=None):
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        uvs = uvs or [(0.1, 0.1), (0.9, 0.1), (0.9, 0.9), (0.1, 0.9)][:len(pts)]
        for loop, (a, b) in zip(f.loops, uvs):
            loop[self.uvl].uv = uv(SW[region], a, b)

    def beam(self, p0, p1, w, h, region, up=(0, 0, 1), caps=True):
        """Брус прямоугольного сечения w×h от p0 до p1 (ось — отрезок, «верх» сечения — up)."""
        from mathutils import Vector
        a, b = Vector(p0), Vector(p1)
        d = (b - a).normalized()
        upv = Vector(up)
        side = d.cross(upv).normalized()
        top = side.cross(d).normalized()
        offs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ring = lambda c: [c + side * (sx * w / 2) + top * (sy * h / 2) for sx, sy in offs]
        r0, r1 = ring(a), ring(b)
        for i in range(4):
            j = (i + 1) % 4
            self.quad([r0[i], r0[j], r1[j], r1[i]], region)
        if caps:
            self.quad(list(reversed(r0)), region)
            self.quad(r1, region)

    def cyl(self, cx, cy, z0, z1, r0, r1, region, seg=8, cap_top=True, cap_bot=True):
        ra = [(cx + r0 * math.cos(2 * math.pi * i / seg), cy + r0 * math.sin(2 * math.pi * i / seg), z0) for i in range(seg)]
        rb = [(cx + r1 * math.cos(2 * math.pi * i / seg), cy + r1 * math.sin(2 * math.pi * i / seg), z1) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.quad([ra[i], ra[j], rb[j], rb[i]], region,
                      [(i / seg, 0.1), ((i + 1) / seg, 0.1), ((i + 1) / seg, 0.9), (i / seg, 0.9)])
        if cap_bot:
            self.quad(list(reversed(ra)), region, [(0.5, 0.5)] * seg)
        if cap_top:
            self.quad(rb, region, [(0.5, 0.5)] * seg)

    def finish(self, name, sc, mat):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-6)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        me = bpy.data.meshes.get(name) or bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.clear()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        return ob


def step_line(x):
    """Высота по линии носков ступеней на расстоянии x от верха марша."""
    return -x * RISE / RUN


def build_railing(sc, mat):
    m = M()
    L = RUN * STEPS
    # поручень: по линии носков + RAIL_H, наверху — короткий горизонтальный хвост над площадкой
    m.beam((-0.20, 0, RAIL_H), (0.0, 0, RAIL_H), 0.055, 0.04, "wood", caps=True)
    m.beam((0.0, 0, RAIL_H), (L, 0, RAIL_H + step_line(L)), 0.055, 0.04, "wood", caps=True)
    # нижняя полоса по косоуру
    m.beam((0.0, 0, 0.06), (L, 0, 0.06 + step_line(L)), 0.012, 0.03, "paint")
    # балясины
    n = int(L / 0.15)
    for i in range(n + 1):
        x = 0.06 + i * 0.15
        if x > L - 0.02:
            break
        z0 = step_line(x) - 0.03
        z1 = RAIL_H + step_line(x) - 0.02
        m.beam((x, 0, z0), (x, 0, z1), 0.014, 0.014, "paint", up=(1, 0, 0), caps=False)
    # столбик наверху и стойка под хвостом поручня
    m.beam((-0.20, 0, 0.0), (-0.20, 0, RAIL_H - 0.02), 0.03, 0.03, "paint", up=(1, 0, 0))
    m.beam((-0.10, 0, 0.0), (-0.10, 0, RAIL_H - 0.02), 0.014, 0.014, "paint", up=(1, 0, 0), caps=False)
    return m.finish("LandingRailing_nocol", sc, mat)


def build_bulb(sc, mat):
    m = M()
    # провод с потолка, розетка-«чашка» на потолке
    m.cyl(0, 0, -0.012, 0.0, 0.035, 0.035, "bakelite", seg=8)
    m.beam((0, 0, -0.012), (0, 0, -0.30), 0.006, 0.006, "wire", up=(1, 0, 0), caps=False)
    # патрон
    m.cyl(0, 0, -0.36, -0.30, 0.021, 0.017, "bakelite", seg=8)
    sock = m.finish("LandingBulb_nocol", sc, mat)
    g = M()
    # колба: цоколь, горлышко, шар (8 сегментов по кругу, 5 по высоте)
    g.cyl(0, 0, -0.38, -0.36, 0.013, 0.013, "glass", seg=8, cap_top=False, cap_bot=False)
    prof = [(-0.38, 0.013), (-0.395, 0.018), (-0.41, 0.026), (-0.43, 0.030), (-0.45, 0.027), (-0.465, 0.017),
            (-0.472, 0.0)]
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
        g.cyl(0, 0, z0, z1, r0, max(r1, 0.0005), "glass", seg=8, cap_top=False, cap_bot=False)
    glass = g.finish("LandingBulbGlass_nocol", sc, mat)
    glass.parent = sock
    return sock


def build_doormat(sc, mat):
    m = M()
    w, d, t = 0.60, 0.40, 0.012
    x0, x1, y0, y1 = -w / 2, w / 2, -d / 2, d / 2
    # верх со скосом по краю (резина), низ не нужен
    b = 0.015
    top = [(x0 + b, y0 + b, t), (x1 - b, y0 + b, t), (x1 - b, y1 - b, t), (x0 + b, y1 - b, t)]
    m.quad(top, "mat", [(0.03, 0.05), (0.97, 0.05), (0.97, 0.95), (0.03, 0.95)])
    base = [(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)]
    for i in range(4):
        j = (i + 1) % 4
        m.quad([base[i], base[j], top[j], top[i]], "mat", [(0.0, 0.0), (1.0, 0.0), (1.0, 0.04), (0.0, 0.04)])
    return m.finish("LandingDoormat_nocol", sc, mat)


def export(sc, obs, name):
    path = os.path.join(MODELS, name + ".gltf")
    for o in sc.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE", use_selection=True,
                              export_keep_originals=True, export_apply=True, export_yup=True,
                              use_active_scene=True)
    print("saved", path)


def build():
    sc = scene()
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Landing включена — запустите скрипт ещё раз")
    mat = material()
    rail = build_railing(sc, mat)
    rail.location = (0, 0, 0)
    bulb = build_bulb(sc, mat)
    bulb.location = (1.0, 0, 0)
    mat_ob = build_doormat(sc, mat)
    mat_ob.location = (1.5, 0, 0)
    tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("railing tris", tris(rail), "bulb tris", tris(bulb) + sum(tris(c) for c in bulb.children),
          "doormat tris", tris(mat_ob))
    for ob, name in ((rail, "landing_railing"), (bulb, "landing_bulb"), (mat_ob, "landing_doormat")):
        loc = ob.location.copy()
        ob.location = (0, 0, 0)
        export(sc, [ob] + list(ob.children), name)
        ob.location = loc


if __name__ == "__main__":
    build()
