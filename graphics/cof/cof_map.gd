@tool
class_name CofMap
extends Node3D
## Уровень Cry of Fear, перенесённый из .bsp (graphics/cof/import_cof_map.py) — эталон для сверки
## графики с настоящей игрой. Строит при запуске (и в редакторе) сетки мира и кистевых объектов
## (func_wall, двери, func_illusionary…) с картами освещения, рельефом и прозрачностью как в CoF.
## Стены — шейдер cof_map.gdshader (gl_rsurf.cpp); прозрачные объекты — CofRenderMode.
## Оси Godot (x, y, z) = (−y, z, −x) × 0.0254 от осей GoldSrc.

const UNIT := 0.0254
const SHADER := preload("res://graphics/cof/shaders/cof_map.gdshader")
const STRIDE := 7  # x y z, u v, lu lv
const MSTRIDE := 8  # x y z, нормаль, u v

## Папка, куда import_cof_map.py сложил карту.
@export_dir var map_dir := "res://locations/cof_reference/c_apartment1":
	set(v):
		map_dir = v
		if is_inside_tree():
			build()
## Столкновения со стенами мира (чтобы ходить по карте).
@export var collision := true
## Не показывать модели из models/cutscene/ (герой и чудища вступительной сценки стоят на карте
## с самого начала; в игре их прячет или убирает сценарий).
@export var hide_cutscene_models := true

var meta: Dictionary = {}
var _tex_cache: Dictionary = {}


func _ready() -> void:
	build()


static func to_godot(gs: Vector3) -> Vector3:
	return Vector3(-gs.y, gs.z, -gs.x) * UNIT


static func to_goldsrc(g: Vector3) -> Vector3:
	return Vector3(-g.z, -g.x, g.y) / UNIT


## Камера из углов GoldSrc (pitch вниз +, yaw от +x к +y), как печатает spec_pos.
static func basis_from_angles(pitch: float, yaw: float, roll := 0.0) -> Basis:
	return Basis.from_euler(Vector3(deg_to_rad(-pitch), deg_to_rad(yaw), deg_to_rad(-roll)), EULER_ORDER_YXZ)


func _tex(path: String) -> Texture2D:
	if _tex_cache.has(path):
		return _tex_cache[path]
	var t: Texture2D = load(path) if ResourceLoader.exists(path) else null
	_tex_cache[path] = t
	return t


func entities(classname := "") -> Array:
	var out := []
	for e: Dictionary in meta.get("entities", []):
		if classname == "" or e.get("classname", "") == classname:
			out.append(e)
	return out


