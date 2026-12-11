extends Node
## Взаимодействие: E — нажать то, на что смотришь (дверь, выключатель, лампа).
## Каждый кадр луч из глаз на reach метров. Цель — узел с методом interact(player)
## (сам объект луча или его родитель). Когда цель есть, в центре экрана еле заметная точка
## и короткая подсказка («Открыть», «Включить свет»), как в хоррорах PS2: без рамок и иконок.

## Слой коллизии кнопок и выключателей (Area3D). Стены и двери — обычный слой 1, они тоже ловят луч.
const INTERACT_LAYER := 8

@export var reach := 1.9
@export var key := KEY_E

var _player: CharacterBody3D
var _cam: Camera3D
var _target: Node
var _ui: Control
var _hint: Label
var _shown := false
var _fade: Tween
var _query: PhysicsRayQueryParameters3D ## один запрос луча на всю игру
var _last_collider: Object             ## во что луч попал в прошлый раз…
var _last_target: Node                 ## …и какая у этого цель (не ищем заново, пока смотришь туда же)


func _ready() -> void:
	_player = get_parent() as CharacterBody3D
	_cam = _player.get_node("Head/Camera3D") as Camera3D
	_query = PhysicsRayQueryParameters3D.new()
	_query.collision_mask = 1 | (1 << (INTERACT_LAYER - 1))
	_query.collide_with_areas = true
	_query.exclude = [_player.get_rid()]
	_build_ui()


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 5
	add_child(layer)
	_ui = Control.new()
	_ui.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.modulate.a = 0.0
	layer.add_child(_ui)
	var dot := ColorRect.new()
	dot.color = Color(0.9, 0.88, 0.82, 0.55)
	dot.size = Vector2(3, 3)
	dot.set_anchors_preset(Control.PRESET_CENTER)
	dot.position = Vector2(-1.5, -1.5)
	dot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(dot)
	_hint = Label.new()
	_hint.set_anchors_preset(Control.PRESET_CENTER)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.size = Vector2(400, 24)
	_hint.position = Vector2(-200, 18)
	_hint.add_theme_font_size_override("font_size", 15)
	_hint.add_theme_color_override("font_color", Color(0.86, 0.84, 0.78, 0.7))
	_hint.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	_hint.add_theme_constant_override("shadow_offset_x", 1)
	_hint.add_theme_constant_override("shadow_offset_y", 1)
	_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(_hint)


func _physics_process(_delta: float) -> void:
	var c: Object = _player.get("controller")
	# пока игрок «занят» (глазок, кресло) — прицел молчит, если контроллер сам его не разрешил (сидя за компом)
	var seated: bool = c != null and c.get("allow_interact") == true
	# сидя за компом стол не мешает дотянуться до системника под ним: луч видит только кнопки (слой 8)
	_query.collision_mask = (1 << (INTERACT_LAYER - 1)) if seated else (1 | (1 << (INTERACT_LAYER - 1)))
	_target = _find_target() if c == null or seated else null
	var show := _target != null and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if show:
		_hint.text = _target.get_hint() if _target.has_method("get_hint") else ""
	if show != _shown:
		_shown = show
		if _fade:
			_fade.kill()
		_fade = create_tween()
		_fade.tween_property(_ui, "modulate:a", 1.0 if show else 0.0, 0.15 if show else 0.25)


func _find_target() -> Node:
	_query.from = _cam.global_position
	_query.to = _query.from - _cam.global_basis.z * reach
	var space := _player.get_world_3d().direct_space_state
	var skip: Array[RID] = [_player.get_rid()]
	for i in 4:
		_query.exclude = skip
		var hit := space.intersect_ray(_query)
		if hit.is_empty():
			_last_collider = null
			return null
		var t: Node
		if hit.collider == _last_collider and (_last_target == null or is_instance_valid(_last_target)):
			t = _last_target
		else:
			t = _target_of(hit.collider)
		# выключенная кнопка (enabled = false) прозрачна: луч идёт дальше, к тому, что за ней
		if t and t.get("enabled") == false and hit.collider is CollisionObject3D:
			skip.append((hit.collider as CollisionObject3D).get_rid())
			continue
		_last_collider = hit.collider
		_last_target = t
		return t
	return null


## Узел с interact() — сам объект луча, его предок или кнопка «Use» рядом.
func _target_of(n: Node) -> Node:
	for i in 4:
		if n == null:
			break
		if n.has_method("interact"):
			return n
		# коллизия предмета (лампа, выключатель) — кнопка «Use» лежит рядом в том же предмете
		var use := n.get_node_or_null("Use")
		if use and use.has_method("interact"):
			return use
		n = n.get_parent()
	return null


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo \
			and (event.physical_keycode == key or event.keycode == key):
		if _target and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			_target.interact(_player)
			get_viewport().set_input_as_handled()
