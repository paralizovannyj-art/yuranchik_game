// Меш модели с флагом текстуры additive (STUDIO_NF_ADDITIVE, 32): glBlendFunc(SRC_ALPHA, ONE),
// глубина пишется, свет остаётся; туман обычный (меш рисуется вместе с непрозрачной моделью). // Вся логика — в cof_studio.gdshaderinc.
shader_type spatial;
render_mode specular_disabled, diffuse_lambert, cull_back, blend_add, depth_draw_always;
#define COF_ALPHA
#include "res://graphics/cof/shaders/cof_studio.gdshaderinc"
