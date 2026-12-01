class_name CofUnderwater
extends Node3D
## Вид из-под воды, как в движке Cry of Fear (GL_RMAIN.C, R_SetupFrame, cl.waterlevel > 2):
## пока камера внутри этого объёма, весь мир тонет в линейном тумане цвета воды —
## от 0 до (1536 − густота × 4) юнитов. Цвет и густота берутся из картинки воды
## (в движке — 3-й цвет палитры текстуры «!имя» и красный канал 4-го), ниже — все воды CoF.
## Узел — коробка size (метры) с центром в узле; поставить там, где вода.
## Когда камера выныривает, туман возвращается как был.
## Скрыть руки/телефон под водой — узлы из hide_nodes (в игре оружие под водой не прячется,
## поле на будущее; по умолчанию пусто).

const UNIT := 0.0254
## Цвет (0…255) и густота воды CoF — из самих текстур игры (liquids.wad, halflife.wad, aomdc22.wad, карты).
const WATERS := {
	"sewage": [5, 3, 0, 6],  # канализация (16 карт)
	"r_sickwater": [3, 2, 1, 1],  # больная вода (15 карт)
	"po_waterdrk": [0, 3, 2, 0],
	"wtr_bl_drt": [19, 28, 31, 19],
	"watergreen": [33, 41, 16, 41],  # c_cof_street
	"waterblue": [61, 98, 110, 57],
	"gwater4b": [12, 14, 9, 99],  # кошмары
	"c2a5": [9, 22, 45, 117],
	"watersilo3": [0, 0, 0, 0],
	"rainwater": [255, 0, 0, 0],
}

@export var size := Vector3(4, 2, 4)
## Имя воды из WATERS (пусто — берутся color и percent ниже).
@export var water := "sewage"
@export var color := Color8(5, 3, 0)
@export_range(0, 255) var percent := 6
@export var hide_nodes: Array[NodePath] = []

var _inside := false
var _env: Environment
var _saved := {}


func _ready() -> void:
	if WATERS.has(water):
		var w: Array = WATERS[water]
		color = Color8(w[0], w[1], w[2])
		percent = w[3]


func is_point_inside(p: Vector3) -> bool:
	var l := global_transform.affine_inverse() * p
	return absf(l.x) <= size.x * 0.5 and absf(l.y) <= size.y * 0.5 and absf(l.z) <= size.z * 0.5


func _find_env() -> Environment:
	if _env:
		return _env
	var we := get_tree().root.find_children("*", "WorldEnvironment", true, false)
	if not we.is_empty():
		_env = (we[0] as WorldEnvironment).environment
	elif get_viewport().world_3d:
		_env = get_viewport().world_3d.environment
	return _env


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	var now := cam != null and is_point_inside(cam.global_position)
	if now == _inside:
		return
	_inside = now
	var env := _find_env()
	if env:
		if now:
			_saved = {}
			for k in ["fog_enabled", "fog_mode", "fog_density", "fog_light_color", "fog_light_energy",
					"fog_sun_scatter", "fog_sky_affect", "fog_depth_curve", "fog_depth_begin", "fog_depth_end"]:
				_saved[k] = env.get(k)
			env.fog_enabled = true
			env.fog_mode = Environment.FOG_MODE_DEPTH
			env.fog_density = 1.0
			env.fog_light_color = color
			env.fog_light_energy = 1.0
			env.fog_sun_scatter = 0.0
			env.fog_sky_affect = 1.0
			env.fog_depth_curve = 1.0
			env.fog_depth_begin = 0.0
			env.fog_depth_end = maxf(1536.0 - percent * 4.0, 1.0) * UNIT
		else:
			for k: String in _saved:
				env.set(k, _saved[k])
	for p in hide_nodes:
		var n := get_node_or_null(p) as Node3D
		if n:
			n.visible = not now
