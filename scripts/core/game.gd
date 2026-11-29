## Game — общий менеджер игры (автозагрузка, доступен отовсюду как Game).
## Хранит то, что переживает смену уровня: инвентарь, здоровье, флаги сюжета, статистику, чекпойнт.
## Здесь же — база предметов и переходы между уровнями. Звуков в игре нет (все удалены 2026-11-29).
extends Node

signal inventory_changed
signal health_changed
signal said(text: String)                       ## короткая реплика (на экран сейчас не выводится — HUD её не показывает)
signal objective_changed(text: String)          ## новое задание: приходит в телефон закреплённой СМС
signal message_received(msg: Dictionary)         ## новая СМС в телефоне
signal noise(pos: Vector3, radius: float)       ## шум, который слышат враги

const MENU_SCENE := "res://scenes/ui/main_menu.tscn"
const ROOM_LEVEL := "res://scenes/levels/apartment.tscn"   ## квартира 47 с комнатой Юрчика
const FIRST_LEVEL := ROOM_LEVEL                 ## двор и подъезд удалены 2026-11-28 — игра начинается в квартире
const GRID := Vector2i(8, 5)                    ## размер сетки инвентаря (клеток)
const MAX_HP := 100.0
const CLOCK_START := 2 * 60 + 41                ## во сколько начинается ночь на часах телефона, мин

## База предметов: id -> {name, size: Vector2i (клеток в сумке), desc, heal / key}.
## Пока пусто — все предметы удалены из игры 2026-11-29, сумка (I) осталась и ждёт новых.
const ITEMS := {}

var inventory: Array[Dictionary] = []           ## [{id, pos: Vector2i, rot: bool}]
var hp := MAX_HP
var flags := {}
var stats := {"kills": 0, "time": 0.0, "deaths": 0, "steps": 0}
var objective := ""                             ## текущее задание (закреплено в «Сообщениях»)
var objective_read := true
var messages: Array[Dictionary] = []            ## СМС в телефоне, новые первыми: [{from, text, time, read}]
var hints := {}                                 ## сколько раз уже показана каждая подсказка (на всю сессию)
var checkpoint := {}
var in_game := false
var god := false                                ## отладка: Юрчик не получает урона


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _process(delta: float) -> void:
	if in_game and not get_tree().paused:
		stats["time"] += delta


# ----------------------------------------------------------------------------- инвентарь
func item_name(id: String) -> String:
	return ITEMS[id]["name"] if ITEMS.has(id) else id


func entry_size(e: Dictionary) -> Vector2i:
	var s: Vector2i = ITEMS[e["id"]]["size"]
	return Vector2i(s.y, s.x) if e["rot"] else s


## Свободно ли место под предмет размера size в клетке pos (ignore — запись, которую не учитываем).
func fits(size: Vector2i, pos: Vector2i, ignore: Dictionary = {}) -> bool:
	if pos.x < 0 or pos.y < 0 or pos.x + size.x > GRID.x or pos.y + size.y > GRID.y:
		return false
	var r := Rect2i(pos, size)
	for e: Dictionary in inventory:
		if not ignore.is_empty() and is_same(e, ignore):
			continue
		if r.intersects(Rect2i(e["pos"], entry_size(e))):
			return false
	return true


func add_item(id: String) -> bool:
	var base: Vector2i = ITEMS[id]["size"]
	for rot: bool in [false, true]:
		var size := Vector2i(base.y, base.x) if rot else base
		for y in GRID.y:
			for x in GRID.x:
				if fits(size, Vector2i(x, y)):
					inventory.append({"id": id, "pos": Vector2i(x, y), "rot": rot})
					inventory_changed.emit()
					return true
	return false


func has_item(id: String) -> bool:
	return count(id) > 0


func count(id: String) -> int:
	var n := 0
	for e: Dictionary in inventory:
		if e["id"] == id:
			n += 1
	return n


func remove_item(id: String) -> bool:
	for i in inventory.size():
		if inventory[i]["id"] == id:
			inventory.remove_at(i)
			inventory_changed.emit()
			return true
	return false


func remove_entry(e: Dictionary) -> void:
	for i in inventory.size():
		if is_same(inventory[i], e):
			inventory.remove_at(i)
			inventory_changed.emit()
			return


## Использовать предмет из инвентаря. Возвращает текст-пояснение, если использовать нельзя.
func use_entry(e: Dictionary) -> String:
	var d: Dictionary = ITEMS[e["id"]]
	if d.has("heal"):
		if hp >= MAX_HP:
			return "Здоровье и так в порядке."
		heal(d["heal"])
		remove_entry(e)
		return ""
	if d.has("key"):
		return "Ключ сработает сам — подойди к нужной двери."
	return "Это нельзя использовать."


