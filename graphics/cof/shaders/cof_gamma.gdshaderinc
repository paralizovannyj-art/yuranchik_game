#ifndef COF_GAMMA_INC
#define COF_GAMMA_INC
// Цвет GoldSrc (в экранной гамме) → туда, где его ждёт Godot.
// Замерено пробной сценой (квадраты известного цвета, оба режима, экспозиция 1.4):
// - Vulkan (Forward+): ALBEDO — линейный цвет, смешивание в линейном пространстве → переводим;
// - OpenGL («Слабый ПК»): ALBEDO читается как экранный цвет (sRGB), сложение (blend_add)
//   идёт в экранной гамме — ровно как в GoldSrc → оставляем как есть.
// На чёрном фоне оба режима дают одно и то же; на светлом сложение на Vulkan слабее,
// на OpenGL — точно как в Cry of Fear.
// OpenGL у Godot 4.7 переводит ALBEDO приближённо: сначала многочленом в линейный
// (x·(x·(x·0.3053 + 0.6822) + 0.0125)), на выходе — степенью (1.055·l^(1/2.4) − 0.055) без
// линейного участка у чёрного. Замерено (эталон c_apartment1, 2026-12-05): экранный цвет 0.05 выходил
// 7/255 вместо 13, 0.02 — чёрным. Поэтому подаём такой x, чтобы после обоих шагов вышло ровно c.
// Обратный многочлен (Ньютон): какой x Godot превратит в линейный l.
vec3 cof_compat_from_linear(vec3 l) {
	l = max(l, vec3(0.0));
	vec3 x = pow(l, vec3(1.0 / 2.2));
	for (int i = 0; i < 4; i++) {
		vec3 f = x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - l;
		vec3 d = x * (x * 0.915918033 + 1.364342222) + 0.012522878;
		x = max(x - f / max(d, vec3(1e-6)), vec3(0.0));
	}
	return x;
}

// OpenGL: что подать в ALBEDO / EMISSION, чтобы на экране вышел экранный цвет c при экспозиции
// окружения exposure (она умножает линейный цвет перед выходом).
vec3 cof_compat_screen(vec3 c, float exposure) {
	c = clamp(c, vec3(0.0), vec3(1.0));
	return cof_compat_from_linear(pow((c + 0.055) / 1.055, vec3(2.4)) / exposure);
}

vec3 cof_out(vec3 c) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	return cof_compat_screen(c, 1.0);
#else
	c = max(c, vec3(0.0));
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
#endif
}
#endif
