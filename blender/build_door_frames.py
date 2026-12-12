# Дверные наличники квартиры: углы «на ус» (45°) и ровная развёртка.
#
# 2026-12-12: теперь только для входной двери (entry_door_frame). Межкомнатные рамы
# собираются заново целиком — blender/build_apartment_door_frames.py, встроенные рамы
# заглушек убирает blender/build_door_leaves_strip_frames.py.
#
# Было: в рамке ванной боковые планки шли до самого верха, а верхняя — на всю
# ширину, и в углах они лежали друг в друге (мерцание, «квадрат» в углу);
# у остальных рамок каждая грань получала текстуру целиком, поэтому на длинных
# планках волокна шли поперёк и косо.
#
# Стало: каждый наличник заново протягивается по своему сечению вдоль
# «П»-образного пути, верхняя и боковые планки сходятся по диагонали 45°,
# как у настоящего наличника. Текстура идёт вдоль планки, поперёк — по сечению,
# одинаково на всех трёх планках, поэтому рисунок сходится на стыке.
# Остальное в моделях (коробка, полотно, ручки, порог) не трогается, кроме:
#   - ванная: верхняя перекладина коробки укорочена до стоек (была внутри них);
#   - двустворчатая дверь: развёртка рамки вдоль планок вместо «на каждую грань».
#
# Запуск (Blender 5.2):
#   blender -b --python blender/build_door_frames.py
import os
import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
E = 1e-4


def rect(w, d0, d1):
    return [(0, d0), (w, d0), (w, d1), (0, d1)]


def chamfer_rect(w, d0, d1, c):
    return [(c, d0), (w - c, d0), (w, d0 + c), (w, d1 - c),
            (w - c, d1), (c, d1), (0, d1 - c), (0, d0 + c)]


# axis: вдоль какой оси ширина проёма ('x' или 'y'), глубина — другая ось.
# c — центр проёма по оси ширины, xi/xo — внутренний/внешний полуразмер,
# zi — низ верхней планки, (zt = zi + ширина планки).
# uv: rect (u0, v0, u1, v1) в координатах Blender; len — по какой оси UV
# идёт длина планки; tile — повторов на метр (если полоса во всю ширину
# текстуры), иначе вся длина вписывается в полосу.
CASINGS = {
    "bt_door_frame": dict(axis="x", c=0.0, xi=0.40, xo=0.47, zi=2.05, layers=[
        chamfer_rect(0.07, 0.0, 0.015, 0.003),
        chamfer_rect(0.07, -0.265, -0.25, 0.003)],
        uv=dict(rect=(0.314, 0.221, 0.373, 0.998), len="v")),
    "room_door_frame": dict(axis="y", c=-0.95, xi=0.425, xo=0.505, zi=2.05, layers=[
        rect(0.08, 2.01, 2.03)],
        uv=dict(rect=(0.25, 0.094, 0.5, 0.219), len="u")),
    "entry_door_frame": dict(axis="x", c=0.43, xi=0.45, xo=0.50, zi=2.05, layers=[
        rect(0.05, 0.055, 0.065)],
        uv=dict(rect=(0.859, 0.887, 0.984, 0.988), len="u")),
    "door_white_a": dict(axis="y", c=0.0, xi=0.40, xo=0.47, zi=2.05, layers=[
        rect(0.07, 0.013, 0.025)],
        uv=dict(rect=(0.0, 0.0, 1.0, 0.25), len="u", tile=2.0)),
}


def to3d(axis, c, w, d, z):
    return Vector((c + w, d, z)) if axis == "x" else Vector((d, c + w, z))


def wdz(axis, c, co):
    return (co.x - c, co.y, co.z) if axis == "x" else (co.y - c, co.x, co.z)


def inset(lo, hi, t, pad=0.004):
    span = hi - lo
    return lo + span * pad + t * span * (1 - 2 * pad)


def remove_old_casing(bm, spec, prof):
    axis, c, xi, xo, zi = spec["axis"], spec["c"], spec["xi"], spec["xo"], spec["zi"]
    W = max(p[0] for p in prof)
    zt = zi + W
    d0, d1 = min(p[1] for p in prof), max(p[1] for p in prof)
    kill, mat = [], None
    for f in bm.faces:
        pts = [wdz(axis, c, v.co) for v in f.verts]
        if not all(d0 - E <= d <= d1 + E for _, d, _ in pts):
            continue
        if not all(abs(w) <= xo + E and -E <= z <= zt + E for w, _, z in pts):
            continue
        post = all(abs(w) >= xi - E for w, _, _ in pts)
        head = all(z >= zi - E for _, _, z in pts)
        if post or head:
            kill.append(f)
            mat = f.material_index if mat is None else mat
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    return len(kill), (mat or 0)


def uv_of(spec, across, W, length, max_len):
    u0, v0, u1, v1 = spec["uv"]["rect"]
    tile = spec["uv"].get("tile")
    t_across = max(0.0, min(1.0, across / W))
    if spec["uv"]["len"] == "v":
        u = inset(u0, u1, t_across)
        v = inset(v0, v1, length / max_len) if not tile else v0 + length * tile
    else:
        v = inset(v0, v1, t_across, pad=0.08 if tile else 0.004)
        u = u0 + length * tile if tile else inset(u0, u1, length / max_len)
    return (u, v)


