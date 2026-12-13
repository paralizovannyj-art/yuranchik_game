## Стиральная машина в ванной (bt_washer): работает сама с начала игры, бесконечно, игрок её не трогает.
##
## Цикл по кругу: стирка → вода (слив/набор) → отжим → снова стирка. Начальная точка цикла — случайная,
## поэтому при каждом запуске машина в другой фазе.
##   • стирка — барабан медленно крутится в одну сторону, пауза, потом в другую (разгон и остановка плавные);
##   • слив — барабан стоит, чуть покачивается, слышна вода;
##   • отжим — барабан разгоняется до быстрых оборотов, корпус дрожит и «ходит», потом замедляется.
## Бельё внутри — несколько вещей (дети узла laundry), у каждой свой «маятник»: стенка барабана тянет вещь
## вверх, тяжесть возвращает вниз. На стирке вещь поднимается по стенке, срывается и падает, кувыркаясь; у вещей
## немного разные вес и цепкость, поэтому они перемешиваются. На отжиме всё прилипает к стенке и крутится с барабаном.
##
## Дрожь — шум (FastNoiseLite), а не синусоида. Каждый кадр корпус и мелочи ставятся в «исходную позицию +
## дрожь», поэтому за много циклов никуда не уползают и не падают.
##
## Звук — три 3D-плеера (дети узла, настраиваются в инспекторе: громкость, дальность): мотор стирки, слив,
## отжим (записи автора, sounds/washer/). Играют всегда, громкость (и у отжима — высота) идёт за оборотами барабана, поэтому переходы — плавные
## кроссфейды без щелчков. Все три — через шину Washer (срез частот + эхо кафеля). Снаружи ванной звук
## идёт по квартире как в жизни — через дверные проёмы (группа «Звук по квартире»): закрытая дверь глушит
## частично, стена — до низкого гула, за углом глуше, громкость — по длине пути.
##
## Модель разделена в Blender (blender/split_bt_washer.py): BtWasher_nocol — корпус, его дети BtWasherDrum
## (барабан), BtWasherLaundry (бельё: комки одежды BtLaundry<вещь>, blender/build_bt_washer_laundry.py),
## BtWasherGlass (стекло люка). Стекло прозрачное — это материал
## bt_washer_glass.tres в поле material_override у BtWasherGlass (убрать — стекло снова непрозрачное, как нарисовано).
## Табло светится — материал корпуса bt_washer_body.tres (маска свечения bt_washer_glow.png).
## Рядом на отжиме чуть дрожит камера — через view_punch игрока (как толчки от шагов).
## Оптимизация: когда машины не видно (датчик OnScreen или она за стеной), анимация не считается; у барабана
## и белья выключена тень — они внутри корпуса, их тень не видна.
extends Node3D

enum Phase { WASH, WATER, SPIN }

@export_group("Цикл, секунды")
## Длительность стирки (вся фаза, со всеми поворотами и паузами).
@export var wash_time := 25.0
## Длительность фазы «вода» (слив/набор).
@export var water_time := 10.0
## Длительность отжима вместе с разгоном и торможением.
@export var spin_time := 25.0
## Начинать с случайной точки цикла (выключить — всегда с начала стирки).
@export var random_start := true

@export_group("Барабан: стирка")
## Обороты барабана на стирке (об/мин).
@export var wash_rpm := 50.0
## Сколько секунд барабан крутится в одну сторону.
@export var wash_turn_time := 6.0
## Пауза между поворотами.
@export var wash_pause_time := 2.0
## Разгон и остановка одного поворота, секунды.
@export var wash_ramp := 0.8

@export_group("Барабан: вода")
## Покачивание барабана во время слива/набора, градусы (0 — стоит).
@export var water_rock_deg := 6.0
## Период покачивания, секунды.
@export var water_rock_period := 5.0

@export_group("Барабан: отжим")
## Наибольшие обороты отжима (об/мин).
@export var spin_rpm := 700.0
## Разгон до полных оборотов, секунды.
@export var spin_ramp_up := 7.0
## Торможение, секунды.
@export var spin_ramp_down := 6.0

@export_group("Бельё")
## Как сильно стенка барабана тянет бельё за собой (1/с).
@export var laundry_drag := 14.0
## Тяжесть белья: чем больше, тем ниже оно лежит на стирке.
@export var laundry_weight := 60.0
## Насколько высоко (градусы от низа) вещь поднимается по стенке, прежде чем сорваться и упасть.
@export var laundry_fall_deg := 65.0
## Сколько секунд вещь падает, не цепляясь за стенку.
@export var laundry_fall_time := 0.45
## Выше этих оборотов вещи не падают — прилипают к стенке (отжим).
@export var laundry_stick_rpm := 120.0
## Как сильно вещь кувыркается, когда скользит по барабану.
@export var laundry_roll := 1.4
## Разброс веса и цепкости между вещами (0 — все одинаковые).
@export_range(0.0, 0.6, 0.05) var laundry_spread := 0.3
## На отжиме вещи расходятся ровным слоем по стенке: на каком расстоянии от оси барабана (м) они лежат.
@export var laundry_wall_radius := 0.11

