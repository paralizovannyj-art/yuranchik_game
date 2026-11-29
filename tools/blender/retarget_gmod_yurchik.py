# Перенос анимаций игрока Garry's Mod (SMD, скелет ValveBiped) на скелет Юрчика v3.
#
# Источник: https://github.com/robotboy655/gmod-animations — исходники SMD/QC анимаций игрока GMod.
#   Авторы: Maxime Lebled, Facepunch Studios LTD / Valve Software (см. assets/animations/gmod/CREDITS.txt).
#   Контент — CC BY-ND 3.0 и Source SDK EULA: только для локальной сборки, не для публикации.
# Цель:     скелет «Yurchik3» из tools/blender/yurchik_v3.blend — скелет GMod (ValveBiped), кости один к одному.
# Результат: assets/animations/gmod/yurchik_gmod.glb — модель + только эти анимации; Godot импортирует
#   файл как AnimationLibrary «gmod» (см. yurchik_gmod.glb.import), yurchik_anim.gd подключает её к модели.
#
# Как переносим: SMD читается прямо здесь (формат текстовый, Blender Source Tools не нужен), для каждого кадра
# считаются мировые матрицы костей ValveBiped. Скелет Юрчика — скелет GMod 1 в 1 (gmod_skeleton_1to1.py: те же
# имена, иерархия и оси костей, длины Kleiner × рост), поэтому мировой поворот каждой нашей кости — мировой
# поворот кости ValveBiped с тем же именем, без поправок. Начала костей — по цепочке костей Юрчика от родителя;
# помощники и кости без ключей стоят в покое относительно родителя.
# У ValveBiped и у Юрчика Z вверх, вперёд -Y, левый бок +X; единицы SMD — дюймы,
# смещение таза масштабируется по высоте таза.
# Ходьба, бег, присед, прыжок, стойки, слои и жесты собираются как в QC GMod (gmod_qc.py, build_qc() ниже).
# Root motion (LX LY в QC) у циклов вырезается: таз остаётся на месте, а скорость, с которой должен
# идти герой, чтобы опорная стопа не скользила, печатается в отчёте (foot_speed) и сохраняется
# в assets/animations/gmod/clips.json — её читает yurchik_anim.gd.
# Пальцы рук переносятся как в GMod; хват молотка правой кистью накладывает игра (yurchik_anim.gd, клип HoldMelee).
# Скрипт переименовывает объекты сцены для экспорта и не возвращает имена — в живом Blender после него File → Revert.
#
# Запуск (из корня проекта, Blender 5.2+):
#   git clone --depth 1 https://github.com/robotboy655/gmod-animations tools/blender/gmod-animations
#   blender -b tools/blender/yurchik_v3.blend --python tools/blender/retarget_gmod_yurchik.py
#   (другой путь к исходникам:  ... --python tools/blender/retarget_gmod_yurchik.py -- <путь>)
# yurchik_v3.blend не сохраняется — скрипт только читает скелет и пишет GLB.
import bpy, os, sys, json, math
from mathutils import Matrix, Vector, Quaternion, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), "..", ".."))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = os.path.abspath(ARGS[0]) if ARGS else os.path.join(ROOT, "tools", "blender", "gmod-animations")
OUT_DIR = os.path.join(ROOT, "assets", "animations", "gmod")
OUT = os.path.join(OUT_DIR, "yurchik_gmod.glb")
FPS = 30            # кадры клипов пересэмплируются в 30 к/с (как у остальных анимаций Юрчика)
INCH = 0.0254
VB = "ValveBiped.Bip01_"

# Скелет Юрчика — скелет GMod 1 в 1 (gmod_skeleton_1to1.py): оси и длины костей как у ValveBiped,
# поэтому мировой поворот каждой кости берётся из SMD без поправок.
FOOT = {"L": VB + "L_Foot", "R": VB + "R_Foot"}
TOE = {"L": VB + "L_Toe0", "R": VB + "R_Toe0"}
# Хват молотка правой кистью накладывает игра поверх (yurchik_anim.gd, клип HoldMelee) — как оружие в GMod.
# Ключи покоя кости Anim_Attachment_* и forward — их двигает родитель.

