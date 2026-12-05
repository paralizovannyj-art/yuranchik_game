class_name CofDecals
extends Node3D
## Декали как в Cry of Fear (gl_decals.cpp, система из мода Paranoia): следы пуль, кровь.
## Один такой узел на сцену (обычно в корне локации). Вызывать:
##   CofDecals.find(self).paste_ray(откуда, куда, "shot")      — след от выстрела;
##   CofDecals.find(self).bleed(точка_попадания, направление, урон) — кровь на стене за раненым;
##   CofDecals.find(self).paste(точка, нормаль, "bloodofdead1", true) — постоянная декаль.
## Как в CoF:
## - картинка из группы выбирается случайно; размер — из таблицы групп (decals/decals.json);
## - декаль ложится на все грани стен рядом (наклон не больше ~45° от стены, ближе радиуса декали)
##   и обрезается по квадрату декали, поэтому не висит в воздухе за углом;
## - новая декаль того же размера рядом со старой (ближе overlay × размер) встаёт на её место;
## - обычных декалей не больше 1024 (старые исчезают), постоянных — не больше 256;
## - только на стенах и предметах мира — не на персонажах (у них CofStudioLighting) и не на воде.
## Картинки и группы — из игры (gfx/decals/*.tga и decalinfo.txt, достаёт extract_cof.py):
## shot, redblood, yellowblood, hands, bloodofdead1..7, bloodhands, bloodstains, bloodbigsplat1/2,
## leaves1..3, klotter1..9 (граффити), klister1/2 (наклейки), suicide1, trail1..3, glassbreak1..3.

const UNIT := 0.0254
const MAX_CUSTOMDECALS := 1024
const MAX_STATICDECALS := 256
const DECAL_DIR := "res://graphics/cof/decals/"
const SHADER := preload("res://graphics/cof/shaders/cof_decal.gdshader")
## Сдвиг от стены (в CoF — glPolygonOffset), метры.
const OFFSET := 0.002
const CELL := 2.0

## Где искать стены. Пусто — у родителя этого узла и ниже.
@export var world_root: Node3D
## Экспозиция окружения (как в cof_environment.tres), нужна, чтобы умножение шло в гамме экрана.
@export var exposure := 1.4

var _groups: Dictionary = {}          # имя → Array[Dictionary{tex, hx, hy, overlay}]
var _decals: Array = []               # кольцо обычных декалей
var _cur := 0
var _static: Array = []
var _meshes: Array = []               # кэш стен: Dictionary{mi, xf, tris, aabb, grid, big}
var _meshes_ready := false
var _warmed := false
var _space := RID()
var _batches: Dictionary = {}         # текстура → MeshInstance3D
var _dirty: Dictionary = {}


static func find(from: Node) -> CofDecals:
	var list := from.get_tree().get_nodes_in_group("cof_decals")
	return list[0] if not list.is_empty() else null


func _ready() -> void:
	add_to_group("cof_decals")
	# стены разложить заранее, при загрузке, а не при первом выстреле
	_warm.call_deferred()
	top_level = true
	global_transform = Transform3D.IDENTITY
	var f := FileAccess.open(DECAL_DIR + "decals.json", FileAccess.READ)
	if f == null:
		push_warning("CofDecals: нет decals.json")
		return
	var data: Dictionary = JSON.parse_string(f.get_as_text())
	for g: String in data:
		var entries: Array = []
		for e: Array in data[g]:
			var path: String = DECAL_DIR + str(e[0]) + ".png"
			if not ResourceLoader.exists(path):
				continue
			# в decalinfo размер полный, в коде CoF берётся половина
			entries.append({"tex": load(path), "hx": float(e[1]) * 0.5 * UNIT, "hy": float(e[2]) * 0.5 * UNIT, "overlay": float(e[3]) * 2.0})
		if not entries.is_empty():
			_groups[g] = entries


func _warm() -> void:
	if _warmed:
		return
	_warmed = true
	_ensure_meshes()
	for m: Dictionary in _meshes:
		if is_instance_valid(m.mi):
			_refresh(m)


## Убрать все декали (decalsclear).
func clear() -> void:
	_decals.clear()
	_static.clear()
	_cur = 0
	for t in _batches:
		_dirty[t] = true