@export_group("Дрожь корпуса")
## Дрожь на стирке, миллиметры (еле заметно).
@export var wash_shake_mm := 0.5
## Дрожь на полном отжиме, миллиметры.
@export var spin_shake_mm := 2.5
## Корпус «ходит» на отжиме — медленное раскачивание, миллиметры.
@export var spin_walk_mm := 2.0
## Наклоны корпуса на полном отжиме, градусы.
@export var spin_tilt_deg := 0.25
## Обороты, на которых машину трясёт сильнее всего (резонанс при разгоне), об/мин.
@export var resonance_rpm := 260.0
## Добавка дрожи на резонансе, миллиметры.
@export var resonance_mm := 1.5
## Частота дрожи на стирке и на полном отжиме, Гц.
@export var shake_hz_wash := 9.0
@export var shake_hz_spin := 16.0
## Частота «хождения» корпуса, Гц.
@export var walk_hz := 1.3

@export_group("Мелочи")
## Что стоит НА машине: едет вместе с корпусом и ещё дрожит само.
@export var riders: Array[NodePath] = []
## Что стоит рядом (полка над машиной и т. п.): дрожит само, слабее.
@export var neighbors: Array[NodePath] = []
## Дрожь мелочей на полном отжиме, миллиметры.
@export var riders_shake_mm := 0.8
@export var neighbors_shake_mm := 0.25
## Подрагивание мелочей вокруг вертикали, градусы.
@export var smalls_twist_deg := 0.4

@export_group("Камера")
## Лёгкая дрожь камеры рядом с машиной на отжиме (0 — выключено).
@export var camera_shake := 0.035
## Дальше этого расстояния от барабана до глаз (м) камера не дрожит.
@export var camera_shake_radius := 2.2
## Игрок (у него есть view_punch).
@export var player_path: NodePath

@export_group("Звук")
## Мотор стирки (луп).
@export var wash_player: AudioStreamPlayer3D
## Слив воды (луп).
@export var water_player: AudioStreamPlayer3D
## Отжим на полных оборотах (луп). На разгоне и торможении он ниже и тише — высота идёт за оборотами.
## Пустой звук у плеера — берётся звук мотора стирки.
@export var spin_player: AudioStreamPlayer3D
## Громкость каждой фазы, дБ.
@export var wash_volume_db := -6.0
@export var water_volume_db := -8.0
@export var spin_volume_db := -6.0
## На полном отжиме гул громче на столько дБ.
@export var spin_boost_db := 5.0
## Высота звука отжима в начале разгона и на полных оборотах (1 — как записано, на полных оборотах).
@export var spin_pitch_low := 0.5
@export var spin_pitch_high := 1.0
## Длина кроссфейда воды, секунды.
@export var crossfade_time := 2.5
## Комната с машиной (мировые координаты): внутри неё звук всегда открытый — открытая дверь
## или полка перед машиной звук не глушат.
@export var room_bounds := AABB(Vector3(-10.15, 8.4, -0.71), Vector3(1.45, 2.7, 2.05))

@export_group("Звук по квартире")
## Как звук доходит до ушей снаружи ванной. Он идёт не по прямой сквозь стены, а как в жизни —
## через дверные проёмы: из ванной в коридор, из коридора в комнату. Скрипт ищет самый громкий путь
## (напрямую, через один или два проёма) и ставит звук туда, откуда он на самом деле приходит:
## из коридора машину слышно со стороны двери ванной, громкость — по длине пути.
## Проёмы: рамки дверей (DoorFrame…) или вырезы в стенах без двери (арка — вычитающая коробка CSG).
## Первая — дверь ванной. Створка у рамки ищется сама — ближайшая дверь.
@export var portals: Array[NodePath] = []
## Закрытая межкомнатная дверь: на сколько дБ тише и выше какой частоты (Гц) глушит.
## Приоткрытая — пропускает почти всё: звук лезет в щель.
@export var door_db := -10.0
@export var door_cutoff_hz := 1100.0
## Стена (бетон, кирпич): сквозь неё слышно только низкий гул.
@export var wall_db := -26.0
@export var wall_cutoff_hz := 320.0
## Мебель и прочее на пути звука.
@export var prop_db := -1.5
## Поворот за угол у проёма (на 90°): тише на столько дБ, и звук становится глуше.
@export var corner_db := -5.0
@export var corner_cutoff_hz := 5000.0
## Тише этого звук не становится (дБ).
@export var floor_db := -45.0
## Эхо кафельной ванной: в самой ванной (wet_in) и за её пределами (wet_out — снаружи слышно больше
## отражённого звука, чем прямого).
@export_range(0.0, 1.0, 0.01) var reverb_wet_in := 0.1
@export_range(0.0, 1.0, 0.01) var reverb_wet_out := 0.22
@export_range(0.0, 1.0, 0.01) var reverb_room := 0.3