# имя в игре ← (файл SMD, fps источника, флаги). Флаги:
#   loop — зацикленный клип; inplace — убрать горизонтальное смещение таза (root motion);
#   ground — опустить/поднять клип целиком, чтобы самая низкая стопа стояла на земле;
#   frames=(a, b) — вырезка кадров источника.
# fps и вырезки — из gm_base_m.qci / gm_sequences.qci.
CLIPS = [
    # ---- базовый набор: стойка, присед, приземление. Ходьба, бег, присед на ходу, прыжок и стойки с молотком
    #      и кулаками собираются как в QC GMod — gmod_qc.py, build_qc() ниже
    ("Idle", "base_m/Idle02.smd", 30, {"loop", "ground"}),
    ("CrouchIdle", "base_m/crouch_idle.smd", 20, {"loop", "ground"}),
    ("JumpLand", "GMod/jump_land.smd", 60, {"inplace", "ground"}, (0, 40)),
    # ---- стойки
    ("IdleAngry", "base_m/Idle_Angry.smd", 25, {"loop", "ground"}),
    ("IdleScared", "base_m/Idle_scared.smd", 25, {"loop", "ground"}),
    ("IdleSubtle", "base_m/Idle_subtle.smd", 30, {"loop", "ground"}),
    ("FistsIdle", "GMod/fists_idle.smd", 30, {"loop", "ground"}),
    # поза одноручного оружия ближнего боя (монтировка в GMod, holdtype "melee"): из неё игра берёт хват
    # пальцев правой руки, пока в руке молоток (yurchik_anim.gd, GRIP_CLIP)
    ("HoldMelee", "9way_central/melee.smd", 30, {"ground"}, (0, 1)),
    ("Cower", "base_m/Cower.smd", 30, {"ground"}),
    ("RunPanicked", "base_m/Run_panicked.smd", 30, {"loop", "inplace", "ground"}),
    ("Swim", "GMod/swim_n.smd", 50, {"loop", "inplace"}),
    ("SwimIdle", "GMod/swim_c.smd", 40, {"loop"}),
    ("Sit", "GMod/sit_generic.smd", 30, {"loop"}),
    ("SitZen", "GMod/sit_zen.smd", 30, {"loop"}),
    # ---- удары и бросок
    ("FistsAttack", "GMod/fists_attack_01.smd", 30, {"ground"}),
    ("MeleeHit1", "GMod/meleeweapon_hit1.smd", 30, {"ground"}),
    ("MeleeHit2", "GMod/meleeweapon_hit2.smd", 30, {"ground"}),
    ("MeleeHit3", "GMod/meleeweapon_hit3.smd", 30, {"ground"}),
    ("Melee2Attack", "GMod/melee2_attack_01.smd", 45, {"ground"}),
    ("Shove", "GMod/MeleeAttack01.smd", 36, {"ground"}),
    ("PunchA", "GMod/FightPose_PunchA.smd", 30, {"ground"}),
    ("PunchB", "GMod/FightPose_PunchB.smd", 30, {"ground"}),
    ("FistBlock", "GMod/FightPose_block.smd", 30, {"ground"}),
    ("GrenadeThrow", "GMod/grenThrow.smd", 30, {"ground"}),
    ("ItemDrop", "GMod/grenDrop.smd", 30, {"ground"}),
    ("ItemPlace", "GMod/grenPlace.smd", 30, {"ground"}),
    ("ItemGive", "GMod/Heal.smd", 30, {"ground"}),
    # ---- получил удар (flinching)
    ("FlinchHead", "flinching/head_01.smd", 30, {"ground"}),
    ("FlinchHead2", "flinching/head_02.smd", 30, {"ground"}),
    ("FlinchStomach", "flinching/stomach_01.smd", 30, {"ground"}),
    ("FlinchStomach2", "flinching/stomach_02.smd", 30, {"ground"}),
    ("FlinchBack", "flinching/back_01.smd", 30, {"ground"}),
    ("FlinchShoulderL", "flinching/shoulder_left.smd", 30, {"ground"}),
    ("FlinchShoulderR", "flinching/shoulder_right.smd", 30, {"ground"}),
    ("Flinch1", "flinching/flinch_01.smd", 30, {"ground"}),
    ("Flinch2", "flinching/flinch_02.smd", 30, {"ground"}),
    # ---- смерть
    ("Death1", "GMod/death_01.smd", 30, set()),
    ("Death2", "GMod/death_02.smd", 30, set()),
    ("Death3", "GMod/death_03.smd", 30, set()),
    ("Death4", "GMod/death_04.smd", 34, set()),
    # ---- жесты и «таунты»
    ("Wave", "GMod/gesture_wave.smd", 32, {"ground"}),
    ("Agree", "GMod/gesture_agree.smd", 36, {"ground"}),
    ("Disagree", "GMod/gesture_disagree.smd", 30, {"ground"}),
    ("Bow", "GMod/gesture_bow.smd", 32, {"ground"}),
    ("Beckon", "GMod/gesture_comeon.smd", 30, {"ground"}),
    ("Salute", "GMod/gesture_salute.smd", 30, {"ground"}),
    ("SignalForward", "GMod/signal_forward.smd", 30, {"ground"}),
    ("SignalHalt", "GMod/signal_halt.smd", 25, {"ground"}),
    ("SignalGroup", "GMod/signal_group.smd", 30, {"ground"}),
    ("Cheer", "base_m/Cheer1.smd", 20, {"ground"}),
    ("Dance", "GMod/taunt_dance.smd", 32, {"ground"}),
    ("Laugh", "GMod/taunt_laugh.smd", 35, {"ground"}),
    ("Muscle", "GMod/taunt_muscle.smd", 35, {"ground"}),
    ("Robot", "GMod/taunt_robot.smd", 35, {"ground"}),
    ("Persistence", "GMod/taunt_persistence.smd", 30, {"ground"}),
    # ---- переходы
    ("StandToCrouch", "transitions/Stand_to_crouch.smd", 30, {"inplace", "ground"}),
    ("CrouchToStand", "transitions/Crouch_to_stand.smd", 30, {"inplace", "ground"}),
]


