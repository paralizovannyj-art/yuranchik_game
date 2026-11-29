# -*- coding: utf-8 -*-
# Руки Юрчика — как у модели игрока Garry's Mod: длины плеча и предплечья и кости-помощники локтя и запястья.
#
# Откуда: модель игрока GMod Kleiner (gm_playermodel_examples.7z → kleiner/Kleiner_reference.smd), как и кисти
#   (gmod_hands_yurchik.py — запускать ПОСЛЕ этого скрипта).
# Что делает:
#   1. Длины плеча (UpperArm) и предплечья (Forearm) — как у Kleiner, уменьшенные по росту (как кисти).
#      Плечевой сустав и направление костей не меняются; сдвигаются локоть и запястье, кисть едет целиком.
#      Сетка рукавов растягивается вместе с костями (каждая вершина — по своим весам, как при скиннинге).
#   2. Кости-помощники, как в GMod (ValveBiped.vrd / kleiner.vrd, $proceduralbones):
#        Elbow — в локте, дочь UpperArm: берёт половину сгиба локтя (display 100, триггер −90 → −45);
#        Ulna  — середина предплечья, дочь Forearm: половина поворота кисти вокруг предплечья;
#        Wrist — запястье, дочь Forearm: весь поворот кисти вокруг предплечья.
#      Их двигает игра (scripts/player/yurchik_helpers.gd), в клипах их нет.
#   3. Веса рук: доли UpperArm / Elbow / Forearm / Ulna / Wrist вдоль руки — как у Kleiner (средние по его
#      вершинам), общий вес руки у вершины остаётся прежним.
#
# Запуск в живом Blender (Blender MCP), открыт tools/blender/yurchik_v3.blend (кисти ещё старые):
#   ns = {"YUR_ROOT": r"<проект>", "YUR_KLEINER": r"<путь к Kleiner_reference.smd>"}
#   exec(open(r"<проект>\tools\blender\gmod_arms_yurchik.py", encoding="utf-8").read(), ns)
import bpy, os
from mathutils import Matrix, Vector

ROOT = globals().get("YUR_ROOT", r"C:\Users\mrs\Documents\yuranchik_game")
KLEINER = globals().get("YUR_KLEINER")
INCH = 0.0254
VB = "ValveBiped.Bip01_"
ARM = ("UpperArm", "Elbow", "Forearm", "Ulna", "Wrist")
HELPERS = (("Elbow", "UpperArm", 1.0), ("Ulna", "Forearm", 0.5), ("Wrist", "Forearm", 1.0))   # (имя, родитель, доля)


def load_hands_module():
    ns = {"YUR_ROOT": ROOT, "YUR_RUN": False}
    path = os.path.join(ROOT, "tools", "blender", "gmod_hands_yurchik.py")
    exec(compile(open(path, encoding="utf-8").read(), path, "exec"), ns)
    return ns


def axis_scale(origin, axis, s):
    """Растяжение вдоль оси через точку origin."""
    a = axis.normalized()
    m = Matrix.Identity(3) + (s - 1.0) * Matrix(((a.x * a.x, a.x * a.y, a.x * a.z),
                                                 (a.y * a.x, a.y * a.y, a.y * a.z),
                                                 (a.z * a.x, a.z * a.y, a.z * a.z)))
    return Matrix.Translation(origin) @ m.to_4x4() @ Matrix.Translation(-origin)


def kleiner_profile(K, tris, side):
    """Доли весов UpperArm/Elbow/Forearm/Ulna/Wrist вдоль руки Kleiner: s от −1 (плечо) через 0 (локоть) до 1 (запястье)."""
    p = lambda n: K[VB + side + "_" + n].translation * INCH
    sh, el, wr = p("UpperArm"), p("Forearm"), p("Hand")
    nb = 40
    acc = [[0.0] * len(ARM) for _ in range(nb)]
    seen = set()
    for _, vs in tris:
        for pos, w in vs:
            key = (round(pos.x, 3), round(pos.y, 3), round(pos.z, 3))
            if key in seen:
                continue
            seen.add(key)
            ws = [w.get(VB + side + "_" + b, 0.0) for b in ARM]
            tot = sum(ws)
            if tot < 0.5:
                continue
            s = arm_s(pos * INCH, sh, el, wr)
            i = min(nb - 1, max(0, int((s + 1.0) / 2.0 * nb)))
            for k in range(len(ARM)):
                acc[i][k] += ws[k] / tot
    prof = []
    for row in acc:
        t = sum(row)
        prof.append([x / t for x in row] if t > 0 else None)
    for i in range(nb):                                   # пустые корзины — от ближайшей
        if prof[i] is None:
            j = min((j for j in range(nb) if prof[j] is not None), key=lambda j: abs(j - i))
            prof[i] = prof[j]
    return prof


def arm_s(q, sh, el, wr):
    """Положение точки вдоль руки: −1..0 по плечу, 0..1 по предплечью (по ближайшему отрезку)."""
    best = None
    for a, b, lo in ((sh, el, -1.0), (el, wr, 0.0)):
        d = b - a
        x = min(max((q - a).dot(d) / d.length_squared, 0.0), 1.0)
        dist = (q - (a + d * x)).length
        if best is None or dist < best[0]:
            best = (dist, lo + x)
    return best[1]


