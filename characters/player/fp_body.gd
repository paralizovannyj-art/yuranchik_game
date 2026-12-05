extends Node3D
class_name FPBody
## Тело Юрчика от первого лица (body awareness, как в Mirror's Edge / Condemned).
##
## View — то, что видно глазами: модель yurchik_fp_body.gltf (Blender,
## blender/build_yurchik_fp_body.py) — торс и ноги без рук, головы и шеи, срезы закрыты.
## Стоит чуть позади коллизии, а когда смотришь вниз, идёшь или приседаешь — отъезжает
## ещё назад, чтобы камера не оказалась внутри груди.
## Тени от игрока нет (решение автора 2026-12-05: в тени полной модели видно руки).
## Если включить cast_body_shadow, появится вторая копия — полная модель «только тень»
## ровно на месте коллизии, с теми же клипами.
##
## Ноги: idle / шаг / бег / присед (+ 8 направлений), скорость клипа = реальная скорость
## игрока ÷ скорость, на которую рассчитан клип (замерено в Blender по опорной ноге),
## поэтому ступни не скользят.
##
## Положение считается каждый кадр между тиками физики, как камера в player.gd,
## поэтому тело не дрожит относительно камеры на высоком FPS.

const FULL_MODEL := preload("res://characters/yurchik/yurchik.gltf")
const FP_MODEL := preload("res://characters/yurchik/yurchik_fp_body.gltf")

const DIRS := ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
## На какую скорость (м/с) рассчитан каждый клип: скорость опорной ступни (Blender)
const CLIP_SPEED := {
	"walk_n": 1.8, "walk_ne": 1.62, "walk_e": 1.3, "walk_se": 1.36,
	"walk_s": 1.63, "walk_sw": 1.36, "walk_w": 1.3, "walk_nw": 1.62,
	"run_n": 4.7, "run_ne": 4.7, "run_e": 3.8, "run_se": 3.8,
	"run_s": 4.3, "run_sw": 3.8, "run_w": 3.8, "run_nw": 4.7,
	"cwalk_n": 1.52, "cwalk_ne": 1.5, "cwalk_e": 1.52, "cwalk_se": 1.52,
	"cwalk_s": 1.52, "cwalk_sw": 1.52, "cwalk_w": 1.52, "cwalk_nw": 1.52,
}

@export_group("Положение тела")
## Насколько видимое тело стоит позади камеры, м (камера — перед грудью, а не в ней)
@export var back_offset := 0.16
## Сколько ещё отъезжает назад, когда смотришь прямо вниз, м
@export var look_down_back := 0.16
## С какого угла наклона вниз начинает отъезжать, градусы
@export var look_down_from := 20.0
## Сколько ещё отъезжает назад, пока приседаешь и сидишь, м: корпус в приседе
## наклоняется вперёд, а камера опускается медленнее клипа — без этого она проходит сквозь куртку
@export var crouch_back := 0.25
## Сколько ещё отъезжает назад на полном бегу, м (на шаге — пропорционально скорости):
## в клипах ходьбы и бега корпус наклоняется вперёд и подпрыгивает, без этого в кадр лезет ворот
@export var move_back := 0.14
## Скорость, на которой отъезд move_back полный, м/с (спринт ≈ 4.95)
@export var move_back_speed := 4.95

@export_group("Тень")
## Тень от игрока (полная модель с руками и головой). Выключено: в тени видно руки,
## которых нет в кадре
@export var cast_body_shadow := false

@export_group("Ноги")
## Быстрее этого (м/с) ноги переходят с шага на бег; обратно — на 0.4 м/с медленнее
@export var run_from_speed := 3.0
## Медленнее этого (м/с) — стоит на месте
@export var idle_below := 0.25
## Плавный переход между клипами, с
@export var blend_time := 0.2
## Клип покоя стоя
@export var idle_clip := "idle_all_01"
## Клип покоя присев
@export var crouch_idle_clip := "cidle_all"

var _player: CoFPlayer
var _head: Node3D # Head игрока (его @onready ещё пуст, когда готово тело)
var _shadow: Node3D # только при cast_body_shadow
var _view: Node3D
var _anims: Array[AnimationPlayer] = []
var _clip := ""
var _running := false
var _back := 0.0


