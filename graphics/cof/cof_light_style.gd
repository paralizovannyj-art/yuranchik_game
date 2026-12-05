@tool
class_name CofLightStyle
extends Node
## Стиль (мерцание) лампы карты Cry of Fear — как ключи style / pattern у энтити light
## (dlls/lights.cpp: GetStdLightStyle, CLight) и как их считает движок (gl_rlight.c, R_AnimateLight):
## - стиль — строка букв, 10 букв в секунду по кругу; «a» — темно, «m» — обычно, «z» — почти вдвое ярче;
##   яркость = (буква − «a») × 22 / 256 (в движке d_lightstylevalue, 256 = 1.0);
## - свой шаблон (pattern) важнее номера стиля;
## - лампу можно включать/выключать (use, как targetname в игре); при этом есть свои стили
##   «выключена», «включается», «выключается» и время перехода (turnontime / turnofftime).
## В игре стиль меняет карту освещения; здесь — силу света лампы-родителя (Light3D) или
## узла из light. Поставить дочерним узлом к OmniLight3D / SpotLight3D / CofLight.

const STYLES := [
	"m",  # 0 обычный
	"mmnmmommommnonmmonqnmmo",  # 1 мерцание
	"abcdefghijklmnopqrstuvwxyzyxwvutsrqponmlkjihgfedcba",  # 2 медленная сильная пульсация
	"mmmmmaaaaammmmmaaaaaabcdefgabcdefg",  # 3 свеча
	"mamamamamama",  # 4 быстрый стробоскоп
	"jklmnopqrstuvwxyzyxwvutsrqponmlkj",  # 5 мягкая пульсация
	"nmonqnmomnmomomno",  # 6 мерцание 2
	"mmmaaaabcdefgmmmmaaaammmaamm",  # 7 свеча 2
	"mmmaaammmaaammmabcdefaaaammmmabcdefmmmaaaa",  # 8 свеча 3
	"aaaaaaaazzzzzzzz",  # 9 медленный стробоскоп
	"mmamammmmammamamaaamammma",  # 10 мигающая лампа дневного света
	"abcdefghijklmnopqrrqponmlkjihgfedcba",  # 11 медленная пульсация без черноты
	"mmnnmmnnnmmnn",  # 12 свет под водой
	"a",  # 13 выключено
	"aabbccddeeffgghhiijjkkllmmmmmmmmmmmmmm",  # 14 медленное включение
	"abcdefghijklmmmmmmmmmmmmmmmmmmmmmmmmmm",  # 15 среднее включение
	"acegikmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm",  # 16 быстрое включение
	"llkkjjiihhggffeeddccbbaaaaaaaaaaaaaaaa",  # 17 медленное выключение
	"lkjihgfedcbaaaaaaaaaaaaaaaaaaaaaaaaaaa",  # 18 среднее выключение
	"kigecaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",  # 19 быстрое выключение
]

enum State { ON, OFF, TURN_ON, TURN_OFF }

## Свет, который мерцает. Пусто — родитель.
@export var light: Light3D
## Номер стиля, пока лампа включена (style у light; у «переключаемых» — m_iOnStyle).
@export_enum("0 обычный", "1 мерцание", "2 сильная пульсация", "3 свеча", "4 быстрый стробоскоп",
	"5 мягкая пульсация", "6 мерцание 2", "7 свеча 2", "8 свеча 3", "9 медленный стробоскоп",
	"10 лампа дневного света", "11 пульсация без черноты", "12 под водой", "13 выключено",
	"14 медленное включение", "15 среднее включение", "16 быстрое включение",
	"17 медленное выключение", "18 среднее выключение", "19 быстрое выключение") var style := 0
## Свой шаблон букв a…z (pattern). Если задан — важнее style.
@export var pattern := ""
## Стиль выключенной лампы (m_iOffStyle; 0 — «a», темно).
@export_range(0, 19) var off_style := 0
## Стиль во время включения / выключения (0 — «a» / «m», как в игре).
@export_range(0, 19) var turn_on_style := 0
@export_range(0, 19) var turn_off_style := 0
## Сколько секунд длится включение / выключение (0 — сразу).
@export var turn_on_time := 0.0
@export var turn_off_time := 0.0
## Начинает выключенной (флаг «Initially dark»).
@export var start_off := false

var state := State.ON
var _base_energy := -1.0
var _current := "m"
var _state_end := -1.0


func _ready() -> void:
	if light == null:
		light = get_parent() as Light3D
	state = State.OFF if start_off else State.ON
	_set_correct_style()


## Включить/выключить (Use у энтити light).
func use() -> void:
	match state:
		State.ON, State.TURN_ON:
			if turn_off_time > 0.0:
				state = State.TURN_OFF
				_state_end = _now() + turn_off_time
			else:
				state = State.OFF
		State.OFF, State.TURN_OFF:
			if turn_on_time > 0.0:
				state = State.TURN_ON
				_state_end = _now() + turn_on_time
			else:
				state = State.ON
	_set_correct_style()


## Значение стиля сейчас (1.0 ≈ «m»).
static func value_at(map: String, time: float) -> float:
	if map.is_empty():
		return 1.0
	var i := int(time * 10.0) % map.length()
	return float((map.unicode_at(i) - 97) * 22) / 256.0


func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


## SetCorrectStyle
func _set_correct_style() -> void:
	match state:
		State.ON:
			_current = pattern if not pattern.is_empty() else (STYLES[style] if style > 0 else "m")
		State.OFF:
			_current = STYLES[off_style] if off_style > 0 else "a"
		State.TURN_ON:
			_current = STYLES[turn_on_style] if turn_on_style > 0 else "a"
		State.TURN_OFF:
			_current = STYLES[turn_off_style] if turn_off_style > 0 else "m"


func _process(_delta: float) -> void:
	if light == null or Engine.is_editor_hint():
		return
	if _state_end >= 0.0 and _now() >= _state_end:
		_state_end = -1.0
		state = State.ON if state == State.TURN_ON else (State.OFF if state == State.TURN_OFF else state)
		_set_correct_style()
	if _base_energy < 0.0:
		_base_energy = light.light_energy
	light.light_energy = _base_energy * value_at(_current, _now())
