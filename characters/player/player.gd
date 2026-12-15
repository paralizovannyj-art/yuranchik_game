extends CharacterBody3D
class_name CoFPlayer
## Передвижение игрока от первого лица — перенос механики Cry of Fear
## (декомпиляция DeCoF: pm_shared.c, player.cpp StaminaThink/TripOver, view.cpp).
##
## Всё считается в единицах Half-Life (дюймы, u/s), как в оригинале, и переводится
## в метры только на входе/выходе (1 u = 0.0254 м). Так числа совпадают с CoF один в один.
##
## Управление (как в CoF): WASD — ходьба, Shift — спринт, Ctrl/C — присесть,
## Пробел — прыжок. Рывка нет (убран по решению автора 2026-12-07).
## Телефон: Tab — меню, F — фонарик, ПКМ — удар; E — двери и выключатели (узел Interact, interact.gd); Esc — отпустить мышь.
##
## Игрок — отдельная сцена characters/player/player.tscn (тело, камера, телефон):
## её ставят в каждую локацию, и управление везде одно и то же.
##
## Что перенесено:
##  • скорости из skill.cfg CoF — это проценты от команды движения (cl_forwardspeed 300,
##    потолок sv_maxspeed 300): спринт 125% → потолок 7.6 м/с (всё умножается на
##    speed_scale — по умолчанию 0.65, чуть медленнее CoF). Шаг у нас 40% (в CoF 75%):
##    ≈ 2 м/с, обычная ходьба — ноги тела от первого лица шагают, а не бегут
##    (решение автора 2026-12-05). Лестница 27% и без сил 24% — в той же доле от шага,
##    что в CoF (50% и 45% от 75%); присев ×0.624 — присед остался прежним (≈1.2 м/с);
##  • по диагонали при ходьбе скорость вперёд делится пополам;
##  • выносливость 0–100: старт спринта −5, бег −2 каждые 0.1 с, отдых +1 / 0.25 с
##    (присев +2), на нуле — одышка, 5 с без восстановления и медленный шаг;
##  • спринт на лестнице (узлы в группе "stairs") — спотыкаешься и падаешь на 0.8 с;
##  • приседание HL: 0.4 с плавно (скорость — см. выше);
##  • прыжок 45 u (≈1.14 м), без «пого» — надо отпустить пробел;
##  • «пружинная» тряска камеры CoF (damping 9, spring 65): от каждого шага,
##    приземления, падения;
##  • шаги по таймеру CoF: 375 мс шаг, 300 спринт, 410 без сил, +100 присев;
##    звук по поверхности;
##  • урон от падения HL (с 580 u/s), при здоровье < 25 — хромота и сердцебиение;
##  • наклон при стрейфе (rollangle 2);
##  • качание головы CoF (V_CalcBob: cl_bob 0.01, cl_bobcycle 0.8, cl_bobup 0.5);
##  • ступеньки: у лестниц невидимая наклонная рампа (слой коллизии STAIR_RAMP_LAYER — его видит
##    только коллизия игрока, лучи стоп её не видят), поэтому по лестнице тело едет ровно, как по
##    пандусу, без подскоков; скорость вверх и вниз одинаковая (floor_constant_speed).
##    Ступеньки без рампы (бордюр, порог) — подъём как в HL, а камера догоняет тело плавной
##    пружиной (step_view_time), без рывков; отстаёт не больше 18 u;
##  • камера считается каждый кадр между тиками физики (не из CoF),
##    толчки от шагов слабее (step_punch_scale) и чередуются по ногам;
##  • при спринте угол обзора чуть шире (CoF: 90 → 95).
##
## Своё поверх CoF (группа «Тело и усталость»):
##  • разгон и торможение плавные (тело с весом), бег набирается дольше шага;
##  • бег только вперёд (Shift без W не работает), но A/D на бегу уводят в сторону по диагонали;
##  • резкий поворот мышью на бегу гасит скорость, камера наклоняется в поворот;
##  • в прыжке почти не рулишь; прыжок стоит выносливости, присев/без сил — не прыгнуть;
##  • приземление гасит скорость, с высоты — ещё и тяжело идти пару мгновений;
##  • в горку медленнее; когда выдыхаешься (мало сил) — бег сам замедляется;
##  • шаги реже, пока разгоняешься или тормозишь;
##  • одышка по усталости: свежий бежит тихо, устал — громче и чаще,
##    после остановки ещё отдыхивается и затихает (в CoF — сразу на всю и обрывается).

const U := 0.0254 # метров в одной единице Half-Life

# --- скорости CoF (skill.cfg: sk_primary/sprint/stair/secondary_speed) ---
@export_group("Скорости CoF (% от команды движения, как pev->maxspeed в CoF)")
## Общий множитель скорости: 1 = как в CoF (шаг 5.7 м/с), меньше — медленнее всё:
## шаг, спринт, присед. Ритм шагов замедляется вместе со скоростью.
@export_range(0.3, 1.0, 0.05) var speed_scale := 0.65
@export var sv_maxspeed := 300.0 # потолок скорости, u/s (config.cfg CoF)
## Шаг, % (в CoF 75; у нас 40 ≈ 2 м/с — как шаг в клипе ходьбы Юрчика)
@export var primary_speed := 40.0
@export var sprint_speed := 125.0
## Что можно на этой локации (дома — только ходить: решение автора 2026-12-09)
@export var can_sprint := true
@export var can_jump := true
@export var can_duck := true
@export var foot_ik := true # стопы на настоящем полу (fp_foot_ik.gd); выкл — ноги как в клипе
@export var stair_speed := 30.0 # ≈1.5 м/с — на лестнице чуть медленнее обычного шага (40)
@export var exhausted_speed := 24.0
@export var forward_speed := 300.0 # cl_forwardspeed
@export var back_speed := 200.0 # cl_backspeed
@export var side_speed := 200.0 # cl_sidespeed

# --- физика HL (movevars) ---
@export_group("Физика HL")
## Сила тяжести, u/с² (386 = 9.81 м/с², как на Земле; в HL/CoF 800 — вдвое сильнее).
## Урон и толчки от падения считаются по высоте падения, как в HL, при любой силе тяжести
@export var gravity_u := 386.0
@export var air_accelerate := 10.0
@export var friction := 4.0
@export var step_size := 18.0
## Радиус тела-цилиндра, м. 0.3 — шире плеч живого человека; в тесной квартире с мебелью — 0.25,
## иначе между тумбочкой и стеной коридора (61 см) не пройти.
@export var hull_radius := 0.3
## Высота прыжка, u (16 ≈ 0.41 м — как прыгает худой парень в зимней куртке с сумкой;
## в HL 45 ≈ 1.14 м). В воздухе ~0.58 с
@export var jump_height := 16.0
@export var roll_angle := 2.0
@export var roll_speed := 200.0

# --- шаги (cof_walksteptime / runsteptime / sprintsteptime, мс) ---
# Обычно звук шага ведёт тело (fp_body.gd → foot_step, по касанию стопы);
# эти паузы — запасной вариант, когда тела нет
@export_group("Шаги")
@export var exhausted_step_ms := 610 # шаг без сил медленный — как клип ходьбы на 1.2 м/с
@export var walk_step_ms := 430 # в CoF 375; шаг у нас медленнее — звук реже (решение автора 2026-12-05)
@export var sprint_step_ms := 300
@export var default_surface := "concrete"

# --- обзор ---
@export_group("Обзор")
@export var mouse_sensitivity := 0.0025
@export var sprint_fov_add := 4.0

