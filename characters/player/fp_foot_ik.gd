extends SkeletonModifier3D
class_name FPFootIK
## Стопы на земле поверх клипа (foot IK): работает после AnimationPlayer и fp_body_pose.gd,
## сам клип не меняет — только ставит ноги на настоящий пол под ними.
##
## Два режима, между ними плавный переход:
##
## 1) Обычная ходьба (клип). Клип рассчитан на ровный пол на высоте ног игрока; на неровном
##    полу, склоне, пороге пол под стопой другой. Для каждой ноги каждый кадр:
##     • лучи вниз под пяткой и носком (только слой настоящей геометрии — рампу лестниц лучи
##       не видят); пол под стопой — выше из двух;
##     • подъём стопы в шаге из клипа сохраняется — стопа идёт над настоящим полом так же,
##       как в клипе над ровным;
##     • пока стопа стоит плоско, она чуть «прилипает» к месту в мире — не больше чем на
##       max_pin от клипа (в самом клипе стопа за шаг проезжает ~2.5 см), а после отрыва
##       пятки плавно отпускается. Жёсткое удержание тянуло ногу в струну и на отрыве
##       дёргало её — поэтому только мягкое;
##     • ни пятка, ни носок не уходят в пол.
##
## 2) Лестница (и порог, бордюр — любой перепад впереди). Шаг целиком из клипа: когда стопа
##    отрывается и встаёт, как перекатывается с пятки на носок, как высоко поднимается —
##    это одобренный клип (fp_body.gd подгоняет его темп: шаг на ступеньку). Поверх только:
##     • куда стопа встанет: на следующую ступеньку, целиком на проступь, а не на край;
##       боком — приставной шаг; наискосок — ступенька ищется по линии своей стопы;
##     • стоящая стопа не едет по ступеньке: пока пятка на полу, на месте голеностоп,
##       пятка пошла вверх — на месте носок (как в клипе стопа перекатывается);
##     • в переносе стопа идёт от места отрыва к месту постановки так же плавно, как в клипе;
##       вверх — сначала поднимается над ступенькой, вниз — сначала проходит над краем;
##     • звук шага — в момент, когда стопа встала (player.foot_step).
##
## Общее: таз опускается настолько, чтобы ноги дотягивались; бедро и голень — двухзвенный IK
## (колено гнётся вперёд, нога никогда не выпрямляется рывком в струну); стопа наклоняется по
## полу. В воздухе IK плавно выключается — ноги как в клипе.
## Значения задаёт fp_body.gd: player, grounded; fp_body.gd читает stair_w и stair_cadence.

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
@export var floor_follow := 18.0
@export var floor_rise := 35.0
## В переносе пол ищется ещё и на столько впереди носка, м
@export var toe_ahead := 0.1
## Наибольший поворот стопы по наклону пола, градусы
@export var max_tilt := 35.0

@export_group("Лестница")
## Перепад пола, который считается ступенькой, м
@export var riser_min := 0.04
## Как далеко впереди ищем ступеньку, чтобы заранее перейти на шаги по ступенькам, м
@export var look_ahead := 0.5
## Ширина постановки стоп: от середины тела до голеностопа вбок, м
@export var foot_spread := 0.1
## Пятка позади голеностопа и носок впереди, м — стопа целиком на проступи
@export var heel_back := 0.07
@export var toe_front := 0.17
## Идёшь боком (направление хода почти вдоль оси «влево» тела) — приставной шаг
@export var side_step_dot := 0.75
## Боком: расстояние между стопами на одной ступеньке, м, и полширины ботинка, м
@export var side_gap := 0.15
@export var shoe_half_width := 0.05
## Стопа клипа едет вперёд относительно тела быстрее этого — она в переносе, м/с
@export var swing_v := 0.25
## Стопа встаёт впереди тела на столько (полшага), м
@export var half_step := 0.15
## Какую долю полной длины ноги ноги держат на лестнице (меньше — колени согнуты сильнее)
@export var max_stair_speed := 1.2 ## м/с: быстрее по лестнице не ходят, всплески скорости обрезаются
@export var half_step_down := -0.02 ## на спуске — опорная стопа проходит под телом, а не впереди
@export var min_step_len := 0.25 ## м: короче шаг по лестнице не считается (темп не взлетает)
@export var max_step_len := 0.45 ## м: длиннее — тоже (широкие проступи — всё равно шаг, а не прыжок)
@export var stair_reach := 0.94

