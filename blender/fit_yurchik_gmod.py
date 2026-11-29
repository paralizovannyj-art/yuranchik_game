"""Reshape Yurchik v3 to the GMod (ValveBiped male) proportions and rest pose.

Each body segment of Yurchik (hip->knee, shoulder->elbow, ...) is mapped onto
the matching ValveBiped segment: the segment's start lands on the GMod joint,
its direction turns to the GMod bone and its length becomes the GMod length.
Vertices blend those per-segment transforms with automatic weights, so the
result has GMod limb lengths, joint positions and the GMod reference A-pose,
while Yurchik keeps his own girth, head and clothes.

Joint table: Yurchik's joints in metres (Blender space, faces -Y, left = +X),
measured from yurchik_v3 with ray sections (see the PR for the numbers).
"""
import bpy
from mathutils import Matrix, Vector

import gmod_rig

VB = gmod_rig.VB

# Yurchik v3 joints, left side (+X); the right side is mirrored.
_TORSO = 1.135  # Yurchik's hip->shoulder height / GMod's
_PELV_Z = 0.80
# Depth (Y) of the torso, neck, head and arm joints is calibrated against Valve's own
# Kleiner reference mesh on the same ValveBiped skeleton: slicing both bodies at
# every spine joint, Yurchik's torso centre sat 1.0-1.9 cm in front of Valve's and
# the upper arm 1.2 cm, so those joints were moved forward here by that amount
# (the fitted body then lands that much further back on the GMod bones).
YUR_CENTER = {
    "Bip01_Pelvis": (0.0, -0.014, _PELV_Z),
    "Bip01_Spine": (0.0, 0.046, _PELV_Z + 0.085 * _TORSO),
    "Bip01_Spine1": (0.0, 0.059, _PELV_Z + 0.186 * _TORSO),
    "Bip01_Spine2": (0.0, 0.0705, _PELV_Z + 0.275 * _TORSO),
    "Bip01_Spine4": (0.0, 0.0695, 1.37),
    "Bip01_Neck1": (0.0, 0.041, 1.45),
    "Bip01_Head1": (0.0, -0.019, 1.565),
}
YUR_LEFT = {
    "Clavicle": (0.045, 0.038, 1.41),
    "UpperArm": (0.18, 0.038, 1.37),
    "Forearm": (0.305, 0.022, 1.12),
    "Hand": (0.42, 0.0, 0.87),
    "Thigh": (0.10, -0.014, _PELV_Z),
    "Calf": (0.11, 0.0, 0.43),
    "Foot": (0.115, 0.04, 0.095),
    "Toe0": (0.12, -0.12, 0.025),
}
# hand landmarks (left): fingertips of the mitten and thumb tip
YUR_HAND_TIP = (0.398, -0.01, 0.724)
YUR_THUMB_TIP = (0.349, -0.045, 0.785)
HEAD_TOP = 1.783
BELOW_PELVIS = 0.08  # pelvis segment ends this far under the hip joints (GMod metres)


def yur_joints():
    j = {VB + k: Vector(v) for k, v in YUR_CENTER.items()}
    for k, v in YUR_LEFT.items():
        j[VB + "Bip01_L_" + k] = Vector(v)
        j[VB + "Bip01_R_" + k] = Vector((-v[0], v[1], v[2]))
    return j


def gmod_joints(sk):
    return {n: sk.world[n].translation.copy() for n in sk.order}


CHAIN = {
    "Bip01_Spine": "Bip01_Spine1", "Bip01_Spine1": "Bip01_Spine2", "Bip01_Spine2": "Bip01_Spine4",
    "Bip01_Spine4": "Bip01_Neck1", "Bip01_Neck1": "Bip01_Head1",
}
for s in "LR":
    CHAIN.update({
        "Bip01_%s_Clavicle" % s: "Bip01_%s_UpperArm" % s, "Bip01_%s_UpperArm" % s: "Bip01_%s_Forearm" % s,
        "Bip01_%s_Forearm" % s: "Bip01_%s_Hand" % s, "Bip01_%s_Thigh" % s: "Bip01_%s_Calf" % s,
        "Bip01_%s_Calf" % s: "Bip01_%s_Foot" % s, "Bip01_%s_Foot" % s: "Bip01_%s_Toe0" % s,
    })
CHAIN = {VB + k: VB + v for k, v in CHAIN.items()}
FIT_BONES = [VB + "Bip01_Pelvis"] + list(CHAIN) + [VB + "Bip01_Head1"] + \
    [VB + "Bip01_%s_%s" % (s, b) for s in "LR" for b in ("Hand", "Toe0")]


