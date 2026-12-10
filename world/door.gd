extends Node3D
## Дверь на петлях: E — открыть / закрыть. Скрипт висит на самой модели створки,
## начало координат модели — ось петель, створка поворачивается вокруг вертикали.
##
## Как ощущается (открыть/закрыть — записи автора настоящей двери, скрип и «заперто» — из Cry of Fear;
## sounds/world/CREDITS.txt):
##  • открыть — щелчок защёлки и скрип: створка сперва чуть подаётся (защёлка), затем распахивается
##    с замедлением и в конце слегка качается на петлях;
##  • закрыть — створка разгоняется и хлопает о коробку (звук попадает точно в удар), отскакивает на
##    градус и садится на место;
##  • заперта (locked) — ручка дёргается, створка дрожит в коробке, звук запертой защёлки.
## У створки есть коллизия (AnimatableBody3D): закрытая дверь не пускает, открывающаяся толкает.
## Свет через дверь работает сам: закрытая створка отбрасывает тень и отрезает свет комнаты.

@export var closed_yaw := 0.0          ## поворот закрытой двери, градусы
@export var open_yaw := 85.0           ## поворот открытой двери, градусы
@export var locked := false
@export var open_time := 1.15
@export var close_time := 0.6
@export var leaf_thickness := 0.045    ## толщина коллизии створки (у модели в рамку входит ручка)
@export var hint_open := "Открыть"
@export var hint_close := "Закрыть"
@export var hint_locked := "Заперто"

## Открыть и закрыть — записи автора настоящей двери (sounds/world/CREDITS.txt).
const OPEN_SOUNDS := [preload("res://sounds/world/door_open.wav")]
const CLOSE_SOUNDS := [preload("res://sounds/world/door_close.wav")]
const CREAK_SOUNDS := [preload("res://sounds/world/door_creak1.wav"), preload("res://sounds/world/door_creak2.wav")]
const LOCKED_SOUNDS := [preload("res://sounds/world/door_locked1.wav"), preload("res://sounds/world/door_locked2.wav")]
## Через сколько секунд от начала звука хлопка — сам удар (пик громкости), чтобы совпал с касанием коробки.
const CLOSE_HIT := [0.47]
## В записи открывания: щелчок ручки в начале, защёлка отходит через OPEN_RELEASE секунд —
## в этот момент створка трогается с места.
const OPEN_RELEASE := 0.28

var is_open := false
var _tried := false
var _body: AnimatableBody3D
var _snd: AudioStreamPlayer3D
var _creak: AudioStreamPlayer3D
var _tween: Tween
var _base_xf: Transform3D


func _ready() -> void:
	# Godot читает поворот 180° как −180°: тот же угол, но анимация к closed_yaw/open_yaw
	# крутила бы створку на полный оборот. Приводим поворот к ближайшему к closed_yaw.
	var c0 := deg_to_rad(closed_yaw)
	rotation.y = c0 + angle_difference(c0, rotation.y)
	_base_xf = transform
	is_open = not locked and absf(angle_difference(rotation.y, deg_to_rad(closed_yaw))) > deg_to_rad(4.0)
	_snd = AudioStreamPlayer3D.new()
	_snd.unit_size = 3.0
	_snd.max_db = 3.0
	add_child(_snd)
	_snd.position = _leaf_box().get_center() # звук от середины створки
	_creak = AudioStreamPlayer3D.new()
	_creak.unit_size = 2.5
	_creak.volume_db = -6.0
	add_child(_creak)
	_creak.position = _snd.position
	_make_body()
	set_physics_process(false) # коллизия догоняет створку, только пока та движется


## Коробка створки в своих координатах (по всем мешам модели, ручка обрезается до leaf_thickness).
func _leaf_box() -> AABB:
	var box := AABB()
	var first := true
	for m: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		if m.get_parent() != self:
			continue # полотенце, пакет и прочее, что висит на двери
		var a := (global_transform.affine_inverse() * m.global_transform) * m.get_aabb()
		box = a if first else box.merge(a)
		first = false
	return box


func _make_body() -> void:
	var box := _leaf_box()
	var size := box.size
	# самая тонкая ось — толщина створки
	var thin := 0 if size.x < size.z else 2
	size[thin] = minf(size[thin], leaf_thickness)
	_body = AnimatableBody3D.new()
	_body.name = "LeafBody"
	_body.top_level = true
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	cs.shape = shape
	cs.position = box.get_center()
	_body.add_child(cs)
	add_child(_body)
	_body.global_transform = global_transform