# ----------------------------------------------------------------------------- SMD
def find_file(rel):
    """Путь к SMD без учёта регистра (в репозитории имена записаны по-разному)."""
    d = SRC
    for part in rel.split("/"):
        names = {n.lower(): n for n in os.listdir(d)}
        if part.lower() not in names:
            raise FileNotFoundError(os.path.join(d, part))
        d = os.path.join(d, names[part.lower()])
    return d


SRC_PARENT = {}     # кость ValveBiped → родитель (из прочитанных SMD)


def fill_missing(frames, need, src_rest):
    """Кости, которых нет в SMD (например, Toe0 в melee2_attack_01), стоят в покое относительно родителя."""
    for fr in frames:
        for s in sorted(need - set(fr), key=lambda n: n.count("Toe")):
            p = SRC_PARENT.get(s)
            if p in fr:
                fr[s] = fr[p] @ src_rest[p].inverted() @ src_rest[s]
    return frames


def load_smd(path):
    """Читает SMD: возвращает список кадров {имя кости: мировая матрица (дюймы)}.
    Кость, которой нет в кадре, берётся из предыдущего кадра (так делает studiomdl)."""
    names, parent, frames = {}, {}, []
    mode, cur = None, None
    with open(path, encoding="latin-1") as fh:
        for ln in fh:
            t = ln.split()
            if not t:
                continue
            if t[0] in ("nodes", "skeleton", "triangles", "vertexanimation"):
                mode = t[0]
                continue
            if t[0] == "end":
                mode = None
                continue
            if mode == "nodes":
                q = ln.split('"')
                i = int(t[0])
                names[i] = q[1]
                parent[i] = int(q[2])
                if parent[i] >= 0:
                    SRC_PARENT[q[1]] = names[parent[i]]
            elif mode == "skeleton":
                if t[0] == "time":
                    cur = dict(frames[-1]) if frames else {}
                    frames.append(cur)
                    continue
                v = [float(x) for x in t[1:7]]
                cur[int(t[0])] = Matrix.Translation(v[:3]) @ Euler(v[3:6], 'XYZ').to_matrix().to_4x4()
    out = []
    for fr in frames:
        world = {}

        def get(i):
            if i not in world:
                m = fr.get(i, Matrix.Identity(4))
                world[i] = m if parent[i] < 0 else get(parent[i]) @ m
            return world[i]

        out.append({names[i]: get(i) for i in names})
    return out