func heal(amount: float) -> void:
	hp = minf(hp + amount, MAX_HP)
	health_changed.emit()


# ----------------------------------------------------------------------------- сообщения
func say(line: String) -> void:
	said.emit(line)


func set_objective(line: String) -> void:
	if line == objective:
		return
	objective = line
	objective_read = false
	objective_changed.emit(line)


## Прислать СМС в телефон Юрчика.
func text(from: String, body: String) -> void:
	var msg := {"from": from, "text": body, "time": clock_text(), "read": false}
	messages.push_front(msg)
	message_received.emit(msg)


func unread_count() -> int:
	var n := 0 if objective_read or objective == "" else 1
	for m: Dictionary in messages:
		if not m["read"]:
			n += 1
	return n


## Время на часах телефона: ночь идёт вместе с игровым временем.
func clock_text() -> String:
	var m := CLOCK_START + int(stats["time"] / 60.0)
	@warning_ignore("integer_division")          # нужны целые часы
	return "%02d:%02d" % [(m / 60) % 24, m % 60]


## true, пока подсказка key показана меньше times раз; каждый вызов с true засчитывается как показ.
func hint(key: String, times := 1) -> bool:
	var n: int = hints.get(key, 0)
	if n >= times:
		return false
	hints[key] = n + 1
	return true


func emit_noise(pos: Vector3, radius: float) -> void:
	noise.emit(pos, radius)


# ----------------------------------------------------------------------------- эффекты
## Стоп-кадр при попадании — удар ощущается тяжелее.
func hitstop(duration := 0.06) -> void:
	Engine.time_scale = 0.05
	await get_tree().create_timer(duration, true, false, true).timeout
	Engine.time_scale = 1.0


## Облачко «крови»/осколков в точке попадания.
func fx_burst(at: Vector3, color := Color(0.35, 0.02, 0.02), amount := 10, speed := 2.5) -> void:
	var scene := get_tree().current_scene
	if scene == null:
		return
	var p := CPUParticles3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(0.05, 0.05)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
	quad.material = mat
	p.mesh = quad
	p.amount = amount
	p.lifetime = 0.5
	p.one_shot = true
	p.explosiveness = 1.0
	p.direction = Vector3.UP
	p.spread = 70.0
	p.initial_velocity_min = speed * 0.4
	p.initial_velocity_max = speed
	p.gravity = Vector3(0, -9, 0)
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.4
	scene.add_child(p)
	p.global_position = at
	p.emitting = true
	get_tree().create_timer(1.2).timeout.connect(p.queue_free)


# ----------------------------------------------------------------------------- ход игры
func new_game(level := FIRST_LEVEL) -> void:
	inventory.clear()
	flags.clear()
	hp = MAX_HP
	stats = {"kills": 0, "time": 0.0, "deaths": 0, "steps": 0}
	objective = ""
	objective_read = true
	messages.clear()
	checkpoint = {}
	goto_level(level)


## Отладка: новая игра сразу в комнате Юрчика (пункт меню и клавиша Home в игре — только при запуске из редактора).
## Не F9: F5–F12 заняты редактором Godot (F9 у него — «заморозить игру»).
func start_in_room() -> void:
	new_game(ROOM_LEVEL)
	flags["start_in_room"] = true


func _unhandled_input(event: InputEvent) -> void:
	if not OS.is_debug_build() or not in_game or not event is InputEventKey:
		return
	if event.pressed and not event.echo and event.keycode == KEY_HOME:
		get_viewport().set_input_as_handled()
		start_in_room.call_deferred()            # не менять сцену посреди обработки нажатия


func goto_level(path: String) -> void:
	Engine.time_scale = 1.0
	get_tree().paused = false
	in_game = true
	get_tree().change_scene_to_file(path)


## Запомнить состояние на входе в уровень: после смерти начнём отсюда.
func save_checkpoint(level_path: String) -> void:
	checkpoint = {"level": level_path, "inventory": inventory.duplicate(true), "hp": maxf(hp, 40.0),
		"flags": flags.duplicate(true), "messages": messages.duplicate(true)}


func restart_from_checkpoint() -> void:
	if checkpoint.is_empty():
		new_game()
		return
	inventory.assign(checkpoint["inventory"].duplicate(true))
	flags = checkpoint["flags"].duplicate(true)
	hp = checkpoint["hp"]
	messages.assign(checkpoint["messages"].duplicate(true))
	inventory_changed.emit()
	goto_level(checkpoint["level"])


func to_menu() -> void:
	Engine.time_scale = 1.0
	get_tree().paused = false
	in_game = false
	get_tree().change_scene_to_file(MENU_SCENE)
