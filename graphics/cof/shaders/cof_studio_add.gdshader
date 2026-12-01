// Освещение моделей как в Cry of Fear, модель со сложением (kRenderTransAdd: glBlendFunc(SRC_ALPHA, ONE),
// глубина не пишется) — например, капля dripper. Вся логика — в cof_studio.gdshaderinc.
shader_type spatial;
render_mode specular_disabled, diffuse_lambert, cull_disabled, blend_add, depth_draw_never;
#include "res://graphics/cof/shaders/cof_studio.gdshaderinc"
