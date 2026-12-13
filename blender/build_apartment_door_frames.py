# Дверные рамы квартиры — все межкомнатные двери одинаково, по образцу ванной
# (фото автора docs/references/bathroom/04_door_towels.webp).
#
# Рама каждой двери — своя модель под свой проём, но устроены одинаково:
#   коробка  — стойки и перекладина на ВСЮ толщину стены (у некоторых проёмов стены двойные),
#              чтобы белых откосов стены не было видно; грани, прилегающие к стене, не строятся;
#   стоп     — планка 12 мм по периметру просвета, в неё упирается дверь (у глухих дверей-
#              заглушек не нужна);
#   наличник — плоская доска 70 × 15 мм с фасками, углы «на ус» (45°), отступ 5 мм от кромки
#              коробки. Где у проёма вплотную соседняя стена или короб, стойка наличника уже;
#   порожек  — тёмное дерево между стойками (в ванной 18 мм, у остальных 12 мм — под полотном).
# Один материал, одна текстура door_frame.png (blender/build_door_frame_tex.py).
#
# Координаты Blender: x — поперёк проёма (0 — середина), y = 0 — плоскость стены со стороны A,
# y < 0 — вглубь стены к стороне B, z — вверх от пола. Начало координат — середина проёма на полу.
# Как модель стоит в сцене (apartment.tscn) — в комментарии у каждой рамы.
#
# Запуск (Blender 5.2): blender -b --python blender/build_apartment_door_frames.py
import os

import bmesh
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
TEX = os.path.join(ROOT, "locations", "apartment", "textures", "door_frame.png")

W = 0.07  # ширина наличника
FRAMES = [
    # Ванная. Две стены вплотную: коридор 15 см + ванная 10 см. A — коридор.
    # В сцене: Bathroom/Doors/DoorFrame, (-8.45, 8.4, 0.47), поворот −90°.
    dict(name="bt_door_frame", node="BtDoorFrame_nocol", xo=0.40, xi=0.375, zt=2.07, zi=2.045,
         wall=0.25, stop=(-0.010, -0.045), th=0.018,
         casing={"A": (W, W, W), "B": (W, W, W)}),
    # Комната Юрчика. Две стены: торец коридора 6 см + стена комнаты 6 см. A — коридор.
    # Слева в коридоре угол со стеной коридора — стойка наличника 4 см.
    # В сцене: YurchikRoom/DoorFrame, (-7.975, 8.4, 1.38), поворот 0°.
    dict(name="door_frame_room", node="DoorFrameRoom_nocol", xo=0.45, xi=0.425, zt=2.08, zi=2.055,
         wall=0.12, stop=(-0.020, -0.056), th=0.012,
         casing={"A": (0.04, W, W), "B": (W, W, W)}),
    # Кухня. Южная стена 15 см + тонкая стена кухни 1 см. A — коридор, B — кухня.
    # Справа на кухне вплотную вентиляционный короб — стойка наличника 4,5 см.
    # В сцене: Kitchen/Doors/DoorFrame, (-3.705, 8.4, -0.45), поворот 0°.
    dict(name="door_frame_kitchen", node="DoorFrameKitchen_nocol", xo=0.425, xi=0.40, zt=2.05, zi=2.025,
         wall=0.16, stop=(-0.060, -0.098), th=0.012,
         casing={"A": (W, W, W), "B": (W, 0.045, W)}),
    # Белая дверь-заглушка в коридоре (DoorWhiteA): ниша 12 см, дверь — картинка на плоскости.
    # В сцене: Kvartira/DoorFrameWhiteA, (-8.45, 8.4, -1.552), поворот −90°;
    # та же модель — Kvartira/DoorFrameWhiteB, торец коридора (северная стена), (-7.95, 8.4, -2.2), поворот 180°.
    dict(name="door_frame_white_a", node="DoorFrameWhiteA_nocol", xo=0.40, xi=0.375, zt=2.05, zi=2.025,
         wall=0.12, stop=None, th=0.012, casing={"A": (W, W, W)}),
    # Двустворчатая стеклянная дверь-заглушка: ниша 12 см в южной стене, коробка 5 см.
    # В сцене: Kvartira/DoorFrameDouble, (-5.725, 8.4, -0.45), поворот 0°.
    dict(name="door_frame_double", node="DoorFrameDouble_nocol", xo=0.675, xi=0.625, zt=2.05, zi=2.0,
         wall=0.12, stop=None, th=0.012, casing={"A": (W, W, W)}),
]

