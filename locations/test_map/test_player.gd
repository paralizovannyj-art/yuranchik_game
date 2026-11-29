extends "res://characters/player/player.gd"
## Игрок тестовой карты: передвижение Cry of Fear (characters/player/player.gd) + отладка.
## WASD — ходьба, Shift — спринт, Ctrl/C — присесть, Пробел — прыжок,
## Alt + направление (или двойное нажатие) — рывок,
## F — фонарик, L — день/ночь, R — вернуться на старт, Esc — отпустить мышь.
## Телефон (как в Cry of Fear): Q — достать/убрать, ЛКМ — SMS/фонарик, ПКМ — удар,
## T — прислать тестовое SMS.
## Меню телефона (как раньше): Tab — открыть / закрыть; стрелки и колесо — листать,
## ЛКМ / Enter / E — выбрать, ПКМ / Backspace — назад, Tab / Esc — закрыть. Ходить можно.

@export var day_ambient := 0.45
@export var night_ambient := 0.02

@onready var flashlight: SpotLight3D = $Head/Flashlight
@onready var hud: Label = $HUD/Info
@onready var phone: Node3D = $Head/Camera3D/Phone

var _spawn: Transform3D
var _night := false


func _ready() -> void:
	super._ready()
	_spawn = global_transform
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	_apply_day_night()


## Тестовые СМС на T — по кругу.
const TEST_SMS := [
	["Мама", "Юра, ты где? Уже темно, иди домой"],
	["Димон", "Ты дома? Тут во дворе кто-то ходит, не выходи"],
	["Kyivstar", "Ваш баланс: 0,40 грн. Пополните счёт."],
]
var _test_sms := 0


## Пока меню телефона открыто, клавиши сначала идут в него (мышь вертит камерой как обычно).
func _input(event: InputEvent) -> void:
	if phone.ui_input(event):
		get_viewport().set_input_as_handled()
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_TAB:
		phone.open_ui()
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	super._unhandled_input(event)
	if event is InputEventMouseButton and event.pressed:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif event.button_index == MOUSE_BUTTON_LEFT:
			phone.primary()
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			phone.secondary()
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_F:
				flashlight.visible = not flashlight.visible
			KEY_L:
				_night = not _night
				_apply_day_night()
			KEY_R:
				_respawn()
			KEY_Q:
				phone.toggle()
			KEY_T:
				var m: Array = TEST_SMS[_test_sms % TEST_SMS.size()]
				_test_sms += 1
				phone.receive_sms(m[0], m[1])


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	if global_position.y < -20.0:
		_respawn()

	var p := global_position
	var state := "спринт" if sprinting else ("без сил" if exhausted else ("присел" if ducking else "шаг"))
	if _is_fallen():
		state = "упал"
	hud.text = "Тестовая карта   WASD ходьба · Shift спринт · Ctrl/C присесть · Пробел прыжок · Alt+направление рывок · F фонарик · L день/ночь · R старт\n" \
		+ "Телефон: Q достать/убрать · ЛКМ SMS/фонарик · ПКМ удар · T новое SMS · Tab меню телефона\n" \
		+ "x %.1f  y %.2f  z %.1f   скорость %.2f м/с   %s%s   пол: %s\n" % [p.x, p.y, p.z, Vector2(velocity.x, velocity.z).length(), state, "  · лестница" if on_stairs else "", _surface()] \
		+ "выносливость %d   здоровье %d%s   %s" % [int(stamina), int(health), "  · хромает" if is_low_health() else "", "ночь" if _night else "сумерки"]


func _on_died() -> void:
	_respawn()


func _respawn() -> void:
	global_transform = _spawn
	velocity = Vector3.ZERO
	health = max_health
	stamina = 100.0
	exhausted = false
	sprinting = false


func _apply_day_night() -> void:
	var env_node := get_tree().current_scene.get_node_or_null("Environment/WorldEnvironment") as WorldEnvironment
	var moon := get_tree().current_scene.get_node_or_null("Environment/Moon") as DirectionalLight3D
	if env_node and env_node.environment:
		env_node.environment.ambient_light_energy = night_ambient if _night else day_ambient
	if moon:
		moon.light_energy = 0.03 if _night else 0.5
