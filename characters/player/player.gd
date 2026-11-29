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
##    потолок sv_maxspeed 300): шаг 75% ≈ 5.7 м/с, спринт 125% → потолок 7.6 м/с,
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
##  • урон от падения HL (с 580 u/s), при здоровье < 25 — хромота и сердцебиение;
##  • покачивание камеры (cl_bob 0.01) и наклон при стрейфе (rollangle 2);
##  • при спринте угол обзора чуть шире (CoF: 90 → 95).

const U := 0.0254 # метров в одной единице Half-Life

# --- скорости CoF (skill.cfg: sk_primary/sprint/stair/secondary_speed) ---
@export_group("Скорости CoF (% от команды движения, как pev->maxspeed в CoF)")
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
@export var bob_scale := 0.01 # cl_bob
@export var bob_cycle := 0.8 # cl_bobcycle
@export var bob_up := 0.5 # cl_bobup
@export var double_tap_dodge := true # cl_nodoubletapdodge 0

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
var _time := 0.0
var _stamina_cycle := 0.0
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
var _bob_time := 0.0
var _bob := 0.0
var _base_fov := 70.0
var _heartbeat_time := 0.0
var _tap_time := {} # двойное нажатие для рывка
var _last_dir_keys := {}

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
		if _key(KEY_W): fmove += forward_speed
		if back_btn: fmove -= back_speed
		if _key(KEY_D): smove += side_speed
		if _key(KEY_A): smove -= side_speed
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

	_detect_stairs()
	_stamina_think(run_btn, back_btn, duck_btn)

	# --- PM_CheckParamters ---
	if run_btn and sprinting:
		smove = 0.0
	elif smove != 0.0 and fmove != 0.0:
		fmove /= 2.0
	var spd := sqrt(fmove * fmove + smove * smove)
	if spd != 0.0 and spd > sv_maxspeed:
		var ratio := sv_maxspeed / spd
		fmove *= ratio
		smove *= ratio
	_drop_punch(delta)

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
		if not _jump_held and on_ground:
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
	if wishspeed > sv_maxspeed:
		wishspeed = sv_maxspeed

	if on_ground:
		_vel_u.y = 0.0
		_friction(delta)
		if not fallen:
			# CoF: хромота при здоровье < 25
			if is_low_health() and not sprinting:
				wishspeed *= 0.75
				if _step_left:
					wishspeed *= 0.75
			if wishspeed < 30.0:
				wishspeed = 30.0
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
	_step_up(delta)
	var was_on_ground := on_ground
	move_and_slide()
	_vel_u = velocity / U
	if not is_on_floor():
		_vel_u.y -= gravity_u * delta * 0.5
		velocity.y = _vel_u.y * U
		_fall_speed = maxf(_fall_speed, -_vel_u.y)

	# --- PM_CheckFalling ---
	if is_on_floor() and not was_on_ground:
		_check_falling()
	if is_on_floor():
		_fall_speed = 0.0

	# --- шаги ---
	_update_step_sound()

	_low_health_think()
	_update_view(delta)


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
	_vel_u += wishdir * accel_speed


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
	var control := stop_speed if speed < stop_speed else speed
	var newspeed := maxf(speed - control * f * delta, 0.0) / speed
	_vel_u *= newspeed


func _jump() -> void:
	play(_surface(), 1.0, 100, "body")
	play("bag", 1.0, 100 + randi_range(-30, 30))
	_vel_u.y = sqrt(2.0 * gravity_u * jump_height)
	# PM_PreventMegaBunnyJumping: не быстрее 1.7 × maxspeed
	var h := Vector2(_vel_u.x, _vel_u.z)
	var cap := 1.7 * sv_maxspeed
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


