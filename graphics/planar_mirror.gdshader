// Стекло зеркала (graphics/planar_mirror.gd). Отражение — картинка второй камеры «за зеркалом»
// (reflection, UV модели — проекция на зеркальную часть, слева направо и снизу вверх; картинку
// камеры надо отразить по горизонтали). Поверх — слой bt_mirror_glass.png: RGB — сколько отражения
// остаётся (облезшая амальгама темнее), A — матовый налёт (капли, известь, паста), его освещает
// свет комнаты и фонарик, как обычную вещь. Бликов нет (как у всех материалов игры).
shader_type spatial;
render_mode specular_disabled, cull_back;

#include "res://graphics/compat_srgb.gdshaderinc"

uniform sampler2D reflection : hint_default_black, filter_linear;
uniform sampler2D dirt : hint_default_white, filter_linear_mipmap;
// 1 — картинка камеры в линейных цветах (обычный режим, HDR), 0 — в sRGB (OpenGL)
uniform float linear_input = 1.0;
// 0 — камера за зеркалом сейчас не рисует (игрок сбоку или сзади): только тёмное стекло
uniform float live = 1.0;
uniform float strength : hint_range(0.0, 1.5) = 0.92;
uniform vec3 haze_color : source_color = vec3(0.78, 0.80, 0.76);
// тёмное стекло, когда отражения нет
uniform vec3 idle_color : source_color = vec3(0.035, 0.04, 0.038);

vec3 to_lin(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

void fragment() {
	vec4 d = texture(dirt, UV);
	vec3 tint = to_lin(d.rgb);
	float haze = d.a;
	vec3 r = texture(reflection, vec2(1.0 - UV.x, UV.y)).rgb;
	if (linear_input < 0.5) {
		r = to_lin(r);
	}
	r = mix(compat_lin(idle_color), r, live);
	ALBEDO = compat_enc(compat_lin(haze_color) * haze);
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
	EMISSION = compat_enc(r * tint * strength * (1.0 - haze));
}
