// Освещение моделей как в Cry of Fear, модель со сложением (kRenderTransAdd: glBlendFunc(SRC_ALPHA, ONE),
// глубина не пишется, прозрачность = renderamt / 255) — капля dripper, rendermode 5 у env_model,
// второй проход «светящейся оболочки» (renderfx 19). // Вся логика — в cof_studio.gdshaderinc.
shader_type spatial;
render_mode specular_disabled, diffuse_lambert, cull_disabled, blend_add, depth_draw_never;
#define COF_ALPHA
#define COF_BLACK_FOG
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_studio.gdshaderinc"