@export_group("Наклон головы")
## Смотришь вниз — голова наклоняется вокруг шеи, как у живого: глаза уходят вперёд
## и чуть вниз, за линию груди. Поэтому грудь видна вскользь, а бёдра, колени и ботинки —
## целиком (иначе камера смотрит «из-под подбородка» и куртка закрывает пол под ногами).
## Куртка на животе выступает на 10 см дальше глаз, а носки ботинок — всего на 3 см дальше
## куртки, поэтому голова наклоняется вместе с верхом спины: точка поворота — у лопаток.
## Где она относительно глаз: ниже и позади, м
@export var neck_below_eyes := 0.35
@export var neck_behind_eyes := 0.02
## Какую долю взгляда вниз делают голова и верх спины (остальное — глаза), и предел, градусы
@export_range(0.0, 1.0, 0.05) var neck_share := 0.55
@export var neck_max := 50.0

@export_group("Камера CoF (view.cpp)")
## cl_bob: сила качания — доля от скорости (0.01 → при 300 u/s качание 3 u ≈ 7.6 см)
@export var cl_bob := 0.01
## cl_bobcycle: длина одного качания, секунды (не зависит от ритма шагов — как в CoF)
@export var cl_bobcycle := 0.65
## cl_bobup: какая доля цикла уходит на подъём (0.5 — поровну)
@export var cl_bobup := 0.5
## Множитель качания поверх CoF (1 = один в один)
@export var bob_scale := 0.7
## За сколько камера плавно догоняет тело после ступеньки без рампы, с (пружина без раскачки;
## в CoF камера догоняла с постоянной скоростью 150 u/s — на лестнице это рывки «вверх-пауза»)
@export var step_view_time := 0.12
## Максимальное отставание камеры от тела на ступеньках, u (CoF: 18 ≈ 46 см)
@export var step_view_max_lag := 18.0

@export_group("Плавность камеры")
## Сила толчков камеры от шагов (1 = как в CoF, меньше — мягче)
@export var step_punch_scale := 0.2

@export_group("Тело и усталость")
## Насколько сильно A/D уводят в сторону на бегу (0 — никак; 1 — как при ходьбе)
@export_range(0.0, 1.0, 0.05) var sprint_strafe := 0.9
## Разгон шагом, м/с² (больше — резче трогаешься; 24 ≈ 0.15 с до полного шага — Юрчик лёгкий)
@export var walk_accel := 24.0
## Разгон от шага до бега, м/с² (7 ≈ 0.3 с, лёгкий худой парень)
@export var sprint_accel := 7.0
## Торможение, м/с² (отпустил клавиши — сколько ещё проходишь)
@export var brake := 24.0
## Насколько сильно можно рулить в прыжке (0 — никак, 1 — полностью)
@export_range(0.0, 1.0, 0.05) var air_control := 0.35
## С какой скорости поворота мышью на бегу начинаешь терять скорость, градусы/с
@export var sprint_turn_rate := 320.0
## Сколько скорости теряется за секунду при очень резком повороте на бегу (0..1)
@export_range(0.0, 1.0, 0.05) var sprint_turn_slowdown := 0.2
## Наклон камеры в поворот на бегу, градусы
@export var sprint_turn_lean := 1.0
## Сколько выносливости стоит прыжок (без сил прыгнуть нельзя)
@export var jump_stamina := 5.0
## Сколько надо постоять на земле после приземления, чтобы прыгнуть снова, с
## (ноги ещё гасят удар — сразу не оттолкнёшься)
@export var jump_recover := 0.25
## Без тела (fp_body.gd): насколько проседает взгляд при приземлении после обычного прыжка, м
## (с телом взгляд идёт за глазами модели — колени в клипе приземления)
## (с большой высоты — до land_dip_max: колени сгибаются сильнее)
@export var land_dip := 0.06
## В прыжке ноги поджимаются: упёрся в край не выше (высота прыжка + это), м — встаёшь на него
## (0.35 → ящик до ~75 см, как у живого худого парня; выше — не запрыгнуть)
@export var tuck_height := 0.35
@export var land_dip_max := 0.15
## Приземление после прыжка: доля скорости, что остаётся (жёсткое падение — ещё меньше)
@export_range(0.3, 1.0, 0.05) var land_keep := 0.92
## Замедление в горку: на склоне 45° скорость меньше на эту долю
@export_range(0.0, 0.9, 0.05) var slope_slowdown := 0.2
## Ниже этой выносливости бег сам замедляется (выдыхаешься)
@export var tired_stamina := 30.0
## Одышка в полную силу, когда потрачено столько выносливости (свежий — дыхания не слышно)
@export var breath_full_at := 70.0
## За сколько секунд одышка проходит после остановки (с полной силы до тишины)
@export var breath_recover_time := 6.0

@export_group("Здоровье")
@export var max_health := 100.0

# Рост: стоя хитбокс 72 u, глаза на 66.9 u (1.70 м — ровно глаза модели Юрчика, fp_body_pose.EYE_REST);
# присев 36 u, глаза на 30 u.
const STAND_HEIGHT := 72.0 * U
const DUCK_HEIGHT := 36.0 * U
const STAND_EYE := 1.70 # м (66.9 u)
const DUCK_EYE := 30.0 * U
const TIME_TO_DUCK := 0.4
## Присев скорость от шага: в HL ×0.333 от шага 75%; шаг у нас 40%, поэтому ×0.624 —
## присед остался прежним (≈1.2 м/с)
const DUCK_MOVE := 0.333 * 75.0 / 40.0

# Пороги падения HL (u/s)
const FALL_PUNCH_THRESHOLD := 350.0
const MAX_SAFE_FALL_SPEED := 580.0
const FATAL_FALL_SPEED := 1024.0
const MIN_BOUNCE_SPEED := 200.0

# Пружина тряски камеры (PM_DropPunchAngle)
const PUNCH_DAMPING := 9.0
const PUNCH_SPRING := 65.0
const LAND_OMEGA := 8.0 # как быстро колени гасят приземление (пик просадки через 1/8 с)

## Слой коллизии невидимых рамп у лестниц: с ним сталкивается только игрок
## (лучи стоп — fp_foot_ik.gd — и всё остальное видят настоящие ступеньки, слой 1)
const STAIR_RAMP_LAYER := 2

const SURFACES :=["concrete", "snow", "wood", "metal", "grass", "gravel", "dirt", "carpet", "glass", "mud", "sand", "tile"]
## Слой зон поверхности (Area3D с меткой surface): ковёр, половик — то, у чего нет своей коллизии.
## Зона главнее пола под ней.
const SURFACE_ZONE_LAYER := 9

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D
@onready var shape: CollisionShape3D = $Collision
## Телефон в руке (props/phone/phone_viewmodel.tscn), если он есть у игрока
@onready var phone: Node3D = get_node_or_null("Head/Camera3D/Phone")

# --- состояние ---
var stamina := 100.0
var health := 100.0
var sprinting := false # (1<<18) в CoF
var exhausted := false # (1<<19) в CoF
var ducking := false # FL_DUCKING
var on_stairs := false
var speed_factor := 40.0 # pev->maxspeed CoF = clientmaxspeed, процент

