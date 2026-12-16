extends Node3D
class_name FPBody
## Тело Юрчика от первого лица (body awareness, как в Mirror's Edge / Condemned).
##
## View — то, что видно глазами: модель yurchik_fp_body.gltf (Blender,
## blender/build_yurchik_fp_body.py) — торс и ноги без рук, головы и шеи, срезы закрыты.
## Ставится по глазам: глаза модели (голова в кадре не рисуется) всегда там же, где камера,
## и в бегу, и в приседе — видно ровно то, что видел бы сам Юрчик: ноги и торс. Проём
## ворота с шеей при этом никогда не попадает в кадр (_hide_push). Наклон корпуса при
## взгляде вниз (fp_body_pose.gd, max_bend) выключен.
## Стоишь и вертишь мышью — ноги стоят, корпус доворачивается; больше turn_start —
## ноги переступают и догоняют взгляд.
## Тени от игрока нет (решение автора 2026-12-05: в тени полной модели видно руки).
## Если включить cast_body_shadow, появится вторая копия — полная модель «только тень»
## ровно на месте коллизии, с теми же клипами.
##
## Ноги: idle / шаг / бег / присед (+ 8 направлений), скорость клипа = реальная скорость
## игрока ÷ скорость, на которую рассчитан клип (замерено в Blender по опорной ноге),
## поэтому ступни не скользят.
##
## Прыжок: в воздухе клип jump_air (собирается при запуске, _make_air_clip) — колени
## подтягиваются к верхней точке и вытягиваются к земле, клип растянут на время полёта
## (клип jump из GMod — прыжок с высоким коленом, как через барьер, — берётся лишь на долю
## air_tuck); на приземлении jump_land — колени гасят удар. Сошёл с края — ноги тянутся
## к земле, только если летишь дольше fall_pose_after.
##
## Звук шагов: в момент, когда стопа в клипе касается земли (моменты касания
## замеряются по клипам при запуске), тело говорит игроку player.foot_step —
## поэтому звук всегда совпадает с ногами при любой скорости, направлении,
## беге, приседе и усталости.
##
## Положение считается каждый кадр между тиками физики, как камера в player.gd,
## поэтому тело не дрожит относительно камеры на высоком FPS. После ступеньки без рампы
## тело догоняет коллизию по высоте вместе с камерой (player.view_step_offset).
##
## Стопы — на настоящем полу (fp_foot_ik.gd, поверх клипа): на ступеньках, склонах и
## неровном полу стопа встаёт на поверхность под ней и не скользит, таз опускается,
## чтобы нижняя нога дотягивалась. Клипы при этом не меняются.

const FULL_MODEL := preload("res://characters/yurchik/yurchik.gltf")
const FP_MODEL := preload("res://characters/yurchik/yurchik_fp_body.gltf")
const POSE := preload("res://characters/player/fp_body_pose.gd")
const FOOT_IK := preload("res://characters/player/fp_foot_ik.gd")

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
## Насколько глаза модели позади камеры, м (0 — камера ровно в глазах Юрчика).
## Тело ставится по глазам: качнулась голова в клипе бега или в приседе — тело само сдвигается
@export var eye_back := 0.0
## Как быстро тело возвращается вперёд, когда голова в клипе отошла назад, 1/с (меньше —
## ноги спокойнее; вперёд голова отталкивает тело сразу)
@export var eye_follow := 1.5
## С какого угла наклона вниз начинает сгибаться корпус и отъезжать тело, градусы
@export var look_down_from := 20.0
## Сколько ещё отъезжает назад, пока приседаешь или встаёшь, м: камера опускается
## медленнее клипа — без этого она проходит сквозь куртку
@export var crouch_back := 0.2
## Проём ворота с шеей никогда не попадает в кадр: если при каком-то движении он
## подходит к нижнему краю экрана ближе этого угла, тело сразу отъезжает назад, градусы.
## Грудь, живот и ноги видны, как в жизни (срезы плеч закрыты тканью куртки)
@export var hide_margin := 3.0
## Ворот — всё выше этой высоты под шеей (в позе покоя), м
@export var hide_collar_below_neck := 0.01

