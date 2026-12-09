extends Area3D
## Зона цветокоррекции: пока игрок внутри, PS2-фильтр плавно меняет тон (например, зеленоватая ванная),
## при выходе возвращает прежний. Форму зоны задаёт дочерний CollisionShape3D.

## ColorRect с PS2-фильтром (материал ps2_post).
@export var grade: NodePath
@export var shadow_tint := Color(0.0, 0.045, 0.03)
@export var highlight_tint := Color(0.92, 1.0, 0.88)
@export_range(0.0, 2.0) var saturation := 0.8
## Сколько секунд длится переход.
@export var fade_time := 0.8

var _mat: ShaderMaterial
var _base := {}
var _tween: Tween


func _ready() -> void:
	var rect := get_node_or_null(grade) as CanvasItem
	if rect == null or not (rect.material is ShaderMaterial):
		push_warning("GradeZone %s: не найден фильтр %s" % [name, grade])
		return
	_mat = rect.material
	for p: String in ["shadow_tint", "highlight_tint", "saturation"]:
		_base[p] = _mat.get_shader_parameter(p)
	body_entered.connect(_on_body.bind(true))
	body_exited.connect(_on_body.bind(false))


func _on_body(body: Node3D, inside: bool) -> void:
	if not body is CharacterBody3D:
		return
	var target := {
		"shadow_tint": shadow_tint,
		"highlight_tint": highlight_tint,
		"saturation": saturation,
	} if inside else _base
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel().set_trans(Tween.TRANS_SINE)
	for p: String in target:
		_tween.tween_method(_set_param.bind(p), _mat.get_shader_parameter(p), target[p], fade_time)


func _set_param(value: Variant, param: String) -> void:
	_mat.set_shader_parameter(param, value)