def resample(frames, src_fps, span):
    """Кадры источника (с вырезкой span) → кадры в FPS с интерполяцией матриц."""
    if span:
        frames = frames[span[0]:span[1] + 1]
    n = len(frames)
    if n < 2:
        return frames
    length = (n - 1) / src_fps
    count = max(2, int(round(length * FPS)) + 1)
    out = []
    for i in range(count):
        x = min(i / FPS * src_fps, n - 1)
        a = int(math.floor(x))
        b = min(a + 1, n - 1)
        t = x - a
        fr = {}
        for k, ma in frames[a].items():
            mb = frames[b].get(k, ma)
            la, ra, _ = ma.decompose()
            lb, rb, _ = mb.decompose()
            fr[k] = Matrix.Translation(la.lerp(lb, t)) @ ra.slerp(rb, t).to_matrix().to_4x4()
        out.append(fr)
    return out


# ----------------------------------------------------------------------------- перенос
def pose_mats(dst, order, frames, flags, src_rest, hip_scale):
    """Кадры SMD → мировые матрицы костей Юрчика (метры). Повороты — как у костей Source, положения — по цепочке
    костей Юрчика, таз — смещение от покоя источника (без root motion у inplace)."""
    bones = dst.data.bones
    rest = {n: bones[n].matrix_local for n in order}
    pel = VB + "Pelvis"
    n_fr = len(frames)
    # root motion: линейный тренд горизонтального смещения таза между первым и последним кадром
    drift = Vector((0, 0, 0))
    if "inplace" in flags and n_fr > 1:
        d = (frames[-1][pel].translation - frames[0][pel].translation) * INCH * hip_scale
        drift = Vector((d.x, d.y, 0.0))
    root_speed = drift.length / ((n_fr - 1) / FPS) if n_fr > 1 else 0.0
    poses = []
    for i, fr in enumerate(frames):
        mats = {}
        for n in order:
            b = bones[n]
            s = n
            if s in fr:                       # 1 в 1: мировой поворот кости — как у кости Source в кадре
                sw = fr[s]
                rot = sw.to_quaternion()
            else:                             # помощники, кости без ключей — в покое относительно родителя
                rel = b.parent.matrix_local.inverted() @ b.matrix_local
                mats[n] = mats[b.parent.name] @ rel
                continue
            if b.parent is None:
                off = (sw.translation - src_rest[s].translation) * INCH * hip_scale
                if "inplace" in flags:
                    off -= drift * (i / (n_fr - 1))
                    if "loop" not in flags:   # разовый клип: и среднюю линию убираем
                        start = (frames[0][pel].translation - src_rest[pel].translation) * INCH * hip_scale
                        off -= Vector((start.x, start.y, 0.0))
                loc = rest[n].translation + off
            else:
                rel = b.parent.matrix_local.inverted() @ b.matrix_local
                loc = (mats[b.parent.name] @ rel).translation
            mats[n] = Matrix.Translation(loc) @ rot.to_matrix().to_4x4()
        poses.append(mats)
    return poses, drift, root_speed


def basis_of(dst, mats, n):
    b = dst.data.bones[n]
    if b.parent is None:
        return b.matrix_local.inverted() @ mats[n]
    rel = b.parent.matrix_local.inverted() @ b.matrix_local
    return rel.inverted() @ mats[b.parent.name].inverted() @ mats[n]


def push_track(dst, ac, name):
    dad = dst.animation_data
    tr = dad.nla_tracks.new()
    tr.name = name          # имя анимации в glTF / Godot
    tr.mute = True
    st = tr.strips.new(ac.name, 0, ac)
    st.name = name
    dad.action = None


