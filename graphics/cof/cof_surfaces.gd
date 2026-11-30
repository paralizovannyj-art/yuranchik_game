class_name CofSurfaces
extends Node
## Рельеф и блики стен как в Cry of Fear (gl_bump 1, gl_specular 1, gl_highspecular 1).
## Повесить этот узел внутрь локации (ребёнком корня сцены). При запуске все материалы
## моделей рядом (у родителя и ниже) заменяются на shaders/cof_surface.gdshader с той же
## картинкой и цветом, плюс карты рельефа <картинка>_n.png и блеска <картинка>_g.png,
## если они лежат рядом с картинкой (их делает graphics/cof/make_bumpmaps.py).
## Файлы моделей не меняются — замена только в запущенной игре.
## Персонажей не трогает: у узлов с CofStudioLighting свой свет моделей.

const SHADER := preload("res://graphics/cof/shaders/cof_surface.gdshader")
const SHADER_DOUBLE := preload("res://graphics/cof/shaders/cof_surface_double.gdshader")

## Сила рельефа (1 — как в картах).
@export_range(0.0, 3.0) var bump_strength := 1.0
## Сила блика (1 — как в Cry of Fear, 0 — без бликов).
@export_range(0.0, 3.0) var spec_strength := 1.0
## Блик в высоком качестве (gl_highspecular 1, степень 16) или простой (степень 4).
@export var high_specular := true

var _cache: Dictionary = {}


func _ready() -> void:
	var root := get_parent()
	if root:
		_apply(root)


func _apply(n: Node) -> void:
	for c in n.get_children():
		if c is CofStudioLighting:
			return
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		if mi.mesh:
			for s in mi.mesh.get_surface_count():
				var dst := _convert(mi.get_active_material(s))
				if dst:
					mi.set_surface_override_material(s, dst)
	for c in n.get_children():
		_apply(c)


func _convert(src: Material) -> Material:
	if src == null or not src is BaseMaterial3D:
		return null
	if _cache.has(src):
		return _cache[src]
	var b := src as BaseMaterial3D
	# светящееся и прозрачное (окна, экраны, стекло) оставляем как есть
	if b.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED \
			or b.cull_mode == BaseMaterial3D.CULL_FRONT \
			or b.transparency in [BaseMaterial3D.TRANSPARENCY_ALPHA, BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS] \
			or b.emission_enabled:
		_cache[src] = null
		return null
	var tex := b.albedo_texture
	var nmap: Texture2D = _sibling(tex, "_n")
	var gmap: Texture2D = _sibling(tex, "_g")
	if nmap == null and gmap == null:
		_cache[src] = null
		return null
	var m := ShaderMaterial.new()
	# модели из glTF обычно двусторонние — тогда и шейдер двусторонний
	m.shader = SHADER if b.cull_mode == BaseMaterial3D.CULL_BACK else SHADER_DOUBLE
	if tex:
		m.set_shader_parameter("albedo_tex", tex)
	m.set_shader_parameter("albedo_color", b.albedo_color)
	m.set_shader_parameter("use_vertex_color", b.vertex_color_use_as_albedo)
	m.set_shader_parameter("use_alpha_scissor", b.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR)
	m.set_shader_parameter("alpha_scissor", b.alpha_scissor_threshold)
	m.set_shader_parameter("uv_scale", Vector2(b.uv1_scale.x, b.uv1_scale.y))
	m.set_shader_parameter("uv_offset", Vector2(b.uv1_offset.x, b.uv1_offset.y))
	if nmap:
		m.set_shader_parameter("normal_tex", nmap)
		m.set_shader_parameter("use_normal", true)
		m.set_shader_parameter("bump_strength", bump_strength)
	if gmap:
		m.set_shader_parameter("gloss_tex", gmap)
		m.set_shader_parameter("use_gloss", true)
		m.set_shader_parameter("spec_strength", spec_strength)
	m.set_shader_parameter("spec_power", 16.0 if high_specular else 4.0)
	m.render_priority = b.render_priority
	_cache[src] = m
	return m


## Карта рядом с картинкой: ap_wall.png → ap_wall_n.png
func _sibling(tex: Texture2D, suffix: String) -> Texture2D:
	if tex == null or tex.resource_path.is_empty():
		return null
	var p := tex.resource_path
	var path := p.get_basename() + suffix + "." + p.get_extension()
	if ResourceLoader.exists(path):
		return load(path)
	return null
