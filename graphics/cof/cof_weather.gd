class_name CofWeather
extends Node3D
## Снег и дождь Cry of Fear (rain.cpp + tri.cpp из DeCoF, энтити rain_settings / rain_modify).
## Высота узла = высота, с которой падают капли (в игре — высота энтити rain_settings).
## Вокруг игрока (камеры) в квадрате ±distance каждую долю секунды появляется капля/снежинка,
## луч вниз по ветру находит, где она упадёт (пол, крыша, вода).
## - Снег: 200 юнитов/с (5 м/с), снежинка 6×6 юнитов лицом к экрану, верхние 80 юнитов проявляется.
## - Дождь: 900 юнитов/с (23 м/с), капля — треугольник 16×92 юнита, наклонён по ветру.
## - Яркость каждой 0.12–0.2, цвет складывается (как в игре). Не больше 4000 сразу.
## - Упала ближе 500 юнитов (12.7 м) от игрока: в воду — расходится круг, на землю — брызги.
## Вода — Area3D или тело в группе "cof_water" (у Area3D в этой группе должен быть коллайдер).
## Значения по умолчанию — снег городских карт CoF (c_cof_city): 1300 в секунду, ветер 80/80.
## Дождь карт CoF: drips_per_second 10000, distance 800, wind (20, 0), wind_random (0, 0).
## Движение капель считает видеокарта (shaders/cof_weather.gdshader), скрипт только
## создаёт новые и убирает упавшие.

const UNIT := 0.0254
const DRIPSPEED := 900.0
const SNOWSPEED := 200.0
const SNOWFADEDIST := 80.0
const MAXDRIPS := 4000
const MAXFX := 4000
const DRIP_HALFHEIGHT := 46.0
const DRIP_HALFWIDTH := 8.0
const SNOW_HALFSIZE := 3.0
const MAXRINGHALFSIZE := 25.0
const FX_DISTANCE := 500.0
const TRACE_DOWN := 4096.0
const S := CofSpriteBatch.FLOATS
const SHADER := preload("res://graphics/cof/shaders/cof_weather.gdshader")

enum Mode { RAIN, SNOW }

## Дождь или снег (m_iMode у rain_settings: 0 — дождь, 1 — снег).
@export var mode := Mode.SNOW:
	set(v):
		mode = v
		if is_inside_tree():
			_build()
## Сколько капель/снежинок появляется в секунду (m_iDripsPerSecond). 0 — погода выключена.
@export var drips_per_second := 1300.0
## Полуразмер квадрата вокруг игрока, где они появляются, в юнитах GoldSrc (m_flDistance).
@export var distance := 1500.0
## Ветер в юнитах/с: x — по оси X, y — «вглубь» (ось Y GoldSrc = −Z Godot) (m_iWindX/Y).
@export var wind := Vector2(80, 80)
## Случайная добавка к ветру ± (m_iRandX/Y).
@export var wind_random := Vector2(80, 80)
## Брызги на земле (r_weather 2 в настройках CoF).
@export var ground_splashes := true
## Круги на воде (cl_ripples 1).
@export var water_rings := true
## Узел, вокруг которого идёт погода (игрок). Пусто — текущая камера.
@export var follow: Node3D

# капля / круг / брызги занимают по S чисел в массиве пачки (как в CofSpriteBatch.add);
# рядом — когда исчезнет и где упадёт
var _buf := PackedFloat32Array()
var _death := PackedFloat32Array()
var _land := PackedVector3Array()
var _water := PackedByteArray()
var _n := 0
var _rbuf := PackedFloat32Array()
var _rdeath := PackedFloat32Array()
var _nr := 0
var _sbuf := PackedFloat32Array()
var _sdeath := PackedFloat32Array()
var _ns := 0
var _next_spawn := -1.0
var _time := 0.0
var _batch: CofSpriteBatch
var _ring_batch: CofSpriteBatch
var _splash_batch: CofSpriteBatch
var _mats: Array[ShaderMaterial] = []


func _ready() -> void:
	_build()


