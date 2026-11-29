# -*- coding: utf-8 -*-
# Скелет Юрчика — 1 в 1 как у модели игрока Garry's Mod (Kleiner, gm_playermodel_examples.7z).
#
# Как устроено в GMod: у всех моделей игрока и у всех анимаций одни и те же длины костей ValveBiped
# ($lockbonelengths в player_male_anims_m_anm.qc), а поворот кости в кадре — это поворот кости в осях Source.
# Поэтому 1 в 1 получается, если:
#   1. каждая кость Юрчика стоит относительно родителя ровно на том же смещении, что у Kleiner (×рост);
#   2. оси каждой кости — оси кости Source (как у Kleiner), тогда кадр анимации — это просто мировой
#      поворот кости из SMD, без поправок (retarget_gmod_yurchik.py);
#   3. кости-помощники — все 28 из kleiner.vrd, на своих местах; их двигает игра по правилам VRD
#      (scripts/player/yurchik_helpers.gd, данные — assets/animations/gmod/helpers.json);
#   4. на вершину не больше 3 костей — как в Source (MAXSTUDIOBONEWEIGHTS = 3).
# Где стоят суставы внутри сетки:
#   * туловище (таз, позвонки, шея, голова, ключицы) — жёстко, как у Kleiner: тазобедренные суставы на месте
#     старых, корпус только чуть наклонён (подбор по плечам и голове). Сетка туловища не меняется: у Source
#     сустав спины у поясницы, а не посередине тела, — так кости и стоят внутри.
#   * руки и ноги смотрят туда же, куда смотрели (оси Kleiner поворачиваются на минимальный угол), длины — как
#     у Kleiner. Сетка руки едет за плечом (плечи у GMod ниже, ~4 см) и растягивается вдоль костей; ноги так же.
# Веса помощников: у каждой вершины ищется ближайшая вершина Kleiner в осях той же кости, и её доли
# помощников переносятся на Юрчика.
#
# Запуск в живом Blender (Blender MCP), открыт tools/blender/yurchik_v3.blend (после gmod_arms_yurchik.py и
# gmod_hands_yurchik.py):
#   ns = {"YUR_ROOT": r"<проект>", "YUR_KLEINER": r"<папка kleiner>", "YUR_SAVE": True}
#   exec(open(r"<проект>\tools\blender\gmod_skeleton_1to1.py", encoding="utf-8").read(), ns)
import bpy, os, json, math, re
from mathutils import Matrix, Vector, Quaternion, Euler, kdtree

ROOT = globals().get("YUR_ROOT", r"C:\Users\mrs\Documents\yuranchik_game")
KDIR = globals().get("YUR_KLEINER")
INCH = 0.0254
VB = "ValveBiped.Bip01_"
MAIN_CHILD = {"Spine": "Spine1", "Spine1": "Spine2", "Spine2": "Spine4", "Spine4": "Neck1", "Neck1": "Head1",
              "L_Clavicle": "L_UpperArm", "L_UpperArm": "L_Forearm", "L_Forearm": "L_Hand",
              "R_Clavicle": "R_UpperArm", "R_UpperArm": "R_Forearm", "R_Forearm": "R_Hand",
              "L_Thigh": "L_Calf", "L_Calf": "L_Foot", "L_Foot": "L_Toe0",
              "R_Thigh": "R_Calf", "R_Calf": "R_Foot", "R_Foot": "R_Toe0"}
MAX_WEIGHTS = 3
TORSO = ("Pelvis", "Spine", "Spine1", "Spine2", "Spine4", "Neck1", "Head1", "L_Clavicle", "R_Clavicle")
FIT = ("R_UpperArm", "L_UpperArm", "Head1")       # по ним подбирается наклон корпуса


def load_hands_module():
    ns = {"YUR_ROOT": ROOT, "YUR_RUN": False}
    path = os.path.join(ROOT, "tools", "blender", "gmod_hands_yurchik.py")
    exec(compile(open(path, encoding="utf-8").read(), path, "exec"), ns)
    return ns


