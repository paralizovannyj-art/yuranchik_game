extends Node3D
## Телефон в руках: Nokia X2 с руками и анимациями из Cry of Fear (dlls/CoF_MobilePhone.cpp из DeCoF)
## и живым экраном старого телефона Юрчика (props/phone/ui/phone_screen.gd: меню, СМС, музыка, игры,
## настройки). Вешается на Camera3D игрока. Два режима, управление вызывает игрок:
##   take_menu()   — Tab: телефон в режиме управления — поднесён ближе к глазам, открыто меню,
##                   мир за ним размыт; клавиши идут в ui_input(). Ещё раз Tab (или Esc) — убрать.
##   take_flash()  — F: телефон в режиме фонарика на обычном расстоянии, как в CoF. Ещё раз F — убрать.
##   Если телефон уже в руке в другом режиме — он переключается анимацией CoF (smstoflash / flashtosms).
##   secondary()   — удар кулаком с телефоном (sms_punch / flash_punch), ПКМ, когда меню закрыто
##   receive_sms(from, text) — пришло СМС: вибрация, «посмотреть» (sms_looksms)

signal flash_changed(on: bool)

## Через сколько секунд после начала анимации переключается свет (CMobile::PrimaryAttack).
const FLASH_ON_DELAY := 0.23
const FLASH_OFF_DELAY := 0.66
## Кадр события 5004 (звук щелчка) в v_mobile.qc: 8 и 12 при 30 к/с.
const SWITCH_SOUND_ON := 8.0 / 30.0
const SWITCH_SOUND_OFF := 12.0 / 30.0
## После любого действия следующее — не раньше (m_flNextPrimaryAttack = time + 1).
const ACTION_COOLDOWN := 1.0
const PUNCH_HIT_DELAY := 0.133
const PUNCH_RANGE := 1.0
const PUNCH_DAMAGE := 5.0
## Режим управления (Tab): телефон подносится ближе, мир за ним размывается.
const UI_ANIM := 0.28
const UI_SCREEN_DIST := 0.26  ## на каком расстоянии от камеры встаёт экран телефона, м
const UI_SCREEN_Y := 0.01     ## чуть выше середины кадра

## Скорость анимаций из v_mobile.qc отличается: Blender экспортирует их в 30 к/с,
## а в .qc у idle 15 к/с, у «посмотреть SMS» 35, у holster_flash 60 — длины уже учтены при экспорте.

@onready var model: Node3D = $Model
@onready var anim: AnimationPlayer = $Model/AnimationPlayer
@onready var skel: Skeleton3D = $Model/PhoneRig/Skeleton3D
@onready var light: SpotLight3D = $Flashlight

var out := false  # телефон в руке
var flash_mode := false  # m_iMobileFlashMode
var ui_open := false  # открыто меню, клавиши идут в него
var screen: PhoneScreen
var _model_home: Vector3  # место модели как в CoF (режим фонарика)
var _model_close: Vector3  # место модели в режиме управления (меряется один раз, _measure_close)
var _has_close := false
var _tween: Tween
var _busy_until := 0.0
var _sounds := {}
var _screen_vp: SubViewport
var _attrs: CameraAttributesPractical
var _cam_old_attrs: CameraAttributes


func _ready() -> void:
	model.visible = false
	light.visible = false
	for a in ["idle_sms", "idle_flash"]:
		anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	anim.animation_finished.connect(_on_anim_finished)
	_model_home = model.position
	_build_screen()
	_setup_materials()
	for s in ["mobile_switch", "mobile_sms", "punch_swing", "punch_smack", "phone_vibrate", "low_battery_warn"]:
		var p := AudioStreamPlayer.new()
		p.stream = load("res://sounds/phone/%s.wav" % s)
		add_child(p)
		_sounds[s] = p


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func busy() -> bool:
	return _now() < _busy_until


## Tab: телефон в режиме управления (ближе, с меню). Уже в этом режиме — убрать.
func take_menu() -> void:
	if busy():
		return
	if not out:
		flash_mode = false
		_draw()
		_open_menu()
	elif ui_open:
		_holster()
	else:  # в руке фонарик — переключить на экран
		_switch(false)
		_open_menu()


