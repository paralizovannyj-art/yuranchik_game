# -*- coding: utf-8 -*-
# Кисти Юрчика — как у модели игрока Garry's Mod: сетка ладони и пальцев и кости пальцев ValveBiped.
#
# Откуда: модель игрока GMod Kleiner (gm_playermodel_examples.7z → kleiner/Kleiner_reference.smd из
#   https://github.com/robotboy655/gmod-animations, см. assets/animations/gmod/CREDITS.txt). Берутся только
#   треугольники кистей (вес на кости Hand и Finger*) и кости кисти и пальцев в покое.
# Как:
#   1. Кисть GMod ставится на запястье Юрчика: начало кости Hand совпадает, оси кисти (к среднему пальцу +
#      нормаль ладони) совпадают с осями старой кисти Юрчика, масштаб — по росту (Юрчик ниже человека GMod).
#   2. Кости пальцев Юрчика переставляются точно на кости пальцев GMod (те же точки, та же поза покоя — как
#      у модели GMod: пальцы чуть согнуты). Кость Hand остаётся на месте.
#   3. Текстура: каждый палец развёрнут в полоску своего старого пальца, ладонь — на свою заплатку (тот же
#      атлас и материал). Перчатку без пальцев закрашивает paint_skin: голая кожа в тон лица, складки на
#      суставах; ногти и кончики со старой текстуры остаются.
#   4. Старые кисти удаляются из сетки, новые вливаются в неё со своими весами (имена костей — как в GMod).
#   5. Поза старых пальцев (хват рукояти) сохраняется действием «HammerGrip» — её накладывает игра,
#      пока молоток в руке (yurchik_anim.gd).
# Перед ним — gmod_arms_yurchik.py (длины рук и кости-помощники). После него: convert_clips_to_gmod.py (свои клипы), retarget_gmod_yurchik.py (клипы GMod),
# convert_phone_hold_hands.py (хват телефона) — все берут новые кости кисти.
#
# Запуск в живом Blender (Blender MCP), открыт tools/blender/yurchik_v3.blend:
#   ns = {"YUR_ROOT": r"<проект>", "YUR_KLEINER": r"<путь к Kleiner_reference.smd>"}
#   exec(open(r"<проект>\tools\blender\gmod_hands_yurchik.py", encoding="utf-8").read(), ns)
import bpy, bmesh, re, math
from mathutils import Matrix, Vector, Euler
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

ROOT = globals().get("YUR_ROOT", r"C:\Users\mrs\Documents\yuranchik_game")
KLEINER = globals().get("YUR_KLEINER")
INCH = 0.0254
VB = "ValveBiped.Bip01_"
SEGS = ("", "1", "2")
FINGERS = [f + s for f in "01234" for s in SEGS]
HAND_RE = re.compile(r"_(L|R)_(Hand|Finger)")


def hand_set(side):
    return [VB + side + "_Hand"] + [VB + side + "_Finger" + f for f in FINGERS]


def palm_normal(head, side):
    """Нормаль ладони по костяшкам (как в retarget_gmod_yurchik.py)."""
    p = VB + side + "_"
    return (head(p + "Finger1") - head(p + "Finger4")).cross(head(p + "Finger2") - head(p + "Hand")).normalized()