@export_group("Узлы модели")
## Корпус (MeshInstance3D модели): дрожит. Барабан, бельё и стекло — его дети, дрожат вместе с ним.
@export var body: Node3D
@export var drum: Node3D
@export var laundry: Node3D
## Датчик «машина в кадре». Когда машины не видно (вне кадра или за стеной), барабан, бельё и дрожь
## не считаются — играет только звук и идёт цикл. Пусто — анимация считается всегда.
@export var on_screen: VisibleOnScreenNotifier3D

const BUS := "Washer"
const OPEN_CUTOFF := 20000.0
## Точки вокруг машины для проверки «за стеной» (координаты модели: x вдоль фасада, z — вперёд от стены).
const EAR_POINTS: Array[Vector3] = [Vector3(0.32, 0.97, 0.3), Vector3(0.72, 0.5, 0.3), Vector3(0.32, 0.15, 0.58)]

var _t := 0.0                      # время внутри цикла
var _drum_angle := 0.0             # радианы
var _rpm := 0.0                    # текущие обороты (со знаком)
var _items: Array[Node3D] = []     # вещи в барабане
var _items_base: Array[Transform3D] = []
var _it_angle: PackedFloat32Array  # положение вещи на окружности (0 — как в модели, внизу)
var _it_vel: PackedFloat32Array
var _it_roll: PackedFloat32Array   # кувырок вокруг своего центра
var _it_slip: PackedFloat32Array   # сколько ещё падает
var _it_drag: PackedFloat32Array
var _it_weight: PackedFloat32Array
var _it_fall: PackedFloat32Array
var _it_ring: PackedFloat32Array   # на отжиме — сдвиг по кругу, чтобы вещи легли ровным слоем
var _noise := FastNoiseLite.new()
var _shake_phase := 0.0
var _walk_phase := 0.0
var _body_base: Transform3D
var _drum_base: Transform3D
var _riders: Array[Node3D] = []
var _riders_base: Array[Transform3D] = []
var _neighbors: Array[Node3D] = []
var _neighbors_base: Array[Transform3D] = []
var _lp: AudioEffectLowPassFilter
var _rv: AudioEffectReverb
var _ac_ready := false
var _pt_pos: Array[Vector3] = []          # центры проёмов
var _pt_thin: Array[Vector3] = []         # поперёк проёма (сквозь дверь)
var _pt_wide: Array[Vector3] = []         # вдоль проёма (по ширине)
var _pt_half: PackedFloat32Array          # половина ширины проёма
var _pt_door: Array[Node3D] = []          # створка у проёма (или null)
var _pt_rids: Array = []                  # тела створки и рамки — не считать их препятствием на своём проёме
var _pt_closed: PackedFloat32Array        # насколько закрыта створка (0…1)
var _snd_base: Array[Vector3] = []        # места плееров в модели
var _ac_db := 0.0                         # громкость пути (дБ), цель и текущая
var _ac_db_now := 0.0
var _ac_lc := log(OPEN_CUTOFF) / log(10.0) # срез частот, log10 Гц
var _ac_lc_now := log(OPEN_CUTOFF) / log(10.0)
var _ac_off := Vector3.ZERO               # откуда кажется звук (сдвиг от машины), цель и текущий
var _ac_off_now := Vector3.ZERO
var _ac_wet := 0.0
var _ac_wet_now := 0.0
var _ac_path := "прямо"
var _own: Array = []                      # тела самой машины
var _static := {}                         # отрезки между проёмами
var _cands: Array = []                    # цепочки проёмов, по которым звук может пройти
var _ac_lis := Vector3.INF                # где были уши в прошлый расчёт
var _ac_state: PackedFloat32Array         # и как стояли створки
var _pt_next := 0
var _occ := 0.0
var _occ_target := 0.0
var _ray_t := 0.0
var _cam_t := 0.0
var _player: Node
var _shown := true                 # машину видно — анимация идёт


func _ready() -> void:
	_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_noise.seed = randi()
	_noise.frequency = 1.0
	if body:
		_body_base = body.transform
	if drum:
		_drum_base = drum.transform
	if laundry:
		for c in laundry.get_children():
			if c is Node3D:
				_items.append(c)
				_items_base.append((c as Node3D).transform)
	var k := _items.size()
	for arr in ["_it_angle", "_it_vel", "_it_roll", "_it_slip", "_it_drag", "_it_weight", "_it_fall"]:
		var a := PackedFloat32Array()
		a.resize(k)
		set(arr, a)
	for i in k:
		_it_drag[i] = laundry_drag * randf_range(1.0 - laundry_spread, 1.0 + laundry_spread)
		_it_weight[i] = laundry_weight * randf_range(1.0 - laundry_spread, 1.0 + laundry_spread)
		_it_fall[i] = deg_to_rad(laundry_fall_deg) * randf_range(1.0 - laundry_spread, 1.0 + laundry_spread * 0.5)
	# места на стенке для отжима: по кругу через равные углы, каждой вещи — ближайшее к её месту в куче
	_it_ring.resize(k)
	var order := range(k)
	order.sort_custom(func(x: int, y: int) -> bool: return _base_angle(x) < _base_angle(y))
	for j in k:
		var i: int = order[j]
		var target := -PI + (j + 0.5) * TAU / k
		_it_ring[i] = wrapf(target - _base_angle(i), -PI, PI)
	for p: NodePath in riders:
		var n := get_node_or_null(p) as Node3D
		if n:
			_riders.append(n)
			_riders_base.append(n.global_transform)
	for p: NodePath in neighbors:
		var n := get_node_or_null(p) as Node3D
		if n:
			_neighbors.append(n)
			_neighbors_base.append(n.global_transform)
	_player = get_node_or_null(player_path)
	if random_start:
		_t = randf() * _total()
		_drum_angle = randf() * TAU
	_ensure_bus()
	if spin_player and spin_player.stream == null and wash_player:
		spin_player.stream = wash_player.stream
	for p: AudioStreamPlayer3D in [wash_player, water_player, spin_player]:
		_snd_base.append(global_transform.affine_inverse() * p.global_position if p else Vector3.ZERO)
		if p and p.stream:
			p.bus = BUS
			p.volume_db = -80.0
			p.play(randf() * p.stream.get_length())   # каждый луп — со случайного места
	# бельё сразу в «установившемся» положении, без рывка в первые секунды
	_rpm = _rpm_at(_t)
	for i in 180:
		_step_laundry(1.0 / 60.0)


