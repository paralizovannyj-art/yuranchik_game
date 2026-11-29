extends SceneTree
## «Печать» корпуса Nokia X2 (лицо и спина: NOKIA, буквы на клавишах, иконки, камера, шов крышки)
## -> blender/nokia_print/nokia_print.png (512x512). Код рисования — тот же, что был в scripts/ui/phone.gd
## (удалён при очистке 2026-11-29, коммит e31d256). Лист 2W×H: слева лицо, справа спина (как на виде сзади).
##
## Запуск (отдельный мини-проект, чтобы не трогать игру):
##   Godot.exe --path blender/nokia_print --resolution 320x240 --script res://bake_print.gd
## Потом пересобрать телефон: blender/build_phone_viewmodel.py.

const SIZE := 512


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var layout: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://nokia_layout.json"))
	var pr := PhonePrint.new()
	pr.layout = layout
	var vp := SubViewport.new()
	vp.size = Vector2i(pr.layout_size() * PhonePrint.PX_MM)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	vp.add_child(pr)
	for i in 5:
		await process_frame
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	img.resize(SIZE, SIZE, Image.INTERPOLATE_LANCZOS)
	img.save_png(ProjectSettings.globalize_path("res://nokia_print.png"))
	print("BAKED ", vp.size, " -> ", SIZE)
	quit()

