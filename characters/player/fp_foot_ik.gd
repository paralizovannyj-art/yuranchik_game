extends SkeletonModifier3D
class_name FPFootIK
## Стопы на земле поверх клипа (foot IK): работает после AnimationPlayer и fp_body_pose.gd,
## сам клип не меняет — только поправляет ноги к настоящему полу под ними.
##
## Клип ходьбы рассчитан на ровный пол на высоте ног игрока. На лестнице (игрок едет по
## невидимой рампе через носы ступенек), на неровном полу и на склоне пол под каждой стопой
## другой. Поэтому каждый кадр, для каждой ноги:
##  1) луч вниз под пяткой и под носком (только слой настоящей геометрии, рампу лучи не видят);
##     пол под стопой — выше из двух (стопа над краем ступеньки встаёт на верхнюю);
##  2) насколько стопа в клипе поднята над своим полом (подъём в шаге) — сохраняется:
##     стопа идёт над настоящим полом так же, как в клипе над ровным;
##  3) пока стопа стоит плоско (пятка и носок ниже plant_lift), её место в мире запоминается
##     и держится до отрыва пятки — стопа не скользит, даже если тело чуть едет вперёд-назад;
##     ни пятка, ни носок не уходят в пол под ними;
##  4) таз опускается настолько, чтобы нижняя нога дотягивалась (верхняя сгибает колено);
##  5) бедро и голень — аналитический двухзвенный IK (колено гнётся туда же, куда в клипе),
##     стопа поворачивается по наклону пола под ней.
## В воздухе (прыжок, падение) IK плавно выключается — ноги как в клипе.
## Значения задаёт fp_body.gd: player (исключить из лучей), grounded.

@export_group("Лучи")
## Слои, которые видят лучи стоп (1 — настоящая геометрия; рампа лестниц на слое 2 — нет)
@export_flags_3d_physics var ray_mask := 1
## Насколько выше стопы начинается луч, м (выше ступеньки, на которую нога шагает)
@export var ray_up := 0.6
## Насколько ниже ног игрока ещё ищем пол, м (ниже — нога не дотянется)
@export var ray_down := 0.6

@export_group("Стопы")
## Высота голеностопа и носка над полом в позе покоя, м (замерено по скелету Юрчика)
@export var ankle_height := 0.1087
@export var toe_height := 0.0123
## Стопа стоит, пока поднята над полом меньше этого, м
@export var plant_lift := 0.025
## Стоящая стопа отпускается, если клип увёл её от запомненного места дальше этого, м
@export var plant_release := 0.18
## За сколько стопа переходит от запомненного места обратно к клипу после отрыва, с
@export var plant_blend := 0.12
## Как быстро пол под стопой в переносе опускается / поднимается, 1/с (плавно, без рывка
## на высоту ступеньки; вверх — быстрее, чтобы носок не цеплял ступеньку)
@export var floor_follow := 18.0
@export var floor_rise := 35.0
## В переносе пол ищется ещё и на столько впереди носка, м
@export var toe_ahead := 0.1
## Наибольший поворот стопы по наклону пола, градусы
@export var max_tilt := 35.0

@export_group("Таз")
## Насколько таз может опуститься / подняться, м
@export var pelvis_down_max := 0.45
@export var pelvis_up_max := 0.2
## Как быстро таз догоняет нужную высоту, 1/с
@export var pelvis_follow := 14.0

## Игрок (CharacterBody3D) — его коллизия не попадает в лучи
var player: CollisionObject3D
## 1 — на земле (IK в полную силу), 0 — в воздухе (ноги как в клипе)
var grounded := 1.0

const LEGS := [
	["ValveBiped.Bip01_L_Thigh", "ValveBiped.Bip01_L_Calf", "ValveBiped.Bip01_L_Foot", "ValveBiped.Bip01_L_Toe0"],
	["ValveBiped.Bip01_R_Thigh", "ValveBiped.Bip01_R_Calf", "ValveBiped.Bip01_R_Foot", "ValveBiped.Bip01_R_Toe0"],
]

var _pelvis := -1
var _legs: Array = [] # [thigh, calf, foot, toe]
var _state: Array = [] # по ноге: Dictionary
var _pelvis_off := 0.0
var _w := 0.0
## Для отладки и проверки (читает пробник): по ноге — [пол под стопой, высота стопы над ним, стоит?]
var debug := [[0.0, 0.0, false], [0.0, 0.0, false]]