@export_group("Наклон и поворот корпуса")
## Наклон корпуса вперёд, когда смотришь прямо вниз, градусы (в пояснице, по позвонкам).
## 0 — не сгибается (решение автора 2026-12-06: камера в глазах, при наклоне голова уходит
## вперёд, тело отъезжает за ней назад и торс пропадает из кадра)
@export var max_bend := 0.0
## Стоишь и поворачиваешься — ноги стоят, пока корпус не повернётся больше чем на столько, градусы
@export var turn_start := 50.0
## Скорость, с которой ноги догоняют взгляд при переступании, градусы/с
@export var turn_speed := 260.0
## На ходу ноги поворачиваются за взглядом с такой быстротой, 1/с
@export var move_turn_follow := 10.0

@export_group("Тень")
## Тень от игрока (полная модель с руками и головой). Выключено: в тени видно руки,
## которых нет в кадре
@export var cast_body_shadow := false

@export_group("Ноги")
## Быстрее этого (м/с) ноги переходят с шага на бег; обратно — на 0.4 м/с медленнее
@export var run_from_speed := 3.0
## Медленный шаг — короче и чаще, как у человека: клип ходьбы медленнее своей скорости
## замедляется не пропорционально, а в степени walk_cadence_power (1 — как раньше, шаг той же
## длины; 0.6 — на 1.3 м/с ≈ 103 шага в минуту вместо 90). Стопа чуть проскальзывает, из глаз не видно.
@export_range(0.3, 1.0, 0.05) var walk_cadence_power := 0.6
## Медленнее этого (м/с) — стоит на месте
@export var idle_below := 0.25
## Плавный переход между клипами, с
@export var blend_time := 0.2
## Клип покоя стоя
@export var idle_clip := "idle_all_01"
## Клип покоя присев
@export var crouch_idle_clip := "cidle_all"

@export_group("Прыжок")
## Как быстро ноги переходят в клип полёта после толчка, с
@export var air_blend := 0.1
## Насколько подтягиваются колени к верхней точке прыжка: доля позы клипа jump из GMod
## (там колено до пояса, как через барьер; 0 — ноги висят прямо, 1 — как в GMod)
@export_range(0.0, 1.0, 0.05) var air_tuck := 0.35
## Сошёл с края: через сколько секунд в воздухе ноги переходят в позу полёта, с
## (с бордюра шагнул — ноги не дёргаются)
@export var fall_pose_after := 0.18
## Приземление (клип jump_land): с какого места, с какой скоростью и сколько держать стоя / на ходу, с
@export var land_from := 0.05
@export var land_speed := 1.5
@export var land_hold := 0.5
@export var land_hold_moving := 0.12

@export_group("Шаги")
## Звук шага — когда стопа опустилась до этой доли своего подъёма над землёй
## (0 — стопа уже на земле, больше — звук раньше, на подлёте пятки)
@export_range(0.0, 0.5, 0.01) var contact_height := 0.15

