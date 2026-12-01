class_name CofEngineFx
extends Node3D
## Временные эффекты движка Cry of Fear (CL_TENT.C, R_PART.C), которыми пользуются искры, кровь,
## взрывы, пузыри и дым. Один такой узел на сцену создаётся сам: CofEngineFx.of(любой_узел).
## Что умеет (всё как в коде игры):
## - spark_effect — R_SparkEffect: 8 штрихов-искр (жёлто-оранжевые 255 167 17, падают с
##   гравитацией 800, по бокам тормозят, живут 0.1–0.5 с) + вспышка рикошета richo1
##   (свечение 200, размер 0.5–1, гаснет за 1/8 с, повёрнута на 45° × 0…7);
## - blood_stream — R_BloodStream: струя из 100 точек и брызги, цвета палитры игры,
##   падают с гравитацией, живут 2–3 с;
## - temp_sprite — R_TempSprite / R_DefaultSprite: спрайт, который летит, играет кадры и гаснет;
## - dlight — временный свет (радиус уменьшается на decay юнитов в секунду, как в Paranoia);
## - sound — звук в точке (attn — затухание GoldSrc: 0.8 обычное, 0.3 далеко слышно, 2 — тихо).
## Координаты — метры Godot, скорости в юнитах GoldSrc/с переводить через CofFx.to_godot.

const UNIT := 0.0254
const GRAVITY := 800.0  # sv_gravity
const TRACER_SHADER := preload("res://graphics/cof/shaders/cof_tracer.gdshader")
const PARTICLE_SHADER := preload("res://graphics/cof/shaders/cof_particle.gdshader")
const DOT_TEX := preload("res://graphics/cof/textures/dot.png")
const SPARK_COLOR := Color8(255, 167, 17)  # gTracerColors[5]
const TRACER_LENGTH := 0.5  # p->ramp у искр

## Как гаснет временный спрайт.
enum Fade { NONE, FADEOUT, FADE_25 }

var _tracers: Array[Dictionary] = []  # org, vel, die
var _particles: Array[Dictionary] = []  # org, vel, die, color, grav
var _sprites: Array[Dictionary] = []
var _lights: Array[Dictionary] = []
var _mesh: ImmediateMesh
var _mi: MeshInstance3D
var _tracer_mat: ShaderMaterial
var _particle_mat: ShaderMaterial


static func of(from: Node) -> CofEngineFx:
	var list := from.get_tree().get_nodes_in_group("cof_engine_fx")
	if not list.is_empty():
		return list[0]
	var fx := CofEngineFx.new()
	var root := from.get_tree().current_scene if from.get_tree().current_scene else from.get_tree().root
	root.add_child(fx)
	return fx


func _ready() -> void:
	add_to_group("cof_engine_fx")
	top_level = true
	_mesh = ImmediateMesh.new()
	_mi = MeshInstance3D.new()
	_mi.mesh = _mesh
	_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mi.extra_cull_margin = 16384.0
	add_child(_mi)
	_tracer_mat = ShaderMaterial.new()
	_tracer_mat.shader = TRACER_SHADER
	_tracer_mat.set_shader_parameter("dot_tex", DOT_TEX)
	_particle_mat = ShaderMaterial.new()
	_particle_mat.shader = PARTICLE_SHADER


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


## R_SparkEffect(pos, count, velocityMin, velocityMax)
func spark_effect(pos: Vector3, count := 8, vmin := -200.0, vmax := 200.0) -> void:
	var t := _now()
	for i in count:
		var v := Vector3(randf_range(vmin, vmax), randf_range(vmin, vmax), randf_range(vmin, vmax))
		_tracers.append({"org": pos, "vel": CofFx.to_godot(v), "die": t + randf_range(0.1, 0.5)})
	# R_RicochetSprite: richo1, свечение без рассеивания, 200, гаснет со скоростью 8
	var s := temp_sprite(pos, Vector3.ZERO, "richo1", 3, 200, randf_range(0.5, 1.0), 0.0, Fade.FADEOUT, 0.0)
	s.node.renderfx = 14
	s.fade_speed = 8.0
	s.node.rotation_degrees.z = 45.0 * randi_range(0, 7)


