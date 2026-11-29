extends CharacterBody3D
## Простой игрок для тестовой карты: ходьба от первого лица.
## WASD — ходьба, мышь — обзор, Shift — бег, C/Ctrl — присесть, Пробел — прыжок,
## F — фонарик, L — день/ночь, R — вернуться на старт, Esc — отпустить мышь.

@export var walk_speed := 2.0
@export var run_speed := 5.0
@export var crouch_speed := 1.0
@export var jump_velocity := 4.0
@export var mouse_sensitivity := 0.0025
@export var stand_eye := 1.65
@export var crouch_eye := 1.0
@export var max_step := 0.35
@export var day_ambient := 0.45
@export var night_ambient := 0.02

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D
@onready var flashlight: SpotLight3D = $Head/Flashlight
@onready var shape: CollisionShape3D = $Collision
@onready var hud: Label = $HUD/Info

var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _spawn: Transform3D
var _crouching := false
var _night := false


func _ready() -> void:
	_spawn = global_transform
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_apply_day_night()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * mouse_sensitivity)
		head.rotate_x(-event.relative.y * mouse_sensitivity)
		head.rotation.x = clampf(head.rotation.x, deg_to_rad(-89), deg_to_rad(89))
	elif event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_F:
				flashlight.visible = not flashlight.visible
			KEY_L:
				_night = not _night
				_apply_day_night()
			KEY_R:
				global_transform = _spawn
				velocity = Vector3.ZERO


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= _gravity * delta

	_crouching = Input.is_physical_key_pressed(KEY_C) or Input.is_physical_key_pressed(KEY_CTRL)
	var capsule := shape.shape as CapsuleShape3D
	var target_h := 1.1 if _crouching else 1.8
	capsule.height = move_toward(capsule.height, target_h, delta * 4.0)
	shape.position.y = capsule.height * 0.5
	head.position.y = move_toward(head.position.y, crouch_eye if _crouching else stand_eye, delta * 4.0)

	if Input.is_physical_key_pressed(KEY_SPACE) and is_on_floor() and not _crouching:
		velocity.y = jump_velocity

	var input := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_W): input.y -= 1
	if Input.is_physical_key_pressed(KEY_S): input.y += 1
	if Input.is_physical_key_pressed(KEY_A): input.x -= 1
	if Input.is_physical_key_pressed(KEY_D): input.x += 1
	input = input.normalized()

	var speed := walk_speed
	if _crouching:
		speed = crouch_speed
	elif Input.is_physical_key_pressed(KEY_SHIFT):
		speed = run_speed

	var dir := (transform.basis * Vector3(input.x, 0, input.y)).normalized()
	velocity.x = dir.x * speed
	velocity.z = dir.z * speed
	_step_up(delta)
	move_and_slide()

	if global_position.y < -20.0:
		global_transform = _spawn
		velocity = Vector3.ZERO

	var p := global_position
	hud.text = "Тестовая карта   WASD ходьба · Shift бег · C присесть · Пробел прыжок · F фонарик · L день/ночь · R старт\n" \
		+ "x %.1f  y %.2f  z %.1f   скорость %.1f м/с   %s" % [p.x, p.y, p.z, Vector2(velocity.x, velocity.z).length(), "ночь" if _night else "сумерки"]


## Подъём на ступеньку: если впереди препятствие ниже max_step — поднимаемся на него.
func _step_up(delta: float) -> void:
	if not is_on_floor():
		return
	var motion := Vector3(velocity.x, 0, velocity.z) * delta
	if motion.length() < 0.001:
		return
	var from := global_transform
	if not test_move(from, motion):
		return
	var up := Vector3(0, max_step, 0)
	if test_move(from, up):
		return
	var raised := from.translated(up)
	if test_move(raised, motion):
		return
	# луч вниз чуть впереди капсулы — находим верх ступеньки
	var ahead := global_position + motion.normalized() * 0.35
	var q := PhysicsRayQueryParameters3D.create(ahead + up + Vector3(0, 0.05, 0), ahead)
	q.exclude = [get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit and hit.normal.y > 0.7:
		var h: float = hit.position.y - global_position.y
		if h > 0.01 and h <= max_step:
			global_position.y += h + 0.01


func _apply_day_night() -> void:
	var env_node := get_tree().current_scene.get_node_or_null("Environment/WorldEnvironment") as WorldEnvironment
	var moon := get_tree().current_scene.get_node_or_null("Environment/Moon") as DirectionalLight3D
	if env_node and env_node.environment:
		env_node.environment.ambient_light_energy = night_ambient if _night else day_ambient
	if moon:
		moon.light_energy = 0.03 if _night else 0.5
