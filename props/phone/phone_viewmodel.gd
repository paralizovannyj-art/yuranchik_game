extends Node3D
## Телефон в руках, как в Cry of Fear (dlls/CoF_MobilePhone.cpp из DeCoF).
## Вешается на Camera3D игрока. Управление вызывает игрок:
##   toggle()        — достать / убрать (draw_* / holster_*)
##   primary()       — режим SMS <-> фонарик (smstoflash / flashtosms)
##   secondary()     — удар кулаком с телефоном (sms_punch / flash_punch)
##   receive_sms(n)  — пришло сообщение n (1..7): вибрация, экран, «посмотреть»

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

## Скорость анимаций из v_mobile.qc отличается: Blender экспортирует их в 30 к/с,
## а в .qc у idle 15 к/с, у «посмотреть SMS» 35, у holster_flash 60 — длины уже учтены при экспорте.

@onready var model: Node3D = $Model
@onready var anim: AnimationPlayer = $Model/AnimationPlayer
@onready var skel: Skeleton3D = $Model/PhoneRig/Skeleton3D
@onready var light: SpotLight3D = $Flashlight

var out := false  # телефон в руке
var flash_mode := false  # m_iMobileFlashMode
var message := 1  # какой экран показан (m_iPhoneMessage)
var _busy_until := 0.0
var _sounds := {}


func _ready() -> void:
	model.visible = false
	light.visible = false
	for a in ["idle_sms", "idle_flash"]:
		anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
	anim.animation_finished.connect(_on_anim_finished)
	_setup_materials()
	_show_screen()
	for s in ["mobile_switch", "mobile_sms", "punch_swing", "punch_smack", "phone_vibrate", "low_battery_warn"]:
		var p := AudioStreamPlayer.new()
		p.stream = load("res://sounds/phone/%s.wav" % s)
		add_child(p)
		_sounds[s] = p


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func busy() -> bool:
	return _now() < _busy_until


func toggle() -> void:
	if busy():
		return
	if out:
		_play("holster_flash" if flash_mode else "holster_sms")
		_busy_until = _now() + 0.5
		_set_light(false)
		out = false
	else:
		out = true
		_play("draw_flash" if flash_mode else "draw_sms")
		model.visible = true
		_busy_until = _now() + 0.5
		if flash_mode:
			_set_light(true)


func primary() -> void:
	if not out or busy():
		return
	_busy_until = _now() + ACTION_COOLDOWN
	var to_flash := not flash_mode
	_play("smstoflash" if to_flash else "flashtosms")
	_after(SWITCH_SOUND_ON if to_flash else SWITCH_SOUND_OFF, func(): _sound("mobile_switch"))
	_after(FLASH_ON_DELAY if to_flash else FLASH_OFF_DELAY, func():
		flash_mode = to_flash
		_set_light(out and flash_mode))


func secondary() -> void:
	if not out or busy():
		return
	_busy_until = _now() + ACTION_COOLDOWN
	_play("flash_punch" if flash_mode else "sms_punch")
	_sound("punch_swing")
	_after(PUNCH_HIT_DELAY, _punch_hit)


func receive_sms(n: int) -> void:
	message = clampi(n, 1, 7)
	_show_screen()
	_sound("phone_vibrate")
	if out and not busy():
		_busy_until = _now() + 1.5
		_play("flash_looksms" if flash_mode else "sms_looksms")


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


func _show_screen() -> void:
	for c in skel.get_children():
		if c.name.begins_with("Screen_"):
			c.visible = c.name == "Screen_Msg%d" % message


## Матовые материалы по ps2-style; экраны и кнопки светятся сами (unshaded).
func _setup_materials() -> void:
	for mi: MeshInstance3D in skel.find_children("*", "MeshInstance3D", false, false):
		var glow := mi.name.begins_with("Screen_") or mi.name == "PhoneButtonsGlow"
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
			if glow:
				m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			if mi.name == "PhoneButtonsGlow":
				m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			mi.set_surface_override_material(i, m)
