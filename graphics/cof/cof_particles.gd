class_name CofParticles
extends Node3D
## Частицы Cry of Fear (система Aurora: particlesys.cpp из DeCoF, файлы aurora/*.aur из игры).
## Читает описание эффекта (graphics/cof/aurora/<имя>.json — текст .aur из игры) и считает частицы
## так же, как игра:
## - главная частица привязана к этому узлу и «брызжет» дочерними (spraytype, sprayrate,
##   sprayforce, spraypitch, sprayyaw);
## - у частиц свои время жизни, размер, цвет, прозрачность, кадр и поворот, которые
##   плавно меняются от start* к end*; гравитация (вверх, если больше 0), ветер, сопротивление,
##   отскок от стен (bounce, bouncefriction); поверх может рисоваться вторая (overlaytype);
## - значения "a..b" — случайное число в этих пределах для каждой частицы;
## - картинки лицом к экрану, сложение цвета (additive) или прозрачность (solid/texture).
## Все расстояния в .aur — юниты GoldSrc (1 юнит = 2.54 см), скорости — юниты в секунду.
## Включение/выключение — emitting (в игре — body энтити env_particle): при выключении
## главная частица исчезает, уже вылетевшие доживают.

const UNIT := 0.0254
const AUR_DIR := "res://graphics/cof/aurora/"

## Эффект: имя файла без расширения (cof_smoke, cof_fire, cof_sparks, cof_steam, ...).
@export var effect := "cof_smoke":
	set(v):
		effect = v
		if is_inside_tree():
			_load()
@export var emitting := true

var _types: Dictionary = {}  # имя → описание типа
var _main_type: Dictionary = {}
var _max := 100
var _parts: Array[Dictionary] = []
var _main: Dictionary = {}
var _batches: Dictionary = {}  # имя типа → CofSpriteBatch
var _last_pos := Vector3.ZERO


func _ready() -> void:
	_load()


# ---------------------------------------------------------------- чтение .aur

func _load() -> void:
	for b in _batches.values():
		(b as Node).queue_free()
	_batches.clear()
	_types.clear()
	_parts.clear()
	_main = {}
	_main_type = {}
	var path := AUR_DIR + effect + ".json"
	var j := load(path) as JSON if ResourceLoader.exists(path) else null
	if j == null or not j.data is Dictionary:
		push_warning("CofParticles: нет эффекта %s" % path)
		return
	var tokens := _tokenize(str(j.data.get("text", "")))
	_max = 100
	var main_name := ""
	var i := 0
	while i < tokens.size():
		var t: String = tokens[i].to_lower()
		if t == "particles" and i + 1 < tokens.size():
			_max = int(float(tokens[i + 1]))
			i += 2
		elif t == "maintype" and i + 1 < tokens.size():
			main_name = tokens[i + 1].to_lower()
			i += 2
		elif t == "{":
			i = _parse_type(tokens, i + 1)
		else:
			i += 1
	_main_type = _types.get(main_name, {})
	# картинка у каждого типа — своя пачка
	for tname: String in _types:
		var ty: Dictionary = _types[tname]
		if ty.sprite == "":
			continue
		var info := CofSpriteBatch.sprite_info(ty.sprite)
		if info.is_empty():
			continue  # картинки нет в игре — в игре такой тип тоже не рисуется
		ty.frames = int(info.frames)
		var q := QuadMesh.new()
		q.size = Vector2.ONE
		var b := CofSpriteBatch.new()
		add_child(b)
		b.setup(ty.sprite, q, ty.additive, true, _max)
		# то, что рисуется поверх другой частицы (overlaytype), — после неё, как в игре
		for other: Dictionary in _types.values():
			if other.overlaytype == tname:
				(b.material_override as Material).render_priority = 1
		_batches[tname] = b
	_last_pos = _gs(global_position)


func _tokenize(text: String) -> PackedStringArray:
	var out := PackedStringArray()
	var re := RegEx.new()
	re.compile("//[^\\n]*|\"([^\"]*)\"|([{}])|([^\\s{}\"]+)")
	for m in re.search_all(text):
		if m.get_string().begins_with("//"):
			continue
		if m.get_start(1) >= 0:
			out.append(m.get_string(1))
		elif m.get_start(2) >= 0:
			out.append(m.get_string(2))
		else:
			out.append(m.get_string(3))
	return out


## Случайный диапазон из "a" или "a..b".
func _range(s: String) -> Vector3:
	var k := s.find("..")
	if k >= 0:
		return Vector3(float(s.substr(0, k)), float(s.substr(k + 2)), 1)
	return Vector3(float(s), float(s), 1)