func _process(delta: float) -> void:
	_t = fmod(_t + delta, _total())
	_rpm = _rpm_at(_t)
	_drum_angle = fmod(_drum_angle + _rpm / 60.0 * TAU * delta, TAU)
	_sound(delta)
	_camera(delta)
	# машину не видно (вне кадра или за стеной) — двигать нечего, только звук и цикл
	var shown := (on_screen == null or on_screen.is_on_screen()) and _occ_target < 1.0
	if shown != _shown:
		_shown = shown
		if shown:
			for i in 60:                                  # бельё — сразу в положение под нынешние обороты
				_step_laundry(1.0 / 60.0)
		else:
			_rest()
	if not shown:
		return
	var sub := 4
	for i in sub:
		_step_laundry(delta / sub)
	if drum:
		drum.transform = _drum_base * Transform3D(Basis(Vector3.BACK, -_drum_angle), Vector3.ZERO)
	# на отжиме вещи расходятся по стенке (0 — куча внизу, 1 — ровный слой по кругу)
	var spread := smoothstep(laundry_stick_rpm, laundry_stick_rpm * 3.0, absf(_rpm))
	for i in _items.size():
		var b := _items_base[i]
		var o := b.origin
		var r := Vector2(o.x, o.y).length()
		if r > 0.001:
			var k := lerpf(r, laundry_wall_radius, spread) / r
			o = Vector3(o.x * k, o.y * k, o.z)
		var turn := Transform3D(Basis(Vector3.BACK, -_it_angle[i] + _it_ring[i] * spread), Vector3.ZERO)
		_items[i].transform = turn * Transform3D(b.basis * Basis(Vector3.BACK, _it_roll[i]), o)
	_shake(delta)


## Корпус и мелочи — точно на исходные места (машину перестало быть видно).
func _rest() -> void:
	if body:
		body.transform = _body_base
	for i in _riders.size():
		_riders[i].global_transform = _riders_base[i]
	for i in _neighbors.size():
		_neighbors[i].global_transform = _neighbors_base[i]


# ---------------------------------------------------------------- цикл

func _total() -> float:
	return maxf(wash_time + water_time + spin_time, 1.0)


func _phase() -> Phase:
	if _t < wash_time:
		return Phase.WASH
	if _t < wash_time + water_time:
		return Phase.WATER
	return Phase.SPIN


## Обороты барабана в момент цикла t (со знаком: + по часовой, если смотреть на люк).
func _rpm_at(t: float) -> float:
	if t < wash_time:
		var period := maxf(wash_turn_time + wash_pause_time, 0.1)
		var k := floori(t / period)
		var u := t - k * period
		var dir := 1.0 if k % 2 == 0 else -1.0
		if u >= wash_turn_time:
			return 0.0
		var env := minf(_ease(u / wash_ramp), _ease((wash_turn_time - u) / wash_ramp))
		env = minf(env, _ease((wash_time - t) / wash_ramp))       # к концу стирки барабан успевает остановиться
		return dir * wash_rpm * env
	t -= wash_time
	if t < water_time:
		# покачивание: угол = A·sin(2πt/P) → обороты = производная угла
		var w := TAU / maxf(water_rock_period, 0.1)
		var env := minf(_ease(t / 1.0), _ease((water_time - t) / 1.0))
		return deg_to_rad(water_rock_deg) * w * cos(w * t) * env * 60.0 / TAU
	t -= water_time
	var up := _ease(t / maxf(spin_ramp_up, 0.1))
	var down := _ease((spin_time - t) / maxf(spin_ramp_down, 0.1))
	return spin_rpm * minf(up, down)


## Где вещь лежит в куче (угол вокруг оси барабана, 0 — низ).
func _base_angle(i: int) -> float:
	var o := _items_base[i].origin
	return atan2(o.x, -o.y)