var _player: CoFPlayer
var _head: Node3D # Head игрока (его @onready ещё пуст, когда готово тело)
var _shadow: Node3D # только при cast_body_shadow
var _view: Node3D
var _anims: Array[AnimationPlayer] = []
var _clip := ""
var _running := false
var _back := 0.0
var _eye_fwd := 0.0 # где глаза относительно ног вдоль взгляда, м (сглажено)
var _legs_yaw := 0.0 # куда смотрят ноги (рысканье), радианы
var _turning := false # ноги переступают, догоняя взгляд
var _pose: SkeletonModifier3D # fp_body_pose.gd
var _foot_ik: SkeletonModifier3D # fp_foot_ik.gd
var _neck := -1
var _skel: Skeleton3D
## клип → [[доля цикла 0..1, левая нога?], ...] — когда стопа касается земли
var _contacts := {}
var _air_time := 0.0 # сколько в воздухе, с
var _flying := false # ноги в клипе полёта (jump_air)
var _land_left := 0.0 # сколько ещё держать клип приземления, с
var _eye_dy := 0.0 # глаза модели выше (+) или ниже (−) камеры стоя, м
var _jump_w := 0.0 # 0..1 — камера идёт за глазами модели по высоте (прыжок, приземление)
var _step_clip := ""
var _step_pos := 0.0 # где был клип в прошлом кадре, доля цикла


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
	# полная модель глазам не видна (слой ViewLayers.FULL_BODY_LAYER) — она для зеркала: там Юрчик целиком,
	# в той же позе, что и тело от первого лица
	for mi: MeshInstance3D in skel.find_children("*", "MeshInstance3D", false, false):
		mi.layers = 1 << (ViewLayers.FULL_BODY_LAYER - 1)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_ps2_materials(mi)
	var fp := FP_MODEL.instantiate()
	var src := fp.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var body := MeshInstance3D.new()
	body.name = "YurchikFPBody"
	body.mesh = src.mesh
	body.skin = src.skin
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	body.layers = 1 << (ViewLayers.EYES_ONLY_LAYER - 1) # в зеркале — полная модель, не это тело
	skel.add_child(body)
	body.skeleton = body.get_path_to(skel)
	_ps2_materials(body)
	fp.free()
	_pose = POSE.new()
	_pose.name = "Pose"
	skel.add_child(_pose)
	_skel = skel
	_neck = skel.find_bone("ValveBiped.Bip01_Neck1")
	_pose.set("hide_verts", _hide_verts(body, skel))
	_pose.set("on_pose", _post_pose)
	_legs_yaw = _player.global_rotation.y

	for root: Node in ([_view, _shadow] if _shadow else [_view]):
		var ap := root.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
		for clip: StringName in ap.get_animation_list():
			if clip != &"jump" and clip != &"jump_land": # прыжок не зацикливаем: держим последнюю позу
				ap.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		_anims.append(ap)
	_measure_contacts()
	# стопы на пол — после позы корпуса; клипы замерены выше без IK
	_foot_ik = FOOT_IK.new()
	_foot_ik.name = "FootIK"
	_foot_ik.set("player", _player)
	_foot_ik.active = _player.get("foot_ik") != false # в квартире выключен (галочка у Player)
	skel.add_child(_foot_ik)
	for ap: AnimationPlayer in _anims:
		_make_air_clip(ap)
	_play(idle_clip, 1.0, 0.0)
	_place(0.0)


