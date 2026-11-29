extends CharacterBody3D
class_name CoFPlayer
## Передвижение игрока от первого лица — перенос механики Cry of Fear
## (декомпиляция DeCoF: pm_shared.c, player.cpp StaminaThink/Dodge/TripOver, view.cpp).
##
## Всё считается в единицах Half-Life (дюймы, u/s), как в оригинале, и переводится
## в метры только на входе/выходе (1 u = 0.0254 м). Так числа совпадают с CoF один в один.
##
## Управление (как в CoF): WASD — ходьба, Shift — спринт, Ctrl/C — присесть,
## Пробел — прыжок, Alt + направление или двойное нажатие направления — рывок.
##
## Что перенесено:
##  • скорости из skill.cfg CoF — это проценты от команды движения (cl_forwardspeed 300,
##    потолок sv_maxspeed 300): шаг 75% ≈ 5.7 м/с, спринт 125% → потолок 7.6 м/с
##    (всё умножается на speed_scale — по умолчанию 0.6, медленнее CoF),
##    лестница 50%, без сил 45%, присев ещё ×0.333;
##  • разгон/трение HL (accelerate 10, friction 4, stopspeed 100, edgefriction 2);
##  • при спринте нельзя идти боком, по диагонали скорость вперёд делится пополам;
##  • выносливость 0–100: старт спринта −5, бег −2 каждые 0.1 с, отдых +1 / 0.25 с
##    (присев +2), на нуле — одышка, 5 с без восстановления и медленный шаг;
##  • рывок: −15 выносливости, 600 u/s в сторону, перезарядка 1 с;
##  • спринт на лестнице (узлы в группе "stairs") — спотыкаешься и падаешь на 0.8 с;
##  • приседание HL: 0.4 с плавно, скорость ×0.333;
##  • прыжок 45 u (≈1.14 м), без «пого» — надо отпустить пробел;
##  • «пружинная» тряска камеры CoF (damping 9, spring 65): от каждого шага,
##    приземления, рывка, падения;
##  • шаги по таймеру CoF: 375 мс шаг, 300 спринт, 410 без сил, +100 присев;
##    звук по поверхности, шорох рюкзака, ползком — шорох одежды;
##  • тяжёлое дыхание на спринте (BreatheThink);
##  • урон от падения HL (с 580 u/s), при здоровье < 25 — хромота и сердцебиение;
##  • наклон при стрейфе (rollangle 2);
##  • качание головы CoF (V_CalcBob: cl_bob 0.01, cl_bobcycle 0.8, cl_bobup 0.5);
##  • ступеньки CoF: камера догоняет тело со скоростью 150 u/s, отстаёт не больше 18 u;
##  • камера считается каждый кадр между тиками физики (не из CoF),
##    толчки от шагов слабее (step_punch_scale) и чередуются по ногам;
##    с выключенным cof_camera — прежнее мягкое покачивание и пружина на ступеньках;
##  • при спринте угол обзора чуть шире (CoF: 90 → 95).
##
## Реализм поверх CoF (группа «Реализм», выключается флажком realistic):
##  • разгон и торможение плавные (тело с весом), бег набирается дольше шага;
##  • бег только вперёд (Shift без W не работает), но A/D на бегу уводят в сторону по диагонали;
##  • резкий поворот мышью на бегу гасит скорость, камера наклоняется в поворот;
##  • в прыжке почти не рулишь; прыжок стоит выносливости, присев/без сил — не прыгнуть;
##  • приземление гасит скорость, с высоты — ещё и тяжело идти пару мгновений;
##  • в горку медленнее; когда выдыхаешься (мало сил) — бег сам замедляется;
##  • шаги реже, пока разгоняешься или тормозишь;
##  • одышка по усталости: свежий бежит тихо, устал — громче и чаще,
##    после остановки ещё отдыхивается и затихает (в CoF — сразу на всю и обрывается).

const U := 0.0254 # метров в одной единице Half-Life

# --- скорости CoF (skill.cfg: sk_primary/sprint/stair/secondary_speed) ---
@export_group("Скорости CoF (% от команды движения, как pev->maxspeed в CoF)")
## Общий множитель скорости: 1 = как в CoF (шаг 5.7 м/с), меньше — медленнее всё:
## шаг, спринт, присед, рывок. Ритм шагов замедляется вместе со скоростью.
@export_range(0.3, 1.0, 0.05) var speed_scale := 0.6
@export var sv_maxspeed := 300.0 # потолок скорости, u/s (config.cfg CoF)
@export var primary_speed := 75.0
@export var sprint_speed := 125.0
@export var stair_speed := 50.0
@export var exhausted_speed := 45.0
@export var forward_speed := 300.0 # cl_forwardspeed
@export var back_speed := 200.0 # cl_backspeed
@export var side_speed := 200.0 # cl_sidespeed

# --- физика HL (movevars) ---
@export_group("Физика HL")
@export var gravity_u := 800.0
@export var accelerate := 10.0
@export var air_accelerate := 10.0
@export var friction := 4.0
@export var edge_friction := 2.0
@export var stop_speed := 100.0
@export var step_size := 18.0
@export var jump_height := 45.0
@export var roll_angle := 2.0
@export var roll_speed := 200.0

# --- шаги (cof_walksteptime / runsteptime / sprintsteptime, мс) ---
@export_group("Шаги")
@export var exhausted_step_ms := 410
@export var walk_step_ms := 375
@export var sprint_step_ms := 300
@export var default_surface := "concrete"

# --- обзор ---
@export_group("Обзор")
@export var mouse_sensitivity := 0.0025
@export var sprint_fov_add := 4.0
@export var double_tap_dodge := true # cl_nodoubletapdodge 0

@export_group("Камера CoF (view.cpp)")
## Включено — качание головы и ступеньки как в CoF (V_CalcBob и «smooth out stair step ups»).
## Выключено — прежнее мягкое покачивание в ритм шагов и пружина на ступеньках (не из CoF).
@export var cof_camera := true
## cl_bob: сила качания — доля от скорости (0.01 → при 300 u/s качание 3 u ≈ 7.6 см)
@export var cl_bob := 0.01
## cl_bobcycle: длина одного качания, секунды (не зависит от ритма шагов — как в CoF)
@export var cl_bobcycle := 0.8
## cl_bobup: какая доля цикла уходит на подъём (0.5 — поровну)
@export var cl_bobup := 0.5
## Множитель качания поверх CoF (1 = один в один)
@export var bob_scale := 1.0
## Скорость, с которой камера догоняет тело на ступеньке, u/s (CoF: 150 ≈ 3.8 м/с)
@export var step_view_speed := 150.0
## Максимальное отставание камеры от тела на ступеньках, u (CoF: 18 ≈ 46 см)
@export var step_view_max_lag := 18.0