@export_group("Таз")
## Насколько таз может опуститься / подняться, м
@export var pelvis_down_max := 0.45
@export var pelvis_up_max := 0.15
## Как быстро таз догоняет нужную высоту, 1/с
@export var pelvis_follow := 12.0

@export_group("Колено")
## Насколько колено тянется вперёд, когда нога почти прямая (иначе направление колена
## «плавает» и нога дрожит), м
@export var knee_forward_bias := 0.08

## Игрок — его коллизия не попадает в лучи, его скорость и «на лестнице» ведут шаги
var player: CharacterBody3D
## 1 — на земле (IK в полную силу), 0 — в воздухе (ноги как в клипе)
var grounded := 1.0
## 0..1 — насколько ноги сейчас идут по ступенькам (читает fp_body.gd)
var stair_w := 0.0
## Шагов в секунду на лестнице сейчас (fp_body.gd подгоняет под это ритм корпуса)
var stair_cadence := 0.0

const LEGS := [
	["ValveBiped.Bip01_L_Thigh", "ValveBiped.Bip01_L_Calf", "ValveBiped.Bip01_L_Foot", "ValveBiped.Bip01_L_Toe0"],
	["ValveBiped.Bip01_R_Thigh", "ValveBiped.Bip01_R_Calf", "ValveBiped.Bip01_R_Foot", "ValveBiped.Bip01_R_Toe0"],
]

var _pelvis := -1
var _legs: Array = [] # [thigh, calf, foot, toe]
var _state: Array = [] # обычная ходьба, по ноге
var _toe_off: Array = [] # носок от голеностопа в позе покоя, в осях стопы
var _pelvis_off := 0.0
var _w := 0.0

# лестница
var _st_on := false
var _st_hold := 0.0 # сколько ещё держать режим лестницы, с
var _st_dir := Vector3.FORWARD
var _st_feet: Array = [] # по ноге: {p, sw, s0, s1, u, dur}
var _st_len := 0.3 # глубина ступеньки по ходу (длина шага), м
var _st_speed := 0.0 # сглаженная скорость по горизонтали, м/с
var _st_swing_t := 0.35 # сколько длится перенос стопы в клипе сейчас, с

## Для проверки (читает пробник): по ноге — [пол под стопой, подъём, стоит?]
var debug := [[0.0, 0.0, false], [0.0, 0.0, false]]


