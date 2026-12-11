## Google образца декабря 2011 (google.com.ua): чёрная полоса сверху, логотип 2011, серые кнопки,
## выдача с синими подчёркнутыми заголовками, зелёным адресом и «Goooooooooogle» внизу.
## Картинки логотипов — настоящие из 2011 (web.archive.org): props/pc/google2011/.
class_name SiteGoogle
extends WebPage

const LOGO: Texture2D = preload("res://props/pc/google2011/ps_logo2.png")
const NAV: Texture2D = preload("res://props/pc/google2011/nav_logo99.png")
const BAR := [["+Вы", "#"], ["Поиск", "/"], ["Картинки", "http://images.google.com.ua/"], ["Карты", "http://maps.google.com.ua/"],
		["YouTube", "http://www.youtube.com/"], ["Новости", "http://news.google.com.ua/"], ["Gmail", "http://mail.google.com/"],
		["Документы", "http://docs.google.com/"], ["Календарь", "http://www.google.com/calendar"], ["Ещё ▾", "#"]]

var q := ""
var box: LineEdit
var results: Array = []
var page_n := 0


func build() -> void:
	q = param("q")
	box = make_input(16)
	box.text = q
	box.text_submitted.connect(_search)
	if path() == "/search" and q != "":
		page_n = floori(int(param("start", "0")) / 10.0)
		results = WebSites.search(q, page_n)
		title = q + " - Поиск в Google"
		box.size = Vector2(540, 27)
	else:
		title = "Google"
		box.size = Vector2(541, 27)
		box.call_deferred("grab_focus")


func _search(t: String) -> void:
	t = t.strip_edges()
	if t != "":
		web.open(W7Web.SEARCH + t.uri_encode())


func action(n: String) -> void:
	match n:
		"search":
			_search(box.text)
		"lucky":
			var r := WebSites.search(box.text)
			if box.text.strip_edges() != "" and not r.is_empty():
				web.open(r[0]["u"])
			else:
				_search(box.text)


func paint() -> void:
	_bar()
	if path() == "/search" and q != "":
		_serp()
	else:
		_home()


func _bar() -> void:
	draw_rect(Rect2(0, 0, size.x, 30), Color("2d2d2d"))
	var x := 0.0
	var serp := path() == "/search"
	for b: Array in BAR:
		var w := font_w(b[0], 13, ARIAL_B) + 16
		var on: bool = b[0] == "Поиск"
		var r := Rect2(x, 0, w, 30)
		var hot := area(r, b[1] if not (on and not serp) else "")
		if hot:
			draw_rect(r, Color("4c4c4c"))
		if on:
			draw_rect(Rect2(x, 0, w, 3), Color("dd4b39"))
		text(Vector2(x + 8, 19), b[0], 13, Color.WHITE if on else Color("cccccc"), ARIAL_B)
		x += w
	var lw := font_w("Войти", 13, ARIAL_B) + 16
	var lr := Rect2(size.x - lw - 6, 0, lw, 30)
	if area(lr, "http://accounts.google.com/"):
		draw_rect(lr, Color("4c4c4c"))
	text(Vector2(lr.position.x + 8, 19), "Войти", 13, Color("cccccc"), ARIAL_B)


