"""Yurchik on the Garry's Mod skeleton, with GMod animations.

Run inside Blender (Blender MCP), in two calls:
    ns = {"__name__": "b", "__file__": r"<repo>/blender/build_yurchik_gmod.py"}
    exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["open_source"]()
    # next call
    exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["build"]()

1. opens blender/yurchik_v3.blend (untouched source model);
2. reshapes the body to GMod (ValveBiped male) proportions and rest pose
   (fit_yurchik_gmod.py);
3. builds the full GMod player skeleton - 70 bones (gmod_rig.py) - and skins
   the mesh to it, including the 14 procedural helper bones;
4. imports the chosen GMod animations from blender/gmod_anims/src;
5. saves blender/yurchik_gmod.blend and exports characters/yurchik/yurchik.gltf.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    r"C:\Users\mrs\Documents\yuranchik_game\blender"
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import importlib  # noqa: E402

import gmod_rig  # noqa: E402
import fit_yurchik_gmod as F  # noqa: E402

importlib.reload(gmod_rig)
importlib.reload(F)

ROOT = os.path.dirname(HERE)
SRC_BLEND = os.path.join(HERE, "yurchik_v3.blend")
OUT_BLEND = os.path.join(HERE, "yurchik_gmod.blend")
OUT_GLTF = os.path.join(ROOT, "characters", "yurchik", "yurchik.gltf")
SMD = os.path.join(gmod_rig.DATA, "src")
VB = gmod_rig.VB

DIRS = [("n", "N", 0), ("ne", "NE", -45), ("e", "E", -90), ("se", "SE", -135),
        ("s", "S", -180), ("sw", "SW", 135), ("w", "W", 90), ("nw", "NW", 45)]

# (action name, smd file, fps, options) - names follow the GMod sequences
ANIMS = [
    ("idle_all_01", "idle02", 30, {}),
    ("idle_all_02", "idle03", 30, {}),
    ("idle_all_angry", "idle_angry", 25, {}),
    ("idle_all_scared", "idle_scared", 25, {}),
    ("idle_all_cower", "cower", 30, {"frames_range": (30, 30)}),
    ("cidle_all", "crouch_idle", 20, {}),
    ("gmod_breath_layer", "breath", 25, {}),
    ("jump", "jump_c", 30, {}),
    ("jump_land", "jump_land", 30, {}),
]
for low, up, ang in DIRS:
    ANIMS.append(("walk_" + low, "Walk" + up, 30, {"locomotion": True, "rotateto": ang}))
for low, up, ang in DIRS:
    ANIMS.append(("run_" + low, "run" + up, 30, {"locomotion": True, "rotateto": ang}))
for low, up, ang in DIRS:
    ANIMS.append(("cwalk_" + low, "crouch_walk" + up, 30, {"locomotion": True, "rotateto": ang}))
for name, f in [("flinch_01", "flinch_01"), ("flinch_02", "flinch_02"), ("flinch_back_01", "back_01"),
                ("flinch_head_01", "head_01"), ("flinch_head_02", "head_02"),
                ("flinch_phys_01", "physics_01"), ("flinch_phys_02", "physics_02"),
                ("flinch_shoulder_l", "shoulder_left"), ("flinch_shoulder_r", "shoulder_right"),
                ("flinch_stomach_01", "stomach_01"), ("flinch_stomach_02", "stomach_02")]:
    ANIMS.append((name, f, 30, {}))


def _clear_armature_mods(o):
    for m in list(o.modifiers):
        if m.type == "ARMATURE":
            o.modifiers.remove(m)
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = mw


def _weights_from(rig, mesh):
    rig.hide_viewport = False
    F.auto_weights([mesh], rig)
    filled = F.fill_unweighted(mesh)
    _clear_armature_mods(mesh)
    return filled


def open_source():
    """Step 0, a call of its own: after loading a file the same script run
    has no window context for operators."""
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)


def build():
    if not bpy.data.objects.get("Yurchik3Mesh"):
        raise RuntimeError("run open_source() first (separate call)")
    bpy.context.scene.render.fps = 30
    coll = bpy.context.scene.collection
    for o in list(bpy.data.objects):
        if o.name == "Icosphere":
            bpy.data.objects.remove(o)
    body = bpy.data.objects["Yurchik3Mesh"]
    head = bpy.data.objects["Yurchik3Head"]
    body.name, head.name = "YurchikMesh", "YurchikHead"

    sk = gmod_rig.Skeleton()

    # --- 1. fit Yurchik to GMod proportions --------------------------------
    A, ys, _ = F.fit_transforms(sk)
    yj = F.yur_joints()
    hands = {s: F.hand_points(s, False)[:2] for s in "LR"}
    ex = F.leaf_segments({"head": yj[VB + "Bip01_Head1"], "toeL": yj[VB + "Bip01_L_Toe0"],
                          "toeR": yj[VB + "Bip01_R_Toe0"]}, hands, F.HEAD_TOP)
    yfit = F.weight_rig("YurFit", ys, ex, coll)
    _weights_from(yfit, body)
    g = head.vertex_groups.new(name=VB + "Bip01_Head1")
    g.add([v.index for v in head.data.vertices], 1.0, "REPLACE")
    F.blend_apply(body, A)
    F.blend_apply(head, A)
    bpy.data.objects.remove(yfit)
    for o in (body, head):
        for vg in list(o.vertex_groups):
            if vg.name != VB + "Bip01_Head1" or o is body:
                o.vertex_groups.remove(vg)

    # --- 2. GMod weights ---------------------------------------------------
    segs = F.gmod_weight_segments(sk)
    wrig = F.weight_rig("GmodWeights", segs, {}, coll)
    _weights_from(wrig, body)
    bpy.data.objects.remove(wrig)
    F.prune_arm_bleed(body, segs)
    F.add_helper_weights(body, sk, segs, max_influences=3)

    # --- 3. the real skeleton ---------------------------------------------
    rig, sk = gmod_rig.build_armature("YurchikRig", coll)
    for o in (body, head):
        o.parent = rig
        o.matrix_parent_inverse.identity()
        m = o.modifiers.new("Armature", "ARMATURE")
        m.object = rig

    # --- 4. animations -----------------------------------------------------
    rig.animation_data_create()
    for name, f, fps, opt in ANIMS:
        act = gmod_rig.build_action(rig, sk, os.path.join(SMD, f + ".smd"), name, fps=fps, **opt)
        tr = rig.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, int(act.frame_range[0]), act)
        tr.mute = True
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    export()
    return rig


def export():
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig = bpy.data.objects["YurchikRig"]
    for o in (rig, bpy.data.objects["YurchikMesh"], bpy.data.objects["YurchikHead"]):
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLTF,
        export_format="GLTF_SEPARATE",
        use_selection=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_skins=True,
        export_def_bones=False,      # every GMod bone, also forward / Anim_Attachment
        export_all_influences=False,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_frame_step=1,
        export_anim_slide_to_zero=True,
        export_optimize_animation_size=False,
        export_reset_pose_bones=True,
        export_rest_position_armature=True,
        export_yup=True,
        export_apply=False,
    )


if __name__ == "__main__":
    build()
