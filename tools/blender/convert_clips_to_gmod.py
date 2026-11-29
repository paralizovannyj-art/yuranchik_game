# -*- coding: utf-8 -*-
# Перенос готовых клипов Юрчика со старого скелета (15 костей + пальцы) на скелет Garry's Mod (ValveBiped).
#
# Какие клипы: свои, поставленные вручную/скриптами на старом скелете —
#   assets/animations/sit/yurchik_sit.glb       (ChairSit, DeskMouse*, DeskClick, DeskTap*, PowerReach — build_chair_sit.py)
#   assets/animations/window/yurchik_window.glb (WindowOpen — build_window_open.py)
#   Interact, Throw из старого yurchik.gltf (retarget_ual_yurchik.py)
# Клипы GMod так не переносятся — их заново собирает retarget_gmod_yurchik.py прямо на скелет GMod.
#
# Как: старый GLB импортируется во временную сцену, для каждого кадра берётся положение каждой старой кости
# в пространстве арматуры. У скелета GMod те же кости (таз, нижний позвонок, голова, руки, ноги, пальцы)
# стоят и смотрят точно как старые, поэтому их мировое положение просто повторяется:
#   новая = старая_в_кадре · (rest импортированной)⁻¹ · rest новой.
# Новые кости (Spine1, Spine2, Spine4, Neck1, ключицы, Toe0) стоят в покое относительно родителя —
# вместе это ровно то же движение, что было (ничего не перепостановлено).
# Кисть и пальцы с 2026-11-28 — как у модели GMod (gmod_hands_yurchik.py), их кости стоят иначе: они
# повторяют оси старых костей (направление фаланги + нормаль ладони), см. hand_q0.
# Руки с того же дня длиной как у GMod (gmod_arms_yurchik.py): у всех костей, кроме корня, берётся только
# поворот, а начало кости — от родителя по новому покою (chain_head), так суставы не разъезжаются.
# yurchik.gltf (модель + Interact, Throw, HammerGrip) пишет export_model. Молотка в модели с 2026-11-28 нет:
# в руку его вешает игра (yurchik_anim.gd, предмет item_hammer.gltf).
#
# Запуск в живом Blender (Blender MCP), открыт tools/blender/yurchik_v3.blend (Юрчик уже на скелете GMod):
#   ns = {"YUR_ROOT": r"<проект>", "YUR_SRC": {...}}; exec(open(r"<проект>\tools\blender\convert_clips_to_gmod.py", encoding="utf-8").read(), ns)
# YUR_SRC — откуда брать старые файлы (по умолчанию — из git: старые версии лежат в истории, см. GMOD_ANIMATIONS.md).
import bpy, os, re
from mathutils import Matrix

ROOT = globals().get("YUR_ROOT", r"C:\Users\mrs\Documents\yuranchik_game")
VB = "ValveBiped.Bip01_"
VB_FINGER = {"Thumb": "0", "Index": "1", "Middle": "2", "Ring": "3", "Pinky": "4"}


def vb_name(n):
    if n in ("Pelvis", "Spine"):
        return VB + n
    if n == "Head":
        return VB + "Head1"
    base = n.rstrip("0123456789"); s = n[len(base):]
    side, base = base[-1], base[:-1]
    if base in VB_FINGER:
        return VB + side + "_Finger" + VB_FINGER[base] + ("" if s == "1" else str(int(s) - 1))
    return VB + side + "_" + {"Shin": "Calf"}.get(base, base)


HAND_RE = re.compile(r"_(L|R)_(Hand|Finger)")


def palm_normal(head, side):
    """Нормаль ладони по костяшкам (как в retarget_gmod_yurchik.py)."""
    p = VB + side + "_"
    return (head(p + "Finger1") - head(p + "Finger4")).cross(head(p + "Finger2") - head(p + "Hand")).normalized()


def frame(d, n):
    x = d.normalized()
    z = (n - x * n.dot(x)).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


def dst_dir(head, n):
    """Направление кости кисти/пальца на скелете GMod по началам костей (оси костей — оси Source, хвост кости
    Blender вдоль кости не смотрит, см. gmod_skeleton_1to1.py)."""
    side = n[len(VB)]
    if n.endswith("_Hand"):
        return head(VB + side + "_Finger2") - head(n)
    if n[-2] == "r":                                   # FingerN — основная фаланга
        return head(n + "1") - head(n)
    if n[-1] == "1":
        return head(n[:-1] + "2") - head(n)
    return head(n) - head(n[:-1] + "1")              # кончик — как средняя фаланга


