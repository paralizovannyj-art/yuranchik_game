class_name CofReducedLight
extends CofFlashlight
## Свет телефона в кармане из Cry of Fear (view.cpp, SetupFlashlight, флаг 2 «reducedlight»;
## включается в player.cpp, когда телефон с фонариком убран из рук).
## Тот же рисунок пятна gfx/flashlight.tga и дальность 700 юнитов, но светит не из глаз,
## а из середины тела игрока (origin в GoldSrc — центр «коробки» игрока):
## - поворот по сторонам — как у взгляда, наклон вниз всегда 50° (cof_reducedlightxangle),
##   крен 90° (cof_reducedlightzangle) — поворачивает рисунок пятна;
## - конус 50°, у стены ближе 150 юнитов расширяется до 110° (cof_reducedlightradius 60).
## Цвет reducedlightcolour (0.23, 0.23, 0.26) в CoF на прожекторы не действует
## (gl_dlight.h: «color ignored for spotlights, they have a texture»), поэтому яркость та же, что у фонарика.
## Узел сам ставится в центр тела: ищет над собой CharacterBody3D и его CollisionShape3D.

const PITCH_DOWN := 50.0
const ROLL := 90.0

var _body: CollisionObject3D
var _shape: Node3D
var _cam: Camera3D


func _ready() -> void:
	widen = 60.0
	super._ready()
	top_level = true
	var p := get_parent()
	while p and not p is CollisionObject3D:
		if p is Camera3D and _cam == null:
			_cam = p
		p = p.get_parent()
	_body = p as CollisionObject3D
	if _body:
		for c in _body.get_children():
			if c is CollisionShape3D:
				_shape = c
				break


func _aim() -> void:
	var center: Vector3
	if _shape:
		center = _shape.global_position
	elif _body:
		center = _body.global_position
	else:
		center = get_parent().global_position if get_parent() is Node3D else global_position
	var yaw := 0.0
	if _cam:
		yaw = _cam.global_rotation.y
	elif _body:
		yaw = _body.global_rotation.y
	# порядок как у углов GoldSrc: поворот по сторонам, потом наклон, потом крен
	global_transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-PITCH_DOWN), yaw, deg_to_rad(ROLL))), center)
