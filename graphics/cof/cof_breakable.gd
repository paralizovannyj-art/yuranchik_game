class_name CofBreakable
extends Node3D
## Разбиваемый предмет — func_breakable (func_break.cpp, CBreakable::Die) и его обломки
## (CL_TENT.C, R_BreakModel; полёт и удары — HUD_TempEntUpdate в entity.cpp). Как в Cry of Fear:
## - всё, что лежит внутри этого узла (сам предмет: меш, столкновения), при break_now() пропадает;
## - звук разрушения по материалу (стекло bustglass, дерево bustcrate, металл и компьютер bustmetal,
##   плоть bustflesh, бетон и камень bustconcrete), высота 95…124 (97…103 → ровно 100),
##   громкость 0.85…1;
## - обломки (модель gib_model, по умолчанию — по материалу: в CoF есть только стеклянные
##   glassgibs и деревянные woodgibs; у металла, бетона, плоти без своей модели обломков нет):
##   - штук = (sx·sy + sy·sz + sz·sx) / (3·12·12) по размеру предмета в юнитах, не больше 100;
##   - каждый — случайная часть модели в случайной точке объёма предмета;
##   - скорость: направление удара × 200 (только при directed), плюс случайно ±10 в стороны и 0…10 вверх;
##   - падают с половинной силой тяжести (400 юнитов/с²), 200 из 256 крутятся (−256…255 °/с по осям);
##   - отскакивают от стен с половинной скоростью; на полу (нормаль вверх > 0.9, медленно) ложатся
##     и замирают (наклон и крен — в 0);
##   - звук удара по материалу (glass/wood/metal/concrete/flesh 1–3): 1 удар из 6, громкость
##     0.8 × мин(1, скорость вниз / 450), высота 100 (иногда 90…124);
##   - живут 2.5 + 0…1 с, потом за 2 с тают;
##   - стеклянные полупрозрачные (128 из 255), все освещаются лампами, как модели CoF;
## - explode_magnitude > 0 — ещё и взрыв в центре (CofExplosion).
## Урон и «здоровье» предмета — не графика: ломать вызовом break_now() (или use()).

const UNIT := 0.0254
const GIB_DIR := "res://graphics/cof/models/gibs/"
const SND := "res://graphics/cof/sounds/"
const SHADER := preload("res://graphics/cof/shaders/cof_studio_double.gdshader")
const SHADER_MIX := preload("res://graphics/cof/shaders/cof_studio_mix_double.gdshader")

enum Kind { GLASS, WOOD, METAL, FLESH, CINDER, CEILING, COMPUTER, UNBREAKABLE_GLASS, ROCKS }
## BREAK_* / BOUNCE_* (const.h)
const BREAK_GLASS := 1
const BREAK_METAL := 2
const BREAK_FLESH := 4
const BREAK_WOOD := 8
const BREAK_CONCRETE := 0x40

## Модели обломков из CoF: картинка и число частей (body). Части лежат в <имя>_<номер>.obj;
## пустая часть (у glassgibs последняя, 8-я) файла не имеет — такой обломок в игре невидим.
const GIBS := {
	"glassgibs": ["glassgibs_chome_glass.png", 8],
	"woodgibs": ["woodgibs_image9.png", 3],
	"generic_gore": ["generic_gore_gore.png", 4],
	"door1": ["door1_tex1.png", 4],
	"door2": ["door2_tex1.png", 4],
	"door3": ["door3_tex1.png", 4],
	"c3_door2": ["c3_door2_tex1.png", 4],
	"sewer_bar_gib": ["sewer_bar_gib_metal_bar_tex.png", 1],
}

@export var material: Kind = Kind.GLASS
## Модель обломков (ключ gibmodel на картах): пусто — по материалу; иначе одно из GIBS
## (glassgibs, woodgibs, generic_gore, door1, door2, door3, c3_door2, sewer_bar_gib).
@export var gib_model := ""
## Размер предмета (метры, центр — этот узел). Нулевой — берётся по мешам внутри узла.
@export var size := Vector3.ZERO
## explosion «directed»: обломки летят по направлению удара (attack_dir) со скоростью 200.
@export var directed := false
@export var attack_dir := Vector3.FORWARD
## explodemagnitude: > 0 — при разрушении ещё и взрыв.
@export var explode_magnitude := 0

