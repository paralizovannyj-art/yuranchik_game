"""GMod (ValveBiped) skeleton and SMD animation import for Blender.

The skeleton is the standard Garry's Mod male player rig:
  * the 56 bones of humans/male/commonbones.qci ($definebone: core ValveBiped,
    fingers, ValveBiped.forward, Anim_Attachment_RH/LH);
  * the 14 procedural helper bones of proceduralbones_male.vrd
    (Bicep, Elbow, Latt, Shoulder, Trapezius, Ulna, Wrist on both sides).
Source files come from https://github.com/robotboy655/gmod-animations
(Maxime Lebled, Facepunch Studios LTD / Valve Software) and live in gmod_anims/.

Space: an SMD is Z-up with the character facing -Y, the same as Blender, so a
Source position only needs inches -> metres.  A Blender bone points along its
own Y; a Source bone points along its local X, so every bone matrix is
Source_world @ Q.
"""
import math
import os
import re

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "gmod_anims")
IN = 0.0254  # Source inch -> metre
# Blender bone axes in Source bone axes: Xb -> -Ys, Yb -> Xs, Zb -> Zs
Q = Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
QI = Q.inverted()
VB = "ValveBiped."
ROOT = VB + "Bip01_Pelvis"


def src_mat(pos, rot):
    return Matrix.Translation(Vector(pos) * IN) @ Euler(rot, "XYZ").to_matrix().to_4x4()


# --------------------------------------------------------------------------
# Rest skeleton: commonbones.qci + proceduralbones_male.vrd
# --------------------------------------------------------------------------

def parse_definebones(path=os.path.join(DATA, "commonbones.qci")):
    """name -> (parent, pos, euler).  $definebone angles are written (y z x) in degrees."""
    bones = {}
    order = []
    for ln in open(path, encoding="latin-1"):
        if not ln.strip().lower().startswith("$definebone"):
            continue
        names = re.findall(r'"([^"]*)"', ln)
        nums = [float(v) for v in ln.split('"')[-1].split()]
        a, b, c = nums[3:6]
        rot = (math.radians(c), math.radians(a), math.radians(b))
        bones[names[0]] = (names[1] or None, tuple(nums[0:3]), rot)
        order.append(names[0])
    return order, bones


def parse_vrd(path=os.path.join(DATA, "proceduralbones_male.vrd")):
    helpers = []
    cur = None
    for ln in open(path, encoding="latin-1"):
        t = ln.split()
        if not t:
            continue
        if t[0] == "<helper>":
            cur = {"name": VB + t[1], "parent": VB + t[2], "control": VB + t[4],
                   "basepos": Vector((0, 0, 0)), "triggers": []}
            helpers.append(cur)
        elif t[0] == "<basepos>":
            cur["basepos"] = Vector(map(float, t[1:4]))
        elif t[0] == "<trigger>":
            v = [float(x) for x in t[1:11]]
            trig = Euler([math.radians(x) for x in v[1:4]], "XYZ").to_quaternion()
            quat = Euler([math.radians(x) for x in v[4:7]], "XYZ").to_quaternion()
            cur["triggers"].append((math.radians(v[0]), trig, quat, cur["basepos"] + Vector(v[7:10])))
    return helpers


def eval_helper(h, control_q):
    """Source DoQuatInterpBone: helper (quat, pos in inches) from the control bone's local quat."""
    weights = []
    for tol, trig, _, _ in h["triggers"]:
        dot = max(-1.0, min(1.0, abs(trig.dot(control_q))))
        w = 1.0 - (2.0 * math.acos(dot)) / tol
        weights.append(max(0.0, w))
    total = sum(weights)
    if total <= 0.001:
        _, _, q, p = h["triggers"][0]
        return q.copy(), p.copy()
    q = Quaternion((0, 0, 0, 0))
    p = Vector((0, 0, 0))
    for w, (_, _, tq, tp) in zip(weights, h["triggers"]):
        if w == 0:
            continue
        s = w / total
        if q.dot(tq) < 0:
            tq = -tq
        q = Quaternion([q[i] + s * tq[i] for i in range(4)])
        p += s * tp
    q.normalize()
    return q, p


def helper_local(h, control_q):
    q, p = eval_helper(h, control_q)
    return Matrix.Translation(p * IN) @ q.to_matrix().to_4x4()


FEMALE = os.path.join(DATA, "female")