@export_group("Плавность камеры")
## Сила толчков камеры от шагов (1 = как в CoF, меньше — мягче)
@export var step_punch_scale := 0.35
## (только при выключенном cof_camera)
## Покачивание в ритм шагов: вверх-вниз и вбок, метры (шаг / спринт)
@export var sway_up_walk := 0.018
@export var sway_side_walk := 0.012
@export var sway_up_sprint := 0.035
@export var sway_side_sprint := 0.022
## Наклон головы в ритм шагов, градусы (шаг / спринт)
@export var sway_roll_walk := 0.35
@export var sway_roll_sprint := 0.7
## Как быстро камера догоняет тело на ступеньках (больше — резче; только при выключенном cof_camera)
@export var stair_smooth := 16.0

@export_group("Реализм (не из CoF)")
## Включено — тело с весом: разгон и торможение не мгновенные, бег только вперёд, но A/D уводят его вбок,
## резкий поворот на бегу гасит скорость, в воздухе почти не рулишь, приземление тормозит,
## в горку медленнее, прыжок стоит сил. Выключено — резкое управление CoF/Half-Life один в один.
@export var realistic := true
## Насколько сильно A/D уводят в сторону на бегу (0 — никак, как в CoF; 1 — как при ходьбе)
@export_range(0.0, 1.0, 0.05) var sprint_strafe := 0.7
## Разгон шагом, м/с² (больше — резче трогаешься; 10 ≈ 0.35 с до полного шага)
@export var walk_accel := 10.0
## Разгон от шага до бега, м/с² (бег набирается дольше — около секунды)
@export var sprint_accel := 2.5
## Торможение, м/с² (отпустил клавиши — сколько ещё проходишь)
@export var brake := 13.0
## Насколько сильно можно рулить в прыжке (0 — никак, 1 — как в CoF)
@export_range(0.0, 1.0, 0.05) var air_control := 0.15
## С какой скорости поворота мышью на бегу начинаешь терять скорость, градусы/с
@export var sprint_turn_rate := 150.0
## Сколько скорости теряется за секунду при очень резком повороте на бегу (0..1)
@export_range(0.0, 1.0, 0.05) var sprint_turn_slowdown := 0.6
## Наклон камеры в поворот на бегу, градусы
@export var sprint_turn_lean := 2.0
## Сколько выносливости стоит прыжок (без сил прыгнуть нельзя)
@export var jump_stamina := 8.0
## Приземление после прыжка: доля скорости, что остаётся (жёсткое падение — ещё меньше)
@export_range(0.3, 1.0, 0.05) var land_keep := 0.75
## Замедление в горку: на склоне 45° скорость меньше на эту долю
@export_range(0.0, 0.9, 0.05) var slope_slowdown := 0.4
## Ниже этой выносливости бег сам замедляется (выдыхаешься)
@export var tired_stamina := 30.0
## Одышка в полную силу, когда потрачено столько выносливости (свежий — дыхания не слышно)
@export var breath_full_at := 70.0
## За сколько секунд одышка проходит после остановки (с полной силы до тишины)
@export var breath_recover_time := 6.0

@export_group("Здоровье")
@export var max_health := 100.0

# Рост: стоя хитбокс 72 u, глаза на 64 u; присев 36 u, глаза на 30 u.
const STAND_HEIGHT := 72.0 * U
const DUCK_HEIGHT := 36.0 * U
const STAND_EYE := 64.0 * U
const DUCK_EYE := 30.0 * U
const TIME_TO_DUCK := 0.4

# Пороги падения HL (u/s)
const FALL_PUNCH_THRESHOLD := 350.0
const MAX_SAFE_FALL_SPEED := 580.0
const FATAL_FALL_SPEED := 1024.0
const MIN_BOUNCE_SPEED := 200.0

# Пружина тряски камеры (PM_DropPunchAngle)
const PUNCH_DAMPING := 9.0
const PUNCH_SPRING := 65.0

const SURFACES := ["concrete", "snow", "wood", "metal", "grass", "gravel", "dirt", "carpet", "glass", "mud", "sand"]

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D
@onready var shape: CollisionShape3D = $Collision

# --- состояние ---
var stamina := 100.0
var health := 100.0
var sprinting := false # (1<<18) в CoF
var exhausted := false # (1<<19) в CoF
var ducking := false # FL_DUCKING
var on_stairs := false
var speed_factor := 75.0 # pev->maxspeed CoF = clientmaxspeed, процент

var _vel_u := Vector3.ZERO # скорость в u/s (HL-оси: x/z горизонталь, y вверх — как в Godot)
var _punch := Vector3.ZERO # угол тряски: x — тангаж (вниз +), y — рысканье (влево +), z — крен (вправо +), градусы
var _punch_vel := Vector3.ZERO
var _punch_pending := Vector3.ZERO # мягкие толчки (шаги): подмешиваются в скорость за ~0.1 с
var _time := 0.0
var _stamina_cycle := 0.0
var _breathe_cycle := 0.0
var _out_of_breath_block := 0.0
var _dodge_time := 0.0
var _step_timer_ms := 0.0
var _step_left := false
var _fall_speed := 0.0
var _jump_held := false
var _in_duck := false
var _duck_timer := 0.0
var _duck_from_eye := STAND_EYE
var _eye := STAND_EYE
var _frozen_until := 0.0 # споткнулся — лежим
var _getting_up := false
var _sway_phase := 0.0
var _sway_amount := 0.0 # 0 — стоим, 1 — шаг, 2 — спринт (плавно)
var _roll_smooth := 0.0
var _bob_time := 0.0 # V_CalcBob: bobtime
var _bob := 0.0 # V_CalcBob: последнее значение, u
var _step_offset := 0.0 # насколько камера отстаёт по высоте от тела после ступеньки, м
var _step_offset_vel := 0.0
var _tick_step_dy := 0.0 # сколько тело прыгнуло по ступенькам за этот тик физики
var _prev_origin := Vector3.ZERO # для интерполяции между тиками физики
var _cur_origin := Vector3.ZERO
var _base_fov := 70.0
var _heartbeat_time := 0.0
var _tap_time := {} # двойное нажатие для рывка
var _last_dir_keys := {}
var _yaw_accum := 0.0 # сколько повернули мышью с прошлого тика физики, радианы
var _yaw_rate := 0.0 # скорость поворота, градусы/с (плавно)
var _turn_lean := 0.0
var _land_slow_until := 0.0 # после жёсткого приземления — пару мгновений тяжело идти
var _breath := 0.0 # одышка 0..1: копится на бегу, проходит после остановки

