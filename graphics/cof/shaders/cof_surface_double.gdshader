// Рельеф и блики стен как в Cry of Fear (двусторонний материал). Вся логика — в cof_surface.gdshaderinc.
shader_type spatial;
// specular_disabled не ставим: он выключил бы и наш блик. Блеск неба/окружения и так 0 (SPECULAR = 0).
render_mode diffuse_lambert, cull_disabled;
#include "res://graphics/cof/shaders/cof_surface.gdshaderinc"
