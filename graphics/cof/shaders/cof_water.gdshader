// Вода Cry of Fear (CgWater_guess.cpp из DeCoF + cgshaders/water_vp.cg, water_fp.cg из игры).
// Как в игре:
// 1) на верх воды кладётся шум textures/noise.tga: плитка 128×128 юнитов от угла воды,
//    плывёт: s += время / cl_waterspeed_x (32), t += cos(время) / cl_waterspeed_y (20);
// 2) картинка за водой берётся со сдвигом ВВЕРХ по экрану на 0.05 × (R + G) шума — от 0 до 0.1
//    размера текстуры экрана (у неё стороны — степени двойки, поэтому в долях экрана сдвиг
//    × (степень двойки ≥ высоты) / высота);
// 3) маска — сама поверхность воды (в игре белый квадрат воды, рисуется только там, где она видна).
// Ставится материалом на плоскость воды (лужа, река, затопленный пол), меш в метрах, верх — +Y.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D distort_tex : filter_linear, repeat_enable;
// TexOffset в игре = (0, 0.05, 0, 0.05)
uniform float distort_amount : hint_range(0.0, 0.2) = 0.05;
// cl_waterspeed_x / cl_waterspeed_y (в коде 32 и 20; в config.cfg игры у y бывает 50)
uniform float waterspeed_x = 32.0;
uniform float waterspeed_y = 20.0;
// размер плитки шума в юнитах GoldSrc (1 / 128 в коде)
uniform float tile_units = 128.0;
// угол воды (mins энтити) в метрах в координатах меша; у PlaneMesh — (−ширина/2, −глубина/2)
uniform vec2 corner = vec2(0.0);
// оттенок воды (1,1,1 = как в игре, без окраски)
uniform vec3 tint : source_color = vec3(1.0);
// только для «Слабого ПК»: экспозиция окружения (tonemap_exposure), см. ниже
uniform float compat_exposure = 1.4;

varying vec2 noise_uv;

void vertex() {
	// оси GoldSrc: x = −z Godot, y = −x Godot; от угла воды в юнитах
	float x_gs = -(VERTEX.z - corner.y) / 0.0254;
	float y_gs = -(VERTEX.x - corner.x) / 0.0254;
	noise_uv = vec2(x_gs, y_gs) / tile_units;
}

void fragment() {
	vec2 uv_n = noise_uv + vec2(TIME / waterspeed_x, cos(TIME) / waterspeed_y);
	vec2 n = texture(distort_tex, uv_n).rg;
	float h = VIEWPORT_SIZE.y;
	float pow2 = exp2(ceil(log2(max(h, 2.0))));
	// в GL вверх по экрану — +t; в Godot SCREEN_UV.y растёт вниз
	vec2 uv = SCREEN_UV - vec2(0.0, distort_amount * (n.r + n.g) * pow2 / h);
	vec3 c = textureLod(screen_tex, clamp(uv, vec2(0.001), vec2(0.999)), 0.0).rgb;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// на OpenGL картинка экрана уже умножена на экспозицию окружения (1.4 в cof_environment),
	// а ALBEDO там понимается как экранный цвет и умножится на неё ещё раз — лужа стала бы
	// светлее пола. Убираем лишнюю экспозицию в линейном пространстве.
	vec3 l = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c)) / compat_exposure;
	c = mix(l * 12.92, 1.055 * pow(l, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), l));
#endif
	ALBEDO = c * tint;
}