def frame(d, n):
    x = d.normalized()
    z = (n - x * n.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def load_smd(path):
    """Кости в покое (мировые матрицы, дюймы), родители и треугольники [(материал, [(pos, {кость: вес})]*3)]."""
    names, par, loc, tris = {}, {}, {}, []
    mode = None
    lines = open(path, encoding="latin-1").read().splitlines()
    i = 0
    while i < len(lines):
        t = lines[i].split()
        if not t:
            i += 1
            continue
        if t[0] in ("nodes", "skeleton", "triangles"):
            mode = t[0]
            i += 1
            continue
        if t[0] == "end":
            mode = None
            i += 1
            continue
        if mode == "nodes":
            q = lines[i].split('"')
            names[int(t[0])] = q[1]
            par[int(t[0])] = int(q[2])
        elif mode == "skeleton" and t[0] != "time" and int(t[0]) not in loc:
            v = [float(x) for x in t[1:7]]
            loc[int(t[0])] = Matrix.Translation(v[:3]) @ Euler(v[3:6], 'XYZ').to_matrix().to_4x4()
        elif mode == "triangles":
            mat = lines[i].strip()
            vs = []
            for ln in lines[i + 1:i + 4]:
                f = ln.split()
                n = int(f[9]) if len(f) > 9 else 0
                w = {names[int(f[10 + 2 * k])]: float(f[11 + 2 * k]) for k in range(n)} if n else {names[int(f[0])]: 1.0}
                vs.append((Vector([float(x) for x in f[1:4]]), w))
            tris.append((mat, vs))
            i += 4
            continue
        i += 1
    world = {}

    def g(k):
        if k not in world:
            world[k] = loc[k] if par[k] < 0 else g(par[k]) @ loc[k]
        return world[k]

    bones = {names[k]: g(k) for k in names}
    parent = {names[k]: (names[par[k]] if par[k] >= 0 else None) for k in names}
    return bones, parent, tris


# ----------------------------------------------------------------------------- развёртка кисти
def face_part(vids, weights, side):
    """Часть кисти по сумме весов треугольника: "hand" (ладонь, запястье) или номер пальца "0".."4"."""
    acc = {}
    for i in vids:
        for n, w in weights[i].items():
            m = re.search(r"_%s_Finger([0-4])" % side, n)
            k = m.group(1) if m else "hand"
            acc[k] = acc.get(k, 0.0) + w
    return max(acc, key=acc.get)


class Param:
    """Координаты точки относительно пальца: t — вдоль цепочки фаланг (0..1 — первая, 1..2 — вторая,
    2..3 — кончик), угол — вокруг кости от нормали ладони."""

    def __init__(self, geo, side, pts):
        self.geo, self.side = geo, side
        h = geo["head"]
        self.n = palm_normal(h, side)
        self.pts = pts
        self.tipmax = {}

    def bones(self, f):
        return [VB + self.side + "_Finger" + f + k for k in SEGS]

    def chain(self, f, q):
        h, tl = self.geo["head"], self.geo["tail"]
        best = None
        for k, n in enumerate(self.bones(f)):
            a, b = h(n), tl(n)
            d = b - a
            L = d.length
            x = (q - a).dot(d) / (L * L)
            lo = -0.6 if k == 0 else 0.0
            hi = 9.0 if k == 2 else 1.0
            xc = min(max(x, lo), hi)
            dist = (q - (a + d * xc)).length
            if best is None or dist < best[0] - 1e-9:
                best = (dist, k, x, a, d)
        _, k, x, a, d = best
        if k == 2:
            x = x / self.tipmax.get(f, 1.0)
        dn = d.normalized()
        z = (self.n - dn * self.n.dot(dn)).normalized()
        y = z.cross(dn)
        r = q - a - dn * (q - a).dot(dn)
        ang = math.atan2(r.dot(y), r.dot(z)) % (2 * math.pi)
        return k + min(max(x, -0.6 if k == 0 else 0.0), 1.05), ang

    def set_tip(self, f, pts):
        h, tl = self.geo["head"], self.geo["tail"]
        n = self.bones(f)[2]
        a, d = h(n), tl(n) - h(n)
        self.tipmax[f] = max([(q - a).dot(d) / d.length_squared for q in pts] + [1e-3])

    def planar(self, q, patch):
        """Ладонь: проекция на плоскость (вдоль кисти, поперёк кисти) → прямоугольник заплатки."""
        h = self.geo["head"]
        hand = VB + self.side + "_Hand"
        a = h(hand)
        d = (h(VB + self.side + "_Finger2") - a)
        x = d.normalized()
        w = (h(VB + self.side + "_Finger1") - h(VB + self.side + "_Finger4"))
        y = (w - x * w.dot(x)).normalized()
        L = d.length
        s = (q - a).dot(x) / L                  # 0 — запястье, 1 — костяшки
        c = (q - a).dot(y) / L                  # поперёк, примерно −0.6..0.6
        u0, v0, u1, v1 = patch
        return (u0 + (u1 - u0) * min(max(c * 0.8 + 0.5, 0.0), 1.0),
                v1 - (v1 - v0) * min(max(s * 0.8 + 0.1, 0.0), 1.0))


class FingerFit:
    """Старая полоска пальца: u — линейно по углу вокруг пальца (шов — край полоски), v — по t (таблица)."""

    def __init__(self, param, f, loops):
        data = []
        for vi, uv in loops:
            t, ang = param.chain(f, param.pts[vi])
            data.append((t, ang, uv.x, uv.y))
        us = [d[2] for d in data]
        umin, umax = min(us), max(us)
        w = umax - umin
        edge = [d[1] for d in data if d[2] < umin + 0.08 * w]
        self.th0 = math.atan2(sum(math.sin(x) for x in edge), sum(math.cos(x) for x in edge))
        xs, ys = [], []
        for t, ang, u, v in data:
            x = (ang - self.th0) % (2 * math.pi)
            if u > umax - 0.08 * w and x < math.pi:
                x += 2 * math.pi
            elif u < umin + 0.08 * w and x > math.pi:
                x -= 2 * math.pi
            xs.append(x)
            ys.append(u)
        n = len(xs)
        mx, my = sum(xs) / n, sum(ys) / n
        sxx = sum((x - mx) ** 2 for x in xs)
        self.k = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
        self.c = my - self.k * mx
        # v по t: медианы в корзинах по 0.1
        self.t0, self.dt, nb = -0.6, 0.1, 37
        bins = [[] for _ in range(nb)]
        for t, _, _, v in data:
            bins[min(nb - 1, max(0, int((t - self.t0) / self.dt)))].append(v)
        tab = [sorted(b_)[len(b_) // 2] if b_ else None for b_ in bins]
        for i in range(nb):
            if tab[i] is None:
                near = min((j for j in range(nb) if tab[j] is not None), key=lambda j: abs(j - i))
                tab[i] = tab[near]
        self.tab = tab

    def v(self, t):
        x = (t - self.t0) / self.dt - 0.5
        i = int(math.floor(x))
        fr = x - i
        i0 = min(max(i, 0), len(self.tab) - 1)
        i1 = min(max(i + 1, 0), len(self.tab) - 1)
        return self.tab[i0] * (1 - fr) + self.tab[i1] * fr

    def uvs(self, ts, angs):
        xs = [(a - self.th0) % (2 * math.pi) for a in angs]
        if max(xs) - min(xs) > math.pi:       # треугольник на шве развёртки
            xs = [x + 2 * math.pi if x < math.pi else x for x in xs]
        return [(self.c + self.k * x, self.v(t)) for t, x in zip(ts, xs)]


def island_rect(us, vs):
    """Самый большой остров точек UV (по сетке 1/128) → внутренний прямоугольник (10–90 %)."""
    cell = {}
    for u, v in zip(us, vs):
        cell.setdefault((int(u * 128), int(v * 128)), []).append((u, v))
    seen, best = set(), []
    for c0 in cell:
        if c0 in seen:
            continue
        comp, stack = [], [c0]
        seen.add(c0)
        while stack:
            c = stack.pop()
            comp += cell[c]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nb = (c[0] + dx, c[1] + dy)
                    if nb in cell and nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
        if len(comp) > len(best):
            best = comp
    su = sorted(p[0] for p in best)
    sv = sorted(p[1] for p in best)
    q = lambda arr, f: arr[int(f * (len(arr) - 1))]
    return q(su, 0.1), q(sv, 0.1), q(su, 0.9), q(sv, 0.9)


def hand_patch(bme, faces, uvl, weights, side):
    """Прямоугольник вязки ладони: внутренняя часть острова старой ладони (10–90 % по u и v)."""
    us, vs = [], []
    for fi in faces:
        p = bme.polygons[fi]
        if face_part(p.vertices, weights, side) != "hand":
            continue
        for li in p.loop_indices:
            us.append(uvl.data[li].uv.x)
            vs.append(uvl.data[li].uv.y)
    return island_rect(us, vs)


def paint_skin(bme, faces, uvl, weights, img, seed=7):
    """Голые руки: в атласе там, где у старой кисти была вязка (ладонь, основные и средние фаланги),
    рисуется кожа. Её цвет и пятнистость — из открытых кончиков пальцев (те же фото-тексели); кончики с
    ногтями не трогаются. Три тона: основа, тень у суставов (складки между фалангами), свет — пятнами."""
    import numpy as np
    W, H = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    keep = np.zeros((H, W), bool)
    paint = np.zeros((H, W), bool)
    seg_v = {}                                       # (палец, фаланга) → список v

    def raster(tri, mask, grow=1):
        xs = [u * W for u, v in tri]
        ys = [v * H for u, v in tri]
        x0, x1 = max(0, int(min(xs)) - grow), min(W - 1, int(max(xs)) + grow)
        y0, y1 = max(0, int(min(ys)) - grow), min(H - 1, int(max(ys)) + grow)
        (ax, ay), (bx, by), (cx, cy) = zip(xs, ys)
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            return
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                ok = False
                for dx in (0.0, -grow, grow):
                    for dy in (0.0, -grow, grow):
                        X, Y = x + 0.5 + dx, y + 0.5 + dy
                        l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
                        l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
                        if l1 >= 0 and l2 >= 0 and l1 + l2 <= 1:
                            ok = True
                if ok:
                    mask[y, x] = True

    bme.calc_loop_triangles()
    fset = set(faces)
    for lt in bme.loop_triangles:
        if lt.polygon_index not in fset:
            continue
        acc = {}
        for i in lt.vertices:
            for n, w in weights[i].items():
                acc[n] = acc.get(n, 0.0) + w
        top = max(acc, key=acc.get)
        tri = [tuple(uvl.data[l].uv) for l in lt.loops]
        m = re.search(r"_Finger([0-4])(\d?)$", top)
        if m and m.group(2) == "2":
            raster(tri, keep, 0)
        else:
            raster(tri, paint, 1)
            if m:
                seg_v.setdefault((top[:-len(m.group(2))] if m.group(2) else top, m.group(2) or "0"), []).extend(
                    v for _, v in tri)
    paint &= ~keep
    # цвет кожи — как у лица (лицо спроецировано с фото; кончики пальцев на атласе краснее)
    face = np.zeros((H, W), bool)
    for lt in bme.loop_triangles:
        acc = {}
        for i in lt.vertices:
            for n, w in weights[i].items():
                acc[n] = acc.get(n, 0.0) + w
        if acc and max(acc, key=acc.get).endswith("_Head1"):
            raster([tuple(uvl.data[l].uv) for l in lt.loops], face, 0)
    fc = px[face][:, :3]
    fl = fc.mean(axis=1)
    fc = fc[(fc[:, 0] > fc[:, 1]) & (fc[:, 1] > fc[:, 2]) & (fc[:, 0] - fc[:, 2] > 0.04) & (fl > 0.25) & (fl < 0.85)]
    face_rgb = np.median(fc, axis=0)
    skin = px[keep][:, :3]
    lum = skin.mean(axis=1)
    skin = skin[(lum < np.percentile(lum, 85)) & (lum > np.percentile(lum, 10))]   # без ногтей и тёмных краёв
    base = np.median(skin, axis=0)
    gain = np.clip(face_rgb / np.maximum(base, 1e-3), 0.6, 1.6)
    tips = keep & (px[..., :3].mean(axis=2) < np.percentile(lum, 85))   # кончики без ногтей — тоже в тон лица
    px[tips, :3] = np.clip(px[tips, :3] * gain, 0.0, 1.0)
    skin = np.clip(skin * gain, 0.0, 1.0)
    base = np.median(skin, axis=0)
    rng = np.random.default_rng(seed)
    noise = skin[rng.integers(0, len(skin), size=(H, W))]
    k = np.ones(3) / 3.0                              # мягкие пятна: размытие 3×3
    for ax_ in (0, 1):
        noise = np.apply_along_axis(lambda r: np.convolve(r, k, mode="same"), ax_, noise)
    col = base * 0.55 + noise * 0.45
    shade = np.ones((H, W), np.float32)
    for (finger, seg), vs in seg_v.items():          # складки: тень на границе фаланги, у костяшки темнее
        if seg != "1":
            continue
        lo, hi = min(vs), max(vs)
        for vb in (lo, hi):
            y = int(vb * H)
            for dy, f in ((-1, 0.88), (0, 0.78), (1, 0.88)):
                if 0 <= y + dy < H:
                    shade[y + dy] = np.minimum(shade[y + dy], f)
    light = 1.0 + 0.08 * (rng.random((H, W)) > 0.93)  # редкие светлые точки (поры, блики кожи)
    tint = np.array([1.02, 0.99, 0.97], np.float32)   # тень — на пару градусов теплее и насыщеннее
    out = col * (shade[..., None] ** 1.0) * light[..., None]
    out = np.where((shade < 1.0)[..., None], out * tint, out)
    px[paint, :3] = np.clip(out[paint], 0.0, 1.0)
    img.pixels[:] = px.ravel()
    img.update()
    return int(paint.sum()), [round(float(x), 3) for x in base]


def atlas_image(ob):
    """Картинка атласа тела (первая текстура в материалах)."""
    for sl in ob.material_slots:
        if sl.material and sl.material.use_nodes:
            for nd in sl.material.node_tree.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image:
                    return nd.image
    raise RuntimeError("у тела нет текстуры")


def run(save=True):
    sc = bpy.data.scenes["Yurchik3"]
    bpy.context.window_manager.windows[0].scene = sc
    arm = sc.objects["Yurchik3"]
    body = sc.objects["Yurchik3Mesh"]
    if getattr(bpy.context, "object", None) and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode='OBJECT')
    if "HammerGrip" in bpy.data.actions:
        raise RuntimeError("Кисти GMod уже стоят (есть действие HammerGrip)")
    a_inv = arm.matrix_world.inverted()
    K, KPAR, KTRIS = load_smd(KLEINER)
    KM = {n: Matrix.Translation(m.translation * INCH) @ m.to_quaternion().to_matrix().to_4x4() for n, m in K.items()}
    # масштаб — по высоте головы над землёй (оба стоят на z=0)
    scale = arm.data.bones[VB + "Head1"].head_local.z / KM[VB + "Head1"].translation.z

    # ---- 1. старые кости кисти (покой)
    B = arm.data.bones
    old = {n: (B[n].head_local.copy(), B[n].tail_local.copy(), B[n].matrix_local.copy())
           for s in "LR" for n in hand_set(s)}
    old_head = lambda n: B[n].head_local.copy()
    old_frames = {}
    T = {}
    for s in "LR":
        ny = palm_normal(old_head, s)
        nk = palm_normal(lambda n: KM[n].translation, s)
        h = VB + s + "_Hand"
        fy = frame(old_head(VB + s + "_Finger2") - old_head(h), ny)
        fk = frame(KM[VB + s + "_Finger2"].translation - KM[h].translation, nk)
        T[s] = (Matrix.Translation(old_head(h)) @ (fy @ fk.inverted()).to_4x4() @ Matrix.Scale(scale, 4)
                @ Matrix.Translation(-KM[h].translation))
        for n in hand_set(s):
            hd, tl, _ = old[n]
            old_frames[n] = frame(tl - hd, ny)

    # ---- 2. кисти GMod: сетка (в осях арматуры)
    def our_bone(n):
        while n and n not in B:
            n = KPAR.get(n)
        return n

    hands = {}
    for s in "LR":
        pat = re.compile(r"_%s_(Hand|Finger)" % s)
        verts, index, faces, groups = [], {}, [], []
        for mat, vs in KTRIS:
            if mat != "players_sheet":
                continue
            hw = [sum(w for b, w in ws.items() if pat.search(b)) for _, ws in vs]
            if max(hw) < 0.05 or min(hw) < 0.0 or sum(hw) / 3 < 0.25:
                continue
            f = []
            for p, ws in vs:
                key = (round(p.x, 4), round(p.y, 4), round(p.z, 4))
                if key not in index:
                    index[key] = len(verts)
                    verts.append(T[s] @ (p * INCH))
                    acc = {}
                    for b, w in ws.items():
                        ob = our_bone(b)
                        acc[ob] = acc.get(ob, 0.0) + w
                    groups.append(acc)
                f.append(index[key])
            if len(set(f)) == 3:
                faces.append(f)
        me = bpy.data.meshes.new("GmHand" + s)
        me.from_pydata([v[:] for v in verts], [], faces)
        me.update()
        ob = bpy.data.objects.new("GmHand" + s, me)
        sc.collection.objects.link(ob)
        ob.matrix_world = arm.matrix_world.copy()
        vg = {}
        for k, acc in enumerate(groups):
            tot = sum(acc.values())
            for b, w in acc.items():
                if b not in vg:
                    vg[b] = ob.vertex_groups.new(name=b)
                vg[b].add([k], w / tot, 'REPLACE')
        mod = ob.modifiers.new("Armature", 'ARMATURE')
        mod.object = arm
        hands[s] = ob

    # ---- 3. кости пальцев — на кости GMod
    bpy.context.view_layer.objects.active = arm
    for o in sc.objects:
        o.select_set(o == arm)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for s in "LR":
        for f in "01234":
            chain = [VB + s + "_Finger" + f + k for k in SEGS]
            heads = [T[s] @ KM[n].translation for n in chain]
            for i, n in enumerate(chain):
                e = eb[n]
                e.use_connect = False
                e.head = heads[i]
                if i < 2:
                    e.tail = heads[i + 1]
                else:
                    e.tail = heads[i] + (heads[i] - heads[i - 1]) * 0.75
                z = (T[s].to_3x3().normalized() @ KM[n].to_3x3().col[2]).normalized()
                e.align_roll(z)
            for i in (1, 2):
                eb[chain[i]].use_connect = True
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()

    # ---- 4. новые пальцы — в позу старых (хват): мировой поворот = F_old · F_new⁻¹ · rest_new
    rest_new = {n: B[n].matrix_local.copy() for s in "LR" for n in hand_set(s)}
    new_frames = {}
    for s in "LR":
        nn = palm_normal(lambda n: B[n].head_local, s)
        for n in hand_set(s):
            new_frames[n] = frame(B[n].tail_local - B[n].head_local, nn)
    grip = {}
    for s in "LR":
        world = {}
        for n in hand_set(s):
            b = B[n]
            rot = (old_frames[n] @ new_frames[n].inverted() @ rest_new[n].to_3x3()).to_4x4()
            if n.endswith("_Hand"):
                world[n] = Matrix.Translation(rest_new[n].translation) @ rot
                basis = rest_new[n].inverted() @ world[n]
            else:
                p = b.parent.name
                rel = rest_new[p].inverted() @ rest_new[n]
                world[n] = Matrix.Translation((world[p] @ rel).translation) @ rot
                basis = rel.inverted() @ world[p].inverted() @ world[n]
            grip[n] = basis
    for pb in arm.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    for n, basis in grip.items():
        loc, q, _ = basis.decompose()
        arm.pose.bones[n].rotation_quaternion = q
        arm.pose.bones[n].location = loc
    bpy.context.view_layer.update()

    # ---- 5. UV — в те же места атласа, где лежала старая кисть: у каждого пальца там своя полоска
    # (развёртка вокруг пальца: сверху вязка, снизу кожа и ноготь), у ладони — вязаная заплатка.
    # Новый палец разворачивается так же: вдоль пальца — по фалангам (фаланга к фаланге), по кругу — угол
    # от нормали ладони. Ладонь и запястье — плоской проекцией на заплатку.
    bme = body.data
    uvl = bme.uv_layers.active
    gi = {g.index: g.name for g in body.vertex_groups}
    old_w = [{gi[g.group]: g.weight for g in v.groups} for v in bme.vertices]
    old_faces = {"L": [], "R": []}
    for p in bme.polygons:
        for s in "LR":
            if all(sum(w for n, w in old_w[i].items() if HAND_RE.search(n) and n[len(VB)] == s) > 0.5
                   for i in p.vertices):
                old_faces[s].append(p.index)
    to_arm = a_inv @ body.matrix_world
    old_geo = {"head": lambda n: old[n][0], "tail": lambda n: old[n][1]}
    new_geo = {"head": lambda n: B[n].head_local.copy(), "tail": lambda n: B[n].tail_local.copy()}
    report = {}
    for s in "LR":
        hm = hands[s].data
        gname = {g.index: g.name for g in hands[s].vertex_groups}
        new_w = [{gname[g.group]: g.weight for g in v.groups} for v in hm.vertices]
        old_pts = [to_arm @ v.co for v in bme.vertices]
        new_pts = [v.co.copy() for v in hm.vertices]
        oparam = Param(old_geo, s, old_pts)
        nparam = Param(new_geo, s, new_pts)
        # старые: развёртка по частям
        fits, patch = {}, None
        parts = {}
        for f in "01234":
            tipb = VB + s + "_Finger" + f + "2"
            for prm, ws, pts in ((oparam, old_w, old_pts), (nparam, new_w, new_pts)):
                prm.set_tip(f, [pts[i] for i, w in enumerate(ws) if w and max(w, key=w.get) == tipb])
        for fi in old_faces[s]:
            p = bme.polygons[fi]
            part = face_part(p.vertices, old_w, s)
            for li, vi in zip(p.loop_indices, p.vertices):
                parts.setdefault(part, []).append((vi, uvl.data[li].uv.copy()))
        for part, loops in parts.items():
            if part == "hand":
                patch = hand_patch(bme, old_faces[s], uvl, old_w, s)
            else:
                fits[part] = FingerFit(oparam, part, loops)
        uv = hm.uv_layers.new(name=uvl.name)
        mat = bme.polygons[old_faces[s][0]].material_index
        n_patch = 0
        for p in hm.polygons:
            p.use_smooth = True
            p.material_index = mat
            part = face_part(p.vertices, new_w, s)
            if part == "hand" or part not in fits:
                n_patch += 1
                for li, vi in zip(p.loop_indices, p.vertices):
                    uv.data[li].uv = nparam.planar(new_pts[vi], patch)
                continue
            tq = [nparam.chain(part, new_pts[vi]) for vi in p.vertices]
            for li, c in zip(p.loop_indices, fits[part].uvs([t for t, _ in tq], [a_ for _, a_ in tq])):
                uv.data[li].uv = c
        report[s] = {"tris": len(hm.polygons), "palm_tris": n_patch, "fingers": sorted(fits)}

    # ---- 5б. голая кожа на кистях (атлас)
    img = atlas_image(body)
    painted, base = paint_skin(bme, old_faces["L"] + old_faces["R"], uvl, old_w, img)
    report["skin_px"], report["skin_rgb"] = painted, base
    if save:
        img.save()

    # ---- 6. действие HammerGrip (поза правой кисти вокруг рукояти), покой — обратно
    act = bpy.data.actions.new("HammerGrip")
    act.use_fake_user = True
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    for n in hand_set("R"):
        pb = arm.pose.bones[n]
        for fr in (0, 1):
            pb.keyframe_insert("rotation_quaternion", frame=fr, group=n)
            pb.keyframe_insert("location", frame=fr, group=n)
    ad.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)

    # ---- 7. старые кисти — из сетки, новые — в сетку
    bm = bmesh.new()
    bm.from_mesh(bme)
    bm.faces.ensure_lookup_table()
    kill = [bm.faces[i] for s in "LR" for i in old_faces[s]]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(bme)
    bm.free()
    for s in "LR":
        hands[s].matrix_world = body.matrix_world.copy()
        hands[s].data.transform(body.matrix_world.inverted() @ arm.matrix_world)
        for m in list(hands[s].modifiers):
            hands[s].modifiers.remove(m)
        for sl in body.material_slots:
            hands[s].data.materials.append(sl.material)
    for o in sc.objects:
        o.select_set(o in (body, hands["L"], hands["R"]))
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.data.update()
    report["body_tris"] = sum(len(p.vertices) - 2 for p in body.data.polygons)
    report["scale"] = round(scale, 4)
    if save:
        bpy.ops.wm.save_mainfile()
    return report


if globals().get("YUR_RUN", True):
    result = run(globals().get("YUR_SAVE", False))