def parse_vrd(path):
    """kleiner.vrd → [{helper, parent, cparent, control, basepos, triggers: [(tol°, ctrl°, help°, pos)]}]."""
    out = []
    for line in open(path, encoding="latin-1"):
        t = line.split()
        if not t:
            continue
        if t[0] == "<helper>":
            out.append({"helper": t[1], "parent": t[2], "cparent": t[3], "control": t[4], "triggers": []})
        elif t[0] == "<basepos>":
            out[-1]["basepos"] = [float(x) for x in t[1:4]]
        elif t[0] == "<trigger>":
            v = [float(x) for x in t[1:11]]
            out[-1]["triggers"].append((v[0], v[1:4], v[4:7], v[7:10]))
    return out


def vb(n):
    return "ValveBiped." + n if not n.startswith("ValveBiped.") else n


def run(save=True):
    H = load_hands_module()
    K, _, KTRIS = H["load_smd"](os.path.join(KDIR, "Kleiner_reference.smd"))
    REF = H["load_smd"](os.path.join(ROOT, "tools", "blender", "gmod-animations", "GMod", "reference.smd"))[0]
    vrd = parse_vrd(os.path.join(KDIR, "kleiner.vrd"))
    helpers = {vb(h["helper"]): h for h in vrd}
    sc = bpy.data.scenes["Yurchik3"]
    bpy.context.window_manager.windows[0].scene = sc
    arm = sc.objects["Yurchik3"]
    body = sc.objects["Yurchik3Mesh"]
    if getattr(bpy.context, "object", None) and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode='OBJECT')
    if VB + "R_Bicep" in arm.data.bones:
        raise RuntimeError("Скелет уже 1 в 1 (есть кость Bicep)")
    B = arm.data.bones
    s = B[VB + "Head1"].head_local.z / (K[VB + "Head1"].translation.z * INCH)
    S = s * INCH
    to_arm = arm.matrix_world.inverted() @ body.matrix_world

    # ---- 0. старые помощники (Elbow, Ulna, Wrist из gmod_arms_yurchik.py) — веса отдаём родителю
    old_help = [b.name for b in B if b.name in helpers]
    gi = {g.name: g for g in body.vertex_groups}
    for n in old_help:
        g, p = gi.get(n), gi.get(B[n].parent.name)
        if g is None:
            continue
        for v in body.data.vertices:
            for e in v.groups:
                if e.group == g.index and e.weight > 0:
                    p.add([v.index], e.weight, 'ADD')
        body.vertex_groups.remove(g)

    # ---- 1. старый покой: начала костей
    H_old = {b.name: b.head_local.copy() for b in B}
    main = [b.name for b in B if b.name not in helpers]
    order = []

    def walk(b):
        if b.name in helpers:
            return
        order.append(b.name)
        for c in b.children:
            walk(c)
    for b in B:
        if b.parent is None:
            walk(b)

    def kmat(n):                       # покой кости у Kleiner (или в reference.smd, если у Kleiner её нет)
        return K[n] if n in K else REF[n]

    def krel(n, p):                    # смещение и поворот кости относительно родителя — у Kleiner
        if n in K and p in K:
            return K[p].inverted() @ K[n]
        return REF[p].inverted() @ REF[n]

    def kdir(n):
        short = n[len(VB):]
        if short.endswith("Hand"):
            return None
        c = MAIN_CHILD.get(short)
        return (kmat(VB + c).translation - kmat(n).translation) if c else None

    # оси кисти — направление на средний палец + нормаль ладони (как в gmod_hands_yurchik.py)
    def hand_frame(head, side):
        nrm = H["palm_normal"](head, side)
        return H["frame"](head(VB + side + "_Finger2") - head(VB + side + "_Hand"), nrm)

    # наклон корпуса (вокруг оси X) — так, чтобы плечи и голова Kleiner легли ближе всего к нашим
    S_pel = K[VB + "Pelvis"]
    mid = (H_old[VB + "L_Thigh"] + H_old[VB + "R_Thigh"]) / 2
    best = None
    for tenth in range(-300, 301, 5):
        q = Quaternion((1, 0, 0), math.radians(tenth / 10))
        e = sum((mid + q @ ((K[VB + n].translation - S_pel.translation) * S) - H_old[VB + n]).length_squared for n in FIT)
        if best is None or e < best[0]:
            best = (e, q, tenth / 10)
    Dt = best[1]
    pel_pos = mid + Dt @ ((S_pel.translation - (K[VB + "L_Thigh"].translation + K[VB + "R_Thigh"].translation) / 2) * S)

    N, D = {}, {}
    for n in order:
        b = B[n]
        short = n[len(VB):]
        Kr = kmat(n).to_quaternion()
        if b.parent is None:
            D[n] = Dt
            N[n] = Matrix.Translation(pel_pos) @ (Dt @ Kr).to_matrix().to_4x4()
            continue
        p = b.parent.name
        rel = krel(n, p)
        Rp = N[p].to_quaternion()
        pos = N[p].translation + Rp @ (rel.translation * S)
        if short in TORSO:
            Dq = Dt
        elif short.endswith("_Hand"):
            side = short[0]
            f_our = hand_frame(lambda x: H_old[x], side)
            f_k = hand_frame(lambda x: kmat(x).translation, side)
            Dq = (f_our @ f_k.inverted()).to_quaternion()
        elif kdir(n) is not None and short in MAIN_CHILD and VB + MAIN_CHILD[short] in H_old:
            od = H_old[VB + MAIN_CHILD[short]] - H_old[n]
            kd_w = D[p] @ kdir(n)
            Dq = kd_w.rotation_difference(od) @ D[p]
        else:
            Dq = D[p]
        D[n] = Dq
        N[n] = Matrix.Translation(pos) @ (Dq @ Kr).to_matrix().to_4x4()

    # ---- 2. сетка: каждая вершина по своим весам — перенос + растяжение вдоль кости
    M = {}
    for n in order:
        short = n[len(VB):]
        if short in TORSO and not short.endswith("Clavicle"):
            M[n] = Matrix.Identity(4)                     # туловище не трогаем — суставы встают внутри
            continue
        if short.endswith("Clavicle"):                    # ключица — вместе с плечом (плечи у GMod ниже)
            up = VB + short[0] + "_UpperArm"
            M[n] = Matrix.Translation(N[up].translation - H_old[up])
            continue
        c = MAIN_CHILD.get(short)
        m = Matrix.Translation(N[n].translation)
        if c and VB + c in H_old:
            od = H_old[VB + c] - H_old[n]
            nl = (N[VB + c].translation - N[n].translation).length
            if od.length > 1e-5:
                a = od.normalized()
                sc_ = nl / od.length
                m = m @ (Matrix.Identity(3) + (sc_ - 1.0) * Matrix(((a.x * a.x, a.x * a.y, a.x * a.z),
                                                                      (a.y * a.x, a.y * a.y, a.y * a.z),
                                                                      (a.z * a.x, a.z * a.y, a.z * a.z)))).to_4x4()
        M[n] = m @ Matrix.Translation(-H_old[n])
    gname = {g.index: g.name for g in body.vertex_groups}
    inv = to_arm.inverted()
    for v in body.data.vertices:
        ws = [(gname[g.group], g.weight) for g in v.groups if g.weight > 0 and gname[g.group] in M]
        tot = sum(w for _, w in ws)
        if tot <= 0:
            continue
        q = to_arm @ v.co
        acc = Vector()
        for n, w in ws:
            acc += (M[n] @ q) * (w / tot)
        v.co = inv @ acc
    body.data.update()

    # ---- 3. кости: новые начала и оси Source, помощники Kleiner
    for o in sc.objects:
        o.select_set(o == arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones
    for n in old_help:
        eb.remove(eb[n])
    for e in eb:
        e.use_connect = False
    lens = {}
    for n in order:
        short = n[len(VB):]
        c = MAIN_CHILD.get(short)
        lens[n] = max((N[VB + c].translation - N[n].translation).length, 0.02) if c and VB + c in N else 0.03
    for n in order:
        e = eb[n]
        e.length = lens[n]
        e.matrix = N[n]
    hmade = []
    origins = {}
    for hn, h in helpers.items():
        p = vb(h["parent"])
        if p not in N:
            continue
        origins[hn] = krel(hn, p).translation * S          # место помощника у Kleiner (от него — смещения VRD)
        c = vb(h["control"])
        cl = (N[B[c].parent.name].inverted() @ N[c]).to_quaternion()
        q, pos = eval_rule(h, cl, origins[hn], S)          # в нашей позе покоя — как посчитает игра
        m = N[p] @ Matrix.Translation(pos) @ q.to_matrix().to_4x4()
        N[hn] = m
        e = eb.new(hn)
        e.parent = eb[p]
        e.use_deform = True
        e.length = 0.03
        e.matrix = m
        hmade.append(hn)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()

    # ---- 4. веса помощников — доли Kleiner у ближайшей вершины в осях той же кости
    hset = set(helpers)
    kv = {}
    seen = set()
    for _, vs in KTRIS:
        for pos, w in vs:
            key = (round(pos.x, 3), round(pos.y, 3), round(pos.z, 3))
            if key in seen:
                continue
            seen.add(key)
            tot = sum(w.values())
            w = {k: x / tot for k, x in w.items()}
            mb = {}
            for k, x in w.items():
                mk = vb(helpers[k]["parent"]) if k in hset else k
                mb[mk] = mb.get(mk, 0.0) + x
            dom = max(mb, key=mb.get)
            if dom not in N:
                continue
            loc = (K[dom].inverted() @ pos) * S
            kv.setdefault(dom, []).append((loc, {k: x for k, x in w.items() if k in hset and k in N}))
    trees = {}
    for dom, lst in kv.items():
        t = kdtree.KDTree(len(lst))
        for i, (loc, _) in enumerate(lst):
            t.insert(loc, i)
        t.balance()
        trees[dom] = t
    groups = {g.name: g for g in body.vertex_groups}
    for hn in hmade:
        if hn not in groups:
            groups[hn] = body.vertex_groups.new(name=hn)
    gname = {g.index: g.name for g in body.vertex_groups}
    stats = {"verts_with_helpers": 0, "pruned": 0}
    for v in body.data.vertices:
        w = {gname[g.group]: g.weight for g in v.groups if g.weight > 1e-5}
        tot = sum(w.values())
        if tot <= 0:
            continue
        w = {k: x / tot for k, x in w.items()}
        dom = max(w, key=w.get)
        if dom in trees:
            q = to_arm @ v.co
            loc = N[dom].inverted() @ q
            _, idx, dist = trees[dom].find(loc)
            fh = kv[dom][idx][1]
            fs = sum(fh.values())
            if fs > 0:
                w = {k: x * (1.0 - fs) for k, x in w.items()}
                for k, x in fh.items():
                    w[k] = w.get(k, 0.0) + x
                stats["verts_with_helpers"] += 1
        top = sorted(w.items(), key=lambda kv_: -kv_[1])
        if len(top) > MAX_WEIGHTS:
            stats["pruned"] += 1
        top = [t for t in top[:MAX_WEIGHTS] if t[1] > 1e-4]
        t2 = sum(x for _, x in top)
        for g in list(v.groups):
            g.weight = 0.0
        for k, x in top:
            groups[k].add([v.index], x / t2, 'REPLACE')
    for g in body.vertex_groups:                       # нулевые записи убрать
        zero = [v.index for v in body.data.vertices for e in v.groups if e.group == g.index and e.weight <= 0]
        if zero:
            g.remove(zero)

    # ---- 5. правила помощников для игры
    write_rules(vrd, s, origins)
    if save:
        bpy.ops.wm.save_mainfile()
    moved = {n[len(VB):]: round((N[n].translation - H_old[n]).length * 100, 1) for n in order
             if not n.startswith(VB + "L_Finger") and not n.startswith(VB + "R_Finger")}
    return {"scale": round(s, 4), "torso_tilt_deg": best[2], "bones": len(arm.data.bones), "helpers": len(hmade), "moved_cm": moved, **stats}


def trig_q(a):
    return Euler([math.radians(x) for x in a], 'XYZ').to_quaternion()


def eval_rule(h, src, origin, S):
    """DoQuatInterpBone из Source: поворот control → поворот и смещение помощника (в осях родителя)."""
    ws = []
    for tol, ctrl, ang, pos in h["triggers"]:
        d = min(1.0, abs(trig_q(ctrl).dot(src)))
        ws.append(max(0.0, 1.0 - 2.0 * math.acos(d) / math.radians(tol)))
    tot = sum(ws)
    if tot <= 0.001:
        t = h["triggers"][0]
        return trig_q(t[2]), origin + Vector(t[3]) * S
    q = Quaternion((0, 0, 0, 0))
    p = Vector()
    for w, (tol, ctrl, ang, pos) in zip(ws, h["triggers"]):
        if w <= 0:
            continue
        k = w / tot
        tq = trig_q(ang)
        if q.dot(tq) < 0:
            q = -q
        q = Quaternion((q.w + k * tq.w, q.x + k * tq.x, q.y + k * tq.y, q.z + k * tq.z))
        p += (origin + Vector(pos) * S) * k
    return q.normalized(), p


def write_rules(vrd, s, origins):
    """assets/animations/gmod/helpers.json — правила помощников для yurchik_helpers.gd.
    Повороты — кватернионы [x, y, z, w] (RadianEuler Source = Euler XYZ Blender); у некорневых костей локальные
    оси в Godot те же, что в Blender и Source (glTF-экспорт поворачивает только корень)."""
    S = s * INCH
    q = lambda a: list(trig_q(a))
    xyzw = lambda w: [round(w[1], 6), round(w[2], 6), round(w[3], 6), round(w[0], 6)]
    rules = []
    for h in vrd:
        hn = vb(h["helper"])
        if hn not in origins:
            continue
        base = list(origins[hn])
        rules.append({"helper": hn, "parent": vb(h["parent"]), "control": vb(h["control"]),
                      "cparent": vb(h["cparent"]),
                      "triggers": [{"inv_tol": round(1.0 / math.radians(t[0]), 6), "ctrl": xyzw(q(t[1])),
                                    "rot": xyzw(q(t[2])),
                                    "pos": [round(base[i] + t[3][i] * S, 6) for i in range(3)]}
                                   for t in h["triggers"]]})
    out = os.path.join(ROOT, "assets", "animations", "gmod", "helpers.json")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"about": "Кости-помощники Kleiner (kleiner.vrd, $proceduralbones, как в Source: "
                            "StudioQuatInterpBone). ctrl — поворот кости control относительно родителя, rot/pos — "
                            "поворот и смещение помощника в осях родителя (метры; смещение = место кости у Kleiner + смещение триггера). "
                            "Собирает tools/blender/gmod_skeleton_1to1.py, двигает scripts/player/yurchik_helpers.gd.",
                   "scale": round(s, 6), "helpers": rules}, fh, ensure_ascii=False, indent=1)
    return len(rules)


if globals().get("YUR_RUN", True):
    result = run(globals().get("YUR_SAVE", False))
