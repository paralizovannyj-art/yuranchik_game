// Точечные частицы движка Cry of Fear (R_DrawParticles в R_PART.C): треугольник с текстурой-точкой
// 8×8 (круглое пятно 4×4 в углу), цвет из палитры игры, без света, с вырезом по прозрачности.
// Цвет — в цвете вершин (экранная гамма). Ставит graphics/cof/cof_engine_fx.gd.
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

void fragment() {
	FOG = cof_black_fog_value(VERTEX);
	// точка занимает квадрат UV 0…0.5 (пиксели 0–3 из 8), углы срезаны
	vec2 d = abs(UV - vec2(0.25)) / 0.25;
	if (d.x + d.y > 1.5 || max(d.x, d.y) > 1.0) {
		discard;
	}
	ALBEDO = cof_out(COLOR.rgb);
}
