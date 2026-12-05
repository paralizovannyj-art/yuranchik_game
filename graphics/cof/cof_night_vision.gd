class_name CofNightVision
extends Node3D
## Ночное видение Cry of Fear (открывается после прохождения; в игре включается кнопкой фонарика,
## флаг m_iFlashFlags & 64). Как в игре:
## - зелёный свет вокруг игрока (view.cpp): динамический свет радиусом 900 юнитов (22.9 м),
##   цвет (0.1, 0.9, 0.1), стоит в ногах-центре игрока (на 28 юнитов ниже глаз), пересоздаётся
##   каждый кадр — поэтому идёт за игроком без задержки;
## - картинка на 60 % серая (gl_postprocess.cpp, GetGrayscaleFactor: grayscale = 0.6) — через CofPost;
## - поверх экрана зелёная пелена цвета (33, 177, 120) (HUDControl, m_pOverlay): прозрачность VGUI
##   192…197 каждый кадр случайно — то есть видно на 23–25 %, пелена слегка мерцает.
## Модель очков nv_goggles.mdl в CoF к ночному видению не относится — это «шлем» (head shield)
## из меню-книги, его здесь нет.
## Включать: use() или on = true. Узел поставить куда угодно в уровень (свет идёт за камерой).

const UNIT := 0.0254
const OVERLAY := Color8(33, 177, 120)
const GRAYSCALE := 0.6
const EYE_HEIGHT := 28.0  # VEC_VIEW: глаза на 28 юнитов выше центра игрока

@export var on := false:
	set(v):
		if on == v:
			return
		on = v
		if is_inside_tree():
			_switch()

var _light: OmniLight3D
var _layer: CanvasLayer
var _rect: ColorRect
var _saved_grey := 0.0


func _ready() -> void:
	_light = OmniLight3D.new()
	_light.top_level = true
	_light.omni_range = 900.0 * UNIT
	_light.omni_attenuation = 0.0  # как dlight движка: падает линейно к краю
	_light.light_color = Color(0.1 / 0.9, 1.0, 0.1 / 0.9)
	_light.light_energy = 0.9
	_light.light_specular = 0.0  # динамический свет: на моделях ложится как фонарик (cos)
	_light.shadow_enabled = false
	_light.visible = false
	add_child(_light)
	_layer = CanvasLayer.new()
	_layer.layer = 100  # VGUI рисуется поверх всего, и пост-обработки тоже
	add_child(_layer)
	_rect = ColorRect.new()
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.visible = false
	_layer.add_child(_rect)
	if on:
		_switch()


func use() -> void:
	on = not on


func _post() -> CofPost:
	return get_tree().get_first_node_in_group("cof_post") as CofPost


func _switch() -> void:
	_light.visible = on
	_rect.visible = on
	var post := _post()
	if post:
		if on:
			_saved_grey = post.grayscale
			post.set_grayscale(GRAYSCALE)
		else:
			post.set_grayscale(_saved_grey)
	set_process(on)


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam:
		_light.global_position = cam.global_position - Vector3(0, EYE_HEIGHT * UNIT, 0)
	# VGUI: альфа 0 — непрозрачно, 255 — прозрачно
	var a := 192 + randi_range(0, 5)
	_rect.color = Color(OVERLAY.r, OVERLAY.g, OVERLAY.b, (255 - a) / 255.0)
