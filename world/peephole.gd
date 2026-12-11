extends Area3D
## Глазок входной двери: E — прильнуть к глазку, в кружке линзы видна площадка подъезда («рыбий глаз»).
## Пока смотришь: мышь чуть водит головой (взгляд гуляет по линзе), E / Esc / ПКМ — отойти.
##
## Как это сделано: игрок отдаёт управление глазку (player.set_controller), его камера плавно подъезжает
## к окуляру, экран темнеет (дверь у самого глаза), камера переносится за линзу наружу — широкий угол
## lens_fov, — и шейдер graphics/peephole.gdshader сворачивает картинку в круг «рыбьего глаза».
## Узел стоит в центре линзы на наружной плоскости двери, −Z смотрит в подъезд.

@export var hint := "Посмотреть в глазок"
@export var eye_back := 0.16          ## м — откуда смотрит глаз у окуляра (от линзы внутрь квартиры)
@export var lens_out := 0.02          ## м — камера за линзой, снаружи
@export var approach_time := 0.7      ## подойти к двери и прильнуть
@export var leave_time := 0.5
@export var lens_fov := 130.0         ## угол камеры за линзой по вертикали (шейдер сжимает края)
@export var look_yaw := 9.0           ## ° — насколько глаз гуляет по линзе влево-вправо
@export var look_pitch := 6.0         ## ° — вверх-вниз
@export var mouse_sens := 0.05        ## ° на пиксель мыши

const INTERACT_LAYER := 8
const SLEEVE := [preload("res://sounds/phone/sleeve_1.wav"), preload("res://sounds/phone/sleeve_2.wav"),
		preload("res://sounds/phone/sleeve_3.wav")]

enum State { IDLE, IN, PEEK, OUT }
var state := State.IDLE
var _player: Node3D
var _layer: CanvasLayer
var _mat: ShaderMaterial
var _look := Vector2.ZERO       ## куда водит глаз (°)
var _look_now := Vector2.ZERO
var _phone_shown := true
var _snd: AudioStreamPlayer3D
var _t := 0.0


func _ready() -> void:
	collision_layer = 1 << (INTERACT_LAYER - 1)
	collision_mask = 0
	monitoring = false
	if get_child_count() == 0:
		# прицел — шар у окуляра изнутри: виден чуть дальше обивки
		var cs := CollisionShape3D.new()
		var sh := SphereShape3D.new()
		sh.radius = 0.07
		cs.shape = sh
		cs.position = Vector3(0, 0, 0.09)
		add_child(cs)
	_snd = AudioStreamPlayer3D.new()
	_snd.volume_db = -14.0
	_snd.unit_size = 2.0
	add_child(_snd)
	_snd.position = Vector3(0, 0, 0.2)
	_layer = CanvasLayer.new()
	_layer.layer = 0                  # ниже PS2-фильтра (Atmosphere/Grade, слой 1)
	_layer.visible = false
	add_child(_layer)
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://graphics/peephole.gdshader")
	_mat.set_shader_parameter("src_half_fov", lens_fov * 0.5)
	rect.material = _mat
	_layer.add_child(rect)


func get_hint() -> String:
	return hint if state == State.IDLE else ""


func interact(p: Node) -> void:
	if state != State.IDLE or p.get("controller") != null:
		return
	_player = p as Node3D
	state = State.IN
	_look = Vector2.ZERO
	_look_now = Vector2.ZERO
	p.set_controller(self)
	_sleeve()
	# телефон — в карман (иначе он, и его фонарик, уехали бы с камерой за дверь)
	var ph: Node3D = p.get("phone")
	if ph:
		_phone_shown = ph.visible
		ph.visible = false
	# 1) подойти к двери: камера к окуляру, в конце темнеет — дверь у самого глаза
	p.view_override = _eye_xf()
	p.view_fov = 55.0
	_shader(0.0, 0.0, 0.0)
	_layer.visible = true
	var tw := _tween()
	tw.tween_property(p, "view_blend", 1.0, approach_time)
	tw.parallel().tween_method(func(v: float) -> void: _mat.set_shader_parameter("fade", v),
			0.0, 1.0, approach_time * 0.35).set_delay(approach_time * 0.65)
	await tw.finished
	# 2) вид в глазок: камера за линзой, кружок раскрывается
	p.view_override = _lens_xf()
	p.view_fov = lens_fov
	_shader(1.0, 0.0, 0.0)
	var tw2 := _tween()
	tw2.tween_method(func(v: float) -> void: _mat.set_shader_parameter("open", v), 0.0, 1.0, 0.45)
	await tw2.finished
	state = State.PEEK


