@tool
class_name CofSprite
extends MeshInstance3D
## Спрайт энтити Cry of Fear — env_sprite (на картах CoF их 2806) и любые спрайты, которые
## движок рисует сам (R_DrawSpriteModel в GL_RMAIN.C, R_SpriteColor и CL_FxBlend в CL_TENT.C,
## GlowBlend в r_trans.c, CSprite в effects.cpp). Настройки — как у маппера:
##   sprite      — имя спрайта из игры (glow03, lightfog1, glowfog1, lsd_red, flashing01, fire_oil…);
##   rendermode  — 0 обычный, 1 цвет (TransColor), 2 текстура, 3 свечение (Glow), 4 альфа, 5 сложение (Add);
##   renderamt, rendercolor, sprite_scale (scale у маппера), framerate (кадров в секунду), renderfx (мерцание и пульс).
## Свечение (rendermode 3): рисуется поверх стен; если луч от камеры упирается в стену
## дальше 8 юнитов от спрайта — его не видно; яркость 19000 / расстояние² (0.05…1),
## а размер растёт с расстоянием (scale = расстояние / 200) — так в движке сделано, чтобы
## свечение фонаря издалека не пропадало. С renderfx 14 (без рассеивания) — яркость renderamt,
## размер как задан (такие свечения в CoF рисует CofGlow, glows.cpp).
## Анимация как у CSprite: кадр растёт на framerate × время, по кругу (fmod по последнему кадру).

const UNIT := 0.0254
const TEX_DIR := "res://graphics/cof/textures/"
const SHADER_ADD := preload("res://graphics/cof/shaders/cof_env_sprite_add.gdshader")
const SHADER_GLOW := preload("res://graphics/cof/shaders/cof_env_sprite_glow.gdshader")
const SHADER_MIX := preload("res://graphics/cof/shaders/cof_env_sprite_mix.gdshader")
const GLARE_FALLOFF := 19000.0
const ORIENT := {"vp_parallel": 0, "vp_parallel_upright": 1, "facing_upright": 2, "oriented": 3, "vp_parallel_oriented": 4}

@export var sprite := "glow03":
	set(v):
		sprite = v
		_setup()
@export_enum("0 обычный", "1 цвет", "2 текстура", "3 свечение", "4 альфа", "5 сложение") var rendermode := 5:
	set(v):
		rendermode = v
		_setup()
@export_range(0, 255) var renderamt := 255
@export var rendercolor := Color8(255, 255, 255)
## renderfx: 0 нет, 1/2 пульс медленный/быстрый, 3/4 широкий пульс, 5/6 тает, 7/8 проявляется,
## 9/10/11 стробоскоп, 12/13 мерцание, 14 без рассеивания, 16 голограмма.
@export_range(0, 20) var renderfx := 0
@export var sprite_scale := 1.0:
	set(v):
		sprite_scale = v
		_setup()
@export var framerate := 10.0
## Номер энтити в CoF разводит пульс разных спрайтов по времени (offset = номер × 363).
@export var entity_number := 0

var _mat: ShaderMaterial
var _info: Dictionary = {}
var _frame := 0.0
var _amt := 255.0


func _ready() -> void:
	_setup()
	_amt = renderamt


func _setup() -> void:
	if not is_inside_tree():
		return
	_info = CofSpriteBatch.sprite_info(sprite)
	if _info.is_empty():
		push_warning("CofSprite: нет спрайта %s" % sprite)
		return
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	q.custom_aabb = AABB(Vector3.ONE * -8.0, Vector3.ONE * 16.0)
	mesh = q
	_mat = ShaderMaterial.new()
	match rendermode:
		3: _mat.shader = SHADER_GLOW
		5: _mat.shader = SHADER_ADD
		_: _mat.shader = SHADER_MIX
	_mat.set_shader_parameter("sprite_tex", load(TEX_DIR + str(_info.file)))
	_mat.set_shader_parameter("sheet", Vector2i(int(_info.cols), int(_info.rows)))
	_mat.set_shader_parameter("orient", ORIENT.get(str(_info.get("type", "vp_parallel")), 0))
	_mat.set_shader_parameter("color_only", rendermode == 1)
	_mat.render_priority = 5
	material_override = _mat
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_apply(sprite_scale, renderamt / 255.0)


