// Общее тело cof_map.gdshader и cof_map_decal.gdshader (описание — в cof_map.gdshader).
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

uniform sampler2D albedo_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D normal_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
// GL_NEAREST при уменьшении и GL_LINEAR при увеличении (UploadLightmaps) — берём линейный
uniform sampler2D light_base : filter_linear, repeat_disable;
uniform sampler2D light_add : filter_linear, repeat_disable;
uniform sampler2D light_vecs : filter_linear, repeat_disable;
uniform bool bumped = false;
// живой свет карты (env_dynlight, renderfx 71) — точно как gl_light_dynamic.cpp SetupPointLight:
// прибавляется к свету карты до умножения на текстуру: DOT3(направление на свет, карта нормалей)
// × (1 − (d/R)²) × ApplyGamma(цвет)/2. Без рельефа карта нормалей плоская (default_normalmap).
// Ставит CofMap: позиция (м) и радиус (м), цвет уже ApplyGamma(c)/2.
uniform int dlight_count = 0;
uniform vec4 dlight_pos[8];
uniform vec3 dlight_color[8];
// «{» — дырки (rendermode solid / alpha test 0.5, как glAlphaFunc(GL_GREATER, 0.25) у движка)
uniform bool alpha_test = false;

void fragment() {
	vec4 t = texture(albedo_tex, UV);
#ifndef COF_MAP_DECAL
	t.rgb = cof_texg3(t.rgb);  // декали движок не осветляет (texgamma только у текстур стен)
#endif
#ifndef COF_MAP_DECAL
	if (alpha_test && t.a < 0.25) {
		discard;
	}
#endif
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
	if (dlight_count > 0 && UV2.x >= 0.0) {
		vec3 wp = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
		vec3 wn = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		// оси текстуры s и t на стене (как vecs[0], vecs[1] у грани) — из производных
		vec3 dp1 = dFdx(wp);
		vec3 dp2 = dFdy(wp);
		vec2 du1 = dFdx(UV);
		vec2 du2 = dFdy(UV);
		vec3 dp2perp = cross(dp2, wn);
		vec3 dp1perp = cross(wn, dp1);
		vec3 ts = normalize(dp2perp * du1.x + dp1perp * du2.x + vec3(1e-9));
		vec3 tt = normalize(dp2perp * du1.y + dp1perp * du2.y + vec3(1e-9));
		vec3 nm = bumped ? texture(normal_tex, UV).rgb * 2.0 - 1.0 : vec3(0.0, 0.0, 1.0);
		vec3 dyn = vec3(0.0);
		for (int i = 0; i < dlight_count; i++) {
			vec3 d = dlight_pos[i].xyz - wp;
			float r = dlight_pos[i].w;
			float att = clamp(1.0 - dot(d, d) / (r * r), 0.0, 1.0);
			if (att <= 0.0) {
				continue;
			}
			vec3 ld = normalize(d);
			vec3 tl = vec3(dot(ld, ts), dot(ld, tt), dot(ld, wn));
			float dot3 = clamp(dot(tl, nm), 0.0, 1.0);
			dyn += dot3 * att * dlight_color[i];
		}
		l = min(l + dyn, vec3(1.0));
	}
	ALBEDO = cof_out(min(t.rgb * l * 2.0, vec3(1.0)));
#ifdef COF_MAP_DECAL
	ALPHA = t.a;
#endif
}
