# -*- coding: utf-8 -*-
# Сборка анимаций игрока так же, как их собирает GMod (QC-файлы gmod-animations, компилятор studiomdl).
# Подключается из retarget_gmod_yurchik.py (exec в его пространство имён: нужны load_smd, find_file,
# fill_missing, resample, SRC_PARENT, FPS). Работает на кадрах SMD: {кость: мировая матрица, дюймы}.
#
# Что повторяем из QC:
#   $weightlist           — веса костей; кость без своей строки берёт вес родителя (gm_weightlists.qci)
#   worldspaceblend       — кости с весом w доворачиваются к МИРОВОМУ повороту позы стойки (руки держат
#                           оружие ровно, пока ноги идут): локальный поворот = slerp(свой, нужный, w)
#   subtract              — слой-добавка: поворот кадра относительно опорного кадра, умноженный на вес
#   $MakeWalk/Run/CWalk   — 9 клипов сетки 3×3 (move_x — вперёд/назад, move_y — вправо/влево), центр — стойка
#   $MakeIdle/CIdle       — один кадр позы стойки, 30 кадров
#   $MakeJump             — jump_c, верх тела — поза стойки (UpperBodyBlend), сверху дельта прыжка
#   слои: дыхание (gmod_breath_layer), idle_layer, idle_fist_layer, слои прицела aimlayer_*, body_rot_z,
#   жесты удара range_melee / range_fists_r / range_fists_l
import re
from mathutils import Matrix, Quaternion, Vector

# стойки (holdtype) GMod, которые нужны игре: пустые руки, молоток (одноручное ближнего боя), кулаки
DIRS = ("SW", "S", "SE", "W", "C", "E", "NW", "N", "NE")   # порядок сетки в QC: move_x −1/0/+1, внутри move_y −1/0/+1
CYCLE_MAX = 60       # кадров в клипе сетки не больше (центр «стойка» у пустых рук — 9 с, его ужимаем)


def _strip(t):
    return re.sub(r"//[^\n]*", "", t)


def parse_weightlists():
    wl = {}
    for rel in ("gm_weightlists.qci", "Player/body_poses_lean.qci"):
        t = _strip(open(find_file(rel), encoding="latin-1").read())
        for m in re.finditer(r'\$weightlist\s+"?([\w.]+)"?\s*(\{[^}]*\}|(?:\s*"[^"]+"\s+-?[\d.]+)+)', t, re.I):
            wl[m.group(1).lower()] = {b.lower(): float(w) for b, w in re.findall(r'"([^"]+)"\s+(-?[\d.]+)', m.group(2))}
    return wl


WL = parse_weightlists()


def weights(name, bones):
    """Вес каждой кости по weightlist: своя строка или вес ближайшего предка из списка."""
    lst = WL[name.lower()]
    out = {}

    def get(b):
        if b not in out:
            if b.lower() in lst:
                out[b] = lst[b.lower()]
            else:
                p = SRC_PARENT.get(b)
                out[b] = get(p) if p else 0.0
        return out[b]
    for b in bones:
        get(b)
    return out


def depth(b):
    d = 0
    while b in SRC_PARENT:
        b = SRC_PARENT[b]
        d += 1
    return d


def mix(fa, fb, t):
    fr = {}
    for k, ma in fa.items():
        mb = fb.get(k, ma)
        la, ra, _ = ma.decompose()
        lb, rb, _ = mb.decompose()
        fr[k] = Matrix.Translation(la.lerp(lb, t)) @ ra.slerp(rb, t).to_matrix().to_4x4()
    return fr


def stretch(frames, n):
    """Тот же цикл в n кадрах (в Source все клипы сетки играют по общей фазе 0..1)."""
    m = len(frames)
    if m == n:
        return frames
    if m == 1:
        return [frames[0]] * n
    out = []
    for i in range(n):
        x = i * (m - 1) / (n - 1)
        a = int(x)
        b = min(a + 1, m - 1)
        out.append(mix(frames[a], frames[b], x - a))
    return out


def wsblend(frames, pose, w):
    """worldspaceblend: кость с весом w тянется к мировому повороту позы (через уже посчитанного родителя)."""
    order = sorted(frames[0], key=depth)
    out = []
    for fr in frames:
        new = {}
        for b in order:
            wb = w.get(b, 0.0)
            p = SRC_PARENT.get(b)
            if p is None or p not in fr:
                if wb > 0.0 and b in pose:
                    q = fr[b].to_quaternion().slerp(pose[b].to_quaternion(), wb)
                    new[b] = Matrix.Translation(fr[b].translation) @ q.to_matrix().to_4x4()
                else:
                    new[b] = fr[b]
                continue
            sl = fr[p].inverted() @ fr[b]
            if wb <= 0.0 or b not in pose:
                new[b] = new[p] @ sl
                continue
            tl = new[p].inverted() @ pose[b]
            q = sl.to_quaternion().slerp(tl.to_quaternion(), wb)
            new[b] = new[p] @ Matrix.Translation(sl.translation) @ q.to_matrix().to_4x4()
        out.append(new)
    return out