func _parse_type(tokens: PackedStringArray, i: int) -> int:
	# значения по умолчанию — как в конструкторе ParticleType
	var one := Vector3(1, 1, 1)
	var none := Vector3(0, 0, 0)
	var ty := {
		"name": "", "sprite": "", "additive": true, "frames": 1,
		"spraytype": "", "overlaytype": "",
		"startangle": Vector3(45, 45, 1),
		"startred": one, "startgreen": one, "startblue": one, "startalpha": one,
		"endred": one, "endgreen": one, "endblue": one, "endalpha": one,
		"gravity": none, "windyaw": none, "windstrength": none, "startsize": none,
		"sizedelta": none, "endsize": none, "angledelta": none, "startframe": none,
		"endframe": none, "framerate": none, "lifetime": none, "sprayrate": none,
		"sprayforce": none, "spraypitch": none, "sprayyaw": none, "drag": none,
		"bounce": none, "bouncefriction": none,
		"yawmode": 0, "drawcond": "", "wateronly": false,
	}
	while i < tokens.size() and tokens[i] != "}":
		var key := tokens[i].to_lower()
		var val := tokens[i + 1] if i + 1 < tokens.size() else ""
		i += 2
		match key:
			"name":
				ty.name = val.to_lower()
			"sprite":
				ty.sprite = val
			"rendermode":
				ty.additive = val.to_lower() == "additive"
			"spraytype", "overlaytype":
				ty[key] = val.to_lower()
			"sprayyaw":
				ty.yawmode = {"player": 1, "player_random_low": 2, "player_random_med": 3,
					"player_random_hi": 4}.get(val, 0)
				ty.sprayyaw = _range(val)
			"drawcondition":
				ty.drawcond = val.to_lower()
			"wateronly":
				ty.wateronly = int(val) != 0
			"inheritangle":
				pass  # только для частиц на оружии
			_:
				if ty.has(key):
					ty[key] = _range(val)
	ty.bouncing = ty.bounce.x != 0.0 or ty.bounce.y != 0.0
	if ty.name != "":
		_types[ty.name] = ty
	return i + 1


# ---------------------------------------------------------------- частицы

func _rand(r: Vector3) -> float:
	return randf_range(r.x, r.y)


func _cos(deg: float) -> float:
	return cos(deg_to_rad(deg))


func _sin(deg: float) -> float:
	return sin(deg_to_rad(deg))


## Godot (м) → GoldSrc (юниты, Z вверх, Y = −Z Godot).
func _gs(p: Vector3) -> Vector3:
	return Vector3(p.x, -p.z, p.y) / UNIT


func _godot(p: Vector3) -> Vector3:
	return Vector3(p.x, p.z, -p.y) * UNIT


func _used() -> int:
	var n := _parts.size()
	for p in _parts:
		if p.overlay:
			n += 1
	return n


func _create(type_name: String) -> Dictionary:
	var ty: Dictionary = _types.get(type_name, {})
	if ty.is_empty() or _used() >= _max:
		return {}
	var p := {"type": type_name, "age": 0.0, "age_death": _rand(ty.lifetime)}
	_init_particle(p, ty)
	return p


## ParticleType::InitParticle
func _init_particle(p: Dictionary, ty: Dictionary) -> void:
	var life: float = p.age_death
	var recip := 1.0 / life if life > 0.0 else 0.0  # жизнь 0: умрёт в следующем кадре
	p.vel = Vector3.ZERO
	p.accel = Vector3(0, 0, _rand(ty.gravity))
	p.bound = false
	p.overlay = {}
	if ty.overlaytype != "" and _types.has(ty.overlaytype) and _used() + 1 < _max:
		var o := {"type": ty.overlaytype, "age": p.age, "age_death": p.age_death}
		_init_particle(o, _types[ty.overlaytype])
		p.overlay = o
	p.age_spray = 1.0 / _rand(ty.sprayrate) if ty.spraytype != "" and ty.sprayrate.y > 0.0 else 0.0
	p.size = _rand(ty.startsize)
	p.size_step = (_rand(ty.endsize) - p.size) * recip if ty.endsize.z > 0.0 else _rand(ty.sizedelta)
	p.frame = _rand(ty.startframe)
	p.frame_step = (_rand(ty.endframe) - p.frame) * recip if ty.endframe.z > 0.0 else _rand(ty.framerate)
	for c in ["alpha", "red", "green", "blue"]:
		var v := _rand(ty["start" + c])
		p[c] = v
		p[c + "_step"] = (_rand(ty["end" + c]) - v) * recip
	p.angle = _rand(ty.startangle)
	p.angle_step = _rand(ty.angledelta)
	p.drag = _rand(ty.drag)
	var ws := _rand(ty.windstrength)
	var wy := _rand(ty.windyaw)
	p.wind = Vector3(ws * _cos(wy), ws * _sin(wy), 0)
	p.origin = Vector3.ZERO


func _process(delta: float) -> void:
	if _types.is_empty() or delta <= 0.0:
		return
	var here := _gs(global_position)
	# главная частица: появляется, пока эффект включён, и стоит на месте узла
	if emitting and _main.is_empty() and not _main_type.is_empty():
		_main = _create(_main_type.name)
		if not _main.is_empty():
			_main.bound = true
			_main.age_death = -1.0
			_main.origin = here
			_parts.push_front(_main)
	elif not emitting and not _main.is_empty():
		_main.age_death = 0.0
		_main.bound = false
		_main = {}

	var i := 0
	var count := _parts.size()
	while i < count:
		var p: Dictionary = _parts[i]
		if _update(p, delta, here):
			i += 1
		else:
			_parts.remove_at(i)
			count -= 1
			if is_same(p, _main):
				_main = {}
	_last_pos = here
	_draw()