var _vel_u := Vector3.ZERO # скорость в u/s (HL-оси: x/z горизонталь, y вверх — как в Godot)
var _punch := Vector3.ZERO # угол тряски: x — тангаж (вниз +), y — рысканье (влево +), z — крен (вправо +), градусы
var _punch_vel := Vector3.ZERO
var _punch_pending := Vector3.ZERO # мягкие толчки (шаги): подмешиваются в скорость за ~0.1 с
var _time := 0.0
var _stamina_cycle := 0.0
var _breathe_cycle := 0.0
var _out_of_breath_block := 0.0
var _step_timer_ms := 0.0
var _step_left := false
var _body_steps_ms := -100000 # когда тело (fp_body.gd) последний раз вело шаги, мс
var _wish_u := 0.0 # скорость, к которой стремимся сейчас (с учётом направления, приседа), u/с
var _fall_speed := 0.0 # скорость падения в u/с HL (как при силе тяжести 800 — для порогов урона)
var _land_time := -10.0 # когда последний раз приземлились
var _jumped := false # в воздухе после прыжка (а не сорвался с края)
var _dip := 0.0 # просадка взгляда при приземлении, м (≤ 0)
var _dip_depth := 0.0 # насколько глубоко проседает после этого приземления, м
var _dip_t := 10.0 # сколько прошло с приземления, с
## Тело (fp_body.gd) в прыжке и на приземлении: насколько его глаза выше/ниже обычного, м,
## и насколько камера идёт за ними (0..1); без тела — просадка по формуле (_dip)
var body_eye_dy := 0.0
var body_eye_w := 0.0
var _jump_held := false
var _in_duck := false
var _duck_timer := 0.0
var _duck_from_eye := STAND_EYE
var _eye := STAND_EYE
var _frozen_until := 0.0 # споткнулся — лежим
var _getting_up := false
var _roll_smooth := 0.0
var _bob_time := 0.0 # V_CalcBob: bobtime
var _bob := 0.0 # V_CalcBob: последнее значение, u
var _step_offset := 0.0 # насколько камера отстаёт по высоте от тела после ступеньки, м
var _step_offset_vel := 0.0 # скорость, с которой камера догоняет тело, м/с (пружина)
var _tick_step_dy := 0.0 # сколько тело прыгнуло по ступенькам за этот тик физики
var _prev_origin := Vector3.ZERO # для интерполяции между тиками физики
var _cur_origin := Vector3.ZERO
var _base_fov := 70.0
var _fov_now := 70.0 # свой угол обзора (бег чуть шире), до подмены view_fov

## Кто сейчас ведёт игрока: глазок (world/peephole.gd), кресло у компа (world/pc_seat.gd).
## Пока задан — ходьбы нет, мышь и клавиши у него, камера плавно уходит в view_override.
var controller: Node = null
var view_override := Transform3D() ## куда смотрит камера, когда ею ведут (мир)
var view_blend := 0.0              ## 0 — своя камера игрока, 1 — view_override
var view_fov := 70.0               ## угол обзора при view_blend = 1
var _heartbeat_time := 0.0
var _yaw_accum := 0.0 # сколько повернули мышью с прошлого тика физики, радианы
var _yaw_rate := 0.0 # скорость поворота, градусы/с (плавно)
var _turn_lean := 0.0
var _land_slow_until := 0.0 # после жёсткого приземления — пару мгновений тяжело идти
var _breath := 0.0 # одышка 0..1: копится на бегу, проходит после остановки
var _floor_hit: Node # что под ногами (кэш луча вниз, сбрасывается в начале тика и после движения)
var _floor_valid := false
var _stand_probe: Shape3D # копия хитбокса во весь рост — проверить, можно ли встать

var _snd_body: AudioStreamPlayer
var _snd_voice: AudioStreamPlayer
var _snd_auto: Array[AudioStreamPlayer] = []
var _sounds := {}
var _last_sound := {} ## группа → последний сыгранный звук
var _ray_q: PhysicsRayQueryParameters3D ## общий запрос луча (_ray_query)
var _zone_query: PhysicsPointQueryParameters3D ## поиск ковра под ногами (_surface)


func _ready() -> void:
	health = max_health
	_base_fov = camera.fov
	_fov_now = _base_fov
	floor_snap_length = step_size * U
	floor_max_angle = deg_to_rad(45.6) # HL: нормаль пола z >= 0.7
	# по склону и рампе лестницы вверх и вниз — одна и та же скорость (без разгона вниз)
	floor_constant_speed = true
	set_collision_mask_value(STAIR_RAMP_LAYER, true)
	_snd_body = _make_player()
	_snd_voice = _make_player()
	for i in 4:
		_snd_auto.append(_make_player())
	_load_sounds()
	shape.shape = shape.shape.duplicate() # своя форма: радиус у каждой локации свой
	shape.shape.set("radius", hull_radius)
	_set_hull(STAND_HEIGHT)
	head.position.y = STAND_EYE
	# камера сама считает своё положение каждый кадр — плавно при любом FPS
	camera.top_level = true
	# телефон и руки у камеры зеркало не отражает: в зеркале — полная модель Юрчика (fp_body.gd)
	# (только вещи: свет фонарика и экрана зеркало должно «видеть», иначе в отражении темно)
	for mi: Node in camera.find_children("*", "GeometryInstance3D", true, false):
		(mi as GeometryInstance3D).layers = 1 << (PlanarMirror.EYES_ONLY_LAYER - 1)
	camera.cull_mask &= ~(1 << (PlanarMirror.MIRROR_ONLY_LAYER - 1)) # полную модель видит только зеркало
	_prev_origin = global_position
	_cur_origin = global_position
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _make_player() -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	add_child(p)
	return p


func _load_sounds() -> void:
	var base := "res://sounds/player/"
	for s: String in SURFACES:
		_sounds[s] = _load_group(base + "footsteps/" + s + "%d.wav", 1, 12)
	_sounds["sprint_breathe"] = _load_group(base + "sprint/sprint_breathe%d.wav", 1, 5)
	_sounds["out_of_breath"] = [load(base + "vocal/player_out_of_breath.wav")]
	_sounds["fallpain"] = [load(base + "vocal/pl_fallpain.wav")]
	_sounds["heartbeat"] = [load(base + "vocal/heartbeat1.wav")]
	_sounds["pain"] = _load_group(base + "vocal/pain/pain%d.wav", 1, 16)
	_sounds["swing"] = _load_group(base + "vocal/swing/swing%d.wav", 1, 10)
	_sounds["bodydrop"] = _load_group(base + "body/bodydrop%d.wav", 1, 4)


func _load_group(pattern: String, from: int, to: int) -> Array:
	var out := []
	for i in range(from, to + 1):
		var path := pattern % i
		if ResourceLoader.exists(path):
			out.append(load(path))
	return out


## Звук как в HL: vol 0..1, pitch 100 = норма. CHAN_BODY/CHAN_VOICE перебивают свой канал.
func play(group: String, vol: float, pitch := 100, channel := "auto") -> void:
	var list: Array = _sounds.get(group, [])
	if list.is_empty() or vol <= 0.0:
		return
	var p: AudioStreamPlayer
	match channel:
		"body": p = _snd_body
		"voice": p = _snd_voice
		_:
			p = _snd_auto[0]
			for a in _snd_auto:
				if not a.playing:
					p = a
					break
	# один и тот же звук два раза подряд не звучит (шаги «щёлкают» одинаково — слышно)
	var i := randi() % list.size()
	if list.size() > 1 and list[i] == _last_sound.get(group):
		i = (i + 1 + randi() % (list.size() - 1)) % list.size()
	_last_sound[group] = list[i]
	p.stream = list[i]
	p.volume_db = linear_to_db(vol)
	p.pitch_scale = pitch / 100.0
	p.play()


# ---------------------------------------------------------------- ввод

