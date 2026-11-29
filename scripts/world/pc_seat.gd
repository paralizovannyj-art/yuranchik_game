## Комп Юрчика: сесть в игровое кресло и работать за монитором.
## Наводишься на кресло, стол, монитор или системник — прицел расширяется, E — Юрчик подходит к креслу
## и садится: кресло подъезжает к столу, взгляд опускается на высоту глаз сидя (seat_eye) и уходит к монитору.
## Анимаций тела нет — двигаются только камера и кресло.
## Сев, Юрчик сам решает, что дальше (SEATED_LOOK): мышь крутит голову — влево-вправо до look_yaw_limit от
## монитора, тело и кресло на месте; прицел и E работают, как стоя, но только на то, до чего дотянется рука.
##   • системник (PowerUse, пока комп выключен) — щелчок кнопки, комп включается;
##   • монитор (MonitorUse, пока комп включён) — взгляд уезжает к монитору (MONITOR): экран почти
##     во весь кадр, но это всё ещё монитор в комнате — рамка, блик, шум.
## В MONITOR мышь двигает курсор внутри экрана, клики и клавиши уходят в «компьютер» (SubViewport с рабочим
## столом). Мышка на столе ездит по коврику за курсором.
## Esc (или B на геймпаде) — шаг назад: из монитора — отъехать и снова смотреть вокруг, из осмотра — встать.
## Меню паузы в кресле не открывается. Кресло остаётся отодвинутым и повёрнутым боком.
class_name PcSeat
extends Node3D

signal powered_on          ## комп включился (Юрчик нажал кнопку на системнике)
signal sat_down            ## сел в кресло — смотрит вокруг, не в монитор
signal monitor_entered     ## взгляд доехал до монитора — мышь и клавиши у компа
signal monitor_exited      ## отъехал от монитора — снова смотрит вокруг
signal stood_up            ## встал с кресла
signal powered_off         ## Windows завершила работу, экран погас

@export var use: Interactable                        ## «Сесть за компьютер» (кресло, стол, монитор, системник)
## сидя: «Включить компьютер», пока комп выключен. Системник целиком под столешницей — из кресла его почти
## не видно, поэтому прицел у узла — брусок aim_size по передней кромке стола прямо над ним.
@export var power_use: Interactable
@export var monitor_use: Interactable                ## сидя: «Работать» (монитор), пока комп включён
@export var chair: Node3D                            ## игровое кресло — подъезжает к столу, когда садится
@export var screen_mesh := "PCScreen_nocol"          ## плоскость экрана в модели монитора (UV 0..1 на весь экран)
@export var speaker_nodes: PackedStringArray = ["SpeakerLeft", "SpeakerRight"]   ## колонки на столе (левая, правая)
@export var glow_meshes: PackedStringArray = ["PcTowerGlow_nocol", "MonitorLed_nocol"]   ## светятся, только пока комп включён: окно и кнопка системника, диод монитора
@export var mouse_mesh := "Mouse_nocol"              ## мышка на столе — ездит вместе с рукой
@export var mouse_travel := Vector2(0.045, 0.03)      ## м — сколько ездит мышка по коврику от середины
@export var desktop_scene: PackedScene               ## что показывает комп (рабочий стол)
@export var screen_size := Vector2i(1280, 1024)      ## разрешение экрана компа (матрица 5:4, 17")
@export var ui_size := Vector2(1024, 820)            ## Windows на 125 %: в этих «логических» пикселях живёт рабочий стол
@export var view_fov := 34.0                          ## угол обзора, когда смотришь в монитор (экран почти во весь кадр)
@export var cursor_speed := 1.0                       ## скорость курсора относительно мыши
@export_group("Посадка (пространство SitSpot)")
@export var chair_in := Vector4(0.0, 0.0, 0.07, -0.0698)   ## кресло задвинуто под стол: x, y, z, поворот (рад)
@export var chair_seated := Vector4(0.0, 0.0, 0.35, 0.0)   ## кресло, когда Юрчик сидит
@export var chair_away := Vector4(0.0, 0.0, 0.65, 1.5708)  ## кресло, когда встал: откачено и повёрнуто боком
@export var stand_spot := Vector4(-0.35, 0.0, 0.65, 0.0)   ## где стоит перед тем, как сесть, и куда встаёт
@export var seat_eye := Vector3(-0.03, 1.3, 0.09)          ## глаза сидя
@export var monitor_look := Vector3(0.02, 1.03, -0.5)      ## куда смотрит сев (середина монитора)
@export_group("Время, с")
@export var walk_speed := 1.3                         ## м/с — подходит к креслу
@export var turn_speed := 110.0                       ## °/с — разворачивается тело и взгляд (в среднем; пик ~2×)
@export var sit_time := 1.1                           ## садится / встаёт
@export var zoom_in := 1.0                            ## взгляд к монитору
@export var zoom_out := 0.7
@export_group("Осмотр в кресле")
@export var look_yaw_limit := 100.0                   ## ° — насколько можно повернуть голову влево и вправо от монитора
@export var look_pitch_min := -70.0                   ## ° — вниз (системник под столом)
@export var look_pitch_max := 50.0                    ## ° — вверх
@export var look_reach := 1.1                         ## м — до чего дотягивается рука со стула (по лучу взгляда от глаз)