## Луч от from до to: где попал в стену мира — там декаль (CreateDecalTrace).
## Луч ищет попадание по самим моделям мира (как трассировка по карте в CoF), поэтому
## тела столкновений не нужны. Если по пути физический луч встретил персонажа — декали нет.
func paste_ray(from: Vector3, to: Vector3, group: String, persistent := false) -> bool:
	var hit := raycast_world(from, to)
	if hit.is_empty():
		return false
	var q := PhysicsRayQueryParameters3D.create(from, hit.position)
	var ph := get_world_3d().direct_space_state.intersect_ray(q)
	if not ph.is_empty() and not _is_world(ph.collider):
		return false
	return paste(hit.position, hit.normal, group, persistent)


## Ближайшее попадание луча в стены мира: {position, normal} или пусто.
## Стены лежат в отдельном физическом мире только для декалей (_space): там луч считает
## движок, а обычные лучи игры эти копии стен не видят.
func raycast_world(from: Vector3, to: Vector3) -> Dictionary:
	_warm()
	if not _space.is_valid():
		return {}
	var q := PhysicsRayQueryParameters3D.create(from, to)
	q.hit_back_faces = true
	var hit := PhysicsServer3D.space_get_direct_state(_space).intersect_ray(q)
	if hit.is_empty():
		return {}
	var nrm: Vector3 = hit.normal
	if nrm.dot(to - from) > 0.0:
		nrm = -nrm
	return {"position": hit.position, "normal": nrm}


## Кровь на стене за раненым (CBaseEntity::TraceBleed): 1, 2 или 4 капли
## в зависимости от урона, с разбросом 0.1–0.3, лучом 172 юнита по ходу выстрела.
func bleed(point: Vector3, shot_dir: Vector3, damage: float, group := "redblood") -> void:
	var noise := 0.1
	var count := 1
	if damage >= 25.0:
		noise = 0.3
		count = 4
	elif damage >= 10.0:
		noise = 0.2
		count = 2
	var d := shot_dir.normalized()
	for i in count:
		var dir := d + Vector3(randf_range(-noise, noise), randf_range(-noise, noise), randf_range(-noise, noise))
		paste_ray(point, point + dir * 172.0 * UNIT, group)


## Декаль в точке стены с нормалью normal (CreateDecal).
func paste(point: Vector3, normal: Vector3, group: String, persistent := false) -> bool:
	if not _groups.has(group):
		return false
	var entries: Array = _groups[group]
	var e: Dictionary = entries[randi() % entries.size()]
	var n := normal.normalized()
	var axes := _up_right(n)
	var up: Vector3 = axes[0]
	var right: Vector3 = axes[1]
	var hx: float = e.hx
	var hy: float = e.hy
	var radius := sqrt(hx * hx + hy * hy)
	var ox := point.dot(right)
	var oy := point.dot(up)
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var touched := {}
	_ensure_meshes()
	for m: Dictionary in _meshes:
		if not is_instance_valid(m.mi):
			continue
		_refresh(m)
		var box: AABB = m.aabb
		if not box.grow(radius).has_point(point):
			continue
		var tris: PackedVector3Array = m.tris
		for t in _candidates(m, point, radius):
			var a := tris[t * 3]
			var b := tris[t * 3 + 1]
			var c := tris[t * 3 + 2]
			# быстрый отсев: треугольник целиком сбоку от квадрата декали
			var ra := (a - point).dot(right)
			var rb := (b - point).dot(right)
			var rc := (c - point).dot(right)
			if (ra > hx and rb > hx and rc > hx) or (ra < -hx and rb < -hx and rc < -hx):
				continue
			var ua := (a - point).dot(up)
			var ub := (b - point).dot(up)
			var uc := (c - point).dot(up)
			if (ua > hy and ub > hy and uc > hy) or (ua < -hy and ub < -hy and uc < -hy):
				continue
			var fn := (b - a).cross(c - a)
			if fn.length_squared() < 1e-12:
				continue
			fn = fn.normalized()
			# двусторонние модели: грань смотрит туда же, куда стена в точке попадания
			if fn.dot(n) < 0.0:
				fn = -fn
			if fn.dot(n) < 0.7:
				continue
			# грань не дальше радиуса декали (и не за стеной)
			var dist := n.dot(a - point)
			if dist > radius or dist < -0.03:
				continue
			var poly := PackedVector3Array([a, b, c])
			poly = _clip(poly, right, point - right * hx)
			poly = _clip(poly, -right, point + right * hx)
			poly = _clip(poly, up, point - up * hy)
			poly = _clip(poly, -up, point + up * hy)
			if poly.size() < 3:
				continue
			touched[m.mi] = true
			var off := fn * OFFSET
			for k in range(1, poly.size() - 1):
				for p: Vector3 in [poly[0], poly[k], poly[k + 1]]:
					verts.append(p + off)
					var tx: float = ((p.dot(right) - ox) / hx + 1.0) * 0.5
					var ty: float = ((p.dot(up) - oy) / hy + 1.0) * 0.5
					uvs.append(Vector2(tx, 1.0 - ty))
	if verts.is_empty():
		return false
	var d := {"point": point, "entry": e, "verts": verts, "uvs": uvs, "meshes": touched}
	if persistent:
		if _static.size() >= MAX_STATICDECALS:
			push_warning("CofDecals: слишком много постоянных декалей")
			return false
		_static.append(d)
	else:
		var slot := _find_overlap(d, right, up)
		if slot >= 0:
			_dirty[_decals[slot].entry.tex] = true
			_decals[slot] = d
		elif _decals.size() < MAX_CUSTOMDECALS:
			_decals.append(d)
		else:
			_dirty[_decals[_cur].entry.tex] = true
			_decals[_cur] = d
			_cur = (_cur + 1) % MAX_CUSTOMDECALS
	_dirty[e.tex] = true
	return true


