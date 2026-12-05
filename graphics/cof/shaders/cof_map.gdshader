// Стены и пол уровня Cry of Fear — точно как их рисует cl_dll/gl_rsurf.cpp (рендер Paranoia в CoF).
// Без рельефа (DrawNormalPoly): карта освещения × текстура × 2 (ENVSTATE_MUL_X2, GL_RGB_SCALE 2),
// результат упирается в 1. С рельефом (DrawBumpedPoly, 4 текстурных блока):
//   свет = clamp(DOT3(направления, карта нормалей)) × добавочный + основной (упирается в 1),
//   потом × текстура × 2 (RenderSecondPass: GL_DST_COLOR, GL_SRC_COLOR).
// DOT3 (GL_DOT3_RGBA_ARB) = 4 × ((a − 0.5) · (b − 0.5)), обрезается до 0…1.
// Всё в экранной гамме, как в OpenGL у GoldSrc; на выходе cof_out(). Карты освещения собирает
// graphics/cof/import_cof_map.py (gl_lightmap.cpp), рисует узел CofMap.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://graphics/cof/shaders/cof_map.gdshaderinc"
