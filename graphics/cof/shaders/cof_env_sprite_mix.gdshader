// Спрайт энтити с обычной прозрачностью: kRenderNormal, kRenderTransColor, kRenderTransTexture,
// kRenderTransAlpha — glBlendFunc(SRC_ALPHA, ONE_MINUS_SRC_ALPHA).
// Подробности — cof_env_sprite.gdshaderinc.
shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_env_sprite.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_texg4(texture(sprite_tex, UV));
	vec3 c = color_only ? tint.rgb : t.rgb * tint.rgb;
	ALBEDO = cof_out(c);
	ALPHA = t.a * tint.a;
}