func _process(delta: float) -> void:
	if _mat == null:
		return
	if Engine.is_editor_hint():
		_apply(sprite_scale, renderamt / 255.0)
		return
	# анимация CSprite
	var max_frame := float(int(_info.frames) - 1)
	if framerate != 0.0 and max_frame > 0.0:
		_frame += framerate * delta
		if _frame > max_frame:
			_frame = fmod(_frame, max_frame)
	_mat.set_shader_parameter("frame", _frame)
	var blend := _fx_blend() / 255.0
	var s := sprite_scale
	if rendermode == 3:
		var g := _glow_blend()
		blend *= g[0]
		if g[1] > 0.0:
			s = g[1]
	if rendermode == 0:
		blend = 1.0
	_apply(s, blend)


## CL_FxBlend: прозрачность по renderfx (0..255).
func _fx_blend() -> float:
	var t := Time.get_ticks_msec() / 1000.0
	var offset := entity_number * 363.0
	match renderfx:
		3: return renderamt + 0x40 * sin(t * 2.0 + offset)
		4: return renderamt + 0x40 * sin(t * 8.0 + offset)
		1: return renderamt + 0x10 * sin(t * 2.0 + offset)
		2: return renderamt + 0x10 * sin(t * 8.0 + offset)
		5:
			_amt = maxf(_amt - 1.0, 0.0)
			return _amt
		6:
			_amt = _amt - 4.0 if _amt > 3.0 else 0.0
			return _amt
		7:
			_amt = minf(_amt + 1.0, 255.0)
			return _amt
		8:
			_amt = _amt + 4.0 if _amt < 252.0 else 255.0
			return _amt
		9: return 0.0 if 20.0 * sin(t * 4.0 + offset) < 0.0 else float(renderamt)
		10: return 0.0 if 20.0 * sin(t * 16.0 + offset) < 0.0 else float(renderamt)
		11: return 0.0 if 20.0 * sin(t * 36.0 + offset) < 0.0 else float(renderamt)
		12: return 0.0 if 20.0 * (sin(t * 2.0) + sin(t * 17.0 + offset)) < 0.0 else float(renderamt)
		13: return 0.0 if 20.0 * (sin(t * 16.0) + sin(t * 23.0 + offset)) < 0.0 else float(renderamt)
		15, 16:
			var cam := get_viewport().get_camera_3d()
			if cam == null:
				return renderamt
			var dist := 1.0 if renderfx == 15 else (-cam.global_basis.z).dot(global_position - cam.global_position) / UNIT
			if dist <= 0.0:
				return 0.0
			var b := 180.0 if dist <= 100.0 else (1.0 - (dist - 100.0) / 400.0) * 180.0
			return clampf(b + randi_range(-32, 31), 0.0, 255.0)
	return renderamt


## GlowBlend: [яркость, новый scale или 0].
func _glow_blend() -> Array:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return [1.0, 0.0]
	var from := cam.global_position
	var to := global_position
	var dist := from.distance_to(to) / UNIT
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to))
	if not hit.is_empty():
		var behind := (dist - from.distance_to(hit.position) / UNIT)
		if behind > 8.0:
			return [0.0, 0.0]
	if renderfx == 14:
		return [renderamt / 255.0, 0.0]  # r_blend (renderamt) × renderamt / 255, как в движке
	var brightness := clampf(GLARE_FALLOFF / maxf(dist * dist, 0.0001), 0.05, 1.0)
	return [brightness, dist / 200.0]


func _apply(s: float, blend: float) -> void:
	blend = clampf(blend, 0.0, 1.0)
	var w := float(_info.get("width", 64)) * s * UNIT
	var h := float(_info.get("height", 64)) * s * UNIT
	_mat.set_shader_parameter("size", Vector2(w, h))
	_mat.set_shader_parameter("roll", deg_to_rad(rotation_degrees.z))
	# R_SpriteColor: для Add и Glow цвет = rendercolor × blend (чёрный rendercolor = белый);
	# для остальных цвет = rendercolor, прозрачность = blend
	var c := rendercolor
	if c.r8 == 0 and c.g8 == 0 and c.b8 == 0:
		c = Color.WHITE
	if rendermode == 3 or rendermode == 5:
		_mat.set_shader_parameter("tint", Color(c.r * blend, c.g * blend, c.b * blend, 1.0))
	else:
		_mat.set_shader_parameter("tint", Color(c.r, c.g, c.b, blend))
