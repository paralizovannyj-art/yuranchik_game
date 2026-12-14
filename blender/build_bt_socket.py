"""Двойная розетка над стиралкой и вилка стиралки с проводом — по фото автора 2026-12-14
(docs/references/bathroom/06_washer_socket.png).

  bt_socket       — белая рамка 15 × 8 см на две розетки «евро»: два квадратных поля, в каждом круглое гнездо
                    Ø 39 мм глубиной 10 мм, на дне две дырки, сверху и снизу — металлические усики заземления.
                    Заменяет плоскую коробочку из build_bathroom_misc.py. Начало — угол у двери на полу, как было,
                    поэтому сдвиг автора (узел BtSocket_nocol) остаётся в силе.
  bt_washer_cord  — вилка стиралки в левом гнезде (белая, рифлёная ручка), провод выходит снизу вилки
                    и спускается по стене за крышку стиралки. Начало — центр левого гнезда на стене,
                    перед смотрит в -Y. Узел в Godot: Bathroom/Appliances/WasherCord.

Сборщик меша и экспорт — из build_bt_corner_shelf.py; текстура — build_bt_socket_tex.py (запустить первым).
Оси Blender: X = X Godot, -Y = +Z Godot, Z — вверх.

Запуск в живом Blender через Blender MCP:
    g = {"__name__": "bt_socket"}; exec(open(r"<проект>/blender/build_bt_socket.py", encoding="utf-8").read(), g)
    g["build"]()
"""
import json
import math
import os

import bpy
from mathutils import Vector

ROOT = r"C:\Users\mrs\Documents\yuranchik_game"
cs = {"__name__": "bt_cs_lib"}
exec(open(os.path.join(ROOT, "blender", "build_bt_corner_shelf.py"), encoding="utf-8").read(), cs)
cs["ATLAS"] = json.load(open(os.path.join(ROOT, "blender", "bt_socket_atlas.json"), encoding="utf-8"))
cs["REG"] = cs["ATLAS"]["items"]["regions"]
cs["MATS"] = {
    "plastic": ("BtSocketPlastic", "bt_socket.png", 0.0, 0.6, None, False, None),
}
M, T, rot, tris, export, camel = (cs[k] for k in ("M", "T", "rot", "tris", "export", "camel"))

FRAME = (-8.70, 8.40, 1.34)                  # угол у двери, поворот 180 (как у стиралки)
FX0, FX1, FZ0, FZ1 = 0.12, 0.27, 0.915, 0.995
FD, INS = 0.012, 0.003                       # толщина рамки, скос края
CXS, CZ = (0.1575, 0.2325), 0.955            # центры гнёзд
RC, CD = 0.0195, 0.010                       # радиус и глубина гнезда
SEG = 20
OFFSET = (-0.0725, 0.0102)                   # сдвиг автора узла BtSocket_nocol (x, высота) — 2026-12-14
WASHER_TOP = 0.85


def ring_face(m, cx, a, b, c, d, y):
    """Перед поля [a, b] × [c, d] с круглым отверстием RC в (cx, CZ): лучи от круга до края прямоугольника."""
    w, h = FX1 - FX0 - 2 * INS, FZ1 - FZ0 - 2 * INS
    uv = lambda x, z: ((x - FX0 - INS) / w, (z - FZ0 - INS) / h)
    hw, hh = (b - a) / 2, (d - c) / 2
    mx, mz = (a + b) / 2, (c + d) / 2
    pts = []
    for j in range(SEG + 1):
        t = 2 * math.pi * j / SEG
        co, si = math.cos(t), math.sin(t)
        k = min(hw / max(abs(co), 1e-9), hh / max(abs(si), 1e-9))
        pts.append(((cx + RC * co, CZ + RC * si), (mx + k * co, mz + k * si)))
    corners = [(b, d), (a, d), (a, c), (b, c)]
    for j in range(SEG):
        (i0, o0), (i1, o1) = pts[j], pts[j + 1]
        q = [i0, o0]
        a0, a1 = math.atan2(o0[1] - mz, o0[0] - mx), math.atan2(o1[1] - mz, o1[0] - mx)
        for cx_, cz_ in corners:                                   # угол прямоугольника между лучами
            ac = math.atan2(cz_ - mz, cx_ - mx)
            lo, hi = a0, a1 if a1 > a0 else a1 + 2 * math.pi
            ac2 = ac if ac >= lo else ac + 2 * math.pi
            if lo < ac2 < hi:
                q.append((cx_, cz_))
        q += [o1, i1]
        m.face([(x, y, z) for x, z in q], [uv(x, z) for x, z in q], "plastic", "frame")


