## Страница своего «интернета 2011» на компе Юрчика. Настоящего браузера нет: каждая страница рисует себя
## сама (draw_*), ссылки — прямоугольники, по которым кликают, поля ввода — обычные LineEdit.
## Сайты (Google, YouTube, Паскот) наследуют этот класс и переопределяют build() и paint().
## Все размеры — в логических пикселях экрана компа (как у остальной Windows 7).
class_name WebPage
extends Control

const ARIAL: FontFile = preload("res://props/pc/fonts/arial.ttf")
const ARIAL_B: FontFile = preload("res://props/pc/fonts/arialbd.ttf")
const TAHOMA: FontFile = preload("res://props/pc/fonts/tahoma.ttf")
const TAHOMA_B: FontFile = preload("res://props/pc/fonts/tahomabd.ttf")
const BLUE := Color("1122cc")
const INK := Color("222222")
const GRAY := Color("666666")

var web: W7Web
var url := ""
var title := ""
var content_h := 0.0                ## высота содержимого — страница выставляет её в paint()
var _links: Array = []              ## [[Rect2, цель], ...] — собираются заново при каждом рисовании
var _mouse := Vector2(-9999, -9999)
var _hot := -1
var _pics := {}                     ## ключ картинки → [Picture, ...] (см. picture())
var _pic_use := {}                  ## сколько раз ключ уже встретился в этом рисовании


## Картинка страницы в своём узле: рисуется заново, только когда меняется её размер.
class Picture extends Control:
	var painter: Callable
	var inner := Rect2()             ## место картинки в узле: узел стоит на целом пикселе, дробь — здесь

	func _draw() -> void:
		painter.call(self, inner)


func setup(p_web: W7Web, p_url: String) -> WebPage:
	web = p_web
	url = p_url
	return self


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_PASS        # колёсико уходит дальше, в прокрутку
	focus_mode = Control.FOCUS_CLICK                # клик мимо поля ввода снимает с него фокус
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	clip_contents = true
	build()
	resized.connect(queue_redraw)


## Создать поля ввода, проигрыватели и т.п. Здесь же задать title.
func build() -> void:
	pass


## Нарисовать страницу. content_h — сколько пикселей она занимает по высоте.
func paint() -> void:
	pass


## Клик по ссылке вида «#имя» — действие самой страницы (кнопка, вкладка и т.п.).
func action(_name: String) -> void:
	pass


# ---------- адрес ----------

## Путь адреса без хоста и параметров: «/watch», «/forum/t/3».
func path() -> String:
	var rest := url.get_slice("://", 1) if url.contains("://") else url
	var p := rest.get_slice("/", 0).length()
	var tail := rest.substr(p)
	tail = tail.get_slice("?", 0).get_slice("#", 0)
	return tail if tail != "" else "/"


## Параметр из адреса: ?q=... → param("q").
func param(key: String, def := "") -> String:
	if not url.contains("?"):
		return def
	for pair: String in url.get_slice("?", 1).get_slice("#", 0).split("&"):
		if pair.get_slice("=", 0) == key:
			return pair.get_slice("=", 1).replace("+", " ").uri_decode()
	return def


func origin() -> String:
	var scheme := url.get_slice("://", 0) if url.contains("://") else "http"
	var rest := url.get_slice("://", 1) if url.contains("://") else url
	return scheme + "://" + rest.get_slice("/", 0)


# ---------- рисование ----------

func _draw() -> void:
	_links.clear()
	_pic_use.clear()
	draw_rect(Rect2(Vector2.ZERO, size), Color.WHITE)
	if size.x < 200.0:
		_hide_unused_pictures()
		return                                     # ещё не разложена по окну
	paint()
	_hide_unused_pictures()
	var h := ceilf(maxf(content_h, view_h()))
	if absf(custom_minimum_size.y - h) > 0.5:
		custom_minimum_size.y = h
	_update_hot()


