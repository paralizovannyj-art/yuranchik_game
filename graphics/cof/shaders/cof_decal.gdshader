// Декаль как в Cry of Fear (gl_decals.cpp, DrawDecals): картинка умножает стену «×2»
// (GL_DST_COLOR, GL_SRC_COLOR) в экранной гамме GoldSrc: серый 128 — без изменений,
// темнее — темнит, светлее — светлит. Свет на декаль не действует отдельно: она меняет
// уже освещённую стену, поэтому в темноте кровь тоже тёмная.
// Godot не даёт такой режим смешивания, поэтому берём картинку экрана под декалью
// и умножаем сами. Экспозиция (как в cof_environment.tres) учитывается в обоих режимах:
// умножение идёт в той же гамме, что и на экране.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

uniform sampler2D decal_tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D screen_tex : hint_screen_texture, filter_nearest, repeat_disable;
uniform float exposure = 1.4;

vec3 to_lin(vec3 c) {
	c = max(c, vec3(0.0));
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 to_srgb(vec3 l) {
	l = max(l, vec3(0.0));
	return mix(l * 12.92, 1.055 * pow(l, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), l));
}

void fragment() {
	vec3 t = texture(decal_tex, UV).rgb * 2.0;
	vec3 c = textureLod(screen_tex, SCREEN_UV, 0.0).rgb;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// в OpenGL картинка экрана уже в экранной гамме и с экспозицией
	vec3 d = min(c, vec3(1.0)) * t;
	ALBEDO = cof_compat_screen(d, exposure);  // приближённый перевод у OpenGL — cof_gamma.gdshaderinc
#else
	// в Vulkan картинка экрана линейная, до экспозиции
	vec3 d = min(to_srgb(c * exposure), vec3(1.0)) * t;
	ALBEDO = to_lin(d) / exposure;
#endif
}