def rig_files(female=False):
    """(commonbones.qci, procedural helpers .vrd) of the male or the female GMod player rig."""
    if female:
        return os.path.join(FEMALE, "commonbones.qci"), os.path.join(FEMALE, "proceduralbones_female.vrd")
    return os.path.join(DATA, "commonbones.qci"), os.path.join(DATA, "proceduralbones_male.vrd")


class Skeleton:
    """Rest data in Source bone frames (translations already in metres)."""

    def __init__(self, female=False):
        qci, vrd = rig_files(female)
        self.female = female
        order, db = parse_definebones(qci)
        self.helpers = {h["name"]: h for h in parse_vrd(vrd)}
        self.order = order + list(self.helpers)
        self.parent = {n: db[n][0] for n in order}
        self.local = {n: src_mat(db[n][1], db[n][2]) for n in order}
        for n, h in self.helpers.items():
            self.parent[n] = h["parent"]
            self.local[n] = helper_local(h, self.local[h["control"]].to_quaternion())
        self.world = {}
        for n in self.order:
            p = self.parent[n]
            self.world[n] = self.world[p] @ self.local[n] if p else self.local[n].copy()
        self.children = {n: [c for c in self.order if self.parent[c] == n] for n in self.order}

    def bone_length(self, n):
        prefer = {VB + "Bip01_R_Hand": VB + "Bip01_R_Finger2", VB + "Bip01_L_Hand": VB + "Bip01_L_Finger2",
                  VB + "Bip01_Spine4": VB + "Bip01_Neck1"}
        kids = [c for c in self.children[n] if c not in self.helpers]
        if n in prefer:
            kids = [prefer[n]]
        best = 0.0
        for c in kids:
            off = self.local[c].translation
            if off.x > best and abs(off.x) > 0.5 * off.length:
                best = off.x
        if best > 0.005:
            return best
        if "Head1" in n:
            return 7 * IN
        if "Finger" in n:
            return 0.6 * IN
        if "Toe0" in n:
            return 2.2 * IN
        if n == ROOT:
            return 4 * IN
        return 2 * IN


def build_armature(name="YurchikRig", collection=None, female=False):
    sk = Skeleton(female)
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    (collection or bpy.context.scene.collection).objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = {}
    for n in sk.order:
        eb = arm_data.edit_bones.new(n)
        eb.head = (0, 0, 0)
        eb.tail = (0, 1, 0)
        eb.length = sk.bone_length(n)
        eb.matrix = sk.world[n] @ Q
        ebs[n] = eb
    for n in sk.order:
        if sk.parent[n]:
            ebs[n].parent = ebs[sk.parent[n]]
            ebs[n].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    arm["gmod_skeleton"] = ("ValveBiped female (female/commonbones.qci + proceduralbones_female.vrd)" if female
                            else "ValveBiped male (commonbones.qci + proceduralbones_male.vrd)")
    return arm, sk


# --------------------------------------------------------------------------
# SMD animations
# --------------------------------------------------------------------------

def parse_smd(path):
    nodes = {}
    frames = []
    mode = None
    cur = None
    prev = {}
    for ln in open(path, encoding="latin-1"):
        t = ln.split()
        if not t:
            continue
        if t[0] in ("nodes", "skeleton", "triangles"):
            mode = t[0]
            continue
        if t[0] == "end":
            mode = None
            continue
        if mode == "nodes":
            parts = ln.split('"')
            nodes[int(parts[0])] = (parts[1], int(parts[2]))
        elif mode == "skeleton":
            if t[0] == "time":
                if cur is not None:
                    prev = dict(cur)
                cur = dict(prev)  # bones left out of a frame keep their last value
                frames.append(cur)
            else:
                v = [float(x) for x in t[1:7]]
                cur[int(t[0])] = (v[0:3], v[3:6])
    return nodes, frames


def smd_worlds(nodes, frame):
    """World matrices by bone name.  Nodes that are not ValveBiped bones (the
    exporter's scene root such as 'Male_01' / 'ValveBiped.Police') are
    ignored, as studiomdl drops them."""
    keep = {}
    for i, (nm, _) in nodes.items():
        if nm.startswith(VB + "Bip01") or nm in (VB + "forward", VB + "Anim_Attachment_RH", VB + "Anim_Attachment_LH"):
            keep[i] = nm
    world = {}

    def get(i):
        if i in world:
            return world[i]
        nm, par = nodes[i]
        pos, rot = frame.get(i, ((0, 0, 0), (0, 0, 0)))
        m = src_mat(pos, rot)
        if par >= 0 and par in keep:
            m = get(par) @ m
        world[i] = m
        return m

    return {keep[i]: get(i) for i in keep}