func _ease(x: float) -> float:
	return smoothstep(0.0, 1.0, clampf(x, 0.0, 1.0))


func _step_laundry(dt: float) -> void:
	var w := _rpm / 60.0 * TAU
	var stuck := absf(_rpm) > laundry_stick_rpm
	for i in _items.size():
		var th := _it_angle[i]
		var v := _it_vel[i]
		# поднялась выше своего порога — срывается и падает, пока не пролетит вниз
		if not stuck and _it_slip[i] <= 0.0 and absf(wrapf(th, -PI, PI)) > _it_fall[i]:
			_it_slip[i] = laundry_fall_time
		var drag := _it_drag[i]
		if _it_slip[i] > 0.0:
			_it_slip[i] -= dt
			drag = 1.5                                # почти не цепляется: падает
		var acc := drag * (w - v) - _it_weight[i] * sin(th)
		v += acc * dt
		th += v * dt
		if absf(th) > TAU:
			th = fmod(th, TAU)
		_it_vel[i] = v
		_it_angle[i] = th
		_it_roll[i] = fmod(_it_roll[i] + (v - w) * laundry_roll * dt, TAU)


# ---------------------------------------------------------------- дрожь

func _shake(delta: float) -> void:
	var a := absf(_rpm)
	var wash_k := minf(a / maxf(wash_rpm, 1.0), 1.0)
	var spin_k := clampf((a - wash_rpm) / maxf(spin_rpm - wash_rpm, 1.0), 0.0, 1.0)
	var res := exp(-pow((a - resonance_rpm) / (resonance_rpm * 0.35), 2.0)) if a > wash_rpm * 1.5 else 0.0
	var amp := (wash_shake_mm * wash_k + spin_shake_mm * spin_k * spin_k + resonance_mm * res) * 0.001
	var walk := spin_walk_mm * spin_k * spin_k * 0.001
	var tilt := deg_to_rad(spin_tilt_deg) * (spin_k * spin_k + res * 0.5)
	_shake_phase += delta * lerpf(shake_hz_wash, shake_hz_spin, spin_k)
	_walk_phase += delta * walk_hz
	if body:
		var off := Vector3(_n(0, _shake_phase), _n(1, _shake_phase) * 0.6, _n(2, _shake_phase)) * amp
		off += Vector3(_n(3, _walk_phase), 0.0, _n(4, _walk_phase)) * walk
		var rot := Vector3(_n(5, _shake_phase), _n(6, _walk_phase) * 0.6, _n(7, _shake_phase)) * tilt
		body.transform = _body_base * Transform3D(Basis.from_euler(rot), off)
	var body_move := Vector3.ZERO           # мелочи на крышке едут вместе с корпусом
	if body:
		body_move = global_transform.basis * (body.position - _body_base.origin)
	var sk := spin_k * spin_k + res * 0.6
	for i in _riders.size():
		_jitter(_riders[i], _riders_base[i], riders_shake_mm * sk, 10 + i * 3, body_move)
	for i in _neighbors.size():
		_jitter(_neighbors[i], _neighbors_base[i], neighbors_shake_mm * sk, 40 + i * 3, Vector3.ZERO)


func _jitter(n: Node3D, base: Transform3D, mm: float, ch: int, carry: Vector3) -> void:
	var p := _shake_phase * 1.3
	var off := Vector3(_n(ch, p), absf(_n(ch + 1, p)) * 0.5, _n(ch + 2, p)) * mm * 0.001  # подпрыгивает только вверх
	var twist := deg_to_rad(smalls_twist_deg) * (mm / maxf(riders_shake_mm, 0.001)) * _n(ch + 50, p)
	var b := Basis(Vector3.UP, twist) * base.basis
	n.global_transform = Transform3D(b, base.origin + carry + off)


func _n(ch: int, x: float) -> float:
	return _noise.get_noise_2d(x, ch * 37.0)


# ---------------------------------------------------------------- звук

func _sound(delta: float) -> void:
	var a := absf(_rpm)
	var ph := _phase()
	var motor := minf(a / maxf(wash_rpm, 1.0), 1.0)
	var wash_g := motor if ph == Phase.WASH else 0.0
	var spin_f := clampf(a / maxf(spin_rpm, 1.0), 0.0, 1.0)
	var spin_g := motor if ph == Phase.SPIN else 0.0
	# вода: плавно входит и уходит на границах фазы (перекрываясь с соседними фазами)
	var x := crossfade_time * 0.5
	var w0 := wash_time
	var w1 := wash_time + water_time
	var water_g := smoothstep(w0 - x, w0 + x, _t) * (1.0 - smoothstep(w1 - x, w1 + x, _t))
	_set_vol(wash_player, wash_volume_db, wash_g)
	_set_vol(water_player, water_volume_db, water_g)
	_set_vol(spin_player, spin_volume_db + spin_boost_db * spin_f, spin_g)
	if spin_player:
		spin_player.pitch_scale = lerpf(spin_pitch_low, spin_pitch_high, spin_f)
	# видно ли машину (для анимации и тряски камеры) и как до ушей доходит звук
	_ray_t -= delta
	if _ray_t <= 0.0:
		_ray_t = 0.12
		_occ_target = _occluded()
		_acoustics()
	_occ = move_toward(_occ, _occ_target, delta * 3.0)
	_ac_db_now = move_toward(_ac_db_now, _ac_db, delta * 24.0)      # дверь открылась — громче за ~полсекунды
	_ac_lc_now = move_toward(_ac_lc_now, _ac_lc, delta * 2.5)
	_ac_wet_now = move_toward(_ac_wet_now, _ac_wet, delta * 0.5)
	_ac_off_now = _ac_off_now.lerp(_ac_off, 1.0 - exp(-delta * 5.0))
	if _lp:
		_lp.cutoff_hz = pow(10.0, _ac_lc_now)
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index(BUS), _ac_db_now)
	if _rv:
		_rv.wet = _ac_wet_now
		_rv.dry = 1.0 - _ac_wet_now * 0.5
	var ps: Array[AudioStreamPlayer3D] = [wash_player, water_player, spin_player]
	for i in ps.size():
		if ps[i] and i < _snd_base.size():
			ps[i].global_position = global_transform * _snd_base[i] + _ac_off_now


