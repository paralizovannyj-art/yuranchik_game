// Глазок входной двери (world/peephole.gd): картинка широкой камеры за линзой сворачивается в круг
// «рыбьего глаза» — середина крупно, к краю всё сжимается и мылится, по краю тёмное кольцо и
// цветная кайма, вокруг — чернота (это дверь у самого глаза). Слой ниже PS2-фильтра: тон и зерно
// ложатся сверху, как на всё остальное.
//   peep  — 0: просто экран (пока подходит к двери), 1: вид в глазок
//   fade  — затемнение всего экрана (подошёл вплотную — темно)
//   open  — раскрытие кружка 0..1 (глаз привыкает / отходит)
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float peep : hint_range(0.0, 1.0) = 1.0;
uniform float fade : hint_range(0.0, 1.0) = 0.0;
uniform float open : hint_range(0.0, 1.0) = 1.0;
uniform float src_half_fov = 65.0;   // половина угла камеры по вертикали, ° (lens_fov / 2)
uniform float max_angle = 62.0;      // какой угол обзора приходится на край кружка, °
uniform float radius = 0.46;         // радиус кружка — доля высоты экрана
uniform vec2 center_off = vec2(0.0); // глаз не точно по оси линзы — кружок чуть съезжает
uniform vec3 tint : source_color = vec3(0.93, 0.95, 0.86);   // стекло чуть желтит

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec2 res = 1.0 / SCREEN_PIXEL_SIZE;
	float aspect = res.x / res.y;
	vec3 col;
	if (peep < 0.5) {
		col = texture(screen_tex, SCREEN_UV).rgb;
	} else {
		vec2 p = (SCREEN_UV - 0.5 - center_off) * vec2(aspect, 1.0);
		float len_p = length(p);
		float r = len_p / radius;                       // 0 в середине, 1 у края кружка
		vec2 dir = len_p > 1e-5 ? p / len_p : vec2(0.0);
		float theta = min(r, 1.05) * radians(max_angle);
		float src_r = tan(theta) / tan(radians(src_half_fov));   // в долях половины высоты кадра
		vec2 src = 0.5 + dir * src_r * 0.5 / vec2(aspect, 1.0);
		// мыло: стекло дешёвое — чуть мягко везде, к краю сильнее; цветная кайма у края
		float lod = 0.25 + smoothstep(0.5, 1.0, r) * 1.8;
		float ca = 0.006 * r * r;
		col.r = textureLod(screen_tex, src + dir * ca, lod).r;
		col.g = textureLod(screen_tex, src, lod).g;
		col.b = textureLod(screen_tex, src - dir * ca, lod).b;
		col *= tint;
		// к краю темнеет (линза виньетирует), у самого края — тёмное кольцо оправы
		col *= mix(1.0, 0.45, smoothstep(0.65, 1.0, r));
		float ring = smoothstep(0.9, 0.97, r) * (1.0 - smoothstep(0.97, 1.0, r));
		col *= 1.0 - 0.6 * ring;
		// пылинки и разводы на стекле
		float dust = step(0.9992, hash(floor(SCREEN_UV * res / 4.0)));
		col *= 1.0 - dust * 0.25;
		// кружок раскрывается (open) и обрезается мягко
		float edge = mix(0.02, 1.0, open);
		col *= 1.0 - smoothstep(edge - 0.04, edge, r);
	}
	col *= 1.0 - fade;
	COLOR = vec4(col, 1.0);
}
