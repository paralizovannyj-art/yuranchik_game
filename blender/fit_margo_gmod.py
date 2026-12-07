"""Reshape Margo (blender/build_margo.py) to the GMod female (ValveBiped) proportions and rest pose.

Same method as Yurchik (fit_yurchik_gmod.py): every body segment of Margo
(hip->knee, shoulder->elbow, ...) is carried onto the matching ValveBiped
segment of the female player rig - start on the GMod joint, direction along the
GMod bone, length = GMod length.  Vertices blend those per-segment transforms
with automatic weights, so Margo gets the GMod limb lengths, joints and A-pose
and keeps her own girth, head and clothes.

Joint table: Margo's joints in metres (Blender space, faces -Y, left = +X),
read off her build script (shoulder JS, arm axis AD, leg rings, boots).  The
torso joints follow the GMod spine spacing scaled to Margo's hip->shoulder
height; the elbow sits at the waist line, where it is on the character sheet.
"""
from mathutils import Matrix, Vector

import gmod_rig
import fit_yurchik_gmod as base

VB = gmod_rig.VB
frame = base.frame
weight_rig = base.weight_rig
auto_weights = base.auto_weights
fill_unweighted = base.fill_unweighted
gmod_weight_segments = base.gmod_weight_segments
prune_arm_bleed = base.prune_arm_bleed
blend_apply = base.blend_apply
CHAIN = base.CHAIN

_PELV_Z = 0.865
_TORSO = 0.888          # Margo's hip->shoulder height / GMod female's (0.450 / 0.507)
_G = {"Bip01_Spine": (0.023, 0.107), "Bip01_Spine1": (0.020, 0.204), "Bip01_Spine2": (0.028, 0.296),
      "Bip01_Spine4": (0.047, 0.487)}   # GMod female: depth y, height above the hip joints
MARGO_CENTER = {"Bip01_Pelvis": (0.0, -0.018, _PELV_Z)}
for _n, (_y, _dz) in _G.items():
    MARGO_CENTER[_n] = (0.0, _y - 0.010, _PELV_Z + _dz * _TORSO)
MARGO_CENTER.update({
    "Bip01_Neck1": (0.0, 0.018, 1.385),
    "Bip01_Head1": (0.0, 0.004, 1.465),
})
MARGO_LEFT = {
    "Clavicle": (0.022, 0.012, 1.345),
    "UpperArm": (0.150, 0.005, 1.315),
    "Forearm": (0.231, 0.007, 1.094),       # shoulder + arm axis * 0.235 (waist line)
    "Hand": (0.307, -0.013, 0.888),         # wrist, half hidden by the cuff
    "Thigh": (0.085, -0.020, _PELV_Z),
    "Calf": (0.091, -0.012, 0.500),
    "Foot": (0.113, 0.018, 0.105),
    "Toe0": (0.135, -0.115, 0.035),
}
HAND_TIP = Vector((0.36, -0.03, 0.75))      # set_hand() puts the real values from build_margo
THUMB_TIP = Vector((0.33, -0.06, 0.80))
HEAD_TOP = 1.68
HAND_SCALE = 1.10       # кисть GMod длиннее в 1.21 раза; варежку Марго увеличиваем меньше — останется женской
BELOW_PELVIS = base.BELOW_PELVIS


def set_hand(tip, thumb):
    global HAND_TIP, THUMB_TIP
    HAND_TIP, THUMB_TIP = Vector(tip), Vector(thumb)


def margo_joints():
    j = {VB + k: Vector(v) for k, v in MARGO_CENTER.items()}
    for k, v in MARGO_LEFT.items():
        j[VB + "Bip01_L_" + k] = Vector(v)
        j[VB + "Bip01_R_" + k] = Vector((-v[0], v[1], v[2]))
    return j


def gmod_joints(sk):
    return {n: sk.world[n].translation.copy() for n in sk.order}


def segments(j, gm=False):
    seg = {}
    for b, c in CHAIN.items():
        seg[b] = (j[b], j[c])
    pel = j[VB + "Bip01_Pelvis"]
    drop = BELOW_PELVIS if gm else BELOW_PELVIS * (_PELV_Z / 0.963)
    seg[VB + "Bip01_Pelvis"] = (j[VB + "Bip01_Spine"], Vector((pel.x, pel.y, pel.z - drop)))
    return seg


