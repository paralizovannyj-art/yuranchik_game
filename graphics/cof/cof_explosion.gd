class_name CofExplosion
extends Node3D
## Взрыв — env_explosion (explode.cpp, CEnvExplosion; на картах CoF их 4). Вызвать explode()
## (в игре — use). Как в Cry of Fear:
## - точка поднимается от пола: луч от +8 до −32 юнитов, если упёрся — сдвиг по нормали
##   на (magnitude − 24) × 0.6 юнитов;
## - огненный шар (если не no_fireball): частицы aurora/explosion.aur и blacksmoke.aur на 0.1 с
##   и свет (радиус 250 юнитов, цвет 0.7 0.6 0.5, живёт 1.5 с, гаснет на 300 юнитов/с);
##   без шара — только звук (как TE_EXPLOSION без спрайта);
## - звук weapons/explode3/4/5.wav (случайный), громкость 1, затухание 0.3 (слышно далеко);
## - через 0.3 с — дым steam1 (если не no_smoke): полупрозрачный серый 20…35, размер
##   (magnitude − 50) × 0.6 / 10 (не меньше 1), 12 кадров/с, поднимается на 30 юнитов/с;
## - 0…3 снопа искр (если не no_sparks): летят от пола со скоростью 200–300, отскакивают,
##   каждые 0.1 с сыплют искрами (R_SparkEffect), гаснут через 0.5–1.5 с.
## Урон (RadiusDamage) — не графика, его здесь нет. След-подпалина (scorch) в CoF не используется:
## у всех взрывов на картах стоит флаг «без декали».
## Все 4 взрыва на картах CoF (c_sewer3) — magnitude 20, флаги 28: без шара, без дыма, без декали.

const UNIT := 0.0254
const SOUNDS := [
	preload("res://graphics/cof/sounds/explode3.wav"),
	preload("res://graphics/cof/sounds/explode4.wav"),
	preload("res://graphics/cof/sounds/explode5.wav"),
]

@export var magnitude := 100
@export var no_fireball := false
@export var no_smoke := false
@export var no_sparks := false
## Можно взрывать много раз (в игре — флаг repeatable; иначе энтити удаляется).
@export var repeatable := true

var _showers: Array[Dictionary] = []


func _sprite_scale() -> int:
	return int(maxf((magnitude - 50) * 0.6, 10.0))


func explode() -> void:
	var fx := CofEngineFx.of(self)
	var spot := global_position
	var space := get_world_3d().direct_space_state
	var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(spot + Vector3(0, 8, 0) * UNIT, spot + Vector3(0, -32, 0) * UNIT))
	var normal := Vector3.UP
	var pos := spot
	if not hit.is_empty():
		normal = hit.normal
		pos = hit.position + normal * (magnitude - 24) * 0.6 * UNIT
	if not no_fireball:
		for e in ["explosion", "blacksmoke"]:
			var p := CofParticles.new()
			p.effect = e
			get_tree().current_scene.add_child(p)
			p.global_position = pos
			get_tree().create_timer(0.1).timeout.connect(func() -> void:
				if is_instance_valid(p):
					p.emitting = false
					get_tree().create_timer(15.0).timeout.connect(p.queue_free))
		fx.dlight(pos, 250.0, Color(0.7, 0.6, 0.5), 1.5, 300.0)
	fx.sound(pos, SOUNDS[randi_range(0, 2)], 1.0, 0.3)
	if not no_smoke:
		get_tree().create_timer(0.3).timeout.connect(func() -> void:
			# R_Sprite_Smoke: TransAlpha, серый 20…35, на 20 юнитов выше, вверх 30 юнитов/с
			var g := randi_range(20, 35)
			var frames := int(CofSpriteBatch.sprite_info("steam1").get("frames", 16))
			fx.temp_sprite(pos + Vector3(0, 20, 0) * UNIT, Vector3(0, 30, 0) * UNIT, "steam1", 4, 255,
				_sprite_scale() / 10.0, frames / 12.0, CofEngineFx.Fade.NONE, 12.0, Color8(g, g, g)))
	if not no_sparks:
		for i in randi_range(0, 3):
			_spark_shower(pos, normal)


## spark_shower (CShower): летит, отскакивает, каждые 0.1 с искрит.
func _spark_shower(pos: Vector3, dir: Vector3) -> void:
	var g := Vector3(-dir.z, -dir.x, dir.y)  # в оси GoldSrc
	var v := g * randf_range(200, 300)
	v.x += randf_range(-100, 100)
	v.y += randf_range(-100, 100)
	v.z += 200.0 if v.z >= 0.0 else -200.0
	_showers.append({"pos": pos, "vel": CofFx.to_godot(v), "speed": randf_range(0.5, 1.5), "think": 0.1})


func _physics_process(delta: float) -> void:
	if _showers.is_empty():
		return
	var space := get_world_3d().direct_space_state
	var fx := CofEngineFx.of(self)
	for i in range(_showers.size() - 1, -1, -1):
		var s := _showers[i]
		# MOVETYPE_BOUNCE, gravity 0.5
		s.vel.y -= 800.0 * 0.5 * UNIT * delta
		var to: Vector3 = s.pos + s.vel * delta
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(s.pos, to))
		if hit.is_empty():
			s.pos = to
		else:
			# Touch: на полу ×0.1, иначе ×0.6; отскок от плоскости
			var n: Vector3 = hit.normal
			var on_ground := n.y > 0.7
			s.vel = (s.vel - 2.0 * s.vel.dot(n) * n) * (0.1 if on_ground else 0.6)
			s.pos = hit.position + n * 0.01
			var hv := Vector2(s.vel.x, s.vel.z) / UNIT
			if hv.length_squared() < 10.0:
				s.speed = 0.0
		s.think -= delta
		if s.think <= 0.0:
			s.think = 0.1
			fx.spark_effect(s.pos)
			s.speed -= 0.1
			if s.speed <= 0.0:
				_showers.remove_at(i)
