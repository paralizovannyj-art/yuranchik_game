// Снег, дождь, круги на воде и брызги Cry of Fear (tri.cpp: DrawRain, DrawFXObjects).
// Скрипт graphics/cof/cof_weather.gd пишет каждую каплю один раз — когда она появилась:
//   положение экземпляра        — откуда начала падать;
//   COLOR.a                     — яркость (0.12–0.2 у капли);
//   INSTANCE_CUSTOM             — (время появления, ветер x, ветер z, —) у капли,
//                                 (время появления, жизнь, —, —) у круга и брызг.
// Дальше видеокарта сама двигает её по времени now — так тысячи капель не грузят скрипт.
shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled, skip_vertex_transform;
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

// 0 — снег, 1 — дождь, 2 — круг на воде, 3 — брызги
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform int kind = 0;
uniform sampler2D sprite_tex : filter_linear_mipmap, repeat_disable;
uniform ivec2 sheet = ivec2(1, 1);
uniform int frames = 1;
// текущее время скрипта (секунды)
uniform float now = 0.0;
// скорость падения, м/с (снег 200, дождь 900 юнитов/с)
uniform float fall_speed = 5.08;
// высота, откуда падают (верх), и полоса проявления снега (80 юнитов)
uniform float top = 10.0;
uniform float fade_dist = 2.032;
// размеры в метрах: снежинка 6 юнитов; капля полуширина 8 и полувысота 46; брызги 10
uniform float snow_size = 0.1524;
uniform float drip_half_width = 0.2032;
uniform float drip_half_height = 1.1684;
uniform float splash_size = 0.254;
// круг растёт на 25 юнитов в секунду (полуразмер)
uniform float ring_growth = 0.635;
// кадров брызг в секунду (в игре — один кадр картинки на кадр экрана)
uniform float splash_fps = 60.0;

varying float v_alpha;

void vertex() {
	vec3 start = MODEL_MATRIX[3].xyz;
	float age = max(now - INSTANCE_CUSTOM.x, 0.0);
	float a = COLOR.a;
	vec3 world;
	if (kind <= 1) {
		vec3 vel = vec3(INSTANCE_CUSTOM.y, -fall_speed, INSTANCE_CUSTOM.z);
		vec3 p = start + vel * age;
		if (kind == 0) {
			// снежинка лицом к экрану; верхние 80 юнитов проявляется
			if (p.y > top - fade_dist) {
				a *= clamp((top - p.y) / fade_dist, 0.0, 1.0);
			}
			vec3 c = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
			VERTEX = c + vec3(VERTEX.xy * snow_size, 0.0);
		} else {
			// треугольник капли: поперёк — перпендикулярно направлению на камеру по горизонтали,
			// верх смещён против ветра, низ — по ветру (сдвиг = ветер / 900 * 46)
			vec2 to = CAMERA_POSITION_WORLD.xz - p.xz;
			to = length(to) > 0.0001 ? normalize(to) : vec2(1.0, 0.0);
			vec3 side = vec3(-to.y, 0.0, to.x) * drip_half_width;
			vec3 shift = vec3(vel.x, 0.0, vel.z) * (drip_half_height / fall_speed);
			vec3 up = vec3(0.0, drip_half_height, 0.0) - shift;
			world = p + side * VERTEX.x + up * VERTEX.y;
			VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
		}
	} else {
		float size;
		float frame = 0.0;
		if (kind == 2) {
			float life = INSTANCE_CUSTOM.y;
			a *= clamp((life - age) / life, 0.0, 1.0);
			size = age * ring_growth * 2.0;
		} else {
			size = splash_size;
			frame = min(floor(age * splash_fps), float(frames - 1));
		}
		world = start + vec3(VERTEX.x * size, 0.0, VERTEX.z * size);
		VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
		float col = mod(frame, float(sheet.x));
		float row = floor(frame / float(sheet.x));
		UV = (UV + vec2(col, row)) / vec2(sheet);
	}
	v_alpha = a;
}

void fragment() {
	vec3 t = cof_texg3(texture(sprite_tex, UV).rgb);
	ALBEDO = cof_out(t * v_alpha);
	ALPHA = 1.0;
}