func _build() -> void:
	for b in [_batch, _ring_batch, _splash_batch]:
		if b:
			b.queue_free()
	_mats.clear()
	_buf = _white_buffer(MAXDRIPS)
	_death.resize(MAXDRIPS)
	_land.resize(MAXDRIPS)
	_water.resize(MAXDRIPS)
	_n = 0
	_rbuf = _white_buffer(MAXFX)
	_rdeath.resize(MAXFX)
	_nr = 0
	_sbuf = _white_buffer(MAXFX)
	_sdeath.resize(MAXFX)
	_ns = 0
	var flat := PlaneMesh.new()  # лежит на земле, сторона 1 м
	flat.size = Vector2.ONE
	if mode == Mode.RAIN:
		_batch = _make_batch("hi_rain", _drip_mesh(), 1, MAXDRIPS)
	else:
		var q := QuadMesh.new()
		q.size = Vector2.ONE
		_batch = _make_batch("snowflake", q, 0, MAXDRIPS)
	_ring_batch = _make_batch("waterring", flat, 2, MAXFX)
	_splash_batch = _make_batch("wsplash_x", flat, 3, MAXFX)


func _make_batch(sprite: String, shape: Mesh, kind: int, count: int) -> CofSpriteBatch:
	var b := CofSpriteBatch.new()
	add_child(b)
	b.setup(sprite, shape, true, false, count)
	var info := CofSpriteBatch.sprite_info(sprite)
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("kind", kind)
	m.set_shader_parameter("sprite_tex", load(CofSpriteBatch.TEX_DIR + str(info.file)))
	m.set_shader_parameter("sheet", Vector2i(int(info.cols), int(info.rows)))
	m.set_shader_parameter("frames", int(info.frames))
	m.set_shader_parameter("fall_speed", (DRIPSPEED if mode == Mode.RAIN else SNOWSPEED) * UNIT)
	m.set_shader_parameter("fade_dist", SNOWFADEDIST * UNIT)
	m.set_shader_parameter("snow_size", SNOW_HALFSIZE * 2.0 * UNIT)
	m.set_shader_parameter("drip_half_width", DRIP_HALFWIDTH * UNIT)
	m.set_shader_parameter("drip_half_height", DRIP_HALFHEIGHT * UNIT)
	m.set_shader_parameter("splash_size", 5.0 * 2.0 * UNIT)
	m.set_shader_parameter("ring_growth", MAXRINGHALFSIZE * UNIT)
	b.material_override = m
	_mats.append(m)
	return b


## Массив для пачки: базис единичный, цвет белый — дальше пишутся только начало, яркость и время.
func _white_buffer(count: int) -> PackedFloat32Array:
	var b := PackedFloat32Array()
	b.resize(count * S)
	for k in range(0, b.size(), S):
		b[k] = 1.0
		b[k + 5] = 1.0
		b[k + 10] = 1.0
		b[k + 12] = 1.0
		b[k + 13] = 1.0
		b[k + 14] = 1.0
	return b