func _setup(sk: Skeleton3D) -> bool:
	_pelvis = sk.find_bone("ValveBiped.Bip01_Pelvis")
	_legs.clear()
	_state.clear()
	_toe_off.clear()
	_st_feet.clear()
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
		_st_feet.append({"init": false})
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
		_st_on = false
		_st_hold = 0.0
		stair_w = 0.0
		stair_cadence = 0.0
		for s: Dictionary in _state:
			s["locked"] = false
			s["pin_w"] = 0.0
			s["floor"] = NAN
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

	# --- лестница: процедурные шаги ---
	_stair_update(delta, space, xf, sk, base_y, clip_t)

	# --- итоговые цели: голеностоп (мир) и поворот стопы (оси скелета) ---
	var targets := []
	var rots := []
	for k in 2:
		var ids: Array = _legs[k]
		var anim_rot := sk.get_bone_global_pose(ids[2]).basis.get_rotation_quaternion()
		var s: Dictionary = _state[k]
		s["normal"] = (s["normal"] as Vector3).slerp(clip_n[k], 1.0 - exp(-floor_follow * delta))
		var target: Vector3 = clip_t[k]
		var rot := _tilted(anim_rot, s["normal"], up_l, inv)
		if stair_w > 0.0 and bool((_st_feet[k] as Dictionary).get("init", false)):
			target = target.lerp(_stair_target(k), stair_w) # поворот стопы — из клипа
		# ни пятка, ни носок не уходят в пол под ними
		# (не мгновенно: носок задел край — стопа поднимается за пару кадров, а не прыжком)
		var pushed := _keep_above_floor(space, target, xf.basis * (Basis(rot) * (_toe_off[k] as Vector3)), base_y)
		var push := pushed.y - target.y
		var prev_push: float = s.get("push", 0.0)
		push = lerpf(prev_push, push, 1.0 - exp(-(40.0 if push > prev_push else 15.0) * delta))
		s["push"] = push
		target.y += push
		targets.append(target)
		rots.append(rot)

	# --- таз ---
	var want := 0.0
	var offs := []
	for k in 2:
		var a := xf * sk.get_bone_global_pose((_legs[k] as Array)[2]).origin
		offs.append((targets[k] as Vector3).y - a.y)
	var want_clip := minf(offs[0], offs[1])
	want = want_clip
	if stair_w > 0.0:
		want = lerpf(want_clip, _stair_pelvis(sk, xf, targets), stair_w)
	want = clampf(want, -pelvis_down_max, pelvis_up_max)
	_pelvis_off = lerpf(_pelvis_off, want, 1.0 - exp(-pelvis_follow * delta))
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
		_two_bone(sk, ids[0], ids[1], ids[2], goal, rot, stair_w)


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
	if is_nan(f) or planted:
		f = floor_y # стоит — ровно на полу под ней
	elif floor_y > f:
		f = lerpf(f, floor_y, 1.0 - exp(-floor_rise * delta)) # выше — поднимаем быстро
	else:
		f = lerpf(f, floor_y, 1.0 - exp(-floor_follow * delta)) # ниже — опускаем плавно
	s["floor"] = f
	debug[k] = [f, lift, planted]
	return [Vector3(fa.x, a.y + (f - base_y), fa.z), n if planted else Vector3.UP]


# ---------------------------------------------------------------- лестница