## F: телефон в режиме фонарика (как в CoF). Уже в этом режиме — убрать.
func take_flash() -> void:
	if busy():
		return
	if not out:
		flash_mode = true
		_draw()
	elif flash_mode and not ui_open:
		_holster()
	else:  # в руке меню — опустить и включить фонарик
		_close_menu()
		_switch(true)


func _draw() -> void:
	out = true
	_play("draw_flash" if flash_mode else "draw_sms")
	model.visible = true
	_screen_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_busy_until = _now() + 0.5
	if flash_mode:
		_set_light(true)


func _holster() -> void:
	_close_menu()
	_play("holster_flash" if flash_mode else "holster_sms")
	_busy_until = _now() + 0.5
	_set_light(false)
	out = false


## Режим экран <-> фонарик (CMobile::PrimaryAttack): анимация, щелчок, свет с задержкой.
func _switch(to_flash: bool) -> void:
	_busy_until = _now() + ACTION_COOLDOWN
	_play("smstoflash" if to_flash else "flashtosms")
	_after(SWITCH_SOUND_ON if to_flash else SWITCH_SOUND_OFF, func(): _sound("mobile_switch"))
	if not to_flash:
		flash_mode = false
		_set_light(false)
		return
	_after(FLASH_ON_DELAY, func():
		if out and not ui_open:
			flash_mode = true
			_set_light(true))


func secondary() -> void:
	if not out or busy():
		return
	_busy_until = _now() + ACTION_COOLDOWN
	_play("flash_punch" if flash_mode else "sms_punch")
	_sound("punch_swing")
	_after(PUNCH_HIT_DELAY, _punch_hit)


## Пришло СМС: попадает в «Сообщения», телефон вибрирует; в руке — Юрчик смотрит на экран.
func receive_sms(from: String, body: String) -> void:
	PhoneInbox.text(from, body)
	if PhoneScreen.cfg["vibra"]:
		_sound("phone_vibrate")
		Input.start_joy_vibration(0, 0.25, 0.0, 0.5)
	if ui_open:
		PhoneInbox.sfx("phone_sms", -10.0, 0.0)
	elif out and not busy():
		_busy_until = _now() + 1.5
		_play("flash_looksms" if flash_mode else "sms_looksms")


# ----------------------------------------------------------------------------- меню телефона
func _open_menu() -> void:
	ui_open = true
	screen.reset()
	screen.active = true
	PhoneInbox.sfx("ui_open", -12.0, 0.1)
	_blur(true)
	if _has_close:
		_move_model(_model_close)


func _close_menu() -> void:
	if not ui_open:
		return
	ui_open = false
	screen.active = false
	_blur(false)
	_move_model(_model_home)


## Клавиши, пока меню открыто (как в старом hud.gd): колесо и стрелки листают, ЛКМ/Enter/E — OK,
## ПКМ/Backspace — назад, Tab/Esc — убрать телефон, F — фонарик. Возвращает true, если клавиша съедена меню.
func ui_input(event: InputEvent) -> bool:
	if not ui_open:
		return false
	var s := screen
	if event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_WHEEL_UP: s.scroll(-1)
			MOUSE_BUTTON_WHEEL_DOWN: s.scroll(1)
			MOUSE_BUTTON_LEFT: s.ok()
			MOUSE_BUTTON_RIGHT: _ui_back()
			_: return false
		return true
	if event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_TAB, KEY_ESCAPE:
				_busy_until = 0.0
				_holster()
			KEY_F:
				_busy_until = 0.0
				take_flash()
			KEY_UP: s.move(Vector2i(0, -1))
			KEY_DOWN: s.move(Vector2i(0, 1))
			KEY_LEFT: s.move(Vector2i(-1, 0))
			KEY_RIGHT: s.move(Vector2i(1, 0))
			KEY_ENTER, KEY_KP_ENTER, KEY_E: s.ok()
			KEY_BACKSPACE: _ui_back()
			_: return false
		return true
	return false


## Где должна стоять модель, чтобы экран телефона был посередине кадра на UI_SCREEN_DIST от глаз.
## Меряется по настоящей позе idle_sms, пока модель стоит на месте CoF; запоминается.
func _measure_close() -> void:
	var scr := skel.get_node("Screen") as MeshInstance3D
	var c := global_transform.affine_inverse() * (scr.global_transform * scr.get_aabb().get_center())
	var want := Vector3(0.0, UI_SCREEN_Y, -UI_SCREEN_DIST)
	_model_close = _model_home + (want - c)
	_has_close = true


