extends Node3D
## Телефон в руках: Nokia X2 с руками и анимациями из Cry of Fear (dlls/CoF_MobilePhone.cpp из DeCoF)
## и живым экраном старого телефона Юрчика (props/phone/ui/phone_screen.gd: меню, СМС, музыка, игры,
## настройки). Вешается на Camera3D игрока. Два режима, управление вызывает игрок:
##   take_menu()   — Tab: телефон в режиме экрана — поза CoF без фонарика (idle_sms, ближе),
##                   открыто меню, мир за ним размыт; клавиши идут в ui_input(). Ещё раз Tab (или Esc) — убрать.
##   take_flash()  — F: телефон в режиме фонарика — поза CoF с фонариком (idle_flash, дальше). Достаётся как экран (draw_sms),
##                   а потом включается той же анимацией, что F из меню (smstoflash). Ещё раз F — щелчок, фонарик гаснет
##                   (начало flashtosms), и телефон сразу быстро убирается (holster_sms ×1.5).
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
## F с горящим фонариком: через сколько секунд после начала flashtosms (чуть после щелчка)
## телефон начинает убираться, с какой скоростью и за сколько секунд перетекает поза.
const QUICK_HOLSTER_AT := FLASH_OFF_CLICK + 0.12
const QUICK_HOLSTER_SPEED := 1.5
const QUICK_HOLSTER_BLEND := 0.12
## Выключение фонарика (flashtosms) быстрее, чем в CoF: иначе щелчок и темнота — только через 0.4 с.
## Пропускаем самое начало (рука там стоит) и играем в 1.4 раза быстрее — щелчок через 0.25 с.
## Сильнее не ускорять и не пропускать: с 0.1 до 0.2 с рука проходит ~10 см, и при сжатии она дёргается
## (замер в игре: пропуск 0.1 + ×1.3 давал 0.045 за кадр, оригинал 0.019, убирание 0.021).
const FLASH_OFF_SKIP := 0.05
const FLASH_OFF_SPEED := 1.4
const FLASH_OFF_CLICK := (SWITCH_SOUND_OFF - FLASH_OFF_SKIP) / FLASH_OFF_SPEED
## F/Tab, нажатые во время анимации, не теряются: выполняются, как только рука освободится
## (если нажали не слишком давно; самая длинная цепочка — F из кармана: достать + включить ≈ 1.5 с).
const QUEUE_KEEP := 1.6
## Режим экрана (Tab): за сколько секунд размывается мир за телефоном.
const UI_ANIM := 0.28
## Телефон в руке, меню закрыто: экран (часы, мигание «Новых сообщений») обновляется столько раз
## в секунду, а не каждый кадр — SubViewport не перерисовывается впустую.
const IDLE_SCREEN_FPS := 5.0

## Скорость анимаций из v_mobile.qc отличается: Blender экспортирует их в 30 к/с,
## а в .qc у idle 15 к/с, у «посмотреть SMS» 35, у holster_flash 60 — длины уже учтены при экспорте.

@onready var model: Node3D = $Model
@onready var anim: AnimationPlayer = $Model/AnimationPlayer
@onready var skel: Skeleton3D = $Model/PhoneRig/Skeleton3D
@onready var light: SpotLight3D = $Flashlight
## Экран подсвечивает держащую руку (исключение из ps2-style, решение автора 2026-12-05).
## Прячется сам вместе с моделью. В режиме «Слабый ПК» (OpenGL) тот же свет втрое ярче —
## подобрано по скриншотам: 0.012 в Forward+ ≈ 0.004 в Compatibility.
@onready var screen_glow: OmniLight3D = $Model/PhoneRig/Skeleton3D/ScreenGlowMount/ScreenGlow
const COMPAT_GLOW_SCALE := 0.33

const VIEWMODEL_SHADER := preload("res://props/phone/phone_viewmodel.gdshader")

