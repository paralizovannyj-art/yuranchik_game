extends Node3D
class_name PlanarMirror
## Настоящее отражение в зеркале (ванная квартиры 47, решение автора 2026-12-12).
##
## Вторая камера стоит «за зеркалом» — там, где было бы отражение глаз игрока, и смотрит сквозь
## зеркало в комнату. Ближняя плоскость её пирамиды видимости — ровно зеркальная часть стекла
## (frustum-камера со смещением), поэтому стена за зеркалом в кадр не попадает, а картинка ложится
## на стекло по его UV без искажений с любого места. Рисует в SubViewport, стекло показывает его
## (graphics/planar_mirror.gdshader) вместе со слоем грязи bt_mirror_glass.png.
##
## Сам Юрчик в зеркале — полная модель, которую видит только эта камера (слой mirror_only_layer,
## его ставит fp_body.gd, камера игрока его не рисует — player.gd). Тело от первого лица и телефон
## в руке — на слое eyes_only_layer, их зеркало не видит.
##
## Дорого (вся сцена рисуется второй раз), поэтому камера рисует, только пока стекло в кадре
## и игрок перед зеркалом. В «Слабом ПК» картинка меньше.
## Узел — ребёнок модели зеркала; center и size — в осях модели.

const DIRT := preload("res://locations/apartment/textures/bt_mirror_glass.png")
const SHADER := preload("res://graphics/planar_mirror.gdshader")
const FROST_SHADER := preload("res://graphics/planar_mirror_frost.gdshader")
const FRAME_TEX := preload("res://locations/apartment/textures/bt_mirror_frame.png")
## Слой, который видят только глаза игрока (тело от первого лица, телефон).
const EYES_ONLY_LAYER := 16
## Слой, который видит только зеркало (полная модель Юрчика).
const MIRROR_ONLY_LAYER := 17

## Стекло, на котором показывать отражение (UV — проекция на зеркальную часть).
@export var glass: MeshInstance3D
## Матовая полоса по краю (UV — атлас рамки, UV2 — в осях зеркальной части): светится размытым отражением.
@export var frost: MeshInstance3D
## Середина зеркальной части на лицевой плоскости, в осях модели (+Z — от стены).
@export var center := Vector3(0.0, 1.50, 0.017)
## Размер зеркальной части, м (ширина, высота).
@export var size := Vector2(0.756, 0.556)
## Ширина картинки отражения в пикселях: обычный режим и «Слабый ПК».
@export var width_px := 720
@export var width_px_compat := 400
## Дальше этого камера зеркала не рисует, м (ванная маленькая — хватает с запасом на коридор).
@export var far := 14.0
## Насколько ярко зеркало отражает (серебро старого зеркала ~0,9).
@export var strength := 0.92

var _vp: SubViewport
var _cam: Camera3D
var _mat: ShaderMaterial
var _frost_mat: ShaderMaterial
var _seen := false
var _live := false


func _ready() -> void:
	process_priority = 1000 # после камеры игрока (она ставится в player.gd в _process)
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var main := get_viewport()
	var w := width_px_compat if compat else width_px
	_vp = SubViewport.new()
	_vp.name = "ReflectionView"
	_vp.size = Vector2i(w, roundi(w * size.y / size.x))
	_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_vp.use_hdr_2d = not compat # в обычном режиме картинка линейная, без обрезки ярких ламп
	# отражение мутное и маленькое: MSAA и FXAA в нём не видны, а стоят как на экране
	_vp.msaa_3d = Viewport.MSAA_DISABLED
	_vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	_vp.use_taa = main.use_taa # без TAA мягкие тени зернят (как и на экране)
	_vp.use_debanding = main.use_debanding
	_vp.positional_shadow_atlas_size = main.positional_shadow_atlas_size
	_vp.positional_shadow_atlas_16_bits = main.positional_shadow_atlas_16_bits
	for q in 4:
		_vp.set_positional_shadow_atlas_quadrant_subdiv(q, main.get_positional_shadow_atlas_quadrant_subdiv(q))
	add_child(_vp)

	_cam = Camera3D.new()
	_cam.name = "ReflectionCamera"
	_cam.projection = Camera3D.PROJECTION_FRUSTUM
	_cam.keep_aspect = Camera3D.KEEP_HEIGHT
	_cam.size = size.y
	_cam.far = far
	_cam.cull_mask = 0xFFFFF & ~(1 << (EYES_ONLY_LAYER - 1))
	# цветокоррекция и плёнка рисуются потом поверх всего экрана, тонмаппинг — тоже на экране;
	# здесь — чистый свет сцены, иначе отражение прошло бы их дважды
	var env := get_world_3d().environment
	if env:
		env = env.duplicate() as Environment
		env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		env.tonemap_exposure = 1.0
		env.tonemap_white = 1.0
		env.glow_enabled = false
		env.adjustment_enabled = false
		# SSAO, SSIL и объёмный туман в мутном отражении не различить, а стоят ~1,5 мс
		env.ssao_enabled = false
		env.ssil_enabled = false
		env.volumetric_fog_enabled = false
		_cam.environment = env
	_vp.add_child(_cam)

	_mat = ShaderMaterial.new()
	_mat.shader = SHADER
	_mat.set_shader_parameter("reflection", _vp.get_texture())
	_mat.set_shader_parameter("dirt", DIRT)
	_mat.set_shader_parameter("linear_input", 0.0 if compat else 1.0)
	_mat.set_shader_parameter("strength", strength)
	_mat.set_shader_parameter("live", 0.0)
	if frost:
		_frost_mat = ShaderMaterial.new()
		_frost_mat.shader = FROST_SHADER
		_frost_mat.set_shader_parameter("albedo_tex", FRAME_TEX)
		_frost_mat.set_shader_parameter("reflection", _vp.get_texture())
		_frost_mat.set_shader_parameter("linear_input", 0.0 if compat else 1.0)
		_frost_mat.set_shader_parameter("live", 0.0)
		frost.set_surface_override_material(0, _frost_mat)
	if glass:
		glass.set_surface_override_material(0, _mat)
		var seen := VisibleOnScreenNotifier3D.new()
		seen.name = "MirrorSeen"
		seen.aabb = glass.get_aabb()
		seen.screen_entered.connect(func() -> void: _seen = true)
		seen.screen_exited.connect(func() -> void: _seen = false)
		glass.add_child(seen)



func _process(_delta: float) -> void:
	var eye := get_viewport().get_camera_3d()
	var on := _seen and eye != null
	var frame := global_transform * Transform3D(Basis(), center)    # середина зеркала, +Z — в комнату
	var p := Vector3.ZERO
	if on:
		p = frame.affine_inverse() * eye.global_position              # глаза в осях зеркала
		on = p.z > 0.03 and absf(p.x) < 6.0
	if on != _live:
		_live = on
		_mat.set_shader_parameter("live", 1.0 if on else 0.0)
		if _frost_mat:
			_frost_mat.set_shader_parameter("live", 1.0 if on else 0.0)
	if not on:
		_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	# камера — отражение глаз за плоскостью зеркала, смотрит в комнату (её -Z = +Z зеркала);
	# её «право» — это -X зеркала, поэтому шейдер переворачивает картинку по горизонтали
	var basis := frame.basis.orthonormalized() * Basis(Vector3.UP, PI)
	_cam.global_transform = Transform3D(basis, frame * Vector3(p.x, p.y, -p.z))
	_cam.near = p.z
	_cam.frustum_offset = Vector2(p.x, -p.y)
	_cam.size = size.y
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
