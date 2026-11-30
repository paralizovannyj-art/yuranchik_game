// Пост-обработка Cry of Fear, перенесённая по исходникам DeCoF (caixax/DeCoF).
// Порядок как в игре: ч/б (gl_postprocess.cpp)
// -> размытие-«туннель» при ранении (CHud::DrawBlurTest, hud_redraw.cpp)
// -> шум экрана (CNeffect, Neffect_guess.cpp).
// Все числа по умолчанию — из кода и config.cfg Cry of Fear.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear, repeat_disable;

// --- ч/б (gl_grayscale). 0 = цвет, 1 = полностью серый.
// Веса яркости из кода: 0.32, 0.59, 0.09.
uniform float grayscale : hint_range(0.0, 1.0) = 0.0;

// --- размытие-«туннель» (gl_screenblur). Включается при ранении на 0.15 с.
// Кадр рисуется поверх себя 21 раз, каждая копия больше прошлой на
// 32x24 точки экрана 640x480 (gl_blurstepsx/y) с прозрачностью gl_opacity 0.5.
uniform float blur_on : hint_range(0.0, 1.0) = 0.0;
uniform float blur_opacity : hint_range(0.0, 1.0) = 0.5;
uniform float blur_step_x = 32.0;
uniform float blur_step_y = 24.0;

// --- шум экрана (cl_noiseeffect / cl_noiseamount 0.6).
// Спрайт subtle_noise 256x256 (20 кадров) плиткой по экрану,
// в каждой плитке каждый кадр — случайный кадр 1..19, сложение (additive).
uniform float noise_amount : hint_range(0.0, 2.0) = 0.6;
uniform sampler2D noise_sheet : filter_linear, repeat_enable;
uniform vec2 noise_grid = vec2(5.0, 4.0);
uniform float noise_frames = 20.0;
uniform float noise_tile_px = 256.0;
uniform float frame_seed = 0.0;

// --- в коде игры загружены, но в версии 1.6a не рисуются: оставлены выключенными.
uniform float camnoise_amount : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D camnoise_sheet : filter_linear, repeat_enable;
uniform float scanlines_amount : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D scanlines_tex : filter_linear, repeat_enable;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

vec3 scene(vec2 uv) {
	vec3 c = textureLod(screen_tex, clamp(uv, vec2(0.0), vec2(1.0)), 0.0).rgb;
	float g = dot(c, vec3(0.32, 0.59, 0.09));
	return mix(c, vec3(g), grayscale);
}

vec3 sheet_frame(sampler2D sheet, vec2 grid, float frame, vec2 local) {
	vec2 cell = vec2(mod(frame, grid.x), floor(frame / grid.x));
	return texture(sheet, (cell + fract(local)) / grid).rgb;
}

void fragment() {
	vec2 uv = SCREEN_UV;
	vec3 col = scene(uv);

	if (blur_on > 0.5) {
		// размеры копий в долях экрана: (start + i*step) / 640 и / 480
		vec2 step_frac = vec2(blur_step_x / 640.0, blur_step_y / 480.0);
		int steps = int(640.0 / blur_step_x) + 1;
		for (int i = 0; i < 64; i++) {
			if (i >= steps) { break; }
			vec2 size = step_frac * float(i + 2);
			vec2 local = (uv - 0.5) / size + 0.5;
			if (local.x >= 0.0 && local.x <= 1.0 && local.y >= 0.0 && local.y <= 1.0) {
				col = mix(col, scene(local), blur_opacity);
			}
		}
	}

	vec2 px = SCREEN_UV / SCREEN_PIXEL_SIZE;
	vec2 tile = floor(px / noise_tile_px);
	vec2 local = px / noise_tile_px;
	if (noise_amount > 0.0) {
		float f = 1.0 + floor(hash(tile + frame_seed * 1.37) * (noise_frames - 1.0));
		col += sheet_frame(noise_sheet, noise_grid, f, local) * noise_amount;
	}
	if (camnoise_amount > 0.0) {
		float f = floor(hash(tile + frame_seed * 2.11) * 4.0);
		col += sheet_frame(camnoise_sheet, vec2(2.0), f, local) * camnoise_amount;
	}
	if (scanlines_amount > 0.0) {
		col += texture(scanlines_tex, local).rgb * scanlines_amount;
	}

	COLOR = vec4(col, 1.0);
}