def bake_clip(dst, order, name, frames, flags, q0, src_rest, hip_scale, ground_z, dur=None):
    bones = dst.data.bones
    n_fr = len(frames)
    poses, drift, root_speed = pose_mats(dst, order, frames, flags, src_rest, hip_scale)
    if dur:                   # клип сетки растянут под общий цикл — скорость по настоящей длине цикла
        root_speed = drift.length / dur
    TIP = {}
    for sd in "LR":
        t, f = bones[TOE[sd]].matrix_local, bones[FOOT[sd]].matrix_local
        tip = t.translation + (t.translation - f.translation).normalized() * 0.06
        TIP[sd] = t.inverted() @ tip

    def toe_tip(p, s):                 # кончик носка: продолжение «стопа → носок» на 6 см, в осях носка
        m = p[TOE[s]]
        return m @ TIP[s]

    def foot_point(p, s):  # самая низкая точка стопы — лодыжка, подушечка (начало Toe0) или кончик носка
        return min((p[FOOT[s]].translation.copy(), p[TOE[s]].translation.copy(), toe_tip(p, s)), key=lambda v: v.z)

    def foot_low(p, s):
        return foot_point(p, s).z

    # земля — по опорной стопе: медиана покадрового минимума обеих стоп. Глобальный минимум не годится:
    # в ходьбе GMod носок ноги в махе проходит ниже опорной стопы, и клип «повис» бы на 3 см
    lift = 0.0
    if "ground" in flags:
        lows = sorted(min(foot_low(p, "L"), foot_low(p, "R")) for p in poses)
        lift = ground_z - lows[len(lows) // 2]
    up = Matrix.Translation((0, 0, lift))

    dad = dst.animation_data
    ac = bpy.data.actions.new("Gm_" + name)
    dad.action = ac
    feet = {"L": [], "R": []}
    for i, mats in enumerate(poses):
        mats = {n: up @ m for n, m in mats.items()}
        for n in order:
            b = bones[n]
            pb = dst.pose.bones[n]
            loc, q, _ = basis_of(dst, mats, n).decompose()
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=i, group=n)
            if b.parent is None:
                pb.location = loc
                pb.keyframe_insert("location", frame=i, group=n)
        for f in feet:
            feet[f].append((foot_point(mats, f), mats[FOOT[f]].translation.copy(), toe_tip(mats, f)))

    # скорость опорной стопы (самая низкая точка у земли два кадра подряд): с ней должен идти герой
    # опора: точка стопы у земли (не выше уровня опорной стопы + 1.5 см) и не летит вперёд (не мах)
    fwd = drift.normalized() if drift.length > 1e-4 else Vector((0, -1, 0))  # куда идёт герой
    stance = ground_z if "ground" in flags else min(p[0].z for pts in feet.values() for p in pts)

    def planted(pts, j, k):
        if pts[j][k].z > stance + 0.015:
            return False
        a, b = pts[max(j - 1, 0)][k], pts[min(j + 1, n_fr - 1)][k]
        return (b.xy - a.xy).dot(fwd.xy) <= 0.0

    speeds = []
    for pts in feet.values():
        for j in range(n_fr - 1):
            if planted(pts, j, 0) and planted(pts, j + 1, 0):
                speeds.append((pts[j + 1][0].xy - pts[j][0].xy).length * FPS)
    speeds.sort()
    foot_speed = speeds[len(speeds) // 2] if speeds else 0.0
    # проскальзывание: вернуть движение вперёд со скоростью foot_speed (так клип играет в игре)
    # и посмотреть, на сколько пятка и носок уезжают, пока стоят на земле; худший отрезок, см
    slide = 0.0
    if "loop" in flags and "inplace" in flags and foot_speed > 0.1:
        for pts in feet.values():
            for k in (1, 2):                      # пятка, носок
                seg = []
                for j in range(n_fr + 1):
                    if j < n_fr and planted(pts, j, k):
                        seg.append(pts[j][k].xy + fwd.xy * foot_speed * (j / FPS))
                    elif seg:
                        if len(seg) > 2:
                            slide = max(slide, max((a - seg[0]).length for a in seg))
                        seg = []

    push_track(dst, ac, name)
    out = {"frames": n_fr, "len_s": round((n_fr - 1) / FPS, 3), "loop": "loop" in flags,
            "root_speed": round(root_speed, 3),
            "foot_speed": round(foot_speed, 3), "slide_cm": round(slide * 100, 1),
            "lift": round(lift, 3)}
    if dur:
        out["cycle_s"] = round(dur, 4)
    return out


def bake_delta(dst, order, name, frames, ref, w, src_rest, hip_scale, loop=False):
    """Слой-добавка (delta в QC): в клипе — поворот каждой кости относительно опорного кадра ref, умноженный
    на вес кости. В Godot его кладёт сверху узел Add2 / OneShot (MIX_MODE_ADD): поза · (покой⁻¹ · ключ)."""
    if len(frames) == 1:
        frames = frames * 2             # клип в один кадр — две одинаковые точки (длина 1/30 с)
    pa, _, _ = pose_mats(dst, order, frames, set(), src_rest, hip_scale)
    pr, _, _ = pose_mats(dst, order, [ref], set(), src_rest, hip_scale)
    b0 = {n: basis_of(dst, pr[0], n) for n in order}
    ac = bpy.data.actions.new("Gm_" + name)
    dst.animation_data.action = ac
    for i, mats in enumerate(pa):
        for n in order:
            pb = dst.pose.bones[n]
            b1 = basis_of(dst, mats, n)
            wb = w.get(n, 0.0)
            q = Quaternion().slerp((b0[n].inverted() @ b1).to_quaternion(), wb)
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=i, group=n)
            if dst.data.bones[n].parent is None:
                pb.location = (b1.translation - b0[n].translation) * wb
                pb.keyframe_insert("location", frame=i, group=n)
    push_track(dst, ac, name)
    return {"frames": len(pa), "len_s": round((len(pa) - 1) / FPS, 3), "loop": loop, "delta": True}