func build() -> void:
	for c in get_children():
		if c.has_meta("cof_map_built"):
			remove_child(c)
			c.queue_free()
	var f := FileAccess.open(map_dir.path_join("map.json"), FileAccess.READ)
	if f == null:
		push_warning("CofMap: нет %s/map.json — запусти graphics/cof/import_cof_map.py" % map_dir)
		return
	meta = JSON.parse_string(f.get_as_text())
	var blob := FileAccess.get_file_as_bytes(map_dir.path_join("map.bin"))
	var base := _tex(map_dir.path_join("light_base.png"))
	var add := _tex(map_dir.path_join("light_add.png"))
	var vecs := _tex(map_dir.path_join("light_vecs.png"))

	# какие кистевые модели рисовать и с каким rendermode
	var model_ent := {}
	var skip: Array = meta.get("skip_classes", [])
	for e: Dictionary in meta.entities:
		var m := str(e.get("model", ""))
		if not m.begins_with("*"):
			continue
		var cls := str(e.get("classname", ""))
		var hidden := false
		for s: String in skip:
			if cls.begins_with(s):
				hidden = true
		# func_wall_toggle с флагом «выключен при старте»
		if cls == "func_wall_toggle" and int(e.get("spawnflags", "0")) & 1:
			hidden = true
		model_ent[int(m.substr(1))] = e if not hidden else null

	var groups := {}  # модель -> [surfaces]
	for s: Dictionary in meta.surfaces:
		var mi := int(s.model)
		if mi != 0 and (not model_ent.has(mi) or model_ent[mi] == null):
			continue
		if s.sky or str(s.name).to_lower() in ["{invisible", "black_hidden"]:
			continue
		groups.get_or_add(mi, []).append(s)

	for mi: int in groups:
		var e: Dictionary = model_ent.get(mi, {}) if mi != 0 else {}
		var rendermode := int(e.get("rendermode", "0"))
		var node := MeshInstance3D.new()
		node.name = "World" if mi == 0 else "%s_%d" % [e.get("classname", "brush"), mi]
		node.set_meta("cof_map_built", true)
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if e.has("origin"):
			var o: PackedStringArray = str(e.origin).split(" ")
			node.position = to_godot(Vector3(float(o[0]), float(o[1]), float(o[2])))
		var mesh := ArrayMesh.new()
		for s: Dictionary in groups[mi]:
			var n := int(s.count)
			var data := blob.slice(int(s.offset), int(s.offset) + n * STRIDE * 4).to_float32_array()
			var v := PackedVector3Array()
			var uv := PackedVector2Array()
			var uv2 := PackedVector2Array()
			v.resize(n)
			uv.resize(n)
			uv2.resize(n)
			for i in n:
				var k := i * STRIDE
				v[i] = Vector3(data[k], data[k + 1], data[k + 2]) - node.position
				uv[i] = Vector2(data[k + 3], data[k + 4])
				uv2[i] = Vector2(data[k + 5], data[k + 6])
			var arr := []
			arr.resize(Mesh.ARRAY_MAX)
			arr[Mesh.ARRAY_VERTEX] = v
			arr[Mesh.ARRAY_TEX_UV] = uv
			arr[Mesh.ARRAY_TEX_UV2] = uv2
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			var albedo := _tex(map_dir.path_join("textures/%s.png" % s.texture))
			var mat: Material
			if rendermode in [1, 2, 3, 5]:
				# прозрачные — без карты освещения (CofRenderMode меняет материал)
				var sm := StandardMaterial3D.new()
				sm.albedo_texture = albedo
				sm.cull_mode = BaseMaterial3D.CULL_BACK
				mat = sm
			else:
				var m := ShaderMaterial.new()
				m.shader = SHADER
				m.set_shader_parameter("albedo_tex", albedo)
				m.set_shader_parameter("light_base", base)
				m.set_shader_parameter("light_add", add)
				m.set_shader_parameter("light_vecs", vecs)
				m.set_shader_parameter("bumped", bool(s.bumped))
				if s.bumped:
					m.set_shader_parameter("normal_tex", _tex(map_dir.path_join("bump/%s.png" % s.texture)))
				m.set_shader_parameter("alpha_test", bool(s.transparent) or rendermode == 4)
				mat = m
			mesh.surface_set_material(mesh.get_surface_count() - 1, mat)
		node.mesh = mesh
		add_child(node)
		if rendermode in [1, 2, 3, 5]:
			var rm := CofRenderMode.new()
			rm.rendermode = rendermode
			rm.renderamt = int(e.get("renderamt", "255"))
			var rc: PackedStringArray = str(e.get("rendercolor", "255 255 255")).split(" ")
			rm.rendercolor = Color8(int(rc[0]), int(rc[1]), int(rc[2]))
			rm.renderfx = int(e.get("renderfx", "0"))
			node.add_child(rm)
		if collision and not Engine.is_editor_hint() and rendermode == 0 \
				and (mi == 0 or str(e.get("classname", "")) in ["func_wall", "func_door", "inter_door", "func_breakable", "func_stairs"]):
			var body := StaticBody3D.new()
			var cs := CollisionShape3D.new()
			cs.shape = mesh.create_trimesh_shape()
			body.add_child(cs)
			node.add_child(body)

	_build_models()
	_build_sprites()