STOP_T = 0.012
CAS_T, CAS_REVEAL = 0.015, 0.005
LEN = 2.12             # сколько метров детали ложится на всю высоту текстуры

# колонки текстуры (u): лицо наличника, коробка изнутри, кромки, порожек
U_CAS = (0.0, 0.5)
U_JAMB = (0.5, 0.75)
U_EDGE = (0.75, 0.875)
U_TH = (0.875, 1.0)


def col(rng, t):
    return rng[0] + (rng[1] - rng[0]) * (0.03 + 0.94 * max(0.0, min(1.0, t)))


def v_post(z):
    return z / LEN


def v_head(x):
    # перекладина берёт середину текстуры (без грязи у пола)
    return 0.30 + (x + 0.5) / LEN


def build(spec):
    XO, XI, ZT, ZI, WALL, TH_H = (spec[k] for k in ("xo", "xi", "zt", "zi", "wall", "th"))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")

    def face(pts, uvs, out=None):
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.smooth = False
        f.normal_update()
        if out is not None and f.normal.dot(Vector(out)) < 0:
            f.normal_flip()
        for l in f.loops:
            l[uvl].uv = uvs[vs.index(l.vert)]
        return f

    # ---------- коробка ----------
    for s in (-1, 1):
        x = s * XI
        face([(x, 0, 0), (x, -WALL, 0), (x, -WALL, ZI), (x, 0, ZI)],
             [(col(U_JAMB, 0), v_post(0)), (col(U_JAMB, 1), v_post(0)),
              (col(U_JAMB, 1), v_post(ZI)), (col(U_JAMB, 0), v_post(ZI))], out=(-s, 0, 0))
        for y, n in ((0.0, 1), (-WALL, -1)):
            face([(x, y, 0), (s * XO, y, 0), (s * XO, y, ZT), (x, y, ZT)],
                 [(col(U_EDGE, 0), v_post(0)), (col(U_EDGE, 1), v_post(0)),
                  (col(U_EDGE, 1), v_post(ZT)), (col(U_EDGE, 0), v_post(ZT))], out=(0, n, 0))
    face([(-XI, 0, ZI), (XI, 0, ZI), (XI, -WALL, ZI), (-XI, -WALL, ZI)],
         [(col(U_JAMB, 0), v_head(-XI)), (col(U_JAMB, 0), v_head(XI)),
          (col(U_JAMB, 1), v_head(XI)), (col(U_JAMB, 1), v_head(-XI))], out=(0, 0, -1))
    for y, n in ((0.0, 1), (-WALL, -1)):
        face([(-XI, y, ZI), (XI, y, ZI), (XI, y, ZT), (-XI, y, ZT)],
             [(col(U_EDGE, 0), v_head(-XI)), (col(U_EDGE, 0), v_head(XI)),
              (col(U_EDGE, 1), v_head(XI)), (col(U_EDGE, 1), v_head(-XI))], out=(0, n, 0))

    # ---------- стоп-планка ----------
    if spec["stop"]:
        Y0, Y1 = spec["stop"]
        XS, ZS = XI - STOP_T, ZI - STOP_T
        tj0, tj1 = -Y0 / WALL, -Y1 / WALL
        for s in (-1, 1):
            face([(s * XS, Y0, TH_H), (s * XS, Y1, TH_H), (s * XS, Y1, ZS), (s * XS, Y0, ZS)],
                 [(col(U_JAMB, tj0), v_post(TH_H)), (col(U_JAMB, tj1), v_post(TH_H)),
                  (col(U_JAMB, tj1), v_post(ZS)), (col(U_JAMB, tj0), v_post(ZS))], out=(-s, 0, 0))
            for y, n in ((Y0, 1), (Y1, -1)):
                face([(s * XS, y, TH_H), (s * XI, y, TH_H), (s * XI, y, ZI), (s * XS, y, ZI)],
                     [(col(U_EDGE, 0), v_post(TH_H)), (col(U_EDGE, 1), v_post(TH_H)),
                      (col(U_EDGE, 1), v_post(ZI)), (col(U_EDGE, 0), v_post(ZI))], out=(0, n, 0))
        face([(-XS, Y0, ZS), (XS, Y0, ZS), (XS, Y1, ZS), (-XS, Y1, ZS)],
             [(col(U_JAMB, tj0), v_head(-XS)), (col(U_JAMB, tj0), v_head(XS)),
              (col(U_JAMB, tj1), v_head(XS)), (col(U_JAMB, tj1), v_head(-XS))], out=(0, 0, -1))
        for y, n in ((Y0, 1), (Y1, -1)):
            face([(-XS, y, ZS), (XS, y, ZS), (XS, y, ZI), (-XS, y, ZI)],
                 [(col(U_EDGE, 0), v_head(-XS)), (col(U_EDGE, 0), v_head(XS)),
                  (col(U_EDGE, 1), v_head(XS)), (col(U_EDGE, 1), v_head(-XS))], out=(0, n, 0))

    # ---------- наличники (углы на ус) ----------
    # сечение: (a — поперёк от кромки у проёма, 0..W; d — от стены наружу); задняя грань не строится
    C1, C2 = 0.002, 0.003
    PROF = [(0.0, 0.0), (0.0, CAS_T - C1), (C1, CAS_T), (W - C2, CAS_T), (W, CAS_T - C2), (W, 0.0)]
    CI, CZ = XI + CAS_REVEAL, ZI + CAS_REVEAL

    for side_key, (wl, wr, wh) in spec["casing"].items():
        side = 1 if side_key == "A" else -1
        y0 = 0.0 if side > 0 else -WALL
        sl, sr, sh = wl / W, wr / W, wh / W   # узкая стойка — сечение сжато по ширине

        def rail(a):
            return [(-(CI + a * sl), 0.0), (-(CI + a * sl), CZ + a * sh),
                    (CI + a * sr, CZ + a * sh), (CI + a * sr, 0.0)]

        for i in range(len(PROF) - 1):
            (a0, d0), (a1, d1) = PROF[i], PROF[i + 1]
            front = abs(d0 - CAS_T) < 1e-6 and abs(d1 - CAS_T) < 1e-6
            r0, r1 = rail(a0), rail(a1)
            if front:
                ua0, ua1 = col(U_CAS, a0 / W), col(U_CAS, a1 / W)
            else:
                ua0, ua1 = col(U_EDGE, 0.2), col(U_EDGE, 0.8)
            mid_a = (a0 + a1) / 2
            for k0, k1, kind in ((0, 1, "L"), (1, 2, "H"), (3, 2, "R")):
                pts = [(p[0], y0 + side * d, p[1]) for p, d in
                       ((r0[k0], d0), (r1[k0], d1), (r1[k1], d1), (r0[k1], d0))]
                if kind == "H":
                    vv = [v_head(p[0]) for p in pts]
                    out_a = (0, 0, 1) if mid_a > W / 2 else (0, 0, -1)
                else:
                    vv = [v_post(p[2]) for p in pts]
                    sx = -1 if kind == "L" else 1
                    out_a = (sx, 0, 0) if mid_a > W / 2 else (-sx, 0, 0)
                out = (0, side, 0) if front else (out_a[0], side * 0.3, out_a[2])
                face(pts, list(zip([ua0, ua1, ua1, ua0], vv)), out=out)

    # ---------- порожек ----------
    if TH_H > 0:
        C = 0.004
        TPROF = [(0.0, 0.0), (0.0, TH_H - C), (-C, TH_H), (-WALL + C, TH_H), (-WALL, TH_H - C), (-WALL, 0.0)]
        for i in range(len(TPROF) - 1):
            (y0, z0), (y1, z1) = TPROF[i], TPROF[i + 1]
            t0, t1 = i / (len(TPROF) - 1), (i + 1) / (len(TPROF) - 1)
            my, mz = (y0 + y1) / 2 + WALL / 2, (z0 + z1) / 2
            face([(-XI, y0, z0), (XI, y0, z0), (XI, y1, z1), (-XI, y1, z1)],
                 [(col(U_TH, t0), 0.05), (col(U_TH, t0), 0.05 + 2 * XI / LEN),
                  (col(U_TH, t1), 0.05 + 2 * XI / LEN), (col(U_TH, t1), 0.05)],
                 out=(0, my, mz + 0.001))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)

    # ---------- объект, материал, экспорт ----------
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new(spec["node"])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(spec["node"], me)
    bpy.context.scene.collection.objects.link(ob)

    mat = bpy.data.materials.new("DoorFrame")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.0
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(TEX)
    nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(mat)

    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print("FRAME %s: tris %d" % (spec["name"], tris))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(MODELS, spec["name"] + ".gltf"),
                              export_format="GLTF_SEPARATE", export_texture_dir="../textures",
                              export_keep_originals=True, export_yup=True, export_apply=False,
                              use_selection=False)


for spec in FRAMES:
    build(spec)