def hand_points(side, gm, sk=None):
    if gm:
        w = sk.world
        tip = (w[VB + "Bip01_%s_Finger22" % side] @ Matrix.Translation((0.6 * gmod_rig.IN, 0, 0))).translation
        thumb = (w[VB + "Bip01_%s_Finger02" % side] @ Matrix.Translation((0.6 * gmod_rig.IN, 0, 0))).translation
        return w[VB + "Bip01_%s_Hand" % side].translation.copy(), tip, thumb
    wv = Vector(MARGO_LEFT["Hand"])
    tip = HAND_TIP.copy()
    th = THUMB_TIP.copy()
    if side == "R":
        wv.x, tip.x, th.x = -wv.x, -tip.x, -th.x
    return wv, tip, th


def fit_transforms(sk):
    """bone -> 4x4 affine that carries Margo's segment onto the GMod female one."""
    mj = margo_joints()
    gj = gmod_joints(sk)
    ms = segments(mj)
    gs = segments(gj, gm=True)
    A = {}
    for b in ms:
        m0, m1 = ms[b]
        g0, g1 = gs[b]
        hint = sk.world[b].to_3x3() @ Vector((0, 0, 1))
        G = frame(g0, g1 - g0, hint)
        rot = (g1 - g0).rotation_difference(m1 - m0)
        M = frame(m0, m1 - m0, rot @ hint)
        s = (g1 - g0).length / (m1 - m0).length
        A[b] = G @ Matrix.Diagonal((1, s, 1, 1)) @ M.inverted()
    # шея и голова — жёстко вслед за верхом груди: туда, куда сегмент Spine4 уносит основание шеи Марго.
    # Если ставить голову прямо на Head1 GMod, грудь с воротником поднимается на ~2 см больше головы и
    # горло водолазки уходит под мех (шея GMod короче, чем у Марго).
    nb = mj[VB + "Bip01_Neck1"]
    shift = A[VB + "Bip01_Spine4"] @ nb - nb
    A[VB + "Bip01_Neck1"] = Matrix.Translation(shift)
    A[VB + "Bip01_Head1"] = Matrix.Translation(shift)
    for s in "LR":
        foot = A[VB + "Bip01_%s_Foot" % s]
        r = foot.to_3x3().normalized().to_4x4()
        t = gj[VB + "Bip01_%s_Toe0" % s] - r @ mj[VB + "Bip01_%s_Toe0" % s]
        A[VB + "Bip01_%s_Toe0" % s] = Matrix.Translation(t) @ r
        # кисть-варежка: только поворот «запястье -> кончики» на кратчайший угол (без доворота вокруг руки —
        # иначе варежка скручивается крюком) и лёгкое увеличение к длинной кисти GMod
        mw, mt, _ = hand_points(s, False)
        gw, gt, _ = hand_points(s, True, sk)
        rot = (mt - mw).rotation_difference(gt - gw).to_matrix().to_4x4()
        k = HAND_SCALE
        A[VB + "Bip01_%s_Hand" % s] = Matrix.Translation(gw) @ rot @ Matrix.Diagonal((k, k, k, 1)) @ \
            Matrix.Translation(-mw)
    return A, ms, gs


def leaf_segments(points, side_hand, head_top):
    ex = {VB + "Bip01_Head1": (points["head"], Vector((points["head"].x, points["head"].y, head_top)))}
    for s in "LR":
        w, tip = side_hand[s]
        ex[VB + "Bip01_%s_Hand" % s] = (w, tip)
        t = points["toe" + s]
        ex[VB + "Bip01_%s_Toe0" % s] = (t, t + Vector((0, -0.10, -0.005)))
    return ex


