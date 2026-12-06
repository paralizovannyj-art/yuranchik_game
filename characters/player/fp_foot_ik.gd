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
## 2) Лестница (и порог, бордюр — любой перепад впереди): ноги ставятся процедурно, поверх
##    клипа (корпус остаётся из клипа, его ритм fp_body.gd подгоняет под шаги):
##     • шаг — ровно на следующую ступеньку (на быстром ходу — через одну), стопа встаёт
##       на середину проступи так, чтобы пятка и носок были на ней, а не свисали с края;
##     • стоящая стопа стоит на месте в мире до следующего шага — не скользит совсем;
##     • перенос — дугой: вверх нога сначала поднимается над ступенькой, потом идёт вперёд;
##       вниз — сначала вперёд над краем, потом опускается; носок чуть опущен;
##     • звук шага — в момент, когда стопа встала на ступеньку (player.foot_step).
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
## Чаще этого (шагов/с) по одной ступеньке не успеть — шагаем через одну
@export var max_cadence := 2.8
## Шаг по ровному в режиме лестницы (площадка, сход с лестницы), м
@export var flat_step := 0.38
## Ширина постановки стоп: от середины тела до голеностопа вбок, м
@export var foot_spread := 0.1
## Пятка позади голеностопа и носок впереди, м — стопа целиком на проступи
@export var heel_back := 0.07
@export var toe_front := 0.17
## Новый шаг начинается, когда тело подошло к передней стопе ближе этого, м
@export var step_trigger := 0.1
## Идёшь боком (направление хода почти вдоль оси «влево» тела) — приставной шаг
@export var side_step_dot := 0.75
## Боком: расстояние между стопами на одной ступеньке, м, и полширины ботинка, м
@export var side_gap := 0.15
@export var shoe_half_width := 0.05
## Задняя стопа отстала от тела больше этого — шагает, не дожидаясь, м
@export var max_behind := 0.5
## Ступенька дальше этого от передней стопы — сначала обычный шаг по ровному к ней, м
@export var max_step := 0.55
## Перенос ноги — такая доля времени шага
@export var swing_share := 0.8
## Подъём стопы над линией переноса, м, и опускание носка, градусы
@export var swing_lift := 0.06
@export var swing_pitch := 12.0
## Какую долю полной длины ноги ноги держат на лестнице (меньше — колени согнуты сильнее)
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
var _rest_rot: Array = [] # поворот стопы в позе покоя (стоит ровно, носком вперёд), оси скелета
var _toe_off: Array = [] # носок от голеностопа в позе покоя, в осях стопы
var _pelvis_off := 0.0
var _w := 0.0

# лестница
var _st_on := false
var _st_hold := 0.0 # сколько ещё держать режим лестницы, с
var _st_dir := Vector3.FORWARD
var _st_feet: Array = [] # по ноге: {p, sw, s0, s1, u, dur}
var _st_len := 0.3 # длина последнего шага, м
var _st_speed := 0.0 # сглаженная скорость по горизонтали, м/с

## Для проверки (читает пробник): по ноге — [пол под стопой, подъём, стоит?]
var debug := [[0.0, 0.0, false], [0.0, 0.0, false]]


func _setup(sk: Skeleton3D) -> bool:
	_pelvis = sk.find_bone("ValveBiped.Bip01_Pelvis")
	_legs.clear()
	_state.clear()
	_rest_rot.clear()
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
		_rest_rot.append(fr.basis.get_rotation_quaternion())
		_toe_off.append(fr.basis.inverse() * (sk.get_bone_global_rest(ids[3]).origin - fr.origin))
		_st_feet.append({"p": Vector3.ZERO, "sw": false, "s0": Vector3.ZERO, "s1": Vector3.ZERO, "u": 0.0, "dur": 0.3})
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
	_stair_update(delta, space, xf, clip_t)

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
		if stair_w > 0.0:
			var st: Array = _stair_target(k)
			target = target.lerp(st[0], stair_w)
			# носок вниз — поворот вокруг оси «влево» скелета (+X), стопа из позы покоя (ровно)
			var flat: Quaternion = Quaternion(Vector3.RIGHT, deg_to_rad(st[1])) * (_rest_rot[k] as Quaternion)
			rot = rot.slerp(_tilted(flat, st[2], up_l, inv), stair_w)
		# ни пятка, ни носок не уходят в пол под ними
		target = _keep_above_floor(space, target, xf.basis * (Basis(rot) * (_toe_off[k] as Vector3)), base_y)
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
		_two_bone(sk, ids[0], ids[1], ids[2], goal, rot)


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