def main():
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.render.fps_base = 1.0
    dst = bpy.data.objects["Yurchik3"]
    if dst.matrix_world != Matrix.Identity(4):
        raise RuntimeError("Yurchik3 должен стоять в начале координат без поворота")

    # в памяти убираем чужие NLA-дорожки (UAL), чтобы в GLB попали только эти клипы; .blend не сохраняется
    dad = dst.animation_data or dst.animation_data_create()
    for tr in list(dad.nla_tracks):
        dad.nla_tracks.remove(tr)
    dad.action = None
    for pb in dst.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)

    order = [b.name for b in dst.data.bones]  # родители раньше детей
    bones = dst.data.bones
    src_rest = load_smd(find_file("GMod/reference.smd"))[0]

    def bdir(m):  # направление нашей кости (ось Y) в мире
        return (m.to_3x3() @ Vector((0, 1, 0))).normalized()

    q0 = None
    # тот же масштаб, что у скелета (рост Юрчика / рост Kleiner) — gmod_skeleton_1to1.py
    hip_scale = json.load(open(os.path.join(OUT_DIR, "helpers.json"), encoding="utf-8"))["scale"]
    # земля для стоп — как в rest-позе Юрчика
    def rest_tip(sd):
        t, f = bones[TOE[sd]].head_local, bones[FOOT[sd]].head_local
        return t + (t - f).normalized() * 0.06
    ground_z = min([bones[f].head_local.z for f in list(FOOT.values()) + list(TOE.values())] +
                   [rest_tip(sd).z for sd in "LR"])

    stats, missing = {}, []
    for name, rel, src_fps, flags, *rest in CLIPS:
        try:
            path = find_file(rel)
        except FileNotFoundError as e:
            missing.append(str(e))
            continue
        frames = resample(load_smd(path), src_fps, rest[0] if rest else None)
        need = {n for n in order if n in src_rest}
        fill_missing(frames, need, src_rest)
        if not need.issubset(frames[0]):
            missing.append(rel + ": нет костей " + ", ".join(sorted(need - set(frames[0]))))
            continue
        stats[name] = bake_clip(dst, order, name, frames, flags, q0, src_rest, hip_scale, ground_z)
        stats[name]["src"] = rel
    build_qc(dst, order, src_rest, hip_scale, ground_z, stats)
    return stats, missing


