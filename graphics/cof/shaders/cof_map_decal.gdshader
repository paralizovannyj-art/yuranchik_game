// Декали карты (infodecal) — картинка из decals.wad поверх стены, как R_DrawDecals движка:
// смешивание GL_SRC_ALPHA / GL_ONE_MINUS_SRC_ALPHA. Цвет — последняя ячейка палитры, прозрачность —
// номер цвета (готовит import_cof_map.py). Свет — карта освещения той же стены, как у стены (× 2).
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, blend_mix, depth_draw_never;
#define COF_MAP_DECAL
#include "res://graphics/cof/shaders/cof_map.gdshaderinc"
