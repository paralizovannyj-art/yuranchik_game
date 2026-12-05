// Прозрачные объекты Cry of Fear (rendermode у func_wall, func_illusionary, дверей и т. п.).
// Так их рисует движок (GL_RSURF.C, R_SetRenderMode): без карты освещения (светятся сами),
// глубину не пишут, цвет считается в экранной гамме, на выходе cof_out().
// Общий код для cof_brush_mix / _add (односторонние) и _mix2 / _add2 (двусторонние).
// Ставит graphics/cof/cof_render_mode.gd.
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform sampler2D albedo_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 albedo_color = vec4(1.0);
uniform bool use_vertex_color = false;
uniform vec2 uv_scale = vec2(1.0);
uniform vec2 uv_offset = vec2(0.0);
// цвет и прозрачность, как glColor в движке: для «текстуры» — (1, 1, 1, r_blend),
// для «сложения» — (r_blend, r_blend, r_blend), для «цвета» — (rendercolor, r_blend)
uniform vec4 tint = vec4(1.0);
// kRenderTransColor: картинка не рисуется, только цвет
uniform bool color_only = false;

#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

void vertex() {
	UV = UV * uv_scale + uv_offset;
}

vec4 cof_brush_color(vec2 uv, vec4 vcol) {
	vec4 t = cof_texg4(texture(albedo_tex, uv)) * albedo_color;
	if (use_vertex_color) {
		t.rgb *= vcol.rgb;
	}
	if (color_only) {
		t.rgb = vec3(1.0);
	}
	return t;
}
