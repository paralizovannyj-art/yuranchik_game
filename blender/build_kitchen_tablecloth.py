"""Скатерть кухонного стола в два слоя — по референсу автора docs/references/kitchen/08_tablecloth_ref.webp
и фото 03: сверху светлая узорная скатерть с мягким краем и рюшей по низу, под ней синяя скатерть
длиннее, с волнистым краем и углами, свисающими «хвостиками».

Размер — под стол kt_table (0,70 × 0,80 м, высота 0,75; build_kitchen_soft.py).
Модель: locations/apartment/models/kt_tablecloth.gltf, атлас locations/apartment/textures/kt_tablecloth.png
(прямоугольники — blender/kitchen_tablecloth_atlas.json, делает build_kitchen_textures.py → make_tablecloth).

Оси Blender: X = X Godot, -Y = +Z Godot, Z — вверх. Начало — центр низа стола.
Сторона -X (Godot -X) — к дивану: там синяя скатерть короче, чтобы не лезть в подушки.

Запуск фоном: blender -b blender/kitchen.blend --python blender/build_kitchen_tablecloth.py
"""
import json
import math
import os

import bmesh
import bpy

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "kt_tablecloth.png")
ATLAS = json.load(open(os.path.join(ROOT, "blender", "kitchen_tablecloth_atlas.json"), encoding="utf-8"))
AW, AH = 512.0, 256.0

TW, TD, TH = 0.70, 0.80, 0.75      # стол (как в build_kitchen_soft.py)
NS = 14                            # отрезков по прямой части стороны
SOFA_SIDE = 3                      # сторона -X


def uv(name, u, v):
    x0, y0, x1, y1 = ATLAS[name]
    u = min(max(u, 0.0), 1.0)
    v = min(max(v, 0.0), 1.0)
    px = x0 + 1 + (x1 - x0 - 2) * u
    py = y1 - 1 - (y1 - y0 - 2) * v
    return (px / AW, 1 - py / AH)


def side_path(k, off, rc):
    """Точки стороны k (0: -Y, 1: +X, 2: +Y, 3: -X) по скруглённому прямоугольнику с отступом off
    от края стола: от середины одного угла до середины следующего.
    Возвращает [(x, y, nx, ny, u, cw)]: u — 0..1 вдоль стороны, cw — 1 на углу, 0 в середине."""
    L = (TW if k in (0, 2) else TD) / 2 + off
    W = (TD if k in (0, 2) else TW) / 2 + off
    pts = []
    c = L - rc
    for i in range(3):                                   # половина левого угла: 225° → 270°
        t = math.radians(225 + 22.5 * i)
        pts.append((-c + rc * math.cos(t), -(W - rc) + rc * math.sin(t), math.cos(t), math.sin(t)))
    for i in range(1, NS):
        x = -c + 2 * c * i / NS
        pts.append((x, -W, 0.0, -1.0))
    for i in range(3):                                   # половина правого угла: 270° → 315°
        t = math.radians(270 + 22.5 * i)
        pts.append((c + rc * math.cos(t), -(W - rc) + rc * math.sin(t), math.cos(t), math.sin(t)))
    ang = math.radians(90 * k)
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for x, y, nx, ny in pts:
        u = (x + L) / (2 * L)
        cw = max(0.0, (abs(x) - (L - 0.16)) / 0.16)       # 0 в середине → 1 у угла
        out.append((x * ca - y * sa, x * sa + y * ca, nx * ca - ny * sa, nx * sa + ny * ca, u, min(cw, 1.0)))
    return out


class Mesh:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()

    def face(self, pts, reg, uvs):
        f = self.bm.faces.new([self.bm.verts.new(p) for p in pts])
        for loop, (u, v) in zip(f.loops, uvs):
            loop[self.uv].uv = uv(reg, u, v)

    def band(self, top, bot, reg, v0, v1, inner=None, inset=0.0015):
        """Полоса между двумя рядами точек (сверху вниз). Наружу — reg, изнанка — inner (чуть внутрь)."""
        for i in range(len(top) - 1):
            a, b = top[i], top[i + 1]
            c, d = bot[i + 1], bot[i]
            self.face([a[0], d[0], c[0], b[0]], reg, [(a[1], v1), (d[1], v0), (c[1], v0), (b[1], v1)])
            if inner:
                pin = [self._in(p[0], p[2], inset) for p in (a, b, c, d)]
                self.face(pin, inner, [(a[1], v1), (b[1], v1), (c[1], v0), (d[1], v0)])

    @staticmethod
    def _in(p, n, d):
        return (p[0] - n[0] * d, p[1] - n[1] * d, p[2])

    def finish(self, name):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = True
        return me


