// Небо Cry of Fear (gfx/env/<имя>rt/bk/lf/ft/up/dn.tga) — шесть картинок куба.
// Какая картинка какой стороне: как в движке GoldSrc (порядок r_skyTexOrder + st_to_vec):
// rt — +X, lf — −X, bk — +Y, ft — −Y, up — верх, dn — низ (оси GoldSrc: Y = −Z Godot, Z = вверх).
// Проверено по стыкам картинок sorgard и blue22 — края совпадают.
// Небо в игре не освещается и не тонет в тумане — картинка как есть.
shader_type sky;
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform sampler2D tex_rt : filter_linear, repeat_disable;
uniform sampler2D tex_lf : filter_linear, repeat_disable;
uniform sampler2D tex_bk : filter_linear, repeat_disable;
uniform sampler2D tex_ft : filter_linear, repeat_disable;
uniform sampler2D tex_up : filter_linear, repeat_disable;
uniform sampler2D tex_dn : filter_linear, repeat_disable;
// яркость (1 — как в игре)
uniform float brightness = 1.0;

vec3 face(sampler2D t, float s, float tt) {
	vec2 uv = vec2((s + 1.0) * 0.5, (1.0 - tt) * 0.5);
	return cof_texg3(texture(t, clamp(uv, vec2(0.002), vec2(0.998))).rgb);
}

void sky() {
	vec3 g = vec3(EYEDIR.x, -EYEDIR.z, EYEDIR.y);
	vec3 a = abs(g);
	vec3 c;
	if (a.x >= a.y && a.x >= a.z) {
		if (g.x > 0.0) {
			c = face(tex_rt, -g.y / a.x, g.z / a.x);
		} else {
			c = face(tex_lf, g.y / a.x, g.z / a.x);
		}
	} else if (a.y >= a.z) {
		if (g.y > 0.0) {
			c = face(tex_bk, g.x / a.y, g.z / a.y);
		} else {
			c = face(tex_ft, -g.x / a.y, g.z / a.y);
		}
	} else {
		if (g.z > 0.0) {
			c = face(tex_up, -g.y / a.z, -g.x / a.z);
		} else {
			c = face(tex_dn, -g.y / a.z, g.x / a.z);
		}
	}
	COLOR = cof_out(c * brightness);
}