## Подъём на ступеньку высотой до step_size (18 u ≈ 0.46 м), как PM_WalkMove.
func _step_up(delta: float) -> void:
	if not is_on_floor():
		return
	var motion := Vector3(velocity.x, 0, velocity.z) * delta
	if motion.length() < 0.0001:
		return
	var from := global_transform
	if not test_move(from, motion):
		return
	var up := Vector3(0, step_size * U, 0)
	if test_move(from, up):
		return
	var raised := from.translated(up)
	if test_move(raised, motion):
		return
	var ahead := global_position + motion.normalized() * 0.35
	var q := PhysicsRayQueryParameters3D.create(ahead + up + Vector3(0, 0.05, 0), ahead)
	q.exclude = [get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit and hit.normal.y > 0.7:
		var h: float = hit.position.y - global_position.y
		if h > 0.01 and h <= step_size * U:
			global_position.y += h + 0.01


# ---------------------------------------------------------------- приседание (PM_Duck)

func _set_hull(h: float) -> void:
	var capsule := shape.shape as CapsuleShape3D
	capsule.height = h
	shape.position.y = h * 0.5


func _can_stand() -> bool:
	var params := PhysicsShapeQueryParameters3D.new()
	var cap := CapsuleShape3D.new()
	var capsule := shape.shape as CapsuleShape3D
	cap.radius = capsule.radius
	cap.height = STAND_HEIGHT
	params.shape = cap
	params.transform = Transform3D(Basis(), global_position + Vector3(0, STAND_HEIGHT * 0.5 + 0.01, 0))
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


func _stamina_think(run_btn: bool, back_btn: bool, duck_btn: bool) -> void:
	var speed := Vector2(_vel_u.x, _vel_u.z).length()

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
			_vel_u = fwd * 600.0
			view_punch(4, 2, 2)
		2:
			_vel_u = -fwd * 600.0
			view_punch(-4, 2, 2)
		3:
			_vel_u = -rgt * 600.0
			view_punch(2, 4, 2)
		4:
			_vel_u = rgt * 600.0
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
	_step_timer_ms = t
	_play_step(fvol)


func _play_step(fvol: float) -> void:
	_step_left = not _step_left
	# шорох рюкзака
	play("bag", 0.7 if sprinting else 0.1, 100 + randi_range(-30, 30))
	# покачивание от шага (PM_PlayStepSound)
	var roll := 0.0
	if is_low_health():
		roll = -2.0 if _step_left else 1.0
	if sprinting:
		view_punch(-3, 1, roll)
	else:
		view_punch(-0.75, 0.5, roll)
	if ducking:
		play("crawl", 0.7)
	play(_surface(), fvol, 100, "body")


# ---------------------------------------------------------------- камера

## PM_ViewPunch: p — тангаж, y — рысканье, r — крен (градусы, как в HL)
func view_punch(p: float, y: float, r: float) -> void:
	_punch_vel.x -= p * 20.0
	_punch_vel.y += y * 20.0
	_punch_vel.z += r * 20.0


func _drop_punch(delta: float) -> void:
	if _punch.length() > 0.001 or _punch_vel.length() > 0.001:
		_punch += _punch_vel * delta
		var damping := maxf(1.0 - PUNCH_DAMPING * delta, 0.0)
		_punch_vel *= damping
		var spring := clampf(PUNCH_SPRING * delta, 0.0, 2.0)
		_punch_vel -= _punch * spring
		_punch.x = clampf(_punch.x, -89, 89)
		_punch.y = clampf(_punch.y, -179, 179)
		_punch.z = clampf(_punch.z, -89, 89)


## V_CalcBob
func _calc_bob(delta: float) -> float:
	if not is_on_floor():
		return _bob
	_bob_time += delta
	var cycle := fmod(_bob_time, bob_cycle) / bob_cycle
	if cycle < bob_up:
		cycle = PI * cycle / bob_up
	else:
		cycle = PI + PI * (cycle - bob_up) / (1.0 - bob_up)
	var b := Vector2(_vel_u.x, _vel_u.z).length() * bob_scale
	b = b * 0.3 + b * 0.7 * sin(cycle)
	_bob = clampf(b, -7.0, 4.0)
	return _bob


## V_CalcRoll: крен при движении вбок
func _calc_roll() -> float:
	var side := _vel_u.dot(global_transform.basis.x)
	var sgn := -1.0 if side < 0.0 else 1.0
	side = absf(side)
	side = side * roll_angle / roll_speed if side < roll_speed else roll_angle
	return side * sgn


func _update_view(delta: float) -> void:
	# высота глаз: упал — опускаемся к полу, потом встаём
	var target_eye := _eye
	if _is_fallen():
		target_eye = DUCK_EYE * 0.6
	head.position.y = move_toward(head.position.y, target_eye, delta * (6.0 if _is_fallen() else 2.5)) if (_is_fallen() or _getting_up) else target_eye
	if _getting_up and not _is_fallen() and is_equal_approx(head.position.y, target_eye):
		_getting_up = false

	var bob := _calc_bob(delta)
	camera.position.y = bob * U
	# HL: тангаж + вниз, крен + вправо; в Godot наоборот
	camera.rotation = Vector3(
		deg_to_rad(-_punch.x),
		deg_to_rad(_punch.y),
		deg_to_rad(-(_punch.z + _calc_roll())))
	var fov_target := _base_fov + (sprint_fov_add if sprinting else 0.0)
	camera.fov = move_toward(camera.fov, fov_target, delta * 20.0)