def hand_q0(src, dst, mapped):
    """С 2026-11-28 кисти и пальцы — как у модели GMod (gmod_hands_yurchik.py): кости пальцев стоят и смотрят
    иначе, чем старые. Кость кисти/пальца повторяет не поворот старой кости, а её оси: направление кости и
    нормаль ладони. q0[новая] — поворот от осей новой кости в покое к осям старой."""
    q0 = {}
    sb, db = src.data.bones, dst.data.bones
    sh = lambda n: sb[mapped[n]].head_local
    dh = lambda n: db[n].head_local
    for n in mapped:
        if not HAND_RE.search(n):
            continue
        side = n[len(VB)]
        o = mapped[n]
        fs = frame(sb[o].tail_local - sb[o].head_local, palm_normal(sh, side))
        fd = frame(dst_dir(dh, n), palm_normal(dh, side))
        q0[n] = fs @ fd.inverted()
    return q0


def import_old(path):
    """Импорт старого GLB во временную сцену: (сцена, арматура, {имя клипа: action})."""
    sc = bpy.data.scenes.new("ClipConvertTmp")
    sc.render.fps = 30; sc.render.fps_base = 1.0
    bpy.context.window.scene = sc
    before = set(bpy.data.objects); acts0 = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == 'ARMATURE')
    clips = {}
    ad = arm.animation_data
    if ad:
        for tr in ad.nla_tracks:
            for st in tr.strips:
                clips[tr.name] = st.action
        if ad.action and not clips:
            clips[ad.action.name] = ad.action
    for a in bpy.data.actions:
        if a not in acts0 and a not in clips.values():
            clips.setdefault(a.name, a)
    return sc, arm, new, clips


def bake(dst, src, act):
    """Клип act старой арматуры src → новый action на dst (скелет GMod). Возвращает action."""
    sc_src = bpy.context.window.scene
    ad = src.animation_data or src.animation_data_create()
    for tr in ad.nla_tracks:
        tr.mute = True
    ad.action = act
    if hasattr(ad, "action_slot") and act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = (int(round(x)) for x in act.frame_range)
    rest_imp = {b.name: b.matrix_local.copy() for b in src.data.bones}
    bones = dst.data.bones
    rest_new = {b.name: b.matrix_local.copy() for b in bones}
    mapped = {vb_name(n): n for n in rest_imp}
    missing = [n for n in mapped if n not in rest_new]
    assert not missing, missing
    q0 = hand_q0(src, dst, mapped)
    frames = []
    for f in range(f0, f1 + 1):
        sc_src.frame_set(f)
        frames.append({n: src.pose.bones[n].matrix.copy() for n in rest_imp})
    ad.action = None
    out = bpy.data.actions.new("Gm_" + act.name)
    dad = dst.animation_data or dst.animation_data_create()
    dad.action = out
    for pb in dst.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    order = [b.name for b in bones]                    # родители раньше детей
    for i, fr in enumerate(frames):
        world = {}

        def chain_head(n, b, m):
            """Начало кости — от родителя по новому покою (руки с 2026-11-28 длиной как в GMod, старые суставы
            стоят иначе); у корня — как в старом клипе."""
            if b.parent is None:
                return m.translation
            rel = rest_new[b.parent.name].inverted() @ rest_new[n]
            return (world[b.parent.name] @ rel).translation
        for n in order:
            b = bones[n]
            if n in q0:
                o = mapped[n]
                rot = (fr[o].to_3x3() @ rest_imp[o].to_3x3().inverted() @ q0[n] @ rest_new[n].to_3x3()).to_4x4()
                world[n] = Matrix.Translation(chain_head(n, b, fr[o] @ rest_imp[o].inverted() @ rest_new[n])) @ rot
            elif n in mapped:
                o = mapped[n]
                m = fr[o] @ rest_imp[o].inverted() @ rest_new[n]
                world[n] = Matrix.Translation(chain_head(n, b, m)) @ m.to_3x3().to_4x4()
            else:
                world[n] = world[b.parent.name] @ rest_new[b.parent.name].inverted() @ rest_new[n]
            if b.parent is None:
                basis = rest_new[n].inverted() @ world[n]
            else:
                rel = rest_new[b.parent.name].inverted() @ rest_new[n]
                basis = rel.inverted() @ world[b.parent.name].inverted() @ world[n]
            loc, q, _ = basis.decompose()
            pb = dst.pose.bones[n]
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f0 + i, group=n)
            pb.location = loc
            pb.keyframe_insert("location", frame=f0 + i, group=n)
    dad.action = None
    return out, (f0, f1)


