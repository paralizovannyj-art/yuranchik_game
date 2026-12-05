class_name CofFx
extends RefCounted
## Общие расчёты движка Cry of Fear для спрайтов, моделей и прозрачных объектов.

const UNIT := 0.0254
## Цвета палитры игры (gfx/palette.lmp) для частиц движка: кровь красная (индексы 70–79)
## и жёлтая (195–204), как берёт R_BloodStream (цвет + случайное 0…9).
const PAL_RED := [Color8(55, 0, 0), Color8(63, 0, 0), Color8(71, 0, 0), Color8(79, 0, 0), Color8(87, 0, 0),
	Color8(95, 0, 0), Color8(103, 0, 0), Color8(111, 0, 0), Color8(119, 0, 0), Color8(127, 0, 0)]
const PAL_YELLOW := [Color8(203, 183, 15), Color8(187, 167, 15), Color8(171, 151, 11), Color8(155, 131, 7),
	Color8(139, 115, 7), Color8(123, 99, 7), Color8(107, 83, 0), Color8(91, 71, 0), Color8(75, 55, 0), Color8(59, 43, 0)]


## CL_FxBlend (CL_TENT.C): прозрачность 0..255 по renderfx.
## state — массив из одного числа (текущая прозрачность для тающих/проявляющихся 5–8),
## его хранит сам объект между кадрами. node нужен для 15/16 (расстояние до камеры).
static func fx_blend(renderfx: int, renderamt: int, entity_number: int, state: Array, node: Node3D) -> float:
	var t := Time.get_ticks_msec() / 1000.0
	var offset := entity_number * 363.0
	match renderfx:
		3: return renderamt + 0x40 * sin(t * 2.0 + offset)
		4: return renderamt + 0x40 * sin(t * 8.0 + offset)
		1: return renderamt + 0x10 * sin(t * 2.0 + offset)
		2: return renderamt + 0x10 * sin(t * 8.0 + offset)
		5:
			state[0] = maxf(state[0] - 1.0, 0.0)
			return state[0]
		6:
			state[0] = state[0] - 4.0 if state[0] > 3.0 else 0.0
			return state[0]
		7:
			state[0] = minf(state[0] + 1.0, 255.0)
			return state[0]
		8:
			state[0] = state[0] + 4.0 if state[0] < 252.0 else 255.0
			return state[0]
		9: return 0.0 if 20.0 * sin(t * 4.0 + offset) < 0.0 else float(renderamt)
		10: return 0.0 if 20.0 * sin(t * 16.0 + offset) < 0.0 else float(renderamt)
		11: return 0.0 if 20.0 * sin(t * 36.0 + offset) < 0.0 else float(renderamt)
		12: return 0.0 if 20.0 * (sin(t * 2.0) + sin(t * 17.0 + offset)) < 0.0 else float(renderamt)
		13: return 0.0 if 20.0 * (sin(t * 16.0) + sin(t * 23.0 + offset)) < 0.0 else float(renderamt)
		15, 16:
			var cam := node.get_viewport().get_camera_3d() if node else null
			if cam == null:
				return renderamt
			var dist := 1.0 if renderfx == 15 else (-cam.global_basis.z).dot(node.global_position - cam.global_position) / UNIT
			if dist <= 0.0:
				return 0.0
			var b := 180.0 if dist <= 100.0 else (1.0 - (dist - 100.0) / 400.0) * 180.0
			return clampf(b + randi_range(-32, 31), 0.0, 255.0)
	return renderamt


## GoldSrc (x вперёд, y влево, z вверх, юниты) → Godot (метры).
static func to_godot(v: Vector3) -> Vector3:
	return Vector3(-v.y, v.z, -v.x) * UNIT


## Картинка, цвет и сдвиг текстуры у любого материала моделей (StandardMaterial3D
## или наши шейдеры cof_surface / cof_studio): {tex, color, vcol, scale, offset, cull_back}.
static func material_info(m: Material) -> Dictionary:
	if m is BaseMaterial3D:
		var b := m as BaseMaterial3D
		return {"tex": b.albedo_texture, "color": b.albedo_color, "vcol": b.vertex_color_use_as_albedo,
			"scale": Vector2(b.uv1_scale.x, b.uv1_scale.y), "offset": Vector2(b.uv1_offset.x, b.uv1_offset.y),
			"cull_back": b.cull_mode == BaseMaterial3D.CULL_BACK}
	if m is ShaderMaterial:
		var s := m as ShaderMaterial
		var tex = s.get_shader_parameter("albedo_tex")
		if tex == null:
			tex = s.get_shader_parameter("sprite_tex")
		var col = s.get_shader_parameter("albedo_color")
		var sc = s.get_shader_parameter("uv_scale")
		var off = s.get_shader_parameter("uv_offset")
		var code := s.shader.code if s.shader else ""
		return {"tex": tex, "color": col if col is Color else Color.WHITE,
			"vcol": bool(s.get_shader_parameter("use_vertex_color")),
			"scale": sc if sc is Vector2 else Vector2.ONE, "offset": off if off is Vector2 else Vector2.ZERO,
			"cull_back": code.contains("cull_back") or not code.contains("cull_disabled")}
	return {}


## Поставить картинку материалу (любого из видов выше).
static func set_texture(m: Material, tex: Texture2D) -> void:
	if m is BaseMaterial3D:
		(m as BaseMaterial3D).albedo_texture = tex
	elif m is ShaderMaterial:
		(m as ShaderMaterial).set_shader_parameter("albedo_tex", tex)


## Сдвиг текстуры (UV) материалу.
static func set_offset(m: Material, off: Vector2) -> void:
	if m is BaseMaterial3D:
		(m as BaseMaterial3D).uv1_offset = Vector3(off.x, off.y, 0.0)
	elif m is ShaderMaterial:
		(m as ShaderMaterial).set_shader_parameter("uv_offset", off)


## Все MeshInstance3D узла и его детей (сам узел тоже, если он модель).
static func meshes(root: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if root is MeshInstance3D:
		out.append(root)
	for c in root.find_children("*", "MeshInstance3D", true, false):
		out.append(c as MeshInstance3D)
	return out


## Сделать у модели свои копии материалов (чтобы менять их, не трогая другие модели)
## и вернуть их списком [MeshInstance3D, номер поверхности, материал].
static func own_materials(root: Node) -> Array:
	var out := []
	for mi in meshes(root):
		if mi.mesh == null:
			continue
		if mi.material_override:
			var o := mi.material_override.duplicate()
			mi.material_override = o
			out.append([mi, -1, o])
			continue
		for s in mi.mesh.get_surface_count():
			var m := mi.get_active_material(s)
			if m == null:
				continue
			var own := m.duplicate()
			mi.set_surface_override_material(s, own)
			out.append([mi, s, own])
	return out
