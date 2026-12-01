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
// Постоянный свет модели вместо света из карты (renderfx 100–200, 101, 137, 167 у env_model,
// подсветка предметов 99/123/165/245): ambientlight и addlight из CStudioModelRenderer::StudioSetupLighting.
// addlight падает сверху (свет из карты освещения приходит с пола вверх, VectorInverse → сверху вниз).
uniform bool use_fixed_light = false;
uniform vec3 fixed_ambient = vec3(0.0);
uniform vec3 fixed_add = vec3(0.0);
uniform float exposure = 1.4;
// Текстура с «fullbright» в имени (cof_fullbrighttextures 0.5): цвет постоянный, лампы не действуют.
uniform bool no_lights = false;
// renderfx 31–40 (gl_studiomodel.cpp): модель темнее — из её рассеянного света вычитается (renderfx − 30) / 10.
// Без постоянного света вычитается картинка × darken (в экранной гамме) поверх света ламп.
uniform float darken = 0.0;

vec3 cof_studio_lin(vec3 c) {
	c = max(c, vec3(0.0));
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 cof_studio_srgb(vec3 l) {
	l = max(l, vec3(0.0));
	return mix(l * 12.92, 1.055 * pow(l, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), l));
}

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
	if (use_fixed_light) {
		// как Lighting(): illum = ambient + add − max(lightcos, 0) · add, свет сверху, потом обрезка по 1
		vec3 down = (VIEW_MATRIX * vec4(0.0, -1.0, 0.0, 0.0)).xyz;
		float r = max(lambert, 1.0);
		float lightcos = (dot(NORMAL, down) + (r - 1.0)) / r;
		vec3 illum = max(fixed_ambient + fixed_add - max(lightcos, 0.0) * fixed_add, vec3(0.0));
		float mx = max(max(illum.r, illum.g), illum.b);
		if (mx > 1.0) {
			illum /= mx;
		}
		// модель в GoldSrc = картинка × illum в экранной гамме; экспозицию окружения убираем
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		vec3 disp = t.rgb;
		EMISSION = cof_studio_srgb(cof_studio_lin(disp * illum) / exposure);
#else
		vec3 disp = cof_studio_srgb(t.rgb);
		EMISSION = cof_studio_lin(disp * illum) / exposure;
#endif
	} else if (darken > 0.0) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		EMISSION = -cof_studio_srgb(cof_studio_lin(t.rgb * darken) / exposure);
#else
		EMISSION = -cof_studio_lin(cof_studio_srgb(t.rgb) * darken) / exposure;
#endif
	}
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
	if (!no_lights) {
		DIFFUSE_LIGHT += d * ATTENUATION * LIGHT_COLOR / PI;
	}
}
