// Освещение моделей как в Cry of Fear (gl_studiomodel.cpp, CStudioModelRenderer::Lighting).
// - Свет ламп карты (в игре — свет из карты освещения в точке модели) ложится
//   «модифицированно-полусферически»: gl_lambert 2 → яркость = (1 + cos) / 2, то есть
//   теневая сторона не уходит в черноту, свет мягко обволакивает модель.
// - Динамический свет (фонарик, вспышки) — обычный: яркость = cos, сзади темно.
// Как отличить: у фонарика (cof_flashlight.tscn, фонарик телефона) «Блик» (light_specular) = 0,
// у ламп (CofLight и остальных) — больше 0. Бликов на самих моделях нет в любом случае
// (правило PS2-стиля), так что эта настройка света больше ни на что не влияет.
// Ставится на модели скриптом graphics/cof/cof_studio_lighting.gd.
// Общая часть шейдеров cof_studio.gdshader (одностороннее) и cof_studio_double.gdshader (двустороннее).
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap, repeat_enable;
uniform vec4 albedo_color : source_color = vec4(1.0);
uniform bool use_vertex_color = false;
uniform bool use_alpha_scissor = false;
uniform float alpha_scissor = 0.5;
uniform vec2 uv_scale = vec2(1.0);
uniform vec2 uv_offset = vec2(0.0);
// gl_lambert в Cry of Fear = 2
uniform float lambert = 2.0;

void fragment() {
	vec4 t = texture(albedo_tex, UV * uv_scale + uv_offset) * albedo_color;
	if (use_vertex_color) {
		t.rgb *= COLOR.rgb;
	}
	ALBEDO = t.rgb;
	if (use_alpha_scissor) {
		ALPHA = t.a;
		ALPHA_SCISSOR_THRESHOLD = alpha_scissor;
	}
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
	SPECULAR = 0.0;
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float d;
	if (SPECULAR_AMOUNT > 0.0) {
		// lightcos = (cos_от_света + (r − 1)) / r; яркость = 1 − max(lightcos, 0)
		float r = max(lambert, 1.0);
		d = 1.0 - max((-ndl + (r - 1.0)) / r, 0.0);
	} else {
		d = max(ndl, 0.0);
	}
	DIFFUSE_LIGHT += d * ATTENUATION * LIGHT_COLOR / PI;
}
