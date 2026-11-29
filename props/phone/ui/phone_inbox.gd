## Почта и часы телефона Юрчика: СМС, закреплённое задание, время на экране и короткие звуки.
## Раньше это жило в общем автозагрузчике Game (удалён при очистке 2026-11-29); теперь только для телефона.
## Всё статическое: телефон может пересоздаваться, а переписка остаётся.
class_name PhoneInbox
extends RefCounted

const CLOCK_START := 2 * 60 + 41                ## во сколько начинается ночь на часах телефона, мин
const SOUNDS := "res://sounds/phone/%s.wav"

static var objective := ""                      ## текущее задание (закреплено в «Сообщениях»)
static var objective_read := true
static var messages: Array[Dictionary] = []     ## СМС, новые первыми: [{from, text, time, read}]
static var _streams := {}


static func set_objective(line: String) -> void:
	if line == objective:
		return
	objective = line
	objective_read = false


## Прислать СМС в телефон Юрчика.
static func text(from: String, body: String) -> Dictionary:
	var msg := {"from": from, "text": body, "time": clock_text(), "read": false}
	messages.push_front(msg)
	return msg


static func unread_count() -> int:
	var n := 0 if objective_read or objective == "" else 1
	for m: Dictionary in messages:
		if not m["read"]:
			n += 1
	return n


## Время на часах телефона: ночь идёт с момента запуска игры.
static func clock_text() -> String:
	var m := CLOCK_START + int(Time.get_ticks_msec() / 60000.0)
	@warning_ignore("integer_division")
	return "%02d:%02d" % [(m / 60) % 24, m % 60]


## Короткий звук телефона «в голове» игрока (sounds/phone/<sound>.wav).
static func sfx(sound: String, volume_db := 0.0, pitch_var := 0.07) -> void:
	if not _streams.has(sound):
		var path := SOUNDS % sound
		_streams[sound] = load(path) if ResourceLoader.exists(path) else null
	var tree := Engine.get_main_loop() as SceneTree
	if _streams[sound] == null or tree == null:
		return
	var p := AudioStreamPlayer.new()
	p.stream = _streams[sound]
	p.volume_db = volume_db
	p.pitch_scale = 1.0 + randf_range(-pitch_var, pitch_var)
	tree.root.add_child(p)
	p.finished.connect(p.queue_free)
	p.play()
