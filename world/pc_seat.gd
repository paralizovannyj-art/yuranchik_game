extends Node3D
## Комп Юрчика: сесть в игровое кресло и работать за монитором (возвращено из старой игры, коммит e31d256,
## и переложено на нынешнего игрока — characters/player/player.gd, через set_controller / view_override).
##
## Наводишься на кресло, стол, монитор или системник — «Сесть за компьютер», E: взгляд идёт к креслу,
## кресло подъезжает к столу, глаза опускаются на высоту сидя и смотрят на монитор. Анимаций тела нет —
## двигаются только камера и кресло (тело от первого лица на это время спрятано).
## Сидя (SEATED_LOOK) мышь крутит голову — влево-вправо до look_yaw_limit от монитора; E работает, как стоя:
##   • системник, пока комп выключен — «Включить компьютер»: щелчок кнопки, Windows загружается;
##   • монитор, пока комп включён — «Работать»: взгляд уезжает к монитору (MONITOR), экран почти во весь кадр.
## В MONITOR мышь двигает курсор внутри экрана, клики и клавиши уходят в «компьютер» (SubViewport с рабочим
## столом Windows 7 — props/pc/). Мышка на столе ездит по коврику за курсором.
## Esc — шаг назад: из монитора — отъехать и снова смотреть вокруг, из осмотра — встать (кресло откатывается
## боком, Юрчик отходит за него).
##
## Узлы: SitSpot (Marker3D) — место у компа, смотрит вдоль −Z на монитор; ScreenView (Marker3D) — откуда
## камера смотрит в монитор. Точки ниже — в пространстве SitSpot (x, y, z, поворот в радианах).

signal powered_on
signal sat_down
signal monitor_entered
signal monitor_exited
signal stood_up
signal powered_off

@export var chair: Node3D                            ## игровое кресло — подъезжает к столу, когда садится
@export var desk: Node3D                             ## стол — по нему тоже «Сесть за компьютер»
@export var monitor: Node3D                          ## монитор (в нём экран screen_mesh)
@export var tower: Node3D                            ## системник (кнопка питания)
@export var keyboard: Node3D
@export var mouse: Node3D                            ## мышка на столе — ездит вместе с рукой
@export var speaker_left: Node3D
@export var speaker_right: Node3D
@export var screen_mesh := "PCScreen_nocol"          ## плоскость экрана в модели монитора (UV 0..1 на весь экран)
@export var screen_light: NodePath = ^"../Lights/MonitorLight"   ## свет от экрана в комнату — светит тем, что на экране: чёрный экран почти не светит
@export var glow_meshes: PackedStringArray = ["PcTowerGlow_nocol", "MonitorLed_nocol"]   ## светятся, только пока комп включён
@export var mouse_travel := Vector2(0.045, 0.03)      ## м — сколько ездит мышка по коврику от середины
@export var desktop_scene: PackedScene = preload("res://props/pc/pc_desktop.tscn")
@export var screen_size := Vector2i(1280, 1024)      ## разрешение экрана компа (матрица 5:4, 17")
@export var ui_size := Vector2(1024, 820)            ## Windows на 125 %: в этих «логических» пикселях живёт рабочий стол
@export var view_fov := 34.0                          ## угол обзора, когда смотришь в монитор
@export var cursor_speed := 1.0
@export_group("Посадка (пространство SitSpot)")
@export var chair_seated := Vector4(0.0, 0.0, 0.35, 0.0)   ## кресло, когда Юрчик сидит
@export var chair_away := Vector4(0.0, 0.0, 0.65, 1.5708)  ## кресло, когда встал: откачено и повёрнуто боком
@export var stand_spot := Vector4(-0.35, 0.0, 0.65, 0.0)   ## где стоит перед тем, как сесть
@export var exit_spot := Vector4(-0.2, 0.0, 1.4, PI)       ## куда отходит, встав: за кресло, лицом в комнату
@export var seat_eye := Vector3(-0.03, 1.3, 0.09)          ## глаза сидя
@export var stand_eye := 1.70                               ## глаза стоя (как у игрока)
@export var monitor_look := Vector3(0.02, 1.03, -0.5)      ## середина монитора
@export_group("Время, с")
@export var walk_speed := 1.3
@export var sit_time := 1.1
@export var zoom_in := 1.0
@export var zoom_out := 0.7
@export_group("Осмотр в кресле")
@export var look_yaw_limit := 100.0
@export var look_pitch_min := -70.0
@export var look_pitch_max := 50.0
@export var mouse_sens := 0.0025

