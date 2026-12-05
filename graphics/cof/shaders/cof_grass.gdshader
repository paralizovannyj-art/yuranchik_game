// Трава Cry of Fear (grass.cpp, энтити env_grass_sprite) — пачка картинок через MultiMesh.
// Скрипт graphics/cof/cof_grass.gd ставит каждый пучок на землю один раз; поворот и
// исчезание у края считает видеокарта:
//   положение экземпляра   — точка на земле (низ картинки);
//   INSTANCE_CUSTOM        — (ширина ± (знак = зеркально), высота, угол для режима «fixed», —) в метрах.
// Режимы: 0 — параллельно экрану, 1 — лицом к игроку, 2 — постоянный случайный поворот.
// Альфа-тест как kRenderTransAlpha; у края квадрата (последние 30 % радиуса) пучок тает.
// В игре цвет пучка = свет карты в точке под ним (R_LightPoint, quake_bsp.cpp; считается один раз
// при установке, grass.cpp:234): без направления, а фонарик и вспышки на траву не действуют.
// Здесь: только лампы (у них «Блик» > 0), свет — как на полу под пучком (косинус к верху),
// спад к краю радиуса — как в CoF.
shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha, skip_vertex_transform, specular_disabled;

#include "res://graphics/cof/shaders/cof_light_falloff.gdshaderinc"
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform sampler2D sprite_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform int mode = 1;
// радиус квадрата вокруг игрока, м
uniform float radius = 12.7;
uniform float fade_range = 0.7;

varying float v_fade;

void vertex() {
	vec3 base = MODEL_MATRIX[3].xyz;
	vec3 side;
	vec3 to_cam = CAMERA_POSITION_WORLD - base;
	if (mode == 0) {
		side = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z));
	} else if (mode == 1) {
		vec2 t = length(to_cam.xz) > 0.0001 ? normalize(to_cam.xz) : vec2(1.0, 0.0);
		side = vec3(-t.y, 0.0, t.x);
	} else {
		float a = INSTANCE_CUSTOM.z;
		side = vec3(cos(a), 0.0, -sin(a));
	}
	vec3 world = base + side * VERTEX.x * INSTANCE_CUSTOM.x + vec3(0.0, VERTEX.y * INSTANCE_CUSTOM.y, 0.0);
	VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	// свет — с той стороны, где камера, и чуть сверху
	vec3 n = normalize(vec3(to_cam.x, 0.0, to_cam.z) + vec3(0.0, 0.5, 0.0) * length(to_cam.xz) + vec3(0.0, 0.001, 0.0));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// исчезание у края квадрата (по большей из разниц по X и Z, как AlphaDist)
	float f = max(abs(to_cam.x), abs(to_cam.z)) / radius;
	v_fade = f >= 1.0 ? 0.0 : (f <= fade_range ? 1.0 : 1.0 - (f - fade_range) / (1.0 - fade_range));
}

void fragment() {
	vec4 t = cof_texg4(texture(sprite_tex, UV));
	ALBEDO = t.rgb;
	// у картинок травы альфа только 0 или 1 — смешивание даёт тот же вырез, плюс таяние у края
	ALPHA = t.a * v_fade;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}

void light() {
	if (SPECULAR_AMOUNT > 0.0) {
		vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
		DIFFUSE_LIGHT += max(dot(up, LIGHT), 0.0) * cof_falloff(ATTENUATION) * LIGHT_COLOR / PI;
	}
}