def row(k, off, rc, zf, dn=None):
    """Ряд точек стороны k: отступ off(+сдвиг dn по нормали), высота zf(u, cw, i). Точка — (co, u, normal)."""
    res = []
    for i, (x, y, nx, ny, u, cw) in enumerate(side_path(k, 0.0, rc)):
        d = off + (dn(u, cw, i) if dn else 0.0)
        res.append(((x + nx * d, y + ny * d, zf(u, cw, i)), u, (nx, ny)))
    return res


def tablecloth():
    m = Mesh()
    rc = 0.03
    # --- верх: плоский, веером от центра, рисунок по всей площади
    top_ring = []
    for k in range(4):
        top_ring += row(k, 0.03, rc, lambda u, cw, i: TH + 0.004)[:-1]
    hx, hy = TW / 2 + 0.03, TD / 2 + 0.03
    c = (0.0, 0.0, TH + 0.004)
    for i in range(len(top_ring)):
        a, b = top_ring[i][0], top_ring[(i + 1) % len(top_ring)][0]
        m.face([c, a, b], "top", [((p[0] + hx) / (2 * hx), (p[1] + hy) / (2 * hy)) for p in (c, a, b)])

    # --- узорный край: мягкий перегиб, свисающая часть, рюша с фестонами
    for k in range(4):
        r0 = row(k, 0.030, rc, lambda u, cw, i: TH + 0.004)
        r1 = row(k, 0.052, rc, lambda u, cw, i: TH - 0.010)
        r2 = row(k, 0.061, rc, lambda u, cw, i: TH - 0.030)
        wave = lambda u, cw, i: 0.004 * math.sin(u * math.tau * 3 + k) + 0.010 * cw
        r3 = row(k, 0.066, rc, lambda u, cw, i: TH - 0.120 - 0.022 * cw, wave)
        m.band(r0, r1, "side", 0.92, 1.0)
        m.band(r1, r2, "side", 0.80, 0.92, "side_in")
        m.band(r2, r3, "side", 0.0, 0.80, "side_in")
        # рюша: верх чуть снаружи края, низ расходится складками, через точку — фестон выше
        f0 = row(k, 0.070, rc, lambda u, cw, i: TH - 0.104 - 0.022 * cw, wave)
        f1 = row(k, 0.084, rc, lambda u, cw, i: TH - 0.152 - 0.026 * cw + (0.012 if i % 2 else 0.0),
                 lambda u, cw, i: wave(u, cw, i) + (0.009 if i % 2 == 0 else -0.004))
        m.band(f0, f1, "frill", 0.0, 1.0, "side_in")

    # --- синяя нижняя скатерть: длиннее, волной, углы свисают хвостиками наружу
    for k in range(4):
        drop = 0.20 if k == SOFA_SIDE else 0.27
        tail = 0.05 if k == SOFA_SIDE else 0.11
        sh = k * 1.7
        b0 = row(k, 0.050, rc, lambda u, cw, i: TH - 0.075)
        b1 = row(k, 0.056, rc, lambda u, cw, i: TH - 0.190 - 0.03 * cw * cw,
                 lambda u, cw, i: 0.005 * math.sin(u * math.tau * 2 + sh))
        b2 = row(k, 0.064, rc,
                 lambda u, cw, i: TH - drop + 0.016 * math.sin(u * math.tau * 2.5 + sh) - tail * cw ** 2,
                 lambda u, cw, i: 0.014 * math.sin(u * math.tau * 3 + sh + 1) + 0.045 * cw ** 2)
        m.band(b0, b1, "blue", 0.55, 1.0, "blue_in")
        m.band(b1, b2, "blue", 0.0, 0.55, "blue_in")
    return m


def material():
    mt = bpy.data.materials.get("KtTablecloth") or bpy.data.materials.new("KtTablecloth")
    mt.use_nodes = True
    mt.use_backface_culling = True                     # изнанка — свои грани, двусторонность не нужна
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


def remove(name):
    ob = bpy.data.objects.get(name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)
    me = bpy.data.meshes.get(name)
    if me:
        bpy.data.meshes.remove(me)


def build():
    sc = bpy.data.scenes.get("Kitchen") or bpy.data.scenes.new("Kitchen")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Kitchen включена — запустите скрипт ещё раз")
    vis = "KtTablecloth_nocol"
    remove(vis)
    me = tablecloth().finish(vis)
    me.materials.append(material())
    ob = bpy.data.objects.new(vis, me)
    col = bpy.data.collections.get("KitchenSoft") or sc.collection
    col.objects.link(ob)
    for o in sc.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, "kt_tablecloth.gltf"), export_format="GLTF_SEPARATE",
                              use_selection=True, use_active_scene=True, export_keep_originals=True,
                              export_apply=True, export_yup=True)
    ob.location = (1.0, -6.0, 0)
    print(f"kt_tablecloth: {sum(len(p.vertices) - 2 for p in me.polygons)} tris")


if __name__ == "__main__":
    build()