func leave() -> void:
	if state != State.PEEK:
		return
	state = State.OUT
	var p := _player
	_sleeve()
	var tw := _tween()
	tw.tween_method(func(v: float) -> void: _mat.set_shader_parameter("open", v), 1.0, 0.0, 0.22)
	await tw.finished
	p.view_override = _eye_xf()
	p.view_fov = 55.0
	_shader(0.0, 1.0, 1.0)
	var ph: Node3D = p.get("phone")
	if ph:
		ph.visible = _phone_shown
	var tw2 := _tween()
	tw2.tween_method(func(v: float) -> void: _mat.set_shader_parameter("fade", v), 1.0, 0.0, leave_time * 0.4)
	tw2.parallel().tween_property(p, "view_blend", 0.0, leave_time)
	await tw2.finished
	_layer.visible = false
	p.set_controller(null)
	state = State.IDLE


func _shader(peep: float, fade: float, open: float) -> void:
	_mat.set_shader_parameter("peep", peep)
	_mat.set_shader_parameter("fade", fade)
	_mat.set_shader_parameter("open", open)


func _tween() -> Tween:
	return create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


func _sleeve() -> void:
	_snd.stream = SLEEVE[randi() % SLEEVE.size()]
	_snd.pitch_scale = randf_range(0.9, 1.05)
	_snd.play()


## Глаз у окуляра (изнутри), смотрит наружу по оси глазка.
func _eye_xf() -> Transform3D:
	var b := global_transform.basis.orthonormalized()
	return Transform3D(b, global_transform * Vector3(0, 0, eye_back))


## Камера за линзой (снаружи), чуть повёрнута туда, куда гуляет глаз.
func _lens_xf() -> Transform3D:
	var b := global_transform.basis.orthonormalized()
	b = b * Basis.from_euler(Vector3(deg_to_rad(_look_now.y), deg_to_rad(_look_now.x), 0.0))
	return Transform3D(b, global_transform * Vector3(0, 0, -lens_out))


func _process(delta: float) -> void:
	if state != State.PEEK:
		return
	_t += delta
	_look_now = _look_now.lerp(_look, 1.0 - exp(-6.0 * delta))
	# лёгкое дыхание — голова у двери не каменная
	var breathe := Vector2(sin(_t * 0.9) * 0.25, sin(_t * 1.7) * 0.18)
	var save := _look_now
	_look_now += breathe
	_player.view_override = _lens_xf()
	_look_now = save
	# глаз смещается — кружок линзы чуть уезжает в обратную сторону
	_mat.set_shader_parameter("center_off", Vector2(_look_now.x / look_yaw * 0.025, _look_now.y / look_pitch * 0.02))


func _input(event: InputEvent) -> void:
	if state == State.IDLE:
		return
	get_viewport().set_input_as_handled()     # пока у глазка — вся мышь и клавиши здесь
	if state != State.PEEK:
		return
	if event is InputEventMouseMotion:
		_look.x = clampf(_look.x - event.relative.x * mouse_sens, -look_yaw, look_yaw)
		_look.y = clampf(_look.y - event.relative.y * mouse_sens, -look_pitch, look_pitch)
	elif event is InputEventKey and event.pressed and not event.echo \
			and (event.physical_keycode in [KEY_E, KEY_ESCAPE, KEY_S] or event.keycode in [KEY_E, KEY_ESCAPE, KEY_S]):
		leave()
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		leave()
