// Спрайты Cry of Fear (погода, брызги, частицы, трава) — общий код для cof_sprite_add / cof_sprite_mix.
// Рисуются пачкой через MultiMesh (graphics/cof/cof_sprite_batch.gd):
//   цвет экземпляра (COLOR)       — цвет и прозрачность, как Color4f в GoldSrc;
//   INSTANCE_CUSTOM.x             — номер кадра в сетке кадров;
//   INSTANCE_CUSTOM.y             — поворот картинки (радианы), если она смотрит в камеру.
// GoldSrc считает и складывает цвета прямо в экранной гамме (без sRGB). Здесь так же:
// картинка читается как есть (без source_color), вся математика — в гамме, и только на выходе
// цвет переводится туда, где его ждёт Godot: на Vulkan — в линейный, на OpenGL («Слабый ПК»)
// ALBEDO и так понимается как sRGB. Поэтому слабый снег/дождь выглядят одинаково в обоих режимах
// и такими же бледными, как в игре.
// render_mode задаётся в самом шейдере, обязательно со skip_vertex_transform.

#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform sampler2D sprite_tex : filter_linear_mipmap, repeat_disable;
// сколько кадров по горизонтали и вертикали в картинке-сетке (name_4x4.png = 4, 4)
uniform ivec2 sheet = ivec2(1, 1);
// 0 — плоскость как задана (капля, круг на воде), 1 — всегда лицом к экрану (снежинка, дым)
uniform int billboard = 0;

#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

varying vec4 v_color;

void vertex() {
	v_color = COLOR;
	if (billboard == 1) {
		float r = INSTANCE_CUSTOM.y;
		vec2 c = mat2(vec2(cos(r), sin(r)), vec2(-sin(r), cos(r))) * VERTEX.xy;
		float sx = length(MODEL_MATRIX[0].xyz);
		float sy = length(MODEL_MATRIX[1].xyz);
		vec3 center = (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
		VERTEX = center + vec3(c.x * sx, c.y * sy, 0.0);
	} else {
		VERTEX = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	}
	float f = floor(INSTANCE_CUSTOM.x + 0.001);
	float col = mod(f, float(sheet.x));
	float row = floor(f / float(sheet.x));
	UV = (UV + vec2(col, row)) / vec2(sheet);
}
