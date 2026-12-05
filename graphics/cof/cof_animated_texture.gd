class_name CofAnimatedTexture
extends Node
## Анимированная текстура Cry of Fear (R_TextureAnimation в gl_rsurf.cpp; на картах CoF 156 таких:
## мигающие вывески, экраны, огонь, вода по трубе). Повесить внутрь модели (ребёнком корня модели).
## Как в игре:
## - кадры +0, +1 … +9 сменяются 10 раз в секунду по общим часам игры (все такие текстуры
##   на карте идут в ногу);
## - второй набор +a, +b … +j — «включённое» состояние: когда объект переключён (alternate,
##   в игре — frame у func_wall_toggle, кнопок), показывается он; у второго набора своя анимация.
## Кадры можно задать списками или назвать картинки как в CoF: «+0имя.png», «+1имя.png»… —
## тогда узел сам найдёт остальные кадры рядом с картинкой материала.

const FPS := 10.0

## Обычные кадры (+0…+9). Пусто — искать по имени картинки материала.
@export var frames: Array[Texture2D] = []
## Кадры «включённого» состояния (+a…+j). Пусто — искать по имени.
@export var alt_frames: Array[Texture2D] = []
## Показывать второй набор (переключатель объекта).
@export var alternate := false

var _mats: Array = []  # [материал, обычные кадры, кадры alt]


func _ready() -> void:
	_setup.call_deferred()


func toggle() -> void:
	alternate = not alternate


func _setup() -> void:
	var root := get_parent()
	if root == null:
		return
	for o in CofFx.own_materials(root):
		var m: Material = o[2]
		var tex: Texture2D = CofFx.material_info(m).get("tex")
		var main := frames
		var alt := alt_frames
		if main.is_empty() and alt.is_empty():
			main = _sequence(tex, "0123456789")
			alt = _sequence(tex, "abcdefghij")
		elif tex and not (tex in frames or tex in alt_frames):
			continue
		if main.size() > 1 or alt.size() > 0:
			_mats.append([m, main, alt])
	set_process(not _mats.is_empty())


## Найти кадры по имени: «+0имя» → +0, +1, … пока есть файлы.
func _sequence(tex: Texture2D, chars: String) -> Array[Texture2D]:
	var out: Array[Texture2D] = []
	if tex == null or tex.resource_path.is_empty():
		return out
	var file := tex.resource_path.get_file()
	if not file.begins_with("+") or file.length() < 3:
		return out
	var dir := tex.resource_path.get_base_dir()
	var rest := file.substr(2)
	for c in chars:
		var p := dir.path_join("+" + c + rest)
		if not ResourceLoader.exists(p):
			p = dir.path_join("+" + c.to_upper() + rest)
			if not ResourceLoader.exists(p):
				break
		out.append(load(p))
	return out


func _process(_delta: float) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	for e in _mats:
		var list: Array = e[2] if alternate and not (e[2] as Array).is_empty() else e[1]
		if list.is_empty():
			continue
		# reletive = (int)(время * 10) % число кадров
		var i := int(t * FPS) % list.size()
		CofFx.set_texture(e[0], list[i])