var _broken := false
var _gibs: Array[Dictionary] = []
var _meshes: Array[Mesh] = []
var _base_mat: ShaderMaterial


func use() -> void:
	break_now()


func break_now() -> void:
	if _broken or material == Kind.UNBREAKABLE_GLASS:
		return
	_broken = true
	var box := _box()
	var fx := CofEngineFx.of(self)
	var center := box.get_center()
	# звук разрушения
	var names: Array = []
	match material:
		Kind.GLASS: names = ["bustglass1", "bustglass2"]
		Kind.WOOD: names = ["bustcrate1", "bustcrate2"]
		Kind.METAL, Kind.COMPUTER: names = ["bustmetal1", "bustmetal2"]
		Kind.FLESH: names = ["", "bustflesh2"]  # bustflesh1 в CoF нет — тогда тишина
		Kind.CINDER, Kind.ROCKS: names = ["bustconcrete1", "bustconcrete2"]
		_: names = [""]  # bustceiling в CoF нет
	var n: String = names[randi_range(0, names.size() - 1)]
	if not n.is_empty():
		var pitch := 95 + randi_range(0, 29)
		if pitch > 97 and pitch < 103:
			pitch = 100
		fx.sound(center, load(SND + n + ".wav"), randf_range(0.85, 1.0), 0.8, pitch / 100.0)
	# сам предмет пропадает
	for c in get_children():
		c.queue_free()
	_spawn_gibs(box)
	if explode_magnitude > 0:
		var e := CofExplosion.new()
		e.magnitude = explode_magnitude
		get_tree().current_scene.add_child(e)
		e.global_position = center
		e.explode()
		get_tree().create_timer(5.0).timeout.connect(e.queue_free)


## Объём предмета в мире.
func _box() -> AABB:
	if size != Vector3.ZERO:
		return AABB(global_position - size * 0.5, size)
	var box := AABB()
	var first := true
	for mi in find_children("*", "VisualInstance3D", true, false):
		var v := mi as VisualInstance3D
		var b := v.global_transform * v.get_aabb()
		box = b if first else box.merge(b)
		first = false
	if first:
		box = AABB(global_position - Vector3.ONE * 0.25, Vector3.ONE * 0.5)
	return box


func _bounce_flag() -> int:
	match material:
		Kind.GLASS: return BREAK_GLASS
		Kind.WOOD: return BREAK_WOOD
		Kind.METAL, Kind.COMPUTER: return BREAK_METAL
		Kind.FLESH: return BREAK_FLESH
		Kind.CINDER, Kind.ROCKS: return BREAK_CONCRETE
	return 0


func _model_name() -> String:
	if not gib_model.is_empty():
		return gib_model
	match material:
		Kind.GLASS: return "glassgibs"
		Kind.WOOD: return "woodgibs"
	return ""


func _load_model(model: String) -> void:
	_meshes.clear()
	for i in int(GIBS[model][1]):
		var f := GIB_DIR + "%s_%d.obj" % [model, i]
		_meshes.append(load(f) if ResourceLoader.exists(f) else null)
	_base_mat = ShaderMaterial.new()
	_base_mat.shader = SHADER
	_base_mat.set_shader_parameter("albedo_tex", load(GIB_DIR + str(GIBS[model][0])))
	_base_mat.set_shader_parameter("lambert", 2.0)