## R_BloodStream(org, dir, pcolor, speed): red — красная кровь (цвет 70), иначе жёлтая (195).
func blood_stream(pos: Vector3, dir: Vector3, red: bool, speed: float) -> void:
	var t := _now()
	var pal: Array = CofFx.PAL_RED if red else CofFx.PAL_YELLOW
	# направление в осях GoldSrc (z — вверх)
	var d := Vector3(-dir.z, -dir.x, dir.y).normalized()
	var arc := 0.05
	var sp := speed
	for i in 100:
		var dc := d
		dc.z -= arc
		arc -= 0.005
		_particles.append({"org": pos, "vel": CofFx.to_godot(dc * sp), "die": t + 2.0,
			"color": pal[randi_range(0, 9)], "grav": 8.0})
		sp -= 0.00001
	arc = 0.075
	for i in int(speed / 5.0):
		var dc := d
		dc.z -= arc
		arc -= 0.005
		var num := randf()
		sp = speed * num
		num *= 1.7
		dc *= num
		_particles.append({"org": pos, "vel": CofFx.to_godot(dc * sp), "die": t + 3.0,
			"color": pal[randi_range(0, 9)], "grav": 4.0})
		for j in 2:
			var o := pos + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * UNIT
			var dc2 := d
			dc2.z -= arc
			dc2 *= num
			_particles.append({"org": o, "vel": CofFx.to_godot(dc2 * sp), "die": t + 3.0,
				"color": pal[randi_range(0, 9)], "grav": 4.0})


## Временный спрайт. vel — м/с Godot. life 0 — пока не кончатся кадры (кадры / framerate + 1 с,
## как R_TempSprite; у R_DefaultSprite ровно кадры / framerate — передайте life сами).
func temp_sprite(pos: Vector3, vel: Vector3, sprite: String, rendermode: int, renderamt: int,
		scale: float, life: float, fade: Fade, framerate := 10.0, color := Color.WHITE) -> Dictionary:
	var s := CofSprite.new()
	s.sprite = sprite
	s.rendermode = rendermode
	s.renderamt = clampi(renderamt, 0, 255)
	s.rendercolor = color
	s.sprite_scale = scale if scale > 0.0 else 1.0
	s.framerate = framerate
	add_child(s)
	s.global_position = pos
	var frames := int(CofSpriteBatch.sprite_info(sprite).get("frames", 1))
	if life <= 0.0:
		life = frames * 0.1 + 1.0
	var e := {"node": s, "vel": vel, "die": _now() + life, "fade": fade, "fade_speed": 0.5,
		"base": float(s.renderamt), "amt": float(s.renderamt)}
	_sprites.append(e)
	return e


## Временный свет: радиус и цвет как у света Paranoia (цвет 1 = обычная белая), life секунд,
## decay — на сколько юнитов в секунду уменьшается радиус.
func dlight(pos: Vector3, radius: float, color: Color, life: float, decay: float) -> void:
	var l := OmniLight3D.new()
	add_child(l)
	l.global_position = pos
	l.omni_attenuation = 0.0
	l.shadow_enabled = false
	var e := maxf(maxf(color.r, color.g), maxf(color.b, 0.0001))
	l.light_color = Color(color.r / e, color.g / e, color.b / e)
	l.light_energy = e
	l.omni_range = radius * UNIT
	_lights.append({"node": l, "radius": radius, "decay": decay, "die": _now() + life})


## Звук в точке. attn — затухание GoldSrc (звук пропадает на 1000 / attn юнитов).
func sound(pos: Vector3, stream: AudioStream, volume := 1.0, attn := 0.8, pitch := 1.0) -> void:
	var p := AudioStreamPlayer3D.new()
	p.stream = stream
	p.volume_db = linear_to_db(maxf(volume, 0.0001))
	p.pitch_scale = pitch
	p.max_distance = 1000.0 / maxf(attn, 0.01) * UNIT
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_LOGARITHMIC
	p.unit_size = 2.0
	add_child(p)
	p.global_position = pos
	p.finished.connect(p.queue_free)
	p.play()


func _process(delta: float) -> void:
	var t := _now()
	_update_sprites(t, delta)
	_update_lights(t, delta)
	_mesh.clear_surfaces()
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	_draw_tracers(t, delta, cam)
	_draw_particles(t, delta, cam)