var _snd_body: AudioStreamPlayer
var _snd_voice: AudioStreamPlayer
var _snd_auto: Array[AudioStreamPlayer] = []
var _sounds := {}


func _ready() -> void:
	health = max_health
	_base_fov = camera.fov
	floor_snap_length = step_size * U
	floor_max_angle = deg_to_rad(45.6) # HL: нормаль пола z >= 0.7
	_snd_body = _make_player()
	_snd_voice = _make_player()
	for i in 4:
		_snd_auto.append(_make_player())
	_load_sounds()
	_set_hull(STAND_HEIGHT)
	head.position.y = STAND_EYE
	# камера сама считает своё положение каждый кадр — плавно при любом FPS
	camera.top_level = true
	_prev_origin = global_position
	_cur_origin = global_position


func _make_player() -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	add_child(p)
	return p


func _load_sounds() -> void:
	var base := "res://sounds/player/"
	for s: String in SURFACES + ["crawl"]:
		_sounds[s] = _load_group(base + "footsteps/" + s + "%d.wav", 1, 4)
	_sounds["bag"] = [load(base + "sprint/bag_movement.wav")]
	_sounds["sprint_breathe"] = _load_group(base + "sprint/sprint_breathe%d.wav", 1, 5)
	_sounds["out_of_breath"] = [load(base + "vocal/player_out_of_breath.wav")]
	_sounds["fallpain"] = [load(base + "vocal/pl_fallpain.wav")]
	_sounds["heartbeat"] = [load(base + "vocal/heartbeat1.wav")]
	_sounds["pain"] = _load_group(base + "vocal/pain/pain%d.wav", 1, 16)
	_sounds["swing"] = _load_group(base + "vocal/swing/swing%d.wav", 1, 10)
	_sounds["bodydrop"] = _load_group(base + "body/bodydrop%d.wav", 1, 4)


func _load_group(pattern: String, from: int, to: int) -> Array:
	var out := []
	for i in range(from, to + 1):
		var path := pattern % i
		if ResourceLoader.exists(path):
			out.append(load(path))
	return out


## Звук как в HL: vol 0..1, pitch 100 = норма. CHAN_BODY/CHAN_VOICE перебивают свой канал.
func play(group: String, vol: float, pitch := 100, channel := "auto") -> void:
	var list: Array = _sounds.get(group, [])
	if list.is_empty() or vol <= 0.0:
		return
	var p: AudioStreamPlayer
	match channel:
		"body": p = _snd_body
		"voice": p = _snd_voice
		_:
			p = _snd_auto[0]
			for a in _snd_auto:
				if not a.playing:
					p = a
					break
	p.stream = list[randi() % list.size()]
	p.volume_db = linear_to_db(vol)
	p.pitch_scale = pitch / 100.0
	p.play()


# ---------------------------------------------------------------- ввод

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * mouse_sensitivity)
		_yaw_accum += -event.relative.x * mouse_sensitivity
		head.rotate_x(-event.relative.y * mouse_sensitivity)
		head.rotation.x = clampf(head.rotation.x, deg_to_rad(-89), deg_to_rad(89))
	elif event is InputEventKey and event.pressed and not event.echo:
		var dir := _dodge_dir_for_key(event.physical_keycode)
		if dir != 0 and not _is_fallen():
			# CoF: двойное нажатие направления за 0.18 с (Alt — в _physics_process)
			if double_tap_dodge and _tap_time.get(dir, -1.0) > _time:
				dodge(dir)
			_tap_time[dir] = _time + 0.18


func _dodge_dir_for_key(key: Key) -> int:
	match key:
		KEY_W: return 1
		KEY_S: return 2
		KEY_A: return 3
		KEY_D: return 4
	return 0


func _key(k: Key) -> bool:
	return Input.is_physical_key_pressed(k)


# ---------------------------------------------------------------- главный цикл (PM_PlayerMove)