## Телефон: Tab — взять в режиме меню, F — фонариком (та же клавиша ещё раз — убрать),
## ПКМ — удар (когда меню закрыто). Пока меню открыто, клавиши сначала идут в него.
func _input(event: InputEvent) -> void:
	if phone == null or controller != null:
		return
	if phone.ui_input(event):
		get_viewport().set_input_as_handled()
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_TAB:
		phone.take_menu()
		get_viewport().set_input_as_handled()


## Мышь: вертит камерой; Esc — отпустить курсор, клик — снова захватить.
func _unhandled_input(event: InputEvent) -> void:
	if controller != null:
		return # мышью и клавишами сейчас ведёт глазок или кресло
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		rotate_y(-event.relative.x * mouse_sensitivity)
		_yaw_accum += -event.relative.x * mouse_sensitivity
		head.rotate_x(-event.relative.y * mouse_sensitivity)
		head.rotation.x = clampf(head.rotation.x, deg_to_rad(-89), deg_to_rad(89))
	elif event is InputEventMouseButton and event.pressed:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif event.button_index == MOUSE_BUTTON_RIGHT and phone:
			phone.secondary()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_F:
				if phone:
					phone.take_flash()


func _key(k: Key) -> bool:
	return Input.is_physical_key_pressed(k)


# ---------------------------------------------------------------- главный цикл (PM_PlayerMove)

func _physics_process(delta: float) -> void:
	_time += delta
	var msec := delta * 1000.0
	_vel_u = velocity / U
	_floor_valid = false

	var fallen := _is_fallen()

	# --- команда (CL_BaseMove) ---
	var fmove := 0.0
	var smove := 0.0
	var run_btn := can_sprint and _key(KEY_SHIFT)
	var back_btn := _key(KEY_S)
	var duck_btn := can_duck and (_key(KEY_CTRL) or _key(KEY_C))
	var jump_btn := can_jump and _key(KEY_SPACE)
	if not fallen and controller == null:
		if _key(KEY_W): fmove += forward_speed * speed_scale
		if back_btn: fmove -= back_speed * speed_scale
		if _key(KEY_D): smove += side_speed * speed_scale
		if _key(KEY_A): smove -= side_speed * speed_scale
	else:
		run_btn = false
		duck_btn = false
		jump_btn = false

	# скорость поворота мышью за этот тик (для торможения и наклона на бегу)
	var yaw_rate_now := rad_to_deg(_yaw_accum) / maxf(delta, 0.0001)
	_yaw_accum = 0.0
	_yaw_rate = lerpf(_yaw_rate, yaw_rate_now, 1.0 - exp(-12.0 * delta))

	_detect_stairs()
	_stamina_think(run_btn, back_btn, duck_btn, fmove > 0.0)

	# --- PM_CheckParamters ---
	if run_btn and sprinting:
		# A/D на бегу уводят в сторону (по диагонали)
		smove *= sprint_strafe
	elif smove != 0.0 and fmove != 0.0:
		fmove /= 2.0
	var spd := sqrt(fmove * fmove + smove * smove)
	var top := sv_maxspeed * speed_scale
	if spd != 0.0 and spd > top:
		var ratio := top / spd
		fmove *= ratio
		smove *= ratio

	# --- таймеры (PM_ReduceTimers) ---
	_step_timer_ms = maxf(_step_timer_ms - msec, 0.0)

	# --- PM_Duck ---
	_duck(delta, duck_btn)
	if ducking:
		fmove *= DUCK_MOVE
		smove *= DUCK_MOVE

	# --- прыжок / трение / ходьба ---
	var on_ground := is_on_floor()
	if jump_btn:
		var jump_ok := on_ground
		if (ducking or _in_duck or exhausted or stamina < jump_stamina):
			jump_ok = false # присев или без сил — не прыгнуть
		if _time - _land_time < jump_recover:
			jump_ok = false # только что приземлился — ноги ещё гасят удар
		if not _jump_held and jump_ok:
			stamina = maxf(stamina - jump_stamina, 0.0)
			_jump()
			on_ground = false
		_jump_held = true
	else:
		_jump_held = false

	var forward := -global_transform.basis.z
	var right := global_transform.basis.x
	forward.y = 0
	right.y = 0
	forward = forward.normalized()
	right = right.normalized()
	var wishvel := forward * fmove + right * smove
	wishvel.y = 0
	var wishspeed := wishvel.length()
	var wishdir := wishvel / wishspeed if wishspeed > 0.0 else Vector3.ZERO
	# buz/CoF: clientmaxspeed — множитель скорости в процентах
	wishspeed = wishspeed * speed_factor / 100.0
	if wishspeed > top:
		wishspeed = top

	if not fallen:
		wishspeed *= _realism_speed_mult(wishdir)
	_wish_u = wishspeed

	if on_ground:
		_vel_u.y = 0.0
		if not fallen:
			if is_low_health() and not sprinting:
				wishspeed *= 0.75
				if _step_left:
					wishspeed *= 0.75
			_ground_move_real(wishdir, wishspeed, delta)
		else:
			_vel_u.x = 0.0
			_vel_u.z = 0.0
	else:
		_air_accelerate(wishdir, wishspeed, delta)
		# HL: половина гравитации до движения, половина после (PM_AddCorrectGravity / Fixup)
		_vel_u.y -= gravity_u * delta * 0.5
		_fall_speed = maxf(_fall_speed, -_vel_u.y * _fall_k())

	if Vector2(_vel_u.x, _vel_u.z).length() < 1.0 and on_ground:
		_vel_u.x = 0.0
		_vel_u.z = 0.0

	velocity = _vel_u * U
	_tick_step_dy = 0.0
	var y_start := global_position.y
	var stepped := _step_up(delta)
	if not stepped and not on_ground:
		stepped = _air_tuck(wishdir)
	var was_on_ground := on_ground
	var y_before := global_position.y
	move_and_slide()
	_floor_valid = false
	# ступенька вверх — весь подъём за тик; по земле (спуск со ступеньки, рампа лестницы,
	# склон) — любое движение по высоте: камера и тело догоняют его пружиной, поэтому
	# в начале и в конце лестницы взгляд не «ломается», а плавно входит в подъём
	if stepped:
		_tick_step_dy = global_position.y - y_start
	elif was_on_ground and is_on_floor():
		var dy := global_position.y - y_before
		if absf(dy) > 0.0001:
			_tick_step_dy = dy
	_vel_u = velocity / U
	if not is_on_floor():
		_vel_u.y -= gravity_u * delta * 0.5
		velocity.y = _vel_u.y * U
		_fall_speed = maxf(_fall_speed, -_vel_u.y * _fall_k())

	# --- PM_CheckFalling ---
	if is_on_floor() and not was_on_ground:
		_land_real()
		_land_feel()
		_check_falling()
	if is_on_floor():
		_fall_speed = 0.0
		_jumped = false

	# --- шаги ---
	_update_step_sound()

	_low_health_think()
	_breathe_think(delta)
	_update_eye(delta)
	_prev_origin = _cur_origin
	_cur_origin = global_position
	if _prev_origin.distance_to(_cur_origin) > 2.0: # телепорт — не тянуть камеру через карту
		_prev_origin = _cur_origin
		_step_offset = 0.0
		_step_offset_vel = 0.0
	elif _tick_step_dy != 0.0:
		# ступенька: убираем скачок из интерполяции, камера догонит плавно
		_prev_origin.y += _tick_step_dy
		var max_lag := step_view_max_lag * U
		_step_offset = clampf(_step_offset - _tick_step_dy, -max_lag, max_lag)


