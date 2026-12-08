"""Диван и стул в чехле для кухни квартиры 47 — по референсам автора
docs/references/kitchen/07_sofa_ref.webp (коричневый двухместный диван) и 06_chair_ref.webp (стул в тёмно-синем
чехле до пола; по просьбе автора без вырезов — чехол просто накинут).

Модели: locations/apartment/models/kt_sofa.gltf и kt_chair.gltf, атлас locations/apartment/textures/kt_seats.png
(прямоугольники — blender/kitchen_seats_atlas.json, делает build_kitchen_textures.py).

Форма — скруглённые коробки (bevel) и юбка чехла до пола (без вырезов, складками); свет нарисован в текстуре: верх светлее,
грани к полу темнее, низ и изнанка тёмные. UV каждой грани берётся из прямоугольника атласа по её
направлению (верх / бок / низ), в пределах всей детали — чтобы рисунок шёл без разрывов по скруглениям.

Начало моделей — центр низа, перед смотрит на -Y Blender (= +Z Godot).

Запуск: в живом Blender через Blender MCP (сцена «Kitchen»)
    exec(open(r"<проект>/blender/build_kitchen_seats.py", encoding="utf-8").read(), {"__name__": "__main__"})
или фоном: blender -b blender/kitchen.blend --python blender/build_kitchen_seats.py
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_seats.png")
ATLAS = json.load(open(os.path.join(ROOT, "blender", "kitchen_seats_atlas.json"), encoding="utf-8"))
SIZE = 512.0


def rect_uv(name, u, v):
    x0, y0, x1, y1 = ATLAS[name]
    pad = 1.0
    u = min(max(u, 0.0), 1.0)
    v = min(max(v, 0.0), 1.0)
    px = x0 + pad + (x1 - x0 - 2 * pad) * u
    py = y1 - pad - (y1 - y0 - 2 * pad) * v        # v=0 — низ прямоугольника
    return (px / SIZE, 1 - py / SIZE)


class Model:
    """Собирает деталь за деталью в один bmesh; у каждой детали свои прямоугольники атласа."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()

    def _map(self, faces, lo, hi, up, side, down, back=None):
        size = [max(hi[k] - lo[k], 1e-6) for k in range(3)]

        def nrm(co, k):
            return (co[k] - lo[k]) / size[k]

        for f in faces:
            n = f.normal
            if n.z > 0.6:
                reg, ax = up, (0, 1)
            elif n.z < -0.6:
                reg, ax = down, (0, 1)
            elif back and n.y > 0.6:
                reg, ax = back, (0, 2)
            elif abs(n.x) > abs(n.y):
                reg, ax = side, (1, 2)
            else:
                reg, ax = side, (0, 2)
            for loop in f.loops:
                co = loop.vert.co
                u = nrm(co, ax[0])
                if ax == (1, 2) and n.x < 0:
                    u = 1 - u
                loop[self.uv].uv = rect_uv(reg, u, nrm(co, ax[1]))

    def rbox(self, x0, x1, y0, y1, z0, z1, r, up, side, down=None, back=None, seg=2, tilt=None):
        """Скруглённая коробка: радиус r по всем рёбрам. tilt=(угол°, ось-точка y, z) — наклон назад вокруг X."""
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                           (z0 + z1) / 2 + v.co.z * (z1 - z0)))
        if r > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges) + list(tmp.verts), offset=r, segments=seg, profile=0.5,
                            affect="EDGES", clamp_overlap=True)
        tmp.normal_update()
        lo, hi = (x0, y0, z0), (x1, y1, z1)
        uv = tmp.loops.layers.uv.verify()
        # UV считаем во временном bmesh, потом переносим
        self_uv, self.uv = self.uv, uv
        self._map(tmp.faces, lo, hi, up, side, down or side, back)
        self.uv = self_uv
        if tilt:
            ang, py, pz = tilt
            m = Matrix.Translation((0, py, pz)) @ Matrix.Rotation(math.radians(ang), 4, "X") @ \
                Matrix.Translation((0, -py, -pz))
            for v in tmp.verts:
                v.co = m @ v.co
        self._merge(tmp)

    def _merge(self, tmp):
        me = bpy.data.meshes.new("_tmp_seats")
        tmp.to_mesh(me)
        tmp.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)

    def quad(self, pts, reg, uvs):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        for loop, (u, v) in zip(f.loops, uvs):
            loop[self.uv].uv = rect_uv(reg, u, v)
        return f

    def finish(self, name):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = True                        # ткань мягкая — сглаженные нормали
        return me