def build_casing(bm, uvl, spec, prof, mat):
    axis, c, xi, xo, zi = spec["axis"], spec["c"], spec["xi"], spec["xo"], spec["zi"]
    W = max(p[0] for p in prof)
    d0 = min(p[1] for p in prof)
    zt = zi + W
    max_len = max(zt, 2 * xo)
    n = len(prof)
    ca = sum(p[0] for p in prof) / n
    cd = sum(p[1] for p in prof) / n
    ddir = Vector((0, 1, 0)) if axis == "x" else Vector((1, 0, 0))
    wdir = Vector((1, 0, 0)) if axis == "x" else Vector((0, 1, 0))
    zdir = Vector((0, 0, 1))

    # рельс для точки сечения (a, d): низ-лево, угол-лево, угол-право, низ-право
    def rail(a, d):
        r = xi + a
        return [to3d(axis, c, -r, d, 0.0), to3d(axis, c, -r, d, zi + a),
                to3d(axis, c, r, d, zi + a), to3d(axis, c, r, d, 0.0)]

    rails = [rail(a, d) for a, d in prof]
    # сегменты: (индексы концов рельса, направление «a» наружу, длина-функция)
    segs = [(0, 1, -wdir, lambda p: p.z),
            (1, 2, zdir, lambda p: wdz(axis, c, p)[0] + xo),
            (3, 2, wdir, lambda p: p.z)]
    count = 0
    for s0, s1, adir, lenf in segs:
        for i in range(n):
            j = (i + 1) % n
            (ai, di), (aj, dj) = prof[i], prof[j]
            side = abs(dj - di) > abs(aj - ai)  # грань вдоль глубины (торец планки)
            pts = [rails[i][s0], rails[j][s0], rails[j][s1], rails[i][s1]]
            acr = [di - d0, dj - d0, dj - d0, di - d0] if side else [ai, aj, aj, ai]
            vs = [bm.verts.new(p) for p in pts]
            f = bm.faces.new(vs)
            f.material_index = mat
            f.smooth = False
            mid_a, mid_d = (ai + aj) / 2 - ca, (di + dj) / 2 - cd
            out = adir * mid_a + ddir * mid_d
            f.normal_update()
            if f.normal.dot(out) < 0:
                f.normal_flip()
            for loop in f.loops:
                k = vs.index(loop.vert)
                loop[uvl].uv = uv_of(spec, acr[k], W, lenf(pts[k]), max_len)
            count += 1
    # нижние торцы стоек (у пола)
    for s in (0, 3):
        vs = [bm.verts.new(rails[i][s]) for i in range(n)]
        f = bm.faces.new(vs)
        f.material_index = mat
        f.smooth = False
        f.normal_update()
        if f.normal.z > 0:
            f.normal_flip()
        for loop in f.loops:
            k = vs.index(loop.vert)
            a, d = prof[k]
            loop[uvl].uv = uv_of(spec, a, W, (d - d0), max_len)
        count += 1
    return count


def fix_bt_jamb(bm):
    """Перекладина коробки ванной была длиной до наружных краёв стоек."""
    caps = [f for f in bm.faces
            if all(abs(abs(v.co.x) - 0.40) < E and v.co.z >= 2.025 - E and -0.25 - E <= v.co.y <= E
                   for v in f.verts)]
    bmesh.ops.delete(bm, geom=caps, context="FACES")
    moved = 0
    for v in bm.verts:
        if v.co.z >= 2.025 - E and -0.25 - E <= v.co.y <= E and abs(v.co.x) > 0.375 + E \
                and abs(v.co.x) <= 0.40 + E and v.link_faces:
            # только вершины перекладины: у её граней все вершины не ниже 2.025
            if all(all(w.co.z >= 2.025 - E for w in f.verts) for f in v.link_faces):
                v.co.x = 0.375 if v.co.x > 0 else -0.375
                moved += 1
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    return len(caps), moved


def retile_trim(bm, uvl, mat_index, tile=2.0):
    """Плоская полоса ap_trim (во всю ширину текстуры): длина грани — вдоль U."""
    for f in bm.faces:
        if f.material_index != mat_index:
            continue
        co = [l.vert.co for l in f.loops]
        n = f.normal
        nax = max(range(3), key=lambda i: abs(n[i]))
        rest = [i for i in range(3) if i != nax]
        ext = {i: max(p[i] for p in co) - min(p[i] for p in co) for i in rest}
        la = max(rest, key=lambda i: ext[i])
        aa = [i for i in rest if i != la][0]
        amin = min(p[aa] for p in co)
        span = max(ext[aa], 0.08)
        for l in f.loops:
            p = l.vert.co
            l[uvl].uv = (p[la] * tile, 0.02 + 0.21 * (p[aa] - amin) / span)


def process(name):
    path = os.path.join(MODELS, name + ".gltf")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    log = [name]
    if name == "bt_door_frame":
        log.append("jamb caps/moved=%s" % (fix_bt_jamb(bm),))
    spec = CASINGS.get(name)
    if spec:
        for prof in spec["layers"]:
            killed, mat = remove_old_casing(bm, spec, prof)
            made = build_casing(bm, uvl, spec, prof, mat)
            log.append("casing removed=%d built=%d" % (killed, made))
    trim = [i for i, m in enumerate(me.materials) if m and m.name == "ApTrim"]
    if trim and name in ("double_door", "door_white_a"):
        if name == "double_door":
            retile_trim(bm, uvl, trim[0])
            log.append("trim re-uv")
    bm.to_mesh(me)
    bm.free()
    me.update()
    print("FRAMES:", " | ".join(log), "faces", len(me.polygons))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE",
                              export_keep_originals=True, export_yup=True,
                              export_apply=False, use_selection=False)


for nm in ("entry_door_frame",):
    process(nm)
