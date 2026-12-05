class_name CofShooter
extends Node3D
## Стреляет спрайтами или обломками — env_shooter (effects.cpp, CEnvShooter; на картах CoF их 2:
## пар в метро — sprites/xsmoke1.spr, сложение, цвет 163 163 163, яркость 75, 10 кадров/с,
## скорость 20, разброс 0.4, раз в 0.15 с, живёт 4–5 с). Включить — use() (в игре — use).
## Как в игре:
## - каждые delay секунд (0 — все сразу) вылетает один снаряд, всего count штук
##   (у пара 500000 — практически бесконечно); repeatable — после конца можно снова;
## - направление — куда смотрит узел (−Z) плюс случайное отклонение ±variance по трём осям;
## - спрайт (sprite) летит без гравитации (m_iPhysics 3, FLYMISSILE; 2 — сквозь стены;
##   5/6 — падает, 6 ещё и отскакивает), играет кадры и исчезает через life секунд;
## - обломок-модель (gib_scene, m_iPhysics 0/1): падает, крутится (100–200, 100–300 °/с),
##   живёт life × 0.95…1.05 с.

const UNIT := 0.0254

## Спрайт снаряда (имя из игры). Пусто — стреляет моделями gib_scene.
@export var sprite := "xsmoke1"
@export var gib_scene: PackedScene
@export_enum("0 обычный", "1 цвет", "2 текстура", "3 свечение", "4 альфа", "5 сложение") var rendermode := 5
@export_range(0, 255) var renderamt := 75
@export var rendercolor := Color8(163, 163, 163)
@export var sprite_scale := 1.0
@export var framerate := 10.0
## m_flVelocity — юнитов в секунду.
@export var velocity := 20.0
## m_flVariance
@export var variance := 0.4
## delay — секунд между снарядами (0 — все сразу).
@export var delay := 0.15
## m_iGibs
@export var count := 500000
## m_flGibLife — секунд (0 в игре = 25).
@export var life := 4.0
## m_iPhysics: 2 сквозь стены, 3 летит прямо, 4 летит и отскакивает, 5 падает, 6 падает и отскакивает.
@export_range(0, 6) var physics := 3
@export var repeatable := true
@export var start_on := false

var _left := 0
var _timer := -1.0
var _shots: Array[Dictionary] = []


func _ready() -> void:
	if life == 0.0:
		life = 25.0
	_left = count
	if start_on:
		use()


func use() -> void:
	_timer = 0.0


func _physics_process(delta: float) -> void:
	if _timer >= 0.0:
		_timer -= delta
		while _timer < 0.0 and _left > 0:
			var n := _left if delay == 0.0 else 1
			for i in n:
				_shoot()
			_left -= n
			if delay == 0.0:
				break
			_timer += delay
		if _left <= 0:
			_timer = -1.0
			if repeatable:
				_left = count
	_move(delta)


func _shoot() -> void:
	var b := global_basis
	var dir := -b.z
	dir += b.x * randf_range(-1, 1) * variance
	dir += -b.z * randf_range(-1, 1) * variance
	dir += b.y * randf_range(-1, 1) * variance
	dir = dir.normalized()
	var vel := dir * velocity * UNIT
	var node: Node3D
	if sprite.is_empty() and gib_scene:
		node = gib_scene.instantiate() as Node3D
	else:
		var s := CofSprite.new()
		s.sprite = sprite
		s.rendermode = rendermode
		s.renderamt = renderamt
		s.rendercolor = rendercolor
		s.sprite_scale = sprite_scale
		s.framerate = framerate
		node = s
	get_tree().current_scene.add_child(node)
	node.global_position = global_position
	var gib := sprite.is_empty()
	var l := life * randf_range(0.95, 1.05) if gib else life
	_shots.append({"node": node, "vel": vel, "left": l, "gib": gib,
		"spin": Vector3(randf_range(100, 200), randf_range(100, 300), 0.0)})


func _move(delta: float) -> void:
	if _shots.is_empty():
		return
	var space := get_world_3d().direct_space_state
	for i in range(_shots.size() - 1, -1, -1):
		var s := _shots[i]
		var n: Node3D = s.node
		s.left -= delta
		if s.left <= 0.0 or not is_instance_valid(n):
			if is_instance_valid(n):
				n.queue_free()
			_shots.remove_at(i)
			continue
		var falls: bool = s.gib or physics >= 5
		if falls:
			s.vel.y -= 800.0 * UNIT * delta
		if s.gib:
			n.rotation_degrees += s.spin * delta
		var to: Vector3 = n.global_position + s.vel * delta
		if physics == 2 and not s.gib:
			n.global_position = to
			continue
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(n.global_position, to))
		if hit.is_empty():
			n.global_position = to
		elif physics in [4, 6] or s.gib:
			var nr: Vector3 = hit.normal
			s.vel = (s.vel - 2.0 * s.vel.dot(nr) * nr) * 0.5
			n.global_position = hit.position + nr * 0.01
		else:
			# FLYMISSILE / TOSS: упёрся — остановился
			s.vel = Vector3.ZERO
			n.global_position = hit.position
