@tool
class_name CofLight
extends Light3D
## Динамический свет Cry of Fear (renderfx 71 в gl_renderer.cpp) с настройками
## прямо как у маппера в игре. Работает и на OmniLight3D (лампа), и на SpotLight3D
## (прожектор с рисунком gfx/spotlight1..8.tga).
##   радиус  = renderamt * 8 юнитов
##   цвет    = rendercolor / 128  (значит 128,128,128 = обычная белая, 255 = в 2 раза ярче)
##   конус   = scale (градусы, только у прожектора)
## Свет в игре гаснет к краю радиуса по 1 - (d/R)^2 (gl_studiomodel.cpp:1395, gl_light_dynamic.cpp).
## У Godot такого спада нет; ставим attenuation 0 (это (1 - (d/R)^4)^2), а шейдеры CoF
## (cof_light_falloff.gdshaderinc) пересчитывают его в спад игры.
## Конус прожектора в игре задаёт только картинка, края без затухания — spot_angle_attenuation 64
## (почти ступенька у края конуса); в OpenGL, где картинки нет, оставлен мягкий край 2.
## Другие виды света CoF (renderfx энтити, gl_renderer.cpp, RendererFilterEntities) — свойство renderfx.
## Мерцающие пересчитываются каждый кадр, как в игре (свет там живёт 0.01 с и создаётся заново):
##   71  — лампа маппера (выше);
##   165 — сигнальный огонь (CoF_Flare): радиус 220 ± 15, цвет (1.15 ± 0.5, 0.2 −0.1…+0.05, 0.1 −0.1…+0.05), на 5 юнитов выше;
##   68  — горящая кувалда Саймона (CoF_BookSimonSledgehammer): то же мерцание, что у огня 165;
##   245 — фонарь-лантерна (CoF_Lantern): при чёрном rendercolor и renderamt 0/255 — серый 0.4, радиус 220 ± 5;
##         иначе радиус renderamt ± 5, а цвет rendercolor / 255 в целых числах (ошибка оригинала:
##         каждый канал 0 или 1, свет есть только у каналов, равных 255) — повторена как есть;
##   72  — огонёк: радиус 60–80, цвет ~(250, 190, 70) без деления — в игре упирается в предел, белый ×2;
##   73  — тёплый свет радиусом 100, цвет (254, 242, 192) — тоже белый ×2;
##   184 — свет сцены смерти у камеры: радиус 320, цвет (0.3, 0.33, 0.34).
## Предел «белый ×2»: в GL цвет света = ApplyGamma(c) / 2 и обрезается по 1, значит больше 2 не бывает.

const UNIT := 0.0254
const MAX_COLOR := 2.0
const SPOT_TEX := "res://graphics/cof/textures/spotlight%d.png"

## Вид света (renderfx в CoF). 71 — обычная лампа, остальные — см. выше.
@export_enum("71 лампа:71", "165 сигнальный огонь:165", "68 горящая кувалда:68", "245 лантерна:245", "72 огонёк:72", "73 тёплый свет:73", "184 сцена смерти:184") var renderfx := 71:
	set(v):
		renderfx = v
		_apply()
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


var _base_pos := Vector3.ZERO
var _has_base := false


func _ready() -> void:
	_apply()
	if not Engine.is_editor_hint():
		set_process(renderfx in [165, 68, 245, 72])


## Каждый кадр — новое случайное мерцание (как свет на 0.01 с в игре).
func _process(_delta: float) -> void:
	_apply()


func _apply() -> void:
	if renderfx != 71:
		_apply_fx()
		return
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
			set("spot_angle_attenuation", 64.0)
			# в Godot 4.7 рисунок пятна (projector) виден только при включённых тенях
			shadow_enabled = true


## Остальные renderfx: радиус в юнитах, цвет как dl->color (1 = обычная белая), сдвиг вверх в юнитах.
func _apply_fx() -> void:
	var radius := 0.0
	var col := Vector3.ZERO
	var up := 0.0
	match renderfx:
		165, 68:
			var f1 := randf_range(-0.5, 0.5)
			var f2 := randf_range(-0.1, 0.05)
			radius = randi_range(-15, 15) + 220
			col = Vector3(f1 + 1.15, f2 + 0.2, f2 + 0.1)
			up = 5.0 if renderfx == 165 else 0.0
		245:
			var r8 := rendercolor.r8
			var g8 := rendercolor.g8
			var b8 := rendercolor.b8
			up = 6.0
			if r8 == 0 and g8 == 0 and b8 == 0 and (renderamt == 255 or renderamt == 0):
				radius = randi_range(-5, 5) + 220
				col = Vector3.ONE * 0.4
			else:
				radius = randi_range(-5, 5) + renderamt
				col = Vector3(r8 / 255, g8 / 255, b8 / 255)  # целочисленное деление, как в оригинале
		72:
			radius = int(randf_range(60, 80))
			col = Vector3(randf_range(-10, 5) + 250, randf_range(-10, 10) + 190, randf_range(-10, 10) + 70)
		73:
			radius = 100
			col = Vector3(254, 242, 192)
		184:
			radius = 320
			col = Vector3(0.3, 0.33, 0.34)
	col = col.clamp(Vector3.ZERO, Vector3.ONE * MAX_COLOR)
	var e := maxf(maxf(col.x, col.y), maxf(col.z, 0.0001))
	light_color = Color(col.x / e, col.y / e, col.z / e)
	light_energy = e if e > 0.0001 else 0.0
	shadow_enabled = false
	if not Engine.is_editor_hint():
		if not _has_base:
			_base_pos = position
			_has_base = true
		position = _base_pos + Vector3(0, up * UNIT, 0)
	if is_class("OmniLight3D"):
		set("omni_range", maxf(radius, 0.0) * UNIT)
		set("omni_attenuation", 0.0)
	elif is_class("SpotLight3D"):
		set("spot_range", maxf(radius, 0.0) * UNIT)
		set("spot_attenuation", 0.0)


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