func _home() -> void:
	var cx := size.x * 0.5
	var y := 30.0 + maxf(40.0, minf(110.0, (view_h() - 330.0) * 0.4))
	draw_texture_rect(LOGO, Rect2(cx - 137.5, y, 275, 95), false)
	y += 95 + 22
	box.position = Vector2(roundf(cx - 270.5), y)
	y += 27 + 18
	var w1 := font_w("Поиск в Google", 11, ARIAL_B) + 16
	var w2 := font_w("Мне повезёт!", 11, ARIAL_B) + 16
	var bx := cx - (w1 + w2 + 8) * 0.5
	button(Vector2(bx, y), "Поиск в Google", "#search", 11, 29, 8)
	button(Vector2(bx + w1 + 8, y), "Мне повезёт!", "#lucky", 11, 29, 8)
	y += 29 + 30
	var pre := "Google.com.ua предлагается на: "
	var pw := font_w(pre, 13) + font_w("українська", 13)
	var px := text(Vector2(cx - pw * 0.5, y), pre, 13)
	link(Vector2(cx - pw * 0.5 + px, y), "українська", "/webhp?hl=uk")
	y += 20
	# подвал прижат к низу окна
	var fy := maxf(y + 30, view_h() - 56)
	draw_rect(Rect2(0, fy, size.x, 56), Color("f2f2f2"))
	draw_line(Vector2(0, fy + 0.5), Vector2(size.x, fy + 0.5), Color("e5e5e5"))
	var items := ["Рекламные программы", "Решения для бизнеса", "+Google", "Всё о Google", "Google.com in English"]
	var tw := 0.0
	for s: String in items:
		tw += font_w(s, 13) + 16
	var fx := cx - tw * 0.5
	for s: String in items:
		fx += link(Vector2(fx + 8, fy + 22), s, "#" if s != "Google.com in English" else "http://www.google.com/") + 16
	var c1 := "© 2011 - "
	var cw := font_w(c1, 11) + font_w("Конфиденциальность", 11)
	text(Vector2(cx - cw * 0.5, fy + 42), c1, 11, GRAY)
	link(Vector2(cx - cw * 0.5 + font_w(c1, 11), fy + 42), "Конфиденциальность", "#", 11)
	content_h = fy + 56


func _serp() -> void:
	# шапка с маленьким логотипом и полем
	draw_rect(Rect2(0, 30, size.x, 72), Color("f1f1f1"))
	draw_line(Vector2(0, 101.5), Vector2(size.x, 101.5), Color("e5e5e5"))
	var lr := Rect2(14, 42, 116, 49)
	area(lr, "/webhp?hl=ru")
	draw_texture_rect_region(NAV, lr, Rect2(0, 41, 116, 49))
	box.position = Vector2(150, 51)
	var sb := Rect2(150 + 539, 50, 60, 29)
	var hot := area(sb, "#search")
	grad(sb, Color("4d90fe"), Color("357ae8") if hot else Color("4787ed"))
	frame(sb, Color("2f5bb7") if hot else Color("3079ed"))
	var mc := sb.get_center() + Vector2(-2, -2)
	draw_arc(mc, 4.6, 0, TAU, 16, Color.WHITE, 2.0, true)
	draw_line(mc + Vector2(3.3, 3.3), mc + Vector2(7.5, 7.5), Color.WHITE, 2.6, true)
	# число результатов — у каждого запроса своё, но всегда одно и то же
	var hs := absi(hash(q.to_lower()))
	var n := int(pow(10.0, 4.0 + (hs % 400) / 100.0) / 1000.0) * 1000
	var stats := "Результатов: примерно %s (0,%d сек.)" % [num(n), 12 + hs % 30]
	if page_n > 0:
		stats = "Страница %d. %s" % [page_n + 1, stats]
	text(Vector2(150, 124), stats, 13, GRAY)
	# левая колонка
	var ly := 150.0
	for i in 7:
		var t: String = ["Везде", "Картинки", "Карты", "Видео", "Новости", "Покупки", "Ещё"][i]
		if i == 0:
			draw_rect(Rect2(4, ly - 4, 2, 24), Color("dd4b39"))
			text(Vector2(12, ly + 13), t, 13, Color("dd4b39"), ARIAL_B)
		else:
			var tgt := "http://www.youtube.com/results?search_query=" + q.uri_encode() if t == "Видео" else "#"
			link(Vector2(14, ly + 13), t, tgt, 13, INK)
		ly += 25
	# результаты
	var words := WebSites.words_of(q)
	var y := 152.0
	var w := minf(540.0, size.x - 170.0)
	for r: Dictionary in results:
		link(Vector2(150, y + 14), _clip(r["t"], 16, w), r["u"], 16, BLUE, ARIAL, true)
		y += 20
		y += wrap_text(Vector2(150, y + 13), r["s"], w, 13, INK, ARIAL, 16, words, null, 3)
		var disp := W7Web.pretty(r["u"]).uri_decode()
		if disp.length() > 70:
			disp = disp.left(68) + "..."
		var dx := 150.0
		dx += text(Vector2(dx, y + 13), disp, 13, Color("009933"))
		dx += text(Vector2(dx, y + 13), " - ", 13, GRAY)
		dx += link(Vector2(dx, y + 13), "Сохранённая копия", "#", 13, Color("4272db"))
		dx += text(Vector2(dx, y + 13), " - ", 13, GRAY)
		link(Vector2(dx, y + 13), "Похожие", "#", 13, Color("4272db"))
		y += 16 + 22
	y += 16
	_pager(y)
	y += 70
	# подвал
	draw_rect(Rect2(0, y, size.x, 70), Color("f2f2f2"))
	draw_line(Vector2(0, y + 0.5), Vector2(size.x, y + 0.5), Color("e5e5e5"))
	var row1 := ["Расширенный поиск", "Настройки поиска", "Справка", "Сообщите нам ваше мнение"]
	var row2 := ["Главная страница Google", "Рекламные программы", "Решения для бизнеса", "Конфиденциальность", "Всё о Google"]
	var ry := y + 24
	for row: Array in [row1, row2]:
		var tw := 0.0
		for s: String in row:
			tw += font_w(s, 13) + 16
		var fx := (size.x - tw) * 0.5
		for s: String in row:
			fx += link(Vector2(fx + 8, ry), s, "/" if s == "Главная страница Google" else "#") + 16
		ry += 26
	content_h = y + 70