func _physics_process(_delta: float) -> void:
	_body.global_transform = global_transform


func get_hint() -> String:
	if locked:
		return hint_locked if _tried else hint_open
	return hint_close if is_open else hint_open


func interact(_player: Node) -> void:
	if locked:
		_rattle()
	elif is_open:
		_close()
	else:
		_open()


func _play(list: Array, from := 0.0) -> int:
	var i := randi() % list.size()
	_snd.stream = list[i]
	_snd.pitch_scale = randf_range(0.94, 1.04)
	_snd.play(from)
	return i


## Новое движение створки: пока оно идёт, коллизия каждый тик физики встаёт по створке.
func _yaw_tween() -> Tween:
	if _tween:
		_tween.kill()
	_tween = create_tween()
	set_physics_process(true)
	_tween.finished.connect(_on_moved)
	return _tween


func _on_moved() -> void:
	_body.global_transform = global_transform
	set_physics_process(false)


func _open() -> void:
	is_open = true
	var c := deg_to_rad(closed_yaw)
	var o := deg_to_rad(open_yaw)
	var dir := signf(o - c)
	var t := _yaw_tween()
	# закрытая дверь — сперва ручка и защёлка; приоткрытая просто идёт на петлях
	var latched := absf(angle_difference(rotation.y, c)) < deg_to_rad(2.0)
	if latched:
		_play(OPEN_SOUNDS)
	# скрип петель, пока створка идёт (тише щелчка защёлки)
	get_tree().create_timer(OPEN_RELEASE + 0.05 if latched else 0.0).timeout.connect(func() -> void:
		if is_open:
			_creak.stream = CREAK_SOUNDS[randi() % CREAK_SOUNDS.size()]
			_creak.pitch_scale = randf_range(0.9, 1.05)
			_creak.play())
	# ручка нажата — створка стоит, защёлка отходит — створка чуть подаётся и идёт
	if latched:
		t.tween_interval(OPEN_RELEASE - 0.04)
		t.tween_property(self, "rotation:y", c + dir * deg_to_rad(2.5), 0.1).set_trans(Tween.TRANS_SINE)
	# распахивается с замедлением, в конце качается на петлях
	t.tween_property(self, "rotation:y", o + dir * deg_to_rad(2.0), open_time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(self, "rotation:y", o - dir * deg_to_rad(0.6), 0.35).set_trans(Tween.TRANS_SINE)
	t.tween_property(self, "rotation:y", o, 0.4).set_trans(Tween.TRANS_SINE)


func _close() -> void:
	is_open = false
	var c := deg_to_rad(closed_yaw)
	var dir := signf(deg_to_rad(open_yaw) - c)
	# время по оставшемуся углу: приоткрытую дверь не закрываешь целую секунду
	var share := clampf(absf(angle_difference(rotation.y, c)) / absf(deg_to_rad(open_yaw - closed_yaw)), 0.3, 1.0)
	var time := close_time * share
	_creak.stop()
	var t := _yaw_tween()
	var i := randi() % CLOSE_SOUNDS.size()
	t.tween_property(self, "rotation:y", c, time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.parallel().tween_callback(func() -> void:
		_snd.stream = CLOSE_SOUNDS[i]
		_snd.pitch_scale = randf_range(0.94, 1.04)
		# быстрее, чем до удара в записи, — запись с середины, чтобы удар совпал с касанием
		_snd.play(maxf(CLOSE_HIT[i] - time, 0.0))).set_delay(maxf(time - CLOSE_HIT[i], 0.0))
	# удар о коробку: отскок и посадка
	t.tween_property(self, "rotation:y", c + dir * deg_to_rad(1.2), 0.06).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	t.tween_property(self, "rotation:y", c, 0.1).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)


## Заперто: дёргаешь ручку — створка дрожит в коробке.
func _rattle() -> void:
	_tried = true
	_play(LOCKED_SOUNDS)
	transform = _base_xf
	_yaw_tween()
	var base := _base_xf.basis.get_euler().y
	for a: float in [0.5, -0.35, 0.45, -0.2, 0.25, 0.0]:
		_tween.tween_property(self, "rotation:y", base + deg_to_rad(a), 0.045).set_trans(Tween.TRANS_SINE)