enum State { IDLE, WALKING, SITTING_DOWN, SEATED_LOOK, POWERING, ZOOMING_IN, MONITOR, ZOOMING_OUT, STANDING_UP }
const INTERACT_LAYER := 8

@onready var sit_spot: Marker3D = $SitSpot
@onready var screen_view: Marker3D = $ScreenView

var powered := false
var state := State.IDLE
var active := false            ## смотрит в монитор, мышь — курсор компа
## Пока сидит и смотрит вокруг, прицел и E игрока (interact.gd) работают — системник, монитор, выключатель.
var allow_interact := false
var viewport: SubViewport
var cursor := Vector2.ZERO
var speakers: PcSpeakers
var _player: Node3D
var _mat: ShaderMaterial
var _desktop: Control
var _pointer: Control
var _keys_pos := Vector3.ZERO
var _glow: Array[Node3D] = []
var _light: Light3D
var _light_energy := 0.0
var _light_color := Color.WHITE
var _power_k := 0.0                ## 0 — экран выключен, 1 — горит (плавно при вкл/выкл)
var _sampler: SubViewport          ## крошечная копия экрана 16×16 — по ней средний цвет картинки
var _sample_t := 0.0
var _sample_pending := false       ## картинка экрана уже запрошена у видеокарты, ждём ответ
var _screen_seen := true           ## монитор сейчас в кадре — экран рисуется каждый кадр
var _screen_lum := 0.0             ## яркость картинки (0..1), сглаженная
var _screen_tint := Color.WHITE    ## оттенок картинки
@export_group("Свет от экрана")
@export var light_ref_lum := 0.45  ## при такой средней яркости картинки свет — как в сцене (рабочий стол Win7 ≈ 0.4)
@export var light_max_k := 1.5     ## не ярче, чем во столько раз (белый экран)
@export var light_tint := 0.75     ## насколько свет окрашивается в цвет картинки (0 — всегда свой цвет)
@export var light_sample_every := 0.15
@export_group("")
var _chair_at := Vector4.ZERO
var _chair_in := Vector4.ZERO      ## где кресло стоит в комнате (с него и начинаем)
var _mouse_home := Vector3.ZERO
var _look := Vector2.ZERO          ## поворот головы сидя: рысканье, наклон (рад, мир)
var _look_center := Vector2.ZERO   ## взгляд на монитор — середина осмотра
var _sit_xf := Transform3D()       ## камера сидя (без поворота головы)
var _hide: Array[Node3D] = []      ## что прячем, пока сидит (тело, телефон)
var _hide_was: Array[bool] = []
var _uses: Array = []


## Кнопка E на предмете у компа: прицел игрока ловит Area3D (слой 8), подсказку и действие даёт кресло.
class PcUse extends Area3D:
	var seat: Node
	var item: String
	var enabled := true

	func interact(p: Node) -> void:
		seat.call("_use", item, p)

	func get_hint() -> String:
		return seat.call("_hint", item)


func _ready() -> void:
	if chair:
		var rel := sit_spot.global_transform.affine_inverse() * chair.global_transform
		_chair_in = Vector4(rel.origin.x, rel.origin.y, rel.origin.z, rel.basis.get_euler().y)
		_chair_at = _chair_in
	_build_screen()
	for pair in [["chair", chair], ["desk", desk], ["monitor", monitor], ["tower", tower]]:
		if pair[1]:
			_make_use(pair[0], pair[1])
	_update_uses()


