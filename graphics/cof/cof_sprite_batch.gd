class_name CofSpriteBatch
extends MultiMeshInstance3D
## Пачка одинаковых спрайтов Cry of Fear (снежинки, капли, брызги, частицы).
## Каждый кадр: begin() → add(...) для каждого спрайта → commit().
## Координаты — мировые (узел сам стоит в начале мира), размеры — в метрах.
## Картинки берутся из graphics/cof/textures (их достаёт extract_cof.py),
## сведения о кадрах — из textures/sprites.json.

const TEX_DIR := "res://graphics/cof/textures/"
const SHADER_ADD := preload("res://graphics/cof/shaders/cof_sprite_add.gdshader")
const SHADER_MIX := preload("res://graphics/cof/shaders/cof_sprite_mix.gdshader")
const FLOATS := 20  # 12 — положение, 4 — цвет, 4 — кадр и поворот

static var _manifest: Dictionary = {}

## Сколько кадров в спрайте (как numframes в .spr).
var frames := 1

var _buf := PackedFloat32Array()
var _count := 0
var _max := 0


## Сведения о спрайте по имени из игры ("snowflake", "sprites/fog2.spr" и т. п.).
## Пустой словарь, если такого спрайта нет.
static func sprite_info(sprite_name: String) -> Dictionary:
	if _manifest.is_empty():
		var j := load(TEX_DIR + "sprites.json") as JSON
		if j:
			_manifest = j.data
	return _manifest.get(sprite_name.get_file().get_basename(), {})


## mesh — форма одного спрайта (квадрат 1×1 или треугольник капли),
## additive — сложение цвета (true) или обычная прозрачность,
## facing — всегда лицом к экрану.
func setup(sprite_name: String, mesh_shape: Mesh, additive: bool, facing: bool, max_count: int) -> bool:
	var info := sprite_info(sprite_name)
	if info.is_empty():
		push_warning("CofSpriteBatch: нет спрайта %s" % sprite_name)
		return false
	frames = int(info.frames)
	var mat := ShaderMaterial.new()
	mat.shader = SHADER_ADD if additive else SHADER_MIX
	mat.set_shader_parameter("sprite_tex", load(TEX_DIR + str(info.file)))
	mat.set_shader_parameter("sheet", Vector2i(int(info.cols), int(info.rows)))
	mat.set_shader_parameter("billboard", 1 if facing else 0)
	material_override = mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	top_level = true
	global_transform = Transform3D.IDENTITY
	# спрайты разбросаны по всему миру: не отсекать пачку целиком
	custom_aabb = AABB(Vector3(-1e5, -1e5, -1e5), Vector3(2e5, 2e5, 2e5))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh_shape
	mm.instance_count = max_count
	mm.visible_instance_count = 0
	multimesh = mm
	_max = max_count
	_buf.resize(max_count * FLOATS)
	return true


## Ширина/высота картинки в пикселях (= юнитах GoldSrc при масштабе 1).
static func sprite_size(sprite_name: String) -> Vector2:
	var info := sprite_info(sprite_name)
	if info.is_empty():
		return Vector2(32, 32)
	return Vector2(float(info.width), float(info.height))


func begin() -> void:
	_count = 0


## Добавить спрайт: basis задаёт размер (и наклон), pos — центр.
func add(basis: Basis, pos: Vector3, color: Color, frame := 0.0, rotation_rad := 0.0) -> void:
	if _count >= _max:
		return
	var i := _count * FLOATS
	_buf[i] = basis.x.x
	_buf[i + 1] = basis.y.x
	_buf[i + 2] = basis.z.x
	_buf[i + 3] = pos.x
	_buf[i + 4] = basis.x.y
	_buf[i + 5] = basis.y.y
	_buf[i + 6] = basis.z.y
	_buf[i + 7] = pos.y
	_buf[i + 8] = basis.x.z
	_buf[i + 9] = basis.y.z
	_buf[i + 10] = basis.z.z
	_buf[i + 11] = pos.z
	_buf[i + 12] = color.r
	_buf[i + 13] = color.g
	_buf[i + 14] = color.b
	_buf[i + 15] = color.a
	_buf[i + 16] = frame
	_buf[i + 17] = rotation_rad
	_buf[i + 18] = 0.0
	_buf[i + 19] = 0.0
	_count += 1


## Быстрый путь для тысяч спрайтов: вызывающий сам заполнил массив
## (по FLOATS чисел на спрайт, как в add) и отдаёт его целиком.
func commit_buffer(buffer: PackedFloat32Array, count: int) -> void:
	if multimesh == null:
		return
	multimesh.buffer = buffer
	multimesh.visible_instance_count = mini(count, _max)


func commit() -> void:
	if multimesh == null:
		return
	multimesh.buffer = _buf
	multimesh.visible_instance_count = _count
