class_name CofStudioLighting
extends Node
## Освещение моделей как в Cry of Fear: повесить этот узел внутрь персонажа или предмета
## (ребёнком корня модели). При запуске все материалы моделей рядом (у родителя и ниже)
## заменяются на shaders/cof_studio.gdshader с той же картинкой и цветом.
## Свет ламп обволакивает модель (gl_lambert 2), фонарик светит как обычно. Двусторонние материалы (из glTF) — тоже.
## Файлы моделей не меняются — замена только в запущенной игре.
## Флаги текстур моделей CoF (mstudiotexture_t.flags) включаются словом в имени материала
## или файла картинки: «chrome» — хром (картинка по направлению к камере), «additive» — меш
## сложением поверх, «flatshade» — плоский свет без направления (фонарик не действует).

const SHADER := preload("res://graphics/cof/shaders/cof_studio.gdshader")
const SHADER_DOUBLE := preload("res://graphics/cof/shaders/cof_studio_double.gdshader")
const SHADER_MIX := preload("res://graphics/cof/shaders/cof_studio_mix.gdshader")
const SHADER_MIX_DOUBLE := preload("res://graphics/cof/shaders/cof_studio_mix_double.gdshader")
const SHADER_ADD := preload("res://graphics/cof/shaders/cof_studio_add.gdshader")
const SHADER_ADDTEX := preload("res://graphics/cof/shaders/cof_studio_addtex.gdshader")

## gl_lambert: 1 — обычный свет, 2 — как в Cry of Fear (теневая сторона светлее).
@export_range(1.0, 4.0) var lambert := 2.0
## Постоянный свет модели, как renderfx у env_model на картах CoF (gl_studiomodel.cpp, StudioSetupLighting):
##   0        — нет, только лампы и окружение (как свет из карты освещения);
##   100      — яркость brightvalue (0.5);
##   101      — тёмно-красноватая: 0.1 + сверху (0.15, 0.1, 0.1);
##   102..200 — серая яркость (renderfx − 100) / 100: 150 = 0.5 (так стоит у 1214 моделей CoF), 120 = 0.2 …;
##   137      — предмет неба: skybrightvalue 0.1 (у sky_stars — мерцание 0.5 ± 0.1);
##   167      — 0.1 + сверху 0.1;
##   99, 123, 165, 245 — предмет, который можно подобрать: ближе 160 юнитов (4 м) к камере
##                загорается 0.25 (на «лёгкой» 0.5, на «кошмаре» 0.1) и пульсирует красным.
##   19       — «светящаяся оболочка» (kRenderFxGlowShell, Книга Смерти на c_egypt2): модель рисуется
##                ещё раз поверх сложением с прозрачностью renderamt / 255 (StudioRenderModel; CoF
##                рисует второй проход своими картинками, хром-спрайт движка игнорирует);
##   31..40   — модель темнее: из рассеянного света вычитается (renderfx − 30) / 10;
##   92, 93, 94 — модель не рисуется дальше от игрока (камеры): 93 — 1000 юнитов (25.4 м),
##                94 — 600 (15.2 м), 92 — только на «лесных» картах (prop_distance_map) дальше 800 (20.3 м);
##                в игре cl_propdistance 0, поэтому на обычных картах 92 ничего не прячет.
## Текстура с «fullbright» в имени файла светится сама с яркостью 0.5 (cof_fullbrighttextures),
## с «corona_» — ещё и мерцает ±0.1, как в CoF.
@export_range(0, 255) var renderfx := 0:
	set(v):
		renderfx = v
		_update_params()
## Прозрачность модели, как rendermode/renderamt у env_model (GL_SetupRenderer в gl_studiomodel.cpp):
## 2 (текстура) и 4 (альфа) — полупрозрачная, 5 — сложение; прозрачность = renderamt / 255;
## глубина не пишется, свет ламп и фонарика на ней остаётся. 0, 1, 3 у моделей — обычные.
## На картах CoF так стоят 399 моделей (чаще всего 2 со 100 и 80 — стёкла, дымка, лучи).
@export_enum("0 обычный", "1 цвет", "2 текстура", "3 свечение", "4 альфа", "5 сложение") var rendermode := 0
@export_range(0, 255) var renderamt := 255:
	set(v):
		renderamt = v
		for m in _mats:
			m.set_shader_parameter("render_alpha", _alpha())
## Только для 137: модель — звёзды неба (models/props/sky_stars.mdl), яркость мерцает каждый кадр.
@export var sky_stars := false
## Сложность для подсветки предметов (iDifficulty в CoF): 0 и 2 — обычная, 1 — лёгкая, 3 — кошмар.
@export_range(0, 3) var difficulty := 0
## Для renderfx 92: карта «лесная» (в CoF — college1dark и forest1…6), модель прячется дальше 800 юнитов.
@export var prop_distance_map := false
## Экспозиция окружения (как в cof_environment.tres) — постоянный свет считается в экранной гамме.
@export var exposure := 1.4
## Свет из карты освещения CoF под моделью (EXT_LightPoint) — ставит CofMap на эталонной карте.
## Включён — модель освещается этими числами, как в игре, а не лампами Godot.
@export var map_light := false
@export var map_ambient := Vector3.ZERO
@export var map_add := Vector3.ZERO
## Направление ОТ света в мире (у Godot), длина как в CoF — не нормируется.
@export var map_dir := Vector3.ZERO