var out := false  # телефон в руке
var flash_mode := false  # m_iMobileFlashMode
var ui_open := false  # открыто меню, клавиши идут в него
var screen: PhoneScreen
var _busy_until := 0.0
var _flash_after_draw := false  # F из кармана: после draw_sms сразу smstoflash
var _holster_after_switch := false  # F с горящим фонариком: после щелчка быстро убрать
var _queued := Callable()  # нажатие, пришедшее во время анимации (take_menu / take_flash)
var _queued_at := 0.0
var _sounds := {}
var _screen_vp: SubViewport
var _attrs: CameraAttributesPractical
var _cam_old_attrs: CameraAttributes
var _screen_t := 0.0  # до следующего обновления экрана, пока меню закрыто


func _ready() -> void:
	model.visible = false
	light.visible = false
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		screen_glow.light_energy *= COMPAT_GLOW_SCALE
	for a in ["idle_sms", "idle_flash"]:
		anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	anim.animation_finished.connect(_on_anim_finished)
	_build_screen()
	_setup_materials()
	for s in ["mobile_switch", "punch_swing", "punch_smack", "phone_vibrate"]:
		var p := AudioStreamPlayer.new()
		p.stream = load("res://sounds/phone/%s.wav" % s)
		add_child(p)
		_sounds[s] = p
	# Шорох рукава куртки, когда телефон достаётся и убирается: sleeve_generic1–3 из Cry of Fear
	# (их же CoF играет при доставании/убирании оружия). Каждый раз случайный из трёх.
	var sleeve := AudioStreamRandomizer.new()
	for i in range(1, 4):
		sleeve.add_stream(-1, load("res://sounds/phone/sleeve_%d.wav" % i))
	sleeve.random_pitch = 1.05
	var sp := AudioStreamPlayer.new()
	sp.stream = sleeve
	add_child(sp)
	_sounds["sleeve"] = sp


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func busy() -> bool:
	return _now() < _busy_until


## Tab: телефон в режиме экрана (поза CoF без фонарика, с меню). Уже в этом режиме — убрать.
func take_menu() -> void:
	if busy():
		_queue(take_menu)
		return
	_queued = Callable()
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
		_queue(take_flash)
		return
	_queued = Callable()
	if not out:
		# Достаём в режиме экрана, а потом — та же анимация включения фонарика, что и F из меню.
		flash_mode = false
		_draw()
		_flash_after_draw = true
		_busy_until = _now() + anim.get_animation("draw_sms").length + 0.1
	elif flash_mode and not ui_open:
		# Щёлкнул фонариком (flashtosms) — и сразу, не доигрывая анимацию, быстро убирает в карман.
		_switch(false)
		_holster_after_switch = true
		_busy_until = _now() + QUICK_HOLSTER_AT + 0.1
		_after(QUICK_HOLSTER_AT, func():
			if _holster_after_switch and out and not ui_open:
				_holster(QUICK_HOLSTER_SPEED))
	else:  # в руке меню — опустить и включить фонарик
		_close_menu()
		_switch(true)


## Последнее нажатие во время анимации запоминается (новое заменяет старое).
func _queue(f: Callable) -> void:
	_queued = f
	_queued_at = _now()


func _draw() -> void:
	out = true
	_play("draw_flash" if flash_mode else "draw_sms")
	_sound("sleeve")
	model.visible = true
	_screen_t = 0.0  # экран обновится в этом же кадре (_process)
	_busy_until = _now() + 0.5
	if flash_mode:
		_set_light(true)


func _holster(speed := 1.0) -> void:
	var quick := speed != 1.0
	_flash_after_draw = false
	_holster_after_switch = false
	_close_menu()
	var a := "holster_flash" if flash_mode else "holster_sms"
	if quick:
		# Из середины flashtosms — плавный переход, чтобы рука не дёрнулась.
		anim.play(a, QUICK_HOLSTER_BLEND, speed)
	else:
		_play(a)
	var t := anim.get_animation(a).length / speed
	_busy_until = _now() + t
	_set_light(false)
	out = false
	_sound("sleeve")