func _set_vol(p: AudioStreamPlayer3D, db: float, gain: float) -> void:
	if p:
		p.volume_db = db + linear_to_db(maxf(gain, 0.0001))


func _ensure_bus() -> void:
	var i := AudioServer.get_bus_index(BUS)
	if i == -1:
		AudioServer.add_bus()
		i = AudioServer.bus_count - 1
		AudioServer.set_bus_name(i, BUS)
		AudioServer.set_bus_send(i, "Master")
	if AudioServer.get_bus_effect_count(i) == 0:
		var lp := AudioEffectLowPassFilter.new()
		lp.cutoff_hz = OPEN_CUTOFF
		lp.db = AudioEffectFilter.FILTER_12DB
		AudioServer.add_bus_effect(i, lp)
	_lp = AudioServer.get_bus_effect(i, 0) as AudioEffectLowPassFilter
	if AudioServer.get_bus_effect_count(i) == 1:
		var rv := AudioEffectReverb.new()
		rv.room_size = reverb_room
		rv.damping = 0.35          # кафель — отражает высокие
		rv.spread = 0.8
		rv.hipass = 0.15
		rv.predelay_msec = 12.0
		rv.wet = reverb_wet_in
		AudioServer.add_bus_effect(i, rv)
	_rv = AudioServer.get_bus_effect(i, 1) as AudioEffectReverb
	_ac_wet = reverb_wet_in
	_ac_wet_now = reverb_wet_in


func _drum_center() -> Vector3:
	return drum.global_position if drum else global_position + Vector3.UP * 0.4


## Насколько машина «за стеной» (0…1): лучи от ушей к трём точкам снаружи корпуса — над крышкой, сбоку,
## спереди внизу. Глухо полностью, только если закрыты все три. В самой комнате — всегда открыто (room_bounds).
func _occluded() -> float:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return 0.0
	if room_bounds.has_point(cam.global_position):
		return 0.0
	var space := get_world_3d().direct_space_state
	var blocked := 0
	for p: Vector3 in EAR_POINTS:
		var to := global_transform * p
		var q := PhysicsRayQueryParameters3D.create(cam.global_position, to)
		q.collide_with_areas = false
		if _player is CollisionObject3D:
			q.exclude = [(_player as CollisionObject3D).get_rid()]
		var hit := space.intersect_ray(q)
		if not hit.is_empty() and (hit["position"] as Vector3).distance_to(to) > 0.12:
			blocked += 1
	return float(blocked) / EAR_POINTS.size()


# ---------------------------------------------------------------- звук по квартире

## Проёмы и их створки — один раз, когда двери уже сделали себе коллизию.
func _setup_portals() -> void:
	_ac_ready = true
	var doors: Array[Node3D] = []
	for n: Node in get_tree().current_scene.find_children("*", "Node3D", true, false):
		if n.get("closed_yaw") != null and n.has_method("interact"):
			doors.append(n as Node3D)
	for p: NodePath in portals:
		var f := get_node_or_null(p) as Node3D
		if f == null:
			continue
		var box := AABB()
		var first := true
		if f is CSGShape3D:                # проём без двери — вырез в стене (арка)
			box = f.global_transform * (f as CSGShape3D).get_aabb()
			first = false
		for m: MeshInstance3D in f.find_children("*", "MeshInstance3D", true, false):
			var a := m.global_transform * m.get_aabb()
			box = a if first else box.merge(a)
			first = false
		if first:
			continue
		var c := box.get_center()
		c.y = minf(c.y, box.position.y + 1.1)   # на высоте головы-пояса, не под самым верхом арки
		var thin := Vector3.RIGHT if box.size.x < box.size.z else Vector3.BACK
		_pt_pos.append(c)
		_pt_thin.append(thin)
		_pt_wide.append(Vector3.BACK if thin == Vector3.RIGHT else Vector3.RIGHT)
		_pt_half.append(maxf(box.size.x, box.size.z) * 0.5 - 0.1)
		var best: Node3D = null
		var bd := 0.0 if f is CSGShape3D else 1.2
		for d: Node3D in doors:
			var dd := Vector2(d.global_position.x - c.x, d.global_position.z - c.z).length()
			if dd < bd:
				bd = dd
				best = d
		_pt_door.append(best)
		var rids: Array = []
		for o: Node in f.find_children("*", "CollisionObject3D", true, false):
			rids.append((o as CollisionObject3D).get_rid())
		if best:
			for o: Node in best.find_children("*", "CollisionObject3D", true, false):
				rids.append((o as CollisionObject3D).get_rid())
		_pt_rids.append(rids)
	_pt_closed.resize(_pt_pos.size())
	var space := get_world_3d().direct_space_state
	for i in _pt_pos.size():
		_pt_closed[i] = _portal_closed(space, i)