def socket():
    m = M()
    a, b, c, d = FX0 + INS, FX1 - INS, FZ0 + INS, FZ1 - INS
    mid = (FX0 + FX1) / 2
    ring_face(m, CXS[0], a, mid, c, d, -FD)
    ring_face(m, CXS[1], mid, b, c, d, -FD)
    back = [(FX0, FZ0), (FX1, FZ0), (FX1, FZ1), (FX0, FZ1)]
    front = [(a, c), (b, c), (b, d), (a, d)]
    for k in range(4):                                             # скошенные бока рамки
        (x0, z0), (x1, z1) = back[k], back[(k + 1) % 4]
        (u0, w0), (u1, w1) = front[k], front[(k + 1) % 4]
        m.face([(x0, 0.0, z0), (x1, 0.0, z1), (u1, -FD, w1), (u0, -FD, w0)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], "plastic", "frame_side")
    for cx in CXS:
        xf = T(cx, -FD + CD, CZ) @ rot("X", 90)                    # z лекала → -Y: 0 — дно, CD — край
        m.lathe([(RC, CD, "cup", 1), (RC, 0.0, "cup", 0)], SEG, "plastic", xf=xf)
        bot = [(cx + RC * math.cos(2 * math.pi * j / SEG), -FD + CD, CZ + RC * math.sin(2 * math.pi * j / SEG))
               for j in range(SEG)]
        m.face(bot, [(0.5 + (p[0] - cx) / (2 * RC), 0.5 + (p[2] - CZ) / (2 * RC)) for p in bot], "plastic", "cup_bottom")
        for s in (1, -1):                                          # усики заземления сверху и снизу
            z0 = CZ + s * (RC - 0.0022)
            m.rbox(cx - 0.0055, cx + 0.0055, -FD + 0.0008, -FD + CD - 0.001, min(z0, z0 + s * 0.0018),
                   max(z0, z0 + s * 0.0018), 0.0004, "plastic", "silver")
    return m


def smooth(pts, n=2):
    """Сглаженная ломаная (Чайкин): провод без изломов."""
    pts = [Vector(p) for p in pts]
    for _ in range(n):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            out += [p.lerp(q, 0.25), p.lerp(q, 0.75)]
        out.append(pts[-1])
        pts = out
    return pts


def cord():
    """Вилка в гнезде (начало — центр гнезда на стене) и провод вниз за стиралку."""
    m = M()
    y0 = -FD + CD                                                  # дно гнезда
    xf = T(0, y0, 0) @ rot("X", 90)
    r = 0.0205
    m.lathe([(0.0, 0.0, "plug_side", 0), (RC - 0.001, 0.0, "plug_side", 0), (RC - 0.0007, CD, "plug_side", 0.05),
             (r, CD + 0.002, "plug_side", 0.1), (r, 0.036, "plug_side", 0.85), (r - 0.003, 0.0425, "plug_side", 0.95),
             (0.011, 0.0458, "plug_side", 1.0), (0.0, 0.0465, "plug_side", 1.0)], SEG, "plastic", xf=xf)
    ye = y0 - 0.030                                                # провод выходит снизу ручки
    m.tube([(0, ye, -0.012), (0, ye, -0.024)], 0.0062, "plastic", "plug_side", seg=10)
    m.tube([(0, ye, -0.024), (0, ye, -0.034)], 0.0048, "plastic", "plug_side", seg=10)
    top_z = WASHER_TOP - (CZ + OFFSET[1])                          # крышка стиралки относительно гнезда
    path = smooth([(0, ye, -0.032), (-0.001, ye + 0.002, -0.048), (-0.003, -0.026, -0.068), (-0.005, -0.014, -0.090),
                   (-0.006, -0.008, top_z + 0.010), (-0.006, -0.0045, top_z - 0.005), (-0.006, -0.0045, top_z - 0.08)])
    m.tube(path, 0.0032, "plastic", "cord", seg=6)
    return m


ITEMS = {"bt_socket": socket, "bt_washer_cord": cord}


def build():
    sc = bpy.data.scenes.get("Bathroom")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if bpy.context.scene != sc:
        raise RuntimeError("Сцена Bathroom включена — запустите скрипт ещё раз")
    col = bpy.data.collections.get("BathroomSocket")
    if not col:
        col = bpy.data.collections.new("BathroomSocket")
        sc.collection.children.link(col)
    for name in [o.name for o in col.objects] + ["BtSocket_nocol", "BtWasherCord_nocol"]:
        o = bpy.data.objects.get(name)
        if o:
            me = o.data
            bpy.data.objects.remove(o)
            if me and me.users == 0:
                bpy.data.meshes.remove(me)
    report, obs = [], {}
    for fname, fn in ITEMS.items():
        vis = camel(fname) + "_nocol"
        me = fn().finish(vis, 40)
        ob = bpy.data.objects.new(vis, me)
        col.objects.link(ob)
        export(ob, sc, fname)
        obs[fname] = ob
        report.append(f"{fname}: {tris(me)}")
    show = Vector((-1.5, -6.0, 0))                                 # витрина в .blend: розетка со сдвигом автора, вилка в гнезде
    obs["bt_socket"].matrix_world = T(*(show + Vector((OFFSET[0], 0, OFFSET[1]))))
    obs["bt_washer_cord"].matrix_world = T(*(show + Vector((CXS[0] + OFFSET[0], 0, CZ + OFFSET[1]))))
    print("\n".join(report))
    return report


def cord_place():
    """Где стоит узел WasherCord в Godot: центр левого гнезда (со сдвигом автора), поворот 180."""
    x, z = CXS[0] + OFFSET[0], CZ + OFFSET[1]
    return (FRAME[0] - x, FRAME[1] + z, FRAME[2])


if __name__ == "__main__":
    build()
