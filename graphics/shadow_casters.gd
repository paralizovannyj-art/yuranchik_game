extends Node
## Ускорение теней: каждая лампа рисует в свою тень только то, что она может осветить.
## Без этого лампа каждый кадр рисует в тень все предметы в своём радиусе — и те, что за стеной
## в соседней комнате (в «Слабом ПК» тени были почти половиной времени кадра).
##
## При запуске от каждой лампы из lights идут лучи к углам и центру каждого предмета. Лучи
## задевают только коробку локации (стены, пол, потолок): двери, окна и сами предметы не мешают,
## поэтому лампа, которая светит через открытую дверь, тень предмета за дверью не теряет.
## Предмет, до которого ни один луч не дошёл (за стеной или дальше радиуса), в тень лампы не идёт —
## его тень всё равно не видна. Картинка не меняется.
##
## Как устроено: у каждой лампы свой слой (2, 3, …), у предмета — слои ламп, которые его видят,
## и слой CAMERA_LAYER (его видит камера). Коробка локации, двери, окна, плинтусы — общие (слой 1),
## их тень рисуют все лампы. Лампы не из списка (фонарик телефона) рисуют в тень всё.
## Предмет со своим особым слоем (не 1) свой слой сохраняет, к нему добавляются только слои ламп.
## Поэтому декали, которые не должны ложиться на такой предмет, берут только слои 1 и CAMERA_LAYER.

const CAMERA_LAYER := 20

## Лампы с тенью, которые стоят на месте.
@export var lights: Array[NodePath] = []
## Что рисует тень для всех ламп (кроме узлов Structure и дверей — они общие всегда).
@export var shared: Array[NodePath] = []
## Где искать предметы.
@export var areas: Array[NodePath] = []


func _ready() -> void:
	# стены из CSG получают коллизию не сразу, а через пару кадров после загрузки:
	# ждём, пока коробка появится в физике (иначе лучи пройдут сквозь стены)
	for i in 30:
		await get_tree().physics_frame
		if _structure_ready():
			break
	_assign()


func _structure_ready() -> bool:
	for p: NodePath in areas:
		var area := get_node_or_null(p)
		if area == null:
			continue
		var s := area.get_node_or_null("Structure")
		if s == null:
			continue
		for c: CSGShape3D in s.find_children("*", "CSGShape3D", true, false):
			if c.is_root_shape() and c.use_collision and c.get_meshes().is_empty():
				return false
	return true


func _assign() -> void:
	var space := get_viewport().get_world_3d().direct_space_state
	var shared_roots: Array[Node] = []
	for p: NodePath in shared:
		var n := get_node_or_null(p)
		if n:
			shared_roots.append(n)
	# лучи задевает только коробка: всё остальное с коллизией — в исключения
	var structure: Array[Node] = []
	var props: Array[GeometryInstance3D] = []
	var exclude: Array[RID] = []
	for p: NodePath in areas:
		var area := get_node_or_null(p)
		if area == null:
			continue
		for c: Node in area.get_children():
			if c.name == &"Structure":
				structure.append(c)
		for b: CollisionObject3D in area.find_children("*", "CollisionObject3D", true, false):
			if not _under(b, structure):
				exclude.append(b.get_rid())
		for g: GeometryInstance3D in area.find_children("*", "GeometryInstance3D", true, false):
			if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
				continue
			if _under(g, structure) or _under(g, shared_roots) or _in_door(g):
				continue
			props.append(g)

	# слои, уже занятые особыми предметами (Хьюга — 11), и слой камеры лампам не раздаём
	var taken := 1 | (1 << (CAMERA_LAYER - 1))
	for g in props:
		if not g.layers & 1:
			taken |= g.layers
	var bits: Array[int] = []
	var ls: Array[Light3D] = []
	var next := 1 # бит 1 = слой 2
	for i in lights.size():
		var l := get_node_or_null(lights[i]) as Light3D
		if l == null or not l.shadow_enabled:
			continue
		while next < 20 and taken & (1 << next):
			next += 1
		if next >= 20:
			push_warning("shadow_casters: не хватило слоёв для лампы %s — она рисует в тень всё" % l.name)
			continue
		var bit := 1 << next
		next += 1
		l.shadow_caster_mask = 1 | bit
		ls.append(l)
		bits.append(bit)

	var q := PhysicsRayQueryParameters3D.new()
	q.exclude = exclude
	var skipped := 0
	for g in props:
		# обычный предмет (слой 1) уходит на слой камеры; у предмета со своим особым слоем
		# (Хьюга на слое 11 — её контактная тень-декаль его не задевает) этот слой остаётся
		var mask := (1 << (CAMERA_LAYER - 1)) if g.layers & 1 else g.layers
		var box := g.global_transform * g.get_aabb()
		var pts := _points(box)
		for i in ls.size():
			if _sees(space, q, ls[i], pts):
				mask |= bits[i]
			else:
				skipped += 1
		g.layers = mask
	print_verbose("shadow_casters: ", props.size(), " предметов, пропущено пар лампа–предмет: ", skipped)


func _sees(space: PhysicsDirectSpaceState3D, q: PhysicsRayQueryParameters3D, l: Light3D, pts: Array[Vector3]) -> bool:
	var from := l.global_position
	var reach: float = l.omni_range if l is OmniLight3D else (l as SpotLight3D).spot_range
	for p in pts:
		if from.distance_to(p) > reach + 0.05:
			continue
		q.from = from
		q.to = p
		if space.intersect_ray(q).is_empty():
			return true
	return false


## Центр и углы коробки, чуть внутрь (угол ровно на стене задел бы стену).
func _points(b: AABB) -> Array[Vector3]:
	var c := b.get_center()
	var out: Array[Vector3] = [c]
	for i in 8:
		var corner := b.get_endpoint(i)
		out.append(corner.lerp(c, 0.08))
	return out


func _under(n: Node, roots: Array[Node]) -> bool:
	for r in roots:
		if r == n or r.is_ancestor_of(n):
			return true
	return false


func _in_door(n: Node) -> bool:
	var p := n.get_parent()
	while p:
		if p.has_method("interact") and p is Node3D and p.get_script() and p.get("closed_yaw") != null:
			return true
		p = p.get_parent()
	return false
