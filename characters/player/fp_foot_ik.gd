extends SkeletonModifier3D
class_name FPFootIK
## Стопы на земле поверх клипа (foot IK): работает после AnimationPlayer и fp_body_pose.gd,
## сам клип не меняет — только ставит ноги на настоящий пол под ними.
##
## Обычная ходьба (клип) идёт как есть, лестница тоже — клип ходьбы, а ноги только
## ставятся на настоящий пол. Клип рассчитан на ровный пол на высоте ног игрока; на
## неровном полу, склоне, пороге, ступеньке пол под стопой другой. Для каждой ноги каждый кадр:
##  • лучи вниз под пяткой и носком (только слой настоящей геометрии — рампу лестниц лучи
##    не видят); пол под стопой — выше из двух;
##  • подъём стопы в шаге из клипа сохраняется — стопа идёт над настоящим полом так же,
##    как в клипе над ровным;
##  • нога в шаге заранее знает, куда встанет (симметрично опорной), и на подъёме плавно
##    переходит на высоту той ступеньки; ступенька прямо перед носком поднимает стопу
##    «пандусом»; высота пола под стопой меняется двумя пружинами подряд — без толчков;
##  • пока стопа стоит плоско, она чуть «прилипает» к месту в мире — не больше чем на
##    max_pin от клипа, а после отрыва пятки плавно отпускается;
##  • ни пятка, ни носок не уходят в пол.
##
## Таз опускается настолько, чтобы ноги дотягивались; бедро и голень — двухзвенный IK
## (колено гнётся вперёд, нога никогда не выпрямляется рывком в струну); стопа наклоняется по
## полу. В воздухе IK плавно выключается — ноги как в клипе.
## Значения задаёт fp_body.gd: player, grounded.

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
## Стопа стоит, пока пятка и носок подняты над полом меньше этого, м
@export var plant_lift := 0.025
## Насколько стоящая стопа может отстать от клипа, м (мягкое удержание)
@export var max_pin := 0.04
## За сколько стопа переходит от удержанного места обратно к клипу после отрыва пятки, с
@export var plant_blend := 0.15
## Как быстро пол под стопой в переносе опускается / поднимается, 1/с
## (собственная частота пружины, 1/с: больше — быстрее)
@export var floor_follow := 12.0
@export var floor_rise := 20.0
## Как быстро вставшая стопа садится на пол под ней, 1/с
@export var floor_plant := 25.0
## В переносе пол ищется ещё и на столько впереди носка, м
@export var toe_ahead := 0.35
## Ступенька впереди поднимает стопу заранее, плавным «пандусом»: на каждый метр до края
## — на столько ниже (1 — 45°), а вплотную (ближе toe_lead, м) — уже на полную высоту
@export var ahead_slope := 1.0
@export var toe_lead := 0.1
## Нога в шаге на подъёме переходит на высоту новой ступеньки к этой доле шага
@export var swing_up_end := 0.6
## Как быстро стопа выходит из пола, если всё же задела край (частота пружины), 1/с
@export var push_omega := 30.0
## Наибольший поворот стопы по наклону пола, градусы
@export var max_tilt := 35.0
## Стопа поднята над полом больше этого (м) — она в шаге и поворачивается вместе с голенью;
## между — плавный переход к «ровно по полу»
@export var foot_free_from := 0.03
@export var foot_free_to := 0.1

@export_group("Таз")
## Насколько таз может опуститься, м
@export var pelvis_down_max := 0.45
## Как быстро таз догоняет нужную высоту (частота пружины), 1/с
@export var pelvis_omega := 12.0
## Какую долю полной длины нога может вытянуться, прежде чем таз опустится
@export var leg_reach := 0.97

@export_group("Колено")
## Насколько колено тянется вперёд, когда нога почти прямая (иначе направление колена
## «плавает» и нога дрожит), м
@export var knee_forward_bias := 0.08
## Стопа сдвинута от клипа на столько (м) — колено гнётся строго вперёд
@export var knee_forward_shift := 0.08
## Как быстро «вперёд» для колена догоняет среднее направление колена в клипе, 1/с
@export var knee_dir_follow := 3.0