## Вершины ворота для _hide_push: в позе покоя выше шеи минус hide_collar_below_neck.
## Для каждой — влияния костей [кость, вес, точка в осях кости], одинаковые точки один раз
func _hide_verts(mi: MeshInstance3D, skel: Skeleton3D) -> Array:
	var out := []
	if _neck < 0 or mi.skin == null:
		return out
	var collar_y := skel.get_bone_global_rest(_neck).origin.y - hide_collar_below_neck
	var bind_bone := PackedInt32Array()
	for j in mi.skin.get_bind_count():
		var bone := mi.skin.get_bind_bone(j)
		if bone < 0:
			bone = skel.find_bone(mi.skin.get_bind_name(j))
		bind_bone.append(bone)
	var seen := {}
	for s in mi.mesh.get_surface_count():
		var a := mi.mesh.surface_get_arrays(s)
		var verts: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = a[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
		if bones.is_empty():
			continue
		var per := int(bones.size() / float(verts.size())) # влияний на вершину (обычно 4)
		for i in verts.size():
			var v := verts[i]
			if v.y < collar_y:
				continue
			var key := Vector3i((v * 200.0).round())
			if seen.has(key):
				continue
			seen[key] = true
			var infl := []
			for k in per:
				var w := weights[i * per + k]
				if w <= 0.0:
					continue
				var j := bones[i * per + k]
				if bind_bone[j] < 0:
					continue
				infl.append([bind_bone[j], w, mi.skin.get_bind_pose(j) * v])
			if not infl.is_empty():
				out.append(infl)
	return out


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
		# двусторонняя ткань: смотришь вниз на ходу — под подолом куртки видна
		# подкладка, а не дыра насквозь
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		mi.set_surface_override_material(i, m)


func _process(delta: float) -> void:
	if _player == null:
		return
	_place(delta)
	_animate(delta)
	# прыжок и приземление: взгляд по высоте идёт за глазами модели — согнул колени,
	# взгляд опустился ровно настолько же (иначе камера над головой и видно ворот с шеей)
	var jumping := _flying or _clip == "jump_land"
	_jump_w = move_toward(_jump_w, 1.0 if jumping else 0.0, delta * 8.0)
	_player.set("body_eye_dy", clampf(_eye_dy, -0.3, 0.1))
	_player.set("body_eye_w", _jump_w)
	# в воздухе ноги как в клипе (поджаты в прыжке), на земле — на полу
	_foot_ik.set("grounded", 1.0 if _player.is_on_floor() and not _flying else 0.0)
	_footsteps()


## Моменты касания земли каждой стопой во всех клипах ходьбы, бега и приседа:
## проигрываем клип по кадрам и ловим, когда стопа после подъёма опускается к земле
func _measure_contacts() -> void:
	var ap := _anims[0]
	var feet := [_skel.find_bone("ValveBiped.Bip01_L_Foot"), _skel.find_bone("ValveBiped.Bip01_R_Foot")]
	if feet[0] < 0 or feet[1] < 0:
		return
	const N := 60
	for clip: String in CLIP_SPEED:
		if not ap.has_animation(clip):
			continue
		var length := ap.get_animation(clip).length
		ap.play(clip, 0.0)
		var heights := [[], []]
		for i in N:
			ap.seek(length * i / N, true)
			for k in 2:
				heights[k].append(_skel.get_bone_global_pose(feet[k]).origin.y)
		var hits := []
		for k in 2:
			var h: Array = heights[k]
			var lo: float = h.min()
			var hi: float = h.max()
			if hi - lo < 0.02:
				continue
			var down := lo + (hi - lo) * contact_height
			var up := lo + (hi - lo) * 0.5
			# начинаем с самой высокой точки — нога точно в воздухе
			var start: int = h.find(hi)
			var lifted := true
			for j in N:
				var i := (start + j) % N
				if lifted and h[i] <= down:
					hits.append([float(i) / N, k == 0])
					lifted = false
				elif not lifted and h[i] >= up:
					lifted = true
		_contacts[clip] = hits
	ap.stop()


## Стопа в клипе коснулась земли — звук шага (проходим доли цикла от прошлого кадра)
func _footsteps() -> void:
	_player.set("_body_steps_ms", Time.get_ticks_msec()) # шаги ведёт тело, таймер игрока молчит
	var ap := _anims[0]
	var clip := String(ap.current_animation)
	var hits: Array = _contacts.get(clip, [])
	if hits.is_empty():
		_step_clip = ""
		return
	var pos := fposmod(ap.current_animation_position / ap.current_animation_length, 1.0)
	if clip != _step_clip:
		_step_clip = clip
		_step_pos = pos
		return
	var from := _step_pos
	_step_pos = pos
	if pos == from:
		return
	var in_place := _turning and Vector2(_player.velocity.x, _player.velocity.z).length() < idle_below
	for hit: Array in hits:
		var t: float = hit[0]
		var crossed := (t > from and t <= pos) if pos > from else (t > from or t <= pos)
		if crossed:
			_player.foot_step(hit[1], in_place)


## Тело — там же, где коллизия (между тиками физики, как камера).
## Ноги смотрят в _legs_yaw (стоя — догоняют взгляд рывками, на ходу — сразу),
## корпус доворачивается до взгляда и сгибается вперёд, когда смотришь вниз.
## Вдоль взгляда тело сдвинуто так, чтобы глаза модели были в камере.
func _place(delta: float) -> void:
	var f := Engine.get_physics_interpolation_fraction()
	var prev: Vector3 = _player.get("_prev_origin")
	var cur: Vector3 = _player.get("_cur_origin")
	var origin := prev.lerp(cur, f)
	origin.y += _player.view_step_offset() # после ступеньки без рампы — вместе с камерой
	var yaw := _player.global_rotation.y
	var hs := Vector2(_player.velocity.x, _player.velocity.z).length()

	# --- ноги и поворот корпуса ---
	var diff := wrapf(yaw - _legs_yaw, -PI, PI)
	if hs >= idle_below or delta == 0.0:
		_turning = false
		_legs_yaw = yaw - diff * (exp(-move_turn_follow * delta) if delta > 0.0 else 0.0)
	else:
		if absf(diff) > deg_to_rad(turn_start):
			_turning = true
		if _turning:
			var step := deg_to_rad(turn_speed) * delta
			if absf(diff) <= step:
				_legs_yaw = yaw
				_turning = false
			else:
				_legs_yaw += signf(diff) * step
	_legs_yaw = wrapf(_legs_yaw, -PI, PI)
	_pose.twist = wrapf(yaw - _legs_yaw, -PI, PI)

	# --- наклон вниз ---
	var down := -rad_to_deg(_head.rotation.x)
	var t := clampf((down - look_down_from) / (89.0 - look_down_from), 0.0, 1.0)

	# --- сдвиг по глазам ---
	var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw)) # куда смотрит камера
	var eye_world: Vector3 = _skel.global_transform * _pose.get("eye_pos") # уже с наклоном
	_eye_dy = eye_world.y - global_position.y - CoFPlayer.STAND_EYE
	var eye_now := (eye_world - global_position).dot(fwd) # от ног, без сдвига
	# голова ушла вперёд (качок корпуса в беге, наклон) — тело отъезжает сразу, чтобы глаза
	# не оказались впереди камеры; назад возвращается плавно, чтобы ноги не дёргались каждый шаг
	if delta == 0.0 or eye_now > _eye_fwd:
		_eye_fwd = eye_now
	else:
		_eye_fwd = lerpf(_eye_fwd, eye_now, 1.0 - exp(-eye_follow * delta))
	# насколько опустились глаза: 0 — стоя, 1 — присел (по высоте головы игрока)
	var duck := clampf((CoFPlayer.STAND_EYE - _head.position.y) / (CoFPlayer.STAND_EYE - CoFPlayer.DUCK_EYE), 0.0, 1.0)
	var crouching: bool = _player.ducking or bool(_player.get("_in_duck"))
	# сидя корпус в клипе и так наклонён вперёд — дополнительно не сгибаем
	_pose.bend = deg_to_rad(max_bend) * t * (1.0 - duck)
	# отъезд только пока приседаешь/встаёшь: камера движется медленнее клипа
	var transition := (1.0 - duck) if crouching else duck
	var extra := crouch_back * transition
	var target := _eye_fwd + eye_back
	_back = target + extra if delta == 0.0 or target + extra > _back else lerpf(_back, target + extra, 1.0 - exp(-12.0 * delta))
	# модель смотрит в +Z, игрок — в -Z: разворот на 180°
	var rot := Basis(Vector3.UP, _legs_yaw + PI)
	_back += _hide_push(Transform3D(rot, origin - fwd * _back), fwd)
	global_transform = Transform3D(rot, origin - fwd * _back)
	_view.position = Vector3.ZERO


