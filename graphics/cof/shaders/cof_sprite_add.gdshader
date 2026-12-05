// Спрайт со сложением цвета (kRenderTransAdd): снег, дождь, круги на воде, огонь, дым-«туман».
// Подробности — cof_sprite.gdshaderinc.
shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_sprite.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	vec4 t = cof_texg4(texture(sprite_tex, UV)) * v_color;
	ALBEDO = cof_out(t.rgb * t.a);
	ALPHA = 1.0;
}