func _stair_update(delta: float, space: PhysicsDirectSpaceState3D, xf: Transform3D, clip_t: Array) -> void:
	var body := player.global_position
	# настоящая скорость по горизонтали (на рампе заданная скорость идёт вдоль склона)
	var vel := player.get_real_velocity()
	vel.y = 0.0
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
		# вход на лестницу: шаги начинаются оттуда, где стопы сейчас
		_st_on = true
		for k in 2:
			var c: Vector3 = clip_t[k]
			var fy := _floor_at(space, c, c.y - ankle_height)
			_st_feet[k] = {"p": Vector3(c.x, (fy if fy > -INF else c.y - ankle_height) + ankle_height, c.z),
				"sw": false, "s0": c, "s1": c, "u": 0.0, "dur": 0.3}
	if not _st_on:
		stair_w = move_toward(stair_w, 0.0, delta / 0.3)
		stair_cadence = 0.0
		return
	# телепорт — бросаем шаги
	for k in 2:
		var p: Vector3 = (_st_feet[k] as Dictionary)["p"]
		if Vector2(p.x - body.x, p.z - body.z).length() > 1.5:
			_st_on = false
			stair_w = 0.0
			return

	# перенос идёт — двигаем; закончился — стопа встала: звук шага
	var swinging := false
	for k in 2:
		var f: Dictionary = _st_feet[k]
		if f["sw"]:
			f["u"] = float(f["u"]) + delta / maxf(float(f["dur"]), 0.05)
			if float(f["u"]) >= 1.0:
				f["sw"] = false
				f["p"] = f["s1"]
				if stair_w > 0.5 and player.has_method("foot_step"):
					player.call("foot_step", k == 0)
			else:
				swinging = true

	# новый шаг
	if moving and active and not swinging:
		var d0: float = ((_st_feet[0] as Dictionary)["p"] as Vector3 - body).dot(dir)
		var d1: float = ((_st_feet[1] as Dictionary)["p"] as Vector3 - body).dot(dir)
		var left_ax := Vector3(xf.basis.x.x, 0.0, xf.basis.x.z).normalized() # левая сторона модели
		var ld := left_ax.dot(dir)
		var foot := -1
		var hold := Vector3.ZERO
		var now_speed := minf(speed, vel.length()) # на входе сглаженная скорость ещё с разгона
		if absf(ld) > side_step_dot:
			# боком: приставной шаг — ведущая нога (с той стороны, куда идём) на следующую
			# ступеньку, вторая приставляется к ней на ту же ступеньку; ноги не перекрещиваются
			var lead := 0 if ld > 0.0 else 1
			var dl: float = d0 if lead == 0 else d1
			var dt: float = d1 if lead == 0 else d0
			var lead_p: Vector3 = (_st_feet[lead] as Dictionary)["p"]
			if dl - dt > side_gap + 0.04:
				if (dl + dt) * 0.5 < 0.0 or dt < -max_behind:
					foot = 1 - lead
					hold = _join(space, lead_p, dir)
			elif dl < step_trigger * 0.5:
				foot = lead
				hold = _foothold(space, xf, lead_p, body, dir, now_speed, lead, true)
			if foot >= 0:
				_st_len = maxf(absf((hold - lead_p).dot(dir)) * 0.5 + side_gap * 0.5, 0.1)
		else:
			# вперёд, назад, наискосок: задняя нога — на следующую ступеньку за передней
			var lead := 0 if d0 >= d1 else 1
			# тело подошло к передней стопе — или задняя слишком отстала
			if maxf(d0, d1) < step_trigger or minf(d0, d1) < -max_behind:
				var lead_p: Vector3 = (_st_feet[lead] as Dictionary)["p"]
				foot = 1 - lead
				hold = _foothold(space, xf, lead_p, body, dir, now_speed, foot, false)
				_st_len = maxf((hold - lead_p).dot(dir), 0.05)
		if foot >= 0:
			var f: Dictionary = _st_feet[foot]
			var from: Vector3 = f["p"]
			f["sw"] = true
			f["s0"] = from
			f["s1"] = hold
			f["u"] = 0.0
			f["dur"] = clampf(swing_share * Vector2(hold.x - from.x, hold.z - from.z).length() * 0.5 / speed, 0.2, 0.6)
			swinging = true
	stair_cadence = speed / maxf(_st_len, 0.05) if moving else 0.0

	# сошли с лестницы и обе стопы стоят — плавно отдаём ноги клипу
	if not active and not swinging:
		stair_w = move_toward(stair_w, 0.0, delta / 0.25)
		if stair_w <= 0.0:
			_st_on = false
	else:
		stair_w = move_toward(stair_w, 1.0, delta / 0.2)


