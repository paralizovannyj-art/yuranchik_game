// Матовая пескоструйная полоса по краю зеркала (graphics/planar_mirror.gd). Пескоструй — это то же
// серебро под шершавым стеклом: свет комнаты в нём не отражается чётко, а расплывается молочным
// свечением. Поэтому полоса — обычная освещаемая вещь (текстура рамки по UV) плюс размытая картинка
// отражения рядом с этим местом (UV2 — в осях зеркальной части, у полосы выходит за 0..1).
shader_type spatial;
render_mode specular_disabled, cull_back;

#include "res://graphics/compat_srgb.gdshaderinc"

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform sampler2D reflection : hint_default_black, filter_linear;
uniform float linear_input = 1.0;
uniform float live = 1.0;
// сколько размытого отражения добавляется к цвету полосы
uniform float glow = 0.35;
// радиус размытия, доля ширины зеркала
uniform float blur = 0.09;

vec3 to_lin(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

void fragment() {
	vec3 a = compat_lin(texture(albedo_tex, UV).rgb);
	vec2 w = clamp(UV2, vec2(0.0), vec2(1.0));
	vec3 sum = vec3(0.0);
	for (int i = -2; i <= 2; i++) {
		for (int j = -2; j <= 2; j++) {
			vec2 q = clamp(w + vec2(float(i), float(j) * 1.36) * blur * 0.5, vec2(0.0), vec2(1.0));
			sum += texture(reflection, vec2(1.0 - q.x, q.y)).rgb;
		}
	}
	vec3 r = sum / 25.0;
	if (linear_input < 0.5) {
		r = to_lin(r);
	}
	ALBEDO = compat_enc(a);
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
	EMISSION = compat_enc(a * r * glow * live);
}
