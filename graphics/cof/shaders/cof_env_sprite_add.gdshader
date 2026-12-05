// Спрайт энтити со сложением (kRenderTransAdd): glBlendFunc(ONE, ONE), глубина проверяется, не пишется.
// Подробности — cof_env_sprite.gdshaderinc.
shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_env_sprite.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_texg4(texture(sprite_tex, UV));
	ALBEDO = cof_out(t.rgb * t.a * tint.rgb);
	ALPHA = 1.0;
}
