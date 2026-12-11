// PS2-цветокоррекция на весь экран (ориентир: Obscure / Fleshbite / Silent Hill 3).
// Висит на ColorRect во весь экран внутри CanvasLayer. Возвращена из истории git (e31d256) для света квартиры.
// Настройки — в материале сцены (квартира: locations/apartment/lighting/apartment_grade.tres).
//
// Плёнка (переработана 2026-12-11): картинка как кадр старой плёнки, снятой ночью.
// - Зерно мягкое, «комочками», меняется 24 раза в секунду, как кадры плёнки. Чистый чёрный остаётся
//   чёрным, в тенях зерна мало (тьма не рябит, как дешёвая камера), больше всего — в полутонах.
//   Немного цветных пятнышек (красители плёнки).
// - Ореол вокруг ламп чуть красноватый: так свет расплывается в слоях настоящей плёнки (халяция).
// - Яркость кадра еле заметно дрожит, как у проектора.
// - К краям кадра цвета слегка расходятся (старый объектив).
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;

// «Мыльность» PS2 / ЭЛТ — в пикселях картинки 720 строк (не окна): одинаково в окне и на весь экран
uniform float blur_px : hint_range(0.0, 2.0) = 0.4;
// Квантование цвета + дизеринг. Дизеринг выключен (решение 2026-11-22, разбор Garbaj: на PS2 дизеринга нет)
uniform float color_levels : hint_range(4.0, 256.0) = 256.0;
uniform float dither_strength : hint_range(0.0, 2.0) = 0.0;
// Тон
uniform float black_crush : hint_range(0.0, 0.3) = 0.06;   // «съесть» тени
uniform float s_curve : hint_range(0.0, 1.0) = 0.55;       // контраст S-кривой
uniform float saturation : hint_range(0.0, 2.0) = 1.1;
uniform float exposure : hint_range(0.5, 2.0) = 1.1;
uniform vec3 shadow_tint : source_color = vec3(0.0, 0.07, 0.11);    // бирюза в тенях
uniform vec3 highlight_tint : source_color = vec3(1.0, 0.94, 0.86); // тёплые света
// Ореол вокруг ярких мест (поверх glow движка) и его цвет — халяция плёнки (яркость цвет не меняет)
uniform float halo : hint_range(0.0, 1.0) = 0.25;
uniform vec3 halation_tint : source_color = vec3(1.0, 1.0, 1.0);
// Плёнка
uniform float grain : hint_range(0.0, 0.3) = 0.0;          // сила зерна (в полутонах)
uniform float grain_size : hint_range(1.0, 4.0) = 1.8;     // размер «комочков», пиксели 720p
uniform float grain_fps : hint_range(1.0, 60.0) = 24.0;    // как часто зерно меняется (кадры плёнки)
uniform float grain_color : hint_range(0.0, 1.0) = 0.25;   // доля цветных пятнышек
uniform float grain_shadows : hint_range(0.0, 1.0) = 0.5;  // сколько зерна в тенях (0 — тени гладкие)
uniform float flicker : hint_range(0.0, 0.1) = 0.0;        // дрожание яркости кадра
uniform float aberration_px : hint_range(0.0, 3.0) = 0.0;  // расхождение цветов в углах, пиксели 720p
uniform float vignette : hint_range(0.0, 2.0) = 0.9;

const float BAYER[16] = float[](
	0.0, 8.0, 2.0, 10.0,
	12.0, 4.0, 14.0, 6.0,
	3.0, 11.0, 1.0, 9.0,
	15.0, 7.0, 13.0, 5.0);

// Целочисленный хеш (PCG): одинаково случайный на любом экране и в обоих режимах графики,
// без узоров, которые даёт хеш на fract() при больших координатах.
uint pcg(uint v) {
	uint s = v * 747796405u + 2891336453u;
	uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
	return (w >> 22u) ^ w;
}

float rnd(ivec2 p, uint seed) {
	return float(pcg(uint(p.x) ^ pcg(uint(p.y) ^ pcg(seed))) & 16777215u) / 16777215.0;
}

// Мягкий шум: случайные значения в узлах сетки, плавно смешанные между ними. Ответ — около нуля.
float soft_noise(vec2 p, uint seed) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	ivec2 c = ivec2(i);
	float a = rnd(c, seed);
	float b = rnd(c + ivec2(1, 0), seed);
	float d = rnd(c + ivec2(0, 1), seed);
	float e = rnd(c + ivec2(1, 1), seed);
	return mix(mix(a, b, f.x), mix(d, e, f.x), f.y) - 0.5;
}