func _stair_update(delta: float, space: PhysicsDirectSpaceState3D, xf: Transform3D, sk: Skeleton3D,
		base_y: float, clip_t: Array) -> void:
	var body := player.global_position
	# настоящая скорость по горизонтали (на рампе заданная скорость идёт вдоль склона)
	var vel := player.get_real_velocity()
	vel.y = 0.0
	# о край ступеньки тело на кадр дёргается быстрее, чем идёт — такие всплески не берём
	vel = vel.limit_length(max_stair_speed)
	_st_speed = lerpf(_st_speed, vel.length(), 1.0 - exp(-8.0 * delta))
	var speed := _st_speed
	var moving := speed > 0.2
	if vel.length() > 0.2:
		_st_dir = vel.normalized()
	var dir := _st_dir
	var want_on: bool = bool(player.get("on_stairs")) or (moving and _step_ahead(space, body, dir))
	if want_on:
		_st_hold = 0.3
	else:
		_st_hold = maxf(_st_hold - delta, 0.0)
	var active := _st_hold > 0.0

	if active and not _st_on:
		_st_on = true
		for k in 2:
			(_st_feet[k] as Dictionary)["init"] = false
	if not _st_on:
		stair_w = move_toward(stair_w, 0.0, delta / 0.3)
		stair_cadence = 0.0
		return
	# телепорт — бросаем шаги
	for k in 2:
		var o: Vector3 = (_st_feet[k] as Dictionary).get("out", body)
		if bool((_st_feet[k] as Dictionary).get("init", false)) and Vector2(o.x - body.x, o.z - body.z).length() > 1.5:
			_st_on = false
			stair_w = 0.0
			return

	# Когда стопа отрывается и встаёт, как она перекатывается с пятки на носок и как высоко
	# поднимается — всё из клипа. Здесь только: куда она встанет (на какую ступеньку) и что
	# стоящая стопа не едет по ступеньке
	var swinging := false
	for k in 2:
		var f: Dictionary = _st_feet[k]
		var ids: Array = _legs[k]
		var a := xf * sk.get_bone_global_pose(ids[2]).origin
		var t := xf * sk.get_bone_global_pose(ids[3]).origin
		var heel_lift := a.y - base_y - ankle_height
		var toe_lift := t.y - base_y - toe_height
		var contact := minf(heel_lift, toe_lift) < plant_lift
		var off := (a - xf.origin).dot(dir) # где стопа клипа вдоль хода относительно тела
		var toe_rel := t - a
		# стопа клипа относительно тела: едет назад — стоит на земле, вперёд — переносится
		# (по высоте не понять: в клипе носок в середине переноса почти касается пола)
		var prev_off: float = f.get("prev_off", off)
		var off_v := (off - prev_off) / maxf(delta, 0.001)
		f["prev_off"] = off
		if not bool(f.get("init", false)):
			# вход на лестницу: стопы — там, где их ставит клип на настоящем полу
			var c: Vector3 = clip_t[k]
			var fy := _floor_at(space, c, c.y - ankle_height)
			if fy == -INF:
				fy = c.y - ankle_height
			f["init"] = true
			f["out"] = c
			f["p"] = c
			f["floor"] = fy
			f["toe_pin"] = false
			f["land_off"] = NAN
			f["stance"] = contact
			if not contact:
				_lift_off(f, k, off, space, xf, body, dir, speed, moving, vel, clip_t)
		if f["stance"]:
			if off_v > swing_v and minf(heel_lift, toe_lift) > 0.0:
				_lift_off(f, k, off, space, xf, body, dir, speed, moving, vel, clip_t)
			elif heel_lift > plant_lift:
				# пятка пошла вверх — стопа перекатывается на носок: на месте стоит носок
				if not f["toe_pin"]:
					f["toe_pin"] = true
					f["toe"] = (f["out"] as Vector3) + toe_rel
				f["out"] = (f["toe"] as Vector3) - toe_rel
			else:
				f["toe_pin"] = false
				var pp: Vector3 = f["p"]
				var cv: Vector3 = f.get("catch", Vector3.ZERO)
				cv *= exp(-delta / 0.06)
				f["catch"] = cv
				f["out"] = Vector3(pp.x, float(f["floor"]) + ankle_height + maxf(heel_lift, 0.0), pp.z) + cv
		if not f["stance"]:
			var off0: float = f["off0"]
			# где стопа клипа встанет (вдоль хода): с прошлого шага, а для первого — по месту
			# отрыва (в клипе ходьбы стопа встаёт на ~0.63 от того, насколько позади оторвалась)
			var land: float = f["land_off"] if not is_nan(f["land_off"]) else -0.63 * off0
			var span := maxf(land - off0, 0.15)
			var u := clampf((off - off0) / span, float(f["s"]), 1.0)
			f["sw_t"] = float(f.get("sw_t", 0.0)) + delta
			# стопа клипа дошла до самой передней точки и поехала назад — встала
			if off_v < 0.0 and float(f["sw_t"]) > 0.08:
				if u > 0.5:
					_st_swing_t = lerpf(_st_swing_t, clampf(float(f["sw_t"]), 0.15, 0.8), 0.5)
				f["stance"] = true
				f["toe_pin"] = false
				if u > 0.5:
					f["land_off"] = off
				var o: Vector3 = f["out"]
				if u > 0.6:
					# почти дошла — встаёт на выбранное место, остаток догоняет за пару кадров
					var s1: Vector3 = f["s1"]
					f["p"] = s1
					f["floor"] = f["f1"]
					f["catch"] = o - Vector3(s1.x, float(f["f1"]) + ankle_height + maxf(heel_lift, 0.0), s1.z)
				else:
					# шаг на входе или прерванный — встаёт там, где сейчас
					var fy := _floor_at(space, o, float(f["f0"]))
					f["p"] = o
					f["floor"] = fy if fy > -INF else float(f["f0"])
					f["catch"] = Vector3(0.0, o.y - (float(f["floor"]) + ankle_height + maxf(heel_lift, 0.0)), 0.0)
				f["out"] = Vector3(o)
				if stair_w > 0.5 and player.has_method("foot_step"):
					player.call("foot_step", k == 0)
			else:
				f["s"] = u
				var s0: Vector3 = f["s0"]
				var s1: Vector3 = f["s1"]
				var f0: float = f["f0"]
				var rise: float = float(f["f1"]) - f0
				var sv := u
				var clear := 0.0
				if rise > 0.02:
					sv = smoothstep(0.0, 0.6, u) # вверх: стопа сначала поднимается над ступенькой
					clear = 0.04 * sin(u * PI)
				elif rise < -0.02:
					sv = smoothstep(0.3, 1.0, u) # вниз: сначала над краем, потом опускается
				var h := s0.lerp(s1, u)
				h.y = f0 + rise * sv + ankle_height + maxf(heel_lift, 0.0) + clear
				# стопа оторвалась с носка — разницу высот гасим в первой половине переноса
				if is_nan(float(f.get("ly", NAN))):
					f["ly"] = (f["out"] as Vector3).y - h.y
				h.y += float(f["ly"]) * (1.0 - smoothstep(0.0, 0.5, u))
				f["out"] = h
				swinging = true
	# темп — шаг на каждую ступеньку: от глубины ступеньки, а не от длины прошлого шага
	# (иначе длинный шаг замедляет клип, медленный клип удлиняет шаг — ноги отстают)
	var cad := speed / clampf(_st_len, min_step_len, max_step_len) if moving else 0.0
	stair_cadence = lerpf(stair_cadence, cad, 1.0 - exp(-4.0 * delta))

	# сошли с лестницы и обе стопы стоят — плавно отдаём ноги клипу
	if not active and not swinging:
		stair_w = move_toward(stair_w, 0.0, delta / 0.25)
		if stair_w <= 0.0:
			_st_on = false
	else:
		stair_w = move_toward(stair_w, 1.0, delta / 0.2)