## Насколько закрыта створка проёма i: три луча поперёк проёма — у петель, посередине, у ручки.
func _portal_closed(space: PhysicsDirectSpaceState3D, i: int) -> float:
	var d := _pt_door[i]
	if d == null:
		return 0.0
	var blocked := 0
	for k: float in [-0.75, 0.0, 0.75]:
		var c := _pt_pos[i] + _pt_wide[i] * _pt_half[i] * k
		var q := PhysicsRayQueryParameters3D.create(c - _pt_thin[i] * 0.3, c + _pt_thin[i] * 0.3)
		q.collide_with_areas = false
		var hit := space.intersect_ray(q)
		if not hit.is_empty() and _door_of(hit["collider"]) == d:
			blocked += 1
	return blocked / 3.0


func _door_of(o: Object) -> Node:
	var n := o as Node
	for i in 4:
		if n == null:
			return null
		if n.get("closed_yaw") != null:
			return n
		n = n.get_parent()
	return null


## Что звук встречает на отрезке a→b: [потеря дБ, срез Гц, препятствий]. Тела из skip не считаются.
func _segment(space: PhysicsDirectSpaceState3D, a: Vector3, b: Vector3, skip: Array) -> Array:
	var db := 0.0
	var cut := OPEN_CUTOFF
	var n := 0
	var ex: Array[RID] = []
	for r: RID in skip:
		ex.append(r)
	if _player is CollisionObject3D:
		ex.append((_player as CollisionObject3D).get_rid())
	for i in 6:
		var q := PhysicsRayQueryParameters3D.create(a, b)
		q.collide_with_areas = false
		q.exclude = ex
		var hit := space.intersect_ray(q)
		if hit.is_empty():
			break
		var col: Object = hit["collider"]
		ex.append(hit["rid"])
		if (hit["position"] as Vector3).distance_to(b) < 0.08:
			continue
		if _door_of(col) != null:
			db += door_db
			cut = minf(cut, door_cutoff_hz)
		elif col is CSGShape3D or (col is Node and String((col as Node).get_path()).contains("/Structure/")):
			db += wall_db
			cut = minf(cut, wall_cutoff_hz)
		else:
			db += prop_db
			cut = minf(cut, 9000.0)
		n += 1
		if db <= wall_db * 2.0:
			break                      # две стены — дальше считать незачем, этот путь всё равно не громкий
	return [db, cut, n]


## Самый громкий путь звука от машины до ушей: напрямую сквозь стены или через проёмы — дверь ванной
## и ещё до двух проёмов дальше (арка коридора, дверь комнаты или кухни, входная дверь).
func _acoustics() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var lis := cam.global_position
	var src := _drum_center()
	if room_bounds.has_point(lis) or portals.is_empty():
		_ac_db = 0.0
		_ac_lc = log(OPEN_CUTOFF) / log(10.0)
		_ac_off = Vector3.ZERO
		_ac_wet = reverb_wet_in
		_ac_path = "в ванной"
		_ac_lis = Vector3.INF
		return
	if not _ac_ready:
		_setup_portals()
	var space := get_world_3d().direct_space_state
	var n := _pt_pos.size()
	# створки: по две за раз (двери двигаются ~секунду, этого хватает)
	for k in 2:
		_pt_next = (_pt_next + 1) % n
		_pt_closed[_pt_next] = _portal_closed(space, _pt_next)
	# стоим на месте и двери не двигались — путь тот же
	var state := _pt_closed.duplicate()
	if lis.distance_to(_ac_lis) < 0.05 and state == _ac_state:
		return
	_ac_lis = lis
	_ac_state = state
	if _own.is_empty():
		for r: RID in _own_rids():
			_own.append(r)
	var own := _own
	var best := _path_eval([src, lis], [_segment(space, src, lis, own)], [])
	best.append("сквозь стены")
	if n == 0:
		_apply_path(best, src, lis)
		return
	if _cands.is_empty():
		_build_cands(space)
	var s0 := _segment(space, src, _pt_pos[0], own + _pt_rids[0])   # машина дрожит — считаем заново
	# от каждого проёма до ушей — один раз за проверку
	var lseg: Array = []
	lseg.resize(n)
	for ports: Array in _cands:
		var last: int = ports[ports.size() - 1]
		if lseg[last] == null:
			lseg[last] = _segment(space, _pt_pos[last], lis, _pt_rids[last])
		var pts: Array = [src]
		var segs: Array = [s0]
		for k in ports.size():
			pts.append(_pt_pos[ports[k]])
			if k > 0:
				segs.append(_static["%d-%d" % [mini(ports[k - 1], ports[k]), maxi(ports[k - 1], ports[k])]])
		pts.append(lis)
		segs.append(lseg[last])
		var c := _path_eval(pts, segs, ports)
		if c[3] > best[3]:
			var names: Array[String] = []
			for p: int in ports:
				names.append(String(portals[p]).get_file())
			c.append(" → ".join(names))
			best = c
	_apply_path(best, src, lis)


