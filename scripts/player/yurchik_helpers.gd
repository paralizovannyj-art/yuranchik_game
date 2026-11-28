## Кости-помощники рук, как в Garry's Mod ($proceduralbones из ValveBiped.vrd / kleiner.vrd).
## Сами по себе в клипах не двигаются — их поворот считается из соседних костей каждый кадр:
##   Wrist (запястье, дочь Forearm) — весь поворот кисти вокруг оси предплечья (кожа запястья
##     крутится вместе с кистью, а не перекручивается в жгут);
##   Ulna  (середина предплечья, дочь Forearm) — половина этого поворота;
##   Elbow (локоть, дочь UpperArm) — половина сгиба локтя (локоть не «ломается» острым углом).
## Кости и веса — tools/blender/gmod_arms_yurchik.py.
## Работает последним из модификаторов скелета (после наклонов корпуса и руки с телефоном).
class_name YurchikHelpers
extends SkeletonModifier3D

const VB := "ValveBiped.Bip01_"

## [кость-помощник, кость-источник, доля, только поворот вокруг оси родителя]
const RULES := [
	["Wrist", "Hand", 1.0, true],
	["Ulna", "Hand", 0.5, true],
	["Elbow", "Forearm", 0.5, false],
]

var _items: Array = []   # [помощник, источник, доля, twist, покой помощника, покой источника]


func _ready() -> void:
	var sk := get_skeleton()
	if sk == null:
		return
	for side: String in ["L_", "R_"]:
		for r: Array in RULES:
			var h := sk.find_bone(VB + side + str(r[0]))
			var s := sk.find_bone(VB + side + str(r[1]))
			if h < 0 or s < 0:
				continue
			_items.append([h, s, float(r[2]), bool(r[3]),
				sk.get_bone_rest(h), sk.get_bone_rest(s).basis.get_rotation_quaternion()])
	sk.child_entered_tree.connect(_on_sibling_added)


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
		var rest: Transform3D = it[4]
		# поворот источника относительно покоя, в осях общего родителя (предплечья / плеча)
		var d: Quaternion = sk.get_bone_pose_rotation(it[1]) * (it[5] as Quaternion).inverse()
		if it[3]:
			# скрутка вокруг оси кости-родителя (Y): проекция кватерниона на ось
			var t := Quaternion(0.0, d.y, 0.0, d.w)
			d = t.normalized() if t.length_squared() > 1e-8 else Quaternion.IDENTITY
		var q := Quaternion.IDENTITY.slerp(d, it[2])
		sk.set_bone_pose_position(it[0], rest.origin)
		sk.set_bone_pose_rotation(it[0], q * rest.basis.get_rotation_quaternion())