## Стопа k оторвалась: запоминаем, откуда, и выбираем, на какую ступеньку она встанет
func _lift_off(f: Dictionary, k: int, off: float, space: PhysicsDirectSpaceState3D, xf: Transform3D,
		body: Vector3, dir: Vector3, speed: float, moving: bool, vel: Vector3, clip_t: Array) -> void:
	f["stance"] = false
	f["toe_pin"] = false
	f["s0"] = f["out"]
	f["f0"] = f["floor"]
	f["off0"] = off
	f["s"] = 0.0
	f["sw_t"] = 0.0
	f["catch"] = Vector3.ZERO
	f["ly"] = NAN
	var other: Dictionary = _st_feet[1 - k]
	var op: Vector3 = other.get("out", clip_t[1 - k])
	var me: Vector3 = f["out"]
	var hold: Vector3
	if not moving:
		# на месте (поворот) — туда, куда ставит клип
		var c: Vector3 = clip_t[k]
		var fy := _floor_at(space, c, float(f["floor"]))
		hold = Vector3(c.x, (fy if fy > -INF else float(f["floor"])) + ankle_height, c.z)
	else:
		var now_speed := minf(speed, vel.length()) # на входе сглаженная скорость ещё с разгона
		var left_ax := Vector3(xf.basis.x.x, 0.0, xf.basis.x.z).normalized() # левая сторона модели
		var ld := left_ax.dot(dir)
		# ищем от той стопы, что впереди по ходу
		var from := op if (op - me).dot(dir) >= 0.0 else me
		if absf(ld) > side_step_dot and k != (0 if ld > 0.0 else 1) and (op - me).dot(dir) > 0.0:
			hold = _join(space, op, dir) # боком: вторая нога приставляется к ведущей
		else:
			hold = _foothold(space, xf, from, body, dir, now_speed, k, absf(ld) > side_step_dot)
	f["s1"] = hold
	f["f1"] = hold.y - ankle_height


