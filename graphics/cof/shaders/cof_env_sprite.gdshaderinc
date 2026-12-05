// Спрайт энтити Cry of Fear (env_sprite и всё, что движок рисует через R_DrawSpriteModel, GL_RMAIN.C).
// Общий код для cof_env_sprite_add / _glow / _mix. Ставит graphics/cof/cof_sprite.gd.
// Как в движке:
// - квадрат размером с кадр × scale, в центре — точка энтити;
// - поворот к камере по типу спрайта (R_GetSpriteAxes): 0 vp_parallel — как экран,
//   1 vp_parallel_upright — стоит вертикально, поворачивается вслед за взглядом,
//   2 facing_upright — стоит вертикально, смотрит на камеру, 3 oriented — по углам энтити,
//   4 vp_parallel_oriented — как экран, но повёрнут на крен (angles z); у 0 крен тоже
//   работает, если он не ноль (так повёрнуты вспышки рикошета);
// - цвет и прозрачность считаются в экранной гамме, на выходе cof_out().
#include "res://graphics/cof/shaders/cof_texgamma.gdshaderinc"
uniform sampler2D sprite_tex : filter_linear_mipmap, repeat_disable;
uniform ivec2 sheet = ivec2(1, 1);
uniform float frame = 0.0;
// полный размер квадрата в метрах (ширина, высота кадра × scale)
uniform vec2 size = vec2(1.0);
uniform int orient = 0;
uniform float roll = 0.0;
// цвет и прозрачность, как glColor4ub в R_DrawSpriteModel (0..1)
uniform vec4 tint = vec4(1.0);
// kRenderTransColor: цвет берётся только из tint, от картинки — лишь прозрачность
uniform bool color_only = false;

#include "res://graphics/cof/shaders/cof_gamma.gdshaderinc"

void vertex() {
	vec3 center = (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 r = vec3(1.0, 0.0, 0.0);
	vec3 u = vec3(0.0, 1.0, 0.0);
	if (orient == 1 || orient == 2) {
		u = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
		vec3 vpn = orient == 1 ? vec3(0.0, 0.0, -1.0) : normalize(center);
		r = normalize(cross(vpn, u));
	} else if (orient == 3) {
		r = normalize(MODELVIEW_MATRIX[0].xyz);
		u = normalize(MODELVIEW_MATRIX[1].xyz);
	} else if (orient == 4 || (orient == 0 && roll != 0.0)) {
		r = vec3(cos(roll), sin(roll), 0.0);
		u = vec3(-sin(roll), cos(roll), 0.0);
	}
	VERTEX = center + r * VERTEX.x * size.x + u * VERTEX.y * size.y;
	float f = floor(frame + 0.001);
	float col = mod(f, float(sheet.x));
	float row = floor(f / float(sheet.x));
	UV = (UV + vec2(col, row)) / vec2(sheet);
}