enum State { IDLE, WALKING, SITTING_DOWN, SEATED_LOOK, POWERING, ZOOMING_IN, MONITOR, ZOOMING_OUT, STANDING_UP }

@onready var sit_spot: Marker3D = $SitSpot            ## «место у компа»: в нём узел игрока, пока сидит (смотрит вдоль −Z)
@onready var screen_view: Marker3D = $ScreenView      ## откуда камера смотрит в монитор

var powered := false
var state := State.IDLE
var seated := false            ## в кресле (в том числе пока садится и встаёт)
var active := false            ## смотрит в монитор, мышь — курсор компа (State.MONITOR)
var viewport: SubViewport
var cursor := Vector2.ZERO     ## курсор в логических пикселях рабочего стола (ui_size)
var _player: Player
var _mat: ShaderMaterial
var _desktop: Control
var _pointer: Control
var _speaker_pos := Vector3.ZERO   ## откуда звучит Windows (колонки у монитора)
var _keys_pos := Vector3.ZERO      ## клавиатура и мышь
var speakers: PcSpeakers           ## весь звук компа — из колонок на столе
var _glow: Array[Node3D] = []      ## подсветка системника и диод монитора
var _chair_at := Vector4.ZERO      ## где сейчас кресло (пространство SitSpot)
var _mouse: Node3D                 ## мышка на столе
var _mouse_home := Vector3.ZERO    ## где она лежит (глобально)
var _look_center := Vector2.ZERO   ## углы взгляда на монитор, когда сел, — середина осмотра
## куда отходит, когда встал: за откаченное кресло, лицом в комнату (x, y, z, поворот; пространство SitSpot).
## Между креслом, столом и кроватью капсуле игрока места нет — там его выталкивало бы на кровать.
const EXIT_SPOT := Vector4(-0.2, 0.0, 1.4, PI)


func _ready() -> void:
	_build_screen()
	_place_chair(chair_in)
	if use:
		use.interacted.connect(sit)
	if power_use:
		power_use.interacted.connect(_on_power_use)
	if monitor_use:
		monitor_use.interacted.connect(_on_monitor_use)
	_update_uses()


static func _v(a: Vector4) -> Vector3:
	return Vector3(a.x, a.y, a.z)


## Кресло — в точку c (пространство SitSpot: x, y, z, поворот).
func _place_chair(c: Vector4) -> void:
	_chair_at = c
	if chair:
		chair.global_transform = sit_spot.global_transform * Transform3D(Basis(Vector3.UP, c.w), _v(c))


## Повернуть взгляд игрока на точку в мире.
func _look_at(p: Player, at: Vector3) -> void:
	var a := _angles_to(p, at)
	p.look_at_angles(a.x, a.y)


## Углы взгляда (поворот, наклон) из глаз игрока на точку в мире.
static func _angles_to(p: Player, at: Vector3) -> Vector2:
	var d := at - p.eye_point()
	return Vector2(atan2(-d.x, -d.z), atan2(d.y, Vector2(d.x, d.z).length()))


