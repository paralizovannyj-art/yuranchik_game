class_name CofStudioLighting
extends Node
## Освещение моделей как в Cry of Fear: повесить этот узел внутрь персонажа или предмета
## (ребёнком корня модели). При запуске все материалы моделей рядом (у родителя и ниже)
## заменяются на shaders/cof_studio.gdshader с той же картинкой и цветом.
## Свет ламп обволакивает модель (gl_lambert 2), фонарик светит как обычно. Двусторонние материалы (из glTF) — тоже.
## Файлы моделей не меняются — замена только в запущенной игре.

const SHADER := preload("res://graphics/cof/shaders/cof_studio.gdshader")
const SHADER_DOUBLE := preload("res://graphics/cof/shaders/cof_studio_double.gdshader")

## gl_lambert: 1 — обычный свет, 2 — как в Cry of Fear (теневая сторона светлее).
@export_range(1.0, 4.0) var lambert := 2.0

var _cache: Dictionary = {}


func _ready() -> void:
	var root := get_parent()
	if root:
		_apply(root)


func _apply(n: Node) -> void:
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		if mi.mesh:
			for s in mi.mesh.get_surface_count():
				var src := mi.get_active_material(s)
				var dst := _convert(src)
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
			or b.transparency in [BaseMaterial3D.TRANSPARENCY_ALPHA, BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS]:
		_cache[src] = null
		return null
	var m := ShaderMaterial.new()
	# модели из glTF обычно двусторонние — тогда и шейдер двусторонний
	m.shader = SHADER if b.cull_mode == BaseMaterial3D.CULL_BACK else SHADER_DOUBLE
	if b.albedo_texture:
		m.set_shader_parameter("albedo_tex", b.albedo_texture)
	m.set_shader_parameter("albedo_color", b.albedo_color)
	m.set_shader_parameter("use_vertex_color", b.vertex_color_use_as_albedo)
	m.set_shader_parameter("use_alpha_scissor", b.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR)
	m.set_shader_parameter("alpha_scissor", b.alpha_scissor_threshold)
	m.set_shader_parameter("uv_scale", Vector2(b.uv1_scale.x, b.uv1_scale.y))
	m.set_shader_parameter("uv_offset", Vector2(b.uv1_offset.x, b.uv1_offset.y))
	m.set_shader_parameter("lambert", lambert)
	m.render_priority = b.render_priority
	_cache[src] = m
	return m