func _move_model(to: Vector3) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_tween.tween_property(model, "position", to, UI_ANIM)


func _ui_back() -> void:
	if not screen.back():
		screen.shortcut_messages()


## Мир за телефоном размывается: дальний DOF на камере, пока меню открыто.
func _blur(on: bool) -> void:
	var cam := get_parent() as Camera3D
	if cam == null:
		return
	if on:
		_cam_old_attrs = cam.attributes
		_attrs = CameraAttributesPractical.new()
		_attrs.dof_blur_far_enabled = true
		_attrs.dof_blur_far_distance = 0.8
		_attrs.dof_blur_far_transition = 2.5
		_attrs.dof_blur_amount = 0.0
		cam.attributes = _attrs
		create_tween().tween_property(_attrs, "dof_blur_amount", 0.06, UI_ANIM)
	elif _attrs:
		var a := _attrs
		var tw := create_tween()
		tw.tween_property(a, "dof_blur_amount", 0.0, UI_ANIM)
		tw.tween_callback(func() -> void:
			if cam.attributes == a:
				cam.attributes = _cam_old_attrs)


# ----------------------------------------------------------------------------- прочее
func _punch_hit() -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var from := cam.global_position
	var to := from - cam.global_basis.z * PUNCH_RANGE
	var q := PhysicsRayQueryParameters3D.create(from, to)
	var owner_body := _find_body()
	if owner_body:
		q.exclude = [owner_body.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit:
		_sound("punch_smack")
		if hit.collider.has_method("take_damage"):
			hit.collider.take_damage(PUNCH_DAMAGE)


func _find_body() -> CollisionObject3D:
	var n := get_parent()
	while n and not n is CollisionObject3D:
		n = n.get_parent()
	return n


func _on_anim_finished(name: StringName) -> void:
	if name.begins_with("holster"):
		if not out:
			model.visible = false
			_screen_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	if out:
		_play("idle_flash" if flash_mode else "idle_sms")


## Без anim.stop(): stop() на один кадр откатывает кости к началу старой анимации,
## и рука дёргается. Новый клип сразу применяем (seek с update), чтобы первый кадр
## был уже его, а не прошлой позы.
func _play(a: String) -> void:
	anim.play(a)
	anim.seek(0.0, true)


func _sound(s: String) -> void:
	_sounds[s].play()


func _after(t: float, f: Callable) -> void:
	get_tree().create_timer(t).timeout.connect(f)


func _set_light(on: bool) -> void:
	if light.visible != on:
		light.visible = on
		flash_changed.emit(on)


func _process(_delta: float) -> void:
	# первый раз в режиме управления: дождаться позы idle_sms на месте CoF, померить и поднести
	if ui_open and not _has_close and anim.current_animation == "idle_sms" and model.position == _model_home:
		_measure_close()
		_move_model(_model_close)
	if out and not ui_open:
		screen.queue_redraw()  # часы и значки идут и когда телефон просто в руке


## Экран — SubViewport 320×240 с интерфейсом телефона (PhoneScreen).
func _build_screen() -> void:
	_screen_vp = SubViewport.new()
	_screen_vp.size = Vector2i(PhoneScreen.W, PhoneScreen.H)
	_screen_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_screen_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_screen_vp)
	screen = PhoneScreen.new()
	_screen_vp.add_child(screen)


## Матовые материалы по ps2-style; экран светится сам (unshaded) и показывает интерфейс.
func _setup_materials() -> void:
	for mi: MeshInstance3D in skel.find_children("*", "MeshInstance3D", false, false):
		if mi.name == "Screen":
			var sm := StandardMaterial3D.new()
			sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			sm.albedo_texture = _screen_vp.get_texture()
			sm.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
			mi.set_surface_override_material(0, sm)
			continue
		for i in mi.get_surface_override_material_count():
			var m := mi.get_active_material(i)
			if not m is StandardMaterial3D:
				continue
			m = m.duplicate()
			m.metallic = 0.0
			m.metallic_specular = 0.0
			m.roughness = 1.0
			m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			mi.set_surface_override_material(i, m)
