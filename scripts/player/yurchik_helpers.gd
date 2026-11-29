## Кости-помощники Юрчика — все 28 помощников модели GMod Kleiner (плечо, бицепс, локоть, предплечье,
## запястье, трапеция, грудь, широчайшая, бедро, портняжная, квадрицепс, колено, голень, лодыжка).
## Правила — из kleiner.vrd ($proceduralbones), их переводит tools/blender/gmod_skeleton_1to1.py
## в assets/animations/gmod/helpers.json. Считаются так же, как в движке Source (DoQuatInterpBone):
##   поворот кости control относительно её родителя сравнивается с поворотами-триггерами;
##   вес триггера = 1 − 2·угол / допуск (не меньше 0); поворот и смещение помощника — смесь
##   поворотов и смещений триггеров по этим весам. Если ни один триггер не близко — первый триггер.
## Оси костей Юрчика — оси Source, поэтому числа из VRD подходят как есть.
## Работает последним из модификаторов скелета (после наклонов корпуса и руки с телефоном).
class_name YurchikHelpers
extends SkeletonModifier3D

const RULES_PATH := "res://assets/animations/gmod/helpers.json"

var _items: Array = []   # [помощник, control, [[inv_tol, ctrl, rot, pos], ...]]


func _ready() -> void:
	var sk := get_skeleton()
	if sk == null:
		return
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(RULES_PATH))
	if typeof(data) != TYPE_DICTIONARY:
		push_warning("YurchikHelpers: нет %s" % RULES_PATH)
		return
	for r: Dictionary in data["helpers"]:
		var h := sk.find_bone(r["helper"])
		var c := sk.find_bone(r["control"])
		if h < 0 or c < 0:
			continue
		var trig: Array = []
		for t: Dictionary in r["triggers"]:
			trig.append([float(t["inv_tol"]), _q(t["ctrl"]), _q(t["rot"]),
				Vector3(t["pos"][0], t["pos"][1], t["pos"][2])])
		_items.append([h, c, trig])
	sk.child_entered_tree.connect(_on_sibling_added)


func _q(a: Array) -> Quaternion:
	return Quaternion(a[0], a[1], a[2], a[3]).normalized()


func _on_sibling_added(node: Node) -> void:
	# модификатор, добавленный позже (рука с телефоном), встаёт после нас — возвращаемся в конец
	if node != self and node is SkeletonModifier3D:
		_to_end.call_deferred()


func _to_end() -> void:
	var p := get_parent()
	if p and get_index() != p.get_child_count() - 1:
		p.move_child(self, -1)


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	if sk == null:
		return
	for it: Array in _items:
		var src: Quaternion = sk.get_bone_pose_rotation(it[1]).normalized()
		var trig: Array = it[2]
		var w := PackedFloat32Array()
		w.resize(trig.size())
		var total := 0.0
		for i in trig.size():
			var t: Array = trig[i]
			var d := clampf(absf((t[1] as Quaternion).dot(src)), -1.0, 1.0)
			w[i] = maxf(0.0, 1.0 - 2.0 * acos(d) * float(t[0]))
			total += w[i]
		var q := Quaternion(0, 0, 0, 0)
		var pos := Vector3.ZERO
		if total <= 0.001:
			q = trig[0][2]
			pos = trig[0][3]
		else:
			for i in trig.size():
				if w[i] <= 0.0:
					continue
				var s := w[i] / total
				var tq: Quaternion = trig[i][2]
				if q.dot(tq) < 0.0:          # QuaternionAlign
					q = -q
				q = Quaternion(q.x + s * tq.x, q.y + s * tq.y, q.z + s * tq.z, q.w + s * tq.w)
				pos += s * (trig[i][3] as Vector3)
			q = q.normalized()
		sk.set_bone_pose_position(it[0], pos)
		sk.set_bone_pose_rotation(it[0], q)
