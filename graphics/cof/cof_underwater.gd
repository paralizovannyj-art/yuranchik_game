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
## Пузыри изо рта (player.cpp, WaterMove; CL_TENT.C, R_Bubbles): пока камера под водой, сразу и потом
## каждые 4 с — 5 пузырей (sprites/bubble.spr, прозрачность 255, размер 1/(2…5)) в точке
## глаза + 10 юнитов вперёд − 10 вверх, высота разброса 32 юнита; поднимаются со скоростью 80–140
## юнитов/с, в сторону 8 юнитов/с, лопаются у поверхности (верх этого объёма); звук
## player/vocal/water_breathe.wav, высота 100 ± 5.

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
## Пузыри и звук дыхания под водой (в игре — только у живого игрока).
@export var bubbles := true

const BREATHE := preload("res://graphics/cof/sounds/water_breathe.wav")
var _breathe_time := 0.0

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


func _process(delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	var now := cam != null and is_point_inside(cam.global_position)
	if now and bubbles:
		_breathe_time -= delta
		if _breathe_time <= 0.0:
			_breathe_time = 4.0
			_breathe(cam)
	if now == _inside:
		return
	_inside = now
	if not now:
		_breathe_time = 0.0
	CofFog.underwater = now
	CofFog.push_black_fog()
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


## UTIL_Bubbles(src, src + (0, 0, 32), 5) → R_Bubbles; звук дыхания.
func _breathe(cam: Camera3D) -> void:
	var fx := CofEngineFx.of(self)
	var b := cam.global_basis
	var src := cam.global_position + (-b.z * 10.0 - b.y * 10.0) * UNIT
	var surface := (global_transform * Vector3(0, size.y * 0.5, 0)).y
	var height := (surface - src.y) / UNIT
	for i in 5:
		var dz := float(randi_range(0, 32))
		var angle := float(randi_range(-3, 3))  # RandomLong(−π, π) — целое
		var zspeed := float(randi_range(80, 140))
		var life := (height - dz) / zspeed - 0.1
		if life <= 0.0:
			continue
		var vel := CofFx.to_godot(Vector3(8.0 * cos(angle), 8.0 * sin(angle), zspeed))
		fx.temp_sprite(src + Vector3(0, dz * UNIT, 0), vel, "bubble", 4, 255,
			1.0 / randf_range(2.0, 5.0), life, CofEngineFx.Fade.NONE, 0.0)
	fx.sound(cam.global_position, BREATHE, 1.0, 0.8, (100 + randi_range(-5, 5)) / 100.0)
