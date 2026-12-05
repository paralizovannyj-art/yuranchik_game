class_name CofTexGamma
## Осветление картинок движком Cry of Fear (texgammatable, engine_hw/VIEW.C): pow(c, 0.8).
## В шейдерах CoF это делает cof_texgamma.gdshaderinc; здесь — для картинок на обычных
## материалах Godot (свечение ламп, круги на воде, капли): готовит осветлённую копию один раз.

const TEXGAMMA := 0.8
static var _cache: Dictionary = {}


static func of(tex: Texture2D) -> Texture2D:
	if tex == null:
		return null
	if _cache.has(tex):
		return _cache[tex]
	var img := tex.get_image()
	if img == null:
		return tex
	img = img.duplicate()
	if img.is_compressed():
		img.decompress()
	img.clear_mipmaps()
	img.convert(Image.FORMAT_RGBA8)
	var lut := PackedByteArray()
	lut.resize(256)
	for i in 256:
		lut[i] = clampi(int(pow(i / 255.0, TEXGAMMA) * 255.0), 0, 255)
	var data := img.get_data()
	for i in range(0, data.size(), 4):
		data[i] = lut[data[i]]
		data[i + 1] = lut[data[i + 1]]
		data[i + 2] = lut[data[i + 2]]
	img.set_data(img.get_width(), img.get_height(), false, Image.FORMAT_RGBA8, data)
	img.generate_mipmaps()
	var out := ImageTexture.create_from_image(img)
	_cache[tex] = out
	return out