## Игрок — его коллизия не попадает в лучи
var player: CharacterBody3D
## 1 — на земле (IK в полную силу), 0 — в воздухе (ноги как в клипе)
var grounded := 1.0
const LEGS := [
	["ValveBiped.Bip01_L_Thigh", "ValveBiped.Bip01_L_Calf", "ValveBiped.Bip01_L_Foot", "ValveBiped.Bip01_L_Toe0"],
	["ValveBiped.Bip01_R_Thigh", "ValveBiped.Bip01_R_Calf", "ValveBiped.Bip01_R_Foot", "ValveBiped.Bip01_R_Toe0"],
]

var _pelvis := -1
var _legs: Array = [] # [thigh, calf, foot, toe]
var _state: Array = [] # обычная ходьба, по ноге
var _toe_off: Array = [] # носок от голеностопа в позе покоя, в осях стопы
var _pelvis_off := 0.0
var _pelvis_v := 0.0
var _w := 0.0
const AHEAD_STEPS := 7
const FLOOR_CASCADE := 1.8 # две пружины подряд с частотой ×1.8 ≈ одна по времени

## Для проверки (читает пробник): по ноге — [пол под стопой, подъём, стоит?]
var debug := [[0.0, 0.0, false], [0.0, 0.0, false]]


func _setup(sk: Skeleton3D) -> bool:
	_pelvis = sk.find_bone("ValveBiped.Bip01_Pelvis")
	_legs.clear()
	_state.clear()
	_toe_off.clear()
	for names: Array in LEGS:
		var ids := []
		for n: String in names:
			var i := sk.find_bone(n)
			if i < 0:
				return false
			ids.append(i)
		_legs.append(ids)
		_state.append({"floor": NAN, "locked": false, "lock": Vector3.ZERO, "pin_w": 0.0, "normal": Vector3.UP})
		var fr := sk.get_bone_global_rest(ids[2])
		_toe_off.append(fr.basis.inverse() * (sk.get_bone_global_rest(ids[3]).origin - fr.origin))
	return _pelvis >= 0


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or not is_inside_tree() or player == null:
		return
	if _legs.is_empty() and not _setup(sk):
		return
	_w = move_toward(_w, clampf(grounded, 0.0, 1.0), delta * 8.0)
	if _w <= 0.001:
		_pelvis_off = 0.0
		_pelvis_v = 0.0
		for s: Dictionary in _state:
			s["locked"] = false
			s["pin_w"] = 0.0
			s["floor"] = NAN
			s["push"] = 0.0
			s["push_v"] = 0.0
		return

	var xf := sk.global_transform # скелет → мир (масштаб 1)
	var inv := xf.affine_inverse()
	var up_l := (inv.basis * Vector3.UP).normalized() # «вверх» мира в осях скелета
	var base_y := xf.origin.y # пол клипа = ноги игрока
	var space := sk.get_world_3d().direct_space_state

	# --- обычная ходьба: куда клип ставит стопы на настоящем полу ---
	var clip_t := []
	var clip_n := []
	for k in 2:
		var r := _clip_target(sk, xf, space, base_y, k, delta)
		clip_t.append(r[0])
		clip_n.append(r[1])

	# --- итоговые цели: голеностоп (мир) и поворот стопы (оси скелета) ---
	var targets := []
	var rots := []
	for k in 2:
		var ids: Array = _legs[k]
		var anim_rot := sk.get_bone_global_pose(ids[2]).basis.get_rotation_quaternion()
		var s: Dictionary = _state[k]
		# lerp + normalized, а не slerp: на почти ровном полу slerp строит ось вращения
		# из крошечного векторного произведения, она выходит не единичной — Godot сыпал ошибки каждый кадр
		var n_new := (s["normal"] as Vector3).lerp(clip_n[k], 1.0 - exp(-floor_follow * delta))
		if n_new.length_squared() > 1e-6:
			s["normal"] = n_new.normalized()
		var target: Vector3 = clip_t[k]
		var rot := _tilted(anim_rot, s["normal"], up_l, inv)
		# ни пятка, ни носок не уходят в пол под ними
		# (не мгновенно: носок задел край — стопа поднимается за пару кадров, а не прыжком)
		var pushed := _keep_above_floor(space, target, xf.basis * (Basis(rot) * (_toe_off[k] as Vector3)), base_y)
		# пружиной: у простого «догоняния» скорость меняется скачком — стопу подбрасывает
		var ps := _spring(s.get("push", 0.0), s.get("push_v", 0.0), pushed.y - target.y, push_omega, delta)
		s["push"] = ps.x
		s["push_v"] = ps.y
		target.y += ps.x
		targets.append(target)
		rots.append(rot)

	# --- таз ---
	# опускаем таз ровно настолько, чтобы каждая нога дотягивалась до своей стопы (почти
	# прямая, но не в струну). Раньше таз шёл за стопами клипа: на ступеньках он подскакивал
	# между шагами, нога не доставала, и стопа потом проваливалась на ступеньку рывком
	var want := 0.0
	for k in 2:
		var ids: Array = _legs[k]
		var h := xf * sk.get_bone_global_pose(ids[0]).origin
		var a := xf * sk.get_bone_global_pose(ids[2]).origin
		var la := sk.get_bone_global_pose(ids[0]).origin.distance_to(sk.get_bone_global_pose(ids[1]).origin)
		var lb := sk.get_bone_global_pose(ids[1]).origin.distance_to(sk.get_bone_global_pose(ids[2]).origin)
		var r := maxf((la + lb) * leg_reach, h.distance_to(a)) # клип сам вытянул ногу — так можно
		var t: Vector3 = targets[k]
		var hz := Vector2(t.x - h.x, t.z - h.z).length()
		var dy := t.y + sqrt(r * r - hz * hz) - h.y if hz < r else t.y - h.y
		want = minf(want, dy)
	want = maxf(want, -pelvis_down_max)
	# пружина без рывков (у простого «догоняния» скорость меняется скачком — это и видно)
	var pv := _spring(_pelvis_off, _pelvis_v, want, pelvis_omega, delta)
	_pelvis_off = pv.x
	_pelvis_v = pv.y
	var poff := _pelvis_off * _w
	if absf(poff) > 0.0001:
		var pg := sk.get_bone_global_pose(_pelvis)
		pg.origin += up_l * poff
		sk.set_bone_global_pose(_pelvis, pg)

	# --- ноги ---
	for k in 2:
		var ids: Array = _legs[k]
		var anim_a := sk.get_bone_global_pose(ids[2]).origin
		var anim_rot := sk.get_bone_global_pose(ids[2]).basis.get_rotation_quaternion()
		var goal := anim_a.lerp(inv * (targets[k] as Vector3), _w)
		var rot := anim_rot.slerp(rots[k], _w)
		# стопа на полу — ровно по полу; поднята в шаге — поворачивается вместе с голенью
		var flat_w := 1.0 - smoothstep(foot_free_from, foot_free_to, float((_state[k] as Dictionary).get("lift", 0.0)))
		_two_bone(sk, k, delta, ids[0], ids[1], ids[2], goal, rot, flat_w)


