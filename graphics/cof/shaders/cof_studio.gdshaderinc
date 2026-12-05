// Освещение моделей как в Cry of Fear (gl_studiomodel.cpp, CStudioModelRenderer::Lighting).
// - Свет ламп карты (в игре — свет из карты освещения в точке модели) ложится
//   «модифицированно-полусферически»: gl_lambert 2 → яркость = (1 + cos) / 2, то есть
//   теневая сторона не уходит в черноту, свет мягко обволакивает модель.
// - Динамический свет (фонарик, вспышки) — обычный: яркость = cos, сзади темно.
// Как отличить: у фонарика (cof_flashlight.tscn, фонарик телефона) «Блик» (light_specular) = 0,
// у ламп (CofLight и остальных) — больше 0. Бликов на самих моделях нет в любом случае
// (правило PS2-стиля), так что эта настройка света больше ни на что не влияет.
// Ставится на модели скриптом graphics/cof/cof_studio_lighting.gd.
// Общая часть шейдеров cof_studio*.gdshader. Варианты включаются #define перед #include:
// - COF_ALPHA — модель прозрачная (rendermode 2/4 — обычная прозрачность, 5 — сложение; GL_SetupRenderer:
//   прозрачность = renderamt / 255 в render_alpha, глубина не пишется, свет ламп и фонарика остаётся);
// - COF_BLACK_FOG — прозрачное тонет в чёрном тумане (BlackFog, cof_black_fog.gdshaderinc).
// Флаги текстур модели (studiohdr, mstudiotexture_t.flags), включает cof_studio_lighting.gd:
// - chrome (2) — «хром»: картинка ложится по направлению нормали к камере (Chrome() в
//   gl_studiomodel.cpp), блестящий металл/стекло; свет на нём остаётся;
// - flatshade (1) — плоский свет: лампы дают постоянные ambient + 0.8 × add, без направления,
//   фонарик и вспышки не действуют;
// - additive (32) — меш сложением поверх (отдельный шейдер cof_studio_addtex.gdshader);
// - masked (64) — вырез по прозрачности (use_alpha_scissor).
#include "res://graphics/cof/shaders/cof_light_falloff.gdshaderinc"
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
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
// направление ОТ света в мире (EXT_LightPoint: вектор из карты освещения, VectorInverse); по умолчанию сверху
uniform vec3 fixed_dir = vec3(0.0, -1.0, 0.0);
uniform float exposure = 1.4;
// Текстура с «fullbright» в имени (cof_fullbrighttextures 0.5): цвет постоянный, лампы не действуют.
uniform bool no_lights = false;
// renderfx 31–40 (gl_studiomodel.cpp): модель темнее — из её рассеянного света вычитается (renderfx − 30) / 10.
// Без постоянного света вычитается картинка × darken (в экранной гамме) поверх света ламп.
uniform float darken = 0.0;
// Прозрачность модели: renderamt / 255 (только в вариантах с COF_ALPHA и у additive-текстур).
uniform float render_alpha : hint_range(0.0, 1.0) = 1.0;
uniform bool chrome = false;
uniform bool flatshade = false;
// Мокрые перчатки и рукава рук (gl_studiomodel.cpp:2060): свет делится на 3 → 2 за 10 с после воды.
// Ставит cof_studio_lighting.gd.
uniform float light_div = 1.0;

vec3 cof_studio_lin(vec3 c) {
	c = max(c, vec3(0.0));
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 cof_studio_srgb(vec3 l) {
	l = max(l, vec3(0.0));
	return mix(l * 12.92, 1.055 * pow(l, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), l));
}

void vertex() {
	if (chrome) {
		// Chrome(): tmp — от камеры к модели; chromeup = tmp × right, chromeright = tmp × chromeup;
		// s = (n·chromeright + 1) × 32 / ширина, t = (n·chromeup + 1) × 32 / высота
		vec3 tmp = normalize((MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz);
		vec3 up = normalize(cross(tmp, vec3(1.0, 0.0, 0.0)));
		vec3 right = normalize(cross(tmp, up));
		vec3 n = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
		vec2 sz = vec2(textureSize(albedo_tex, 0));
		UV = vec2(dot(n, right) + 1.0, dot(n, up) + 1.0) * 32.0 / sz;
	}
}

void fragment() {
	vec4 t = cof_texg4(texture(albedo_tex, UV * uv_scale + uv_offset)) * albedo_color;
	t.rgb /= max(light_div, 1.0);
	if (use_vertex_color) {
		t.rgb *= COLOR.rgb;
	}
	ALBEDO = t.rgb;
#ifdef COF_ALPHA
	if (use_alpha_scissor && t.a < alpha_scissor) {
		discard;
	}
	ALPHA = render_alpha;
#else
	if (use_alpha_scissor) {
		ALPHA = t.a;
		ALPHA_SCISSOR_THRESHOLD = alpha_scissor;
	}
#endif
#ifdef COF_BLACK_FOG
	FOG = cof_black_fog_value(VERTEX);
#endif
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
	SPECULAR = 0.0;
	if (use_fixed_light) {
		// как Lighting(): illum = ambient + add − max(lightcos, 0) · add, потом обрезка по 1
		// вектор не нормируется — так в CoF (lightcos = DotProduct(нормаль, g_blightvec))
		vec3 down = (VIEW_MATRIX * vec4(fixed_dir, 0.0)).xyz;
		float r = max(lambert, 1.0);
		float lightcos = (dot(NORMAL, down) + (r - 1.0)) / r;
		vec3 illum = max(fixed_ambient + fixed_add - max(lightcos, 0.0) * fixed_add, vec3(0.0));
		if (flatshade) {
			illum = fixed_ambient + 0.8 * fixed_add;
		}
		float mx = max(max(illum.r, illum.g), illum.b);
		if (mx > 1.0) {
			illum /= mx;
		}
		// модель в GoldSrc = картинка × illum в экранной гамме; экспозицию окружения убираем
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		// приближённый перевод цвета у OpenGL — см. cof_gamma.gdshaderinc
		EMISSION = cof_compat_screen(t.rgb * illum, exposure);
#else
		vec3 disp = cof_studio_srgb(t.rgb);
		EMISSION = cof_studio_lin(disp * illum) / exposure;
#endif
	} else if (darken > 0.0) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		EMISSION = -cof_compat_from_linear(cof_studio_lin(t.rgb * darken) / exposure);
#else
		EMISSION = -cof_studio_lin(cof_studio_srgb(t.rgb) * darken) / exposure;
#endif
	}
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float d;
	if (flatshade) {
		// STUDIO_NF_FLATSHADE: без направления, только свет карты (лампы), динамический не действует
		d = SPECULAR_AMOUNT > 0.0 ? 0.8 : 0.0;
	} else if (SPECULAR_AMOUNT > 0.0) {
		// lightcos = (cos_от_света + (r − 1)) / r; яркость = 1 − max(lightcos, 0)
		float r = max(lambert, 1.0);
		d = 1.0 - max((-ndl + (r - 1.0)) / r, 0.0);
	} else {
		d = max(ndl, 0.0);
	}
	// Свет на моделях — половина света стены в том же месте: свет карты для моделей
	// ApplyGamma(…)/2 (EXT_LightPoint, gl_studiomodel.cpp:2305–2327), динамический ApplyGamma(цвет)/2
	// (gl_studiomodel.cpp:1408), а стены умножаются на свет «×2» (gl_rsurf.cpp, ENVSTATE_MUL_X2).
	if (!no_lights) {
		DIFFUSE_LIGHT += 0.5 * d * cof_falloff(ATTENUATION) * LIGHT_COLOR / PI;
	}
}
