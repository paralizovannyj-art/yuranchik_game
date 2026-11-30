class_name CofGrass
extends Node3D
## Трава Cry of Fear (grass.cpp, энтити env_grass_sprite в картах CoF).
## Вокруг игрока квадрат ±radius; в нём count пучков-картинок. Каждый пучок луч
## опускает с высоты этого узла вниз; растёт пучок только если луч попал в тело из группы
## ground_group (в игре — только на текстуре земли с нужным именем, например c2_sgras1).
## Пучок, оставшийся за краем квадрата, переносится на другую сторону — трава «едет» с игроком.
## Высота каждого 0.7–1 от полной, половина отражена зеркально. У края — тает.
## Пример из карт CoF: c2_ris.spr, scale 0.3, mode 1 (лицом к игроку), radius 500.

const UNIT := 0.0254
const FADE_RANGE := 0.7
const S := CofSpriteBatch.FLOATS
const SHADER := preload("res://graphics/cof/shaders/cof_grass.gdshader")

enum Mode { SCREEN_PARALLEL, FACING_PLAYER, FIXED }

## Картинка (спрайт из игры): c2_ris, c2_grankvist, cof_grass.
@export var sprite := "c2_ris"
## Масштаб картинки (scale у энтити): высота = высота картинки в пикселях × scale юнитов.
@export var sprite_scale := 0.3
## Сколько пучков (numents).
@export var count := 1000
## Полуразмер квадрата вокруг игрока, юниты GoldSrc.
@export var radius := 500.0
@export var mode := Mode.FACING_PLAYER
## Группа тел, на которых растёт трава.
@export var ground_group := "cof_grass"
## Вокруг кого растёт (игрок). Пусто — текущая камера.
@export var follow: Node3D

var _batch: CofSpriteBatch
var _mat: ShaderMaterial
var _buf := PackedFloat32Array()
var _pos := PackedVector2Array()  # x, z каждого пучка
var _vis := PackedByteArray()
var _ready_done := false
var _dirty := false
var _half_w := 0.0
var _height := 0.0


func _ready() -> void:
	var size := CofSpriteBatch.sprite_size(sprite)
	_half_w = size.x * sprite_scale * 0.5 * UNIT
	_height = size.y * sprite_scale * UNIT
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	# низ картинки на земле: x от −1 до 1 (× полуширина), y от 0 до 1 (× высота)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, 1, 0), Vector3(1, 1, 0), Vector3(1, 0, 0), Vector3(-1, 0, 0)])
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	a[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	_batch = CofSpriteBatch.new()
	add_child(_batch)
	if not _batch.setup(sprite, m, false, false, count):
		return
	var info := CofSpriteBatch.sprite_info(sprite)
	_mat = ShaderMaterial.new()
	_mat.shader = SHADER
	_mat.set_shader_parameter("sprite_tex", load(CofSpriteBatch.TEX_DIR + str(info.file)))
	_mat.set_shader_parameter("mode", int(mode))
	_mat.set_shader_parameter("radius", radius * UNIT)
	_mat.set_shader_parameter("fade_range", FADE_RANGE)
	_batch.material_override = _mat
	_buf.resize(count * S)
	_pos.resize(count)
	_vis.resize(count)


func _center() -> Vector3:
	if follow:
		return follow.global_position
	var cam := get_viewport().get_camera_3d()
	return cam.global_position if cam else global_position


func _process(_delta: float) -> void:
	if _mat == null:
		return
	var p := _center()
	var r := radius * UNIT
	var mn := Vector2(p.x - r, p.z - r)
	var mx := Vector2(p.x + r, p.z + r)
	var space := get_world_3d().direct_space_state
	if not _ready_done:
		for i in count:
			_pos[i] = Vector2(randf_range(mn.x, mx.x), randf_range(mn.y, mx.y))
			_place(space, i)
		_ready_done = true
	else:
		# вышедшие за квадрат — на другую сторону, по второй оси случайно (UpdateGrassSpritePosition)
		var r2 := r * 2.0
		for i in count:
			var q := _pos[i]
			var sx := false
			var sy := false
			if q.x > mx.x:
				while q.x > mx.x:
					q.x -= r2
				sx = true
			elif q.x < mn.x:
				while q.x < mn.x:
					q.x += r2
				sx = true
			if q.y > mx.y:
				while q.y > mx.y:
					q.y -= r2
				sy = true
			elif q.y < mn.y:
				while q.y < mn.y:
					q.y += r2
				sy = true
			if sx or sy:
				if sx and not sy:
					q.y = randf_range(mn.y, mx.y)
				elif sy and not sx:
					q.x = randf_range(mn.x, mx.x)
				_pos[i] = q
				_place(space, i)
	_commit()


## Опустить пучок i на землю: растёт, только если внизу тело из группы травы.
func _place(space: PhysicsDirectSpaceState3D, i: int) -> void:
	_vis[i] = 0
	_dirty = true
	# пока не на траве — нулевой размер (порядок пучков не меняется)
	_buf[i * S + 16] = 0.0
	_buf[i * S + 17] = 0.0
	var q := _pos[i]
	var from := Vector3(q.x, global_position.y, q.y)
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 8192.0 * UNIT))
	if hit.is_empty() or not _in_group(hit.collider):
		return
	_vis[i] = 1
	var v := randf_range(0.7, 1.0)
	var h := v if randi() % 2 == 0 else -v
	var w := i * S
	_buf[w] = 1.0
	_buf[w + 5] = 1.0
	_buf[w + 10] = 1.0
	_buf[w + 3] = hit.position.x
	_buf[w + 7] = hit.position.y
	_buf[w + 11] = hit.position.z
	_buf[w + 12] = 1.0
	_buf[w + 13] = 1.0
	_buf[w + 14] = 1.0
	_buf[w + 15] = 1.0
	_buf[w + 16] = _half_w * h
	_buf[w + 17] = _height * v
	_buf[w + 18] = randf_range(0.0, TAU)


func _in_group(o: Object) -> bool:
	var n := o as Node
	while n:
		if n.is_in_group(ground_group):
			return true
		n = n.get_parent()
	return false


func _commit() -> void:
	if _dirty:
		_batch.commit_buffer(_buf, count)
		_dirty = false