## Твин в такте физики: камера игрока считается там же, поэтому при просадке кадров шаги не рвутся.
func _tween() -> Tween:
	return create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)


## Плавный шаг 0→1: скорость и ускорение на концах — ноль (без толчка на старте и в конце).
static func _smoother(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


## Плавно перевести взгляд на углы (рад) за dur секунд. Сглаживание камеры у игрока почти мгновенное,
## поэтому резкая смена цели — это рывок; ведём цель сами.
func _ease_look(p: Player, yaw: float, pitch: float, dur: float) -> void:
	var y0 := p.cam_yaw
	var p0 := p.cam_pitch
	var tw := _tween()
	tw.tween_method(func(u: float) -> void:
		var e := _smoother(u)
		p.look_at_angles(lerp_angle(y0, yaw, e), lerpf(p0, pitch, e)), 0.0, 1.0, dur)
	await tw.finished


## Подойти шагом в точку (пространство SitSpot) и повернуться; взгляд плавно переходит на look_pt
## (точка в пространстве SitSpot) или вперёд, куда идёт.
func _walk_to(p: Player, spot_pt: Vector4, look_pt: Variant = null) -> void:
	var spot := sit_spot.global_transform
	var target := spot * _v(spot_pt)
	target.y = spot.origin.y
	var yaw := spot.basis.get_euler().y + spot_pt.w
	var from := p.global_position
	var yaw0 := p.seat_yaw
	var dist := Vector2(target.x - from.x, target.z - from.z).length()
	# сколько идти — и по расстоянию, и по развороту: на 180° на месте за полсекунды взгляд крутится рывком
	var cam0 := Vector2(p.cam_yaw, p.cam_pitch)
	var aim_end := _angles_to(p, spot * (look_pt as Vector3)) if look_pt != null else Vector2(yaw, -0.1)
	var turn := maxf(absf(angle_difference(yaw0, yaw)), absf(angle_difference(cam0.x, aim_end.x)))
	var dur := clampf(maxf(dist / walk_speed, turn / deg_to_rad(turn_speed)), 0.5, 3.0)
	var tw := _tween()
	tw.tween_method(func(u: float) -> void:
		var e := _smoother(u)
		p.global_position = from.lerp(target, e)
		p.seat_yaw = lerp_angle(yaw0, yaw, _smoother(minf(u * 1.15, 1.0)))
		p.seat_walk = dist / dur * 30.0 * u * u * (1.0 - u) * (1.0 - u)   # скорость на кривой — для шагов
		var aim := _angles_to(p, spot * (look_pt as Vector3)) if look_pt != null else Vector2(p.seat_yaw, -0.1)
		var k := _smoother(minf(u * 1.15, 1.0))
		p.look_at_angles(lerp_angle(cam0.x, aim.x, k), lerpf(cam0.y, aim.y, k)), 0.0, 1.0, dur)
	await tw.finished
	p.seat_walk = 0.0


## Сесть (down = true) или встать: за sit_time кресло едет из одной точки в другую, игрок — с места
## stand_spot в SitSpot (или обратно), глаза — к seat_eye (или обратно на высоту стоя).
func _move_seat(p: Player, down: bool) -> void:
	var spot := sit_spot.global_transform
	var stand_pos := spot * _v(stand_spot)
	stand_pos.y = spot.origin.y
	var c0 := _chair_at
	var c1 := chair_seated if down else chair_away
	var p0 := p.global_position
	var p1 := spot.origin if down else stand_pos
	var yaw0 := p.seat_yaw
	var yaw1 := spot.basis.get_euler().y + (0.0 if down else stand_spot.w)
	p.seat_eye = spot * seat_eye
	Game.sfx("chair_roll", chair.global_position + Vector3.UP * 0.3 if chair else global_position, -7.0, 0.08)
	var tw := _tween()
	tw.tween_method(func(u: float) -> void:
		var e := _smoother(u)
		_place_chair(Vector4(lerpf(c0.x, c1.x, e), lerpf(c0.y, c1.y, e), lerpf(c0.z, c1.z, e), lerp_angle(c0.w, c1.w, e)))
		p.global_position = p0.lerp(p1, e)
		p.seat_yaw = lerp_angle(yaw0, yaw1, e)
		p.seat_eye_blend = e if down else 1.0 - e, 0.0, 1.0, sit_time)
	if down:
		tw.parallel().tween_callback(func() -> void:
			Game.sfx("chair_sit", chair.global_position + Vector3.UP * 0.3 if chair else global_position, -4.0, 0.08)
			).set_delay(sit_time * 0.6)
	await tw.finished


## Мышка на столе — там же на коврике, где курсор на экране (u: −1..1; вверх по экрану — мышь от себя).
func _move_mouse(u: Vector2) -> void:
	if _mouse == null:
		return
	u = u.clamp(-Vector2.ONE, Vector2.ONE)
	var off := Vector3(u.x * mouse_travel.x, 0.0, -u.y * mouse_travel.y)
	_mouse.global_position = _mouse_home + sit_spot.global_basis * off


## Экран: SubViewport с рабочим столом → текстура на плоскости экрана монитора.
func _build_screen() -> void:
	viewport = SubViewport.new()
	viewport.name = "Screen"
	viewport.size = screen_size
	viewport.disable_3d = true
	viewport.transparent_bg = false
	viewport.gui_embed_subwindows = true
	viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED   # пока комп выключен
	viewport.size_2d_override = Vector2i(ui_size)                      # всё 2D растягивается на весь экран
	viewport.size_2d_override_stretch = true
	viewport.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR
	add_child(viewport)
	_pointer = PcCursor.new()
	_pointer.name = "Cursor"
	if desktop_scene:
		_desktop = desktop_scene.instantiate() as Control
		viewport.add_child(_desktop)
		if "cursor" in _desktop:
			_desktop.set("cursor", _pointer)
		if _desktop.has_signal("sound"):
			_desktop.connect("sound", _on_pc_sound)
		if _desktop.has_signal("shut_down"):
			_desktop.connect("shut_down", power_off)
	viewport.add_child(_pointer)
	cursor = ui_size * 0.5
	_pointer.position = cursor
	var root: Node = owner if owner else get_parent()
	for gname: String in glow_meshes:
		var gn := root.find_child(gname, true, false) as Node3D
		if gn:
			gn.visible = false
			_glow.append(gn)
	var mi := root.find_child(screen_mesh, true, false) as MeshInstance3D
	if mi == null:
		push_warning("pc_seat: нет экрана %s" % screen_mesh)
		return
	_speaker_pos = mi.global_position
	var kb := root.find_child("Keyboard_nocol", true, false) as Node3D
	_keys_pos = kb.global_position if kb else _speaker_pos
	_mouse = root.find_child(mouse_mesh, true, false) as Node3D
	if _mouse:
		_mouse_home = _mouse.global_position
	var sl := root.find_child(speaker_nodes[0], true, false) as Node3D
	var sr := root.find_child(speaker_nodes[1], true, false) as Node3D
	speakers = PcSpeakers.new()
	speakers.name = "Speakers"
	add_child(speakers)
	speakers.setup(_center(sl) if sl else _speaker_pos + Vector3.LEFT * 0.35,
			_center(sr) if sr else _speaker_pos + Vector3.RIGHT * 0.35)
	if _desktop and "speakers" in _desktop:
		_desktop.set("speakers", speakers)
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://shaders/pc_screen.gdshader")
	_mat.set_shader_parameter("screen_tex", viewport.get_texture())
	_mat.set_shader_parameter("power", 0.0)
	mi.set_surface_override_material(0, _mat)


## Включить комп: экран разгорается за dur секунд.
func power_on(dur := 1.2) -> void:
	if powered:
		return
	powered = true
	_set_glow(true)
	_update_uses()
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if _mat:
		create_tween().tween_method(func(v: float) -> void: _mat.set_shader_parameter("power", v), 0.0, 1.0, dur)
	if _desktop and _desktop.has_method("boot"):
		_desktop.call("boot")
	powered_on.emit()


## Windows выключилась: экран гаснет, в следующий раз Юрчик снова нажмёт кнопку.
func power_off(dur := 0.6) -> void:
	if not powered:
		return
	powered = false
	_set_glow(false)
	if state == State.MONITOR:
		exit_monitor()                               # Windows выключилась — отъезжает, системник снова под рукой
	_update_uses()
	if _mat:
		var tw := create_tween()
		tw.tween_method(func(v: float) -> void: _mat.set_shader_parameter("power", v), 1.0, 0.0, dur)
		tw.tween_callback(func() -> void:
			if not powered:
				viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED)
	powered_off.emit()


func _set_glow(on: bool) -> void:
	for gn: Node3D in _glow:
		gn.visible = on


func _on_pc_sound(sound_name: String) -> void:
	if speakers:
		speakers.play(Game.stream("win7_" + sound_name), -3.0)
	else:
		Game.sfx("win7_" + sound_name, _speaker_pos, -7.0, 0.0)


## Середина модели (где динамик), а не её начало координат на столе.
static func _center(n: Node3D) -> Vector3:
	var box := AABB()
	var first := true
	for m: Node in n.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		var b := mi.global_transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return n.global_position if first else box.get_center()


## В кресле, в переходе (подходит, садится, жмёт кнопку, едет к монитору и обратно, встаёт): ничего нового не начать.
func _is_busy() -> bool:
	return state != State.IDLE and state != State.SEATED_LOOK and state != State.MONITOR


## Системник и монитор отзываются на прицел только в осмотре: системник — пока комп выключен, монитор — включён.
func _update_uses() -> void:
	if power_use:
		power_use.enabled = state == State.SEATED_LOOK and not powered
	if monitor_use:
		monitor_use.enabled = state == State.SEATED_LOOK and powered


## Сидит и смотрит вокруг: голова крутится от монитора, тело и кресло на месте.
func _enter_look() -> void:
	state = State.SEATED_LOOK
	_player.set_seat_look(true, _look_center, deg_to_rad(look_yaw_limit),
			deg_to_rad(look_pitch_min), deg_to_rad(look_pitch_max), look_reach)
	_update_uses()


func _leave_look(next: State) -> void:
	state = next
	_player.set_seat_look(false)
	_update_uses()


## Сесть: подойти к креслу, кресло подъезжает к столу, глаза опускаются. Дальше — осмотр (SEATED_LOOK):
## комп сам не включается, и взгляд к монитору не уезжает.
func sit(p: Player) -> void:
	if state != State.IDLE or p.seated:
		return
	state = State.WALKING
	seated = true
	_player = p
	if use:
		use.enabled = false
	p.set_seated(true)
	await _walk_to(p, stand_spot, monitor_look)
	state = State.SITTING_DOWN
	var spot := sit_spot.global_transform
	_ease_look(p, _angles_to(p, spot * monitor_look).x, _angles_to(p, spot * monitor_look).y, sit_time)
	await _move_seat(p, true)
	# середина осмотра — монитор (глаза уже на высоте сидя)
	_look_center = _angles_to(p, spot * monitor_look)
	await _ease_look(p, _look_center.x, _look_center.y, 0.2)
	_enter_look()
	sat_down.emit()


## E на системнике: тянется к кнопке питания, комп включается, взгляд возвращается на середину (монитор).
func _on_power_use(_p: Player) -> void:
	if state != State.SEATED_LOOK or powered:
		return
	_leave_look(State.POWERING)
	Game.sfx("click", _glow[0].global_position if not _glow.is_empty() else global_position)
	power_on()
	await get_tree().create_timer(0.3).timeout
	_enter_look()


## E на мониторе: работать за компом.
func _on_monitor_use(_p: Player) -> void:
	if state == State.SEATED_LOOK and powered:
		enter_monitor()


## Взгляд уезжает к монитору; когда доехал — мышь и клавиши уходят в комп.
func enter_monitor() -> void:
	if state != State.SEATED_LOOK:
		return
	var p := _player
	_leave_look(State.ZOOMING_IN)
	p.seat_view = screen_view.global_transform
	p.seat_view_fov = view_fov
	Graphics.screen_focus = true                     # чёткая картинка, пока смотрит в монитор
	# глаза тоже поворачиваются к монитору: отъедет — и смотрит на него, а не туда, куда смотрел до
	_ease_look(p, _look_center.x, _look_center.y, zoom_in)
	var tw := _tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(p, "seat_view_blend", 1.0, zoom_in)
	await tw.finished
	state = State.MONITOR
	active = true
	monitor_entered.emit()


## Отъехать от монитора: взгляд остаётся на мониторе, дальше — снова осмотр.
func exit_monitor() -> void:
	if state != State.MONITOR:
		return
	var p := _player
	state = State.ZOOMING_OUT
	active = false
	_move_mouse(Vector2.ZERO)                        # мышка — в середину коврика
	var tw := _tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_property(p, "seat_view_blend", 0.0, zoom_out)
	await tw.finished
	Graphics.screen_focus = false
	_enter_look()
	monitor_exited.emit()


## Встать (из осмотра): кресло откатывается боком, глаза поднимаются, дальше — отойти за кресло.
func stand() -> void:
	if state != State.SEATED_LOOK:
		return
	var p := _player
	_leave_look(State.STANDING_UP)
	await _move_seat(p, false)
	# поворачивается к комнате и отходит за кресло — дальше обычная ходьба
	await _walk_to(p, EXIT_SPOT)
	var yaw := sit_spot.global_transform.basis.get_euler().y + EXIT_SPOT.w
	p.cam_yaw = yaw
	p.look_at_angles(yaw, -0.1)
	p.glide_camera()                                 # из кресельного режима камеры в обычный — без скачка
	p.set_seated(false)
	seated = false
	state = State.IDLE
	if use:
		use.enabled = true
	stood_up.emit()


## Esc / B — шаг назад.
static func _is_back(event: InputEvent) -> bool:
	return event.is_action_pressed("pause") or (event is InputEventJoypadButton and event.is_action_pressed("ui_cancel"))


func _input(event: InputEvent) -> void:
	if state == State.IDLE:
		return
	if state == State.SEATED_LOOK:
		if _is_back(event):
			get_viewport().set_input_as_handled()
			stand()
			return
		# мышь (поворот головы) и E (системник, монитор) — игроку; остальное в кресле не нужно
		if event is InputEventMouseMotion or event is InputEventMouseButton or event is InputEventJoypadMotion \
				or event.is_action("interact"):
			return
		get_viewport().set_input_as_handled()
		return
	get_viewport().set_input_as_handled()            # пока сидит, ввод — только кресло и комп
	if _is_busy():
		return
	if _is_back(event):
		exit_monitor()
		return
	if not active:
		return
	if event is InputEventMouseMotion:
		var rel: Vector2 = event.relative * cursor_speed * ui_size.y / 720.0
		cursor = (cursor + rel).clamp(Vector2.ZERO, ui_size - Vector2.ONE)
		_pointer.position = cursor
		var u := cursor / ui_size * 2.0 - Vector2.ONE
		_move_mouse(Vector2(u.x, -u.y))
		var mm := InputEventMouseMotion.new()
		mm.position = cursor
		mm.global_position = cursor
		mm.relative = rel
		mm.velocity = rel * 60.0
		mm.button_mask = event.button_mask
		viewport.push_input(mm, true)
	elif event is InputEventMouseButton:
		var mb := InputEventMouseButton.new()
		mb.position = cursor
		mb.global_position = cursor
		mb.button_index = event.button_index
		mb.pressed = event.pressed
		mb.double_click = event.double_click
		mb.button_mask = event.button_mask
		mb.factor = event.factor
		if event.pressed and event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
			Game.sfx("pc_mouse", _keys_pos, -20.0, 0.1)
		viewport.push_input(mb, true)
	elif event is InputEventKey:
		if event.pressed and not event.echo:
			Game.sfx("pc_key_%d" % randi_range(1, 3), _keys_pos, -18.0, 0.08)
		viewport.push_input(event, true)


func _exit_tree() -> void:
	if seated:
		Graphics.screen_focus = false