## Неподвижная картинка (аватарка, фото, миниатюра ролика) — в свой узел. Наведение на ссылку
## перерисовывает страницу целиком, а картинки на ВК и YouTube — 60–80 % этой работы: узел картинки
## рисуется заново, только если сменился key или размер. key — всё, от чего зависит вид картинки.
## painter(ci: CanvasItem, r: Rect2) рисует её в ci, r — её место в координатах узла картинки.
## Картинка лежит поверх всего, что рисует сама страница: что должно быть поверх неё — рисует painter.
func picture(key: String, r: Rect2, painter: Callable) -> void:
	var n: int = _pic_use.get(key, 0)
	_pic_use[key] = n + 1
	var list: Array = _pics.get(key, [])
	var pic: Picture
	if n < list.size():
		pic = list[n]
	else:
		pic = Picture.new()
		pic.mouse_filter = Control.MOUSE_FILTER_IGNORE   # клики и наведение — странице
		add_child(pic)
		move_child(pic, 0)                               # под полями ввода и проигрывателем
		list.append(pic)
		_pics[key] = list
	pic.painter = painter
	# узел — на целом пикселе, а дробная часть остаётся в рисовании: пиксели ложатся как раньше
	var at := r.position.floor()
	var inner := Rect2(r.position - at, r.size)
	if pic.position != at:
		pic.position = at
	var sz := (inner.end).ceil()
	if pic.size != sz:
		pic.size = sz
	if pic.inner != inner:
		pic.inner = inner
		pic.queue_redraw()
	if not pic.visible:
		pic.visible = true


func _hide_unused_pictures() -> void:
	for key: String in _pics:
		var used: int = _pic_use.get(key, 0)
		var list: Array = _pics[key]
		for i in list.size():
			if i >= used and (list[i] as Picture).visible:
				(list[i] as Picture).visible = false


## Видимая высота окна браузера (страница не бывает короче — подвал прижимается к низу).
func view_h() -> float:
	return web.view_h() if web else size.y


func font_w(s: String, sz: int, font: Font = ARIAL) -> float:
	return font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x


## Текст; pos — левый край и базовая линия. Возвращает ширину.
func text(pos: Vector2, s: String, sz := 13, col := INK, font: Font = ARIAL, width := -1.0,
		align := HORIZONTAL_ALIGNMENT_LEFT) -> float:
	draw_string(font, pos, s, align, width, sz, col)
	return font_w(s, sz, font)


## Ссылка: текст, по которому кликают. При наведении подчёркивается. Возвращает ширину.
func link(pos: Vector2, s: String, target: String, sz := 13, col := BLUE, font: Font = ARIAL, underline := false) -> float:
	var w := font_w(s, sz, font)
	var hot := area(Rect2(pos.x, pos.y - sz * 0.9, w, sz * 1.2), target)
	draw_string(font, pos, s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)
	if underline or hot:
		draw_line(Vector2(pos.x, pos.y + 2), Vector2(pos.x + w, pos.y + 2), col, 1.0)
	return w


## Кликабельная область. true — мышь сейчас над ней (можно нарисовать подсветку).
func area(r: Rect2, target: String) -> bool:
	r = r.abs()
	_links.append([r, target])
	return target != "" and r.has_point(_mouse)


## Текст с переносом по словам. bold — слова (в нижнем регистре), которые выделить жирным,
## как в выдаче Google. Возвращает высоту занятого места.
func wrap_text(pos: Vector2, s: String, width: float, sz := 13, col := INK, font: Font = ARIAL,
		line_h := 0.0, bold := PackedStringArray(), bold_font: Font = null, max_lines := 0) -> float:
	if line_h <= 0.0:
		line_h = roundf(sz * 1.3)
	var bf: Font = bold_font if bold_font else (TAHOMA_B if font == TAHOMA else ARIAL_B)
	var space := font_w(" ", sz, font)
	var x := 0.0
	var line := 0
	for para: String in s.split("\n"):
		if para == "":
			line += 1
			x = 0.0
			continue
		for word: String in para.split(" ", false):
			var f: Font = font
			var lw := word.to_lower()
			for b: String in bold:
				if b != "" and lw.contains(b):
					f = bf
					break
			var w := font_w(word, sz, f)
			if x > 0.0 and x + w > width:
				line += 1
				x = 0.0
			if max_lines > 0 and line >= max_lines:
				return max_lines * line_h
			draw_string(f, pos + Vector2(x, line * line_h), word, HORIZONTAL_ALIGNMENT_LEFT, -1, sz, col)
			x += w + space
		line += 1
		x = 0.0
	return line * line_h


