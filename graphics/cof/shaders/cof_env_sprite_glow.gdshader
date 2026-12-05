// Спрайт энтити «свечение» (kRenderGlow): сложение, как TransAdd, но без проверки глубины —
// рисуется поверх стен, а прячет его GlowBlend (луч от камеры) в cof_sprite.gd.
// Подробности — cof_env_sprite.gdshaderinc.
shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, skip_vertex_transform;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_env_sprite.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_texg4(texture(sprite_tex, UV));
	ALBEDO = cof_out(t.rgb * t.a * tint.rgb);
	ALPHA = 1.0;
}