def anim(rel, fps=30, span=None):
    """Клип SMD → кадры в FPS и его длина цикла, с."""
    fr = load_smd(find_file(rel))
    fill_missing(fr, NEED, SRC_REST)
    n = len(fr) if not span else span[1] - span[0] + 1
    return resample(fr, fps, span), max(n - 1, 1) / fps


def pose(rel, frame):
    fr = load_smd(find_file(rel))
    fill_missing(fr, NEED, SRC_REST)
    return fr[frame]


def still(p, numframes=30):
    return [p] * numframes, (numframes - 1) / 30.0


# --------------------------------------------------------------------------- сетки 3×3 (gm_base_m, macro_movement_m)
def grid_normal(kind):
    """walk_all / run_all_01 / cwalk_all — чистые клипы, центр — стойка."""
    src = {"walk": "base_m/walk%s.smd", "run": "base_m/run%s.smd", "cwalk": "base_m/crouch_walk%s.smd"}[kind]
    out = {}
    for d in DIRS:
        if d == "C":
            out[d] = anim("base_m/crouch_idle.smd") if kind == "cwalk" else anim("base_m/Idle02.smd")
        else:
            out[d] = anim(src % d)
    return out


# кинды макросов: какой weightlist у направлений и какой центр
MOVE_WL = {("walk", False): "AimlayerWorldSpaceBlend", ("walk", True): "MakeWalkNoLeftArm",
           ("run", False): "AimlayerWorldSpaceBlend", ("run", True): "MakeRunNoLeftArm",
           ("cwalk", False): "AimlayerWorldSpaceBlend", ("cwalk", True): "MakeCrouchWalkNoLeftArm"}


def grid_hold(kind, pose_rel, pose_frame, central, no_left_arm):
    """$MakeWalk / $MakeRun / $MakeCWalk (и NoLeftArm): направления — клипы base_m с верхом из позы стойки."""
    p = pose(pose_rel, pose_frame)
    w = weights(MOVE_WL[(kind, no_left_arm)], SRC_REST)
    src = {"walk": "base_m/walk%s.smd", "run": "base_m/run%s.smd", "cwalk": "base_m/crouch_walk%s.smd"}[kind]
    out = {}
    for d in DIRS:
        if d != "C":
            fr, dur = anim(src % d)
            out[d] = (wsblend(fr, p, w), dur)
    if kind == "walk":        # центр — поза 9way_central, только кисти — из позы (HandsOnly)
        fr, dur = anim("9way_central/%s.smd" % central)
        fr = stretch(fr, 30)
        out["C"] = (wsblend(fr, p, weights("HandsOnly", SRC_REST)), 29 / 30.0)
    elif kind == "run":       # центр — run_center, верх — из позы
        fr, dur = anim("base_m/run_center.smd")
        out["C"] = (wsblend(fr, p, weights("AimlayerWorldSpaceBlend", SRC_REST)), dur)
    else:                     # присед: центр — сама поза
        out["C"] = still(p)
    return out


# --------------------------------------------------------------------------- прыжок ($MakeJump)
def jump(pose_rel, pose_frame, jump_frames, ref):
    p = pose(pose_rel, pose_frame)
    fr = wsblend(jump_frames, p, weights("UpperBodyBlend", SRC_REST))
    return add_delta(fr, jump_frames, ref, weights("jump_delta", SRC_REST))


def local(fr, b):
    p = SRC_PARENT.get(b)
    return fr[b] if p is None or p not in fr else fr[p].inverted() @ fr[b]


def add_delta(base, frames, ref, w):
    """Сверху слой-добавку (frames − ref) с весами w, в локальных осях костей: base · δ^w."""
    order = sorted(base[0], key=depth)
    out = []
    for i, fb in enumerate(base):
        fa = frames[min(i, len(frames) - 1)]
        new = {}
        for b in order:
            p = SRC_PARENT.get(b)
            lb = local(fb, b)
            wb = w.get(b, 0.0)
            if wb > 0.0 and b in fa and b in ref:
                d = local(ref, b).to_quaternion().inverted() @ local(fa, b).to_quaternion()
                q = lb.to_quaternion() @ Quaternion().slerp(d, wb)
                lb = Matrix.Translation(lb.translation) @ q.to_matrix().to_4x4()
            new[b] = lb if p is None or p not in fb else new[p] @ lb
        out.append(new)
    return out


# --------------------------------------------------------------------------- прицел (calcblend по anim_attachment_RH)
def aim_angles(frames):
    """Поворот кисти (ось X кости R_Hand — куда смотрит оружие) в кадрах слоя прицела: рыск и тангаж, °.
    Значения — относительно нейтрального кадра 4; рыск > 0 — влево, тангаж > 0 — вниз (как в Source)."""
    import math
    out = []
    for fr in frames:
        d = fr[VB + "R_Hand"].to_3x3() @ Vector((1, 0, 0))
        out.append((math.degrees(math.atan2(d.y, d.x)), math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))))
    y0, p0 = out[4]
    rel = [(((y - y0 + 180) % 360) - 180, p - p0) for y, p in out]
    return {"yaw_left": round(rel[3][0], 2), "yaw_right": round(rel[5][0], 2),
            "pitch_down": round(rel[1][1], 2), "pitch_up": round(rel[7][1], 2)}
