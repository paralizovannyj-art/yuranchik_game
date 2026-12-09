// Вид из окна ночью: двор зимой, панельный дом напротив с редкими горящими окнами,
// дальний дом в дымке, снег на земле и дворовый фонарь. Всё нарисовано в шейдере на одной плоскости.
// Плоскость стоит снаружи за окнами квартиры, светится сама (unshaded), картинка грубая, как на PS2.
shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;

// Размер «пикселя» картинки: чем меньше, тем грубее
uniform vec2 resolution = vec2(320.0, 180.0);
uniform float brightness : hint_range(0.0, 3.0) = 1.0;

uniform vec3 sky_top : source_color = vec3(0.012, 0.016, 0.032);
uniform vec3 sky_glow : source_color = vec3(0.085, 0.075, 0.085);   // засветка города у горизонта
uniform vec3 facade : source_color = vec3(0.022, 0.024, 0.03);
uniform vec3 far_facade : source_color = vec3(0.04, 0.042, 0.05);
uniform vec3 snow : source_color = vec3(0.11, 0.12, 0.15);
uniform vec3 lamp_color : source_color = vec3(0.78, 0.88, 1.0);

// Дом напротив: левый край, правый край, верх (доля плоскости, 0 — верх), низ = земля
uniform vec4 house = vec4(0.12, 0.86, 0.26, 0.74);
uniform vec2 house_grid = vec2(22.0, 9.0);     // окон по ширине, этажей
uniform float lit_share : hint_range(0.0, 1.0) = 0.16;
// Дальний дом
uniform vec4 far_house = vec4(0.0, 0.3, 0.42, 0.74);
uniform vec2 far_grid = vec2(12.0, 5.0);
// Фонарь во дворе (координаты на плоскости)
uniform vec2 lamp_pos = vec2(0.5, 0.66);

float hash(vec2 p) {
	p = fract(p * vec2(234.34, 435.345));
	p += dot(p, p + 34.23);
	return fract(p.x * p.y);
}

// Окна одного дома. Возвращает цвет (vec3) и маску «внутри дома» в w.
vec4 building(vec2 uv, vec4 box, vec2 grid, vec3 wall, float seed, float lit, float dim) {
	if (uv.x < box.x || uv.x > box.y || uv.y < box.z || uv.y > box.w) {
		return vec4(0.0);
	}
	vec2 local = vec2((uv.x - box.x) / (box.y - box.x), (uv.y - box.z) / (box.w - box.z));
	vec2 cell = floor(local * grid);
	vec2 f = fract(local * grid);
	vec3 col = wall;
	// межпанельные швы — чуть темнее
	if (f.y > 0.92) {
		col *= 0.75;
	}
	bool win = f.x > 0.28 && f.x < 0.72 && f.y > 0.22 && f.y < 0.7;
	if (win) {
		float h = hash(cell + seed);
		col = wall * 0.55;
		if (h < lit) {
			float k = hash(cell.yx + seed * 3.1);
			vec3 warm = mix(vec3(1.0, 0.52, 0.2), vec3(1.0, 0.82, 0.55), k);
			// изредка — голубой свет телевизора, он чуть дрожит
			if (k > 0.86) {
				warm = vec3(0.45, 0.6, 1.0) * (0.75 + 0.25 * sin(TIME * (3.0 + k * 5.0) + h * 40.0));
			}
			// шторы: окно светится неровно
			float curtain = mix(0.55, 1.0, step(0.5, fract(f.x * 2.0 + k)));
			col = warm * (0.35 + 0.65 * hash(cell + 7.0)) * curtain * dim;
		}
	}
	return vec4(col, 1.0);
}

void fragment() {
	vec2 uv = (floor(UV * resolution) + 0.5) / resolution;

	// небо
	vec3 col = mix(sky_top, sky_glow, smoothstep(0.0, 0.75, uv.y));

	// дальний дом в дымке
	vec4 fb = building(uv, far_house, far_grid, far_facade, 11.0, 0.22, 0.35);
	if (fb.w > 0.0) {
		col = mix(col, fb.rgb, 0.8);
	}
	// дом напротив
	vec4 hb = building(uv, house, house_grid, facade, 3.0, lit_share, 0.9);
	if (hb.w > 0.0) {
		col = hb.rgb;
	}

	// земля в снегу, светлее у фонаря
	float ground = house.w;
	if (uv.y > ground) {
		float d = length((uv - vec2(lamp_pos.x, ground + 0.06)) * vec2(1.0, 3.0));
		col = snow * (0.5 + 1.6 * exp(-d * 6.0));
	}

	// столб и ореол фонаря
	vec2 dl = (uv - lamp_pos) * vec2(1.0, resolution.y / resolution.x);
	if (abs(uv.x - lamp_pos.x) < 0.0025 && uv.y > lamp_pos.y && uv.y < ground + 0.05) {
		col = vec3(0.01);
	}
	col += lamp_color * exp(-length(dl) * 70.0) * 1.6;
	col += lamp_color * exp(-length(dl) * 9.0) * 0.12;

	ALBEDO = col * brightness;
}
