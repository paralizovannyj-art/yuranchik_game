@tool
class_name CofGlow
extends MeshInstance3D
## Свечение лампы из Cry of Fear (glows.cpp, Paranoia):
## - плоская картинка всегда смотрит в камеру и рисуется поверх всего (без проверки глубины);
## - видимость проверяется 5 лучами от камеры поперёк ширины свечения
##   (gl_glowstraces 5): какая доля лучей дошла — такая и яркость;
## - яркость меняется плавно, 2 единицы в секунду (GLOW_INTERP_SPEED);
## - вблизи (ближе 64 юнитов = 1.6 м по взгляду) плавно гаснет.
## Цвет и сила — как rendercolor / renderamt у маппера.

const UNIT := 0.0254
const INTERP_SPEED := 2.0
const NEAR_UNITS := 64.0

@export var texture: Texture2D = preload("res://graphics/cof/textures/custom_glow.png"):
	set(v):
		texture = v
		_setup()
@export var rendercolor := Color8(255, 255, 255):
	set(v):
		rendercolor = v
		_setup()
@export_range(0, 255) var renderamt := 255
## Масштаб спрайта (scale у энтити в игре).
@export var sprite_scale := 1.0:
	set(v):
		sprite_scale = v
		_setup()
@export_range(1, 16) var traces := 5

var _mat: StandardMaterial3D
var _alpha := 0.0


func _ready() -> void:
	_setup()


func _setup() -> void:
	if not is_inside_tree():
		return
	var px := Vector2(64, 64) if texture == null else texture.get_size()
	var q := QuadMesh.new()
	# в игре полуширина = ширина спрайта * scale * 0.5 юнитов
	q.size = px * sprite_scale * UNIT
	mesh = q
	_mat = StandardMaterial3D.new()
	_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mat.no_depth_test = true
	_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	_mat.albedo_texture = CofTexGamma.of(texture)  # texgamma движка
	_mat.disable_receive_shadows = true
	_mat.render_priority = 10
	material_override = _mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_alpha = 1.0 if Engine.is_editor_hint() else 0.0
	_apply_color(1.0)


func _process(delta: float) -> void:
	if Engine.is_editor_hint() or _mat == null:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var cam_pos := cam.global_position
	var fwd := -cam.global_basis.z
	var dst := clampf(fwd.dot(global_position - cam_pos) / (NEAR_UNITS * UNIT), 0.0, 1.0)

	# лучи от камеры к точкам поперёк свечения (полуширина/5 в каждую сторону)
	var right := cam.global_basis.x
	var half := (mesh as QuadMesh).size.x * 0.5 / 5.0
	var a := global_position - right * half
	var b := global_position + right * half
	var space := get_world_3d().direct_space_state
	var seen := 0.0
	for j in traces:
		var p := a.lerp(b, float(j + 1) / float(traces + 1))
		var q := PhysicsRayQueryParameters3D.create(cam_pos, p)
		if space.intersect_ray(q).is_empty():
			seen += 1.0 / traces
	_alpha = move_toward(_alpha, seen, delta * INTERP_SPEED)
	_apply_color(_alpha * dst)


func _apply_color(k: float) -> void:
	var b := renderamt / 255.0 * k
	_mat.albedo_color = Color(rendercolor.r * b, rendercolor.g * b, rendercolor.b * b, 1.0)
