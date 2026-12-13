"""Стиралка ванной: закрыть внутреннюю стенку пластиковой рамки люка.

В одобренной модели у рамки люка были только передняя и задняя стороны, а внутренней
стенки (цилиндр r = 0,17 м между ними) не было. Пока стекло было непрозрачным, этого
не было видно; сквозь полупрозрачное стекло щель просвечивала насквозь.

Скрипт находит два кольца вершин по 12 штук (r = 0,17 м, у переднего и заднего края рамки)
и соединяет их полосой граней, смотрящих к оси люка. Текстура берётся с соседней
передней грани рамки (тот же пластик). Повторный запуск ничего не делает.

Запуск — в живом Blender (Blender MCP Pro) с открытым blender/bathroom.blend, потом
export() из split_bt_washer.py.
"""
import math

import bmesh
import bpy
from mathutils import Vector

BODY = "BtWasher_nocol"
DC = (0.32, 0.38)          # ось люка (x, z)
R = 0.17                   # радиус проёма рамки
Y_FRONT, Y_BACK = -0.486, -0.436


def _ring(bm, y):
    vs = [v for v in bm.verts
          if abs(math.hypot(v.co.x - DC[0], v.co.z - DC[1]) - R) < 0.002 and abs(v.co.y - y) < 0.002]
    vs.sort(key=lambda v: math.atan2(v.co.z - DC[1], v.co.x - DC[0]))
    return vs


def run():
    ob = bpy.data.objects[BODY]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    front, back = _ring(bm, Y_FRONT), _ring(bm, Y_BACK)
    assert len(front) == len(back) == 12, (len(front), len(back))
    uv = bm.loops.layers.uv.active

    def has_face(a, b, c, d):
        return any(set(f.verts) == {a, b, c, d} for f in a.link_faces)

    def uv_of(v):
        # UV этой вершины на передней грани рамки (пластик)
        for l in v.link_loops:
            if l.face.normal.y < -0.5:
                return l[uv].uv.copy()
        return v.link_loops[0][uv].uv.copy()

    added = 0
    n = len(front)
    for i in range(n):
        a, b = front[i], front[(i + 1) % n]
        c, d = back[(i + 1) % n], back[i]
        if has_face(a, b, c, d):
            continue
        f = bm.faces.new((a, b, c, d))
        mid = (a.co + b.co + c.co + d.co) / 4
        to_axis = Vector((DC[0] - mid.x, 0.0, DC[1] - mid.z))
        f.normal_update()
        if f.normal.dot(to_axis) < 0:
            f.normal_flip()
        f.material_index = a.link_faces[0].material_index
        f.smooth = False
        # задние вершины берут UV своих передних соседей: стенка окрашена как край рамки
        pair = {a: a, b: b, c: b, d: a}
        for l in f.loops:
            l[uv].uv = uv_of(pair[l.vert])
        added += 1
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return added


if __name__ == "__main__":
    print("граней добавлено:", run())