## Модели .mdl у энтити (env_model и др.): CofStudioLighting со светом из карты под моделью.
func _build_models() -> void:
	var blob := FileAccess.get_file_as_bytes(map_dir.path_join("models.bin"))
	if blob.is_empty():
		return
	var n_i := 0
	for e: Dictionary in meta.entities:
		if not e.has("mdl_surfaces") or not e.has("origin"):
			continue
		if hide_cutscene_models and "/cutscene/" in str(e.model).to_lower():
			continue
		n_i += 1
		var node := MeshInstance3D.new()
		node.name = "%s_%s_%d" % [e.get("classname", "model"), str(e.model).get_file().get_basename(), n_i]
		node.set_meta("cof_map_built", true)
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var o: PackedStringArray = str(e.origin).split(" ")
		node.position = to_godot(Vector3(float(o[0]), float(o[1]), float(o[2])))
		var a: PackedStringArray = str(e.get("angles", "0 0 0")).split(" ")
		# у моделей движок переворачивает наклон (R_StudioSetUpTransform: angles[PITCH] = −angles[PITCH])
		node.basis = basis_from_angles(-float(a[0]), float(a[1]), float(a[2]) if a.size() > 2 else 0.0)
		var mesh := ArrayMesh.new()
		for s: Dictionary in e.mdl_surfaces:
			var n := int(s.count)
			if n == 0:
				continue
			var data := blob.slice(int(s.offset), int(s.offset) + n * MSTRIDE * 4).to_float32_array()
			var v := PackedVector3Array()
			var nr := PackedVector3Array()
			var uv := PackedVector2Array()
			v.resize(n)
			nr.resize(n)
			uv.resize(n)
			for i in n:
				var k := i * MSTRIDE
				v[i] = Vector3(data[k], data[k + 1], data[k + 2])
				nr[i] = Vector3(data[k + 3], data[k + 4], data[k + 5]).normalized()
				uv[i] = Vector2(data[k + 6], data[k + 7])
			var arr := []
			arr.resize(Mesh.ARRAY_MAX)
			arr[Mesh.ARRAY_VERTEX] = v
			arr[Mesh.ARRAY_NORMAL] = nr
			arr[Mesh.ARRAY_TEX_UV] = uv
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			var sm := StandardMaterial3D.new()
			sm.resource_name = "%s %s" % [s.name, s.tags]
			sm.albedo_texture = _tex(map_dir.path_join("models/%s.png" % s.texture))
			sm.cull_mode = BaseMaterial3D.CULL_BACK
			if s.masked:
				sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
				sm.alpha_scissor_threshold = 0.25
			mesh.surface_set_material(mesh.get_surface_count() - 1, sm)
		node.mesh = mesh
		var sl := CofStudioLighting.new()
		sl.exposure = 1.0  # эталон: экспозиция окружения 1, контраст уже в свете карты
		sl.rendermode = int(e.get("rendermode", "0"))
		sl.renderamt = int(e.get("renderamt", "255"))
		sl.renderfx = int(e.get("renderfx", "0"))
		var l: Dictionary = e.get("light", {})
		if not l.is_empty():
			sl.map_light = true
			sl.map_ambient = Vector3(l.ambient[0], l.ambient[1], l.ambient[2])
			sl.map_add = Vector3(l.add[0], l.add[1], l.add[2])
			sl.map_dir = Vector3(l.dir_godot[0], l.dir_godot[1], l.dir_godot[2])
		node.add_child(sl)
		add_child(node)


## Спрайты энтити (env_sprite, env_glow, cycler_sprite): CofSprite с настройками маппера.
func _build_sprites() -> void:
	var n_i := 0
	for e: Dictionary in meta.entities:
		var m := str(e.get("model", ""))
		if not m.to_lower().ends_with(".spr") or not e.has("origin"):
			continue
		var name := m.get_file().get_basename()
		var sub := m.get_base_dir().replace("sprites", "").trim_prefix("/")
		var key := (sub + "/" + name) if sub != "" else name
		var found := false
		for f: String in DirAccess.get_files_at(CofSprite.TEX_DIR):
			if f.begins_with(key.get_file()) and f.ends_with(".png"):
				found = true
				break
		if not found:
			push_warning("CofMap: нет спрайта %s (добавь в extract_cof.py)" % m)
			continue
		n_i += 1
		var sp := CofSprite.new()
		sp.name = "%s_%s_%d" % [e.get("classname", "sprite"), name, n_i]
		sp.set_meta("cof_map_built", true)
		sp.sprite = key
		sp.rendermode = int(e.get("rendermode", "0"))
		sp.renderamt = int(e.get("renderamt", "255"))
		var rc: PackedStringArray = str(e.get("rendercolor", "0 0 0")).split(" ")
		sp.rendercolor = Color8(int(rc[0]), int(rc[1]), int(rc[2]))
		sp.renderfx = int(e.get("renderfx", "0"))
		sp.sprite_scale = float(e.get("scale", "1")) if float(e.get("scale", "1")) > 0.0 else 1.0
		sp.framerate = float(e.get("framerate", "10"))
		var o: PackedStringArray = str(e.origin).split(" ")
		sp.position = to_godot(Vector3(float(o[0]), float(o[1]), float(o[2])))
		add_child(sp)
