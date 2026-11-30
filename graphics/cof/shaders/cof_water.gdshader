// Вода Cry of Fear (water_fp.cg + CgWater_guess.cpp из DeCoF).
// В игре поверхность воды показывает картинку за собой, сдвинутую по шумовой
// текстуре textures/noise.tga: сдвиг по вертикали экрана = 0.05 * (R + G),
// маска оставляет эффект только там, где вода. Здесь маска = сама поверхность.
// Ставится материалом на плоскость воды (лужа, река, затопленный пол).
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D distort_tex : filter_linear, repeat_enable;
// TexOffset в игре = (0, 0.05, 0, 0.05)
uniform float distort_amount : hint_range(0.0, 0.2) = 0.05;
// насколько быстро плывёт рябь (в игре текстура сдвигается вместе с кадром)
uniform float flow_speed = 0.03;
// размер ряби: сколько раз шум помещается на экране
uniform float screen_tiles = 1.0;
// оттенок воды (1,1,1 = как в игре, без окраски)
uniform vec3 tint : source_color = vec3(1.0);
// только для «Слабого ПК»: экспозиция окружения (tonemap_exposure), см. ниже
uniform float compat_exposure = 1.4;

void fragment() {
	vec2 n = texture(distort_tex, SCREEN_UV * screen_tiles + vec2(0.0, TIME * flow_speed)).rg;
	// в игре сдвиг только вниз (0..0.1); среднее вычтено, чтобы отражение не уезжало
	vec2 uv = SCREEN_UV + vec2(0.0, distort_amount * (n.r + n.g - 1.0));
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
