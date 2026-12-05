class_name CofUnderwater
extends Node3D
## Вид из-под воды, как в движке Cry of Fear (GL_RMAIN.C, R_SetupFrame, cl.waterlevel > 2):
## пока камера внутри этого объёма, весь мир тонет в линейном тумане цвета воды —
## от 0 до (1536 − густота × 4) юнитов. Цвет и густота берутся из картинки воды
## (в движке — 3-й цвет палитры текстуры «!имя» и красный канал 4-го), ниже — все воды CoF.
## Узел — коробка size (метры) с центром в узле; поставить там, где вода.
## Когда камера выныривает, туман возвращается как был.
## Под водой руки с оружием/телефоном не рисуются (gl_studiomodel.cpp: вид из-под воды, кроме
## «пустых рук» CoF_Action) — прячутся узлы группы "cof_viewmodel" и узлы из hide_nodes.
## Под водой весь экран в «туннеле»-размытии (hud_redraw.cpp, DrawBlurTest: waterlevel > 2) — через CofPost.
## Руки побывали в воде — потом 10 с с них капает (CofWaterFx.hands_wet).
## Игрок в воде по пояс и не стоит на дне — каждые 0.25 с круг на воде под глазами (scale 30, если
## движется быстрее 20 юн/с, иначе 20); шаг по мелкой воде — круг у ноги (±6 юнитов вбок, scale 10),
## по воде по пояс — под глазами scale 40 (player.cpp, PostThink; pm_shared.c, STEP_SLOSH / STEP_WADE).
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
var _ripple_time := 0.0
var _hidden: Array[Node3D] = []
var _env: Environment
var _saved := {}


func _ready() -> void:
	add_to_group("cof_underwater")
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


## Высота воды в точке xz (верх этого объёма).
func surface_y() -> float:
	return (global_transform * Vector3(0, size.y * 0.5, 0)).y


## Точка на поверхности воды под start, если вода не дальше depth юнитов вниз (луч UTIL_TraceLine
## до воды, потом вверх до её края). Иначе null.
func _surface_below(start: Vector3, depth: float) -> Variant:
	var top := surface_y()
	var p := Vector3(start.x, top, start.z)
	if top > start.y or start.y - top > depth * UNIT or not is_point_inside(p - Vector3(0, 0.01, 0)):
		return null
	return p


## Шаг игрока (зовёт player.gd): STEP_SLOSH — ноги в воде, круг у ноги scale 10;
## STEP_WADE — по пояс, круг под глазами scale 40.
func footstep(player: Node3D, left: bool) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null or is_point_inside(cam.global_position):
		return
	var eye := cam.global_position
	var feet := eye - Vector3(0, 64.0 * UNIT, 0)
	var center := eye - Vector3(0, 28.0 * UNIT, 0)
	if not is_point_inside(feet):
		return
	var right := player.global_basis.x
	var start := eye
	var sc := 40.0
	if not is_point_inside(center):  # waterlevel 1 — только ноги
		start = eye + right * (-6.0 if left else 6.0) * UNIT
		sc = 10.0
	var p: Variant = _surface_below(start, 100.0)
	if p != null:
		CofWaterFx.of(self).ripple(p, sc)


func _process(delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	var now := cam != null and is_point_inside(cam.global_position)
	if now:
		CofWaterFx.of(self).hands_wet()
	elif cam:
		_wade_ripples(cam, delta)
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
	get_tree().call_group("cof_post", "set_underwater", now)
	if now:
		_hidden.clear()
		var list: Array = get_tree().get_nodes_in_group("cof_viewmodel")
		for p in hide_nodes:
			list.append(get_node_or_null(p))
		for n in list:
			var n3 := n as Node3D
			if n3 and n3.visible:
				n3.visible = false
				_hidden.append(n3)
	else:
		for n in _hidden:
			if is_instance_valid(n):
				n.visible = true
		_hidden.clear()


## player.cpp, PostThink: waterlevel 1–2, не на земле — каждые 0.25 с круг под глазами.
func _wade_ripples(cam: Camera3D, delta: float) -> void:
	_ripple_time -= delta
	if _ripple_time > 0.0:
		return
	var feet := cam.global_position - Vector3(0, 64.0 * UNIT, 0)
	if not is_point_inside(feet):
		return
	var body := cam.get_parent()
	while body and not body is CharacterBody3D:
		body = body.get_parent()
	if body == null or (body as CharacterBody3D).is_on_floor():
		return
	_ripple_time = 0.25
	var p: Variant = _surface_below(cam.global_position, 1024.0)
	if p == null:
		return
	var v := (body as CharacterBody3D).velocity
	var speed := Vector2(v.x, v.z).length() / UNIT
	CofWaterFx.of(self).ripple(p, 30.0 if speed > 20.0 else 20.0)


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