func _physics_process(delta: float) -> void:
	_time += delta
	var msec := delta * 1000.0
	_vel_u = velocity / U

	var fallen := _is_fallen()

	# --- команда (CL_BaseMove) ---
	var fmove := 0.0
	var smove := 0.0
	var run_btn := _key(KEY_SHIFT)
	var back_btn := _key(KEY_S)
	var duck_btn := _key(KEY_CTRL) or _key(KEY_C)
	var jump_btn := _key(KEY_SPACE)
	if not fallen:
		if _key(KEY_W): fmove += forward_speed * speed_scale
		if back_btn: fmove -= back_speed * speed_scale
		if _key(KEY_D): smove += side_speed * speed_scale
		if _key(KEY_A): smove -= side_speed * speed_scale
	else:
		run_btn = false
		duck_btn = false
		jump_btn = false

	# CoF CL_CreateMove: зажат Alt и направление — рывок (раз в секунду)
	if not fallen and _key(KEY_ALT):
		if _key(KEY_W): dodge(1)
		elif back_btn: dodge(2)
		elif _key(KEY_D): dodge(4)
		elif _key(KEY_A): dodge(3)

	# скорость поворота мышью за этот тик (для торможения и наклона на бегу)
	var yaw_rate_now := rad_to_deg(_yaw_accum) / maxf(delta, 0.0001)
	_yaw_accum = 0.0
	_yaw_rate = lerpf(_yaw_rate, yaw_rate_now, 1.0 - exp(-12.0 * delta))

	_detect_stairs()
	_stamina_think(run_btn, back_btn, duck_btn, fmove > 0.0)

	# --- PM_CheckParamters ---
	if run_btn and sprinting:
		# CoF: на бегу вбок нельзя; реализм: A/D уводят бег в сторону (по диагонали)
		smove = smove * sprint_strafe if realistic else 0.0
	elif smove != 0.0 and fmove != 0.0:
		fmove /= 2.0
	var spd := sqrt(fmove * fmove + smove * smove)
	var top := sv_maxspeed * speed_scale
	if spd != 0.0 and spd > top:
		var ratio := top / spd
		fmove *= ratio
		smove *= ratio

	# --- таймеры (PM_ReduceTimers) ---
	_step_timer_ms = maxf(_step_timer_ms - msec, 0.0)

	# --- PM_Duck ---
	_duck(delta, duck_btn)
	if ducking:
		fmove *= 0.333
		smove *= 0.333

	# --- прыжок / трение / ходьба ---
	var on_ground := is_on_floor()
	if jump_btn:
		var can_jump := on_ground
		if realistic and (ducking or _in_duck or exhausted or stamina < jump_stamina):
			can_jump = false # присев или без сил — не прыгнуть
		if not _jump_held and can_jump:
			if realistic:
				stamina = maxf(stamina - jump_stamina, 0.0)
			_jump()
			on_ground = false
		_jump_held = true
	else:
		_jump_held = false

	var forward := -global_transform.basis.z
	var right := global_transform.basis.x
	forward.y = 0
	right.y = 0
	forward = forward.normalized()
	right = right.normalized()
	var wishvel := forward * fmove + right * smove
	wishvel.y = 0
	var wishspeed := wishvel.length()
	var wishdir := wishvel / wishspeed if wishspeed > 0.0 else Vector3.ZERO
	# buz/CoF: clientmaxspeed — множитель скорости в процентах
	wishspeed = wishspeed * speed_factor / 100.0
	if wishspeed > top:
		wishspeed = top

	if realistic and not fallen:
		wishspeed *= _realism_speed_mult(wishdir)

	if on_ground and realistic:
		_vel_u.y = 0.0
		if not fallen:
			if is_low_health() and not sprinting:
				wishspeed *= 0.75
				if _step_left:
					wishspeed *= 0.75
			_ground_move_real(wishdir, wishspeed, delta)
		else:
			_vel_u.x = 0.0
			_vel_u.z = 0.0
	elif on_ground:
		_vel_u.y = 0.0
		_friction(delta)
		if not fallen:
			# CoF: хромота при здоровье < 25
			if is_low_health() and not sprinting:
				wishspeed *= 0.75
				if _step_left:
					wishspeed *= 0.75
			if wishspeed < 30.0 * speed_scale:
				wishspeed = 30.0 * speed_scale
			_accelerate(wishdir, wishspeed, accelerate, delta)
		else:
			_vel_u.x = 0.0
			_vel_u.z = 0.0
	else:
		_air_accelerate(wishdir, wishspeed, delta)
		# HL: половина гравитации до движения, половина после (PM_AddCorrectGravity / Fixup)
		_vel_u.y -= gravity_u * delta * 0.5
		_fall_speed = maxf(_fall_speed, -_vel_u.y)

	if Vector2(_vel_u.x, _vel_u.z).length() < 1.0 and on_ground:
		_vel_u.x = 0.0
		_vel_u.z = 0.0

	velocity = _vel_u * U
	_tick_step_dy = 0.0
	var y_start := global_position.y
	var stepped := _step_up(delta)
	var was_on_ground := on_ground
	var y_before := global_position.y
	move_and_slide()
	# ступенька вверх — весь подъём за тик; спуск (притяжка к полу) — ровный пол и скачок вниз > 3 см
	if stepped:
		_tick_step_dy = global_position.y - y_start
	elif was_on_ground and is_on_floor() and get_floor_normal().y > 0.98:
		var dy := global_position.y - y_before
		if dy < -0.03:
			_tick_step_dy = dy
	_vel_u = velocity / U
	if not is_on_floor():
		_vel_u.y -= gravity_u * delta * 0.5
		velocity.y = _vel_u.y * U
		_fall_speed = maxf(_fall_speed, -_vel_u.y)

	# --- PM_CheckFalling ---
	if is_on_floor() and not was_on_ground:
		if realistic:
			_land_real()
		_check_falling()
	if is_on_floor():
		_fall_speed = 0.0

	# --- шаги ---
	_update_step_sound()

	_low_health_think()
	_breathe_think(delta)
	_update_eye(delta)
	_prev_origin = _cur_origin
	_cur_origin = global_position
	if _prev_origin.distance_to(_cur_origin) > 2.0: # телепорт — не тянуть камеру через карту
		_prev_origin = _cur_origin
		_step_offset = 0.0
		_step_offset_vel = 0.0
	elif _tick_step_dy != 0.0:
		# ступенька: убираем скачок из интерполяции, камера догонит плавно
		_prev_origin.y += _tick_step_dy
		var max_lag := step_view_max_lag * U if cof_camera else 0.4
		_step_offset = clampf(_step_offset - _tick_step_dy, -max_lag, max_lag)


func _is_fallen() -> bool:
	return _time < _frozen_until


# ---------------------------------------------------------------- HL-физика

func _accelerate(wishdir: Vector3, wishspeed: float, accel: float, delta: float) -> void:
	var current := _vel_u.dot(wishdir)
	var add := wishspeed - current
	if add <= 0.0:
		return
	var accel_speed := minf(accel * delta * wishspeed, add)
	_vel_u += wishdir * accel_speed


func _air_accelerate(wishdir: Vector3, wishspeed: float, delta: float) -> void:
	if wishspeed == 0.0:
		return
	var wishspd := minf(wishspeed, 30.0)
	var current := _vel_u.dot(wishdir)
	var add := wishspd - current
	if add <= 0.0:
		return
	var accel_speed := minf(air_accelerate * wishspeed * delta, add)
	if realistic:
		accel_speed *= air_control
	_vel_u += wishdir * accel_speed


# ---------------------------------------------------------------- реализм (не из CoF)

