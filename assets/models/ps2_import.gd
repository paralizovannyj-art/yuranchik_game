## Пост-обработка импорта моделей из Blender (.gltf).
## - чинит свечение (умножение вместо сложения);
## - если в модели есть цвета вершин (запечённый AO), они умножают текстуру;
## - для окружения добавляет статические коллизии (персонажам и предметам — нет);
## - узлы с «nocol» в имени остаются без коллизии (ступени, перила — по ним ходят через невидимые пандусы);
## - «провал» под капюшоном Анонима (материал *Void): чистый чёрный — без света, теней, тумана и бликов.
@tool
extends EditorScenePostImport

const NO_COLLISION := ["/characters/", "/items/"]   # персонажи и подбираемые предметы; мебели и стенам локаций коллизия нужна
const NO_SPECULAR := ["RwGlass"]   # стекло окна в комнате: без блика от лампы (иначе на стекле горит «звезда»)


func _post_import(scene: Node) -> Object:
	var src := get_source_file().to_lower()
	var collide := true
	for k: String in NO_COLLISION:
		if k in src:
			collide = false
	_fix(scene, scene, collide)
	return scene


func _fix(node: Node, root: Node, collide: bool) -> void:
	for child in node.get_children():
		_fix(child, root, collide)
	if not node is MeshInstance3D:
		return
	var mi := node as MeshInstance3D
	var mesh: Mesh = mi.mesh
	if mesh == null:
		return
	for i in mesh.get_surface_count():
		var mat := mesh.surface_get_material(i) as StandardMaterial3D
		if mat == null:
			continue
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		if mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
			mat.vertex_color_use_as_albedo = true   # AO, запечённый в цвета вершин, умножает текстуру (разбор DemiDevi); glTF-импорт ставит это не всем материалам
		if mat.resource_name in NO_SPECULAR:
			mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		if mat.resource_name.ends_with("Void"):
			_void(mat)
			continue
		if mat.emission_texture:
			mat.emission_enabled = true
			mat.emission = Color.WHITE
			mat.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
			mat.emission_energy_multiplier = 1.8
		elif mat.emission == Color.BLACK:
			mat.emission_enabled = false
		# иначе — свечение задано цветом без текстуры (EbLampWhite у eb_catenary): плафон горит, как в жизни
	if collide and not "nocol" in String(mi.name).to_lower():
		var body := StaticBody3D.new()
		body.name = "Collision"
		var cs := CollisionShape3D.new()
		cs.shape = mesh.create_trimesh_shape()
		body.add_child(cs)
		mi.add_child(body)
		body.owner = root
		cs.owner = root


## «Провал» под капюшоном: абсолютная чернота при любом свете — фонарик, фонари, туман и тени её не трогают.
func _void(mat: StandardMaterial3D) -> void:
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color.BLACK
	mat.albedo_texture = null
	mat.vertex_color_use_as_albedo = false
	mat.disable_fog = true
	mat.disable_receive_shadows = true
	mat.disable_ambient_light = true
	mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	mat.emission_enabled = false
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
