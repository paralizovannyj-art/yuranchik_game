class_name CofSpark
extends Node3D
## Искры из проводки Cry of Fear — env_spark (buttons.cpp, CEnvSpark; на картах CoF их 44).
## Как в игре:
## - искра = R_SparkEffect (8 штрихов + вспышка рикошета, см. CofEngineFx) и звук
##   buttons/spark1…6.wav (случайный, громкость 0.25–0.75 × 0.4, затухание ATTN_NORM);
## - режимы (spawnflags): обычный — искрит сам; «вкл/выкл» (32) — use включает и выключает,
##   «сразу включён» (64); «по одной» (16) — use даёт одну искру, следующая не раньше max_delay;
## - между искрами 0.1 + случайное 0…max_delay секунд (первая — через 0.1 + 0…1.5 с);
##   max_delay 0 в игре заменяется на 1.5.

const SOUNDS := [
	preload("res://graphics/cof/sounds/spark1.wav"), preload("res://graphics/cof/sounds/spark2.wav"),
	preload("res://graphics/cof/sounds/spark3.wav"), preload("res://graphics/cof/sounds/spark4.wav"),
	preload("res://graphics/cof/sounds/spark5.wav"), preload("res://graphics/cof/sounds/spark6.wav"),
]

enum Mode { AUTO, TOGGLE, CYCLIC }

## AUTO — искрит всегда; TOGGLE — use включает/выключает (spawnflags 32); CYCLIC — use даёт одну искру (16).
@export var mode := Mode.AUTO
## Для TOGGLE: включён с начала (spawnflags 64).
@export var start_on := false
## MaxDelay
@export var max_delay := 1.5

var _on := false
var _next := -1.0
var _wait_until := 0.0


func _ready() -> void:
	if max_delay <= 0.0:
		max_delay = 1.5
	_on = mode == Mode.AUTO or (mode == Mode.TOGGLE and start_on)
	if _on:
		_next = 0.1 + randf_range(0.0, 1.5)


## Как use в игре.
func use() -> void:
	match mode:
		Mode.TOGGLE:
			_on = not _on
			_next = 0.1 + randf_range(0.0, max_delay) if _on else -1.0
		Mode.CYCLIC:
			if Time.get_ticks_msec() / 1000.0 >= _wait_until:
				spark()
				_wait_until = Time.get_ticks_msec() / 1000.0 + max_delay


## Одна искра (DoSpark).
func spark() -> void:
	var fx := CofEngineFx.of(self)
	fx.spark_effect(global_position)
	fx.sound(global_position, SOUNDS[int(randf() * 6.0) % 6], randf_range(0.25, 0.75) * 0.4, 0.8)


func _process(delta: float) -> void:
	if _next < 0.0:
		return
	_next -= delta
	if _next <= 0.0:
		spark()
		_next = 0.1 + randf_range(0.0, max_delay) if _on else -1.0