func _setup(sk: Skeleton3D) -> bool:
	_pelvis = sk.find_bone("ValveBiped.Bip01_Pelvis")
	_legs.clear()
	_state.clear()
	for names: Array in LEGS:
		var ids := []
		for n: String in names:
			var i := sk.find_bone(n)
			if i < 0:
				return false
			ids.append(i)
		_legs.append(ids)
		_state.append({"floor": NAN, "locked": false, "released": false, "lock": Vector3.ZERO, "lock_w": 0.0, "normal": Vector3.UP})
	return _pelvis >= 0


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or not is_inside_tree():
		return
	if _legs.is_empty() and not _setup(sk):
		return
	_w = move_toward(_w, clampf(grounded, 0.0, 1.0), delta * 8.0)
	if _w <= 0.001:
		_pelvis_off = 0.0
		for s: Dictionary in _state:
			s["locked"] = false
			s["released"] = false
			s["lock_w"] = 0.0
			s["floor"] = NAN
		return

	var xf := sk.global_transform # скелет → мир (масштаб 1)
	var inv := xf.affine_inverse()
	var up_l := (inv.basis * Vector3.UP).normalized() # «вверх» мира в осях скелета
	var base_y := xf.origin.y # пол клипа = ноги игрока
	var space := sk.get_world_3d().direct_space_state

	# --- 1–3: где должна стоять каждая стопа (в мире) ---
	var targets := []
	var offs := []
	for k in 2:
		var ids: Array = _legs[k]
		var s: Dictionary = _state[k]
		var a := xf * sk.get_bone_global_pose(ids[2]).origin # голеностоп
		var t := xf * sk.get_bone_global_pose(ids[3]).origin # носок
		# насколько стопа в клипе поднята над ровным полом клипа
		var heel_lift := a.y - base_y - ankle_height
		var toe_lift := t.y - base_y - toe_height
		var lift := maxf(minf(heel_lift, toe_lift), 0.0)
		# стоит плоско (и пятка, и носок на полу) — держим место в мире; пятка пошла вверх
		# (стопа перекатывается на носок) — отпускаем к клипу, он сам ведёт перекат
		var planted := heel_lift < plant_lift and toe_lift < plant_lift
		if planted:
			if not s["locked"] and not s["released"]:
				s["locked"] = true
				s["lock"] = a
			elif s["locked"] and Vector2((s["lock"] as Vector3).x - a.x, (s["lock"] as Vector3).z - a.z).length() > plant_release:
				# клип увёл стопу далеко (разворот на месте) — отпускаем до следующего шага
				s["locked"] = false
				s["released"] = true
		else:
			s["locked"] = false
			s["released"] = false
		s["lock_w"] = move_toward(s["lock_w"], 1.0 if s["locked"] else 0.0, delta / maxf(plant_blend, 0.01))
		if not s["locked"] and Vector2((s["lock"] as Vector3).x - a.x, (s["lock"] as Vector3).z - a.z).length() > 0.5:
			s["lock_w"] = 0.0 # телепорт (возврат на старт) — не тянуть стопу через карту
		var lw: float = s["lock_w"]
		# где стопа будет нарисована по горизонтали (клип или удержанное место)
		var shift := Vector3.ZERO
		if lw > 0.0:
			var lk: Vector3 = s["lock"]
			shift = Vector3(lk.x - a.x, 0.0, lk.z - a.z) * lw
		var fa := a + shift
		var ft := t + shift
		# пол — под пяткой и носком там, где стопа будет стоять; в переносе ещё и чуть
		# впереди носка — нога заранее поднимается над следующей ступенькой, а не цепляет её
		var hits := [_ray(space, fa, base_y), _ray(space, ft, base_y)]
		if not planted:
			var toe_dir := Vector3(ft.x - fa.x, 0.0, ft.z - fa.z)
			if toe_dir.length() > 0.001:
				hits.append(_ray(space, ft + toe_dir.normalized() * toe_ahead, base_y))
		var floor_y := -INF
		var n := Vector3.UP
		for h: Dictionary in hits:
			if not h.is_empty() and (h.position as Vector3).y > floor_y:
				floor_y = (h.position as Vector3).y
				n = h.normal
		if floor_y == -INF:
			floor_y = base_y
		var f: float = s["floor"]
		if is_nan(f) or (planted and lw >= 1.0):
			f = floor_y # стоит — ровно на полу под ней
		elif floor_y > f:
			# пол выше — поднимаем быстро (луч впереди носка видит ступеньку заранее)
			f = lerpf(f, floor_y, 1.0 - exp(-floor_rise * delta))
		else:
			f = lerpf(f, floor_y, 1.0 - exp(-floor_follow * delta)) # ниже — опускаем плавно
		s["floor"] = f
		var k_n := 1.0 - exp(-floor_follow * delta)
		s["normal"] = (s["normal"] as Vector3).slerp(n if planted else Vector3.UP, k_n)
		var target := Vector3(fa.x, a.y + (f - base_y), fa.z)
		# ни пятка, ни носок не уходят в пол под ними (носок над краем ступеньки — тоже)
		var ha: Dictionary = hits[0]
		var ht: Dictionary = hits[1]
		if not ha.is_empty():
			target.y = maxf(target.y, (ha.position as Vector3).y + ankle_height - 0.005)
		if not ht.is_empty():
			target.y = maxf(target.y, (ht.position as Vector3).y + toe_height - (t.y - a.y) - 0.005)
		targets.append(target)
		offs.append(target.y - a.y)
		debug[k] = [f, lift, planted]

	# --- 4: таз — по нижней ноге ---
	var want := clampf(minf(offs[0], offs[1]), -pelvis_down_max, pelvis_up_max)
	_pelvis_off = lerpf(_pelvis_off, want, 1.0 - exp(-pelvis_follow * delta))
	var poff := _pelvis_off * _w
	if absf(poff) > 0.0001:
		var pg := sk.get_bone_global_pose(_pelvis)
		pg.origin += up_l * poff
		sk.set_bone_global_pose(_pelvis, pg)

	# --- 5: ноги ---
	for k in 2:
		var ids: Array = _legs[k]
		var s: Dictionary = _state[k]
		var anim_a := sk.get_bone_global_pose(ids[2]).origin
		var goal := anim_a.lerp(inv * (targets[k] as Vector3), _w)
		var tilt := Quaternion.IDENTITY
		var nl := (inv.basis * (s["normal"] as Vector3)).normalized()
		var ang := minf(up_l.angle_to(nl), deg_to_rad(max_tilt))
		if ang > 0.001:
			tilt = Quaternion(up_l.cross(nl).normalized(), ang * _w)
		_two_bone(sk, ids[0], ids[1], ids[2], goal, tilt)