## Режим экран <-> фонарик (CMobile::PrimaryAttack): анимация, щелчок, свет с задержкой.
func _switch(to_flash: bool) -> void:
	_busy_until = _now() + ACTION_COOLDOWN
	if to_flash:
		_play("smstoflash")
	else:
		# Без перехода (blend + seek дают рывок): поза в 0.05 с почти та же, что в покое.
		anim.play("flashtosms", 0.0, FLASH_OFF_SPEED)
		anim.seek(FLASH_OFF_SKIP, true)
	var click := SWITCH_SOUND_ON if to_flash else FLASH_OFF_CLICK
	_after(click, func(): _sound("mobile_switch"))
	if not to_flash:
		flash_mode = false
		# Свет гаснет вместе со щелчком.
		_after(click, func():
			if not flash_mode:
				_set_light(false))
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
	_screen_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	PhoneInbox.sfx("ui_open", -12.0, 0.1)
	_blur(true)


func _close_menu() -> void:
	if not ui_open:
		return
	ui_open = false
	screen.active = false
	_screen_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	_screen_t = 1.0 / IDLE_SCREEN_FPS
	_blur(false)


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


func _on_anim_finished(anim_name: StringName) -> void:
	if anim_name.begins_with("holster"):
		if not out:
			model.visible = false
			_screen_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	if anim_name == &"draw_sms" and _flash_after_draw:
		_flash_after_draw = false
		if out and not ui_open:
			_switch(true)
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


func _process(delta: float) -> void:
	if _queued.is_valid() and not busy():
		var f := _queued
		_queued = Callable()
		if _now() - _queued_at <= QUEUE_KEEP:
			f.call()
	if out and not ui_open:
		# часы и значки идут и когда телефон просто в руке — но редко
		_screen_t -= delta
		if _screen_t <= 0.0:
			_screen_t = 1.0 / IDLE_SCREEN_FPS
			screen.queue_redraw()
			_screen_vp.render_target_update_mode = SubViewport.UPDATE_ONCE


## Экран — SubViewport 320×240 с интерфейсом телефона (PhoneScreen).
func _build_screen() -> void:
	_screen_vp = SubViewport.new()
	_screen_vp.size = Vector2i(PhoneScreen.W, PhoneScreen.H)
	_screen_vp.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_screen_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_screen_vp)
	screen = PhoneScreen.new()
	_screen_vp.add_child(screen)


## Матовые материалы по ps2-style; экран светится сам и показывает интерфейс.
## Всё рисуется шейдером phone_viewmodel.gdshader — поверх тела Юрчика и мира, как оружие
## в Cry of Fear: смотришь вниз — телефон с рукой не уходит сквозь куртку
func _setup_materials() -> void:
	for mi: MeshInstance3D in skel.find_children("*", "MeshInstance3D", false, false):
		# рука с телефоном тени не отбрасывает (решение автора 2026-12-05: тень руки на полу лишняя)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if mi.name == "Screen":
			var sm := ShaderMaterial.new()
			sm.shader = VIEWMODEL_SHADER
			sm.set_shader_parameter("screen", true)
			sm.set_shader_parameter("screen_texture", _screen_vp.get_texture())
			mi.set_surface_override_material(0, sm)
			continue
		for i in mi.get_surface_override_material_count():
			var m := mi.get_active_material(i)
			if not m is StandardMaterial3D:
				continue
			var sm := ShaderMaterial.new()
			sm.shader = VIEWMODEL_SHADER
			sm.set_shader_parameter("albedo", (m as StandardMaterial3D).albedo_color)
			var tex := (m as StandardMaterial3D).albedo_texture
			sm.set_shader_parameter("use_texture", tex != null)
			if tex:
				sm.set_shader_parameter("albedo_texture", tex)
			mi.set_surface_override_material(i, sm)