def frame(origin, y_dir, x_hint):
    y = y_dir.normalized()
    x = (x_hint - y * x_hint.dot(y))
    if x.length < 1e-6:
        x = Vector((1, 0, 0)) - y * y.x
    x.normalize()
    z = x.cross(y)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = origin
    return m


def segments(j, sk_world=None, gm=False):
    """bone -> (p0, p1).  Same definitions in both spaces so the points correspond."""
    seg = {}
    for b, c in CHAIN.items():
        seg[b] = (j[b], j[c])
    pel = j[VB + "Bip01_Pelvis"]
    drop = BELOW_PELVIS if gm else BELOW_PELVIS * (_PELV_Z / 0.98)
    seg[VB + "Bip01_Pelvis"] = (j[VB + "Bip01_Spine"], Vector((pel.x, pel.y, pel.z - drop)))
    return seg


def hand_points(side, gm, sk=None):
    sgn = 1 if side == "L" else -1
    if gm:
        w = sk.world
        tip =(w[VB + "Bip01_%s_Finger22" % side] @ Matrix.Translation((0.6 * gmod_rig.IN, 0, 0))).translation
        thumb = (w[VB + "Bip01_%s_Finger02" % side] @ Matrix.Translation((0.6 * gmod_rig.IN, 0, 0))).translation
        return w[VB + "Bip01_%s_Hand" % side].translation.copy(), tip, thumb
    wv = Vector(YUR_LEFT["Hand"])
    tip = Vector(YUR_HAND_TIP)
    th = Vector(YUR_THUMB_TIP)
    if sgn < 0:
        wv.x, tip.x, th.x = -wv.x, -tip.x, -th.x
    return wv, tip, th


def fit_transforms(sk):
    """bone -> 4x4 affine that carries Yurchik's segment onto GMod's."""
    yj = yur_joints()
    gj = gmod_joints(sk)
    ys = segments(yj)
    gs = segments(gj, gm=True)
    A = {}
    for b in ys:
        y0, y1 = ys[b]
        g0, g1 = gs[b]
        hint = sk.world[b].to_3x3() @ Vector((0, 0, 1))  # GMod bone Z as the roll reference
        G = frame(g0, g1 - g0, hint)
        rot = (g1 - g0).rotation_difference(y1 - y0)
        Y = frame(y0, y1 - y0, rot @ hint)
        s = (g1 - g0).length / (y1 - y0).length
        S = Matrix.Diagonal((1, s, 1, 1))
        A[b] = G @ S @ Y.inverted()
    # rigid ends: head keeps its own uprightness, toes follow the foot
    A[VB + "Bip01_Head1"] = Matrix.Translation(gj[VB + "Bip01_Head1"] - yj[VB + "Bip01_Head1"])
    for s in "LR":
        foot = A[VB + "Bip01_%s_Foot" % s]
        r = foot.to_3x3().normalized().to_4x4()
        t = gj[VB + "Bip01_%s_Toe0" % s] - r @ yj[VB + "Bip01_%s_Toe0" % s]
        A[VB + "Bip01_%s_Toe0" % s] = Matrix.Translation(t) @ r
        # hand: align wrist->fingertips and the thumb side, uniform scale to GMod hand length
        yw, yt, yth = hand_points(s, False)
        gw, gt, gth = hand_points(s, True, sk)
        Yh = frame(yw, yt - yw, yth - yw)
        Gh = frame(gw, gt - gw, gth - gw)
        k = (gt - gw).length / (yt - yw).length
        A[VB + "Bip01_%s_Hand" % s] = Gh @ Matrix.Diagonal((k, k, k, 1)) @ Yh.inverted()
    return A, ys, gs


def weight_rig(name, segs, extra, coll):
    """Plain segment armature used only to compute automatic weights."""
    data = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, data)
    coll.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for b, (p0, p1) in list(segs.items()) + list(extra.items()):
        eb = data.edit_bones.new(b)
        eb.head = p0
        eb.tail = p1
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def leaf_segments(points, side_hand, head_top):
    """Head, hand and toe segments (start, end) for the weight rig."""
    ex = {}
    ex[VB + "Bip01_Head1"] = (points["head"], Vector((points["head"].x, points["head"].y, head_top)))
    for s in "LR":
        w, tip = side_hand[s]
        ex[VB + "Bip01_%s_Hand" % s] = (w, tip)
        t = points["toe" + s]
        ex[VB + "Bip01_%s_Toe0" % s] = (t, t + Vector((0, -0.10, -0.005)))
    return ex