void fragment() {
	// сколько пикселей окна в одном пикселе 720p
	float k = max(1.0 / (SCREEN_PIXEL_SIZE.y * 720.0), 1.0);
	vec2 px = SCREEN_PIXEL_SIZE * blur_px * k;

	// центр с лёгким расхождением цветов к краям кадра
	vec2 from_c = SCREEN_UV - 0.5;
	vec2 ca = from_c * 2.0 * aberration_px * SCREEN_PIXEL_SIZE * k;
	vec3 c = vec3(
		texture(screen_tex, SCREEN_UV + ca).r,
		texture(screen_tex, SCREEN_UV).g,
		texture(screen_tex, SCREEN_UV - ca).b) * 0.4;
	c += texture(screen_tex, SCREEN_UV + vec2(px.x, 0.0)).rgb * 0.15;
	c += texture(screen_tex, SCREEN_UV - vec2(px.x, 0.0)).rgb * 0.15;
	c += texture(screen_tex, SCREEN_UV + vec2(0.0, px.y)).rgb * 0.15;
	c += texture(screen_tex, SCREEN_UV - vec2(0.0, px.y)).rgb * 0.15;

	// широкий мягкий ореол из мип-уровня, цвета халяции (яркость та же, что у белого)
	vec3 wide = textureLod(screen_tex, SCREEN_UV, 3.5).rgb;
	vec3 hal = halation_tint / max(dot(halation_tint, vec3(0.299, 0.587, 0.114)), 0.001);
	c += max(wide - 0.45, 0.0) * halo * hal;

	// кадр плёнки: номер меняется grain_fps раз в секунду
	uint frame = uint(floor(TIME * grain_fps));
	c *= exposure * (1.0 + flicker * 2.0 * (rnd(ivec2(7, 3), frame) - 0.5));
	// «съедаем» чёрный
	c = max(c - black_crush, 0.0) / (1.0 - black_crush);
	c = clamp(c, 0.0, 1.0);
	// S-кривая
	c = mix(c, c * c * (3.0 - 2.0 * c), s_curve);
	// насыщенность
	float l = dot(c, vec3(0.299, 0.587, 0.114));
	c = mix(vec3(l), c, saturation);
	// сплит-тонирование
	c += shadow_tint * pow(1.0 - l, 3.0);
	c *= mix(vec3(1.0), highlight_tint, smoothstep(0.4, 1.0, l));

	// виньетка
	vec2 d = from_c * vec2(1.0, 0.85);
	c *= clamp(1.0 - dot(d, d) * vignette * 2.2, 0.0, 1.0);

	// зерно плёнки
	if (grain > 0.0) {
		vec2 gp = FRAGCOORD.xy / k;
		uint s = frame * 4u;
		// мелкое + крупное зерно, общее для всех цветов
		float g = soft_noise(gp / 0.9, s) * 1.0 + soft_noise(gp / grain_size, s + 1u) * 1.4;
		// цветные пятнышки красителей — крупнее
		vec3 dye = vec3(
			soft_noise(gp / (grain_size * 1.4), s + 2u),
			soft_noise(gp / (grain_size * 1.4), s + 3u),
			soft_noise(gp / (grain_size * 1.4) + 17.0, s + 2u)) * 1.6;
		vec3 n = mix(vec3(g), dye, grain_color);
		// где зерно видно: чистый чёрный гладкий, в тенях меньше, в полутонах больше всего, в ярком меньше
		float lv = dot(c, vec3(0.299, 0.587, 0.114));
		float where = smoothstep(0.0, 0.1, lv)
			* mix(grain_shadows, 1.0, smoothstep(0.05, 0.3, lv))
			* (1.0 - 0.7 * smoothstep(0.4, 0.95, lv));
		c += n * grain * where;
	}

	// дизеринг + квантование
	ivec2 ip = ivec2(FRAGCOORD.xy) % 4;
	float b = (BAYER[ip.y * 4 + ip.x] / 16.0 - 0.5) * dither_strength;
	c = floor(clamp(c, 0.0, 1.0) * (color_levels - 1.0) + 0.5 + b) / (color_levels - 1.0);

	COLOR = vec4(c, 1.0);
}