# ----------------------------------------------------------------------------- сборка как в QC GMod
# стойка → (поза стойки: файл, кадр; поза в приседе; центр ходьбы 9way_central; одноручное — NoLeftArm;
#           поза прыжка $MakeJump; слой прицела стоя / в приседе / в прыжке). Из gm_anims.qci:
#   normal — пустые руки (idle_all_01, walk_all, run_all_01, cidle_all, cwalk_all, jump_slam, слой body_rot_z)
#   melee  — молоток (idle_melee, walk_melee / run_melee / cwalk_melee — NoLeftArm, jump_melee, aimlayer_melee)
#   fist   — кулаки (idle_fist, walk_fist, run_fist, cidle_fist, cwalk_fist, jump_fist, aimlayer_dual)
HOLD = {
    "Melee": {"pose": ("9way_central/melee.smd", 0), "cpose": ("9way_central/melee_crouch.smd", 0), "central": "melee",
              "nla": True, "jump": ("9way_central/melee_crouch.smd", 0),
              "aim": ("AimMelee", "aimlayers/aimlayer_melee.smd"), "caim": ("AimMelee", None),
              "jaim": ("AimMelee", None)},
    "Fist": {"pose": ("GMod/fists_idle.smd", 0), "cpose": ("9way_central/fist_crouch.smd", 0), "central": "fist",
             "nla": False, "jump": ("GMod/fists_idle.smd", 0),
             "aim": ("AimDual", "aimlayers/aimlayer_dual.smd"), "caim": ("AimDualCrouch", "aimlayers/aimlayer_dual_crouch.smd"),
             "jaim": ("AimDual", None)},
}
REFERENCE = "humans_sdk/Male/Ragdoll_pose.smd"     # $sequence reference в player_male_anims_m_anm.qc