func _make_use(item: String, target: Node3D) -> void:
	var box := AABB()
	var first := true
	for m: MeshInstance3D in target.find_children("*", "MeshInstance3D", true, false):
		var a := m.global_transform * m.get_aabb()
		box = a if first else box.merge(a)
		first = false
	if first:
		return
	box = box.grow(0.02)
	var u := PcUse.new()
	u.name = "PcUse_" + item
	u.seat = self
	u.item = item
	u.collision_layer = 1 << (INTERACT_LAYER - 1)
	u.collision_mask = 0
	u.monitoring = false
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = box.size
	cs.shape = sh
	u.add_child(cs)
	target.add_child(u)
	u.global_transform = Transform3D(Basis(), box.get_center())
	_uses.append(u)


func _hint(item: String) -> String:
	if state == State.IDLE:
		return "Сесть за компьютер"
	if state == State.SEATED_LOOK:
		if item == "tower" and not powered:
			return "Включить компьютер"
		if item == "monitor" and powered:
			return "Работать"
	return ""


func _use(item: String, p: Node) -> void:
	if state == State.IDLE:
		sit(p)
	elif state == State.SEATED_LOOK:
		if item == "tower" and not powered:
			_on_power_use()
		elif item == "monitor" and powered:
			enter_monitor()


## Стоя — все предметы зовут сесть; сидя — только системник (выключен) и монитор (включён).
func _update_uses() -> void:
	for u: PcUse in _uses:
		u.enabled = _hint(u.item) != ""
	allow_interact = state == State.SEATED_LOOK


static func _v(a: Vector4) -> Vector3:
	return Vector3(a.x, a.y, a.z)


func _place_chair(c: Vector4) -> void:
	_chair_at = c
	if chair:
		chair.global_transform = sit_spot.global_transform * Transform3D(Basis(Vector3.UP, c.w), _v(c))


## Твин в такте физики (как камера игрока).
func _tween() -> Tween:
	return create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)