## Цель голеностопа на лестнице (мир)
func _stair_target(k: int) -> Vector3:
	return (_st_feet[k] as Dictionary).get("out", Vector3.ZERO)


## Куда поставить стопу: на ту ступеньку впереди передней стопы, где стопа окажется на
## полшага впереди тела к концу переноса, целиком на проступь; сбоку — на ширине шага
func _foothold(space: PhysicsDirectSpaceState3D, xf: Transform3D, lead_p: Vector3,
		body: Vector3, dir: Vector3, speed: float, foot: int, sidestep: bool) -> Vector3:
	# сбоку: левая нога — слева от линии хода, правая — справа (идёшь боком — обе на ней)
	var perp := Vector3(-dir.z, 0.0, dir.x)
	var left_axis := xf.basis.x # модель смотрит в +Z, её левая сторона — +X
	var side: float
	var lp := left_axis.dot(perp)
	if sidestep:
		side = 0.0 # боком обе стопы на линии хода
	elif absf(lp) > 0.35:
		side = signf(lp) * (1.0 if foot == 0 else -1.0)
	else:
		var lead_side := signf((lead_p - body).dot(perp))
		side = -lead_side if lead_side != 0.0 else 1.0
	var lat := body.dot(perp) + side * foot_spread
	# ступеньки ищем по той линии, на которую встанет эта стопа (наискосок соседняя линия
	# пересекает край ступеньки в другом месте)
	var start := Vector3(lead_p.x, lead_p.y - ankle_height, lead_p.z)
	start += perp * (lat - start.dot(perp))
	var cur := _floor_at(space, start, start.y)
	if cur == -INF:
		cur = start.y
	# куда стопе нужно встать относительно тела: туда, где будет тело к концу переноса,
	# и ещё полшага вперёд — так стопы не отстают от тела и не убегают вперёд
	# проступи вдоль линии стопы: [начало, конец, высота]; первая — та, где стоит передняя нога
	var treads := []
	var seg_start := -INF
	var d := 0.0
	var stepd := 0.02
	while d < 1.3:
		d += stepd
		var y := _floor_at(space, start + dir * d, cur)
		if y == -INF or absf(y - cur) <= riser_min:
			continue
		treads.append([seg_start, d - stepd * 0.5, cur])
		seg_start = d - stepd * 0.5
		cur = y
	treads.append([seg_start, INF, cur])
	# вниз стопу не выносим вперёд: тело опускается на неё сверху, а не догоняет
	var down := float(treads[treads.size() - 1][2]) < float(treads[0][2]) - riser_min
	var want_d := (body + dir * (speed * _st_swing_t + (half_step_down if down else half_step)) - start).dot(dir)
	# сколько стопы от голеностопа назад и вперёд по ходу: идёшь носком вперёд — пятка/носок,
	# спиной — наоборот, боком — полширины ботинка; боком позади ещё место для второй ноги
	var fwd_h := Vector3(xf.basis.z.x, 0.0, xf.basis.z.z).normalized()
	var fd := fwd_h.dot(dir)
	var back_ext := lerpf(shoe_half_width, heel_back if fd > 0.0 else toe_front, absf(fd))
	var front_ext := lerpf(shoe_half_width, toe_front if fd > 0.0 else heel_back, absf(fd))
	if sidestep:
		back_ext += side_gap
	# из всех проступей — та, где стопа встанет ближе всего к нужному месту, целиком на ней
	var along := clampf(want_d, 0.15, 0.6)
	var best := INF
	for tr: Array in treads:
		var lo: float = maxf(float(tr[0]) + back_ext + 0.02, 0.12) # не ближе 12 см к передней ноге
		var hi: float = minf(float(tr[1]) - front_ext - 0.04, 0.9) # носок не на краю следующей
		var cand: float
		if lo <= hi:
			cand = clampf(want_d, lo, hi)
		elif float(tr[1]) - float(tr[0]) > 0.15 and float(tr[0]) > 0.0:
			cand = maxf(hi, float(tr[0]) + 0.03) # не помещается — носок на проступи, пятка свисает
		else:
			continue
		if absf(cand - want_d) < best:
			best = absf(cand - want_d)
			along = cand
			cur = tr[2]
	var hold := start + dir * along
	# глубина ступеньки по ходу — по ней темп шагов
	for tr: Array in treads:
		if float(tr[0]) > -INF and float(tr[1]) < INF:
			_st_len = lerpf(_st_len, float(tr[1]) - float(tr[0]), 0.5)
			break
	# высота: пятка и носок должны быть на одной проступи; свисает за край или упёрлась
	# в подступёнок — чуть сдвигаем стопу вдоль хода; не вышло — по более высокой точке
	var fwd := Vector3(xf.basis.z.x, 0.0, xf.basis.z.z).normalized()
	var fy := -INF
	for sh: float in [0.0, -0.03, 0.03, -0.06, 0.06, -0.09, 0.09]:
		var c := hold + dir * sh
		var y1 := _floor_at(space, c - fwd * heel_back, cur)
		var y2 := _floor_at(space, c + fwd * toe_front, cur)
		if y1 > -INF and y2 > -INF and absf(y1 - cur) < riser_min and absf(y2 - cur) < riser_min:
			hold = c
			fy = maxf(y1, y2)
			break
	if fy == -INF:
		fy = maxf(_floor_at(space, hold - fwd * heel_back, cur), _floor_at(space, hold + fwd * toe_front, cur))
	if fy == -INF:
		fy = cur
	hold.y = fy + ankle_height
	return hold


