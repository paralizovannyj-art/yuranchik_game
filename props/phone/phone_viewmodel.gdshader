// Рука с телефоном (вид от первого лица): рисуется поверх тела Юрчика и всего мира,
// как оружие в Cry of Fear (GoldSrc сжимает глубину вьюмодели). Иначе, если смотреть
// вниз, телефон с рукой уходит сквозь куртку. Глубина не выключена, а сжата к камере:
// внутри руки и телефона порядок граней остаётся правильным.
// Матовый, без бликов (ps2-style); экран телефона светится сам (screen = true).
shader_type spatial;
render_mode cull_disabled, specular_disabled;

uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_texture : source_color, filter_linear_mipmap, repeat_enable;
uniform bool use_texture = false;
uniform sampler2D screen_texture : source_color, filter_linear;
uniform bool screen = false;
// какая доля глубины остаётся (0.1 — вся рука в первых 10 % глубины у камеры)
uniform float depth_keep = 0.1;

void vertex() {
	POSITION = PROJECTION_MATRIX * MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	// обратная глубина Godot: 1 — у камеры, 0 — далеко
	POSITION.z = mix(POSITION.w, POSITION.z, depth_keep);
}

void fragment() {
	if (screen) {
		ALBEDO = vec3(0.0);
		EMISSION = texture(screen_texture, UV).rgb;
	} else {
		vec4 c = albedo;
		if (use_texture) {
			c *= texture(albedo_texture, UV);
		}
		ALBEDO = c.rgb;
	}
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
}
