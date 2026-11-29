## iklock rfoot / lfoot из QC GMod: слои-добавки (дыхание, покачивание, прицел, поворот корпуса и головы,
## приземление) двигают таз, а стопы остаются там, где их поставила основная последовательность.
## Основную последовательность без слоёв считает второе дерево анимации на невидимой копии скелета (base);
## здесь бедро и голень доворачиваются (IK на две кости), чтобы стопа встала в ту же точку.
## Поворот стопы — как со слоями (вес поворота в iklock — 0).
class_name YurchikFootLock
extends SkeletonModifier3D

const VB := "ValveBiped.Bip01_"

var base: Skeleton3D
var _legs: Array = []      # [бедро, голень, стопа]


func _ready() -> void:
	var sk := get_skeleton()
	if sk == null:
		return
	for s: String in ["L_", "R_"]:
		var ids := [sk.find_bone(VB + s + "Thigh"), sk.find_bone(VB + s + "Calf"), sk.find_bone(VB + s + "Foot")]
		if not ids.has(-1):
			_legs.append(ids)


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or base == null:
		return
	for leg: Array in _legs:
		var gt := sk.get_bone_global_pose(leg[0])
		var gc := sk.get_bone_global_pose(leg[1])
		var gf := sk.get_bone_global_pose(leg[2])
		var target := base.get_bone_global_pose(leg[2]).origin
		var a_pos := gt.origin
		if gf.origin.distance_to(target) < 0.0005:
			continue
		var a := gc.origin.distance_to(a_pos)
		var b := gf.origin.distance_to(gc.origin)
		var to_t := target - a_pos
		if to_t.length() < 0.001 or a < 0.001 or b < 0.001:
			continue
		var t_dir := to_t.normalized()
		var d := clampf(to_t.length(), absf(a - b) + 0.0001, a + b - 0.0001)
		var v := gc.origin - a_pos
		var u := v - t_dir * v.dot(t_dir)              # куда смотрит колено
		if u.length() < 0.0001:
			continue
		u = u.normalized()
		var cos_a := clampf((a * a + d * d - b * b) / (2.0 * a * d), -1.0, 1.0)
		var knee := a_pos + a * (cos_a * t_dir + sqrt(1.0 - cos_a * cos_a) * u)
		var foot := a_pos + t_dir * d
		var r1 := Quaternion(v.normalized(), (knee - a_pos).normalized())
		var w := r1 * (gf.origin - gc.origin)
		var r2 := Quaternion(w.normalized(), (foot - knee).normalized())
		sk.set_bone_global_pose(leg[0], Transform3D(Basis(r1) * gt.basis, a_pos))
		sk.set_bone_global_pose(leg[1], Transform3D(Basis(r2 * r1) * gc.basis, knee))
		sk.set_bone_global_pose(leg[2], Transform3D(gf.basis, foot))
