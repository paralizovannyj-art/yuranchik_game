// Стены, полы и предметы карты как в Cry of Fear с gl_bump 1, gl_specular 1, gl_highspecular 1
// (gl_rsurf.cpp: DrawBumpedPoly, specular_fp_high; gl_light_dynamic.cpp).
// - Рельеф: карта нормалей (<текстура>_n.png) — свет ложится по трещинам и швам: яркость = cos
//   угла между светом и нормалью из карты (dot3, как в CoF).
// - Блик: только от ламп карты (в CoF — от света из карт освещения), по Блинну:
//   блик = (нормаль · середина между светом и взглядом)^16 × цвет света × карта блеска (_g.png),
//   прибавляется сверху (в CoF — отдельным проходом GL_ONE, GL_ONE).
// - Фонарик и вспышки (у них «Блик» light_specular = 0) дают только рельеф без блика, как в CoF.
// Общая часть шейдеров cof_surface.gdshader (одностороннее) и cof_surface_double.gdshader (двустороннее).
// Ставится на модели скриптом graphics/cof/cof_surfaces.gd.
#include "res://graphics/cof/shaders/cof_light_falloff.gdshaderinc"
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 albedo_color : source_color = vec4(1.0);
uniform bool use_vertex_color = false;
uniform bool use_alpha_scissor = false;
uniform float alpha_scissor = 0.5;
uniform vec2 uv_scale = vec2(1.0);
uniform vec2 uv_offset = vec2(0.0);
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform bool use_normal = false;
// сила рельефа (1 — как сделано в карте)
uniform float bump_strength = 1.0;
uniform sampler2D gloss_tex : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform bool use_gloss = false;
// степень блика: 16 — gl_highspecular 1, 4 — простой блик CoF
uniform float spec_power = 16.0;
// сила блика (1 — как в CoF)
uniform float spec_strength = 1.0;

varying float v_gloss;

void fragment() {
	vec2 uv = UV * uv_scale + uv_offset;
	vec4 t = cof_texg4(texture(albedo_tex, uv)) * albedo_color;
	if (use_vertex_color) {
		t.rgb *= COLOR.rgb;
	}
	ALBEDO = t.rgb;
	if (use_alpha_scissor) {
		ALPHA = t.a;
		ALPHA_SCISSOR_THRESHOLD = alpha_scissor;
	}
	if (use_normal) {
		NORMAL_MAP = texture(normal_tex, uv).rgb;
		NORMAL_MAP_DEPTH = bump_strength;
	}
	v_gloss = use_gloss ? texture(gloss_tex, uv).r * spec_strength : 0.0;
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
	SPECULAR = 0.0;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float att = cof_falloff(ATTENUATION);
	DIFFUSE_LIGHT += max(ndl, 0.0) * att * LIGHT_COLOR / PI;
	if (SPECULAR_AMOUNT > 0.0 && v_gloss > 0.0 && ndl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float s = pow(clamp(dot(NORMAL, h), 0.0, 1.0), spec_power);
		// блик прибавляется после умножения стены на свет «×2» и берёт свет карты без удвоения
		// (gl_rsurf.cpp: specular_fp_high, RenderSpecular после RenderSecondPass) — половина света
		SPECULAR_LIGHT += 0.5 * s * v_gloss * att * LIGHT_COLOR / PI;
	}
}