def auto_weights(meshes, rig):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for m in meshes:
        m.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")


def fill_unweighted(mesh):
    """Bone heat leaves loose parts (the bag, the knee patch) without weights.
    Each such part takes, rigidly, the weights of the body vertex nearest to
    its centre."""
    from mathutils.kdtree import KDTree
    mw = mesh.matrix_world
    verts = mesh.data.vertices
    weighted = [v.index for v in verts if any(g.weight > 0 for g in v.groups)]
    empty = set(v.index for v in verts) - set(weighted)
    if not empty:
        return 0
    kd = KDTree(len(weighted))
    for i in weighted:
        kd.insert(mw @ verts[i].co, i)
    kd.balance()
    adj = {i: set() for i in empty}
    for e in mesh.data.edges:
        a, b = e.vertices
        if a in empty and b in empty:
            adj[a].add(b)
            adj[b].add(a)
    seen = set()
    for start in empty:
        if start in seen:
            continue
        comp, stack = [], [start]
        seen.add(start)
        while stack:
            i = stack.pop()
            comp.append(i)
            for j in adj[i] - seen:
                seen.add(j)
                stack.append(j)
        c = sum((mw @ verts[i].co for i in comp), Vector()) / len(comp)
        _, src, _ = kd.find(c)
        for g in verts[src].groups:
            mesh.vertex_groups[g.group].add(comp, g.weight, "REPLACE")
    return len(empty)


NO_WEIGHT = ("ValveBiped.forward", "Anim_Attachment")


def gmod_weight_segments(sk):
    """Segments of every weighted GMod bone (helpers excluded), GMod rest pose."""
    gj = gmod_joints(sk)
    seg = segments(gj, gm=True)
    IN = gmod_rig.IN
    for n in sk.order:
        if n in seg or n in sk.helpers or any(k in n for k in NO_WEIGHT):
            continue
        w = sk.world[n]
        if n == VB + "Bip01_Head1":
            seg[n] = (gj[n], gj[n] + Vector((0, 0, 0.22)))
            continue
        kids = [c for c in sk.children[n] if c not in sk.helpers and not any(k in c for k in NO_WEIGHT)]
        if n.endswith("_Hand"):
            kids = [n.replace("_Hand", "_Finger2")]
        if kids:
            seg[n] = (gj[n], gj[kids[0]])
        else:
            ln = (0.7 if "Finger" in n else 2.2) * IN
            seg[n] = (gj[n], (w @ Matrix.Translation((ln, 0, 0))).translation)
    return seg


def _t(p, a, b):
    d = b - a
    return max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))


def _smooth(x, a, b):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def prune_arm_bleed(mesh, segs, near=0.085, far=0.16, pit=(0.03, 0.14), pit_max=0.6):
    """Bone heat spreads the upper arm over the chest and the jacket's sides down to
    the waist (30-60 % arm weight 15-30 cm under the shoulder), which pulls the
    jacket into 'wings' when an arm rises.  On vertices inside the shoulder line and
    below it, cap the arm's share by the distance to the arm bone (full up to
    `near`, none past `far`) or, right under the armpit, by the drop below the
    shoulder (`pit_max` up to pit[0], none past pit[1]).  The removed share goes to
    the vertex's torso bones, or to the nearest spine bone."""
    mw = mesh.matrix_world
    vg = {g.name: g for g in mesh.vertex_groups}
    idx = {g.index: g.name for g in mesh.vertex_groups}
    spine = [(segs[VB + n][0].z, VB + n) for n in ("Bip01_Spine1", "Bip01_Spine2", "Bip01_Spine4")]
    changed = 0
    for v in mesh.data.vertices:
        p = mw @ v.co
        for s in "LR":
            B = VB + "Bip01_%s_" % s
            a, b = segs[B + "UpperArm"]
            if p.z >= a.z or abs(p.x) > abs(a.x) + 0.03:
                continue
            w = {idx[g.group]: g.weight for g in v.groups if g.weight > 0}
            arm_keys = [k for k in w if k.startswith(B) and ("UpperArm" in k or "Forearm" in k)]
            arm = sum(w[k] for k in arm_keys)
            if arm <= 0:
                continue
            da = (p - a.lerp(b, _t(p, a, b))).length
            cap = max(1.0 - _smooth(da, near, far), pit_max * (1.0 - _smooth(a.z - p.z, *pit)))
            if arm <= cap + 1e-4:
                continue
            k = cap / arm
            freed = arm - cap
            for key in arm_keys:
                w[key] *= k
            rest = {key: x for key, x in w.items() if key not in arm_keys and not key.startswith(B + "Hand")
                    and "Finger" not in key}
            tot = sum(rest.values())
            if tot > 1e-4:
                for key in rest:
                    w[key] += freed * rest[key] / tot
            else:
                tgt = min(spine, key=lambda zs: abs(zs[0] - p.z))[1]
                w[tgt] = w.get(tgt, 0.0) + freed
            for g in list(v.groups):
                vg[idx[g.group]].remove([v.index])
            for key, x in w.items():
                if x > 1e-5:
                    vg[key].add([v.index], x, "REPLACE")
            changed += 1
    return changed