# ---------------------------------------------------------------- обычная ходьба

## Цель голеностопа по клипу на настоящем полу и нормаль пола под стопой
func _clip_target(sk: Skeleton3D, xf: Transform3D, space: PhysicsDirectSpaceState3D, base_y: float, k: int, delta: float) -> Array:
	var ids: Array = _legs[k]
	var s: Dictionary = _state[k]
	var a := xf * sk.get_bone_global_pose(ids[2]).origin # голеностоп
	var t := xf * sk.get_bone_global_pose(ids[3]).origin # носок
	var heel_lift := a.y - base_y - ankle_height
	var toe_lift := t.y - base_y - toe_height
	var lift := maxf(minf(heel_lift, toe_lift), 0.0)
	# стоит плоско — мягко держим место в мире; пятка пошла вверх — плавно отпускаем к клипу
	var planted := heel_lift < plant_lift and toe_lift < plant_lift
	var lk: Vector3 = s["lock"]
	if planted:
		if not s["locked"]:
			s["locked"] = true
			lk = a
	else:
		s["locked"] = false
	var off := Vector3(lk.x - a.x, 0.0, lk.z - a.z)
	if off.length() > 0.5:
		s["pin_w"] = 0.0 # телепорт (возврат на старт) — не тянуть стопу через карту
		s["locked"] = false
		off = Vector3.ZERO
		lk = a
	elif off.length() > max_pin:
		off = off.normalized() * max_pin # клип уводит стопу — место едет за ним
		lk = Vector3(a.x + off.x, lk.y, a.z + off.z)
	s["lock"] = lk
	s["pin_w"] = move_toward(s["pin_w"], 1.0 if s["locked"] else 0.0, delta / maxf(plant_blend, 0.01))
	var pw: float = s["pin_w"]
	off *= pw * pw * (3.0 - 2.0 * pw)
	var fa := a + off
	var ft := t + off
	var hits := [_ray(space, fa, base_y), _ray(space, ft, base_y)]
	var floor_y := -INF
	var n := Vector3.UP
	for h: Dictionary in hits:
		if not h.is_empty() and (h.position as Vector3).y > floor_y:
			floor_y = (h.position as Vector3).y
			n = h.normal
	if floor_y == -INF:
		floor_y = base_y
	if planted:
		s["swing"] = false
	else:
		# нога в шаге: куда встанет — примерно симметрично опорной ноге относительно места
		# отрыва; пол там находим заранее и ведём стопу от старой ступеньки к новой плавно
		# по ходу шага (а не ловим ступеньку, когда стопа уже над ней — тогда она приземлялась
		# ниже ступеньки и её выталкивало вверх рывком)
		if not s.get("swing", false):
			s["swing"] = true
			s["swing_from"] = fa
			s["swing_floor"] = s["floor"] if not is_nan(s["floor"]) else floor_y
			s["swing_lift"] = 0.0
		# ступенька прямо впереди носка: пол «пандусом» — чем ближе край, тем выше
		var toe_dir := Vector3(ft.x - fa.x, 0.0, ft.z - fa.z)
		if toe_dir.length() > 0.001:
			toe_dir = toe_dir.normalized()
			var ahead := floor_y
			for i in AHEAD_STEPS:
				var d := toe_ahead * float(i + 1) / float(AHEAD_STEPS)
				var h := _ray(space, ft + toe_dir * d, base_y)
				if not h.is_empty():
					ahead = maxf(ahead, (h.position as Vector3).y - maxf(d - toe_lead, 0.0) * ahead_slope)
			# по мере отрыва носка — без скачка в момент, когда стопа перестала стоять
			floor_y = lerpf(floor_y, ahead, smoothstep(0.0, foot_free_from * 2.0, lift))
		var o: Array = _legs[1 - k]
		var st := xf * sk.get_bone_global_pose(o[2]).origin
		var from: Vector3 = s["swing_from"]
		var land := Vector3(2.0 * st.x - from.x, 0.0, 2.0 * st.z - from.z)
		var span := Vector2(land.x - from.x, land.z - from.z)
		if span.length() > 0.1:
			var toe := Vector3(ft.x - fa.x, 0.0, ft.z - fa.z)
			var land_y := -INF
			for h: Dictionary in [_ray(space, Vector3(land.x, fa.y, land.z), base_y), _ray(space, Vector3(land.x, fa.y, land.z) + toe, base_y)]:
				if not h.is_empty():
					land_y = maxf(land_y, (h.position as Vector3).y)
			var lf: float = s["swing_floor"]
			# только вверх: поднимаемся пораньше, не цепляя подступенок (вниз стопа и так
			# идёт над краем, пока пятка не сошла со ступеньки, — так плавнее)
			# (и только в настоящем шаге: стопа уже поднялась, а не дрогнула при постановке)
			s["swing_lift"] = maxf(s.get("swing_lift", 0.0), lift)
			if land_y > floor_y + 0.03:
				var prog := clampf(Vector2(fa.x - from.x, fa.z - from.z).dot(span) / span.length_squared(), 0.0, 1.0)
				var real := smoothstep(0.01, 0.04, float(s["swing_lift"]))
				var pred := lerpf(minf(lf, land_y), land_y, smoothstep(0.0, swing_up_end, prog))
				floor_y = lerpf(floor_y, maxf(floor_y, pred), real)
	var f: float = s["floor"]
	var fv: float = s.get("floor_v", 0.0)
	var g: float = s.get("floor_g", f)
	var gv: float = s.get("floor_gv", 0.0)
	if is_nan(f):
		f = floor_y
		fv = 0.0
		g = floor_y
		gv = 0.0
	else:
		# пол под стопой меняется ступеньками — стопа идёт за ним двумя пружинами подряд:
		# по времени как одна, но без толчка в начале (у одной ускорение сразу скачком).
		# Встала — быстрее, вверх — быстро (не цеплять ступеньку), вниз — мягче
		var om := (floor_plant if planted else (floor_rise if floor_y > f else floor_follow)) * FLOOR_CASCADE
		var gs := _spring(g, gv, floor_y, om, delta)
		g = gs.x
		gv = gs.y
		var fs := _spring(f, fv, g, om, delta)
		f = fs.x
		fv = fs.y
	s["floor"] = f
	s["floor_v"] = fv
	s["floor_g"] = g
	s["floor_gv"] = gv
	debug[k] = [f, lift, planted]
	s["lift"] = lift
	return [Vector3(fa.x, a.y + (f - base_y), fa.z), n if planted else Vector3.UP]


