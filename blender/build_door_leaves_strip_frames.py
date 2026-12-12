# Убирает старые встроенные рамы из моделей дверей-заглушек квартиры — теперь у них
# отдельные рамы из blender/build_apartment_door_frames.py (как у всех дверей).
#   door_white_a — рама была отдельным материалом ApTrim: удаляется целиком,
#                  остаются полотно-картинка (ApDoorWhite) и ручка (ApProps);
#   double_door  — створки и рама в одном материале ApTrim: удаляются только грани рамы
#                  (за краями створок: |x| ≥ 0,625 м или выше 1,996 м).
# Скрипт можно запускать повторно — второй раз удалять уже нечего.
#
# Запуск (Blender 5.2): blender -b --python blender/build_door_leaves_strip_frames.py
import os

import bmesh
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "locations", "apartment", "models")
E = 1e-4


def strip(name, is_frame):
    path = os.path.join(MODELS, name + ".gltf")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
    me = ob.data
    trim = [i for i, m in enumerate(me.materials) if m and m.name == "ApTrim"]
    bm = bmesh.new()
    bm.from_mesh(me)
    kill = [f for f in bm.faces if f.material_index in trim and is_frame(f)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    print("STRIP %s: removed %d faces, left %d" % (name, len(kill), len(me.polygons)))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE",
                              export_keep_originals=True, export_yup=True,
                              export_apply=False, use_selection=False)


strip("door_white_a", lambda f: True)
strip("double_door", lambda f: all(abs(v.co.x) >= 0.625 - E or v.co.z >= 1.996 - E for v in f.verts))