## Насколько ещё отодвинуть тело назад, чтобы верх куртки (ворот, вырез с шеей, плечи)
## был ниже нижнего края кадра — при любом наклоне корпуса в клипе и любом взгляде вниз.
## Нижний край кадра — плоскость: точка не видна, если y < -tan(β)·z в осях камеры.
## Поза этого кадра готова. В прыжке и на приземлении голова в клипе движется быстро,
## а камера и тело в _process ставились по позе прошлого кадра — догоняем: камера
## по высоте ровно в глазах этой позы, и ворот ещё раз проверяется на кадр
func _post_pose() -> void:
	if _jump_w <= 0.0 or _skel == null:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var eye_world: Vector3 = _skel.global_transform * _pose.get("eye_pos")
	var neck: Vector3 = _player.call("neck_offset")
	cam.global_position.y = lerpf(cam.global_position.y, eye_world.y + neck.y, _jump_w)
	var yaw := _player.global_rotation.y
	var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw))
	var extra := _hide_push(global_transform, fwd)
	if extra > 0.0:
		_back += extra
		global_position -= fwd * extra


func _hide_push(body: Transform3D, fwd: Vector3) -> float:
	var cam := get_viewport().get_camera_3d()
	var pts: PackedVector3Array = _pose.get("hide_pos")
	if cam == null or pts.is_empty():
		return 0.0
	var ct := cam.global_transform
	var f := -ct.basis.z
	var u := ct.basis.y
	var tb := tan(deg_to_rad(cam.fov * 0.5 + hide_margin))
	# сдвиг тела на 1 м назад (-fwd) меняет глубину и высоту точки в кадре на столько
	var dz := (-fwd).dot(f)
	var dy := (-fwd).dot(u)
	var den := dy + tb * dz
	if den >= -0.001:
		return 0.0 # отъезд назад не уводит точку из кадра (смотрим вверх) — не нужен
	var skel_t := body * (global_transform.affine_inverse() * _skel.global_transform)
	var need := 0.0
	for p: Vector3 in pts:
		var r := skel_t * p - ct.origin
		var g := r.dot(u) + tb * r.dot(f)
		if g > 0.0:
			need = maxf(need, -g / den)
	return need