# ---------------------------------------------------------------- диван (фото 07)
SOFA_L, SOFA_D = 2.00, 0.62
FOOT = 0.05


def sofa():
    m = Model()
    hl, hd = SOFA_L / 2, SOFA_D / 2
    arm = 0.17
    # ножки — тёмные бруски под углами
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (hl - 0.09), sy * (hd - 0.07)
            m.rbox(x - 0.035, x + 0.035, y - 0.035, y + 0.035, 0, FOOT + 0.01, 0, "feet", "feet")
    # основа под подушками
    m.rbox(-hl + arm - 0.01, hl - arm + 0.01, -hd, hd, FOOT, 0.31, 0.03, "sofa_dark", "sofa_front", "sofa_dark",
           back="sofa_dark")
    # подлокотники — толстые, скруглённые сверху и снаружи
    for sx in (-1, 1):
        x0, x1 = (-hl, -hl + arm) if sx < 0 else (hl - arm, hl)
        m.rbox(x0, x1, -hd, hd, FOOT, 0.62, 0.06, "sofa_top", "sofa_front", "sofa_dark", back="sofa_dark")
    # спинка — одна мягкая, с круглым верхом, чуть наклонена назад
    m.rbox(-hl + arm - 0.01, hl - arm + 0.01, hd - 0.24, hd, 0.28, 0.84, 0.09, "sofa_top", "sofa_back", "sofa_dark",
           back="sofa_dark", tilt=(-6, hd, 0.28))
    # две подушки сиденья, чуть свисают вперёд
    w = (SOFA_L - 2 * arm) / 2
    for i in (0, 1):
        x0 = -hl + arm + i * w
        m.rbox(x0 + 0.005, x0 + w - 0.005, -hd - 0.03, hd - 0.21, 0.29, 0.48, 0.065, "sofa_top", "sofa_back",
               "sofa_dark")
    return m, [(-hl, hl, -hd, hd, 0, 0.84)]


# ---------------------------------------------------------------- стул в чехле (фото 06)
CH_W, CH_D, CH_H = 0.46, 0.50, 0.48