func _update_sprites(t: float, delta: float) -> void:
	for i in range(_sprites.size() - 1, -1, -1):
		var e := _sprites[i]
		var s: CofSprite = e.node
		if not is_instance_valid(s):
			_sprites.remove_at(i)
			continue
		s.global_position += e.vel * delta
		var life: float = e.die - t
		var alive := true
		if e.fade == Fade.FADE_25:
			# FTENT_FADE (движок CoF): прозрачность −25 каждый кадр
			e.amt = maxf(e.amt - 25.0, 0.0)
			s.renderamt = int(e.amt)
			alive = e.amt > 0.0 and life > 0.0
		elif life < 0.0:
			if e.fade == Fade.FADEOUT:
				var a: float = e.base * (1.0 + life * e.fade_speed)
				s.renderamt = int(maxf(a, 0.0))
				alive = a > 0.0
			else:
				alive = false
		if not alive:
			s.queue_free()
			_sprites.remove_at(i)


func _update_lights(t: float, delta: float) -> void:
	for i in range(_lights.size() - 1, -1, -1):
		var e := _lights[i]
		e.radius -= e.decay * delta
		var l: OmniLight3D = e.node
		if t > e.die or e.radius <= 0.0:
			l.queue_free()
			_lights.remove_at(i)
			continue
		l.omni_range = e.radius * UNIT


## R_TracerDraw
func _draw_tracers(t: float, delta: float, cam: Camera3D) -> void:
	for i in range(_tracers.size() - 1, -1, -1):
		if _tracers[i].die < t:
			_tracers.remove_at(i)
	if _tracers.is_empty():
		return
	var up := cam.global_basis.y
	var right := cam.global_basis.x
	var atten := maxf(1.0 - delta * 0.9, 0.0)
	_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _tracer_mat)
	for p in _tracers:
		var scale: float = TRACER_LENGTH * 0.1 if p.die - 0.1 > t else (p.die - t) * TRACER_LENGTH
		var start: Vector3 = p.org
		var end: Vector3 = p.org + p.vel * scale
		# направление на экране → поперечная полоска шириной 0.1 юнита в каждую сторону
		var s0 := cam.unproject_position(start)
		var s1 := cam.unproject_position(end)
		var dir := (s1 - s0).normalized()
		var normal := (up * dir.x + right * dir.y) * 0.1 * UNIT
		var a := clampf((p.die - t) * 2.0, 0.0, 1.0)
		var c0 := Color(0, 0, 0, a)
		var c1 := Color(SPARK_COLOR.r, SPARK_COLOR.g, SPARK_COLOR.b, a)
		_quad(start + normal, end + normal, end - normal, start - normal, c0, c1, c1, c0,
			Vector2(0, 0), Vector2(0, 1), Vector2(1, 1), Vector2(1, 0))
		p.org += p.vel * delta
		p.vel.y -= GRAVITY * UNIT * delta
		p.vel.x *= atten
		p.vel.z *= atten
	_mesh.surface_end()


## R_DrawParticles
func _draw_particles(t: float, delta: float, cam: Camera3D) -> void:
	for i in range(_particles.size() - 1, -1, -1):
		if _particles[i].die < t:
			_particles.remove_at(i)
	if _particles.is_empty():
		return
	var up := cam.global_basis.y * 1.5 * UNIT
	var right := cam.global_basis.x * 1.5 * UNIT
	var fwd := -cam.global_basis.z
	var grav := delta * GRAVITY * 0.05
	_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _particle_mat)
	for p in _particles:
		var d: float = fwd.dot(p.org - cam.global_position) / UNIT
		var scale := 1.0 if d < 20.0 else 1.0 + d * 0.004
		var c: Color = p.color
		_mesh.surface_set_color(c)
		_mesh.surface_set_uv(Vector2(0, 0))
		_mesh.surface_add_vertex(p.org)
		_mesh.surface_set_color(c)
		_mesh.surface_set_uv(Vector2(1, 0))
		_mesh.surface_add_vertex(p.org + up * scale)
		_mesh.surface_set_color(c)
		_mesh.surface_set_uv(Vector2(0, 1))
		_mesh.surface_add_vertex(p.org + right * scale)
		p.org += p.vel * delta
		p.vel.y -= grav * float(p.grav) * UNIT
	_mesh.surface_end()


func _quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, ca: Color, cb: Color, cc: Color, cd: Color,
		ua: Vector2, ub: Vector2, uc: Vector2, ud: Vector2) -> void:
	for v in [[a, ca, ua], [b, cb, ub], [c, cc, uc], [a, ca, ua], [c, cc, uc], [d, cd, ud]]:
		_mesh.surface_set_color(v[1])
		_mesh.surface_set_uv(v[2])
		_mesh.surface_add_vertex(v[0])
