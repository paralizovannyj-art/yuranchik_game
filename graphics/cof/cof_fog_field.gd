class_name CofFogField
extends Node3D
## Дымка над землёй из Cry of Fear — func_fogfield (bmodels.cpp, CFuncFogField; на картах CoF их 12).
## Узел стоит в центре площади дымки, size — её ширина и длина в метрах (по X и Z).
## Как в игре:
## - каждые 0.1 с делается (большая сторона / 170 юнитов) попыток поставить облачко
##   в случайную точку площади на высоте узла;
## - облачко ставится, только если игрок ближе sv_fogradius = 384 юнита (9.75 м);
## - облачко — один из спрайтов mist1…mist5, сложение цвета, белый, scale 1;
## - летит со скоростью x, y 3…7 и вверх 2…5 юнитов/с (MOVETYPE_NOCLIP — сквозь стены);
## - SUB_FadeInAndOut: яркость с 2 растёт на 3 каждые 0.1 с до 32, держится 0, 1 или 2 с,
##   потом падает на 3 каждые 0.1 с; на 7 и ниже — гаснет и через 0.2 с исчезает.
## Включение — enabled (в игре — флаг 2 «Start on» и use).

const UNIT := 0.0254
const FOG_RADIUS := 384.0
const MAX_AMOUNT := 32
const FADE_AMOUNT := 3

@export var size := Vector2(10.0, 10.0)
@export var enabled := true

var _timer := 0.0
var _puffs: Array[Dictionary] = []


func _physics_process(delta: float) -> void:
	_timer += delta
	while _timer >= 0.1:
		_timer -= 0.1
		if enabled:
			_spawn_think()
		_fade_think()
	for p in _puffs:
		var s: CofSprite = p.node
		s.global_position += p.vel * delta


func _spawn_think() -> void:
	var big := maxf(size.x, size.y) / UNIT
	var times := int(big / 170.0)
	for i in times:
		_create()


func _create() -> void:
	var hx := int(size.x / UNIT / 2.0)
	var hz := int(size.y / UNIT / 2.0)
	var pos := global_position + global_basis * Vector3(randi_range(-hx, hx) * UNIT, 0.0, randi_range(-hz, hz) * UNIT)
	if not _near_player(pos):
		return
	var s := CofSprite.new()
	s.sprite = "mist%d" % randi_range(1, 5)
	s.rendermode = 5
	s.renderamt = 2
	s.rendercolor = Color8(255, 255, 255)
	s.sprite_scale = 1.0
	s.framerate = 0.0
	add_child(s)
	s.top_level = true
	s.global_position = pos
	# в GoldSrc z — вверх, в Godot — y
	var vel := Vector3(randf_range(3, 7), randf_range(2, 5), randf_range(3, 7)) * UNIT
	_puffs.append({"node": s, "vel": vel, "out": false, "wait": 0.0, "remove": -1.0})


## Игрок (камера) ближе sv_fogradius (UTIL_FindEntityInSphere ищет player).
func _near_player(pos: Vector3) -> bool:
	var cam := get_viewport().get_camera_3d()
	return cam != null and cam.global_position.distance_to(pos) <= FOG_RADIUS * UNIT


## Раз в 0.1 с — SUB_FadeInAndOut у каждого облачка.
func _fade_think() -> void:
	for i in range(_puffs.size() - 1, -1, -1):
		var p := _puffs[i]
		var s: CofSprite = p.node
		if p.remove >= 0.0:
			p.remove -= 0.1
			if p.remove <= 0.0:
				s.queue_free()
				_puffs.remove_at(i)
			continue
		if p.wait > 0.0:
			p.wait -= 0.1
			continue
		if s.renderamt < MAX_AMOUNT and not p.out:
			s.renderamt += FADE_AMOUNT
		if s.renderamt >= MAX_AMOUNT and not p.out:
			p.out = true
			p.wait = float(randi_range(0, 2))
			continue
		if s.renderamt > 0 and p.out:
			s.renderamt -= FADE_AMOUNT
		if s.renderamt <= 7 and p.out:
			s.renderamt = 0
			p.remove = 0.2