func _is_fallen() -> bool:
	return _time < _frozen_until


# ---------------------------------------------------------------- HL-физика

func _air_accelerate(wishdir: Vector3, wishspeed: float, delta: float) -> void:
	if wishspeed == 0.0:
		return
	var wishspd := minf(wishspeed, 30.0)
	var current := _vel_u.dot(wishdir)
	var add := wishspd - current
	if add <= 0.0:
		return
	var accel_speed := minf(air_accelerate * wishspeed * delta, add)
	accel_speed *= air_control
	_vel_u += wishdir * accel_speed


# ---------------------------------------------------------------- тело и усталость (не из CoF)

## Множитель желаемой скорости: в горку тяжелее, выдохся — бег медленнее,
## после жёсткого приземления — пару мгновений еле идёшь
func _realism_speed_mult(wishdir: Vector3) -> float:
	var k := 1.0
	# на лестнице скорость уже своя (stair_speed) — рампа под ней не замедляет ещё раз
	if is_on_floor() and wishdir != Vector3.ZERO and not on_stairs:
		var n := get_floor_normal()
		var uphill := -wishdir.dot(Vector3(n.x, 0.0, n.z)) # sin угла склона по ходу движения
		if uphill > 0.0:
			k *= 1.0 - slope_slowdown * clampf(uphill / 0.707, 0.0, 1.0)
	if sprinting and stamina < tired_stamina:
		k *= lerpf(0.8, 1.0, stamina / tired_stamina)
	if _time < _land_slow_until:
		k *= 0.85
	return k


## Ходьба с весом: скорость плавно тянется к желаемой (разгон, торможение, разворот),
## бег набирается медленнее шага, резкий поворот на бегу гасит скорость
func _ground_move_real(wishdir: Vector3, wishspeed: float, delta: float) -> void:
	var h := Vector3(_vel_u.x, 0.0, _vel_u.z)
	var target := wishdir * wishspeed
	var speed := h.length()
	var rate: float
	if target.length() > speed and h.dot(target) >= 0.0:
		# разгон: до скорости шага — быстро, выше (бег) — медленно
		var walk_top := sv_maxspeed * speed_scale * primary_speed / 100.0
		rate = (sprint_accel if speed > walk_top * 0.9 else walk_accel) / U
	else:
		rate = brake / U
		# сверх нормы (приземление на скорости) — ещё и трение, как в HL
		var top := sv_maxspeed * speed_scale
		if speed > top:
			rate = maxf(rate, speed * friction)
	h = h.move_toward(target, rate * delta)
	# резкий поворот мышью на бегу — теряешь скорость, как живой человек
	if sprinting:
		var over := (absf(_yaw_rate) - sprint_turn_rate) / sprint_turn_rate
		if over > 0.0:
			h *= 1.0 - clampf(sprint_turn_slowdown * clampf(over, 0.0, 1.0) * delta * 3.0, 0.0, 0.5)
	if h.length() < 1.0 and target == Vector3.ZERO:
		h = Vector3.ZERO
	_vel_u.x = h.x
	_vel_u.z = h.z


## Приземление гасит часть скорости; с высоты — ещё и тяжело пару мгновений
func _land_real() -> void:
	var hard := clampf((_fall_speed - 300.0) / (MAX_SAFE_FALL_SPEED - 300.0), 0.0, 1.0)
	var keep := lerpf(land_keep, land_keep * 0.4, hard)
	_vel_u.x *= keep
	_vel_u.z *= keep
	velocity.x = _vel_u.x * U
	velocity.z = _vel_u.z * U
	if hard > 0.0:
		_land_slow_until = _time + 0.1 + 0.2 * hard
	if sprinting and hard > 0.5:
		sprinting = false # жёстко приземлился — бег сбился


## Перевод скорости падения в «HL-скорость» с той же высотой падения:
## при земной силе тяжести падаешь медленнее, а урон — от той же высоты, что в HL
func _fall_k() -> float:
	return sqrt(800.0 / maxf(gravity_u, 1.0))


## Приземление: колени гасят удар — взгляд проседает и пружинит обратно,
## обе ноги слышно (одна чуть позже другой). С большой высоты — сильнее
func _land_feel() -> void:
	_land_time = _time
	var k := clampf(_fall_speed / sqrt(2.0 * 800.0 * jump_height), 0.0, 4.0) # 1 — обычный прыжок
	if k < 0.35:
		return # сошёл с бордюра — почти незаметно
	_dip_depth = minf(land_dip * k, land_dip_max)
	_dip_t = 0.0
	if _fall_speed < FALL_PUNCH_THRESHOLD:
		# мягкое приземление: две стопы, вторая на 50 мс позже (сильные — в _check_falling)
		var vol := clampf(0.25 + 0.2 * k, 0.25, 0.5) * (0.5 if ducking else 1.0)
		var surf := _surface()
		play(surf, vol, randi_range(95, 102))
		get_tree().create_timer(0.05).timeout.connect(play.bind(surf, vol * 0.8, randi_range(92, 100)))


## Прыжок на ящик / уступ: упёрся в край в воздухе, а поджатыми ногами (tuck_height)
## край уже под тобой — встаёшь на него. Только после прыжка, не при падении с высоты
func _air_tuck(wishdir: Vector3) -> bool:
	if is_on_floor() or not _jumped:
		return false
	var dir := wishdir
	if dir == Vector3.ZERO:
		dir = Vector3(velocity.x, 0.0, velocity.z).normalized()
	if dir == Vector3.ZERO:
		return false
	var probe := dir * 0.1
	var from := global_transform
	if not test_move(from, probe):
		return false # впереди пусто
	var up := Vector3(0.0, tuck_height, 0.0)
	if test_move(from, up):
		return false # над головой потолок
	var raised := from.translated(up)
	if test_move(raised, probe):
		return false # край выше, чем достают поджатые ноги
	var res := PhysicsTestMotionResult3D.new()
	var params := PhysicsTestMotionParameters3D.new()
	params.from = raised.translated(probe)
	params.motion = -up
	if not PhysicsServer3D.body_test_motion(get_rid(), params, res):
		return false
	if res.get_collision_normal().y < 0.7:
		return false
	var h := tuck_height + res.get_travel().y
	if h <= 0.01:
		return false
	global_position += Vector3(0.0, h, 0.0) + probe
	_vel_u.y = -1.0 # стоим на крае — дальше обычное приземление
	velocity.y = _vel_u.y * U
	return true


func _jump() -> void:
	_jumped = true
	# толчок ногами — шорох подошв, не удар
	play(_surface(), 0.4, randi_range(102, 108))
	_vel_u.y = sqrt(2.0 * gravity_u * jump_height)
	# PM_PreventMegaBunnyJumping: не быстрее 1.7 × maxspeed
	var h := Vector2(_vel_u.x, _vel_u.z)
	var cap := 1.7 * sv_maxspeed * speed_scale
	if h.length() > cap:
		h = h.normalized() * cap
		_vel_u.x = h.x
		_vel_u.z = h.y


