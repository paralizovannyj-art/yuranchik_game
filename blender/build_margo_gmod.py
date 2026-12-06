"""Margo on the Garry's Mod female skeleton, with GMod animations (the way Yurchik is done).

Run inside Blender (Blender MCP), in two calls:
    ns = {"__name__": "b", "__file__": r"<repo>/blender/build_margo_gmod.py"}
    exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["open_source"]()
    # next call
    exec(open(ns["__file__"], encoding="utf-8").read(), ns); ns["build"]()

1. opens blender/margo_src.blend (the model from build_margo.py, untouched);
2. reshapes the body to GMod female (ValveBiped) proportions and rest pose
   (fit_margo_gmod.py);
3. builds the full GMod female player skeleton - 56 bones of
   gmod_anims/female/commonbones.qci + 28 procedural helpers of
   proceduralbones_female.vrd (gmod_rig.py) - and skins the mesh to it;
4. imports the GMod animations: the female set (gmod_anims/female/src: idles,
   walk / run / crouch walk in 8 directions, cower) and the clips GMod shares
   between men and women (breath, jump, flinches: gmod_anims/src);
5. saves blender/margo.blend and exports characters/margo/margo.gltf.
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
import fit_yurchik_gmod  # noqa: E402
import fit_margo_gmod as F  # noqa: E402

importlib.reload(gmod_rig)
importlib.reload(fit_yurchik_gmod)
importlib.reload(F)

ROOT = os.path.dirname(HERE)
SRC_BLEND = os.path.join(HERE, "margo_src.blend")
OUT_BLEND = os.path.join(HERE, "margo.blend")
OUT_GLTF = os.path.join(ROOT, "characters", "margo", "margo.gltf")
SMD_F = os.path.join(gmod_rig.DATA, "female", "src")     # женский набор GMod
SMD_M = os.path.join(gmod_rig.DATA, "src")               # общие для всех (дыхание, прыжок, вздрагивания)
VB = gmod_rig.VB

DIRS = [("n", "N", 0), ("ne", "NE", -45), ("e", "E", -90), ("se", "SE", -135),
        ("s", "S", -180), ("sw", "SW", 135), ("w", "W", 90), ("nw", "NW", 45)]

# (action name, smd file, fps, options) - names follow the GMod sequences, same list as Yurchik
ANIMS = [
    ("idle_all_01", SMD_F, "Idle02", 30, {}),
    ("idle_all_02", SMD_F, "Idle03", 30, {}),
    ("idle_all_angry", SMD_F, "Idle_Angry", 25, {}),
    ("idle_all_scared", SMD_F, "Idle_scared", 25, {}),
    ("idle_all_cower", SMD_F, "cower", 30, {"frames_range": (30, 30)}),
    ("cidle_all", SMD_F, "crouch_idle", 20, {}),
    ("gmod_breath_layer", SMD_M, "breath", 25, {}),
    ("jump", SMD_M, "jump_c", 30, {}),
    ("jump_land", SMD_M, "jump_land", 30, {}),
]
for low, up, ang in DIRS:
    ANIMS.append(("walk_" + low, SMD_F, "Walk" + up, 30, {"locomotion": True, "rotateto": ang}))
for low, up, ang in DIRS:
    ANIMS.append(("run_" + low, SMD_F, "Run" + up, 30, {"locomotion": True, "rotateto": ang}))
for low, up, ang in DIRS:
    ANIMS.append(("cwalk_" + low, SMD_F, "Crouch_walk" + up, 30, {"locomotion": True, "rotateto": ang}))
for name, f in [("flinch_01", "flinch_01"), ("flinch_02", "flinch_02"), ("flinch_back_01", "back_01"),
                ("flinch_head_01", "head_01"), ("flinch_head_02", "head_02"),
                ("flinch_phys_01", "physics_01"), ("flinch_phys_02", "physics_02"),
                ("flinch_shoulder_l", "shoulder_left"), ("flinch_shoulder_r", "shoulder_right"),
                ("flinch_stomach_01", "stomach_01"), ("flinch_stomach_02", "stomach_02")]:
    ANIMS.append((name, SMD_M, f, 30, {}))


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


def _hand_tips():
    """Fingertip and thumb tip of Margo's left hand, from build_margo.py itself."""
    src = open(os.path.join(HERE, "build_margo.py"), encoding="utf-8").read()
    ns = {"YUR_ROOT": ROOT, "YUR_STAGE": "geo"}
    exec(compile(src[:src.rindex("\nresult = main()")], "build_margo.py", "exec"), ns)
    ns["setup_arm_globals"]()
    return ns["hand_tips"](1)


def open_source():
    """Step 0, a call of its own: after loading a file the same script run
    has no window context for operators."""
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)