## Старая декаль того же размера на той же стене слишком близко — её место займёт новая.
func _find_overlap(d: Dictionary, right: Vector3, up: Vector3) -> int:
	var e: Dictionary = d.entry
	for k in _decals.size():
		var o: Dictionary = _decals[k]
		if o.entry.hx != e.hx or o.entry.hy != e.hy:
			continue
		var same := false
		for mi in d.meshes:
			if o.meshes.has(mi):
				same = true
				break
		if not same:
			continue
		var dv: Vector3 = o.point - d.point
		if absf(dv.dot(right)) < e.hx * e.overlay and absf(dv.dot(up)) < e.hy * e.overlay:
			return k
	return -1


## GetUpRight из CoF (оси Godot: вверх — Y).
func _up_right(forward: Vector3) -> Array:
	var up := Vector3.UP if (absf(forward.x) > 1e-6 or absf(forward.z) > 1e-6) else Vector3.RIGHT
	var right := forward.cross(up).normalized()
	up = forward.cross(right).normalized()
	return [up, right]


## Отрезать часть многоугольника позади плоскости (ClipPolygonByPlane).
func _clip(poly: PackedVector3Array, normal: Vector3, plane_point: Vector3) -> PackedVector3Array:
	var out := PackedVector3Array()
	var n := poly.size()
	if n == 0:
		return out
	for i in n:
		var p1 := poly[i]
		var p2 := poly[(i + 1) % n]
		var d1 := (p1 - plane_point).dot(normal)
		var d2 := (p2 - plane_point).dot(normal)
		if d1 >= 0.0:
			out.append(p1)
		if (d1 >= 0.0) != (d2 >= 0.0):
			out.append(p1 + (p2 - p1) * (d1 / (d1 - d2)))
	return out


func _process(_delta: float) -> void:
	if _dirty.is_empty():
		return
	for tex in _dirty:
		_rebuild(tex)
	_dirty.clear()


## Все декали одной картинки — одна сетка.
func _rebuild(tex: Texture2D) -> void:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	for list in [_static, _decals]:
		for d: Dictionary in list:
			if d.entry.tex == tex:
				verts.append_array(d.verts)
				uvs.append_array(d.uvs)
	var mi: MeshInstance3D = _batches.get(tex)
	if mi == null:
		mi = MeshInstance3D.new()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var mat := ShaderMaterial.new()
		mat.shader = SHADER
		mat.set_shader_parameter("decal_tex", tex)
		mat.set_shader_parameter("exposure", exposure)
		mi.material_override = mat
		add_child(mi)
		_batches[tex] = mi
	if verts.is_empty():
		mi.mesh = null
		return
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = verts
	arr[Mesh.ARRAY_TEX_UV] = uvs
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mi.mesh = am


# --- стены мира: треугольники в мировых координатах, разложенные по клеткам 2 м ---

func _ensure_meshes() -> void:
	if _meshes_ready:
		return
	_meshes_ready = true
	var root: Node = world_root if world_root else get_parent()
	if root == null:
		return
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if mi == self or _batches.values().has(mi) or not _mesh_is_world(mi):
			continue
		_meshes.append({"mi": mi, "xf": Transform3D(), "tris": PackedVector3Array(), "aabb": AABB(), "grid": {}, "big": PackedInt32Array(), "built": false})


