class_name CofBlood
extends Node3D
## Кровь по событию — env_blood (effects.cpp, CBlood; на картах CoF их 17: брызги в катсценах,
## самоубийство в концовках). Вызвать splash() (в игре — use). Как в игре:
## - брызги (обычный режим) — эффект частиц aurora/blood_shot.aur на 0.25 с (UTIL_BloodDrips в CoF);
## - струя (stream, spawnflags 2) — R_BloodStream движка: 100 капель цвета палитры и брызги,
##   скорость = amount (у красной крови цвет 70, у жёлтой 195);
## - направление — куда смотрит узел (−Z), или случайное (random, флаг 1);
## - на игроке (on_player, флаг 4) — у глаз камеры со случайным сдвигом ±10 юнитов;
## - след на стене (decal, флаг 8) — луч на amount × 2 юнитов, декаль крови (CofDecals).

const UNIT := 0.0254

@export var amount := 100.0
@export var yellow := false
@export var stream := false
@export var random_direction := false
@export var on_player := false
@export var decal := false


func splash() -> void:
	var pos := global_position
	if on_player:
		var cam := get_viewport().get_camera_3d()
		if cam:
			pos = cam.global_position + Vector3(randf_range(-10, 10), randf_range(-10, 10), randf_range(-10, 10)) * UNIT
	var dir := -global_basis.z
	if random_direction:
		# UTIL_RandomBloodVector: x, y −1…1, z 0…1 (в осях GoldSrc)
		dir = CofFx.to_godot(Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(0, 1))).normalized()
	if stream:
		CofEngineFx.of(self).blood_stream(pos, dir, not yellow, amount)
	else:
		var p := CofParticles.new()
		p.effect = "blood_shot"
		get_tree().current_scene.add_child(p)
		p.global_position = pos
		get_tree().create_timer(0.25).timeout.connect(func() -> void:
			if is_instance_valid(p):
				p.emitting = false
				get_tree().create_timer(10.0).timeout.connect(p.queue_free))
	if decal:
		# UTIL_BloodDecalTrace: след крови там, куда упёрся луч
		var decals := CofDecals.find(self)
		if decals:
			var to := pos + dir.normalized() * amount * 2.0 * UNIT
			decals.paste_ray(pos, to, "yellowblood" if yellow else "redblood")
