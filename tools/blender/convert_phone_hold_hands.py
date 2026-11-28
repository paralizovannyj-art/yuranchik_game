# -*- coding: utf-8 -*-
"""Хват телефона (assets/models/props/phone_hold.json) — на новые кости пальцев, без нового решения позы.

Зачем: 2026-11-28 кисти Юрчика стали как у модели GMod (gmod_hands_yurchik.py), кости пальцев стоят иначе.
Решатель позы (pose_phone_hold.py) написан под старый скелет, поэтому готовая поза просто переводится:
каждая новая кость повторяет оси старой — направление фаланги и нормаль ладони.

В JSON — глобальные повороты костей в осях телефона (Godot). Покой костей берётся из двух yurchik.gltf
(старого — из git, и нового): глобальный покой узла в glTF — то же, что глобальный покой кости в Godot.
    rot_new = rot_old · Cor,   Cor = G_old⁻¹ · F_old · F_new⁻¹ · G_new
G — поворот кости в покое, F — оси (X — вдоль фаланги, Z — нормаль ладони), обе в осях glTF.

Запуск (обычный Python с numpy):
    git show 37a8d8f:assets/models/characters/yurchik.gltf > old.gltf
    python tools/blender/convert_phone_hold_hands.py old.gltf assets/models/characters/yurchik.gltf \
        <старый phone_hold.json> assets/models/props/phone_hold.json
"""
import json
import sys

import numpy as np

VB = "ValveBiped.Bip01_R_"
HAND = [VB + "Hand"] + [VB + "Finger" + f + s for f in "01234" for s in ("", "1", "2")]


def q2m(q):
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def m2q(m):
    t = np.trace(m)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2
        return [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s]
    i = int(np.argmax(np.diag(m)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = np.sqrt(1.0 + m[i, i] - m[j, j] - m[k, k]) * 2
    q = [0.0] * 4
    q[i] = 0.25 * s
    q[j] = (m[j, i] + m[i, j]) / s
    q[k] = (m[k, i] + m[i, k]) / s
    q[3] = (m[k, j] - m[j, k]) / s
    return q


def rests(path):
    """Глобальный покой узлов glTF: {имя: (поворот 3×3, начало)}."""
    g = json.load(open(path, encoding="utf-8"))
    nodes = g["nodes"]
    parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    memo = {}

    def world(i):
        if i in memo:
            return memo[i]
        n = nodes[i]
        r = q2m(n.get("rotation", [0, 0, 0, 1]))
        s = np.diag(n.get("scale", [1, 1, 1]))
        m = np.eye(4)
        m[:3, :3] = r @ s
        m[:3, 3] = n.get("translation", [0, 0, 0])
        if i in parent:
            m = world(parent[i]) @ m
        memo[i] = m
        return m

    out = {}
    for i, n in enumerate(nodes):
        if n.get("name") in HAND:
            m = world(i)
            r = m[:3, :3]
            r = r / np.linalg.norm(r, axis=0)
            out[n["name"]] = (r, m[:3, 3].copy())
    return out


def frames(rest):
    p = lambda n: rest[VB + n][1]
    nrm = np.cross(p("Finger1") - p("Finger4"), p("Finger2") - p("Hand"))
    nrm /= np.linalg.norm(nrm)
    out = {}
    for n in HAND:
        if n.endswith("Hand"):
            d = p("Finger2") - p("Hand")
        elif n[-1] == "2" and n[-2] != "r":            # кончик: от средней фаланги
            d = rest[n][1] - rest[n[:-1] + "1"][1]
        elif n[-2] == "r":                              # основная фаланга
            d = rest[n + "1"][1] - rest[n][1]
        else:
            d = rest[n[:-1] + "2"][1] - rest[n][1]
        x = d / np.linalg.norm(d)
        z = nrm - x * nrm.dot(x)
        z /= np.linalg.norm(z)
        out[n] = np.column_stack((x, np.cross(z, x), z))
    return out


def main(old_gltf, new_gltf, old_json, out_json):
    ro, rn = rests(old_gltf), rests(new_gltf)
    fo, fn = frames(ro), frames(rn)
    data = json.load(open(old_json, encoding="utf-8"))
    bones = {}
    for n, q in data["bones"].items():
        if n not in fo:
            bones[n] = q
            continue
        cor = ro[n][0].T @ fo[n] @ fn[n].T @ rn[n][0]
        m = q2m(q) @ cor
        bones[n] = [round(float(v), 6) for v in m2q(m)]
    data["bones"] = bones
    if "кисть GMod" not in data["about"]:
        data["about"] = data["about"].rstrip(".") + (". Пальцы переведены на кисть GMod "
                                                     "(tools/blender/convert_phone_hold_hands.py).")
    with open(out_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return {n: bones[n] for n in list(bones)[:2]}


if __name__ == "__main__":
    print(main(*sys.argv[1:5]))