## Клип полёта jump_air (длина 1 с): ноги под телом (первый кадр jump_land) →
## к верхней точке колени подтянуты (air_tuck доли позы клипа jump из GMod, одна нога
## выше другой — как у живого) → к концу снова вытянуты к земле, ровно как первый кадр
## jump_land, поэтому приземление продолжается без рывка
func _make_air_clip(ap: AnimationPlayer) -> void:
	if ap.has_animation("jump_air") or not ap.has_animation("jump") or not ap.has_animation("jump_land"):
		return
	var jump := ap.get_animation("jump")
	var land := ap.get_animation("jump_land")
	# (время в клипе полёта, место в клипе jump, доля его позы)
	var keys := [[0.0, 0.5, 0.0], [0.2, 0.6, air_tuck * 0.7], [0.45, 0.75, air_tuck],
		[0.75, 0.95, air_tuck * 0.45], [1.0, 1.1, 0.0]]
	var air := Animation.new()
	air.length = 1.0
	for i in land.get_track_count():
		var type := land.track_get_type(i)
		if type != Animation.TYPE_ROTATION_3D and type != Animation.TYPE_POSITION_3D:
			continue
		var path := land.track_get_path(i)
		var j := jump.find_track(path, type)
		var t := air.add_track(type)
		air.track_set_path(t, path)
		air.track_set_interpolation_type(t, Animation.INTERPOLATION_CUBIC)
		for k: Array in keys:
			var w: float = k[2] if j >= 0 else 0.0
			if type == Animation.TYPE_ROTATION_3D:
				var a: Quaternion = land.rotation_track_interpolate(i, 0.0)
				var b: Quaternion = jump.rotation_track_interpolate(j, k[1]) if j >= 0 else a
				air.rotation_track_insert_key(t, k[0], a.slerp(b, w))
			else:
				var a: Vector3 = land.position_track_interpolate(i, 0.0)
				var b: Vector3 = jump.position_track_interpolate(j, k[1]) if j >= 0 else a
				air.position_track_insert_key(t, k[0], a.lerp(b, w))
	ap.get_animation_library(&"").add_animation(&"jump_air", air)


func _animate(delta: float) -> void:
	var crouch: bool = _player.ducking or bool(_player.get("_in_duck"))
	var local := _player.global_transform.basis.inverse() * _player.velocity
	var hs := Vector2(local.x, local.z).length()

	# --- прыжок и падение: в воздухе клип jump_air — колени подтягиваются к верхней точке,
	# к земле ноги вытягиваются; коснулся земли — jump_land: колени гасят удар
	# (взгляд проседает в player.gd так же) ---
	if not _player.is_on_floor():
		_air_time += delta
		if _flying:
			return
		var vy: float = _player.velocity.y
		if not crouch and (vy > 0.5 or _air_time > fall_pose_after):
			_flying = true
			# клип длиной 1 с растянут на весь полёт: вверх и вниз (время полёта = 2·v/g)
			var g: float = float(_player.get("gravity_u")) * CoFPlayer.U
			var air := 2.0 * vy / g if vy > 0.5 else 0.6
			_play("jump_air", 1.0 / clampf(air, 0.3, 1.2), air_blend)
			for ap: AnimationPlayer in _anims:
				ap.seek(0.0 if vy > 0.5 else 0.5, true) # сорвался с края — сразу ноги к земле
			return
	else:
		_air_time = 0.0
		if _flying:
			_flying = false
			_play("jump_land", land_speed, 0.06)
			for ap: AnimationPlayer in _anims:
				ap.seek(land_from, true)
			_land_left = land_hold if hs < idle_below else land_hold_moving
		if _clip == "jump_land":
			_land_left -= delta
			if _land_left > 0.0 and not crouch:
				return
	if hs < idle_below:
		if _turning:
			# переступаем на месте, догоняя взгляд: влево — шаги влево
			var left := wrapf(_player.global_rotation.y - _legs_yaw, -PI, PI) > 0.0
			_play(("cwalk_" if crouch else "walk_") + ("w" if left else "e"), 0.9)
		else:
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
	var rate := clampf(hs / CLIP_SPEED[clip], 0.3, 2.5)
	if gait == "walk_" and rate < 1.0:
		rate = pow(rate, walk_cadence_power)
	_play(clip, rate)


func _play(clip: String, speed: float, blend := -1.0) -> void:
	for ap: AnimationPlayer in _anims:
		if _clip != clip:
			ap.play(clip, blend_time if blend < 0.0 else blend)
		ap.speed_scale = speed
	_clip = clip
