class_name CofScrollTexture
extends Node
## Ползущая текстура Cry of Fear — func_conveyor и текстуры «scroll…» (на картах CoF 100 конвейеров
## и 19 таких текстур: вода по желобу, лента, дым на стене). Повесить внутрь модели (ребёнком
## корня модели). Как в движке (ScrollOffset в GL_RSURF.C):
## - картинка сдвигается вдоль своей ширины на speed юнитов (пикселей текстуры) в секунду:
##   сдвиг = скорость × время / ширина картинки, по кругу;
## - при положительной скорости картинка едет в сторону уменьшения U (в игре знак скорости
##   прячется в rendercolor.r и разворачивается — так и оставлено);
## - toggle() разворачивает направление (как use у func_conveyor).
## Скорость 0 в игре заменяется на 100.

@export var speed := 100.0
## Ширина картинки в пикселях; 0 — взять у картинки материала.
@export var texture_width := 0

var _mats: Array = []  # [материал, исходный сдвиг, ширина]


func _ready() -> void:
	if speed == 0.0:
		speed = 100.0
	_setup.call_deferred()


func toggle() -> void:
	speed = -speed


func _setup() -> void:
	var root := get_parent()
	if root == null:
		return
	for o in CofFx.own_materials(root):
		var m: Material = o[2]
		var info := CofFx.material_info(m)
		var w := texture_width
		var tex: Texture2D = info.get("tex")
		if w <= 0:
			w = tex.get_width() if tex else 64
		_mats.append([m, info.get("offset", Vector2.ZERO), w])
	set_process(not _mats.is_empty())


func _process(_delta: float) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	for e in _mats:
		# speed = код скорости; если rendercolor.r == 0 (скорость положительная) — минус
		var s := -speed * t / float(e[2])
		s = fmod(s, -1.0) if s < 0.0 else fmod(s, 1.0)
		CofFx.set_offset(e[0], e[1] + Vector2(s, 0.0))
