// Прозрачный объект Cry of Fear, режим «сложение» (5): glBlendFunc(ONE, ONE), цвет картинки × r_blend; двусторонний. Подробности — cof_brush.gdshaderinc.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_brush.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_brush_color(UV, COLOR);
	// прозрачные места картинки ({-текстуры) в движке чёрные — ничего не добавляют
	ALBEDO = cof_out(t.rgb * t.a * tint.rgb);
	ALPHA = 1.0;
}
