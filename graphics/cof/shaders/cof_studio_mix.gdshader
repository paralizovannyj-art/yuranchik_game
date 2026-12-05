// Освещение моделей как в Cry of Fear, прозрачная модель (kRenderTransTexture/TransAlpha:
// glBlendFunc(SRC_ALPHA, ONE_MINUS_SRC_ALPHA), глубина не пишется, прозрачность = renderamt / 255),
// односторонняя — rendermode 2/4 у env_model, стеклянные обломки. // Вся логика — в cof_studio.gdshaderinc.
shader_type spatial;
render_mode specular_disabled, diffuse_lambert, cull_back, blend_mix, depth_draw_never;
#define COF_ALPHA
#define COF_BLACK_FOG
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_studio.gdshaderinc"