## «G ooooooooo gle» с номерами страниц (картинка-спрайт nav_logo99 из 2011).
func _pager(y: float) -> void:
	var cur := page_n + 1
	var first := maxi(1, cur - 5)
	var parts: Array = []     # [ширина, область спрайта, подпись, адрес, красная]
	if cur > 1:
		parts.append([53.0, Rect2(0, 0, 53, 26), "Назад", _pg(cur - 1), false])
	else:
		parts.append([28.0, Rect2(24, 0, 28, 26), "", "", false])
	for n in range(first, first + 10):
		parts.append([20.0, Rect2(53, 0, 20, 26) if n == cur else Rect2(74, 0, 20, 26), str(n), "" if n == cur else _pg(n), n == cur])
	parts.append([71.0, Rect2(96, 0, 71, 26), "Следующая", _pg(cur + 1), false])
	var tw := 0.0
	for p: Array in parts:
		tw += p[0]
	var x := (size.x - tw) * 0.5
	for p: Array in parts:
		var pw: float = p[0]
		draw_texture_rect_region(NAV, Rect2(x, y, pw, 26), p[1])
		var lab: String = p[2]
		if lab != "":
			var bold := lab == "Назад" or lab == "Следующая"
			var f: Font = ARIAL_B if bold else ARIAL
			var lx := x + (pw - font_w(lab, 13, f)) * 0.5
			if lab == "Назад":
				lx = x + 18
			elif lab == "Следующая":
				lx = x + 53 - font_w(lab, 13, f) * 0.5 + 10
			if p[4]:
				text(Vector2(lx, y + 42), lab, 13, Color("a90a08"), ARIAL_B)
			else:
				area(Rect2(x, y, pw, 48), p[3])
				link(Vector2(lx, y + 42), lab, p[3], 13, BLUE, f)
		x += pw


func _pg(n: int) -> String:
	return "/search?hl=ru&q=" + q.uri_encode() + ("&start=%d" % ((n - 1) * 10) if n > 1 else "")


func _clip(s: String, sz: int, w: float) -> String:
	if font_w(s, sz) <= w:
		return s
	while s.length() > 4 and font_w(s + " ...", sz) > w:
		s = s.left(s.length() - 1)
	return s + " ..."