def add_helper_weights(mesh, sk, segs, max_influences=3):
    """Hand part of the core weights to the 28 procedural helpers of the GMod female rig
    (twist / bulge zones: shoulder, bicep, elbow, ulna, wrist, trapezius, latissimus,
    pectoral, hip, sartorius, quadriceps, knee, shin, ankle), then keep at most
    `max_influences` bones per vertex like studiomdl (3)."""
    mw = mesh.matrix_world
    vg = {g.name: g for g in mesh.vertex_groups}
    for h in sk.helpers:
        if h not in vg:
            vg[h] = mesh.vertex_groups.new(name=h)
    idx = {g.index: g.name for g in mesh.vertex_groups}

    def ramp(x, a, b):
        return max(0.0, min(1.0, (x - a) / (b - a)))

    spine4_z = sk.world[VB + "Bip01_Spine4"].translation.z
    for v in mesh.data.vertices:
        p = mw @ v.co
        w = {idx[g.group]: g.weight for g in v.groups if g.weight > 0}
        if not w:
            continue
        out = dict(w)

        def move(src, dst, amount):
            amount = min(amount, out.get(src, 0.0))
            if amount <= 0 or dst not in vg:
                return
            out[src] -= amount
            out[dst] = out.get(dst, 0.0) + amount

        for s in "LR":
            B = VB + "Bip01_%s_" % s
            side = 1 if s == "L" else -1
            if B + "UpperArm" in w:
                a, b = segs[B + "UpperArm"]
                t = base._t(p, a, b)
                wu = w[B + "UpperArm"]
                move(B + "UpperArm", B + "Shoulder", wu * 0.5 * (1 - ramp(t, 0.0, 0.3)))
                move(B + "UpperArm", B + "Bicep", wu * 0.3 * max(0.0, 1 - abs(t - 0.5) / 0.25))
                move(B + "UpperArm", B + "Elbow", wu * 0.5 * ramp(t, 0.75, 1.0))
            if B + "Forearm" in w:
                a, b = segs[B + "Forearm"]
                t = base._t(p, a, b)
                wf = w[B + "Forearm"]
                move(B + "Forearm", B + "Elbow", wf * 0.5 * (1 - ramp(t, 0.0, 0.2)))
                move(B + "Forearm", B + "Ulna", wf * 0.5 * ramp(t, 0.3, 1.0))
                move(B + "Forearm", B + "Wrist", wf * 0.4 * ramp(t, 0.8, 1.0))
            if B + "Hand" in w:
                a, b = segs[B + "Hand"]
                t = base._t(p, a, b)
                move(B + "Hand", B + "Wrist", w[B + "Hand"] * 0.3 * (1 - ramp(t, 0.0, 0.25)))
            if B + "Clavicle" in w:
                move(B + "Clavicle", B + "Trapezius", w[B + "Clavicle"] * 0.5)
            if p.x * side > 0.09:
                for sp in ("Bip01_Spine2", "Bip01_Spine4"):
                    if VB + sp in w:
                        move(VB + sp, B + "Latt", w[VB + sp] * 0.4 * ramp(abs(p.x), 0.09, 0.16))
            if p.x * side > 0.02 and p.y < -0.02:                       # грудь спереди
                for sp in ("Bip01_Spine2", "Bip01_Spine4"):
                    if VB + sp in w:
                        k = ramp(abs(p.x), 0.02, 0.06) * (1 - ramp(abs(p.x), 0.12, 0.17))
                        k *= 1 - ramp(abs(p.z - (spine4_z - 0.06)), 0.04, 0.10)
                        move(VB + sp, B + "Pectoral", w[VB + sp] * 0.35 * k)
            if B + "Thigh" in w:
                a, b = segs[B + "Thigh"]
                t = base._t(p, a, b)
                wt = w[B + "Thigh"]
                inner = ramp(-(p.x * side - a.x * side), 0.0, 0.05)
                move(B + "Thigh", B + "Hip", wt * 0.3 * (1 - ramp(t, 0.0, 0.2)))
                move(B + "Thigh", B + "Sartorius", wt * 0.2 * inner * max(0.0, 1 - abs(t - 0.35) / 0.3))
                move(B + "Thigh", B + "Quadricep", wt * 0.3 * (p.y < a.y) * max(0.0, 1 - abs(t - 0.55) / 0.3))
                move(B + "Thigh", B + "Knee", wt * 0.4 * ramp(t, 0.8, 1.0))
            if B + "Calf" in w:
                a, b = segs[B + "Calf"]
                t = base._t(p, a, b)
                wc = w[B + "Calf"]
                move(B + "Calf", B + "Knee", wc * 0.4 * (1 - ramp(t, 0.0, 0.2)))
                move(B + "Calf", B + "Shin", wc * 0.3 * max(0.0, 1 - abs(t - 0.5) / 0.3))
                move(B + "Calf", B + "Ankle", wc * 0.4 * ramp(t, 0.8, 1.0))
            if B + "Foot" in w:
                a, b = segs[B + "Foot"]
                t = base._t(p, a, b)
                move(B + "Foot", B + "Ankle", w[B + "Foot"] * 0.3 * (1 - ramp(t, 0.0, 0.3)))

        top = sorted(((k, x) for k, x in out.items() if x > 1e-4), key=lambda kv: -kv[1])[:max_influences]
        tot = sum(x for _, x in top) or 1.0
        for g in list(v.groups):
            vg[idx[g.group]].remove([v.index])
        for k, x in top:
            vg[k].add([v.index], x / tot, "REPLACE")