const FULLBRIGHT := 0.5  # cof_fullbrighttextures

var _cache: Dictionary = {}
var _mats: Array[ShaderMaterial] = []
var _fullbright: Array[ShaderMaterial] = []
var _wet: Array[ShaderMaterial] = []  # перчатки и рукава — мокнут (gl_studiomodel.cpp:2060)
static var _flicker_flag := false  # bFlicker_guess — общий на все модели, как static в CoF


func _ready() -> void:
	var root := get_parent()
	if root:
		_apply(root)
	_update_params()
	var corona := false
	for m in _fullbright:
		corona = corona or bool(m.get_meta("fullbright"))
	set_process(_is_pulse() or (renderfx == 137 and sky_stars) or corona or _hide_distance() > 0.0 			or not _wet.is_empty())


## Дальше скольких юнитов модель не рисуется (renderfx 92–94), 0 — всегда рисуется.
func _hide_distance() -> float:
	match renderfx:
		93: return 1000.0
		94: return 600.0
		92: return 800.0 if prop_distance_map else 0.0
	return 0.0


func _hide_far() -> void:
	var limit := _hide_distance()
	var root := get_parent() as Node3D
	var cam := get_viewport().get_camera_3d()
	if limit <= 0.0 or root == null or cam == null:
		return
	root.visible = cam.global_position.distance_to(root.global_position) / 0.0254 <= limit


func _is_pulse() -> bool:
	return renderfx in [99, 123, 165, 245]


## ambientlight и addlight по renderfx; null — свет из мира (лампы, окружение).
func _fixed_light() -> Array:
	if renderfx == 100:
		return [Vector3.ONE * 0.5, Vector3.ZERO]  # brightvalue по умолчанию 0.5
	if renderfx == 137:
		if sky_stars:
			var b := randf_range(-0.1, 0.1) + 0.5
			var r := randf_range(-0.1, 0.1) + 0.1
			return [Vector3.ONE * b, Vector3.ONE * r]
		return [Vector3.ONE * 0.1, Vector3.ZERO]  # skybrightvalue 0.1, skybrightcolour 0
	if renderfx == 101:
		return [Vector3.ONE * 0.1, Vector3(0.15, 0.1, 0.1)]
	if renderfx == 167:
		return [Vector3.ONE * 0.1, Vector3.ONE * 0.1]
	if renderfx > 100 and renderfx <= 200:
		return [Vector3.ONE * (renderfx - 100) / 100.0, Vector3.ZERO]
	if map_light:
		return [map_ambient, map_add]
	return []


func _alpha() -> float:
	return renderamt / 255.0 if rendermode in [2, 4, 5] else 1.0


func _darken() -> float:
	if renderfx > 30 and renderfx <= 40:
		return clampf(renderfx - 30, 0, 10) / 10.0
	return 0.0


func _update_params() -> void:
	var fl := _fixed_light()
	var dark := _darken()
	for m in _mats:
		if m in _fullbright:
			continue
		m.set_shader_parameter("darken", dark)
		m.set_shader_parameter("use_fixed_light", not fl.is_empty())
		m.set_shader_parameter("exposure", exposure)
		if not fl.is_empty():
			m.set_shader_parameter("fixed_ambient", fl[0])
			m.set_shader_parameter("fixed_add", fl[1])
			m.set_shader_parameter("fixed_dir", map_dir if map_light and renderfx <= 100 else Vector3.DOWN)


## Мокрые руки (gl_studiomodel.cpp:2060): у текстур со словом sleeve или glove свет делится на
## (1 − доля) + 2 — от 3 до 2 — в течение 10 с после того, как руки были в воде; потом как обычно.
func _wet_div() -> float:
	var fx := get_tree().get_first_node_in_group("cof_water_fx")
	if fx == null:
		return 1.0
	var from := float(fx.get("_drip_from"))
	var t := Time.get_ticks_msec() / 1000.0
	if from < 0.0 or t > from + CofWaterFx.DRIP_TIME:
		return 1.0
	return (1.0 - (t - from) / CofWaterFx.DRIP_TIME) + 2.0


