class_name CofRenderMode
extends Node
## Прозрачность и свечение моделей как у объектов карт Cry of Fear (rendermode у func_wall,
## func_illusionary, func_door, func_breakable… — на картах CoF около 2000 таких объектов).
## Повесить этот узел внутрь модели (ребёнком корня модели) — при запуске её материалы
## меняются так, как движок рисует объект (GL_RSURF.C R_SetRenderMode, gl_renderer.cpp):
##   0 обычный   — без изменений;
##   1 цвет      — сплошной цвет rendercolor с прозрачностью renderamt, без картинки;
##   2 текстура  — полупрозрачная картинка (стекло): прозрачность renderamt, светится сама
##                 (свет и тени на неё не действуют — в движке у прозрачных нет карты освещения);
##   3 свечение  — у объектов карт рисуется так же, как «текстура»;
##   4 вырез     — картинка с дырами (решётки, сетки, листва, {-текстуры): места с прозрачностью
##                 меньше 0.25 вырезаются, остальное освещается как обычно;
##   5 сложение  — картинка прибавляется к тому, что за ней (лучи света, свечение окон):
##                 яркость renderamt, светится сама.
## renderfx — мерцание и пульс прозрачности (как у спрайтов: 1–4 пульс, 9–13 стробоскоп и мерцание…).
## В CoF чаще всего: 4/255 (вырез), 5/50 (сложение, лучи), 2/255 и 2/50 (стекло).

const SHADERS := {
	"mix": preload("res://graphics/cof/shaders/cof_brush_mix.gdshader"),
	"mix2": preload("res://graphics/cof/shaders/cof_brush_mix2.gdshader"),
	"add": preload("res://graphics/cof/shaders/cof_brush_add.gdshader"),
	"add2": preload("res://graphics/cof/shaders/cof_brush_add2.gdshader"),
}
## gl_alphamin в движке (порог выреза у rendermode 4).
const ALPHA_MIN := 0.25

@export_enum("0 обычный", "1 цвет", "2 текстура", "3 свечение", "4 вырез", "5 сложение") var rendermode := 2:
	set(v):
		rendermode = v
		if is_inside_tree():
			_rebuild()
@export_range(0, 255) var renderamt := 255
@export var rendercolor := Color8(255, 255, 255)
## 0 нет, 1/2 пульс медленный/быстрый, 3/4 широкий пульс, 5/6 тает, 7/8 проявляется,
## 9/10/11 стробоскоп, 12/13 мерцание, 16 голограмма.
@export_range(0, 20) var renderfx := 0
## Номер энтити в CoF разводит пульс разных объектов по времени.
@export var entity_number := 0

var _orig: Array = []  # [MeshInstance3D, поверхность, исходный материал]
var _mats: Array[ShaderMaterial] = []
var _amt := [255.0]


func _ready() -> void:
	_amt[0] = float(renderamt)
	# после того как CofSurfaces / CofStudioLighting заменят материалы
	_rebuild.call_deferred()


func _rebuild() -> void:
	var root := get_parent()
	if root == null:
		return
	if _orig.is_empty():
		for mi in CofFx.meshes(root):
			if mi.mesh == null:
				continue
			if mi.material_override:
				_orig.append([mi, -1, mi.material_override])
				continue
			for s in mi.mesh.get_surface_count():
				_orig.append([mi, s, mi.get_active_material(s)])
	_mats.clear()
	for o in _orig:
		var mi: MeshInstance3D = o[0]
		var src: Material = o[2]
		var dst: Material = _convert(src)
		if o[1] < 0:
			mi.material_override = dst
		else:
			mi.set_surface_override_material(o[1], dst)
	set_process(not _mats.is_empty())
	_update()


func _convert(src: Material) -> Material:
	if src == null or rendermode == 0:
		return src
	if rendermode == 4:
		var m: Material = src.duplicate()
		if m is BaseMaterial3D:
			(m as BaseMaterial3D).transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			(m as BaseMaterial3D).alpha_scissor_threshold = ALPHA_MIN
		elif m is ShaderMaterial:
			(m as ShaderMaterial).set_shader_parameter("use_alpha_scissor", true)
			(m as ShaderMaterial).set_shader_parameter("alpha_scissor", ALPHA_MIN)
		return m
	var info := CofFx.material_info(src)
	var m := ShaderMaterial.new()
	var key := "add" if rendermode == 5 else "mix"
	if not info.get("cull_back", true):
		key += "2"
	m.shader = SHADERS[key]
	if info.get("tex"):
		m.set_shader_parameter("albedo_tex", info.tex)
	m.set_shader_parameter("albedo_color", info.get("color", Color.WHITE))
	m.set_shader_parameter("use_vertex_color", info.get("vcol", false))
	m.set_shader_parameter("uv_scale", info.get("scale", Vector2.ONE))
	m.set_shader_parameter("uv_offset", info.get("offset", Vector2.ZERO))
	m.set_shader_parameter("color_only", rendermode == 1)
	_mats.append(m)
	return m


func _process(_delta: float) -> void:
	_update()


func _update() -> void:
	var blend := clampf(CofFx.fx_blend(renderfx, renderamt, entity_number, _amt, get_parent() as Node3D) / 255.0, 0.0, 1.0)
	var tint := Color(1, 1, 1, blend)
	if rendermode == 5:
		tint = Color(blend, blend, blend, 1.0)
	elif rendermode == 1:
		tint = Color(rendercolor.r, rendercolor.g, rendercolor.b, blend)
	for m in _mats:
		m.set_shader_parameter("tint", tint)