func _refresh(m: Dictionary) -> void:
	var mi: MeshInstance3D = m.mi
	var xf := mi.global_transform
	if m.built and xf.is_equal_approx(m.xf):
		return
	m.built = true
	m.xf = xf
	var tris := PackedVector3Array()
	for s in mi.mesh.get_surface_count():
		var arr := mi.mesh.surface_get_arrays(s)
		var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
		var idx = arr[Mesh.ARRAY_INDEX]
		if idx is PackedInt32Array and not idx.is_empty():
			for i in idx:
				tris.append(xf * v[i])
		else:
			for p in v:
				tris.append(xf * p)
	m.tris = tris
	m.aabb = xf * mi.get_aabb()
	_update_body(m)
	var grid := {}
	var big := PackedInt32Array()
	for t in tris.size() / 3:
		var a := tris[t * 3]
		var lo := a.min(tris[t * 3 + 1]).min(tris[t * 3 + 2])
		var hi := a.max(tris[t * 3 + 1]).max(tris[t * 3 + 2])
		var c0 := Vector3i((lo / CELL).floor())
		var c1 := Vector3i((hi / CELL).floor())
		var cells := (c1.x - c0.x + 1) * (c1.y - c0.y + 1) * (c1.z - c0.z + 1)
		if cells > 64:
			big.append(t)
			continue
		for x in range(c0.x, c1.x + 1):
			for y in range(c0.y, c1.y + 1):
				for z in range(c0.z, c1.z + 1):
					var key := Vector3i(x, y, z)
					var cell: PackedInt32Array = grid.get(key, PackedInt32Array())
					cell.append(t)
					grid[key] = cell
	m.grid = grid
	m.big = big


## Копия стены в физическом мире декалей.
func _update_body(m: Dictionary) -> void:
	if not _space.is_valid():
		_space = PhysicsServer3D.space_create()
		PhysicsServer3D.space_set_active(_space, true)
	if m.has("body"):
		PhysicsServer3D.free_rid(m.body)
		PhysicsServer3D.free_rid(m.shape)
		m.erase("body")
	var tris: PackedVector3Array = m.tris
	if tris.size() < 3:
		return
	var shape := PhysicsServer3D.concave_polygon_shape_create()
	PhysicsServer3D.shape_set_data(shape, {"faces": tris, "backface_collision": true})
	var body := PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(body, PhysicsServer3D.BODY_MODE_STATIC)
	PhysicsServer3D.body_add_shape(body, shape)
	PhysicsServer3D.body_set_state(body, PhysicsServer3D.BODY_STATE_TRANSFORM, Transform3D.IDENTITY)
	PhysicsServer3D.body_set_space(body, _space)
	m.body = body
	m.shape = shape


func _exit_tree() -> void:
	for m: Dictionary in _meshes:
		if m.has("body"):
			PhysicsServer3D.free_rid(m.body)
			PhysicsServer3D.free_rid(m.shape)
			m.erase("body")
	if _space.is_valid():
		PhysicsServer3D.free_rid(_space)
		_space = RID()
	_meshes.clear()
	_meshes_ready = false
	_warmed = false


func _candidates(m: Dictionary, point: Vector3, radius: float) -> PackedInt32Array:
	var out := PackedInt32Array(m.big)
	var seen := {}
	var c0 := Vector3i(((point - Vector3.ONE * radius) / CELL).floor())
	var c1 := Vector3i(((point + Vector3.ONE * radius) / CELL).floor())
	for x in range(c0.x, c1.x + 1):
		for y in range(c0.y, c1.y + 1):
			for z in range(c0.z, c1.z + 1):
				var key := Vector3i(x, y, z)
				if m.grid.has(key):
					for t in m.grid[key]:
						if not seen.has(t):
							seen[t] = true
							out.append(t)
	return out


func _mesh_is_world(mi: MeshInstance3D) -> bool:
	if mi.mesh == null or mi.skin != null or mi.is_in_group("cof_water") or mi.is_in_group("cof_no_decals"):
		return false
	var n: Node = mi
	while n:
		if n.is_in_group("cof_no_decals") or n.is_in_group("cof_water"):
			return false
		for c in n.get_children():
			if c is CofStudioLighting:
				return false
		n = n.get_parent()
	for s in mi.mesh.get_surface_count():
		var mat := mi.get_active_material(s)
		if mat is ShaderMaterial and (mat as ShaderMaterial).shader and (mat as ShaderMaterial).shader.resource_path.contains("cof_water"):
			return false
	return true


## Попадание в мир, а не в персонажа (в CoF декали не ложатся на энтити).
func _is_world(o: Object) -> bool:
	if o is CharacterBody3D or o is RigidBody3D:
		return false
	var n := o as Node
	while n:
		if n.is_in_group("cof_no_decals") or n.is_in_group("cof_water"):
			return false
		for c in n.get_children():
			if c is CofStudioLighting:
				return false
		n = n.get_parent()
	return true