func _check_falling() -> void:
	if _fall_speed < FALL_PUNCH_THRESHOLD:
		return
	var fvol := 0.5
	if _fall_speed > MAX_SAFE_FALL_SPEED:
		play("fallpain", 1.0, 100, "voice")
		fvol = 1.0
		# урон от падения HL: (v - 580) * 100 / (1024 - 580)
		take_damage((_fall_speed - MAX_SAFE_FALL_SPEED) * 100.0 / (FATAL_FALL_SPEED - MAX_SAFE_FALL_SPEED))
	elif _fall_speed > MAX_SAFE_FALL_SPEED / 2.0:
		fvol = 0.85
	elif _fall_speed < MIN_BOUNCE_SPEED:
		fvol = 0.0
	if fvol > 0.0:
		_step_timer_ms = 0.0
		play(_surface(), fvol, 100, "body")
		var punch := minf(_fall_speed, 700.0) * 0.42
		_punch_vel.x += punch
		_punch_vel.y += randf_range(-punch / 10.0, punch / 10.0)
		_punch_vel.z += randf_range(-punch / 10.0, punch / 10.0)


## Подъём на ступеньку высотой до step_size (18 u ≈ 0.46 м), как PM_WalkMove:
## поднимаемся на высоту ступеньки, шагаем вперёд, опускаемся — встаём ровно на верх ступеньки.
func _step_up(delta: float) -> bool:
	if not is_on_floor():
		return false
	var motion := Vector3(velocity.x, 0, velocity.z) * delta
	if motion.length() < 0.0001:
		return false
	var from := global_transform
	var ahead := KinematicCollision3D.new()
	if not test_move(from, motion, ahead):
		return false # впереди ничего нет — ступенька не нужна
	if ahead.get_normal().y >= 0.7:
		return false # впереди пологий склон (рампа лестницы) — move_and_slide сам заедет, без скачка
	var up := Vector3(0, step_size * U, 0)
	if test_move(from, up):
		return false # над головой потолок
	var raised := from.translated(up)
	if test_move(raised, motion):
		return false # впереди стена, а не ступенька
	var res := PhysicsTestMotionResult3D.new()
	var params := PhysicsTestMotionParameters3D.new()
	params.from = raised.translated(motion)
	params.motion = -up
	if not PhysicsServer3D.body_test_motion(get_rid(), params, res):
		return false
	if res.get_collision_normal().y < 0.7:
		return false
	var h := step_size * U + res.get_travel().y
	if h <= 0.005:
		return false
	global_position.y += h
	return true


# ---------------------------------------------------------------- приседание (PM_Duck)

## Хитбокс — цилиндр с плоским низом (в HL — коробка): ровно встаёт на край ступеньки
func _set_hull(h: float) -> void:
	shape.shape.set("height", h)
	shape.position.y = h * 0.5


func _can_stand() -> bool:
	if _stand_probe == null:
		_stand_probe = shape.shape.duplicate() as Shape3D
		_stand_probe.set("height", STAND_HEIGHT - 0.02)
	var params := PhysicsShapeQueryParameters3D.new()
	params.shape = _stand_probe
	params.transform = Transform3D(Basis(), global_position + Vector3(0, STAND_HEIGHT * 0.5 + 0.02, 0))
	params.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_shape(params, 1).is_empty()


func _duck(delta: float, duck_btn: bool) -> void:
	if duck_btn:
		if not ducking and not _in_duck:
			_in_duck = true
			_duck_timer = 0.0
			_duck_from_eye = _eye
		if _in_duck:
			# в воздухе — сразу; на земле — за TIME_TO_DUCK со сплайном
			if not is_on_floor() or _duck_timer >= TIME_TO_DUCK:
				_in_duck = false
				ducking = true
				_set_hull(DUCK_HEIGHT)
				_eye = DUCK_EYE
			else:
				_duck_timer += delta
				var t := _spline(clampf(_duck_timer / TIME_TO_DUCK, 0.0, 1.0))
				_eye = lerpf(_duck_from_eye, DUCK_EYE, t)
	else:
		if _in_duck or ducking:
			if _can_stand():
				_in_duck = false
				ducking = false
				_set_hull(STAND_HEIGHT)
				_eye = STAND_EYE


## PM_SplineFraction: плавный разгон/торможение
func _spline(v: float) -> float:
	return 3.0 * v * v - 2.0 * v * v * v


# ---------------------------------------------------------------- выносливость (StaminaThink)

func _detect_stairs() -> void:
	on_stairs = false
	if not is_on_floor():
		return
	var n := _floor_node()
	while n:
		if n.is_in_group("stairs"):
			on_stairs = true
			return
		n = n.get_parent()


## Один запрос луча на всю игру (без самого игрока): пол под ногами, голова у стены.
func _ray_query(from: Vector3, to: Vector3) -> PhysicsRayQueryParameters3D:
	if _ray_q == null:
		_ray_q = PhysicsRayQueryParameters3D.new()
		_ray_q.exclude = [get_rid()]
	_ray_q.from = from
	_ray_q.to = to
	return _ray_q


## Что под ногами: луч вниз из центра (как трассировка HL под игроком).
## Один луч на положение: лестница, звук шага и HUD берут готовый ответ.
func _floor_node() -> Node:
	if _floor_valid:
		return _floor_hit
	var from := global_position + Vector3.UP * 0.1
	var q := _ray_query(from, from - Vector3.UP * (0.1 + step_size * U))
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	_floor_hit = hit.get("collider") as Node if hit else null
	_floor_valid = true
	return _floor_hit


func _stamina_think(run_btn: bool, back_btn: bool, duck_btn: bool, fwd_btn := true) -> void:
	var speed := Vector2(_vel_u.x, _vel_u.z).length()
	# бежать можно только вперёд (W), начать бег — только стоя на земле
	if not fwd_btn:
		run_btn = false
	if not sprinting and not is_on_floor():
		run_btn = false

	if is_on_floor() and on_stairs and sprinting and not _is_fallen():
		trip_over()

	if ducking and sprinting:
		sprinting = false

	if not exhausted:
		speed_factor = stair_speed if on_stairs else (sprint_speed if sprinting else primary_speed)
	else:
		speed_factor = stair_speed if on_stairs else exhausted_speed

	if not sprinting and not on_stairs:
		if run_btn and not back_btn and stamina >= 1.0 and speed != 0.0 and not ducking and not duck_btn:
			sprinting = true
			speed_factor = sprint_speed
			stamina -= 5.0

	if sprinting:
		if not run_btn or back_btn or stamina == 0.0 or exhausted:
			sprinting = false
			speed_factor = stair_speed if on_stairs else primary_speed

	if _stamina_cycle < _time and stamina > 0.0:
		if sprinting and speed != 0.0:
			stamina -= 2.0
			_stamina_cycle = _time + 0.1
		else:
			stamina += 2.0 if ducking else 1.0
			_stamina_cycle = _time + 0.25

	if _stamina_cycle < _time and stamina == 0.0:
		stamina = 0.1
		if _out_of_breath_block < _time:
			play("out_of_breath", 1.0, 100, "voice")
			_out_of_breath_block = _time + 30.0
		_stamina_cycle = _time + 5.0
		exhausted = true

	if exhausted and stamina >= 1.0:
		exhausted = false

	stamina = clampf(stamina, 0.0, 100.0)


## Споткнулся на лестнице на бегу (CBasePlayer::TripOver)
func trip_over() -> void:
	play("bodydrop", 1.0, 90)
	play("pain", 1.0, 100, "voice")
	_vel_u /= 2.0
	velocity = _vel_u * U
	_frozen_until = _time + 0.8
	_getting_up = true
	view_punch(-30, randi_range(-35, 35), randi_range(-35, 35))
	sprinting = false
	speed_factor = maxf(stair_speed if on_stairs else (exhausted_speed if exhausted else primary_speed), 30.0)


func take_damage(amount: float) -> void:
	if amount <= 0.0:
		return
	health -= amount
	play("pain", 1.0, 100, "voice")
	if health <= 0.0:
		_on_died()