# ---------------------------------------------------------------- общее

## Голеностоп не ниже пола под пяткой, носок не ниже пола под собой
func _keep_above_floor(space: PhysicsDirectSpaceState3D, target: Vector3, toe_rel: Vector3, base_y: float) -> Vector3:
	var ha := _ray(space, target, base_y)
	if not ha.is_empty():
		target.y = maxf(target.y, (ha.position as Vector3).y + ankle_height - 0.005)
	var toe := target + toe_rel
	var ht := _ray(space, toe, base_y)
	if not ht.is_empty():
		target.y = maxf(target.y, (ht.position as Vector3).y + toe_height - toe_rel.y - 0.005)
	return target


## Поворот стопы rot (оси скелета) с наклоном по нормали пола n (мир)
func _tilted(rot: Quaternion, n: Vector3, up_l: Vector3, inv: Transform3D) -> Quaternion:
	var nl := (inv.basis * n).normalized()
	var ang := minf(up_l.angle_to(nl), deg_to_rad(max_tilt))
	if ang < 0.001:
		return rot
	return Quaternion(up_l.cross(nl).normalized(), ang) * rot


var _q: PhysicsRayQueryParameters3D ## один запрос луча на все лучи стоп


## Луч вниз через точку p (по высоте — от ног игрока) на слоях ray_mask, без самого игрока
func _ray(space: PhysicsDirectSpaceState3D, p: Vector3, base_y: float) -> Dictionary:
	var top := maxf(p.y, base_y) + ray_up
	if _q == null:
		_q = PhysicsRayQueryParameters3D.new()
		_q.exclude = [player.get_rid()]
	_q.collision_mask = ray_mask
	_q.from = Vector3(p.x, top, p.z)
	_q.to = Vector3(p.x, minf(p.y, base_y) - ray_down, p.z)
	var hit := space.intersect_ray(_q)
	# мебель с меткой no_foot_ik (диван, комод у прохода) — лучи сквозь неё, на пол под ней
	if not hit.is_empty() and hit.collider and (hit.collider as Object).has_meta("no_foot_ik"):
		var ex: Array[RID] = [player.get_rid()]
		for i in 4:
			ex.append(hit.rid)
			_q.exclude = ex
			hit = space.intersect_ray(_q)
			if hit.is_empty() or not (hit.collider and (hit.collider as Object).has_meta("no_foot_ik")):
				break
		_q.exclude = [player.get_rid()]
		if not hit.is_empty() and hit.collider and (hit.collider as Object).has_meta("no_foot_ik"):
			return {}
	if hit.is_empty() or (hit.normal as Vector3).y < 0.5:
		return {} # стена, а не пол
	return hit


