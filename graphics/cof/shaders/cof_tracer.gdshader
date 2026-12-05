// Штрихи-искры движка Cry of Fear (R_TracerDraw в R_PART.C): полоска с картинкой sprites/dot.spr,
// сложение цвета (TransAdd: SRC_ALPHA, ONE), хвост тёмный (яркость 0), голова яркая (яркость 1).
// Цвет, яркость и прозрачность — в цвете вершин (экранная гамма). Ставит graphics/cof/cof_engine_fx.gd.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform sampler2D dot_tex : filter_linear, repeat_disable;

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_texg4(texture(dot_tex, UV));
	ALBEDO = cof_out(t.rgb * t.a * COLOR.rgb * COLOR.a);
	ALPHA = 1.0;
}