def build_qc(dst, order, src_rest, hip_scale, ground_z, stats):
    ns = dict(globals())
    ns["NEED"] = {n for n in order if n in src_rest}
    ns["SRC_REST"] = src_rest
    path = os.path.join(ROOT, "tools", "blender", "gmod_qc.py")
    exec(compile(open(path, encoding="utf-8").read(), path, "exec"), ns)
    meta = {"grids": {}, "aim": {}}

    def grid(name, g):
        n = min(ns["CYCLE_MAX"], max(len(fr) for fr, _ in g.values()))
        meta["grids"][name] = n
        for d, (fr, dur) in g.items():
            clip = "%s_%s" % (name, d)
            stats[clip] = bake_clip(dst, order, clip, ns["stretch"](fr, n), {"loop", "inplace", "ground"},
                                    None, src_rest, hip_scale, ground_z, dur=dur)

    def clip(name, fr, flags):
        stats[name] = bake_clip(dst, order, name, fr, flags, None, src_rest, hip_scale, ground_z)

    def delta(name, fr, ref, wl, loop=False):
        stats[name] = bake_delta(dst, order, name, fr, ref, ns["weights"](wl, src_rest), src_rest, hip_scale, loop)

    def aimlayer(name, rel, wl="AimLayerWL"):
        fr = load_smd(find_file(rel))
        fill_missing(fr, ns["NEED"], src_rest)
        meta["aim"][name] = ns["aim_angles"](fr)
        for i in range(9):
            delta("%s_%d" % (name, i), [fr[i]], fr[4], wl)

    ref = ns["pose"](REFERENCE, 0)
    jump_c, _ = ns["anim"]("GMod/jump_c.smd")
    # пустые руки
    for kind, name in (("walk", "Walk"), ("run", "Run"), ("cwalk", "CWalk")):
        grid(name, ns["grid_normal"](kind))
    clip("Jump", ns["jump"]("aimlayers/aimlayer_slam_crouch.smd", 4, jump_c, ref), {"inplace"})
    aimlayer("AimSlamCrouch", "aimlayers/aimlayer_slam_crouch.smd")
    lean = "humans_sdk/male_animations/body_poses_lean.smd"
    p0 = ns["pose"](lean, 0)
    delta("BodyRotZ_L", [ns["pose"](lean, 67)], p0, "fullspinenohead")
    delta("BodyRotZ_R", [ns["pose"](lean, 58)], p0, "fullspinenohead")
    meta["aim"]["BodyRotZ"] = {"yaw_left": 60.0, "yaw_right": -60.0}
    # голова (head_rot_z: head_yaw 75…−75, head_rot_y: head_pitch 60…−60), weightlist upperspine
    for nm, f in (("HeadRotZ_L", 106), ("HeadRotZ_R", 104), ("HeadRotY_Dn", 101), ("HeadRotY_Up", 102)):
        delta(nm, [ns["pose"](lean, f)], p0, "upperspine")
    meta["aim"]["HeadRot"] = {"yaw_left": 75.0, "yaw_right": -75.0, "pitch_down": 60.0, "pitch_up": -60.0}
    # молоток и кулаки
    for h, H in HOLD.items():
        p = ns["pose"](*H["pose"])
        cp = ns["pose"](*H["cpose"])
        if h == "Fist":
            fr, _ = ns["anim"]("GMod/fists_idle.smd")      # idle_fist — клип целиком
            clip("Idle" + h, fr, {"loop", "ground"})
        else:
            clip("Idle" + h, ns["still"](p)[0], {"loop", "ground"})
        clip("CIdle" + h, ns["still"](cp)[0], {"loop", "ground"})
        for kind, nm in (("walk", "Walk"), ("run", "Run"), ("cwalk", "CWalk")):
            pr, pf = H["cpose"] if kind == "cwalk" else H["pose"]
            grid(nm + h, ns["grid_hold"](kind, pr, pf, H["central"], H["nla"]))
        clip("Jump" + h, ns["jump"](H["jump"][0], H["jump"][1], jump_c, ref), {"inplace"})
        for key in ("aim", "caim"):
            if H[key][1]:
                aimlayer(*H[key])
    # слои (gm_sequences.qci): дыхание, «живая» стойка, кулаки
    fr, _ = ns["anim"]("GMod/breath.smd", 25)
    delta("LayerBreath", fr, ref, "75percent", True)
    fr, _ = ns["anim"]("base_m/Idle02.smd")
    delta("LayerIdle", fr, fr[0], "AllBones", True)
    fr, _ = ns["anim"]("base_m/Idle03.smd")
    delta("LayerIdleAlt", fr, fr[0], "AllBones", True)
    fr, _ = ns["anim"]("GMod/fists_idle.smd")
    delta("LayerFistRt", fr, fr[0], "AimlayerWorldSpaceBlend", True)
    delta("LayerFistWeak", fr, fr[0], "50percent", True)
    # жесты удара: range_melee ($MakeRange, NoFeet) и range_fists_r / _l (три высоты по aim_pitch −45…45)
    fr, _ = ns["anim"]("Player/HL2DM_MeleeAttack.smd", 36)
    delta("GestureMelee", fr, fr[0], "NoFeet")
    for side, base, fps in (("R", "FightPose_PunchA", 50), ("L", "FightPose_PunchB", 60)):
        for sfx, h in (("_Upper", "Up"), ("", "Mid"), ("_Lower", "Lo")):
            fr, _ = ns["anim"]("GMod/%s%s.smd" % (base, sfx), fps)
            delta("GestureFist%s_%s" % (side, h), fr, fr[0], "UpperBodyBlend")
    # приземление: jump_land — тоже добавка (gm_sequences.qci: subtract a_jump_land 40, fps 60, ACT_LAND)
    fr, _ = ns["anim"]("GMod/jump_land.smd", 60)
    delta("GestureLand", fr, fr[min(round(40 * FPS / 60), len(fr) - 1)], "AllBones")   # кадр 40 при 60 к/с
    stats["_meta"] = meta


def export():
    sc = bpy.context.scene
    arm = bpy.data.objects["Yurchik3"]
    body = bpy.data.objects["Yurchik3Mesh"]
    for o in sc.objects:
        o.select_set(o in (arm, body))
    bpy.context.view_layer.objects.active = arm
    # те же имена узлов, что в assets/models/characters/yurchik.gltf — пути дорожек анимаций совпадают
    for o, n in ((arm, "Yurchik"), (body, "YurchikMesh")):
        o.name = n
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUT, use_selection=True, use_active_scene=True, export_format='GLB',
        export_apply=False, export_skins=True, export_materials='NONE', export_image_format='NONE',
        export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True,
        export_frame_step=1, export_optimize_animation_size=True, export_anim_single_armature=True,
        export_def_bones=False, export_reset_pose_bones=True, export_bake_animation=False)


stats, missing = main()
export()
with open(os.path.join(OUT_DIR, "clips.json"), "w", encoding="utf-8") as fh:
    json.dump(stats, fh, ensure_ascii=False, indent=1, sort_keys=True)
print("RETARGET" + json.dumps({"clips": stats, "missing": missing}, ensure_ascii=False))