## ParticleSystem::UpdateParticle; false — частица умерла.
func _update(p: Dictionary, dt: float, here: Vector3) -> bool:
	var ty: Dictionary = _types[p.type]
	p.age += dt
	if p.bound:
		p.vel = (here - p.origin) / dt
		p.origin = here
	else:
		if p.age_death >= 0.0 and p.age > p.age_death:
			return false
		if p.drag != 0.0:
			p.vel += -p.drag * dt * (p.vel - p.wind)
		p.vel += dt * p.accel
		p.origin += dt * p.vel
		if ty.bouncing:
			var target: Vector3 = p.origin + dt * p.vel
			var q := PhysicsRayQueryParameters3D.create(_godot(p.origin), _godot(target))
			var hit := get_world_3d().direct_space_state.intersect_ray(q)
			if hit:
				p.origin = _gs(hit.position)
				var n: Vector3 = hit.normal
				var normal := Vector3(n.x, -n.z, n.y)
				var force := normal.dot(p.vel)
				var keep := 1.0 - _rand(ty.bouncefriction)
				p.vel *= keep
				p.vel += -force * (keep + _rand(ty.bounce)) * normal
	# дочерние частицы
	if p.age_spray > 0.0 and p.age > p.age_spray:
		p.age_spray = p.age + 1.0 / maxf(_rand(ty.sprayrate), 0.0001)
		var child := _create(ty.spraytype)
		if not child.is_empty():
			child.origin = p.origin
			child.vel = p.vel
			var force := _rand(ty.sprayforce)
			if force != 0.0:
				var pitch := _rand(ty.spraypitch)
				var yaw := _rand(ty.sprayyaw)
				if ty.yawmode > 0:
					var spread: int = [0, 0, 10, 20, 50][ty.yawmode]
					yaw = -_view_yaw() + randi_range(-spread, spread)
				var fc := force * _cos(pitch)
				child.vel += Vector3(_cos(yaw) * fc, _sin(yaw) * fc, -_sin(pitch) * force)
			# новая частица в начало списка — в этом кадре уже не двигается, как в игре
			_parts.push_front(child)
	_step(p, dt)
	return true


func _step(p: Dictionary, dt: float) -> void:
	p.size += p.size_step * dt
	p.alpha += p.alpha_step * dt
	p.red += p.red_step * dt
	p.green += p.green_step * dt
	p.blue += p.blue_step * dt
	p.frame += p.frame_step * dt
	if p.angle_step != 0.0:
		p.angle = fposmod(p.angle + p.angle_step * dt, 360.0)
	if not p.overlay.is_empty():
		_step(p.overlay, dt)


## Поворот взгляда игрока в градусах GoldSrc (yaw).
func _view_yaw() -> float:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return 0.0
	var f := -cam.global_basis.z
	return rad_to_deg(atan2(-f.z, f.x))


func _in_water(gs_pos: Vector3) -> bool:
	var q := PhysicsPointQueryParameters3D.new()
	q.position = _godot(gs_pos)
	q.collide_with_areas = true
	for r in get_world_3d().direct_space_state.intersect_point(q, 8):
		var n := r.collider as Node
		while n:
			if n.is_in_group("cof_water"):
				return true
			n = n.get_parent()
	return false


func _draw() -> void:
	for b in _batches.values():
		(b as CofSpriteBatch).begin()
	for p: Dictionary in _parts:
		var d := p
		var water := -1
		while not d.is_empty():
			var ty: Dictionary = _types[d.type]
			var b: CofSpriteBatch = _batches.get(d.type)
			if b and p.size != 0.0:
				var ok := true
				if ty.wateronly or ty.drawcond == "water" or ty.drawcond == "empty":
					if water < 0:
						water = 1 if _in_water(p.origin) else 0
					ok = (water == 1) if ty.drawcond != "empty" else (water == 0)
				elif ty.drawcond != "":
					ok = false  # solid / special — в Godot нет таких «содержимых»
				if ok:
					# поверх (overlay) рисуется на месте, размером и с поворотом основной частицы;
					# угол квадрата на расстоянии size от центра: сторона = size·√2, повёрнут на 45°
					var side := absf(p.size) * sqrt(2.0) * UNIT
					var frame := fposmod(float(d.frame), float(ty.frames))
					var c := Color(d.red, d.green, d.blue, maxf(d.alpha, 0.0))
					b.add(Basis.from_scale(Vector3(side, side, side)), _godot(p.origin), c,
						floorf(frame), deg_to_rad(45.0 - float(p.angle)))
			d = d.overlay
	for b in _batches.values():
		(b as CofSpriteBatch).commit()
