@tool
class_name CofLight
extends Light3D
## Динамический свет Cry of Fear (renderfx 71 в gl_renderer.cpp) с настройками
## прямо как у маппера в игре. Работает и на OmniLight3D (лампа), и на SpotLight3D
## (прожектор с рисунком gfx/spotlight1..8.tga).
##   радиус  = renderamt * 8 юнитов
##   цвет    = rendercolor / 128  (значит 128,128,128 = обычная белая, 255 = в 2 раза ярче)
##   конус   = scale (градусы, только у прожектора)
## Свет в игре гаснет к краю радиуса по 1 - (d/R)^2 — в Godot это attenuation 0.

const UNIT := 0.0254
const SPOT_TEX := "res://graphics/cof/textures/spotlight%d.png"

@export_range(0, 255) var renderamt := 32:
	set(v):
		renderamt = v
		_apply()
@export var rendercolor := Color8(128, 128, 128):
	set(v):
		rendercolor = v
		_apply()
## Только для прожектора: ширина конуса в градусах.
@export_range(1.0, 179.0) var cone := 45.0:
	set(v):
		cone = v
		_apply()
## Только для прожектора: какой рисунок пятна (1..8, как rendermode в игре).
@export_range(1, 8) var spot_texture := 1:
	set(v):
		spot_texture = v
		_apply()


func _ready() -> void:
	_apply()


func _apply() -> void:
	var radius := renderamt * 8.0 * UNIT
	var c := Color(rendercolor.r * 255.0 / 128.0, rendercolor.g * 255.0 / 128.0, rendercolor.b * 255.0 / 128.0)
	var e := maxf(maxf(c.r, c.g), maxf(c.b, 0.0001))
	light_color = Color(c.r / e, c.g / e, c.b / e)
	light_energy = e
	shadow_enabled = false
	if is_class("OmniLight3D"):
		set("omni_range", radius)
		set("omni_attenuation", 0.0)
	elif is_class("SpotLight3D"):
		set("spot_range", radius)
		set("spot_attenuation", 0.0)
		set("spot_angle", cone * 0.5)
		light_color = Color.WHITE  # у прожектора цвет даёт картинка (gl_dlight.h)
		light_energy = 1.0
		var tex: Texture2D = load(SPOT_TEX % spot_texture)
		if is_compatibility():
			# OpenGL («Слабый ПК») не умеет рисунок пятна: берём его средний цвет
			light_projector = null
			light_color = projector_average(tex)
			light_energy = 1.0
			set("spot_angle_attenuation", 2.0)
		else:
			light_projector = tex
			# в Godot 4.7 рисунок пятна (projector) виден только при включённых тенях
			shadow_enabled = true


static func is_compatibility() -> bool:
	return RenderingServer.get_current_rendering_method() == "gl_compatibility"


## Средний цвет середины картинки пятна (круг в половину ширины), усреднённый в линейных цветах —
## замена рисунку там, где Godot его не рисует.
static func projector_average(tex: Texture2D) -> Color:
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	var w := img.get_width()
	var h := img.get_height()
	var sum := Vector3.ZERO
	var count := 0
	for y in range(0, h, 4):
		for x in range(0, w, 4):
			var dx := x - w * 0.5
			var dy := y - h * 0.5
			if dx * dx + dy * dy <= w * w * 0.0625:
				var c := img.get_pixel(x, y).srgb_to_linear()
				sum += Vector3(c.r, c.g, c.b)
				count += 1
	sum /= maxf(count, 1)
	# свойство light_color задаётся в sRGB, поэтому переводим обратно
	return Color(sum.x, sum.y, sum.z).linear_to_srgb()
