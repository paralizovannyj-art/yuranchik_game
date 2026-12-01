class_name CofFlashlight
extends SpotLight3D
## Фонарик Cry of Fear (view.cpp, V_CalcFlashlight):
## - рисунок пятна — gfx/flashlight.tga из игры (свет без своего цвета, цвет даёт картинка);
## - дальность 700 юнитов GoldSrc = 17.8 м;
## - конус 50°, а когда упираешься в стену ближе 150 юнитов (3.8 м),
##   плавно расширяется до 80° — пятно у стены становится шире.
## Тени включены специально: в Godot 4.7 без них рисунок пятна не виден.
## Вешать на камеру игрока (или на руку), смотрит вдоль -Z. Включается/выключается через visible.

const UNIT := 0.0254  # 1 юнит GoldSrc = 1 дюйм
const BASE_CONE := 50.0
## На сколько градусов конус расширяется у стены (у фонарика в руке 30, у света из кармана — cof_reducedlightradius 60).
@export var widen := 30.0
const TRACE_UNITS := 150.0

var _add := 0.0
var _exclude: Array[RID] = []


func _ready() -> void:
	# луч к стене не должен упираться в самого игрока (в игре — trace мимо игрока)
	var p := get_parent()
	while p:
		if p is CollisionObject3D:
			_exclude.append((p as CollisionObject3D).get_rid())
		p = p.get_parent()
	if CofLight.is_compatibility():
		# OpenGL («Слабый ПК»): рисунок пятна не поддерживается, а тени там пересвечены.
		# Свет без рисунка, цвета и яркости как в среднем у картинки, край мягкий.
		var avg := CofLight.projector_average(light_projector)
		light_projector = null
		shadow_enabled = false
		light_color = avg
		light_energy = 1.0
		spot_angle_attenuation = 2.0


func _physics_process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	var ideal := 0.0
	var space := get_world_3d().direct_space_state
	_aim()
	var from := global_position
	var to := from - global_basis.z * TRACE_UNITS * UNIT
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 0xFFFFFFFF, _exclude))
	if hit:
		var fraction := from.distance_to(hit.position) / (TRACE_UNITS * UNIT)
		ideal = (1.0 - fraction) * widen
	# скорость = разница * 10, как в игре
	var speed := absf(_add - ideal) * 10.0
	_add = move_toward(_add, ideal, delta * speed)
	spot_angle = (BASE_CONE + _add) * 0.5


## Куда смотрит свет; у фонарика в руке — туда же, куда камера (узел висит на ней).
func _aim() -> void:
	pass