func _process(_delta: float) -> void:
	_hide_far()
	if not _wet.is_empty():
		var div := _wet_div()
		for m in _wet:
			m.set_shader_parameter("light_div", div)
	for m in _fullbright:
		if bool(m.get_meta("fullbright")):
			m.set_shader_parameter("fixed_ambient", Vector3.ONE * (FULLBRIGHT + randf_range(-0.1, 0.1)))
	if not _is_pulse():
		_update_params()  # мерцание звёзд неба
		return
	# подсветка предмета: расстояние от камеры до предмета минус 64 юнита, ближе 96 — светится
	var cam := get_viewport().get_camera_3d()
	var root := get_parent() as Node3D
	var on := false
	if cam and root:
		on = cam.global_position.distance_to(root.global_position) / 0.0254 - 64.0 < 96.0
	var t := Time.get_ticks_msec() / 1000.0
	var flicker := float(int(t * 10.0) % 25) / 100.0
	if flicker <= 0.0:
		_flicker_flag = not _flicker_flag
	var pulse := minf(flicker, 0.25) * 4.0
	var add := clampf(0.25 - pulse, 0.0, 0.25)
	var amb: float = [0.25, 0.5, 0.25, 0.1][difficulty]
	var red := add if _flicker_flag else pulse
	for m in _mats:
		if m in _fullbright:
			continue
		m.set_shader_parameter("use_fixed_light", on)
		m.set_shader_parameter("exposure", exposure)
		m.set_shader_parameter("fixed_ambient", Vector3.ONE * amb)
		m.set_shader_parameter("fixed_add", Vector3(red, 0.0, 0.0))


func _apply(n: Node) -> void:
	if n is MeshInstance3D:
		var mi := n as MeshInstance3D
		if mi.mesh:
			for s in mi.mesh.get_surface_count():
				var src := mi.get_active_material(s)
				var dst := _convert(src)
				if dst:
					mi.set_surface_override_material(s, dst)
	for c in n.get_children():
		_apply(c)


func _convert(src: Material) -> Material:
	if src == null or not src is BaseMaterial3D:
		return null
	if _cache.has(src):
		return _cache[src]
	var b := src as BaseMaterial3D
	# светящееся и прозрачное (окна, экраны, стекло) оставляем как есть
	if b.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED \
			or b.cull_mode == BaseMaterial3D.CULL_FRONT \
			or (rendermode not in [2, 4, 5] and b.transparency in [BaseMaterial3D.TRANSPARENCY_ALPHA, BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS]):
		_cache[src] = null
		return null
	var tex_name := b.albedo_texture.resource_path.get_file().to_lower() if b.albedo_texture else ""
	var tags := (b.resource_name + " " + tex_name).to_lower()
	var m := ShaderMaterial.new()
	# модели из glTF обычно двусторонние — тогда и шейдер двусторонний
	var single := b.cull_mode == BaseMaterial3D.CULL_BACK
	if rendermode == 5:
		m.shader = SHADER_ADD
	elif rendermode in [2, 4]:
		m.shader = SHADER_MIX if single else SHADER_MIX_DOUBLE
	elif "additive" in tags:
		m.shader = SHADER_ADDTEX
	else:
		m.shader = SHADER if single else SHADER_DOUBLE
	m.set_shader_parameter("render_alpha", _alpha())
	m.set_shader_parameter("chrome", "chrome" in tags)
	m.set_shader_parameter("flatshade", "flatshade" in tags)
	if b.albedo_texture:
		m.set_shader_parameter("albedo_tex", b.albedo_texture)
	m.set_shader_parameter("albedo_color", b.albedo_color)
	m.set_shader_parameter("use_vertex_color", b.vertex_color_use_as_albedo)
	m.set_shader_parameter("use_alpha_scissor", b.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED)
	m.set_shader_parameter("alpha_scissor", b.alpha_scissor_threshold)
	m.set_shader_parameter("uv_scale", Vector2(b.uv1_scale.x, b.uv1_scale.y))
	m.set_shader_parameter("uv_offset", Vector2(b.uv1_offset.x, b.uv1_offset.y))
	m.set_shader_parameter("lambert", lambert)
	if "sleeve" in tags or "glove" in tags:
		_wet.append(m)
	m.render_priority = b.render_priority
	# gl_studiomodel.cpp: текстура с «fullbright» в имени светится сама — cof_fullbrighttextures 0.5,
	# у «corona_» ещё мерцает ±0.1 (это делает _process)
	if "fullbright" in tex_name:
		m.set_meta("fullbright", "corona_" in tex_name)
		m.set_shader_parameter("no_lights", true)
		m.set_shader_parameter("use_fixed_light", true)
		m.set_shader_parameter("fixed_ambient", Vector3.ONE * FULLBRIGHT)
		m.set_shader_parameter("fixed_add", Vector3.ZERO)
		m.set_shader_parameter("exposure", exposure)
		_fullbright.append(m)
	if renderfx == 19:
		# второй проход: та же модель сложением, прозрачность renderamt / 255
		var shell := m.duplicate() as ShaderMaterial
		shell.shader = SHADER_ADD
		shell.set_shader_parameter("render_alpha", renderamt / 255.0)
		m.next_pass = shell
	_cache[src] = m
	_mats.append(m)
	return m
