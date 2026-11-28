# -*- coding: utf-8 -*-
# Перевод уже собранного Юрчика (сцена Yurchik3 в tools/blender/yurchik_v3.blend) на скелет Garry's Mod
# (ValveBiped, 56 костей) — без пересборки сетки и текстуры.
#
# Что делает:
#   1. Строит скелет ValveBiped в пропорциях Юрчика (build_yurchik_v3.gmod_bones).
#   2. Веса каждой вершины старого скелета переводит в кости ValveBiped (build_yurchik_v3.gmod_weights):
#      позвоночник делится на Spine…Spine4, плечи частично уходят на ключицы, низ головы — на шею,
#      носок ботинка — на Toe0.
#   3. Сетку и молоток переносит на новый скелет, старый удаляет, экспортирует yurchik.gltf (без анимаций —
#      их кладёт convert_clips_to_gmod.py) и сохраняет yurchik_v3.blend.
#
# Запуск в живом Blender (через Blender MCP), открыт tools/blender/yurchik_v3.blend:
#   ns = {"YUR_ROOT": r"<проект>"}; exec(open(r"<проект>\tools\blender\rig_yurchik_gmod.py", encoding="utf-8").read(), ns)
import bpy, os

ROOT = globals().get("YUR_ROOT", r"C:\Users\mrs\Documents\yuranchik_game")
BUILD = os.path.join(ROOT, "tools", "blender", "build_yurchik_v3.py")


def load_build():
    src = open(BUILD, encoding="utf-8").read()
    ns = {"YUR_ROOT": ROOT, "YUR_RIG": "gmod", "__file__": BUILD}
    exec(compile(src[:src.rindex("\nresult = main()")], BUILD, "exec"), ns)
    return ns


def run(save=True, export=True):
    Y = load_build()
    sc = bpy.data.scenes["Yurchik3"]
    bpy.context.window.scene = sc
    old = sc.objects["Yurchik3"]
    body = sc.objects["Yurchik3Mesh"]
    ham = sc.objects["Hammer3"]
    if any(b.name.startswith("ValveBiped.") for b in old.data.bones):
        raise RuntimeError("Юрчик уже на скелете GMod")
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

    # старые веса (в покое вершины стоят там же, где их построил MB)
    names = {g.index: g.name for g in body.vertex_groups}
    me = body.data
    weights = []
    for v in me.vertices:
        w = {names[g.group]: g.weight for g in v.groups if g.weight > 1e-4}
        weights.append((body.matrix_world @ v.co, w))

    old.name = "Yurchik3_legacy"
    arm, bones = Y["make_armature"](sc.collection, sc, "Yurchik3")
    arm.matrix_world = old.matrix_world.copy()

    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    groups = {n: body.vertex_groups.new(name=n) for n, h, t, p, deform, src in bones if deform}
    used = {}
    for k, (p, w) in enumerate(weights):
        for b, x in Y["gmod_weights"](p, w).items():
            groups[b].add([k], x, 'REPLACE')
            used[b] = used.get(b, 0) + 1

    mw = body.matrix_world.copy()
    body.parent = arm
    body.matrix_world = mw
    for m in body.modifiers:
        if m.type == 'ARMATURE':
            m.object = arm

    # молоток: начало объекта — точка хвата (build_all), поворота нет; в .blend он мог съехать, в игре стоял так
    from mathutils import Matrix
    _, grip = Y["build_all"]()
    hw = Matrix.Translation(grip)
    ham.parent = None
    ham.matrix_world = hw
    Y["attach_to_bone"](ham, arm, Y["vb_name"]("HandR"), sc)

    bpy.data.objects.remove(old, do_unlink=True)
    bpy.context.view_layer.update()
    info = {"bones": len(arm.data.bones), "deform": sum(1 for b in arm.data.bones if b.use_deform),
            "groups_used": used, "hammer_moved": round((ham.matrix_world.translation - hw.translation).length, 6)}
    if export:
        Y["export_gltf"](sc, arm, body, ham)
    Y["select_only"](sc, [arm], arm)
    if save:
        bpy.ops.wm.save_mainfile()
    return info


if globals().get("YUR_RUN", True):
    result = run(globals().get("YUR_SAVE", True), globals().get("YUR_EXPORT", True))
