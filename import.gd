## Настройка импорта моделей из Blender (.gltf).
##
## Godot запускает этот файл сам, каждый раз когда загружает модель. Он доводит модель до вида,
## задуманного в Blender:
##   1. свечение (экран, лампы, окна домов) — мягкое, умножается на текстуру, а не слепит;
##   2. запечённые в Blender тени в углах и щелях (цвета вершин) — видны на текстуре;
##   3. стекло окна в комнате — без блика от лампы;
##   4. пустота под капюшоном Анонима — абсолютно чёрная при любом свете;
##   5. стены и мебель локаций — твёрдые (невидимая оболочка, сквозь них не пройти).
##
## Подключён ко всем моделям проекта: в Godot выбери модель → вкладка «Импорт» → «Скрипт импорта».
@tool
extends EditorScenePostImport


# ── Настройки ─────────────────────────────────────────────────────────────────

## Модели из этих папок остаются без твёрдой оболочки — сквозь персонажей можно проходить.
const FOLDERS_WITHOUT_COLLISION: Array[String] = ["/characters/"]

## Части модели с этим словом в имени тоже без оболочки: ступени, перила (по ним ходят через невидимые пандусы).
const NO_COLLISION_MARK := "nocol"

## Материалы без блика: стекло окна в комнате (иначе на стекле горит «звезда» от лампы).
const MATERIALS_WITHOUT_SHINE: Array[String] = ["RwGlass"]

## Материалы, чьё имя кончается этим словом, — абсолютная чернота (провал под капюшоном Анонима).
const VOID_MATERIAL_SUFFIX := "Void"

## Яркость свечения по текстуре свечения.
const GLOW_STRENGTH := 1.8


# ── Работа ────────────────────────────────────────────────────────────────────

func _post_import(scene: Node) -> Object:
	var solid := _needs_collision(get_source_file())
	for mesh_node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		_fix_materials(mesh_node.mesh)
		if solid and not NO_COLLISION_MARK in String(mesh_node.name).to_lower():
			_add_collision(mesh_node, scene)
	return scene


func _needs_collision(source_path: String) -> bool:
	var path := source_path.to_lower()
	for folder: String in FOLDERS_WITHOUT_COLLISION:
		if folder in path:
			return false
	return true


func _fix_materials(mesh: Mesh) -> void:
	if mesh == null:
		return
	for i in mesh.get_surface_count():
		var mat := mesh.surface_get_material(i) as StandardMaterial3D
		if mat == null:
			continue
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		if mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
			mat.vertex_color_use_as_albedo = true   # тени, запечённые в цвета вершин, затемняют текстуру
		if mat.resource_name in MATERIALS_WITHOUT_SHINE:
			mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		if mat.resource_name.ends_with(VOID_MATERIAL_SUFFIX):
			_make_void(mat)
		else:
			_fix_glow(mat)


## Свечение по текстуре — мягкое (умножение). Свечение одним цветом без текстуры
## (плафоны фонарей моста) оставляем как есть: плафон горит, как в жизни.
func _fix_glow(mat: StandardMaterial3D) -> void:
	if mat.emission_texture:
		mat.emission_enabled = true
		mat.emission = Color.WHITE
		mat.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		mat.emission_energy_multiplier = GLOW_STRENGTH
	elif mat.emission == Color.BLACK:
		mat.emission_enabled = false


## Абсолютная чернота при любом свете: фонарик, фонари, туман и тени её не трогают.
func _make_void(mat: StandardMaterial3D) -> void:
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


## Невидимая твёрдая оболочка точно по форме части модели.
func _add_collision(mesh_node: MeshInstance3D, root: Node) -> void:
	if mesh_node.mesh == null:
		return
	var body := StaticBody3D.new()
	body.name = "Collision"
	var shape := CollisionShape3D.new()
	shape.shape = mesh_node.mesh.create_trimesh_shape()
	body.add_child(shape)
	mesh_node.add_child(body)
	body.owner = root
	shape.owner = root
