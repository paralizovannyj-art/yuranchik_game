// Стены и пол уровня Cry of Fear — точно как их рисует cl_dll/gl_rsurf.cpp (рендер Paranoia в CoF).
// Без рельефа (DrawNormalPoly): карта освещения × текстура × 2 (ENVSTATE_MUL_X2, GL_RGB_SCALE 2),
// результат упирается в 1. С рельефом (DrawBumpedPoly, 4 текстурных блока):
//   свет = clamp(DOT3(направления, карта нормалей)) × добавочный + основной (упирается в 1),
//   потом × текстура × 2 (RenderSecondPass: GL_DST_COLOR, GL_SRC_COLOR).
// DOT3 (GL_DOT3_RGBA_ARB) = 4 × ((a − 0.5) · (b − 0.5)), обрезается до 0…1.
// Всё в экранной гамме, как в OpenGL у GoldSrc; на выходе cof_out(). Карты освещения собирает
// graphics/cof/import_cof_map.py (gl_lightmap.cpp), рисует узел CofMap.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

uniform sampler2D albedo_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
// GL_NEAREST при уменьшении и GL_LINEAR при увеличении (UploadLightmaps) — берём линейный
uniform sampler2D light_base : filter_linear, repeat_disable;
uniform sampler2D light_add : filter_linear, repeat_disable;
uniform sampler2D light_vecs : filter_linear, repeat_disable;
uniform bool bumped = false;
// «{» — дырки (rendermode solid / alpha test 0.5, как glAlphaFunc(GL_GREATER, 0.25) у движка)
uniform bool alpha_test = false;

void fragment() {
	vec4 t = cof_texg4(texture(albedo_tex, UV));
	if (alpha_test && t.a < 0.25) {
		discard;
	}
	vec3 l;
	if (UV2.x < 0.0) {
		l = vec3(0.5);  // без карты освещения (вода, особые грани) — светится сама
	} else {
		l = texture(light_base, UV2).rgb;
		if (bumped) {
			vec3 lv = texture(light_vecs, UV2).rgb;
			vec3 n = texture(normal_tex, UV).rgb;
			float d = clamp(4.0 * dot(lv - 0.5, n - 0.5), 0.0, 1.0);
			l = min(d * texture(light_add, UV2).rgb + l, vec3(1.0));
		}
	}
	ALBEDO = cof_out(min(t.rgb * l * 2.0, vec3(1.0)));
}