func _ready() -> void:
	_player = get_parent() as CoFPlayer
	_head = _player.get_node("Head")
	top_level = true # положение задаём сами каждый кадр (интерполяция как у камеры)

	if cast_body_shadow:
		_shadow = FULL_MODEL.instantiate()
		_shadow.name = "Shadow"
		add_child(_shadow)
		for mi: MeshInstance3D in _shadow.find_children("*", "MeshInstance3D", true, false):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY

	_view = FULL_MODEL.instantiate()
	_view.name = "View"
	add_child(_view)
	var skel := _view.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	for mi: MeshInstance3D in skel.find_children("*", "MeshInstance3D", false, false):
		mi.queue_free() # полная модель в кадре не нужна
	var fp := FP_MODEL.instantiate()
	var src := fp.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var body := MeshInstance3D.new()
	body.name = "YurchikFPBody"
	body.mesh = src.mesh
	body.skin = src.skin
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	skel.add_child(body)
	body.skeleton = body.get_path_to(skel)
	_ps2_materials(body)
	fp.free()

	for root: Node in ([_view, _shadow] if _shadow else [_view]):
		var ap := root.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
		for clip: StringName in ap.get_animation_list():
			if clip != &"jump" and clip != &"jump_land":
				ap.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		_anims.append(ap)
	_play(idle_clip, 1.0, 0.0)
	_place(0.0)


## Матовые материалы по ps2-style: без бликов и металла
func _ps2_materials(mi: MeshInstance3D) -> void:
	for i in mi.mesh.get_surface_count():
		var m := mi.mesh.surface_get_material(i) as StandardMaterial3D
		if m == null:
			continue
		m = m.duplicate()
		m.metallic = 0.0
		m.metallic_specular = 0.0
		m.roughness = 1.0
		m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		mi.set_surface_override_material(i, m)


func _process(delta: float) -> void:
	if _player == null:
		return
	_place(delta)
	_animate()


## Тело — там же, где коллизия (между тиками физики, как камера), поворот — за игроком
func _place(delta: float) -> void:
	var f := Engine.get_physics_interpolation_fraction()
	var prev: Vector3 = _player.get("_prev_origin")
	var cur: Vector3 = _player.get("_cur_origin")
	var origin := prev.lerp(cur, f)
	# модель смотрит в +Z, игрок — в -Z: разворот на 180°
	global_transform = Transform3D(Basis(Vector3.UP, _player.global_rotation.y + PI), origin)
	# смотришь вниз — видимое тело отъезжает назад, чтобы не лезть в кадр
	var down := -rad_to_deg(_head.rotation.x)
	var t := clampf((down - look_down_from) / (89.0 - look_down_from), 0.0, 1.0)
	# насколько опустились глаза: 0 — стоя, 1 — присел (по высоте головы игрока)
	var duck := clampf((CoFPlayer.STAND_EYE - _head.position.y) / (CoFPlayer.STAND_EYE - CoFPlayer.DUCK_EYE), 0.0, 1.0)
	var crouching: bool = _player.ducking or bool(_player.get("_in_duck"))
	var hs := Vector2(_player.velocity.x, _player.velocity.z).length()
	var target := back_offset + look_down_back * t + crouch_back * maxf(duck, 1.0 if crouching else 0.0)
	target += move_back * clampf(hs / move_back_speed, 0.0, 1.0)
	_back = target if delta == 0.0 else lerpf(_back, target, 1.0 - exp(-12.0 * delta))
	# у модели «назад» — это -Z (она развёрнута)
	_view.position = Vector3(0.0, 0.0, -_back)


func _animate() -> void:
	var crouch: bool = _player.ducking or bool(_player.get("_in_duck"))
	var local := _player.global_transform.basis.inverse() * _player.velocity
	var hs := Vector2(local.x, local.z).length()

	if not _player.is_on_floor() and _player.velocity.y > 0.5 and not crouch:
		_play("jump", 1.0)
		return
	if hs < idle_below:
		_play(crouch_idle_clip if crouch else idle_clip, 1.0)
		return

	# направление относительно взгляда: n — вперёд, e — вправо
	var ang := atan2(local.x, -local.z)
	var idx := posmod(roundi(ang / (PI / 4.0)), 8)
	var gait := "walk_"
	if crouch:
		gait = "cwalk_"
		_running = false
	else:
		if _running:
			_running = hs > run_from_speed - 0.4
		else:
			_running = hs > run_from_speed
		if _running:
			gait = "run_"
	var clip: String = gait + DIRS[idx]
	_play(clip, clampf(hs / CLIP_SPEED[clip], 0.3, 2.5))


func _play(clip: String, speed: float, blend := -1.0) -> void:
	for ap: AnimationPlayer in _anims:
		if _clip != clip:
			ap.play(clip, blend_time if blend < 0.0 else blend)
		ap.speed_scale = speed
	_clip = clip
