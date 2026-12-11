extends Area3D
## Выключатель (или кнопка на самой лампе): E — включить / выключить свет.
## Гасит источники света (lights) и свечение плафонов (glows): у светящихся материалов модели
## гаснет emission, карточки-ореолы пропадают. Лампа загорается и гаснет не мгновенно, а за доли
## секунды, как нить накала; с flicker_on — при включении пару раз моргает, как старая лампа.
## Сам узел — зона нажатия (Area3D на слое взаимодействия, форма — дочерний CollisionShape3D).

const INTERACT_LAYER := 8
const CLICK := preload("res://sounds/world/light_switch.wav")

@export var lights: Array[NodePath] = []
## Модели плафонов и карточки-ореолы, которые светятся, пока лампа горит.
@export var glows: Array[NodePath] = []
## Клавиша выключателя — качается при нажатии. Пусто, если клавиши нет.
@export var key: NodePath
@export var on := false             ## при старте свет выключен — включает игрок
@export var flicker_on := false
@export var hint_on := "Выключить свет"
@export var hint_off := "Включить свет"
@export var key_angle := 9.0

var _energy := {}         ## Light3D → яркость «горит»
var _mats := []           ## [материал, вид, исходные значения]
var _cards := {}          ## ShaderMaterial карточки → intensity
var _key_node: Node3D
var _snd: AudioStreamPlayer3D
var _tween: Tween
var _level := 1.0


func _ready() -> void:
	collision_layer = 1 << (INTERACT_LAYER - 1)
	collision_mask = 0
	monitoring = false
	for p: NodePath in lights:
		var l := get_node_or_null(p) as Light3D
		if l:
			_energy[l] = l.light_energy
	for p: NodePath in glows:
		var g := get_node_or_null(p)
		if g is GeometryInstance3D:
			_collect(g)
	_key_node = get_node_or_null(key) as Node3D
	_snd = AudioStreamPlayer3D.new()
	_snd.stream = CLICK
	_snd.unit_size = 2.0
	_snd.volume_db = -4.0
	add_child(_snd)
	_apply(1.0 if on else 0.0)
	_set_key()


## Свои копии светящихся материалов, чтобы гасить только эту лампу.
func _collect(g: GeometryInstance3D) -> void:
	if g.material_override is ShaderMaterial:
		var sm: ShaderMaterial = g.material_override.duplicate()
		g.material_override = sm
		_cards[sm] = sm.get_shader_parameter("intensity")
		return
	var mi := g as MeshInstance3D
	if mi == null or mi.mesh == null:
		return
	for i in mi.mesh.get_surface_count():
		var m := mi.get_active_material(i) as StandardMaterial3D
		if m == null:
			continue
		if m.emission_enabled:
			var d: StandardMaterial3D = m.duplicate()
			mi.set_surface_override_material(i, d)
			_mats.append([d, "emission", d.emission_energy_multiplier])
		elif m.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
			var d: StandardMaterial3D = m.duplicate()
			mi.set_surface_override_material(i, d)
			# плафон без освещения: выключенный — тёмно-серый; карточка свечения (Add) — пропадает
			var off := Color.BLACK if d.blend_mode == BaseMaterial3D.BLEND_MODE_ADD \
				else Color(d.albedo_color.r, d.albedo_color.g, d.albedo_color.b) * 0.13
			_mats.append([d, "albedo", d.albedo_color, off])


func get_hint() -> String:
	return hint_on if on else hint_off


func interact(_player: Node) -> void:
	on = not on
	_snd.pitch_scale = randf_range(0.95, 1.05)
	_snd.play()
	_set_key()
	if _tween:
		_tween.kill()
	_tween = create_tween()
	if on and flicker_on:
		var from := _level
		for step: Array in [[1.0, 0.04], [0.15, 0.05], [0.9, 0.03], [0.05, 0.09], [0.7, 0.03], [0.35, 0.05], [1.0, 0.06]]:
			_tween.tween_method(_apply, from, step[0], step[1])
			from = step[0]
	elif on:
		_tween.tween_method(_apply, _level, 1.0, 0.06)
	else:
		_tween.tween_method(_apply, _level, 0.0, 0.12).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)


func _set_key() -> void:
	if _key_node:
		var t := create_tween()
		t.tween_property(_key_node, "rotation:z", deg_to_rad(key_angle if on else -key_angle), 0.05)


## level: 0 — не горит, 1 — горит.
func _apply(level: float) -> void:
	_level = level
	for l: Light3D in _energy:
		l.light_energy = _energy[l] * level
		l.visible = level > 0.001
	for sm: ShaderMaterial in _cards:
		sm.set_shader_parameter("intensity", _cards[sm] * level)
	for e: Array in _mats:
		var m: StandardMaterial3D = e[0]
		if e[1] == "emission":
			m.emission_energy_multiplier = e[2] * level
		else:
			m.albedo_color = (e[3] as Color).lerp(e[2], level)