## R_BreakModel
func _spawn_gibs(box: AABB) -> void:
	var model := _model_name()
	if model.is_empty() or not GIBS.has(model):
		return
	_load_model(model)
	if _meshes.is_empty():
		return
	var s := box.size / UNIT
	var count := int((s.x * s.y + s.y * s.z + s.z * s.x) / (3.0 * 12.0 * 12.0))
	count = clampi(count, 1, 100)
	var flags := _bounce_flag()
	var trans := flags == BREAK_GLASS
	var dir := Vector3.ZERO
	if directed:
		dir = attack_dir.normalized() * 200.0 * UNIT
	for i in count:
		var mesh := _meshes[randi_range(0, _meshes.size() - 1)]
		if mesh == null:
			continue  # пустая часть модели — обломок невидим
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var m := _base_mat.duplicate() as ShaderMaterial
		m.shader = SHADER_MIX if trans else SHADER
		var base := 128.0 if trans else 255.0
		m.set_shader_parameter("render_alpha", base / 255.0)
		mi.material_override = m
		get_tree().current_scene.add_child(mi)
		mi.global_position = box.position + Vector3(randf(), randf(), randf()) * box.size
		# GoldSrc: x, y ±random, z (вверх) 0…random; random = 10
		var vel := dir + CofFx.to_godot(Vector3(randf_range(-10, 10), randf_range(-10, 10), randf_range(0, 10)))
		var spin := Vector3.ZERO
		if randi_range(0, 255) < 200:
			spin = Vector3(randf_range(-256, 255), randf_range(-256, 255), randf_range(-256, 255))
		_gibs.append({"node": mi, "mat": m, "vel": vel, "spin": spin, "angles": Vector3.ZERO,
			"die": _now() + 2.5 + randf_range(0.0, 1.0), "base": base, "fall": true, "sound": flags})
	set_process(true)


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func _ready() -> void:
	set_process(false)


func _process(delta: float) -> void:
	if _gibs.is_empty():
		set_process(false)
		return
	var t := _now()
	var space := get_world_3d().direct_space_state
	var gravity := -delta * 800.0  # в юнитах/с за кадр
	for i in range(_gibs.size() - 1, -1, -1):
		var g := _gibs[i]
		var mi: MeshInstance3D = g.node
		if not is_instance_valid(mi):
			_gibs.remove_at(i)
			continue
		var life: float = g.die - t
		if life < 0.0:
			# FTENT_FADEOUT: прозрачность base × (1 + life × 0.5)
			var a: float = g.base * (1.0 + life * 0.5)
			if a <= 0.0:
				mi.queue_free()
				_gibs.remove_at(i)
				continue
			var m: ShaderMaterial = g.mat
			m.shader = SHADER_MIX
			m.set_shader_parameter("render_alpha", a / 255.0)
		if not g.fall:
			continue
		g.angles += g.spin * delta
		# FTENT_SLOWGRAVITY
		g.vel.y += gravity * 0.5 * UNIT
		var from := mi.global_position
		var to: Vector3 = from + g.vel * delta
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, to))
		if hit.is_empty():
			mi.global_position = to
		else:
			var nr: Vector3 = hit.normal
			mi.global_position = hit.position + nr * 0.002
			var damp := 0.5
			var vz: float = g.vel.y / UNIT
			if nr.y > 0.9 and vz <= 0.0 and vz >= gravity * 3.0:
				# лёг на пол: больше не падает и не крутится, наклон и крен — в 0
				damp = 0.0
				g.fall = false
				g.angles.x = 0.0
				g.angles.z = 0.0
			_hit_sound(mi.global_position, g.sound, absf(vz))
			if damp != 0.0:
				g.vel = g.vel - 2.0 * g.vel.dot(nr) * nr
				g.angles.y = -g.angles.y
			if damp != 1.0:
				g.vel *= damp
				g.angles *= 0.9
		mi.rotation_degrees = g.angles


## CL_TempEntPlaySound
func _hit_sound(pos: Vector3, flags: int, zvel: float) -> void:
	if randi_range(0, 5) != 0:
		return
	var n := ""
	match flags:
		BREAK_GLASS: n = "glass%d" % randi_range(1, 3)
		BREAK_METAL: n = "metal%d" % randi_range(1, 3)
		BREAK_WOOD: n = "wood%d" % randi_range(1, 3)
		BREAK_CONCRETE: n = "concrete%d" % randi_range(1, 3)
		BREAK_FLESH: n = "flesh%d" % [1, 2, 3, 5, 6, 7][randi_range(0, 5)]
	if n.is_empty():
		return
	var vol := 0.8 * minf(1.0, zvel / 450.0)
	if vol <= 0.0:
		return
	var pitch := 100 if randi_range(0, 3) != 0 else randi_range(90, 124)
	CofEngineFx.of(self).sound(pos, load(SND + n + ".wav"), vol, 0.8, pitch / 100.0)