static func _smoother(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


## Взгляд из точки eye на точку at.
static func _look_xf(eye: Vector3, at: Vector3) -> Transform3D:
	return Transform3D(Basis.looking_at(at - eye, Vector3.UP), eye)


## Углы (рысканье, наклон) направления.
static func _angles(d: Vector3) -> Vector2:
	return Vector2(atan2(-d.x, -d.z), atan2(d.y, Vector2(d.x, d.z).length()))


static func _from_angles(eye: Vector3, a: Vector2) -> Transform3D:
	return Transform3D(Basis.from_euler(Vector3(a.y, a.x, 0.0)), eye)


## Плавно провести камеру из текущего вида в xf за dur секунд.
func _glide(xf: Transform3D, dur: float, fov := -1.0) -> void:
	var p := _player
	var from: Transform3D = p.view_override
	var f0: float = p.view_fov
	var f1 := f0 if fov < 0.0 else fov
	var tw := _tween()
	tw.tween_method(func(u: float) -> void:
		var e := _smoother(u)
		p.view_override = from.interpolate_with(xf, e)
		p.view_fov = lerpf(f0, f1, e), 0.0, 1.0, dur)
	await tw.finished


# ------------------------------------------------------------------ экран

func _build_screen() -> void:
	viewport = SubViewport.new()
	viewport.name = "Screen"
	viewport.size = screen_size
	viewport.disable_3d = true
	viewport.transparent_bg = false
	viewport.gui_embed_subwindows = true
	viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	viewport.size_2d_override = Vector2i(ui_size)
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
	_light = get_node_or_null(screen_light) as Light3D
	if _light:
		_light_energy = _light.light_energy
		_light_color = _light.light_color
		_light.light_energy = 0.0
		_light.visible = false
		_sampler = SubViewport.new()
		_sampler.name = "ScreenSampler"
		_sampler.size = Vector2i(16, 16)
		_sampler.disable_3d = true
		_sampler.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var sampler_rect := TextureRect.new()
		sampler_rect.texture = viewport.get_texture()
		sampler_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		sampler_rect.stretch_mode = TextureRect.STRETCH_SCALE
		sampler_rect.size = Vector2(16, 16)
		sampler_rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		_sampler.add_child(sampler_rect)
		add_child(_sampler)
	cursor = ui_size * 0.5
	_pointer.position = cursor
	for gname: String in glow_meshes:
		for host: Node3D in [tower, monitor]:
			if host == null:
				continue
			var gn := host.find_child(gname, true, false) as Node3D
			if gn:
				gn.visible = false
				_glow.append(gn)
	var mi := monitor.find_child(screen_mesh, true, false) as MeshInstance3D if monitor else null
	if mi == null:
		push_warning("pc_seat: нет экрана %s" % screen_mesh)
		return
	var spk := mi.global_position
	_keys_pos = keyboard.global_position if keyboard else spk
	if mouse:
		_mouse_home = mouse.global_position
	speakers = PcSpeakers.new()
	speakers.name = "Speakers"
	add_child(speakers)
	speakers.setup(_center(speaker_left) if speaker_left else spk + Vector3.FORWARD * 0.35,
			_center(speaker_right) if speaker_right else spk + Vector3.BACK * 0.35)
	if _desktop and "speakers" in _desktop:
		_desktop.set("speakers", speakers)
	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://props/pc/pc_screen.gdshader")
	_mat.set_shader_parameter("screen_tex", viewport.get_texture())
	_mat.set_shader_parameter("power", 0.0)
	mi.set_surface_override_material(0, _mat)
	# экран (1280×1024, весь Windows) стоит ~1 мс процессора и ~2,5 мс видеокарты за кадр —
	# перерисовываем его, только пока монитор в кадре; иначе — только для замера света экрана
	var seen := VisibleOnScreenNotifier3D.new()
	seen.name = "ScreenSeen"
	seen.aabb = mi.get_aabb()
	seen.screen_entered.connect(_on_screen_seen.bind(true))
	seen.screen_exited.connect(_on_screen_seen.bind(false))
	mi.add_child(seen)
	_screen_seen = false


static func _center(n: Node3D) -> Vector3:
	var box := AABB()
	var first := true
	for m: Node in n.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		var b := mi.global_transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return n.global_position if first else box.get_center()


func power_on(dur := 1.2) -> void:
	if powered:
		return
	powered = true
	_set_glow(true)
	_update_uses()
	_update_screen_mode()
	if _mat:
		create_tween().tween_method(func(v: float) -> void: _mat.set_shader_parameter("power", v), 0.0, 1.0, dur)
	if _light:
		_light.visible = true
		_sampler.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		create_tween().tween_property(self, "_power_k", 1.0, dur)
	if _desktop and _desktop.has_method("boot"):
		_desktop.call("boot")
	powered_on.emit()


func power_off(dur := 0.6) -> void:
	if not powered:
		return
	powered = false
	_set_glow(false)
	if state == State.MONITOR:
		exit_monitor()
	_update_uses()
	if _mat:
		var tw := create_tween()
		tw.tween_method(func(v: float) -> void: _mat.set_shader_parameter("power", v), 1.0, 0.0, dur)
		tw.tween_callback(func() -> void:
			if not powered:
				viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED)
	if _light:
		var lt := create_tween()
		lt.tween_property(self, "_power_k", 0.0, dur)
		lt.tween_callback(func() -> void:
			if not powered:
				_sampler.render_target_update_mode = SubViewport.UPDATE_DISABLED
				_screen_lum = 0.0
				_light.light_energy = 0.0
				_light.visible = false)
	powered_off.emit()


## Монитор попал в кадр или ушёл из него.
func _on_screen_seen(on: bool) -> void:
	_screen_seen = on
	if powered:
		_update_screen_mode()


func _update_screen_mode() -> void:
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS if _screen_seen else SubViewport.UPDATE_DISABLED


func _set_glow(on: bool) -> void:
	for gn: Node3D in _glow:
		gn.visible = on


func _on_pc_sound(sound_name: String) -> void:
	var s := _stream("win7_" + sound_name)
	if s and speakers:
		speakers.play(s, -3.0)


# ------------------------------------------------------------------ звук

func _stream(sound: String) -> AudioStream:
	var path := "res://sounds/pc/%s.wav" % sound
	return load(path) if ResourceLoader.exists(path) else null


func _sfx(sound: String, at: Vector3, volume_db := 0.0, pitch_var := 0.07) -> void:
	var s := _stream(sound)
	if s == null:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = s
	p.volume_db = volume_db
	p.pitch_scale = 1.0 + randf_range(-pitch_var, pitch_var)
	p.unit_size = 5.0
	add_child(p)
	p.global_position = at
	p.finished.connect(p.queue_free)
	p.play()


func _chair_pos() -> Vector3:
	return (chair.global_position if chair else global_position) + Vector3.UP * 0.3


# ------------------------------------------------------------------ сесть / встать

func _is_busy() -> bool:
	return state != State.IDLE and state != State.SEATED_LOOK and state != State.MONITOR


func sit(p: Node) -> void:
	if state != State.IDLE or p.get("controller") != null:
		return
	_player = p as Node3D
	state = State.WALKING
	_update_uses()
	p.set_controller(self)
	# тело от первого лица и телефон — спрятать: сидя камера уходит от тела
	_hide.clear()
	_hide_was.clear()
	for n: Node3D in [p.get_node_or_null("Body"), p.get("phone")]:
		if n:
			_hide.append(n)
			_hide_was.append(n.visible)
			n.visible = false
	p.view_override = p.camera.global_transform
	p.view_fov = p.camera.fov
	p.view_blend = 1.0
	var spot := sit_spot.global_transform
	var mon := spot * monitor_look
	# 1) подойти к креслу (глаза на высоте стоя), взгляд — на монитор
	var stand_pos := spot * _v(stand_spot)
	stand_pos.y = spot.origin.y + stand_eye
	var dist := Vector2(stand_pos.x - p.view_override.origin.x, stand_pos.z - p.view_override.origin.z).length()
	await _glide(_look_xf(stand_pos, mon), clampf(dist / walk_speed, 0.6, 2.5), p.camera.fov)
	# 2) сесть: кресло подъезжает, глаза опускаются
	state = State.SITTING_DOWN
	var eye := spot * seat_eye
	_sit_xf = _look_xf(eye, mon)
	_sfx("chair_roll", _chair_pos(), -7.0, 0.08)
	var c0 := _chair_at
	var tw := _tween()
	tw.tween_method(func(u: float) -> void:
		var e := _smoother(u)
		_place_chair(Vector4(lerpf(c0.x, chair_seated.x, e), lerpf(c0.y, chair_seated.y, e),
				lerpf(c0.z, chair_seated.z, e), lerp_angle(c0.w, chair_seated.w, e))), 0.0, 1.0, sit_time)
	tw.parallel().tween_callback(func() -> void: _sfx("chair_sit", _chair_pos(), -4.0, 0.08)).set_delay(sit_time * 0.6)
	await _glide(_sit_xf, sit_time)
	_look_center = _angles(mon - eye)
	_look = _look_center
	_enter_look()
	sat_down.emit()


func _enter_look() -> void:
	state = State.SEATED_LOOK
	_update_uses()


func _on_power_use() -> void:
	state = State.POWERING
	_update_uses()
	_sfx("click", tower.global_position + Vector3.UP * 0.4 if tower else global_position)
	power_on()
	await get_tree().create_timer(0.3).timeout
	_enter_look()


func enter_monitor() -> void:
	if state != State.SEATED_LOOK:
		return
	state = State.ZOOMING_IN
	_update_uses()
	_set_post_blur(true)
	# голова поворачивается к монитору и камера подъезжает к экрану
	var start: Transform3D = _player.view_override
	await _glide(_from_angles(start.origin, _look_center), 0.35)
	_look = _look_center
	await _glide(screen_view.global_transform, zoom_in, view_fov)
	state = State.MONITOR
	active = true
	monitor_entered.emit()


func exit_monitor() -> void:
	if state != State.MONITOR:
		return
	state = State.ZOOMING_OUT
	active = false
	_move_mouse(Vector2.ZERO)
	# обратно к своему углу обзора игрока (camera.fov сейчас уже подменён на view_fov — по нему зум не снимался)
	await _glide(_from_angles(_sit_xf.origin, _look_center), zoom_out, float(_player.get("_fov_now")))
	_set_post_blur(false)
	_enter_look()
	monitor_exited.emit()


func stand() -> void:
	if state != State.SEATED_LOOK:
		return
	var p := _player
	state = State.STANDING_UP
	_update_uses()
	var spot := sit_spot.global_transform
	var stand_pos := spot * _v(stand_spot)
	stand_pos.y = spot.origin.y + stand_eye
	# кресло откатывается боком, глаза поднимаются
	_sfx("chair_roll", _chair_pos(), -7.0, 0.08)
	var c0 := _chair_at
	var tw := _tween()
	tw.tween_method(func(u: float) -> void:
		var e := _smoother(u)
		_place_chair(Vector4(lerpf(c0.x, chair_away.x, e), lerpf(c0.y, chair_away.y, e),
				lerpf(c0.z, chair_away.z, e), lerp_angle(c0.w, chair_away.w, e))), 0.0, 1.0, sit_time)
	await _glide(_from_angles(stand_pos, _look), sit_time)
	# отходит за кресло, лицом в комнату
	var exit_pos := spot * _v(exit_spot)
	var yaw := spot.basis.get_euler().y + exit_spot.w
	var exit_eye := Vector3(exit_pos.x, spot.origin.y + stand_eye, exit_pos.z)
	await _glide(_from_angles(exit_eye, Vector2(yaw, -0.1)), 1.0)
	# тело игрока — туда же, взгляд тот же: камера возвращается к игроку без скачка
	p.global_position = Vector3(exit_pos.x, spot.origin.y, exit_pos.z)
	p.set("_prev_origin", p.global_position)
	p.set("_cur_origin", p.global_position)
	p.set_look_angles(yaw, -0.1)
	for i in _hide.size():
		_hide[i].visible = _hide_was[i]
	await get_tree().physics_frame
	var tw2 := _tween()
	tw2.tween_property(p, "view_blend", 0.0, 0.25)
	await tw2.finished
	p.set_controller(null)
	state = State.IDLE
	_update_uses()
	stood_up.emit()


## Пока смотрит в монитор — картинка чёткая (без PS2-мыла), чтобы читался текст на экране.
func _set_post_blur(sharp: bool) -> void:
	var scr := get_tree().current_scene.get_node_or_null("Atmosphere/Grade/Screen") as CanvasItem
	if scr == null or not (scr.material is ShaderMaterial):
		return
	var m := scr.material as ShaderMaterial
	if sharp:
		set_meta("blur", m.get_shader_parameter("blur_px"))
		m.set_shader_parameter("blur_px", 0.0)
	elif has_meta("blur"):
		m.set_shader_parameter("blur_px", get_meta("blur"))


func _move_mouse(u: Vector2) -> void:
	if mouse == null:
		return
	u = u.clamp(-Vector2.ONE, Vector2.ONE)
	var off := Vector3(u.x * mouse_travel.x, 0.0, -u.y * mouse_travel.y)
	mouse.global_position = _mouse_home + sit_spot.global_basis * off


# ------------------------------------------------------------------ ввод

## Свет экрана: раз в light_sample_every с берём средний цвет картинки (16×16) — свет того же цвета и яркости.
func _process(delta: float) -> void:
	if _light == null or not _light.visible:
		return
	_sample_t -= delta
	if _sample_t <= 0.0 and powered and not _sample_pending:
		_sample_t = light_sample_every
		if _fast_readback():
			var rd := RenderingServer.get_rendering_device()
			# обычный режим: картинку забираем с видеокарты в фоне, ответ придёт через пару кадров.
			# get_image() здесь ждал видеокарту ~20 мс — игра дёргалась 7 раз в секунду, пока комп включён
			var tex := RenderingServer.texture_get_rd_texture(_sampler.get_texture().get_rid())
			if tex.is_valid() and rd.texture_get_data_async(tex, 0, _on_sample_data) == OK:
				_sample_pending = true
		else:
			# «Слабый ПК» (OpenGL): фонового способа нет
			_apply_sample(_sampler.get_texture().get_image())
		if not _screen_seen:
			# монитора не видно, а свет от него на стенах есть — экран рисуется ради замера
			# (сначала DISABLED: повторное ONCE поверх ONCE Godot может пропустить)
			viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
			viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	var k := clampf(_screen_lum / light_ref_lum, 0.0, light_max_k)
	var f := 1.0 - exp(-8.0 * delta)
	_light.light_energy = lerpf(_light.light_energy, _light_energy * k * _power_k, f)
	_light.light_color = _light.light_color.lerp(_light_color.lerp(_screen_tint, light_tint), f)


## Обычный режим (Vulkan/D3D12): есть RenderingDevice — картинку можно забрать в фоне.
static func _fast_readback() -> bool:
	return RenderingServer.get_rendering_device() != null


func _on_sample_data(data: PackedByteArray) -> void:
	_sample_pending = false
	var s := _sampler.size
	if powered and data.size() == s.x * s.y * 4:   # RGBA8 — как отдаёт экран без HDR
		_apply_sample(Image.create_from_data(s.x, s.y, false, Image.FORMAT_RGBA8, data))


func _apply_sample(img: Image) -> void:
	if img == null:
		return
	var sum := Color(0, 0, 0)
	for y in img.get_height():
		for x in img.get_width():
			sum += img.get_pixel(x, y)
	var n := float(img.get_width() * img.get_height())
	var avg := Color(sum.r / n, sum.g / n, sum.b / n)
	_screen_lum = avg.get_luminance()
	var m := maxf(avg.r, maxf(avg.g, avg.b))
	_screen_tint = Color(avg.r / m, avg.g / m, avg.b / m) if m > 0.01 else _screen_tint


func _physics_process(_delta: float) -> void:
	if state == State.SEATED_LOOK and _player:
		_player.view_override = _from_angles(_sit_xf.origin, _look)


func _input(event: InputEvent) -> void:
	if state == State.IDLE:
		return
	if state == State.SEATED_LOOK:
		if _is_back(event):
			get_viewport().set_input_as_handled()
			stand()
			return
		if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			var lim := deg_to_rad(look_yaw_limit)
			_look.x = _look_center.x + clampf(angle_difference(_look_center.x, _look.x - event.relative.x * mouse_sens), -lim, lim)
			_look.y = clampf(_look.y - event.relative.y * mouse_sens, deg_to_rad(look_pitch_min), deg_to_rad(look_pitch_max))
			get_viewport().set_input_as_handled()
			return
		if event is InputEventKey and (event.physical_keycode == KEY_E or event.keycode == KEY_E):
			return                                   # E — прицелу игрока (системник, монитор)
		if event is InputEventMouseButton:
			if event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			get_viewport().set_input_as_handled()
			return
		get_viewport().set_input_as_handled()
		return
	get_viewport().set_input_as_handled()            # пока сидит — ввод только креслу и компу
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
			_sfx("pc_mouse", _keys_pos, -20.0, 0.1)
		viewport.push_input(mb, true)
	elif event is InputEventKey:
		if event.pressed and not event.echo:
			_sfx("pc_key_%d" % randi_range(1, 3), _keys_pos, -18.0, 0.08)
		viewport.push_input(event, true)


static func _is_back(event: InputEvent) -> bool:
	return event is InputEventKey and event.pressed and not event.echo \
			and (event.physical_keycode == KEY_ESCAPE or event.keycode == KEY_ESCAPE)


func _exit_tree() -> void:
	if state == State.MONITOR or state == State.ZOOMING_IN:
		_set_post_blur(false)