LOCO_FPS = 30


def build_action(arm, sk, path, name, fps=30, locomotion=False, frames_range=None, scene_fps=30, rotateto=None):
    """Turn one SMD into a Blender action on `arm` (gmod rules: $lockbonelengths,
    LX LY on locomotion, alignto reference)."""
    nodes, frames = parse_smd(path)
    if frames_range:
        frames = frames[frames_range[0]:frames_range[1] + 1]
    n = len(frames)
    worlds = [smd_worlds(nodes, f) for f in frames]

    rest_root = sk.world[ROOT]
    if rotateto is not None and n > 1:
        # gmod `rotateto A`: turn the clip about Z so its motion points at A
        # (A = 0 forward, 90 left, -90 right; in SMD space forward is -Y)
        d = worlds[-1][ROOT].translation - worlds[0][ROOT].translation
        if d.xy.length > 1e-4:
            delta = math.radians(rotateto - 90.0) - math.atan2(d.y, d.x)
            rz = Matrix.Rotation(delta, 4, "Z")
            for w in worlds:
                for k in w:
                    w[k] = rz @ w[k]
    # pelvis XY drift: alignto reference + LX LY (linear motion extracted)
    p0 = worlds[0][ROOT].translation.copy()
    pl = worlds[-1][ROOT].translation.copy()
    motion = Vector((pl.x - p0.x, pl.y - p0.y, 0))
    for i, w in enumerate(worlds):
        m = w[ROOT].copy()
        t = i / (n - 1) if n > 1 else 0.0
        off = Vector((rest_root.translation.x - p0.x, rest_root.translation.y - p0.y, 0))
        if locomotion:
            off -= motion * t
        m.translation = m.translation + off
        w[ROOT] = m

    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create()
    arm.animation_data.action = act
    slot = arm.animation_data.action_slot
    if slot is None:
        slot = act.slots.new(id_type="OBJECT", name=arm.name)
        arm.animation_data.action_slot = slot
    from bpy_extras import anim_utils
    cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)

    step = scene_fps / float(fps)
    bases = {b: [] for b in sk.order}
    for w in worlds:
        loc = {}
        for b in sk.order:
            if b in sk.helpers:
                continue
            par = sk.parent[b]
            if b not in w:
                loc[b] = sk.local[b]
            elif par is None:
                loc[b] = w[b]
            else:
                loc[b] = w[par].inverted() @ w[b] if par in w else sk.local[b]
        for b in sk.order:
            if b in sk.helpers:
                h = sk.helpers[b]
                la = helper_local(h, loc[h["control"]].to_quaternion())
                basis = QI @ sk.local[b].inverted() @ la @ Q
            elif sk.parent[b] is None:
                basis = QI @ sk.world[b].inverted() @ loc[b] @ Q
            else:
                lr = sk.local[b]
                la = Matrix.Translation(lr.translation) @ loc[b].to_3x3().to_4x4()  # $lockbonelengths
                basis = QI @ lr.inverted() @ la @ Q
            bases[b].append(basis)

    for b in sk.order:
        pb = arm.pose.bones[b]
        grp = cb.groups.get(b) or cb.groups.new(b)
        quats = []
        q_prev = None
        for m in bases[b]:
            q = m.to_quaternion()
            if q_prev is not None and q.dot(q_prev) < 0:
                q = -q
            quats.append(q)
            q_prev = q
        chans = [("rotation_quaternion", 4, [[q[i] for q in quats] for i in range(4)])]
        if sk.parent[b] is None or b in sk.helpers:
            locs = [m.translation for m in bases[b]]
            chans.append(("location", 3, [[v[i] for v in locs] for i in range(3)]))
        for prop, cnt, vals in chans:
            dp = 'pose.bones["%s"].%s' % (b, prop)
            for i in range(cnt):
                fc = cb.fcurves.new(dp, index=i)
                fc.group = grp
                fc.keyframe_points.add(n)
                co = []
                for k in range(n):
                    co += [1 + k * step, vals[i][k]]
                fc.keyframe_points.foreach_set("co", co)
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
                fc.update()
    act.frame_range = (1, 1 + (n - 1) * step) if n > 1 else (1, 2)
    act["gmod_source"] = os.path.relpath(path, HERE).replace("\\", "/")
    act["gmod_fps"] = fps
    act["gmod_frames"] = n
    if locomotion:
        dur = (n - 1) / float(fps)
        act["ground_speed_mps"] = round(motion.length / dur, 3) if dur else 0.0
    return act