def export(sc, arm, body, path, single=False):
    for o in sc.objects:
        o.select_set(o in (arm, body))
    bpy.context.view_layer.objects.active = arm
    keep = {o: o.name for o in (arm, body)}
    for o, n in ((arm, "Yurchik"), (body, "YurchikMesh")):
        o.name = n
    try:
        bpy.ops.export_scene.gltf(
            filepath=path, use_selection=True, use_active_scene=True, export_format='GLB',
            export_apply=False, export_skins=True, export_materials='NONE', export_image_format='NONE',
            export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
            export_frame_step=1, export_optimize_animation_size=True, export_anim_single_armature=True,
            export_def_bones=False, export_reset_pose_bones=True, export_bake_animation=False)
    finally:
        for o, n in keep.items():
            o.name = n


def export_model(sc, arm, body, path, extra=()):
    """assets/models/characters/yurchik.gltf: модель + свои клипы (NLA-дорожки) + extra — действия вроде
    HammerGrip (поза хвата молотка, gmod_hands_yurchik.py), их кладём дорожками с тем же именем."""
    dad = arm.animation_data or arm.animation_data_create()
    for name in extra:
        act = bpy.data.actions[name]
        tr = dad.nla_tracks.new(); tr.name = name; tr.mute = True
        st = tr.strips.new(name, int(act.frame_range[0]), act); st.name = name
    for o in sc.objects:
        o.select_set(o in (arm, body))
    bpy.context.view_layer.objects.active = arm
    keep = {o: o.name for o in (arm, body)}
    for o, n in ((arm, "Yurchik"), (body, "YurchikMesh")):
        o.name = n
    try:
        bpy.ops.export_scene.gltf(
            filepath=path, use_selection=True, use_active_scene=True, export_format='GLTF_SEPARATE',
            export_keep_originals=True, export_apply=False, export_skins=True,
            export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
            export_frame_step=1, export_optimize_animation_size=True, export_anim_single_armature=True,
            export_def_bones=False, export_reset_pose_bones=True, export_bake_animation=False)
    finally:
        for o, n in keep.items():
            o.name = n


def convert(src_path, out_path=None, order=None):
    """Перенести все клипы src_path на скелет GMod. out_path=None — только положить NLA-дорожки (для yurchik.gltf)."""
    main = bpy.data.scenes["Yurchik3"]
    dst = main.objects["Yurchik3"]
    tmp, src, new, clips = import_old(src_path)
    names = order or list(clips)
    made = []
    try:
        for name in names:
            act, rng = bake(dst, src, clips[name])
            made.append((name, act, rng))
    finally:
        for o in new:
            bpy.data.objects.remove(o, do_unlink=True)
        for a in clips.values():
            if a.users == 0:
                bpy.data.actions.remove(a)
        bpy.context.window.scene = main
        bpy.data.scenes.remove(tmp)
    dad = dst.animation_data or dst.animation_data_create()
    for tr in list(dad.nla_tracks):
        dad.nla_tracks.remove(tr)
    for name, act, (f0, f1) in made:
        tr = dad.nla_tracks.new(); tr.name = name; tr.mute = True
        st = tr.strips.new(act.name, f0, act); st.name = name
    dad.action = None
    for pb in dst.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
    info = {n: rng for n, _, rng in made}
    if out_path:
        export(main, dst, main.objects["Yurchik3Mesh"], out_path)
        clear_nla(dst)
    return info


def clear_nla(dst):
    dad = dst.animation_data
    if not dad:
        return
    for tr in list(dad.nla_tracks):
        dad.nla_tracks.remove(tr)
    for a in list(bpy.data.actions):
        if a.users == 0 and a.name.startswith("Gm_"):
            bpy.data.actions.remove(a)