## Высота текста с переносом, не рисуя его.
func wrap_h(s: String, width: float, sz := 13, font: Font = ARIAL, line_h := 0.0) -> float:
	if line_h <= 0.0:
		line_h = roundf(sz * 1.3)
	var space := font_w(" ", sz, font)
	var lines := 0
	for para: String in s.split("\n"):
		var x := 0.0
		lines += 1
		for word: String in para.split(" ", false):
			var w := font_w(word, sz, font)
			if x > 0.0 and x + w > width:
				lines += 1
				x = 0.0
			x += w + space
	return lines * line_h


func frame(r: Rect2, col: Color, width := 1.0) -> void:
	draw_rect(r.grow(-width * 0.5), col, false, width)


## Вертикальный градиент (кнопки, шапки, полосы).
func grad(r: Rect2, top: Color, bottom: Color) -> void:
	draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]),
			PackedColorArray([top, top, bottom, bottom]))


## Серая кнопка 2011 года (Google, YouTube). Возвращает ширину.
func button(pos: Vector2, s: String, target: String, sz := 11, h := 27.0, pad := 10.0, bold := true) -> float:
	var f: Font = ARIAL_B if bold else ARIAL
	var w := font_w(s, sz, f) + pad * 2
	var r := Rect2(pos, Vector2(w, h))
	var hot := area(r, target)
	grad(r, Color("f8f8f8"), Color("ececec") if not hot else Color("e2e2e2"))
	frame(r, Color("c6c6c6") if hot else Color("d8d8d8"))
	draw_string(f, Vector2(pos.x + pad, pos.y + h * 0.5 + sz * 0.36), s, HORIZONTAL_ALIGNMENT_LEFT, -1, sz,
			Color("222222") if hot else Color("444444"))
	return w


## Поле ввода в стиле страниц 2011 года (белое, тонкая серая рамка, при фокусе — синяя).
func make_input(sz := 16, font: Font = ARIAL) -> LineEdit:
	var e := LineEdit.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color.WHITE
	sb.border_color = Color("d9d9d9")
	sb.set_border_width_all(1)
	sb.content_margin_left = 6
	sb.content_margin_right = 6
	var sf := sb.duplicate() as StyleBoxFlat
	sf.border_color = Color("4d90fe")
	e.add_theme_stylebox_override("normal", sb)
	e.add_theme_stylebox_override("focus", sf)
	e.add_theme_font_override("font", font)
	e.add_theme_font_size_override("font_size", sz)
	e.add_theme_color_override("font_color", Color.BLACK)
	e.context_menu_enabled = false
	add_child(e)
	return e


# ---------- мышь ----------

func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_mouse = (event as InputEventMouseMotion).position
		_update_hot()
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index != MOUSE_BUTTON_LEFT:
			return                                   # колёсико — в прокрутку
		_mouse = mb.position
		_update_hot()
		if mb.pressed:
			grab_focus()
		elif _hot >= 0:
			var target: String = _links[_hot][1]
			go(target)
		accept_event()


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_mouse = Vector2(-9999, -9999)
		_update_hot()


func _update_hot() -> void:
	var h := -1
	for i in range(_links.size() - 1, -1, -1):
		if _links[i][1] != "" and (_links[i][0] as Rect2).has_point(_mouse):
			h = i
			break
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if h >= 0 else Control.CURSOR_ARROW
	if h != _hot:
		_hot = h
		queue_redraw()


## Перейти по ссылке: «#действие», «/путь» на этом же сайте или полный адрес.
func go(target: String) -> void:
	if target == "" or target == "#":
		return
	if target.begins_with("#"):
		action(target.substr(1))
	elif target.begins_with("/"):
		web.open(origin() + target)
	else:
		web.open(target)


## Число с пробелами по тысячам: 1234567 → «1 234 567».
static func num(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = " " + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out
