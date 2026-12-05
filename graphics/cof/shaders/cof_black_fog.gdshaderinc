// BlackFog из Cry of Fear (tri.cpp): пока включён туман env_fog (CofFog) и камера не под водой,
// всё прозрачное (спрайты, прозрачные объекты и модели, частицы, лучи) тонет не в цвете тумана,
// а в чёрном: сложение гаснет, обычная прозрачность темнеет. Под водой и без env_fog туман
// на прозрачное не действует совсем (TriAPI Fog выключает GL_FOG) — как в игре.
// Значения ставит graphics/cof/cof_fog.gd в общий параметр cof_black_fog:
// x — начало, y — конец (метры, линейно по глубине, как glFog GL_LINEAR), z — 1, если туман включён.
global uniform vec4 cof_black_fog;

vec4 cof_black_fog_value(vec3 view_vertex) {
	float a = 0.0;
	if (cof_black_fog.z > 0.5) {
		a = clamp((-view_vertex.z - cof_black_fog.x) / max(cof_black_fog.y - cof_black_fog.x, 0.0001), 0.0, 1.0);
	}
	return vec4(0.0, 0.0, 0.0, a);
}