## Множитель желаемой скорости: в горку тяжелее, выдохся — бег медленнее,
## после жёсткого приземления — пару мгновений еле идёшь
func _realism_speed_mult(wishdir: Vector3) -> float:
	var k := 1.0
	if is_on_floor() and wishdir != Vector3.ZERO:
		var n := get_floor_normal()
		var uphill := -wishdir.dot(Vector3(n.x, 0.0, n.z)) # sin угла склона по ходу движения
		if uphill > 0.0:
			k *= 1.0 - slope_slowdown * clampf(uphill / 0.707, 0.0, 1.0)
	if sprinting and stamina < tired_stamina:
		k *= lerpf(0.8, 1.0, stamina / tired_stamina)
	if _time < _land_slow_until:
		k *= 0.6
	return k


## Ходьба с весом: скорость плавно тянется к желаемой (разгон, торможение, разворот),
## бег набирается медленнее шага, резкий поворот на бегу гасит скорость
func _ground_move_real(wishdir: Vector3, wishspeed: float, delta: float) -> void:
	var h := Vector3(_vel_u.x, 0.0, _vel_u.z)
	var target := wishdir * wishspeed
	var speed := h.length()
	var rate: float
	if target.length() > speed and h.dot(target) >= 0.0:
		# разгон: до скорости шага — быстро, выше (бег) — медленно
		var walk_top := sv_maxspeed * speed_scale * primary_speed / 100.0
		rate = (sprint_accel if speed > walk_top * 0.9 else walk_accel) / U
	else:
		rate = brake / U
		# сверх нормы (рывок, приземление на скорости) — ещё и трение, как в HL
		var top := sv_maxspeed * speed_scale
		if speed > top:
			rate = maxf(rate, speed * friction)
	h = h.move_toward(target, rate * delta)
	# резкий поворот мышью на бегу — теряешь скорость, как живой человек
	if sprinting:
		var over := (absf(_yaw_rate) - sprint_turn_rate) / sprint_turn_rate
		if over > 0.0:
			h *= 1.0 - clampf(sprint_turn_slowdown * clampf(over, 0.0, 1.0) * delta * 3.0, 0.0, 0.5)
	if h.length() < 1.0 and target == Vector3.ZERO:
		h = Vector3.ZERO
	_vel_u.x = h.x
	_vel_u.z = h.z


## Приземление гасит часть скорости; с высоты — ещё и тяжело пару мгновений
func _land_real() -> void:
	var hard := clampf((_fall_speed - 300.0) / (MAX_SAFE_FALL_SPEED - 300.0), 0.0, 1.0)
	var keep := lerpf(land_keep, land_keep * 0.4, hard)
	_vel_u.x *= keep
	_vel_u.z *= keep
	velocity.x = _vel_u.x * U
	velocity.z = _vel_u.z * U
	if hard > 0.0:
		_land_slow_until = _time + 0.25 + 0.35 * hard
	if sprinting and hard > 0.5:
		sprinting = false # жёстко приземлился — бег сбился


func _friction(delta: float) -> void:
	var speed := _vel_u.length()
	if speed < 0.1:
		return
	var f := friction
	# edgefriction: если в 16 u впереди под ногами пропасть глубже 34 u — тормозим сильнее
	var ahead := global_position + Vector3(_vel_u.x, 0, _vel_u.z) / speed * 16.0 * U
	var q := PhysicsRayQueryParameters3D.create(ahead + Vector3.UP * 0.05, ahead - Vector3.UP * 34.0 * U)
	q.exclude = [get_rid()]
	if get_world_3d().direct_space_state.intersect_ray(q).is_empty():
		f *= edge_friction
	var stop := stop_speed * speed_scale # иначе на малой скорости трение «съедает» разгон
	var control := stop if speed < stop else speed
	var newspeed := maxf(speed - control * f * delta, 0.0) / speed
	_vel_u *= newspeed


func _jump() -> void:
	play(_surface(), 1.0, 100, "body")
	play("bag", 1.0, 100 + randi_range(-30, 30))
	_vel_u.y = sqrt(2.0 * gravity_u * jump_height)
	# PM_PreventMegaBunnyJumping: не быстрее 1.7 × maxspeed
	var h := Vector2(_vel_u.x, _vel_u.z)
	var cap := 1.7 * sv_maxspeed * speed_scale
	if h.length() > cap:
		h = h.normalized() * cap
		_vel_u.x = h.x
		_vel_u.z = h.y


func _check_falling() -> void:
	if _fall_speed < FALL_PUNCH_THRESHOLD:
		return
	var fvol := 0.5
	if _fall_speed > MAX_SAFE_FALL_SPEED:
		play("fallpain", 1.0, 100, "voice")
		fvol = 1.0
		# урон от падения HL: (v - 580) * 100 / (1024 - 580)
		take_damage((_fall_speed - MAX_SAFE_FALL_SPEED) * 100.0 / (FATAL_FALL_SPEED - MAX_SAFE_FALL_SPEED))
	elif _fall_speed > MAX_SAFE_FALL_SPEED / 2.0:
		fvol = 0.85
	elif _fall_speed < MIN_BOUNCE_SPEED:
		fvol = 0.0
	if fvol > 0.0:
		_step_timer_ms = 0.0
		play("bag", 0.7)
		play(_surface(), fvol, 100, "body")
		var punch := minf(_fall_speed, 700.0) * 0.42
		_punch_vel.x += punch
		_punch_vel.y += randf_range(-punch / 10.0, punch / 10.0)
		_punch_vel.z += randf_range(-punch / 10.0, punch / 10.0)


## Подъём на ступеньку высотой до step_size (18 u ≈ 0.46 м), как PM_WalkMove:
## поднимаемся на высоту ступеньки, шагаем вперёд, опускаемся — встаём ровно на верх ступеньки.
func _step_up(delta: float) -> bool:
	if not is_on_floor():
		return false
	var motion := Vector3(velocity.x, 0, velocity.z) * delta
	if motion.length() < 0.0001:
		return false
	var from := global_transform
	if not test_move(from, motion):
		return false # впереди ничего нет — ступенька не нужна
	var up := Vector3(0, step_size * U, 0)
	if test_move(from, up):
		return false # над головой потолок
	var raised := from.translated(up)
	if test_move(raised, motion):
		return false # впереди стена, а не ступенька
	var res := PhysicsTestMotionResult3D.new()
	var params := PhysicsTestMotionParameters3D.new()
	params.from = raised.translated(motion)
	params.motion = -up
	if not PhysicsServer3D.body_test_motion(get_rid(), params, res):
		return false
	if res.get_collision_normal().y < 0.7:
		return false
	var h := step_size * U + res.get_travel().y
	if h <= 0.005:
		return false
	global_position.y += h
	return true