## Какими цепочками проёмов звук вообще может пройти: дверь ванной, потом до двух проёмов, между которыми
## нет стены. Стены не двигаются — считается один раз (створки учитываются отдельно, каждый раз).
func _build_cands(space: PhysicsDirectSpaceState3D) -> void:
	var n := _pt_pos.size()
	for a in n:
		for b in range(a + 1, n):
			_static["%d-%d" % [a, b]] = _segment(space, _pt_pos[a], _pt_pos[b], _pt_rids[a] + _pt_rids[b])
	_cands.append([0])
	for i in range(1, n):
		if _static["0-%d" % i][0] <= wall_db * 0.5:
			continue
		_cands.append([0, i])
		for j in range(1, n):
			if j != i and _static["%d-%d" % [mini(i, j), maxi(i, j)]][0] > wall_db * 0.5:
				_cands.append([0, i, j])


## Путь по точкам pts с готовыми отрезками segs, через проёмы ports.
## Ответ: [потеря дБ, срез Гц, длина, оценка громкости у ушей, направление последнего отрезка].
func _path_eval(pts: Array, segs: Array, ports: Array) -> Array:
	var db := 0.0
	var cut := OPEN_CUTOFF
	var length := 0.0
	var walls := 0.0                  # сколько преград (каждая следующая глушит высокие ещё сильнее)
	for k in segs.size():
		db += segs[k][0]
		cut = minf(cut, segs[k][1])
		walls += segs[k][2]
		length += (pts[k] as Vector3).distance_to(pts[k + 1])
	# проёмы: створка (по тому, насколько закрыта) и поворот за угол
	for m in ports.size():
		var i: int = ports[m]
		var f := _pt_closed[i]
		db += door_db * f * f
		cut = minf(cut, exp(lerpf(log(OPEN_CUTOFF), log(door_cutoff_hz), f * f)))
		walls += f * f
		var a: Vector3 = pts[m + 1] - pts[m]
		var b: Vector3 = pts[m + 2] - pts[m + 1]
		var turn := clampf(rad_to_deg(a.angle_to(b)) / 90.0, 0.0, 1.5)
		db += corner_db * turn
		cut = minf(cut, exp(lerpf(log(OPEN_CUTOFF), log(corner_cutoff_hz), minf(turn, 1.0))))
	if walls > 1.0:
		cut *= pow(0.7, walls - 1.0)
	var unit := wash_player.unit_size if wash_player else 2.5
	var heard := db - 20.0 * log(maxf(length, unit) / unit) / log(10.0)
	var last: Vector3 = (pts[pts.size() - 2] as Vector3) - (pts[pts.size() - 1] as Vector3)
	return [db, cut, length, heard, last.normalized()]


func _apply_path(best: Array, src: Vector3, lis: Vector3) -> void:
	_ac_db = maxf(best[0], floor_db)
	_ac_lc = log(clampf(best[1], 120.0, OPEN_CUTOFF)) / log(10.0)
	# звук приходит оттуда, откуда идёт последний отрезок пути, с расстояния = длине пути
	var apparent: Vector3 = lis + (best[4] as Vector3) * (best[2] as float)
	_ac_off = apparent - src
	_ac_wet = reverb_wet_out
	_ac_path = best[5]


func _own_rids() -> Array[RID]:
	var r: Array[RID] = []
	for o: Node in find_children("*", "CollisionObject3D", true, false):
		r.append((o as CollisionObject3D).get_rid())
	return r


# ---------------------------------------------------------------- камера

func _camera(delta: float) -> void:
	if camera_shake <= 0.0 or _player == null or not _player.has_method("view_punch"):
		return
	var spin_k := clampf((absf(_rpm) - wash_rpm) / maxf(spin_rpm - wash_rpm, 1.0), 0.0, 1.0)
	if spin_k < 0.05 or _occ > 0.5:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var d := cam.global_position.distance_to(_drum_center())
	var k := spin_k * spin_k * clampf(1.0 - d / camera_shake_radius, 0.0, 1.0)
	if k <= 0.0:
		return
	_cam_t -= delta
	if _cam_t > 0.0:
		return
	_cam_t = 0.06
	var s := camera_shake * k
	_player.view_punch(randf_range(-s, s), randf_range(-s, s) * 0.5, randf_range(-s, s), true)