def add_helper_weights(mesh, sk, segs, max_influences=3):
    """Hand part of the core weights to the 14 GMod procedural helpers, the
    way Valve's male rigs use them (twist/bulge zones), then keep at most
    `max_influences` bones per vertex like studiomdl (3)."""
    mw = mesh.matrix_world
    vg = {g.name: g for g in mesh.vertex_groups}
    for h in sk.helpers:
        if h not in vg:
            vg[h] = mesh.vertex_groups.new(name=h)
    idx = {g.index: g.name for g in mesh.vertex_groups}

    def ramp(x, a, b):
        return max(0.0, min(1.0, (x - a) / (b - a)))

    for v in mesh.data.vertices:
        p = mw @ v.co
        w = {idx[g.group]: g.weight for g in v.groups if g.weight > 0}
        if not w:
            continue
        out = dict(w)

        def move(src, dst, amount):
            amount = min(amount, out.get(src, 0.0))
            if amount <= 0:
                return
            out[src] -= amount
            out[dst] = out.get(dst, 0.0) + amount

        for s in "LR":
            B = VB + "Bip01_%s_" % s
            if B + "UpperArm" in w:
                a, b = segs[B + "UpperArm"]
                t = _t(p, a, b)
                wu = w[B + "UpperArm"]
                move(B + "UpperArm", B + "Shoulder", wu * 0.5 * (1 - ramp(t, 0.0, 0.3)))
                move(B + "UpperArm", B + "Bicep", wu * 0.3 * max(0.0, 1 - abs(t - 0.5) / 0.25))
                move(B + "UpperArm", B + "Elbow", wu * 0.5 * ramp(t, 0.75, 1.0))
            if B + "Forearm" in w:
                a, b = segs[B + "Forearm"]
                t = _t(p, a, b)
                wf = w[B + "Forearm"]
                move(B + "Forearm", B + "Elbow", wf * 0.5 * (1 - ramp(t, 0.0, 0.2)))
                move(B + "Forearm", B + "Ulna", wf * 0.5 * ramp(t, 0.3, 1.0))
                move(B + "Forearm", B + "Wrist", wf * 0.4 * ramp(t, 0.8, 1.0))
            if B + "Hand" in w:
                a, b = segs[B + "Hand"]
                t = _t(p, a, b)
                move(B + "Hand", B + "Wrist", w[B + "Hand"] * 0.3 * (1 - ramp(t, 0.0, 0.25)))
            if B + "Clavicle" in w:
                move(B + "Clavicle", B + "Trapezius", w[B + "Clavicle"] * 0.5)
            side = 1 if s == "L" else -1
            if p.x * side > 0.09:
                for sp in ("Bip01_Spine2", "Bip01_Spine4"):
                    if VB + sp in w:
                        move(VB + sp, B + "Latt", w[VB + sp] * 0.4 * ramp(abs(p.x), 0.09, 0.16))

        top = sorted(((k, x) for k, x in out.items() if x > 1e-4), key=lambda kv: -kv[1])[:max_influences]
        tot = sum(x for _, x in top) or 1.0
        for g in list(v.groups):
            vg[idx[g.group]].remove([v.index])
        for k, x in top:
            vg[k].add([v.index], x / tot, "REPLACE")


def blend_apply(mesh, A):
    """v' = sum_b w_b A_b v  (vertex groups named like the bones)."""
    mw = mesh.matrix_world
    inv = mw.inverted()
    names = {g.index: g.name for g in mesh.vertex_groups}
    for v in mesh.data.vertices:
        co = mw @ v.co
        acc = Vector((0, 0, 0))
        tot = 0.0
        for g in v.groups:
            nm = names.get(g.group)
            if nm in A and g.weight > 0:
                acc += g.weight * (A[nm] @ co)
                tot += g.weight
        if tot > 1e-6:
            v.co = inv @ (acc / tot)
    mesh.data.update()