# ---------------------------------------------------------------- приседание (PM_Duck)

## Хитбокс — цилиндр с плоским низом (в HL — коробка): ровно встаёт на край ступеньки
func _set_hull(h: float) -> void:
	shape.shape.set("height", h)
	shape.position.y = h * 0.5


func _can_stand() -> bool:
	var params := PhysicsShapeQueryParameters3D.new()
	var probe := shape.shape.duplicate() as Shape3D
	probe.set("height", STAND_HEIGHT - 0.02)
	params.shape = probe
	params.transform = Transform3D(Basis(), global_position + Vector3(0, STAND_HEIGHT * 0.5 + 0.02, 0))
	params.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_shape(params, 1).is_empty()


func _duck(delta: float, duck_btn: bool) -> void:
	if duck_btn:
		if not ducking and not _in_duck:
			_in_duck = true
			_duck_timer = 0.0
			_duck_from_eye = _eye
		if _in_duck:
			# в воздухе — сразу; на земле — за TIME_TO_DUCK со сплайном
			if not is_on_floor() or _duck_timer >= TIME_TO_DUCK:
				_in_duck = false
				ducking = true
				_set_hull(DUCK_HEIGHT)
				_eye = DUCK_EYE
			else:
				_duck_timer += delta
				var t := _spline(clampf(_duck_timer / TIME_TO_DUCK, 0.0, 1.0))
				_eye = lerpf(_duck_from_eye, DUCK_EYE, t)
	else:
		if _in_duck or ducking:
			if _can_stand():
				_in_duck = false
				ducking = false
				_set_hull(STAND_HEIGHT)
				_eye = STAND_EYE


## PM_SplineFraction: плавный разгон/торможение
func _spline(v: float) -> float:
	return 3.0 * v * v - 2.0 * v * v * v


# ---------------------------------------------------------------- выносливость (StaminaThink)

func _detect_stairs() -> void:
	on_stairs = false
	if not is_on_floor():
		return
	var n := _floor_node()
	while n:
		if n.is_in_group("stairs"):
			on_stairs = true
			return
		n = n.get_parent()