def chair():
    m = Model()
    hw, hd = CH_W / 2, CH_D / 2
    top = CH_H - 0.035
    flare = 0.022                                     # чехол к полу чуть шире
    # чехол просто накинут: ткань висит до пола без вырезов, мягкими складками,
    # на углах свисает чуть ниже и отходит наружу
    ts = [i / 8 for i in range(9)]
    sides = [((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))]
    for k, ((ax, ay), (bx, by)) in enumerate(sides):
        nx, ny = (by - ay), -(bx - ax)                # наружная нормаль стороны (по часовой — наружу)
        ln = math.hypot(nx, ny)
        nx, ny = nx / ln, ny / ln

        pn = sides[k - 1]                              # соседние стороны — их нормали на углах
        nn = sides[(k + 1) % 4]
        n_prev = ((pn[1][1] - pn[0][1]), -(pn[1][0] - pn[0][0]))
        n_next = ((nn[1][1] - nn[0][1]), -(nn[1][0] - nn[0][0]))
        n_prev = (n_prev[0] / math.hypot(*n_prev), n_prev[1] / math.hypot(*n_prev))
        n_next = (n_next[0] / math.hypot(*n_next), n_next[1] / math.hypot(*n_next))

        def hem(t):
            corner = max(0.0, 1 - min(t, 1 - t) / 0.18)            # 1 на углу, 0 к середине
            soft = 1 - corner
            fold = 0.008 * math.sin(t * math.pi * 6 + k * 1.3) * soft    # складки
            o = flare + fold + 0.012 * corner
            z = 0.014 + 0.006 * math.sin(t * math.pi * 4 + k) * soft - 0.012 * corner
            adj = n_prev if t < 0.5 else n_next
            w = 1.0 if t in (0.0, 1.0) else 0.0                     # на самом углу — наружу по диагонали
            return (nx * o + adj[0] * o * w, ny * o + adj[1] * o * w), z

        for i in range(len(ts) - 1):
            t0, t1 = ts[i], ts[i + 1]
            p = [(ax + (bx - ax) * t, ay + (by - ay) * t) for t in (t0, t1)]
            (d0, z0), (d1, z1) = hem(t0), hem(t1)
            b0 = (p[0][0] + d0[0], p[0][1] + d0[1], z0)
            b1 = (p[1][0] + d1[0], p[1][1] + d1[1], z1)
            u0, u1 = t0, t1
            outer = [b0, b1, (p[1][0], p[1][1], top), (p[0][0], p[0][1], top)]
            m.quad(outer, "chair_side", [(u0, 0), (u1, 0), (u1, 1), (u0, 1)])
            m.quad(outer[::-1], "chair_dark", [(u0, 1), (u1, 1), (u1, 0), (u0, 0)])   # изнанка
    # дно сиденья (видно снизу)
    m.quad([(-hw, hd, top - 0.03), (hw, hd, top - 0.03), (hw, -hd, top - 0.03), (-hw, -hd, top - 0.03)],
           "chair_dark", [(0, 0), (1, 0), (1, 1), (0, 1)])
    # мягкое сиденье поверх юбки
    m.rbox(-hw - 0.004, hw + 0.004, -hd - 0.004, hd + 0.004, top - 0.04, CH_H, 0.03, "chair_top", "chair_side",
           "chair_dark")
    # спинка: от сиденья до верха, наклонена назад, верх скруглён (ниже сиденья — юбка)
    m.rbox(-hw + 0.01, hw - 0.01, hd - 0.075, hd + 0.004, top - 0.04, 1.00, 0.035, "chair_top", "chair_side", "chair_dark",
           tilt=(-7, hd, CH_H))
    return m, [(-hw, hw, -hd, hd, 0, 1.0)]


ITEMS = [("kt_sofa", "KtSofa", sofa), ("kt_chair", "KtChair", chair)]


def material():
    m = bpy.data.materials.get("KtSeats") or bpy.data.materials.new("KtSeats")
    m.use_nodes = True
    nt = m.node_tree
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
    return m


def remove(name):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    me = bpy.data.meshes.get(name)
    if me:
        bpy.data.meshes.remove(me)


def box_mesh(name, b):
    x0, x1, y0, y1, z0, z1 = b
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                       (z0 + z1) / 2 + v.co.z * (z1 - z0)))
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
    col = bpy.data.collections.get("KitchenSeats")
    if not col:
        col = bpy.data.collections.new("KitchenSeats")
        sc.collection.children.link(col)
    report = []
    for i, (fname, oname, fn) in enumerate(ITEMS):
        vis = oname + "_nocol"
        remove(vis)
        for k in range(3):
            remove(f"{oname}Col{k}-colonly")
        m, cols = fn()
        me = m.finish(vis)
        me.materials.append(mat)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        objs = [ob]
        for k, b in enumerate(cols):
            cn = f"{oname}Col{k}-colonly"
            cob = bpy.data.objects.new(cn, box_mesh(cn, b))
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
            o.location = (i * 2.0, -9.0, 0)
            if o is not ob:
                o.hide_set(True)
    print("\n".join(report))


if __name__ == "__main__":
    build()
