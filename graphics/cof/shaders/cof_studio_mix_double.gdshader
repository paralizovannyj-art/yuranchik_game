// То же, что cof_studio_mix.gdshader, но двусторонняя. // Вся логика — в cof_studio.gdshaderinc.
shader_type spatial;
render_mode specular_disabled, diffuse_lambert, cull_disabled, blend_mix, depth_draw_never;
#define COF_ALPHA
#define COF_BLACK_FOG
#include "res://graphics/cof/shaders/cof_black_fog.gdshaderinc"
#include "res://graphics/cof/shaders/cof_studio.gdshaderinc"
