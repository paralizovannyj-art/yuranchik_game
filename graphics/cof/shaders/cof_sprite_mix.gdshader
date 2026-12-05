// Спрайт с обычной прозрачностью (kRenderTransAlpha / kRenderTransTexture):
// чёрный дым, кровь, трава. Подробности — cof_sprite.gdshaderinc.
shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_sprite.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_texg4(texture(sprite_tex, UV)) * v_color;
	ALBEDO = cof_out(t.rgb);
	ALPHA = t.a;
}
