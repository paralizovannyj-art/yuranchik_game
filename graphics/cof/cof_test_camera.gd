extends Camera3D
## Камера для проверки графики Cry of Fear в тестовой сцене.
## WASD — ходить, мышь — смотреть, Shift — быстрее, Q/E — вниз/вверх.
## F — фонарик, H — ранение («туннель»), G — уход в ч/б и обратно,
## N — шум вкл/выкл, Esc — отпустить мышь.

@export var post_path: NodePath
@export var speed := 2.0

var _yaw := 0.0
var _pitch := 0.0
var _grey := false


func _ready() -> void:
	_yaw = rotation.y
	_pitch = rotation.x
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		_yaw -= event.relative.x * 0.003
		_pitch = clampf(_pitch - event.relative.y * 0.003, -1.5, 1.5)
		rotation = Vector3(_pitch, _yaw, 0.0)
	elif event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event is InputEventKey and event.pressed and not event.echo:
		var post := get_node_or_null(post_path) as CofPost
		match event.keycode:
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_F:
				$Flashlight.visible = not $Flashlight.visible
			KEY_H:
				if post: post.hurt()
			KEY_G:
				if post:
					_grey = not _grey
					if _grey: post.grey_fade_in()
					else: post.grey_fade_out()
			KEY_N:
				if post: post.noise_amount = 0.0 if post.noise_amount > 0.0 else 0.6


func _process(delta: float) -> void:
	var dir := Vector3.ZERO
	if Input.is_key_pressed(KEY_W): dir -= global_basis.z
	if Input.is_key_pressed(KEY_S): dir += global_basis.z
	if Input.is_key_pressed(KEY_A): dir -= global_basis.x
	if Input.is_key_pressed(KEY_D): dir += global_basis.x
	if Input.is_key_pressed(KEY_E): dir += Vector3.UP
	if Input.is_key_pressed(KEY_Q): dir -= Vector3.UP
	var s := speed * (3.0 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
	global_position += dir.normalized() * s * delta
