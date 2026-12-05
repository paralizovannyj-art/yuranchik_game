class_name CofWaterFx
extends Node3D
## Мелкие эффекты воды Cry of Fear из системы дождя (rain.cpp, tri.cpp DrawFXObjects из DeCoF):
## - круг на воде (сообщение Ripple → RippleEffect): sprites/waterring.spr сложением, лежит на воде
##   на 0.5 юнита выше точки; живёт 0.7–1 с; полуразмер растёт frac × 1.2 × scale юнитов,
##   яркость 1 − frac. Игра шлёт его, когда игрок бредёт по воде (каждые 0.25 с, scale 30 на ходу
##   быстрее 20 юн/с, иначе 20) и на шагах по воде (scale 10, прыжок — 40) — это делает CofUnderwater;
## - капля с рук (FallingDripEffect): 10 с после того, как руки побывали в воде, пока голова над водой,
##   у ног игрока падают капли sprites/hi_rain.spr — плоский квадрат 5×5 юнитов сложением;
##   n-я капля через n × 0.05 + (0.1…0.25) с; живёт 0.7–1 с, яркость 1 − frac; каждый кадр
##   опускается ещё на целое (frac × 512) юнитов (так в игре — быстрее к концу); упала на 512 юнитов,
##   в пол или в воду — звук ambience/drip.wav и пропадает. В игре только при r_weather 2.
## Один узел на сцену: CofWaterFx.of(self).

const UNIT := 0.0254
const RING_TEX := preload("res://graphics/cof/textures/waterring.png")
const DRIP_TEX := preload("res://graphics/cof/textures/hi_rain.png")
const DRIP_SOUND := preload("res://graphics/cof/sounds/drip.wav")
const DRIP_TIME := 10.0

var _items: Array[Dictionary] = []
var _ring_mat: StandardMaterial3D
var _drip_mat: StandardMaterial3D
var _plane: PlaneMesh
var _drip_from := -1.0
var _drip_next := 0.0
var _drip_n := 0


static func of(from: Node) -> CofWaterFx:
	var list := from.get_tree().get_nodes_in_group("cof_water_fx")
	if not list.is_empty():
		return list[0]
	var fx := CofWaterFx.new()
	var root := from.get_tree().current_scene if from.get_tree().current_scene else from.get_tree().root
	root.add_child(fx)
	return fx


static func _mat(tex: Texture2D) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED  # CullFace(TRI_NONE)
	m.albedo_texture = CofTexGamma.of(tex)  # осветление картинок движком (texgamma)
	m.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	return m


func _ready() -> void:
	add_to_group("cof_water_fx")
	top_level = true
	_ring_mat = _mat(RING_TEX)
	_drip_mat = _mat(DRIP_TEX)
	_plane = PlaneMesh.new()
	_plane.size = Vector2.ONE


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func _spawn(type: int, pos: Vector3, scale_units: float) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = _plane
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := (_ring_mat if type == 2 else _drip_mat).duplicate() as StandardMaterial3D
	mi.material_override = m
	add_child(mi)
	mi.global_position = pos
	_items.append({"type": type, "mi": mi, "mat": m, "birth": _now(), "life": randf_range(0.7, 1.0),
		"scale": scale_units, "start_y": pos.y, "y0": pos.y})


## Круг на воде в точке поверхности pos (scale — как в сообщении Ripple: 10, 20, 30, 40).
func ripple(pos: Vector3, scale_units: float) -> void:
	_spawn(2, pos + Vector3(0, 0.5 * UNIT, 0), scale_units)


## Руки побывали в воде (view.cpp: оружие в воде) — 10 с с них капает.
func hands_wet() -> void:
	_drip_from = _now()
	_drip_next = _drip_from
	_drip_n = 0


## Капать сейчас у точки ног (зовёт тот, кто знает, что голова над водой).
func drip_think(feet: Vector3) -> void:
	var t := _now()
	if _drip_from < 0.0 or t > _drip_from + DRIP_TIME:
		return
	if t > _drip_next:
		_drip_n += 1
		_spawn(3, feet + Vector3(0, randf_range(-1.0, 1.0) * UNIT, 0), 1.0)
		_drip_next = t + _drip_n * 0.05 + randf_range(0.1, 0.25)


func _in_water(p: Vector3) -> bool:
	for w in get_tree().get_nodes_in_group("cof_underwater"):
		if (w as CofUnderwater).is_point_inside(p):
			return true
	return false


func _process(_delta: float) -> void:
	var t := _now()
	# пока голова над водой (waterlevel < 3) — капли у центра игрока (на 28 юнитов ниже глаз)
	var cam := get_viewport().get_camera_3d()
	if cam and not CofFog.underwater:
		drip_think(cam.global_position - Vector3(0, 28.0 * UNIT, 0))
	var space := get_world_3d().direct_space_state
	var skip: Array[RID] = []
	var body: Node = cam
	while body and not body is CollisionObject3D:
		body = body.get_parent()
	if body:
		skip.append((body as CollisionObject3D).get_rid())
	for i in range(_items.size() - 1, -1, -1):
		var it: Dictionary = _items[i]
		var mi: MeshInstance3D = it.mi
		var frac := minf((t - float(it.birth)) / float(it.life), 1.0)
		var alpha := 1.0 - frac
		var size := 5.0
		if it.type == 2:
			size = frac * 1.2 * float(it.scale)
		else:
			it.start_y = float(it.start_y) - int(frac * 512.0) * UNIT
			var p := mi.global_position
			var np := Vector3(p.x, float(it.start_y), p.z)
			var hit := false
			if space:
				var q := PhysicsRayQueryParameters3D.create(p, np, 0xFFFFFFFF, skip)
				hit = not space.intersect_ray(q).is_empty() or _in_water(np)
			if np.y <= float(it.y0) - 512.0 * UNIT or hit:
				CofEngineFx.of(self).sound(np, DRIP_SOUND, 1.0, 0.8)
				alpha = 0.0
			mi.global_position = np
		# квадрат от −size до +size
		mi.scale = Vector3.ONE * maxf(size * 2.0 * UNIT, 0.0001)
		(it.mat as StandardMaterial3D).albedo_color = Color(1, 1, 1, alpha)
		if alpha <= 0.0:
			mi.queue_free()
			_items.remove_at(i)