## Приставить вторую ногу к ведущей (боком): на ту же ступеньку, позади неё по ходу
func _join(space: PhysicsDirectSpaceState3D, lead_p: Vector3, dir: Vector3) -> Vector3:
	var lead_floor := lead_p.y - ankle_height
	var gap := side_gap
	var hold := lead_p - dir * gap
	var fy := _floor_at(space, hold, lead_floor)
	if fy == -INF or absf(fy - lead_floor) > riser_min:
		# позади ведущей ноги уже край ступеньки — ставим вплотную
		gap = shoe_half_width * 2.0 + 0.01
		hold = lead_p - dir * gap
		fy = _floor_at(space, hold, lead_floor)
		if fy == -INF:
			fy = lead_floor
	hold.y = fy + ankle_height
	return hold


## Впереди перепад пола (ступенька вверх или вниз)
func _step_ahead(space: PhysicsDirectSpaceState3D, body: Vector3, dir: Vector3) -> bool:
	var here := _floor_at(space, body, body.y)
	if here == -INF:
		return false
	var d := 0.1
	while d <= look_ahead + 0.001:
		var y := _floor_at(space, body + dir * d, here)
		if y != -INF and absf(y - here) > riser_min:
			return true
		d += 0.1
	return false


## Таз на лестнице: как можно выше, но чтобы обе ноги дотягивались до своих целей,
## чуть согнув колени (stair_reach)
func _stair_pelvis(sk: Skeleton3D, xf: Transform3D, targets: Array) -> float:
	var best := INF
	for k in 2:
		var ids: Array = _legs[k]
		var h := xf * sk.get_bone_global_pose(ids[0]).origin
		var la := sk.get_bone_global_pose(ids[0]).origin.distance_to(sk.get_bone_global_pose(ids[1]).origin)
		var lb := sk.get_bone_global_pose(ids[1]).origin.distance_to(sk.get_bone_global_pose(ids[2]).origin)
		var r := (la + lb) * stair_reach
		var t: Vector3 = targets[k]
		var hz := Vector2(t.x - h.x, t.z - h.z).length()
		var dy := t.y + sqrt(maxf(r * r - hz * hz, 0.0)) - h.y
		best = minf(best, dy)
	return best


# ---------------------------------------------------------------- общее

