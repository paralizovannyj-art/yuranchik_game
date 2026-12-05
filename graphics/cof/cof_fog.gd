class_name CofFog
extends Node
## Туман из Cry of Fear — env_fog (effects.cpp, CEnvFog; клиент — hud_msg.cpp SetFog, hud_redraw.cpp,
## tri.cpp RenderFog/BlackFog; на картах CoF их 23). Меняет туман окружения (Environment) сцены:
## - линейный от startdist до enddist (юниты, 1 юнит = 2.54 см), как glFog GL_LINEAR;
## - цвет rendercolor (на картах CoF почти всегда 0 0 0 — чёрный; к тому же BlackFog в tri.cpp
##   перекрашивает туман движка в чёрный);
## - fadein: дальняя граница съезжает с 30000 юнитов (FOG_LIMIT) до enddist за fadein секунд;
## - fadeout: граница уезжает обратно к 30000, потом туман выключается;
## - holdtime: через столько секунд после включения туман сам выключается (0 — не выключается);
## - без имени (active при запуске) — включён сразу, как энтити без targetname.
## startdist или enddist = 0 в игре заменяются на 1.
## BlackFog (tri.cpp): прозрачное (спрайты, прозрачные объекты и модели, частицы) в этом тумане
## тонет не в его цвете, а в чёрном; под водой туман на прозрачное не действует. Для этого туман
## передаётся в общий параметр шейдеров cof_black_fog (shaders/cof_black_fog.gdshaderinc).

const UNIT := 0.0254
const FOG_LIMIT := 30000.0

@export var startdist := 100
@export var enddist := 1000
@export var rendercolor := Color8(0, 0, 0)
@export var fadein := 0.0
@export var fadeout := 0.0
@export var holdtime := 0.0
@export var active := true

var _env: Environment
var _start := 0.0
var _end := 0.0
var _final_end := 0.0
var _fade := 0.0  # g_fFadeDuration: >0 появляется, <0 уходит
var _on := false
var _timer := -1.0
var _after: Callable
static var _black := Vector4.ZERO  # начало, конец (м), включён
static var underwater := false  # камера под водой (ставит CofUnderwater)


## Передать туман для прозрачного в шейдеры (под водой — выключен, как BlackFog).
static func push_black_fog() -> void:
	var v := _black
	if underwater:
		v.z = 0.0
	RenderingServer.global_shader_parameter_set(&"cof_black_fog", v)


func _ready() -> void:
	if startdist == 0:
		startdist = 1
	if enddist == 0:
		enddist = 1
	_find_env.call_deferred()
	if active:
		turn_on.call_deferred()


func _find_env() -> void:
	if _env:
		return
	var we := get_tree().root.find_children("*", "WorldEnvironment", true, false)
	if not we.is_empty():
		_env = (we[0] as WorldEnvironment).environment
	elif get_viewport().world_3d:
		_env = get_viewport().world_3d.environment


func turn_on() -> void:
	_on = true
	if fadein > 0.0:
		_send(fadein, startdist, enddist)
		_schedule(fadein, _fade_in_done)
	else:
		_send(0.0, startdist, enddist)
		if holdtime > 0.0:
			_schedule(holdtime, turn_off)


func turn_off() -> void:
	_on = false
	if fadeout > 0.0:
		_send(-fadeout, startdist, enddist)
		_schedule(fadeout, func() -> void: _send(0.0, 0, 0))
	else:
		_send(0.0, 0, 0)
		_timer = -1.0


func toggle() -> void:
	if _on:
		turn_off()
	else:
		turn_on()


func _fade_in_done() -> void:
	_send(0.0, startdist, enddist)
	if holdtime > 0.0:
		_schedule(holdtime, turn_off)


func _schedule(t: float, f: Callable) -> void:
	_timer = t
	_after = f


## MsgFunc_SetFog
func _send(fade: float, s: int, e: int) -> void:
	_fade = fade
	_start = s
	if fade > 0.0:
		_final_end = e
		_end = FOG_LIMIT
	elif fade < 0.0:
		_final_end = e
		_end = e
	else:
		_end = e
	_apply()


func _process(delta: float) -> void:
	if _timer >= 0.0:
		_timer -= delta
		if _timer < 0.0 and _after.is_valid():
			_after.call()
	if _fade != 0.0:
		_end -= (FOG_LIMIT - _final_end) * delta / _fade
		_end = clampf(_end, _final_end, FOG_LIMIT)
		_apply()


func _apply() -> void:
	_find_env()
	if _env == null:
		return
	var on := _start > 0.0 and _end > 0.0
	_black = Vector4(_start * UNIT, _end * UNIT, 1.0 if on else 0.0, 0.0)
	push_black_fog()
	_env.fog_enabled = on
	if not on:
		return
	_env.fog_mode = Environment.FOG_MODE_DEPTH
	_env.fog_density = 1.0
	_env.fog_light_color = rendercolor
	_env.fog_light_energy = 1.0
	_env.fog_depth_curve = 1.0
	_env.fog_depth_begin = _start * UNIT
	_env.fog_depth_end = _end * UNIT
