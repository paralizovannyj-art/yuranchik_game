class_name CofBeam
extends Node3D
## Луч / молния между двумя точками — env_beam (effects.cpp, CLightning) и его рисование в движке
## (R_DrawSegs, CL_TENT.C / R_BEAMS). Как в игре:
## - луч из start в end (узлы; если end пуст — в точку на end_offset от этого узла);
## - картинка sprite (обычно sprites/laserbeam.spr) растянута вдоль луча и бежит со скоростью
##   scroll × 0.1 оборота в секунду, рисуется сложением, цвет = color × brightness / 255;
## - ширина — width × 0.1 юнита в каждую сторону (байт ширины в движке делится на 10);
## - дрожание noise (0…255): каждый кадр новый «фрактальный» шум (FracNoise, деление пополам),
##   отклонение = noise / 100 × длина / 100 юнитов, точек = длина × 0.075 + 3
##   (при noise ≥ 50 — длина × 0.25 + 3), не больше 128;
## - затухание к началу/концу (shade_start / shade_end, флаги 128 / 256);
## - вспышки: life > 0 — луч живёт life секунд, затем снова через restrike
##   (random_strike, флаг 4 — через случайное 0…restrike); life 0 — горит постоянно;
## - искры в начале/конце при каждом ударе (флаги 16 / 32, R_SparkEffect);
## - use() включает и выключает (флаг 2), start_on (флаг 1).
## Удар током (урон) — не графика. Режим «случайная цель в радиусе» и «кольцо» в CoF не встречаются.

const UNIT := 0.0254
const SHADER := preload("res://graphics/cof/shaders/cof_brush_add2.gdshader")
const DIVS := 128

@export var start: NodePath
@export var end: NodePath
## Конец луча, если end не задан — смещение от этого узла (в метрах, локально).
@export var end_offset := Vector3(0, 0, -2)
@export var sprite := "laserbeam"
@export var color := Color8(255, 255, 255)
@export_range(0, 255) var brightness := 255
## BoltWidth (0…255)
@export_range(0, 255) var width := 20
## NoiseAmplitude (0…255)
@export_range(0, 255) var noise := 0
## ScrollRate (0…100)
@export_range(0, 100) var scroll := 0
## StrikeTime — секунд (0 — горит постоянно).
@export var life := 0.0
## Restrike — пауза между ударами, секунд.
@export var restrike := 0.0
@export var random_strike := false
@export var start_on := true
@export var spark_start := false
@export var spark_end := false
@export var shade_start := false
@export var shade_end := false

var _on := false
var _visible_until := 0.0
var _next_strike := 0.0
var _mesh := ImmediateMesh.new()
var _mi := MeshInstance3D.new()
var _mat := ShaderMaterial.new()
var _noise := PackedFloat32Array()


func _ready() -> void:
	_noise.resize(DIVS + 1)
	_mat.shader = SHADER
	var info := CofSpriteBatch.sprite_info(sprite)
	if not info.is_empty():
		_mat.set_shader_parameter("albedo_tex", load(CofSpriteBatch.TEX_DIR + str(info.file)))
		_mat.set_shader_parameter("uv_scale", Vector2(1.0 / float(info.cols), 1.0))
	_mat.set_shader_parameter("use_vertex_color", true)
	_mi.mesh = _mesh
	_mi.top_level = true
	_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mi.extra_cull_margin = 16384.0
	add_child(_mi)
	_mi.global_transform = Transform3D.IDENTITY
	if start_on:
		_turn_on.call_deferred()


func use() -> void:
	if _on:
		_on = false
		_mesh.clear_surfaces()
	else:
		_turn_on()


func _turn_on() -> void:
	_on = true
	_next_strike = _now()
	if life <= 0.0:
		_strike()


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func _points() -> Array[Vector3]:
	var a := get_node_or_null(start) as Node3D
	var b := get_node_or_null(end) as Node3D
	var p0 := a.global_position if a else global_position
	var p1 := b.global_position if b else global_transform * end_offset
	return [p0, p1]


func _strike() -> void:
	var p := _points()
	if spark_start:
		CofEngineFx.of(self).spark_effect(p[0])
	if spark_end:
		CofEngineFx.of(self).spark_effect(p[1])
	if life > 0.0:
		_visible_until = _now() + life
		_next_strike = _now() + life + (randf_range(0.0, restrike) if random_strike else restrike)


## FracNoise: шум делением пополам, края — ноль.
func _frac_noise(lo: int, hi: int, scale: float) -> void:
	var mid := (lo + hi) >> 1
	if mid == lo:
		return
	_noise[mid] = (_noise[lo] + _noise[hi]) * 0.5 + scale * randf_range(-1.0, 1.0)
	_frac_noise(lo, mid, scale * 0.5)
	_frac_noise(mid, hi, scale * 0.5)


func _process(_delta: float) -> void:
	_mesh.clear_surfaces()
	if not _on:
		return
	var t := _now()
	if life > 0.0:
		if t >= _next_strike:
			_strike()
		if t > _visible_until:
			return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var p := _points()
	var delta := p[1] - p[0]
	var length := delta.length() / UNIT
	if length < 1.0:
		return
	var amp := noise / 100.0
	var segs := int(length * (0.25 if amp >= 0.5 else 0.075)) + 3
	segs = clampi(segs, 2, DIVS)
	if amp > 0.0:
		_noise[0] = 0.0
		_noise[DIVS] = 0.0
		_frac_noise(0, DIVS, 1.0)
	var scale := amp * length * 0.01 * UNIT
	# поперечные направления — по экрану (как R_DrawSegs)
	var s0 := cam.unproject_position(p[0])
	var s1 := cam.unproject_position(p[1])
	var sd := (s1 - s0).normalized()
	var perp := (cam.global_basis.y * sd.x + cam.global_basis.x * sd.y).normalized()
	var half := width * 0.1 * UNIT
	var v_last := fmod(t * scroll * 0.1, 1.0)
	var v_step := 1.0 / float(segs - 1)
	var c := Color(color.r, color.g, color.b) * (brightness / 255.0)
	_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP, _mat)
	for i in segs:
		var f := float(i) / float(segs - 1)
		var pos := p[0] + delta * f
		if amp > 0.0:
			pos += perp * _noise[int(f * DIVS)] * scale
		var k := 1.0
		if shade_start:
			k *= f
		if shade_end:
			k *= 1.0 - f
		var col := Color(c.r * k, c.g * k, c.b * k, 1.0)
		var v := v_last + f * (segs - 1) * v_step
		_mesh.surface_set_color(col)
		_mesh.surface_set_uv(Vector2(0.0, v))
		_mesh.surface_add_vertex(pos + perp * half)
		_mesh.surface_set_color(col)
		_mesh.surface_set_uv(Vector2(1.0, v))
		_mesh.surface_add_vertex(pos - perp * half)
	_mesh.surface_end()
