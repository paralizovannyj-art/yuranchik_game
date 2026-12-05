// Прозрачный объект Cry of Fear, режим «текстура» (2), «свечение» (3) и «цвет» (1): смешивание SRC_ALPHA, ONE_MINUS_SRC_ALPHA; двусторонний. Подробности — cof_brush.gdshaderinc.
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_brush.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_brush_color(UV, COLOR);
	ALBEDO = cof_out(t.rgb * tint.rgb);
	ALPHA = t.a * tint.a;
}