## Что под ногами: луч вниз из центра (как трассировка HL под игроком)
func _floor_node() -> Node:
	var from := global_position + Vector3.UP * 0.1
	var q := PhysicsRayQueryParameters3D.create(from, from - Vector3.UP * (0.1 + step_size * U))
	q.exclude = [get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	return hit.get("collider") as Node if hit else null


func _stamina_think(run_btn: bool, back_btn: bool, duck_btn: bool, fwd_btn := true) -> void:
	var speed := Vector2(_vel_u.x, _vel_u.z).length()
	# реализм: бежать можно только вперёд (W), начать бег — только стоя на земле
	if realistic:
		if not fwd_btn:
			run_btn = false
		if not sprinting and not is_on_floor():
			run_btn = false

	if is_on_floor() and on_stairs and sprinting and not _is_fallen():
		trip_over()

	if ducking and sprinting:
		sprinting = false

	if not exhausted:
		speed_factor = stair_speed if on_stairs else (sprint_speed if sprinting else primary_speed)
	else:
		speed_factor = stair_speed if on_stairs else exhausted_speed

	if not sprinting and not on_stairs:
		if run_btn and not back_btn and stamina >= 1.0 and speed != 0.0 and not ducking and not duck_btn:
			sprinting = true
			speed_factor = sprint_speed
			stamina -= 5.0

	if sprinting:
		if not run_btn or back_btn or stamina == 0.0 or exhausted:
			sprinting = false
			speed_factor = stair_speed if on_stairs else primary_speed

	if _stamina_cycle < _time and stamina > 0.0:
		if sprinting and speed != 0.0:
			stamina -= 2.0
			_stamina_cycle = _time + 0.1
		else:
			stamina += 2.0 if ducking else 1.0
			_stamina_cycle = _time + 0.25

	if _stamina_cycle < _time and stamina == 0.0:
		stamina = 0.1
		if _out_of_breath_block < _time:
			play("out_of_breath", 1.0, 100, "voice")
			_out_of_breath_block = _time + 30.0
		_stamina_cycle = _time + 5.0
		exhausted = true

	if exhausted and stamina >= 1.0:
		exhausted = false

	stamina = clampf(stamina, 0.0, 100.0)


## Рывок (CBasePlayer::Dodge): 1 вперёд, 2 назад, 3 влево, 4 вправо
func dodge(direction: int) -> void:
	if ducking or _key(KEY_CTRL) or _key(KEY_C) or _in_duck or not is_on_floor():
		return
	if stamina < 15.0 or _dodge_time > _time:
		return
	play("swing", 1.0, 100, "voice")
	stamina -= 15.0
	var yaw_basis := Basis(Vector3.UP, rotation.y)
	var fwd := yaw_basis * Vector3.FORWARD
	var rgt := yaw_basis * Vector3.RIGHT
	var y := _vel_u.y
	match direction:
		1:
			_vel_u = fwd * 600.0 * speed_scale
			view_punch(4, 2, 2)
		2:
			_vel_u = -fwd * 600.0 * speed_scale
			view_punch(-4, 2, 2)
		3:
			_vel_u = -rgt * 600.0 * speed_scale
			view_punch(2, 4, 2)
		4:
			_vel_u = rgt * 600.0 * speed_scale
			view_punch(2, -4, 2)
	_vel_u.y = y
	velocity = _vel_u * U
	_dodge_time = _time + 1.0


## Споткнулся на лестнице на бегу (CBasePlayer::TripOver)
func trip_over() -> void:
	play("bodydrop", 1.0, 90)
	play("pain", 1.0, 100, "voice")
	_vel_u /= 2.0
	velocity = _vel_u * U
	_frozen_until = _time + 0.8
	_getting_up = true
	view_punch(-30, randi_range(-35, 35), randi_range(-35, 35))
	sprinting = false
	speed_factor = maxf(stair_speed if on_stairs else (exhausted_speed if exhausted else primary_speed), 30.0)


func take_damage(amount: float) -> void:
	if amount <= 0.0:
		return
	health -= amount
	play("pain", 1.0, 100, "voice")
	if health <= 0.0:
		_on_died()


## Переопределяется в сцене (тестовая карта — возврат на старт)
func _on_died() -> void:
	health = max_health


func is_low_health() -> bool:
	return health < 25.0


## Тяжёлое дыхание на спринте (CBasePlayer::BreatheThink): пока бежим и есть силы —
## вдох-выдох по кругу, пауза до следующего = длина звука из CoF.
const BREATHE_PAUSE := [1.4, 1.5, 1.15, 1.5, 1.27]

func _breathe_think(delta: float) -> void:
	var speed := Vector2(_vel_u.x, _vel_u.z).length()
	var running := sprinting and speed != 0.0
	if not realistic:
		if stamina >= 1.0 and running and _breathe_cycle < _time:
			_play_breath(1.0, 1.0)
		return
	# реализм: одышка копится по мере усталости и проходит не сразу после остановки
	if running:
		var target := clampf((100.0 - stamina) / breath_full_at, 0.0, 1.0)
		_breath = move_toward(_breath, target, delta / 2.0)
	elif exhausted:
		_breath = 1.0
	else:
		_breath = move_toward(_breath, 0.0, delta / breath_recover_time)
	if _breath < 0.15 or _breathe_cycle >= _time:
		return
	# не перебивать «выдохся» и крики боли
	if _snd_voice.playing and not (_snd_voice.stream in _sounds.get("sprint_breathe", [])):
		return
	var k := (_breath - 0.15) / 0.85
	# сильнее устал — громче и чаще; отдыхиваешься — тише и реже
	_play_breath(lerpf(0.2, 1.0, k), lerpf(1.8, 1.0, k))


func _play_breath(vol: float, pause_mult: float) -> void:
	var list: Array = _sounds.get("sprint_breathe", [])
	if list.is_empty():
		return
	var i := randi() % list.size()
	_snd_voice.stream = list[i]
	_snd_voice.volume_db = linear_to_db(vol)
	_snd_voice.pitch_scale = 1.0
	_snd_voice.play()
	_breathe_cycle = _time + BREATHE_PAUSE[i % BREATHE_PAUSE.size()] * pause_mult


func _low_health_think() -> void:
	if is_low_health() and _heartbeat_time < _time:
		play("heartbeat", 0.25)
		_heartbeat_time = _time + 1.0


# ---------------------------------------------------------------- шаги (PM_UpdateStepSound)

func _surface() -> String:
	var n := _floor_node()
	while n:
		if n.has_meta("surface"):
			return str(n.get_meta("surface"))
		for s: String in SURFACES:
			if n.is_in_group(s):
				return s
		n = n.get_parent()
	return default_surface


## Медленнее идём — реже шаги, но и шаг короче (как у человека): темп ~ √скорости
func _cadence() -> float:
	return sqrt(speed_scale)


func _update_step_sound() -> void:
	if _step_timer_ms > 0.0 or _is_fallen():
		return
	if not is_on_floor():
		return
	var speed := _vel_u.length()
	if speed <= 0.0 or Vector2(_vel_u.x, _vel_u.z).length() < 1.0:
		return
	var fvol := 0.2 # CoF: скорость всегда < 210, поэтому всегда «тихий» шаг
	var t := float(walk_step_ms)
	if sprinting:
		t = sprint_step_ms
	if exhausted:
		t = exhausted_step_ms
	# с хромотой бег/спринт на левую ногу дольше на 25%
	if is_low_health() and _step_left:
		t *= 1.25
	if ducking:
		t += 100.0
		fvol *= 0.35
	if realistic:
		# только тронулся или тормозишь — шаги реже, еле ползёшь — шагов нет
		var expect := minf(sv_maxspeed * speed_scale * speed_factor / 100.0, sv_maxspeed * speed_scale)
		if ducking:
			expect *= 0.333
		var hs := Vector2(_vel_u.x, _vel_u.z).length()
		if hs < expect * 0.15:
			return
		t *= clampf(expect / hs, 1.0, 1.6)
	_step_timer_ms = t / _cadence()
	_play_step(fvol)


func _play_step(fvol: float) -> void:
	_step_left = not _step_left
	# шорох рюкзака
	play("bag", 0.7 if sprinting else 0.1, 100 + randi_range(-30, 30))
	# покачивание от шага (PM_PlayStepSound)
	# CoF толкает камеру на каждом шаге (-0.75/0.5, спринт -3/1) всегда в одну сторону;
	# здесь толчок мягче и рысканье чередуется по ногам, чтобы не было рывков
	var side := -1.0 if _step_left else 1.0
	var roll := 0.0
	if is_low_health():
		roll = -2.0 if _step_left else 1.0
	if sprinting:
		view_punch(-3.0 * step_punch_scale, 1.0 * step_punch_scale * side, roll, true)
	else:
		view_punch(-0.75 * step_punch_scale, 0.5 * step_punch_scale * side, roll, true)
	if ducking:
		play("crawl", 0.7)
	play(_surface(), fvol, 100, "body")


# ---------------------------------------------------------------- камера

## PM_ViewPunch: p — тангаж, y — рысканье, r — крен (градусы, как в HL)
## soft = true — толчок не мгновенный, а нарастает (для шагов, без рывков)
func view_punch(p: float, y: float, r: float, soft := false) -> void:
	var kick := Vector3(-p * 20.0, y * 20.0, r * 20.0)
	if soft:
		_punch_pending += kick
	else:
		_punch_vel += kick


func _drop_punch(delta: float) -> void:
	if _punch_pending.length() > 0.001:
		var part := _punch_pending * (1.0 - exp(-delta / 0.05))
		_punch_vel += part
		_punch_pending -= part
	if _punch.length() > 0.001 or _punch_vel.length() > 0.001:
		_punch += _punch_vel * delta
		var damping := maxf(1.0 - PUNCH_DAMPING * delta, 0.0)
		_punch_vel *= damping
		var spring := clampf(PUNCH_SPRING * delta, 0.0, 2.0)
		_punch_vel -= _punch * spring
		_punch.x = clampf(_punch.x, -89, 89)
		_punch.y = clampf(_punch.y, -179, 179)
		_punch.z = clampf(_punch.z, -89, 89)


## V_CalcRoll: крен при движении вбок
func _calc_roll() -> float:
	var side := _vel_u.dot(global_transform.basis.x)
	var sgn := -1.0 if side < 0.0 else 1.0
	side = absf(side)
	side = side * roll_angle / roll_speed if side < roll_speed else roll_angle
	return side * sgn


## Высота глаз (приседание, падение) — в тике физики
func _update_eye(delta: float) -> void:
	var target_eye := _eye
	if _is_fallen():
		target_eye = DUCK_EYE * 0.6
	if _is_fallen() or _getting_up:
		head.position.y = move_toward(head.position.y, target_eye, delta * (6.0 if _is_fallen() else 2.5))
	elif head.position.y > target_eye:
		head.position.y = target_eye # присели — сплайн уже плавный
	else:
		# встали — HL делает это мгновенно, здесь плавно
		head.position.y = lerpf(head.position.y, target_eye, 1.0 - exp(-14.0 * delta))
		if target_eye - head.position.y < 0.002:
			head.position.y = target_eye
	if _getting_up and not _is_fallen() and absf(head.position.y - target_eye) < 0.002:
		_getting_up = false


## Камера — каждый кадр отрисовки, а не только в тике физики
func _process(delta: float) -> void:
	_drop_punch(delta)

	# 1) положение тела между двумя тиками физики (иначе на 120+ Гц видно «ступеньки»)
	var f := Engine.get_physics_interpolation_fraction()
	var origin := _prev_origin.lerp(_cur_origin, f)

	# 2) ступеньки: тело прыгает на ступеньку разом, камера догоняет плавно
	if cof_camera:
		# CoF V_CalcNormalRefdef: камера догоняет тело с постоянной скоростью 150 u/s
		# (в CoF только вверх; здесь так же и вниз, иначе спуск по лестнице дёргается)
		_step_offset = move_toward(_step_offset, 0.0, step_view_speed * U * delta)
		_step_offset_vel = 0.0
	else:
		# пружина с критическим затуханием: камера плавно набирает и сбрасывает скорость, без излома
		var w := stair_smooth
		var steps := maxi(1, ceili(delta / 0.004))
		var h := delta / steps
		for i in steps:
			_step_offset_vel += (-w * w * _step_offset - 2.0 * w * _step_offset_vel) * h
			_step_offset += _step_offset_vel * h
	var view_y := origin.y + head.position.y + _step_offset

	var hspeed := Vector2(_vel_u.x, _vel_u.z).length()
	if cof_camera:
		view_y += _calc_bob(delta, hspeed) * bob_scale * U

	# 3) покачивание в ритм шагов: фаза идёт со скоростью шагов (2 шага = период)
	var moving := is_on_floor() and hspeed > 10.0 and not _is_fallen() and not cof_camera
	var step_s := (sprint_step_ms if sprinting else (exhausted_step_ms if exhausted else walk_step_ms)) / 1000.0 / _cadence()
	if ducking:
		step_s += 0.1
	var target_amount := 0.0
	if moving:
		target_amount = 2.0 if sprinting else 1.0
		if ducking:
			target_amount = 0.6
		_sway_phase += delta * PI / step_s
	_sway_amount = lerpf(_sway_amount, target_amount, 1.0 - exp(-6.0 * delta))
	var k_up := lerpf(sway_up_walk, sway_up_sprint, clampf(_sway_amount - 1.0, 0.0, 1.0)) * minf(_sway_amount, 1.0)
	var k_side := lerpf(sway_side_walk, sway_side_sprint, clampf(_sway_amount - 1.0, 0.0, 1.0)) * minf(_sway_amount, 1.0)
	var k_roll := lerpf(sway_roll_walk, sway_roll_sprint, clampf(_sway_amount - 1.0, 0.0, 1.0)) * minf(_sway_amount, 1.0)
	# вниз-вверх по разу на каждую ногу, вбок — на опорную ногу (гладкие синусоиды)
	var up := cos(2.0 * _sway_phase) * k_up * 0.5
	var side := cos(_sway_phase) * k_side
	var sway_roll := cos(_sway_phase) * k_roll

	# 4) крен при стрейфе — плавно
	_roll_smooth = lerpf(_roll_smooth, _calc_roll(), 1.0 - exp(-8.0 * delta))
	# реализм: на бегу корпус наклоняется в поворот (влево повернул — влево наклон)
	var lean_target := 0.0
	if realistic and sprinting and is_on_floor():
		lean_target = -clampf(_yaw_rate / 240.0, -1.0, 1.0) * sprint_turn_lean
	_turn_lean = lerpf(_turn_lean, lean_target, 1.0 - exp(-6.0 * delta))

	var look := head.global_transform.basis
	var right := Vector3(look.x.x, 0, look.x.z).normalized()
	var pos := Vector3(origin.x, view_y, origin.z) + Vector3.UP * up + right * side
	# HL: тангаж + вниз, крен + вправо; в Godot наоборот
	var punch_basis := Basis.from_euler(Vector3(
		deg_to_rad(-_punch.x),
		deg_to_rad(_punch.y),
		deg_to_rad(-(_punch.z + _roll_smooth + sway_roll + _turn_lean))))
	camera.global_transform = Transform3D(look * punch_basis, pos)

	var fov_target := _base_fov + (sprint_fov_add if sprinting else 0.0)
	camera.fov = lerpf(camera.fov, fov_target, 1.0 - exp(-5.0 * delta))


## V_CalcBob (view.cpp): качание головы вверх-вниз, в u.
## Треть качания — постоянный подъём, остальное — синус по циклу cl_bobcycle.
## В воздухе (и когда лежим) значение замирает — как в CoF при onground == -1.
func _calc_bob(delta: float, hspeed: float) -> float:
	if not is_on_floor() or _is_fallen():
		return _bob
	_bob_time += delta
	var cycle := fmod(_bob_time, cl_bobcycle) / cl_bobcycle
	if cycle < cl_bobup:
		cycle = PI * cycle / cl_bobup
	else:
		cycle = PI + PI * (cycle - cl_bobup) / (1.0 - cl_bobup)
	var b := hspeed * cl_bob
	b = b * 0.3 + b * 0.7 * sin(cycle)
	_bob = clampf(b, -7.0, 4.0)
	return _bob