## «Печать» корпуса: лист 2W×H, слева лицо (фон панели, динамик, NOKIA, буквы на клавишах, иконки),
## справа спина (шов крышки, камера, VGA, решётка динамика, NOKIA). Рисуется один раз в SubViewport;
## UV модели — плоская проекция (1 мм = PX_MM пикселей), координаты в phone_layout.json — мм от левого верхнего угла.
class PhonePrint extends Control:
	const PX_MM := 10.0
	const PANEL := Color("08090a")
	const BACK := Color("141517")
	const KEY := Color("101113")
	const WHITE := Color("eceef0")
	const GRAY := Color("8a8d92")
	const SILVER := Color("9a9ea4")
	var layout: Dictionary
	var _bold: FontVariation

	func layout_size() -> Vector2:
		return Vector2(layout["size"][0] * 2.0, layout["size"][1])

	func _ready() -> void:
		size = layout_size() * PX_MM
		_bold = FontVariation.new()
		_bold.base_font = ThemeDB.fallback_font
		_bold.variation_embolden = 1.1
		_bold.spacing_glyph = 2

	func _r(a: Array, ox := 0.0) -> Rect2:
		return Rect2(Vector2(a[0] + ox, a[1]) * PX_MM, Vector2(a[2] - a[0], a[3] - a[1]) * PX_MM)

	func _sb(col: Color, radius: float, border := Color.TRANSPARENT, bw := 0) -> StyleBoxFlat:
		var s := StyleBoxFlat.new()
		s.bg_color = col
		s.set_corner_radius_all(int(radius))
		s.border_color = border
		s.set_border_width_all(bw)
		s.anti_aliasing = true
		return s

	## Текст по центру прямоугольника (по вертикали — по высоте прописных).
	func _center(f: Font, r: Rect2, text: String, fs: int, col: Color) -> void:
		var base := r.position.y + r.size.y / 2.0 + f.get_ascent(fs) * 0.36
		draw_string(f, Vector2(r.position.x, base), text, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, fs, col)

	func _draw() -> void:
		var f := ThemeDB.fallback_font
		var w: float = layout["size"][0]
		draw_rect(Rect2(Vector2.ZERO, Vector2(w * PX_MM, size.y)), PANEL)
		draw_rect(Rect2(Vector2(w * PX_MM, 0), Vector2(w * PX_MM, size.y)), BACK)
		for it: Dictionary in layout["front"]:
			_front(f, it)
		for it: Dictionary in layout["back"]:
			_back(f, it, _r(it.rect, w))

	# ------------------------------------------------------------------ лицо
	func _front(f: Font, it: Dictionary) -> void:
		var r := _r(it.rect)
		var c := r.get_center()
		match it.kind as String:
			"screen":
				draw_style_box(_sb(Color("121417"), 6), r.grow(5))
				draw_rect(r, Color.BLACK)
			"earpiece":
				draw_style_box(_sb(Color("a5121b"), r.size.y / 2.0), r)
				draw_line(r.position + Vector2(6, 3), r.end - Vector2(6, r.size.y - 3), Color("d23a40"), 1.0)
			"brand":
				_center(_bold, r, "NOKIA", 30, SILVER)
			"model":
				_center(f, r, "X2", 15, GRAY)
			"mic":
				draw_circle(c, 4.0, Color("020202"))
			"lsk", "rsk":
				draw_style_box(_sb(KEY, 14), r)
				_gloss(r)
				var top := Vector2(c.x, r.position.y + r.size.y * 0.27)
				draw_line(top - Vector2(15, 0), top + Vector2(15, 0), WHITE, 3.0)
				var bot := Vector2(c.x, r.position.y + r.size.y * 0.76)
				if it.kind == "lsk":
					_handset(bot, Color("3fbf55"))
				else:
					_handset(bot, Color("e3383a"))
					draw_arc(bot + Vector2(0, 5), 4.5, -PI * 0.3, PI * 1.3, 10, Color("e3383a"), 1.8)
					draw_line(bot + Vector2(0, -1), bot + Vector2(0, 5), Color("e3383a"), 1.8)
			"mid":
				draw_style_box(_sb(KEY, 10), r)
				_gloss(r)
				_music(Vector2(r.position.x + 44, c.y + 6))
				_mail(Vector2(r.end.x - 45, c.y + 6))
			"dpad":
				draw_style_box(_sb(Color("0c0d0f"), 38, Color("7d8187"), 3), r)
				draw_style_box(_sb(Color.TRANSPARENT, 34, Color("2c2f34"), 2), r.grow(-5))
			"dpad_c":
				draw_style_box(_sb(Color("050607"), 22, Color("1d2024"), 2), r)
				draw_rect(Rect2(r.position + Vector2(10, 6), Vector2(r.size.x - 20, 6)), Color(1, 1, 1, 0.06))
			_:
				_key(f, it, r, c)

	func _gloss(r: Rect2) -> void:
		draw_rect(Rect2(r.position + Vector2(6, 3), Vector2(r.size.x - 12, r.size.y * 0.3)), Color(1, 1, 1, 0.018))

	func _key(f: Font, it: Dictionary, r: Rect2, c: Vector2) -> void:
		draw_style_box(_sb(KEY, 8, Color("1e2024"), 1), r)
		_gloss(r)
		var p := r.position
		var bottom := r.end.y - 14
		match it.kind as String:
			"key":
				var lat: String = it.lat
				var sym: String = it.sym
				if lat != "":
					draw_string(f, p + Vector2(7, 26), lat, HORIZONTAL_ALIGNMENT_LEFT, -1, 23, WHITE)
					var sc := GRAY if sym in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "#"] else WHITE
					draw_string(f, p + Vector2(27, 25), sym, HORIZONTAL_ALIGNMENT_LEFT, -1, 19, sc)
				else:
					draw_string(f, p + Vector2(14, 26), sym, HORIZONTAL_ALIGNMENT_LEFT, -1, 21, WHITE)
				draw_string(f, p + Vector2(7, 57), it.cyr, HORIZONTAL_ALIGNMENT_LEFT, -1, 23, WHITE)
			"back":
				var b := c + Vector2(2, -2)
				draw_polyline(PackedVector2Array([b + Vector2(-14, 0), b + Vector2(-7, -7), b + Vector2(12, -7),
					b + Vector2(12, 7), b + Vector2(-7, 7), b + Vector2(-14, 0)]), WHITE, 2.0)
				draw_line(b + Vector2(-2, -3), b + Vector2(5, 3), WHITE, 2.0)
				draw_line(b + Vector2(-2, 3), b + Vector2(5, -3), WHITE, 2.0)
			"enter":
				var e := c + Vector2(2, -2)
				draw_polyline(PackedVector2Array([e + Vector2(12, -9), e + Vector2(12, 5), e + Vector2(-11, 5)]), WHITE, 3.0)
				draw_colored_polygon(PackedVector2Array([e + Vector2(-15, 5), e + Vector2(-7, -1), e + Vector2(-7, 11)]), WHITE)
			"fn":
				var a := p + Vector2(16, 20)
				draw_line(a + Vector2(-6, 6), a + Vector2(6, -6), WHITE, 2.5)
				draw_colored_polygon(PackedVector2Array([a + Vector2(8, -8), a + Vector2(-2, -8), a + Vector2(8, 2)]), WHITE)
			"shift":
				var s := Vector2(c.x, bottom - 6)
				draw_polyline(PackedVector2Array([s + Vector2(0, -12), s + Vector2(11, 0), s + Vector2(5, 0), s + Vector2(5, 9),
					s + Vector2(-5, 9), s + Vector2(-5, 0), s + Vector2(-11, 0), s + Vector2(0, -12)]), WHITE, 2.0)
			"sym":
				draw_string(f, Vector2(p.x, bottom), "Sym", HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 17, WHITE)
			"space":
				var sp := Vector2(c.x, bottom - 4)
				draw_polyline(PackedVector2Array([sp + Vector2(-17, -6), sp + Vector2(-17, 2), sp + Vector2(17, 2), sp + Vector2(17, -6)]), WHITE, 3.0)
			"comma", "period":
				draw_string(f, p + Vector2(28, 30), "?" if it.kind == "comma" else ":", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, WHITE)
				draw_string(f, Vector2(p.x, bottom + 2), "," if it.kind == "comma" else ".", HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 26, WHITE)
			"ctrl":
				draw_string(f, p + Vector2(12, 30), "з", HORIZONTAL_ALIGNMENT_LEFT, -1, 19, WHITE)
				var q := p + Vector2(31, 24)
				draw_line(q + Vector2(-5, 5), q + Vector2(5, -6), WHITE, 2.5)
				draw_string(f, Vector2(p.x, bottom), "Ctrl", HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 17, WHITE)

	## Трубка: дуга с утолщениями на концах.
	func _handset(c: Vector2, col: Color) -> void:
		var o := c + Vector2(0, 12)
		draw_arc(o, 13.0, PI * 1.15, PI * 1.85, 12, col, 4.0)
		for a: float in [PI * 1.15, PI * 1.85]:
			draw_circle(o + Vector2.from_angle(a) * 13.0, 3.2, col)

	func _music(c: Vector2) -> void:
		var col := Color("b9bcc1")
		draw_circle(c + Vector2(-8, 6), 4.0, col)
		draw_circle(c + Vector2(4, 4), 4.0, col)
		draw_line(c + Vector2(-4.5, 6), c + Vector2(-4.5, -10), col, 2.0)
		draw_line(c + Vector2(7.5, 4), c + Vector2(7.5, -12), col, 2.0)
		draw_line(c + Vector2(-4.5, -10), c + Vector2(7.5, -12), col, 3.0)
		draw_arc(c + Vector2(10, -1), 6.0, -PI * 0.5, PI * 0.5, 8, col, 1.5)

	func _mail(c: Vector2) -> void:
		var col := Color("b9bcc1")
		var e := Rect2(c - Vector2(11, 7), Vector2(22, 14))
		draw_rect(e, col, false, 2.0)
		draw_polyline(PackedVector2Array([e.position, c + Vector2(0, 1), e.position + Vector2(22, 0)]), col, 2.0)

	# ------------------------------------------------------------------ спина
	func _back(f: Font, it: Dictionary, r: Rect2) -> void:
		var c := r.get_center()
		match it.kind as String:
			"cover":
				draw_style_box(_sb(Color.TRANSPARENT, 26, Color("040405"), 2), r)
				draw_style_box(_sb(Color.TRANSPARENT, 26, Color("26282c"), 1), r.grow(1.5))
			"camera":
				draw_style_box(_sb(Color("040506"), 20), r)
				draw_circle(c, 24.0, Color("1e2228"))
				draw_circle(c, 19.0, Color("0a1626"))
				draw_circle(c, 11.0, Color("10243f"))
				draw_circle(c + Vector2(-6, -6), 4.0, Color(1, 1, 1, 0.35))
			"vga":
				_center(f, r, "VGA", 24, GRAY)
			"grille":
				for g: float in [0.0, 0.62]:
					for row in 3:
						for col in 9:
							var d := r.position + Vector2(8 + col * 13.0, 10 + g * r.size.y + row * 12.0)
							draw_circle(d, 3.6, Color("030304"))
							draw_circle(d + Vector2(0, 1.5), 2.0, Color("2a2c30", 0.4))
			"brand":
				_center(_bold, r, "NOKIA", 38, Color("8e9196"))