def build():
    body = bpy.data.objects.get("MargoMesh")
    if body is None:
        raise RuntimeError("run open_source() first (separate call)")
    sc = bpy.context.scene
    sc.render.fps = 30
    coll = sc.collection
    sk = gmod_rig.Skeleton(female=True)

    # --- 1. fit Margo to GMod female proportions ---------------------------
    F.set_hand(*_hand_tips())
    A, ms, _ = F.fit_transforms(sk)
    mj = F.margo_joints()
    hands = {s: F.hand_points(s, False)[:2] for s in "LR"}
    ex = F.leaf_segments({"head": mj[VB + "Bip01_Head1"], "toeL": mj[VB + "Bip01_L_Toe0"],
                          "toeR": mj[VB + "Bip01_R_Toe0"]}, hands, F.HEAD_TOP)
    mfit = F.weight_rig("MargoFit", ms, ex, coll)
    filled_fit = _weights_from(mfit, body)
    # Эти же веса (кости названы как в GMod) — и окончательные: bone heat прямо по скелету GMod на этой сетке
    # не сходится (Blender: «failed to find solution» для всех костей). Пальцев у варежек нет — кисть целиком
    # на кости Hand, как у Сергея.
    saved = {v.index: [(body.vertex_groups[g.group].name, g.weight) for g in v.groups if g.weight > 0]
             for v in body.data.vertices}
    # для подгонки: голова, волосы, заколка, пирсинг и горло водолазки выше подбородка — жёстко с головой
    head_vg = body.vertex_groups.get(VB + "Bip01_Head1")
    hz = mj[VB + "Bip01_Head1"].z
    hair = {i for p in body.data.polygons if p.material_index == 1 for i in p.vertices}
    rigid = [v.index for v in body.data.vertices if (body.matrix_world @ v.co).z > hz + 0.005 or v.index in hair]
    for g in list(body.vertex_groups):
        if g is not head_vg:
            g.remove(rigid)
    head_vg.add(rigid, 1.0, "REPLACE")
    F.blend_apply(body, A)
    bpy.data.objects.remove(mfit)
    for vg in list(body.vertex_groups):
        body.vertex_groups.remove(vg)

    # --- 2. GMod weights ---------------------------------------------------
    segs = F.gmod_weight_segments(sk)
    vgs = {}
    for i, lst in saved.items():
        for name, wt in lst:
            if name not in vgs:
                vgs[name] = body.vertex_groups.new(name=name)
            vgs[name].add([i], wt, "REPLACE")
    for name in (VB + "Bip01_Head1", VB + "Bip01_Neck1"):
        if name not in vgs:
            vgs[name] = body.vertex_groups.new(name=name)
    filled = sum(1 for lst in saved.values() if not lst)
    # волосы — с головой; концы у плеч наполовину с шеей, чтобы при повороте головы не уходили в куртку
    zn = sk.world[VB + "Bip01_Neck1"].translation.z
    zh = sk.world[VB + "Bip01_Head1"].translation.z
    vgs = {g.name: g for g in body.vertex_groups}
    for i in hair:
        z = (body.matrix_world @ body.data.vertices[i].co).z
        t = max(0.0, min(1.0, (z - zn) / (zh - zn)))
        wh = 0.5 + 0.5 * t * t * (3 - 2 * t)
        for g in body.vertex_groups:
            g.remove([i])
        vgs[VB + "Bip01_Head1"].add([i], wh, "REPLACE")
        if wh < 1.0:
            vgs[VB + "Bip01_Neck1"].add([i], 1.0 - wh, "REPLACE")
    F.prune_arm_bleed(body, segs)
    F.add_helper_weights(body, sk, segs, max_influences=3)

    # --- 3. the real skeleton ---------------------------------------------
    rig, sk = gmod_rig.build_armature("MargoRig", coll, female=True)
    body.parent = rig
    body.matrix_parent_inverse.identity()
    m = body.modifiers.new("Armature", "ARMATURE")
    m.object = rig

    # --- 4. animations -----------------------------------------------------
    rig.animation_data_create()
    for name, folder, f, fps, opt in ANIMS:
        act = gmod_rig.build_action(rig, sk, os.path.join(folder, f + ".smd"), name, fps=fps, **opt)
        tr = rig.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, int(act.frame_range[0]), act)
        tr.mute = True
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, relative_remap=True)
    export()
    zs = [(body.matrix_world @ v.co).z for v in body.data.vertices]
    return {"height": round(max(zs), 3), "min_z": round(min(zs), 3), "bones": len(rig.data.bones),
            "helpers": len(sk.helpers), "clips": len(ANIMS), "unweighted_fit": filled_fit, "unweighted": filled}


def export():
    for o in bpy.context.selected_objects:
        o.select_set(False)
    rig = bpy.data.objects["MargoRig"]
    for o in (rig, bpy.data.objects["MargoMesh"]):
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
        export_keep_originals=True,
        export_skins=True,
        export_def_bones=False,      # every GMod bone, also forward / Anim_Attachment (as Yurchik)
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