def run(save=True):
    H = load_hands_module()
    K, KPAR, KTRIS = H["load_smd"](KLEINER)
    sc = bpy.data.scenes["Yurchik3"]
    bpy.context.window_manager.windows[0].scene = sc
    arm = sc.objects["Yurchik3"]
    body = sc.objects["Yurchik3Mesh"]
    if getattr(bpy.context, "object", None) and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode='OBJECT')
    B = arm.data.bones
    if VB + "R_Wrist" in B:
        raise RuntimeError("Руки GMod уже стоят (есть кость Wrist)")
    scale = B[VB + "Head1"].head_local.z / (K[VB + "Head1"].translation.z * INCH)
    to_arm = arm.matrix_world.inverted() @ body.matrix_world
    report = {"scale": round(scale, 4)}

    # ---- 1. новые суставы и матрицы растяжения по костям
    mats = {}
    edits = {}
    for s in "LR":
        p = lambda n: B[VB + s + "_" + n].head_local.copy()
        kp = lambda n: K[VB + s + "_" + n].translation * INCH
        sh, el, wr = p("UpperArm"), p("Forearm"), p("Hand")
        lu = (kp("Forearm") - kp("UpperArm")).length * scale
        lf = (kp("Hand") - kp("Forearm")).length * scale
        du, df = (el - sh).normalized(), (wr - el).normalized()
        el2 = sh + du * lu
        wr2 = el2 + df * lf
        mats[VB + s + "_UpperArm"] = axis_scale(sh, du, lu / (el - sh).length)
        mats[VB + s + "_Forearm"] = Matrix.Translation(el2 - el) @ axis_scale(el, df, lf / (wr - el).length)
        shift = Matrix.Translation(wr2 - wr)
        for b in B:
            if b.name == VB + s + "_Hand" or (b.parent and b.parent.name.startswith(VB + s + "_Hand")) \
                    or b.name.startswith(VB + s + "_Finger"):
                mats[b.name] = shift
        edits[s] = (sh, el, wr, el2, wr2)
        report[s] = {"upper_cm": [round((el - sh).length * 100, 1), round(lu * 100, 1)],
                     "fore_cm": [round((wr - el).length * 100, 1), round(lf * 100, 1)]}

    # ---- 2. сетка: каждая вершина — по своим весам (линейный скиннинг «старый покой → новый»)
    gi = {g.index: g.name for g in body.vertex_groups}
    inv = to_arm.inverted()
    for v in body.data.vertices:
        ws = [(gi[g.group], g.weight) for g in v.groups if g.weight > 0]
        tot = sum(w for _, w in ws)
        if tot <= 0:
            continue
        q = to_arm @ v.co
        acc = Vector()
        for n, w in ws:
            acc += (mats.get(n, Matrix.Identity(4)) @ q) * (w / tot)
        v.co = inv @ acc
    body.data.update()

    # ---- 3. кости: локоть, запястье, кисть с пальцами; помощники
    for o in sc.objects:
        o.select_set(o == arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for s in "LR":
        sh, el, wr, el2, wr2 = edits[s]
        u, f = eb[VB + s + "_UpperArm"], eb[VB + s + "_Forearm"]
        roll_u, roll_f = u.roll, f.roll
        u.tail = el2
        f.head, f.tail = el2, wr2
        u.roll, f.roll = roll_u, roll_f
        d = wr2 - wr
        for e in eb:
            if e.name.startswith(VB + s + "_Hand") or e.name.startswith(VB + s + "_Finger") \
                    or (e.parent and e.parent.name == VB + s + "_Hand" and not e.name.startswith(VB + s + "_Finger")):
                e.head += d
                e.tail += d
        for name, parent, frac in HELPERS:
            par = eb[VB + s + "_" + parent]
            h = eb.new(VB + s + "_" + name)
            h.parent = par
            h.use_deform = True
            pos = par.head.lerp(par.tail, frac)
            axis = (par.tail - par.head).normalized()
            h.head = pos
            h.tail = pos + axis * 0.03
            h.roll = par.roll
            h.align_roll(par.z_axis)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()

    # ---- 4. веса рук — по долям Kleiner
    for s in "LR":
        prof = kleiner_profile(K, KTRIS, s)
        groups = {b: body.vertex_groups.get(VB + s + "_" + b) or body.vertex_groups.new(name=VB + s + "_" + b) for b in ARM}
        p = lambda n: B[VB + s + "_" + n].head_local
        sh, el, wr = p("UpperArm"), p("Forearm"), p("Hand")
        nb = len(prof)
        moved = 0
        for v in body.data.vertices:
            cur = {b: 0.0 for b in ARM}
            for g in v.groups:
                n = gi.get(g.group) or body.vertex_groups[g.group].name
                for b in ARM:
                    if n == VB + s + "_" + b:
                        cur[b] = g.weight
            tot = cur["UpperArm"] + cur["Forearm"]
            if tot < 1e-4:
                continue
            q = to_arm @ v.co
            x = arm_s(q, sh, el, wr)
            i = min(nb - 1, max(0, int((x + 1.0) / 2.0 * nb)))
            for k, b in enumerate(ARM):
                w = tot * prof[i][k]
                if w > 1e-4:
                    groups[b].add([v.index], w, 'REPLACE')
                elif cur[b] > 0:
                    groups[b].remove([v.index])
            moved += 1
        report[s]["verts"] = moved
    report["bones"] = len(arm.data.bones)
    if save:
        bpy.ops.wm.save_mainfile()
    return report


if globals().get("YUR_RUN", True):
    result = run(globals().get("YUR_SAVE", False))
