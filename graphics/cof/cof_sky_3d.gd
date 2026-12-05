class_name CofSky3D
extends Node3D
## 3D-небо Cry of Fear (envpos_sky, envpos_world и модели неба с renderfx 70, 137, 184 —
## на картах CoF 78 таких небес: дальний город, горы, луна, звёзды). Код игры: gl_sky.cpp
## (MsgSkyMarker_Sky / _World), gl_renderer.cpp и StudioModelRenderer.cpp (проход неба).
## Как это устроено в игре:
## - дальние декорации строятся в маленьком закрытом уголке карты (у точки envpos_sky);
## - каждый кадр их рисуют отдельно, будто камера стоит в этом уголке:
##     камера неба = envpos_sky + (камера − envpos_world) / speed
##   (speed 0 — камера неба не двигается, декорации «бесконечно далеко»; speed 16 —
##   декорации сдвигаются в 16 раз медленнее игрока, как будто они в 16 раз дальше);
## - нарисованное ложится позади всего мира (glDepthRange 0.8–0.9), но перед обычным небом.
## Как пользоваться: поставить этот узел туда, где строится небо (это точка envpos_sky), детьми —
## модели и спрайты неба (на моделях — CofStudioLighting с renderfx 137, как в CoF);
## world_origin — узел-метка на карте (envpos_world), speed — скорость.

## Метка envpos_world на карте (пусто — начало координат сцены).
@export var world_origin: NodePath
## Во сколько раз небо движется медленнее игрока (0 — не движется).
@export var speed := 0.0
## Слой холста, на котором рисуется небо (фон окружения рисует всё до этого слоя).
const BG_LAYER := -100

var _vp: SubViewport
var _cam: Camera3D
var _content: Node3D
var _layer: CanvasLayer


func _ready() -> void:
	_build.call_deferred()


func _build() -> void:
	_vp = SubViewport.new()
	_vp.own_world_3d = true
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_vp.size = get_viewport().get_visible_rect().size
	_vp.msaa_3d = get_viewport().msaa_3d
	add_child(_vp)
	_content = Node3D.new()
	_content.name = "SkyContent"
	_vp.add_child(_content)
	_content.global_transform = global_transform
	for c in get_children():
		if c == _vp:
			continue
		var t: Transform3D = c.global_transform if c is Node3D else Transform3D()
		c.reparent(_content, false)
		if c is Node3D:
			(c as Node3D).global_transform = t
	_cam = Camera3D.new()
	_vp.add_child(_cam)
	_cam.current = true
	# окружение: у неба — как было у карты; у карты фоном становится нарисованное небо
	var we := _find_env()
	var env: Environment = we.environment if we else Environment.new()
	var sky_we := WorldEnvironment.new()
	var sky_env: Environment = env.duplicate()
	# яркость (exposure), тон, свечение и цветокоррекцию карта накладывает на фон сама —
	# у неба их выключаем, иначе небо получит их дважды (было бы светлее в 1.4 раза)
	sky_env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	sky_env.tonemap_exposure = 1.0
	sky_env.tonemap_white = 1.0
	sky_env.glow_enabled = false
	sky_env.adjustment_enabled = false
	sky_we.environment = sky_env
	_vp.add_child(sky_we)
	if we:
		var main_env: Environment = env.duplicate()
		main_env.background_mode = Environment.BG_CANVAS
		main_env.background_canvas_max_layer = BG_LAYER
		we.environment = main_env
	_layer = CanvasLayer.new()
	_layer.layer = BG_LAYER
	add_child(_layer)
	var rect := TextureRect.new()
	rect.texture = _vp.get_texture()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.stretch_mode = TextureRect.STRETCH_SCALE
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_layer.add_child(rect)


func _find_env() -> WorldEnvironment:
	var list := get_tree().root.find_children("*", "WorldEnvironment", true, false)
	for w in list:
		if not _vp.is_ancestor_of(w):
			return w as WorldEnvironment
	return null


func _process(_delta: float) -> void:
	if _cam == null:
		return
	var main := get_viewport().get_camera_3d()
	if main == null:
		return
	var size := Vector2i(get_viewport().get_visible_rect().size)
	if _vp.size != size:
		_vp.size = size
	var origin := Vector3.ZERO
	var w := get_node_or_null(world_origin) as Node3D
	if w:
		origin = w.global_position
	var pos := global_position
	if speed != 0.0:
		pos += (main.global_position - origin) / speed
	_cam.global_transform = Transform3D(main.global_basis, pos)
	_cam.fov = main.fov
	_cam.keep_aspect = main.keep_aspect
	_cam.near = main.near
	_cam.far = maxf(main.far, 4000.0)
	_cam.h_offset = main.h_offset
	_cam.v_offset = main.v_offset
