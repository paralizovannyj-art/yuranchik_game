extends Node
## Свободная камера (для осмотра локаций): V — включить / выключить.
##
## Пока она включена, Юрчик стоит на месте (управление у камеры, как у глазка и кресла —
## player.set_controller), а камера летает сквозь стены:
##   мышь — смотреть, WASD — лететь, Пробел / E — вверх, Ctrl / C / Q — вниз,
##   Shift — быстрее ×4, Alt — медленнее ×0.25,
##   колесо мыши (или + / −) — скорость, внизу экрана подсказка с текущей скоростью.
## Камера видит полную модель Юрчика (ту, что в зеркале), а не тело от первого лица.

@export var key := KEY_V
@export var speed := 3.0 ## скорость полёта, м/с (меняется колесом прямо в игре)
@export var min_speed := 0.25
@export var max_speed := 60.0
@export var speed_step := 1.25 ## во сколько раз меняет скорость один щелчок колеса
@export var fast_mult := 4.0 ## с Shift
@export var slow_mult := 0.25 ## с Alt
@export var mouse_sensitivity := 0.0025
@export var smoothing := 12.0 ## плавность разгона/торможения (больше — резче)

var active := false
var _player: Node3D
var _cam: Camera3D
var _label: Label
var _layer: CanvasLayer
var _yaw := 0.0
var _pitch := 0.0
var _vel := Vector3.ZERO
var _label_t := 0.0 # сколько ещё держать подсказку о скорости ярко


func _ready() -> void:
	_player = get_parent() as Node3D
	_cam = Camera3D.new()
	_cam.name = "FreeCamera"
	_cam.top_level = true
	_cam.current = false
	# как у камеры зеркала: полная модель Юрчика видна, телефон и тело «из глаз» — нет
	_cam.cull_mask = 0xFFFFF & ~(1 << (PlanarMirror.EYES_ONLY_LAYER - 1))
	add_child(_cam)

	_layer = CanvasLayer.new()
	_layer.layer = 100
	_layer.visible = false
	add_child(_layer)
	_label = Label.new()
	_label.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_label.position = Vector2(16, -40)
	_label.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_label.add_theme_font_size_override("font_size", 18)
	_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_label.add_theme_constant_override("shadow_offset_x", 1)
	_label.add_theme_constant_override("shadow_offset_y", 1)
	_layer.add_child(_label)
	set_process(false)


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and _code(event) == key:
		if active:
			_exit()
			get_viewport().set_input_as_handled()
		elif _player.get("controller") == null:
			_enter()
			get_viewport().set_input_as_handled()
		return
	if not active:
		return

	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_yaw -= event.relative.x * mouse_sensitivity
		_pitch = clampf(_pitch - event.relative.y * mouse_sensitivity, deg_to_rad(-89), deg_to_rad(89))
	elif event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP: _change_speed(speed_step)
			MOUSE_BUTTON_WHEEL_DOWN: _change_speed(1.0 / speed_step)
			_:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event is InputEventKey and event.pressed:
		match _code(event):
			KEY_EQUAL, KEY_KP_ADD: _change_speed(speed_step)
			KEY_MINUS, KEY_KP_SUBTRACT: _change_speed(1.0 / speed_step)
			KEY_ESCAPE: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	# всё остальное (телефон, Tab, E, F…) пока летаем — не трогаем
	get_viewport().set_input_as_handled()


## Код клавиши: физический (раскладка не важна), а если его нет — обычный.
func _code(event: InputEventKey) -> Key:
	return event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode


func _enter() -> void:
	var from: Camera3D = _player.get("camera")
	_cam.global_transform = from.global_transform
	_cam.fov = from.fov
	var e := from.global_transform.basis.get_euler()
	_pitch = e.x
	_yaw = e.y
	_vel = Vector3.ZERO
	_player.call("set_controller", self)
	_cam.current = true
	active = true
	_layer.visible = true
	_label_t = 3.0
	set_process(true)


func _exit() -> void:
	active = false
	_cam.current = false
	(_player.get("camera") as Camera3D).current = true
	_player.call("set_controller", null)
	_layer.visible = false
	set_process(false)


func _change_speed(k: float) -> void:
	speed = clampf(speed * k, min_speed, max_speed)
	_label_t = 2.0


func _key(k: Key) -> bool:
	return Input.is_physical_key_pressed(k) or Input.is_key_pressed(k)


func _process(delta: float) -> void:
	var dir := Vector3.ZERO
	if _key(KEY_W): dir.z -= 1
	if _key(KEY_S): dir.z += 1
	if _key(KEY_D): dir.x += 1
	if _key(KEY_A): dir.x -= 1
	var up := 0.0
	if _key(KEY_SPACE) or _key(KEY_E): up += 1
	if _key(KEY_CTRL) or _key(KEY_C) or _key(KEY_Q): up -= 1

	var basis := Basis.from_euler(Vector3(_pitch, _yaw, 0))
	var want := basis * dir.normalized() + Vector3.UP * up
	if want.length() > 1.0:
		want = want.normalized()
	var mult := 1.0
	if _key(KEY_SHIFT): mult *= fast_mult
	if _key(KEY_ALT): mult *= slow_mult
	_vel = _vel.lerp(want * speed * mult, 1.0 - exp(-smoothing * delta))
	_cam.global_transform = Transform3D(basis, _cam.global_position + _vel * delta)

	_label_t = maxf(_label_t - delta, 0.0)
	_label.modulate.a = 0.45 + 0.55 * minf(_label_t, 1.0)
	_label.text = "Свободная камера — скорость %.2f м/с (колесо мыши)   V — выйти" % speed