## Луч вниз через точку p (по высоте — от ног игрока) на слоях ray_mask, без самого игрока
func _ray(space: PhysicsDirectSpaceState3D, p: Vector3, base_y: float) -> Dictionary:
	var top := maxf(p.y, base_y) + ray_up
	var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, top, p.z), Vector3(p.x, base_y - ray_down, p.z), ray_mask)
	if player:
		q.exclude = [player.get_rid()]
	var hit := space.intersect_ray(q)
	if hit.is_empty() or (hit.normal as Vector3).y < 0.5:
		return {} # стена, а не пол
	return hit


## Двухзвенный IK в осях скелета: бедро и голень так, чтобы голеностоп пришёл в goal;
## колено гнётся в ту же сторону, что в клипе; стопа сохраняет поворот клипа (+ наклон пола)
func _two_bone(sk: Skeleton3D, thigh: int, calf: int, foot: int, goal: Vector3, tilt: Quaternion) -> void:
	var gt := sk.get_bone_global_pose(thigh)
	var gc := sk.get_bone_global_pose(calf)
	var gf := sk.get_bone_global_pose(foot)
	var foot_rot := gf.basis.get_rotation_quaternion()
	var h := gt.origin
	var kn := gc.origin
	var an := gf.origin
	var la := h.distance_to(kn)
	var lb := kn.distance_to(an)
	var to_goal := goal - h
	var d := clampf(to_goal.length(), absf(la - lb) + 0.02, 0.999 * (la + lb))
	if to_goal.length() < 0.0001:
		return
	var dir := to_goal.normalized()
	# сторона, куда гнётся колено: колено клипа относительно линии бедро→цель
	var pole := (kn - h) - dir * (kn - h).dot(dir)
	if pole.length() < 0.0001:
		pole = (gt.basis * Vector3(0, 0, 1)) - dir * (gt.basis * Vector3(0, 0, 1)).dot(dir)
	pole = pole.normalized()
	var cos_a := clampf((la * la + d * d - lb * lb) / (2.0 * la * d), -1.0, 1.0)
	var knee := h + dir * (la * cos_a) + pole * (la * sqrt(1.0 - cos_a * cos_a))
	var ankle := h + dir * d
	# бедро: кость (бедро→колено) поворачиваем на новое колено
	var q1 := _arc(kn - h, knee - h)
	gt.basis = Basis(q1) * gt.basis
	sk.set_bone_global_pose(thigh, gt)
	# голень: (колено→голеностоп) после поворота бедра → на новый голеностоп
	gc = sk.get_bone_global_pose(calf)
	var an_now := sk.get_bone_global_pose(foot).origin
	var q2 := _arc(an_now - gc.origin, ankle - gc.origin)
	gc.basis = Basis(q2) * gc.basis
	sk.set_bone_global_pose(calf, gc)
	# стопа: поворот как в клипе, плюс наклон по полу
	gf = sk.get_bone_global_pose(foot)
	gf.basis = Basis(tilt * foot_rot)
	sk.set_bone_global_pose(foot, gf)


func _arc(from: Vector3, to: Vector3) -> Quaternion:
	var a := from.normalized()
	var b := to.normalized()
	if a.dot(b) > 0.99999:
		return Quaternion.IDENTITY
	return Quaternion(a, b)