## Переопределяется в сцене (тестовая карта — возврат на старт)
func _on_died() -> void:
	health = max_health


func is_low_health() -> bool:
	return health < 25.0


## Тяжёлое дыхание на спринте (CBasePlayer::BreatheThink): пока бежим и есть силы —
## вдох-выдох по кругу, пауза до следующего = длина звука из CoF.
const BREATHE_PAUSE := [1.4, 1.5, 1.15, 1.5, 1.27]

func _breathe_think(delta: float) -> void:
	var speed := Vector2(_vel_u.x, _vel_u.z).length()
	var running := sprinting and speed != 0.0
	# одышка копится по мере усталости и проходит не сразу после остановки
	if running:
		var target := clampf((100.0 - stamina) / breath_full_at, 0.0, 1.0)
		_breath = move_toward(_breath, target, delta / 2.0)
	elif exhausted:
		_breath = 1.0
	else:
		_breath = move_toward(_breath, 0.0, delta / breath_recover_time)
	if _breath < 0.15 or _breathe_cycle >= _time:
		return
	# не перебивать «выдохся» и крики боли
	if _snd_voice.playing and not (_snd_voice.stream in _sounds.get("sprint_breathe", [])):
		return
	var k := (_breath - 0.15) / 0.85
	# сильнее устал — громче и чаще; отдыхиваешься — тише и реже
	_play_breath(lerpf(0.2, 1.0, k), lerpf(1.8, 1.0, k))


func _play_breath(vol: float, pause_mult: float) -> void:
	var list: Array = _sounds.get("sprint_breathe", [])
	if list.is_empty():
		return
	var i := randi() % list.size()
	_snd_voice.stream = list[i]
	_snd_voice.volume_db = linear_to_db(vol)
	_snd_voice.pitch_scale = 1.0
	_snd_voice.play()
	_breathe_cycle = _time + BREATHE_PAUSE[i % BREATHE_PAUSE.size()] * pause_mult


func _low_health_think() -> void:
	if is_low_health() and _heartbeat_time < _time:
		play("heartbeat", 0.25)
		_heartbeat_time = _time + 1.0


# ---------------------------------------------------------------- шаги (PM_UpdateStepSound)

func _surface() -> String:
	if _zone_query == null:
		_zone_query = PhysicsPointQueryParameters3D.new()
		_zone_query.collide_with_areas = true
		_zone_query.collide_with_bodies = false
		_zone_query.collision_mask = 1 << (SURFACE_ZONE_LAYER - 1)
	_zone_query.position = global_position + Vector3.UP * 0.05
	for z: Dictionary in get_world_3d().direct_space_state.intersect_point(_zone_query, 4):
		if z.collider.has_meta("surface"):
			return str(z.collider.get_meta("surface"))
	var n := _floor_node()
	while n:
		if n.has_meta("surface"):
			return str(n.get_meta("surface"))
		for s: String in SURFACES:
			if n.is_in_group(s):
				return s
		n = n.get_parent()
	return default_surface


## Медленнее идём — реже шаги, но и шаг короче (как у человека): темп ~ √скорости
func _cadence() -> float:
	return sqrt(speed_scale)


## Шаг от тела: стопа в клипе коснулась земли (fp_body.gd). in_place — переступает
## на месте при повороте, тише
func foot_step(left: bool, in_place := false) -> void:
	if _is_fallen() or not is_on_floor():
		return
	var fvol := 0.2 # CoF: всегда «тихий» шаг
	if ducking:
		fvol *= 0.35
	if in_place:
		fvol *= 0.6
	_step_left = not left # _play_step переключит на эту ногу
	_play_step(fvol)


## Шаги по таймеру, как в CoF, — только когда тела нет
## (иначе звук шагов ведёт тело — foot_step)
func _update_step_sound() -> void:
	if Time.get_ticks_msec() - _body_steps_ms < 250:
		return
	if _step_timer_ms > 0.0 or _is_fallen():
		return
	if not is_on_floor():
		return
	var hs := Vector2(_vel_u.x, _vel_u.z).length()
	if hs < 1.0:
		return
	var fvol := 0.2 # CoF: скорость всегда < 210, поэтому всегда «тихий» шаг
	var t := float(walk_step_ms)
	if sprinting:
		t = sprint_step_ms
	if exhausted:
		t = exhausted_step_ms
	# с хромотой бег/спринт на левую ногу дольше на 25%
	if is_low_health() and _step_left:
		t *= 1.25
	if ducking:
		t += 100.0
		fvol *= 0.35
	# только тронулся или тормозишь — шаги реже, еле ползёшь — шагов нет.
	# Сравниваем с той скоростью, к которой стремимся сейчас: боком (A/D) и назад
	# ходим медленнее, но это обычная ходьба, а не торможение — иначе звук
	# растягивался в 1.5 раза и при ходьбе боком было слышно только одну ногу
	var expect := minf(sv_maxspeed * speed_scale * speed_factor / 100.0, sv_maxspeed * speed_scale)
	if ducking:
		expect *= DUCK_MOVE
	if _wish_u > 1.0:
		expect = minf(expect, _wish_u)
	if hs < expect * 0.15:
		return
	t *= clampf(expect / hs, 1.0, 1.6)
	_step_timer_ms = t / _cadence()
	_play_step(fvol)


func _play_step(fvol: float) -> void:
	_step_left = not _step_left
	# покачивание от шага (PM_PlayStepSound)
	# CoF толкает камеру на каждом шаге (-0.75/0.5, спринт -3/1) всегда в одну сторону;
	# здесь толчок мягче и рысканье чередуется по ногам, чтобы не было рывков
	var side := -1.0 if _step_left else 1.0
	var roll := 0.0
	if is_low_health():
		roll = -2.0 if _step_left else 1.0
	if sprinting:
		view_punch(-3.0 * step_punch_scale, 1.0 * step_punch_scale * side, roll, true)
	else:
		view_punch(-0.75 * step_punch_scale, 0.5 * step_punch_scale * side, roll, true)
	play(_surface(), fvol, 100, "body")


# ---------------------------------------------------------------- камера

## PM_ViewPunch: p — тангаж, y — рысканье, r — крен (градусы, как в HL)
## soft = true — толчок не мгновенный, а нарастает (для шагов, без рывков)
func view_punch(p: float, y: float, r: float, soft := false) -> void:
	var kick := Vector3(-p * 20.0, y * 20.0, r * 20.0)
	if soft:
		_punch_pending += kick
	else:
		_punch_vel += kick


func _drop_punch(delta: float) -> void:
	if _punch_pending.length() > 0.001:
		var part := _punch_pending * (1.0 - exp(-delta / 0.05))
		_punch_vel += part
		_punch_pending -= part
	if _punch.length() > 0.001 or _punch_vel.length() > 0.001:
		_punch += _punch_vel * delta
		var damping := maxf(1.0 - PUNCH_DAMPING * delta, 0.0)
		_punch_vel *= damping
		var spring := clampf(PUNCH_SPRING * delta, 0.0, 2.0)
		_punch_vel -= _punch * spring
		_punch.x = clampf(_punch.x, -89, 89)
		_punch.y = clampf(_punch.y, -179, 179)
		_punch.z = clampf(_punch.z, -89, 89)


## V_CalcRoll: крен при движении вбок
func _calc_roll() -> float:
	var side := _vel_u.dot(global_transform.basis.x)
	var sgn := -1.0 if side < 0.0 else 1.0
	side = absf(side)
	side = side * roll_angle / roll_speed if side < roll_speed else roll_angle
	return side * sgn