## Цель голеностопа на лестнице: [мир, опускание носка, нормаль пола]
func _stair_target(k: int) -> Array:
	var f: Dictionary = _st_feet[k]
	if not f["sw"]:
		return [f["p"], 0.0, Vector3.UP]
	var u: float = f["u"]
	var s0: Vector3 = f["s0"]
	var s1: Vector3 = f["s1"]
	var rise := s1.y - s0.y
	var fwd_t: float
	var up_t: float
	if rise > 0.02:
		# вверх: сначала поднять стопу над ступенькой, потом вперёд
		up_t = smoothstep(0.0, 0.5, u)
		fwd_t = smoothstep(0.12, 0.95, u)
	elif rise < -0.02:
		# вниз: сначала вперёд над краем, потом опустить
		fwd_t = smoothstep(0.0, 0.7, u)
		up_t = smoothstep(0.35, 1.0, u)
	else:
		fwd_t = 1.0 - pow(1.0 - u, 2.2)
		up_t = fwd_t
	var p := s0.lerp(s1, fwd_t)
	p.y = s0.y + rise * up_t + swing_lift * sin(pow(u, 0.8) * PI)
	return [p, swing_pitch * sin(u * PI), Vector3.UP]


## Куда поставить стопу: на следующую ступеньку (или через одну) за передней стопой,
## целиком на проступь; сбоку — на ширине шага от середины тела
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
	# сколько ступенек за шаг: по одной, а если так не успеть — через одну
	var treads := 1
	var on_stairs := bool(player.get("on_stairs"))
	var along := flat_step
	var d := 0.0
	var found := 0
	var d_start := -1.0
	var d_end := -1.0
	var scan := 0.95
	var stepd := 0.02
	while d < scan:
		d += stepd
		var y := _floor_at(space, start + dir * d, cur)
		if y == -INF:
			continue
		if absf(y - cur) > riser_min:
			# проступь узкая для этой скорости (шаг по лестнице, не разгон перед ней) — через одну
			if found == 1 and treads == 1 and on_stairs and speed / maxf(d - stepd * 0.5 - d_start, 0.05) > max_cadence:
				treads = 2 # по одной ступеньке не успеть — эту проступь перешагиваем
			if found == treads:
				d_end = d - stepd * 0.5
				break
			found += 1
			cur = y
			d_start = d - stepd * 0.5
	if found >= 1 and d_start > 0.0:
		if d_end < 0.0:
			d_end = d_start + 0.45 # длинная проступь, площадка
		# сколько стопы от голеностопа назад и вперёд по ходу: идёшь носком вперёд — пятка/носок,
		# спиной — наоборот, боком — полширины ботинка; боком позади ещё место для второй ноги
		var fwd_h := Vector3(xf.basis.z.x, 0.0, xf.basis.z.z).normalized()
		var fd := fwd_h.dot(dir)
		var back_ext := lerpf(shoe_half_width, heel_back if fd > 0.0 else toe_front, absf(fd))
		var front_ext := lerpf(shoe_half_width, toe_front if fd > 0.0 else heel_back, absf(fd))
		if sidestep:
			back_ext += side_gap
		var lo := d_start + back_ext + 0.02
		var hi := d_end - front_ext - 0.01
		along = clampf((d_start + d_end) * 0.5 - 0.03, lo, hi) if lo <= hi else (d_start + d_end) * 0.5
		if treads == 1 and lo > (max_step + side_gap if sidestep else max_step):
			# до ступеньки ещё далеко — обычный шаг по ровному, носок не доходит до края
			along = clampf(d_start - front_ext - 0.03, 0.15, flat_step)
			cur = _floor_at(space, start + dir * along, start.y)
			if cur == -INF:
				cur = start.y
	var hold := start + dir * along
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
func _two_bone(sk: Skeleton3D, thigh: int, calf: int, foot: int, goal: Vector3, rot: Quaternion) -> void:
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
	var fwd := Vector3(0.0, 0.0, 1.0) # модель смотрит в +Z
	var pole := (kn - h) - dir * (kn - h).dot(dir)
	# согнутое колено — ровно как в клипе; почти прямое — ещё и чуть вперёд
	var straight := clampf(1.0 - pole.length() / 0.04, 0.0, 1.0)
	pole += (fwd - dir * fwd.dot(dir)) * knee_forward_bias * straight * straight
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
