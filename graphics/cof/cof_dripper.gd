class_name CofDripper
extends Node3D
## Капающая вода из Cry of Fear — dripper (effects.cpp, CDripper + CDrip; на картах CoF их 270).
## Узел ставится туда, откуда капает (под трубу, на потолок). Как в игре:
## - первая капля через 1, 2 или 3 с, дальше — через случайные 1…3 с;
## - капля — модель models/props/blandat/drips.mdl (две скрещённые полоски 48 см),
##   сложение цвета (kRenderTransAdd, renderamt 255), свет на неё действует как на модели CoF;
## - летит без гравитации (MOVETYPE_FLY) со скоростью fuser1 юнитов/с по вертикали:
##   на картах почти всегда −250 (вниз); если 0 — в игре ставится +250 (вверх), так и оставлено;
## - коснулась чего угодно — звук ambience/drip.wav (громкость 1, затухание ATTN_IDLE,
##   высота тона 90…110 %) и капля исчезает.

const UNIT := 0.0254
const DRIP_MESH := preload("res://graphics/cof/models/drips.obj")
const DRIP_TEX := preload("res://graphics/cof/models/drips_tex.png")
const DRIP_SOUND := preload("res://graphics/cof/sounds/drip.wav")
const SHADER_ADD := preload("res://graphics/cof/shaders/cof_studio_add.gdshader")
## ATTN_IDLE = 2.0: в GoldSrc звук гаснет к ~500 юнитам (12.7 м).
const ATTN_IDLE_RANGE := 12.7

## Скорость капли по вертикали, юнитов/с (fuser1). Минус — вниз.
@export var fuser1 := -250.0

var _next := 0.0
var _drops: Array[Dictionary] = []
var _mat: ShaderMaterial


func _ready() -> void:
	if fuser1 == 0.0:
		fuser1 = 250.0
	_next = float(randi_range(1, 3))
	_mat = ShaderMaterial.new()
	_mat.shader = SHADER_ADD
	_mat.set_shader_parameter("albedo_tex", DRIP_TEX)
	_mat.set_shader_parameter("albedo_color", Color(1, 1, 1, 1))


func _physics_process(delta: float) -> void:
	_next -= delta
	if _next <= 0.0:
		_drop()
		_next = randf_range(1.0, 3.0)
	var space := get_world_3d().direct_space_state
	for i in range(_drops.size() - 1, -1, -1):
		var d := _drops[i]
		var mi: MeshInstance3D = d.node
		var from := mi.global_position
		var to := from + Vector3(0.0, fuser1 * UNIT * delta, 0.0)
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to))
		if hit.is_empty():
			mi.global_position = to
			d.life += delta
			if d.life > 30.0:  # улетела в пустоту
				mi.queue_free()
				_drops.remove_at(i)
			continue
		_splash(hit.position)
		mi.queue_free()
		_drops.remove_at(i)


func _drop() -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = DRIP_MESH
	mi.material_override = _mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	mi.top_level = true
	mi.global_position = global_position
	_drops.append({"node": mi, "life": 0.0})


func _splash(pos: Vector3) -> void:
	var p := AudioStreamPlayer3D.new()
	p.stream = DRIP_SOUND
	p.pitch_scale = randi_range(90, 110) / 100.0  # iPitch — целое, как в игре
	p.max_distance = ATTN_IDLE_RANGE
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_LOGARITHMIC
	p.unit_size = 2.0
	add_child(p)
	p.top_level = true
	p.global_position = pos
	p.finished.connect(p.queue_free)
	p.play()