## Двухзвенный IK в осях скелета: бедро и голень так, чтобы голеностоп пришёл в goal,
## стопа — с поворотом rot. Колено гнётся туда же, куда в клипе, а почти прямая нога —
## вперёд (knee_forward_bias), чтобы направление колена не плавало. Дотянуться до конца
## нельзя: у полной длины нога мягко «упирается», а не выпрямляется рывком
func _two_bone(sk: Skeleton3D, k: int, delta: float, thigh: int, calf: int, foot: int, goal: Vector3, rot: Quaternion, flat_w := 1.0) -> void:
	var gt := sk.get_bone_global_pose(thigh)
	var gc := sk.get_bone_global_pose(calf)
	var gf := sk.get_bone_global_pose(foot)
	var h := gt.origin
	var kn := gc.origin
	var an := gf.origin
	if goal.distance_to(an) < 0.0005 and gf.basis.get_rotation_quaternion().is_equal_approx(rot):
		return # клип уже там — не трогаем
	var la := h.distance_to(kn)
	var lb := kn.distance_to(an)
	var to_goal := goal - h
	var dist := to_goal.length()
	if dist < 0.0001:
		return
	var full := la + lb
	# сам клип ногу распрямляет (пятка вперёд на шаге) — это не трогаем; мягкий упор
	# только там, где IK тянет ногу дальше, чем клип
	var an_d := an.distance_to(h)
	var hard := maxf(0.9995 * full, an_d)
	var soft := minf(maxf(an_d, 0.97 * full), hard)
	var d := dist
	if d > soft:
		var room := hard - soft
		d = soft + room * (1.0 - exp(-(d - soft) / room)) if room > 0.0001 else soft
	d = maxf(d, absf(la - lb) + 0.02)
	var dir := to_goal / dist
	var pole := (kn - h) - dir * (kn - h).dot(dir)
	# «вперёд» для колена — куда колено клипа смотрит в среднем (сглажено по времени):
	# идёшь вперёд — вперёд, шагаешь боком — чуть вбок; мгновенное направление клипа на
	# почти прямой ноге «плавает» и переворачивается
	var s: Dictionary = _state[k]
	var fwd: Vector3 = s.get("knee_fwd", Vector3(0.0, 0.0, 1.0)) # модель смотрит в +Z
	var cd := (an - h).normalized()
	var cp := (kn - h) - cd * (kn - h).dot(cd)
	if cp.length() > 0.03:
		var c := cp.normalized()
		c = Vector3(c.x, 0.0, c.z).normalized() if Vector2(c.x, c.z).length() > 0.3 else fwd
		if c.dot(Vector3(0.0, 0.0, 1.0)) > -0.2: # колено назад — это переворот, не учитываем
			fwd = fwd.slerp(c, 1.0 - exp(-knee_dir_follow * delta)).normalized()
	s["knee_fwd"] = fwd
	# согнутое колено — ровно как в клипе; почти прямое — ещё и чуть вперёд
	var straight := clampf(1.0 - pole.length() / 0.04, 0.0, 1.0)
	pole += (fwd - dir * fwd.dot(dir)) * knee_forward_bias * straight * straight
	# стопа сильно не там, где в клипе (ступенька) — колено клипа смотрит куда попало и
	# переворачивается; колено человека гнётся вперёд
	var fwd_w := smoothstep(0.02, knee_forward_shift, goal.distance_to(an))
	var fp := fwd - dir * fwd.dot(dir)
	if fwd_w > 0.0 and fp.length() > 0.05:
		fp = fp.normalized()
		var pn := pole.normalized() if pole.length() > 0.0001 else fp
		pole = pn.slerp(fp, fwd_w) if pn.dot(fp) > -0.99 else fp
	if pole.length() < 0.0001:
		pole = Vector3(0.0, 0.0, 1.0)
	pole = pole.normalized()
	var cos_a := clampf((la * la + d * d - lb * lb) / (2.0 * la * d), -1.0, 1.0)
	var knee := h + dir * (la * cos_a) + pole * (la * sqrt(1.0 - cos_a * cos_a))
	var ankle := h + dir * d
	gt.basis = Basis(_arc(kn - h, knee - h)) * gt.basis
	sk.set_bone_global_pose(thigh, gt)
	var qc0 := gc.basis.get_rotation_quaternion() # голень и стопа клипа до IK
	var qf0 := gf.basis.get_rotation_quaternion()
	gc = sk.get_bone_global_pose(calf)
	var an_now := sk.get_bone_global_pose(foot).origin
	gc.basis = Basis(_arc(an_now - gc.origin, ankle - gc.origin)) * gc.basis
	sk.set_bone_global_pose(calf, gc)
	gf = sk.get_bone_global_pose(foot)
	# в шаге угол в голеностопе — как в клипе: стопа поворачивается вместе с голенью
	# (иначе высоко поднятая на спуске стопа разворачивалась относительно голени вбок)
	var follow := (gc.basis.get_rotation_quaternion() * qc0.inverse() * qf0).normalized()
	gf.basis = Basis(follow.slerp(rot, clampf(flat_w, 0.0, 1.0)))
	sk.set_bone_global_pose(foot, gf)


func _arc(from: Vector3, to: Vector3) -> Quaternion:
	var a := from.normalized()
	var b := to.normalized()
	if a.dot(b) > 0.99999:
		return Quaternion.IDENTITY
	return Quaternion(a, b)


## Пружина с критическим затуханием (без перелёта), устойчивая при любом шаге кадра:
## x догоняет target со скоростью v; omega — собственная частота, 1/с. Вернёт (x, v)
func _spring(x: float, v: float, target: float, omega: float, dt: float) -> Vector2:
	var f := 1.0 + 2.0 * dt * omega
	var oo := omega * omega
	var hoo := dt * oo
	var hhoo := dt * hoo
	var inv := 1.0 / (f + hhoo)
	return Vector2((f * x + dt * v + hhoo * target) * inv, (v + hoo * (target - x)) * inv)