## Треугольник капли: верх слева (uv 0,0), низ по центру (0.5,1), верх справа (1,0).
func _drip_mesh() -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-1, 1, 0), Vector3(0, -1, 0), Vector3(1, 1, 0)])
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(0.5, 1), Vector2(1, 0)])
	a[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


func _center() -> Vector3:
	if follow:
		return follow.global_position
	var cam := get_viewport().get_camera_3d()
	return cam.global_position if cam else global_position


func _process(delta: float) -> void:
	if delta <= 0.0 or _batch == null:
		return
	_time += delta
	var player := _center()
	var speed := (DRIPSPEED if mode == Mode.RAIN else SNOWSPEED) * UNIT
	var top := global_position.y
	var fx_dist2 := (FX_DISTANCE * UNIT) * (FX_DISTANCE * UNIT)

	# упавшие убираются (на их место — последняя), рядом с игроком — круг или брызги
	var i := 0
	while i < _n:
		if _death[i] > _time:
			i += 1
			continue
		var p := _land[i]
		var water := _water[i] == 1
		if p.distance_squared_to(player) <= fx_dist2:
			if water and water_rings and _nr < MAXFX:
				_rdeath[_nr] = _time + _put(_rbuf, _nr, p, randf_range(0.6, 0.9))
				_nr += 1
			elif not water and ground_splashes and _ns < MAXFX:
				_sdeath[_ns] = _time + _put(_sbuf, _ns, p, 0.4)
				_ns += 1
		_n -= 1
		_move(_buf, _n, i)
		_death[i] = _death[_n]
		_land[i] = _land[_n]
		_water[i] = _water[_n]
	_nr = _expire(_rbuf, _rdeath, _nr)
	_ns = _expire(_sbuf, _sdeath, _ns)

	# новые капли: столько, сколько положено за прошедшее время
	if drips_per_second <= 0.0:
		_next_spawn = _time
	else:
		if _next_spawn < 0.0:
			_next_spawn = _time
		var between := 1.0 / drips_per_second
		var max_delta := speed * delta
		var fall_time := (top / UNIT + TRACE_DOWN) / (speed / UNIT)
		var space := get_world_3d().direct_space_state
		var guard := 0
		while _next_spawn < _time and guard < 2000:
			_next_spawn += between
			guard += 1
			if _n < MAXDRIPS:
				_spawn(space, player, top, speed, max_delta, fall_time)
		if _next_spawn < _time:
			_next_spawn = _time  # не догонять, если игра подвисла

	for m in _mats:
		m.set_shader_parameter("now", _time)
		m.set_shader_parameter("top", top)
	_batch.commit_buffer(_buf, _n)
	_ring_batch.commit_buffer(_rbuf, _nr)
	_splash_batch.commit_buffer(_sbuf, _ns)


func _spawn(space: PhysicsDirectSpaceState3D, player: Vector3, top: float, speed: float,
		max_delta: float, fall_time: float) -> void:
	var dist := distance * UNIT
	var start := Vector3(randf_range(player.x - dist, player.x + dist), top,
		randf_range(player.z - dist, player.z + dist))
	# ось Y GoldSrc смотрит в −Z Godot
	var vx := (wind.x + randf_range(-wind_random.x, wind_random.x)) * UNIT
	var vz := -(wind.y + randf_range(-wind_random.y, wind_random.y)) * UNIT
	var end := start + Vector3(fall_time * vx, -TRACE_DOWN * UNIT, fall_time * vz)
	var q := PhysicsRayQueryParameters3D.create(start, end)
	q.collide_with_areas = true
	q.hit_from_inside = true
	var hit := space.intersect_ray(q)
	var min_y := end.y
	var water := false
	if hit:
		water = _is_water(hit.collider)
		if hit.position.is_equal_approx(start) and not water:
			return  # капля внутри стены — пропуск, как в игре
		min_y = hit.position.y
	if min_y > start.y:
		return
	start.y -= randf_range(0.0, max_delta)
	var fall := maxf(start.y - min_y, 0.0) / speed
	var w := _n * S
	_buf[w + 3] = start.x
	_buf[w + 7] = start.y
	_buf[w + 11] = start.z
	_buf[w + 15] = randf_range(0.12, 0.2)
	_buf[w + 16] = _time
	_buf[w + 17] = vx
	_buf[w + 18] = vz
	_death[_n] = _time + fall
	_land[_n] = Vector3(start.x + vx * fall, min_y + 0.01, start.z + vz * fall)
	_water[_n] = 1 if water else 0
	_n += 1


## Круг или брызги в месте p с яркостью alpha; живёт 0.7–1 с. Возвращает срок жизни.
func _put(b: PackedFloat32Array, idx: int, p: Vector3, alpha: float) -> float:
	var life := randf_range(0.7, 1.0)
	var w := idx * S
	b[w + 3] = p.x
	b[w + 7] = p.y
	b[w + 11] = p.z
	b[w + 15] = alpha
	b[w + 16] = _time
	b[w + 17] = life
	return life


## Переложить спрайт from на место to.
func _move(b: PackedFloat32Array, from: int, to: int) -> void:
	if from == to:
		return
	var f := from * S
	var t := to * S
	for k in S:
		b[t + k] = b[f + k]


func _expire(b: PackedFloat32Array, death: PackedFloat32Array, count: int) -> int:
	var i := 0
	while i < count:
		if death[i] > _time:
			i += 1
			continue
		count -= 1
		_move(b, count, i)
		death[i] = death[count]
	return count


func _is_water(o: Object) -> bool:
	var n := o as Node
	while n:
		if n.is_in_group("cof_water"):
			return true
		n = n.get_parent()
	return false
