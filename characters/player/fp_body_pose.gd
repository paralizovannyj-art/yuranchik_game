extends SkeletonModifier3D
class_name FPBodyPose
## Поза корпуса тела от первого лица поверх клипа (работает после AnimationPlayer):
##  • bend — наклон вперёд в пояснице (смотришь вниз — корпус сгибается, как в Condemned);
##  • twist — поворот корпуса вокруг вертикали (ноги стоят, грудь смотрит туда же, куда камера).
## Угол раскладывается по позвонкам ValveBiped снизу вверх, чтобы изгиб был плавным.
## Задаёт значения fp_body.gd каждый кадр.

## Наклон вперёд, радианы (+ — вперёд)
var bend := 0.0
## Поворот корпуса, радианы (+ — влево, как rotate_y в Godot)
var twist := 0.0
## Где глаза после наклона и поворота, в осях скелета (читает fp_body.gd)
var eye_pos := Vector3.ZERO
## Глаза Юрчика в позе покоя, в осях скелета: между зрачков, 1.70 м над полом,
## 8.5 см впереди оси (замерено по текстуре лица модели yurchik.gltf)
const EYE_REST := Vector3(0.0, 1.70, 0.085)
## Вершины верха куртки (ворот, вырез, плечи и срезы рук), которые не должны попадать
## в кадр: для каждой — [[кость, вес, точка в осях кости], ...] (задаёт fp_body.gd).
## После наклона и поворота считаем, где они сейчас, в осях скелета (читает fp_body.gd)
var hide_verts: Array = []
var hide_pos := PackedVector3Array()
## Вызывается, когда поза этого кадра готова (fp_body.gd поправляет камеру и тело без
## отставания на кадр)
var on_pose := Callable()

## Позвонок и его доля от общего угла (в сумме 1)
const CHAIN := [
	["ValveBiped.Bip01_Spine", 0.2],
	["ValveBiped.Bip01_Spine1", 0.3],
	["ValveBiped.Bip01_Spine2", 0.3],
	["ValveBiped.Bip01_Spine4", 0.2],
]

var _bones: Array = [] # [индекс кости, доля]
var _head := -2
var _eye_local := Vector3.ZERO # глаза в осях кости головы


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	if sk == null:
		return
	if _head == -2:
		_head = sk.find_bone("ValveBiped.Bip01_Head1")
		if _head >= 0:
			_eye_local = sk.get_bone_global_rest(_head).affine_inverse() * EYE_REST
	if absf(bend) > 0.0001 or absf(twist) > 0.0001:
		_bend_twist(sk)
	if _head >= 0:
		eye_pos = sk.get_bone_global_pose(_head) * _eye_local
	# скиннинг нескольких сотен вершин верха куртки на процессоре — как это делает видеокарта
	if hide_pos.size() != hide_verts.size():
		hide_pos.resize(hide_verts.size())
	var poses := {}
	for k in hide_verts.size():
		var pos := Vector3.ZERO
		for inf: Array in hide_verts[k]:
			var bone: int = inf[0]
			if not poses.has(bone):
				poses[bone] = sk.get_bone_global_pose(bone)
			pos += (poses[bone] as Transform3D) * (inf[2] as Vector3) * (inf[1] as float)
		hide_pos[k] = pos
	if on_pose.is_valid():
		on_pose.call()


func _bend_twist(sk: Skeleton3D) -> void:
	if _bones.is_empty():
		for c: Array in CHAIN:
			var i := sk.find_bone(c[0])
			if i >= 0:
				_bones.append([i, c[1]])
	for e: Array in _bones:
		var b: int = e[0]
		var w: float = e[1]
		# поворот в осях скелета (модель смотрит в +Z, вверх +Y, вбок +X) вокруг самого позвонка
		var q := Quaternion(Vector3.UP, twist * w) * Quaternion(Vector3.RIGHT, bend * w)
		var parent := sk.get_bone_parent(b)
		var pg := sk.get_bone_global_pose(parent).basis.get_rotation_quaternion() if parent >= 0 else Quaternion.IDENTITY
		sk.set_bone_pose_rotation(b, (pg.inverse() * q * pg) * sk.get_bone_pose_rotation(b))
