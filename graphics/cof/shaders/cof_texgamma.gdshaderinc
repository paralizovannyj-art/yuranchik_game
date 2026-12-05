#ifndef COF_TEXGAMMA_INC
#define COF_TEXGAMMA_INC
// Осветление картинок движком GoldSrc/Cry of Fear (engine_hw/VIEW.C, BuildGammaTable):
// палитра каждой картинки стен (WAD), моделей (MDL), спрайтов (SPR) и неба (TGA, при gl_dither 1)
// проходит через texgammatable: c = pow(c, texgamma / gamma) = pow(c, 2.0 / 2.5) = pow(c, 0.8)
// (GL_DRAW.C:1449, 1651, 1907; GL_WARP.C:709). Тёмное в картинке становится заметно светлее.
// Свои картинки клиента CoF (декали gl_decals.cpp, карты рельефа) шли мимо — им не ставить.
// Степень почти одна и та же в экранной гамме и в линейной (pow перестановочен со степенью 2.2),
// поэтому функция годится для любой выборки текстуры.
const float COF_TEXGAMMA = 0.8;
vec3 cof_texg3(vec3 c) {
	return pow(max(c, vec3(0.0)), vec3(COF_TEXGAMMA));
}
vec4 cof_texg4(vec4 c) {
	return vec4(cof_texg3(c.rgb), c.a);
}
#endif