## Высота глаз (приседание, падение) — в тике физики
func _update_eye(delta: float) -> void:
	var target_eye := _eye
	if _is_fallen():
		target_eye = DUCK_EYE * 0.6
	if _is_fallen() or _getting_up:
		head.position.y = move_toward(head.position.y, target_eye, delta * (6.0 if _is_fallen() else 2.5))
	elif head.position.y > target_eye:
		head.position.y = target_eye # присели — сплайн уже плавный
	else:
		# встали — HL делает это мгновенно, здесь плавно
		head.position.y = lerpf(head.position.y, target_eye, 1.0 - exp(-14.0 * delta))
		if target_eye - head.position.y < 0.002:
			head.position.y = target_eye
	if _getting_up and not _is_fallen() and absf(head.position.y - target_eye) < 0.002:
		_getting_up = false


## Камера — каждый кадр отрисовки, а не только в тике физики
func _process(delta: float) -> void:
	_drop_punch(delta)

	# 1) положение тела между двумя тиками физики (иначе на 120+ Гц видно «ступеньки»)
	var f := Engine.get_physics_interpolation_fraction()
	var origin := _prev_origin.lerp(_cur_origin, f)

	# 2) ступеньки без рампы: тело прыгает на ступеньку разом, камера догоняет плавно —
	# пружиной с критическим затуханием (в CoF — с постоянной скоростью 150 u/s: камера
	# срывалась с места и резко вставала, на лестнице это рывки на каждой ступеньке)
	_step_offset = _smooth_step_offset(_step_offset, delta)
	var view_y := origin.y + head.position.y + _step_offset
	# приземление: колени проседают и выпрямляются (пружина с критическим затуханием)
	# приземление: колени проседают и плавно выпрямляются — пружина без раскачки
	# x(t) = −глубина·ωt·e^(1−ωt): самая низкая точка через 1/ω, к ~0.6 с уже выпрямился
	_dip = 0.0
	if _dip_t < 1.0:
		_dip_t += delta
		var wt := LAND_OMEGA * _dip_t
		_dip = -_dip_depth * wt * exp(1.0 - wt)
	view_y += lerpf(_dip, body_eye_dy, body_eye_w)

	# 3) качание головы CoF
	var hspeed := Vector2(_vel_u.x, _vel_u.z).length()
	view_y += _calc_bob(delta, hspeed) * bob_scale * U

	# 4) крен при стрейфе — плавно
	_roll_smooth = lerpf(_roll_smooth, _calc_roll(), 1.0 - exp(-8.0 * delta))
	# на бегу корпус наклоняется в поворот (влево повернул — влево наклон)
	var lean_target := 0.0
	if sprinting and is_on_floor():
		lean_target = -clampf(_yaw_rate / 240.0, -1.0, 1.0) * sprint_turn_lean
	_turn_lean = lerpf(_turn_lean, lean_target, 1.0 - exp(-6.0 * delta))

	var look := head.global_transform.basis
	var pos := Vector3(origin.x, view_y, origin.z) + neck_offset()
	# HL: тангаж + вниз, крен + вправо; в Godot наоборот
	var punch_basis := Basis.from_euler(Vector3(
		deg_to_rad(-_punch.x),
		deg_to_rad(_punch.y),
		deg_to_rad(-(_punch.z + _roll_smooth + _turn_lean))))
	camera.global_transform = Transform3D(look * punch_basis, pos)

	var fov_target := _base_fov + (sprint_fov_add if sprinting else 0.0)
	_fov_now = lerpf(_fov_now, fov_target, 1.0 - exp(-5.0 * delta))
	camera.fov = _fov_now
	# камерой ведёт глазок или кресло — плавно уходим в их точку
	if view_blend > 0.0:
		camera.global_transform = camera.global_transform.interpolate_with(view_override, view_blend)
		camera.fov = lerpf(_fov_now, view_fov, view_blend)


## Отдать управление (глазок, кресло): ходьба стоит, мышь и клавиши — у c. null — вернуть себе.
func set_controller(c: Node) -> void:
	controller = c
	if c == null:
		view_blend = 0.0
	velocity = Vector3.ZERO
	_vel_u = Vector3.ZERO


## Поворот взгляда (рысканье тела, наклон головы), радианы.
func look_angles() -> Vector2:
	return Vector2(rotation.y, head.rotation.x)


func set_look_angles(yaw: float, pitch: float) -> void:
	rotation.y = yaw
	head.rotation.x = clampf(pitch, deg_to_rad(-89), deg_to_rad(89))


## Отставание камеры по высоте после ступеньки тянется к нулю пружиной без раскачки:
## скорость меняется плавно — камера не срывается с места и не встаёт как вкопанная
func _smooth_step_offset(x: float, delta: float) -> float:
	if absf(x) < 0.0005 and absf(_step_offset_vel) < 0.005:
		_step_offset_vel = 0.0
		return 0.0
	var w := 2.0 / maxf(step_view_time, 0.01)
	# точное решение x'' = −w²x − 2wx' на шаг delta (устойчиво при любом FPS)
	var e := exp(-w * delta)
	var c := _step_offset_vel + w * x
	var nx := (x + c * delta) * e
	_step_offset_vel = (_step_offset_vel - w * c * delta) * e
	return nx


## Насколько камера сейчас отстаёт по высоте от тела после ступеньки, м
## (тело fp_body.gd отстаёт так же — ноги и камера едут вместе)
func view_step_offset() -> float:
	return _step_offset


## Насколько сдвинулись глаза от наклона головы вокруг шеи (только вниз), м, в мире
func neck_offset() -> Vector3:
	var down := -head.rotation.x
	if down <= 0.0:
		return Vector3.ZERO
	var phi := minf(down * neck_share, deg_to_rad(neck_max))
	var yaw := global_rotation.y
	var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw))
	# глаза относительно шеи: вперёд a, вверх b — поворачиваем вперёд-вниз на phi
	var a := neck_behind_eyes
	var b := neck_below_eyes
	var f := a * cos(phi) + b * sin(phi) - a
	var u := b * cos(phi) - a * sin(phi) - b
	# вплотную к стене голова вперёд не проходит: камера не заглядывает в стену
	if f > 0.0 and is_inside_tree():
		var from := global_position + Vector3(0.0, head.position.y + u, 0.0)
		var hit := get_world_3d().direct_space_state.intersect_ray(_ray_query(from, from + fwd * (f + 0.1)))
		if hit:
			f = maxf(minf(f, from.distance_to(hit.position) - 0.1), 0.0)
	return fwd * f + Vector3(0.0, u, 0.0)


## V_CalcBob (view.cpp): качание головы вверх-вниз, в u.
## Треть качания — постоянный подъём, остальное — синус по циклу cl_bobcycle.
## В воздухе (и когда лежим) значение замирает — как в CoF при onground == -1.
func _calc_bob(delta: float, hspeed: float) -> float:
	if not is_on_floor() or _is_fallen():
		return _bob
	_bob_time += delta
	var cycle := fmod(_bob_time, cl_bobcycle) / cl_bobcycle
	if cycle < cl_bobup:
		cycle = PI * cycle / cl_bobup
	else:
		cycle = PI + PI * (cycle - cl_bobup) / (1.0 - cl_bobup)
	var b := hspeed * cl_bob
	b = b * 0.3 + b * 0.7 * sin(cycle)
	_bob = clampf(b, -7.0, 4.0)
	return _bob