## Высота пола под точкой (луч сверху вниз от уровня ref), -INF — пола нет
func _floor_at(space: PhysicsDirectSpaceState3D, p: Vector3, ref: float) -> float:
	var h := _ray(space, Vector3(p.x, ref + ankle_height, p.z), ref)
	return (h.position as Vector3).y if not h.is_empty() else -INF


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


## Луч вниз через точку p (по высоте — от ног игрока) на слоях ray_mask, без самого игрока
func _ray(space: PhysicsDirectSpaceState3D, p: Vector3, base_y: float) -> Dictionary:
	var top := maxf(p.y, base_y) + ray_up
	var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, top, p.z), Vector3(p.x, minf(p.y, base_y) - ray_down, p.z), ray_mask)
	q.exclude = [player.get_rid()]
	var hit := space.intersect_ray(q)
	if hit.is_empty() or (hit.normal as Vector3).y < 0.5:
		return {} # стена, а не пол
	return hit


## Двухзвенный IK в осях скелета: бедро и голень так, чтобы голеностоп пришёл в goal,
## стопа — с поворотом rot. Колено гнётся туда же, куда в клипе, а почти прямая нога —
## вперёд (knee_forward_bias), чтобы направление колена не плавало. Дотянуться до конца
## нельзя: у полной длины нога мягко «упирается», а не выпрямляется рывком
func _two_bone(sk: Skeleton3D, thigh: int, calf: int, foot: int, goal: Vector3, rot: Quaternion, fwd_w := 0.0) -> void:
	var gt := sk.get_bone_global_pose(thigh)
	var gc := sk.get_bone_global_pose(calf)
	var gf := sk.get_bone_global_pose(foot)
	var h := gt.origin
	var kn := gc.origin
	var an := gf.origin
	if fwd_w <= 0.0 and goal.distance_to(an) < 0.0005 and gf.basis.get_rotation_quaternion().is_equal_approx(rot):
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
	var fwd := Vector3(0.0, 0.0, 1.0) # модель смотрит в +Z
	var pole := (kn - h) - dir * (kn - h).dot(dir)
	# согнутое колено — ровно как в клипе; почти прямое — ещё и чуть вперёд
	var straight := clampf(1.0 - pole.length() / 0.04, 0.0, 1.0)
	pole += (fwd - dir * fwd.dot(dir)) * knee_forward_bias * straight * straight
	if fwd_w > 0.0:
		# на лестнице стопы стоят не там, где в клипе, и колено клипа смотрит куда попало —
		# колено гнётся вперёд, как у человека
		var fp := fwd - dir * fwd.dot(dir)
		if fp.length() > 0.05 and pole.length() > 0.0001:
			pole = pole.normalized().slerp(fp.normalized(), fwd_w) if pole.normalized().dot(fp.normalized()) > -0.99 else fp
		elif fp.length() > 0.05:
			pole = fp
	if pole.length() < 0.0001:
		pole = Vector3(0.0, 0.0, 1.0)
	pole = pole.normalized()
	var cos_a := clampf((la * la + d * d - lb * lb) / (2.0 * la * d), -1.0, 1.0)
	var knee := h + dir * (la * cos_a) + pole * (la * sqrt(1.0 - cos_a * cos_a))
	var ankle := h + dir * d
	gt.basis = Basis(_arc(kn - h, knee - h)) * gt.basis
	sk.set_bone_global_pose(thigh, gt)
	gc = sk.get_bone_global_pose(calf)
	var an_now := sk.get_bone_global_pose(foot).origin
	gc.basis = Basis(_arc(an_now - gc.origin, ankle - gc.origin)) * gc.basis
	sk.set_bone_global_pose(calf, gc)
	gf = sk.get_bone_global_pose(foot)
	gf.basis = Basis(rot)
	sk.set_bone_global_pose(foot, gf)


func _arc(from: Vector3, to: Vector3) -> Quaternion:
	var a := from.normalized()
	var b := to.normalized()
	if a.dot(b) > 0.99999:
		return Quaternion.IDENTITY
	return Quaternion(a, b)
