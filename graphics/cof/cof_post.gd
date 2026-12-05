class_name CofPost
extends CanvasLayer
## Пост-обработка Cry of Fear поверх всей картинки (cof_post.gdshader).
## Поставить сцену cof_post.tscn в уровень — и эффект работает.
## Другие скрипты зовут: hurt(), set_tunnel(), grey_fade_in(), grey_fade_out(),
## set_grayscale().
## Искажение «вода» в игре было только на поверхности воды — оно в cof_water.gdshader.

## Сколько длится «туннель» при ранении: в игре health.cpp ставит +0.15 с.
const HURT_TIME := 0.15
## Время ухода в ч/б по умолчанию (DEAD_GRAYSCALE_TIME в gl_postprocess.cpp).
const GREY_TIME := 5.0

## Постоянная серость (как gl_grayscale). 0 — цвет, 1 — ч/б.
@export_range(0.0, 1.0) var grayscale := 0.0
## Шум экрана (cl_noiseamount в config.cfg игры = 0.6).
@export_range(0.0, 2.0) var noise_amount := 0.6
## Размытие-«туннель» включено постоянно (сообщение Blur в игре).
@export var tunnel := false
## Камера под водой (CofUnderwater): в игре под водой «туннель» тоже включён
## (hud_redraw.cpp, DrawBlurTest: waterlevel > 2).
var underwater := false

@onready var _rect: ColorRect = $Screen
var _mat: ShaderMaterial
var _hurt_until := -1.0
var _grey_from := 0.0
var _grey_to := 0.0
var _grey_t := 0.0
var _grey_len := 0.0
var _frame := 0


func _ready() -> void:
	_mat = _rect.material
	# так игрок и другие скрипты зовут эффекты, не зная, где лежит эта сцена:
	# get_tree().call_group("cof_post", "hurt")
	add_to_group("cof_post")


func _process(delta: float) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if _grey_len > 0.0:
		_grey_t = minf(_grey_t + delta, _grey_len)
		grayscale = lerpf(_grey_from, _grey_to, _grey_t / _grey_len)
		if _grey_t >= _grey_len:
			_grey_len = 0.0
	# в игре кадр шума выбирается заново каждый кадр отрисовки
	_frame += 1
	_mat.set_shader_parameter("frame_seed", float(_frame % 997))
	_mat.set_shader_parameter("grayscale", grayscale)
	_mat.set_shader_parameter("noise_amount", noise_amount)
	_mat.set_shader_parameter("blur_on", 1.0 if (tunnel or underwater or now < _hurt_until) else 0.0)


## Ранение: короткий рывок-«туннель» (0.15 с).
func hurt() -> void:
	_hurt_until = Time.get_ticks_msec() / 1000.0 + HURT_TIME


func set_underwater(on: bool) -> void:
	underwater = on


func set_tunnel(on: bool) -> void:
	tunnel = on


func set_grayscale(value: float) -> void:
	_grey_len = 0.0
	grayscale = clampf(value, 0.0, 1.0)


## Плавный уход в ч/б (смерть). Как GreyFade в игре: 5 с по умолчанию.
func grey_fade_in(seconds := GREY_TIME) -> void:
	_start_grey(1.0, seconds)


## Плавное возвращение цвета.
func grey_fade_out(seconds := GREY_TIME) -> void:
	_start_grey(0.0, seconds)


func _start_grey(target: float, seconds: float) -> void:
	_grey_from = grayscale
	_grey_to = target
	_grey_t = 0.0
	_grey_len = maxf(seconds, 0.001)
