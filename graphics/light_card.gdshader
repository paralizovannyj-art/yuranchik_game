// Карточка света (PS2-приём): плоскость с мягким пятном, складывается с картинкой (Add), без освещения.
// Ореол у лампочки, отсвет на плафоне — вместо лишних источников света.
// billboard = true: карточка всегда смотрит в камеру (ореол лампы).
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 color : source_color = vec3(1.0, 0.7, 0.4);
uniform float intensity : hint_range(0.0, 4.0) = 0.6;
// чем больше, тем плотнее ядро и быстрее спадает край
uniform float falloff : hint_range(0.5, 8.0) = 2.5;
uniform bool billboard = true;

void vertex() {
	if (billboard) {
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(
			INV_VIEW_MATRIX[0] * length(MODEL_MATRIX[0].xyz),
			INV_VIEW_MATRIX[1] * length(MODEL_MATRIX[1].xyz),
			INV_VIEW_MATRIX[2] * length(MODEL_MATRIX[2].xyz),
			MODEL_MATRIX[3]);
		MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
	}
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float a = pow(clamp(1.0 - d, 0.0, 1.0), falloff);
	ALBEDO = color * a * intensity;
}
