## YouTube образца конца 2011: белая страница, логотип «You[Tube]» с красной плашкой, серые кнопки,
## главная с рекомендованными видео, поиск и страница просмотра со старым плеером (чёрно-серая панель,
## красная полоса прогресса), «Нравится», описанием, комментариями и похожими видео справа.
## Самих роликов нет — кадры рисуются (paint_video): снег на Котовского, коты, Minecraft, девятка и т.п.
## Список роликов — VIDEOS ниже, названия и тексты условные, автор может менять.
class_name SiteYouTube
extends WebPage

const RED := Color("cc181e")
const LINKC := Color("1c62b9")

const VIDEOS := [
	{"id": "kT9snow2011", "title": "Зимний Паскот. Котовского ночью, снег идёт", "author": "kotovsky_odessa", "views": 1214, "dur": 192,
		"style": "snow", "date": "12.12.2011", "likes": 23, "dislikes": 1,
		"desc": "Снял вчера с балкона на Добровольского. Снега навалило, маршрутки не ходят. Зима в Одессе как в Сибири.",
		"comments": [["dimon_od", "о, мой дом видно)) третий подъезд", "1 день назад"], ["Nastya1995", "красиво. а у нас на Таирова всё растаяло", "2 дня назад"]]},
	{"id": "QH2-TGUlwu4", "title": "Nyan Cat [оригинал]", "author": "saraj00n", "views": 63482117, "dur": 217,
		"style": "nyan", "date": "05.04.2011", "likes": 412337, "dislikes": 14212,
		"desc": "Nyan nyan nyan nyan nyan nyan nyan nyan nyan...",
		"comments": [["xXx_KILLER_xXx", "кто смотрит в декабре 2011 ставьте лайк", "3 часа назад"], ["pomidorka", "смотрю уже 10 часов. помогите", "1 день назад"]]},
	{"id": "c4tsPr1k0l", "title": "Приколы с котами 2011 — лучшая подборка", "author": "PrikolTV", "views": 2385110, "dur": 405,
		"style": "cats", "date": "30.11.2011", "likes": 8121, "dislikes": 402,
		"desc": "Самые смешные коты 2011 года! Подписывайтесь на канал, каждую неделю новые приколы!",
		"comments": [["Ксюшааа", "на 2:15 я умерла хахаха", "5 дней назад"], ["Vovan777", "мой кот так же делает", "1 неделю назад"]]},
	{"id": "mCr4ftD0m1", "title": "Minecraft: строим дом. Часть 1", "author": "Teepo4ka", "views": 48231, "dur": 731,
		"style": "game", "date": "08.12.2011", "likes": 712, "dislikes": 31,
		"desc": "Всем привет! Сегодня начинаем строить дом в Minecraft 1.0. Если понравилось — ставьте лайк, подписывайтесь!",
		"comments": [["Сашок", "а какой это мод?", "2 дня назад"], ["crafter2000", "сделай вторую часть!!!", "4 дня назад"]]},
	{"id": "vaz2109dr1", "title": "ВАЗ 2109 в снегу — дрифт на Котовского", "author": "devyatka_od", "views": 3870, "dur": 148,
		"style": "car", "date": "13.12.2011", "likes": 41, "dislikes": 6,
		"desc": "Девятка зимой. Ручник рулит. Снимал Серый, не обращайте внимание на мат.",
		"comments": [["Lexa_Odessa", "где это? возле 17 школы?", "1 день назад"], ["tazovod", "тазы рулят!", "1 день назад"]]},
	{"id": "musRR2011a", "title": "Лучшие песни 2011 — русские хиты (сборник)", "author": "MuzHit2012", "views": 905520, "dur": 3602,
		"style": "music", "date": "01.12.2011", "likes": 2210, "dislikes": 140,
		"desc": "Сборник лучших русских песен 2011 года. 1. ... 2. ... 3. ... Слушайте и наслаждайтесь! Права принадлежат исполнителям.",
		"comments": [["Marina_K", "как называется песня на 12:40?", "6 дней назад"], ["Дед_Мороз", "с наступающим всех!", "2 дня назад"]]},
	{"id": "vlog12zima", "title": "Влог #12 — сессия, зима, всё плохо", "author": "Lenka_vlog", "views": 612, "dur": 389,
		"style": "vlog", "date": "11.12.2011", "likes": 30, "dislikes": 4,
		"desc": "Привет всем! Рассказываю как сдаю сессию и почему ненавижу зиму. Пишите в комментах, что снимать дальше.",
		"comments": [["Olya_Odessa", "Ленка держись!!", "2 дня назад"]]},
	{"id": "tr0l0l0l0l", "title": "Эдуард Хиль — Я очень рад, ведь я наконец возвращаюсь домой (Trololo)", "author": "RetroTV", "views": 14880221, "dur": 162,
		"style": "trololo", "date": "21.02.2010", "likes": 51230, "dislikes": 1230,
		"desc": "Эдуард Хиль. Песня без слов. Запись 1976 года.",
		"comments": [["mr_trololo", "ОЛОЛО ОЛОЛО", "1 неделю назад"], ["Иван_Иваныч", "Легенда. Таких больше нет.", "3 недели назад"]]},
	{"id": "NY2011Derib", "title": "Одесса. Новый год 2011 на Дерибасовской", "author": "odessa_life", "views": 20145, "dur": 274,
		"style": "city", "date": "02.01.2011", "likes": 180, "dislikes": 3,
		"desc": "Встречали Новый 2011 год в центре Одессы. Ёлка, салют, народ гуляет.",
		"comments": [["Жора", "а в этом году ёлку уже поставили?", "1 неделю назад"]]},
	{"id": "x1412most0", "title": "14.12.2011 мост ночью (не смотреть)", "author": "user8814012", "views": 37, "dur": 107,
		"style": "night", "date": "14.12.2011", "likes": 0, "dislikes": 2,
		"desc": "снял с балкона. кто это стоит у восточного моста? второй раз уже вижу. стоит и не двигается. в костюме.",
		"comments": [["kotovsky_odessa", "фейк", "2 часа назад"], ["user8814012", "не фейк. он и сейчас там стоит", "1 час назад"], ["dimon_od", "это где? я там хожу каждый день", "35 минут назад"]]},
]

var q := ""
var box: LineEdit
var vid: Dictionary = {}
var player: Control
var playing := false
var t := 0.0


func build() -> void:
	box = make_input(14)
	box.size = Vector2(300, 26)
	box.text_submitted.connect(_search)
	match path():
		"/watch":
			vid = find(param("v"))
			if vid.is_empty():
				title = "YouTube"
			else:
				title = vid["title"] + " - YouTube"
				player = Control.new()
				player.name = "Player"
				player.mouse_filter = Control.MOUSE_FILTER_PASS
				player.draw.connect(_draw_player)
				add_child(player)
				playing = true
		"/results":
			q = param("search_query")
			box.text = q
			title = q + " - YouTube"
		_:
			title = "YouTube - Broadcast Yourself."


static func find(id: String) -> Dictionary:
	for v: Dictionary in VIDEOS:
		if v["id"] == id:
			return v
	return {}


static func search_index() -> Array:
	var out: Array = []
	for v: Dictionary in VIDEOS:
		out.append({"t": v["title"] + " - YouTube", "u": "http://www.youtube.com/watch?v=" + v["id"],
				"s": "%s. Добавлено пользователем %s. %s просмотров. %s" % [v["date"], v["author"], num(v["views"]), v["desc"]],
				"k": "youtube ютуб видео " + v["author"]})
	return out


func _search(s: String) -> void:
	s = s.strip_edges()
	if s != "":
		web.open("http://www.youtube.com/results?search_query=" + s.uri_encode())


func action(n: String) -> void:
	match n:
		"search":
			_search(box.text)
		"play":
			if t >= vid.get("dur", 0):
				t = 0.0
			playing = not playing
			player.queue_redraw()
		"like":
			pass


func _process(delta: float) -> void:
	if playing and player:
		t += delta
		if t >= vid["dur"]:
			t = vid["dur"]
			playing = false
		player.queue_redraw()


func paint() -> void:
	_masthead()
	match path():
		"/watch":
			if vid.is_empty():
				text(Vector2(40, 120), "Это видео недоступно.", 16, INK, ARIAL_B)
				content_h = 200
			else:
				_watch()
		"/results":
			_results()
		_:
			_home()


func _masthead() -> void:
	var lr := Rect2(16, 14, 96, 32)
	area(lr, "/")
	_logo(Vector2(16, 14))
	box.position = Vector2(130, 17)
	button(Vector2(130 + 300, 17), "Поиск", "#search", 12, 26, 12, true)
	var x := size.x - 16
	for s: String in ["Войти", "Создать аккаунт", "Загрузить ▾"]:
		x -= font_w(s, 12, ARIAL_B)
		link(Vector2(x, 34), s, "http://accounts.google.com/" if s != "Загрузить ▾" else "#", 12, LINKC, ARIAL_B)
		x -= 18
	draw_line(Vector2(0, 60.5), Vector2(size.x, 60.5), Color("e2e2e2"))


## Логотип YouTube 2011: «You» чёрным, «Tube» белым на красной скруглённой плашке.
func _logo(p: Vector2) -> void:
	var w1 := font_w("You", 22, ARIAL_B)
	text(p + Vector2(0, 23), "You", 22, Color("231f20"), ARIAL_B)
	var w2 := font_w("Tube", 22, ARIAL_B)
	var r := Rect2(p + Vector2(w1 + 3, 0), Vector2(w2 + 10, 30))
	W7.fill(get_canvas_item(), r, 6, [[0.0, "e8463c"], [0.55, "d2261d"], [1.0, "b51d16"]])
	text(r.position + Vector2(5, 23), "Tube", 22, Color.WHITE, ARIAL_B)


func _home() -> void:
	# левая колонка
	var y := 84.0
	text(Vector2(16, y), "Из YouTube", 11, Color("999999"), ARIAL_B)
	y += 10
	var cols := ["cc181e", "e88d1c", "2d8ed9", "4f9e2a", "8a4fb5", "666666"]
	var i := 0
	for s: String in ["Популярное", "Музыка", "Спорт", "Игры", "Фильмы", "Новости"]:
		var r := Rect2(10, y, 150, 26)
		if area(r, "/results?search_query=" + s.uri_encode()):
			draw_rect(r, Color("eeeeee"))
		draw_rect(Rect2(16, y + 6, 14, 14), Color(cols[i]))
		text(Vector2(38, y + 17), s, 13, Color("333333"))
		y += 26
		i += 1
	draw_line(Vector2(176.5, 70), Vector2(176.5, maxf(view_h(), 600)), Color("e8e8e8"))
	# рекомендованные
	var x0 := 196.0
	text(Vector2(x0, 92), "Рекомендованные видео", 17, Color("333333"))
	var cw := 168.0
	var ncol := maxi(1, int((size.x - x0 - 10) / (cw + 14)))
	var cy := 112.0
	var k := 0
	for v: Dictionary in _shuffled():
		var cx := x0 + (k % ncol) * (cw + 14)
		if k > 0 and k % ncol == 0:
			cy += 176
		_card(Rect2(cx, cy, cw, 94), v)
		k += 1
	content_h = cy + 190


## Порядок роликов на главной: «странное» видео не первым, но где-то в середине.
func _shuffled() -> Array:
	var a: Array = VIDEOS.duplicate()
	var night: Dictionary = a.pop_back()
	a.insert(5, night)
	return a


func _card(r: Rect2, v: Dictionary) -> void:
	var u: String = "/watch?v=" + v["id"]
	var hot := area(r, u)
	thumb_pic(self, r, v, hot)
	var ty := r.end.y + 16
	area(Rect2(r.position.x, r.end.y, r.size.x, 34), u)
	ty += wrap_text(Vector2(r.position.x, ty), v["title"], r.size.x, 12, LINKC, ARIAL_B, 15, PackedStringArray(), null, 2)
	text(Vector2(r.position.x, ty + 2), "от " + v["author"], 11, Color("666666"))
	text(Vector2(r.position.x, ty + 16), views(v["views"]), 11, Color("999999"))


## Миниатюра ролика картинкой страницы (WebPage.picture): при наведении на ссылки не перерисовывается.
## hot — рамка наведения поверх; play — круглая кнопка «▶» посередине (вложение в записи ВК).
static func thumb_pic(page: WebPage, r: Rect2, v: Dictionary, hot := false, play := false) -> void:
	page.picture("thumb:%s:%s:%s" % [v["id"], hot, play], r, func(ci: CanvasItem, pr: Rect2) -> void:
		thumb(ci, pr, v)
		if hot:
			ci.draw_rect(pr.grow(-0.5), Color("999999"), false, 1.0)
		if play:
			var c := pr.get_center()
			ci.draw_circle(c, 18, Color(0, 0, 0, 0.55))
			ci.draw_colored_polygon(PackedVector2Array([c + Vector2(-6, -9), c + Vector2(10, 0), c + Vector2(-6, 9)]), Color.WHITE))


## Миниатюра ролика с длительностью в углу.
static func thumb(ci: CanvasItem, r: Rect2, v: Dictionary) -> void:
	paint_video(ci, r, v["style"], v["dur"] * 0.37, hash(v["id"]), v["dur"])
	var d := dur(v["dur"])
	var dw := WebPage.ARIAL_B.get_string_size(d, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x + 8
	ci.draw_rect(Rect2(r.end.x - dw - 3, r.end.y - 17, dw, 14), Color(0, 0, 0, 0.75))
	ci.draw_string(WebPage.ARIAL_B, Vector2(r.end.x - dw + 1, r.end.y - 6), d, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color.WHITE)


func _results() -> void:
	var words := WebSites.words_of(q)
	var found: Array = []
	for v: Dictionary in VIDEOS:
		var hay: String = (v["title"] + " " + v["author"] + " " + v["desc"]).to_lower()
		for w: String in words:
			if hay.contains(w):
				found.append(v)
				break
	var y := 90.0
	var x := 30.0
	if found.is_empty():
		text(Vector2(x, y), "По запросу «%s» ничего не найдено." % q, 13, INK)
		y += 20
		text(Vector2(x, y), "Возможно, вам понравятся эти видео:", 13, GRAY)
		y += 20
		found = VIDEOS.slice(0, 5)
	else:
		text(Vector2(x, y), "Примерно %s результатов" % num(found.size() * 1373 + 41), 12, GRAY)
		y += 18
	for v: Dictionary in found:
		var u: String = "/watch?v=" + v["id"]
		var thumb_r := Rect2(x, y, 185, 104)
		area(thumb_r, u)
		thumb_pic(self, thumb_r, v)
		var tx := x + 200
		var tw := minf(520.0, size.x - tx - 20)
		link(Vector2(tx, y + 15), v["title"], u, 15, LINKC, ARIAL, false)
		var dy := y + 22
		dy += wrap_text(Vector2(tx, dy + 12), v["desc"], tw, 12, Color("555555"), ARIAL, 15, words, null, 2)
		text(Vector2(tx, dy + 16), "от " + v["author"] + "   |   " + _ago(v["date"]) + "   |   " + views(v["views"]), 11, Color("777777"))
		y += 124
	content_h = y + 30


func _watch() -> void:
	var pw := clampf(size.x - 320.0, 400.0, 640.0)
	var ph := roundf(pw * 9.0 / 16.0)
	var x := 20.0
	var y := 78.0
	# заголовок и автор
	text(Vector2(x, y + 16), vid["title"], 20, Color("333333"), ARIAL)
	y += 30
	draw_rect(Rect2(x, y, 26, 26), Color("cccccc"))
	draw_circle(Vector2(x + 13, y + 10), 5, Color("eeeeee"))
	draw_rect(Rect2(x + 5, y + 17, 16, 9), Color("eeeeee"))
	var aw := link(Vector2(x + 34, y + 12), vid["author"], "/results?search_query=" + (vid["author"] as String).uri_encode(), 12, LINKC, ARIAL_B)
	text(Vector2(x + 34, y + 25), "%s видео" % num(absi(hash(vid["author"])) % 200 + 3), 11, Color("999999"))
	# жёлтая кнопка «Подписаться» 2011 года
	var sb := Rect2(x + 34 + maxf(aw, 60) + 12, y + 1, font_w("Подписаться", 11, ARIAL_B) + 20, 24)
	var hot := area(sb, "#")
	grad(sb, Color("fefefe") if not hot else Color("fff7c2"), Color("f0e8a6") if not hot else Color("eedd77"))
	frame(sb, Color("cbbd5d"))
	text(sb.position + Vector2(10, 16), "Подписаться", 11, Color("333333"), ARIAL_B)
	y += 38
	# плеер
	player.position = Vector2(x, y)
	player.size = Vector2(pw, ph + 30)
	area(Rect2(x, y, pw, ph + 30), "#play")
	y += ph + 30 + 12
	# просмотры и «Нравится»
	var vw := font_w(num(vid["views"]), 19, ARIAL_B)
	text(Vector2(x + pw - vw, y + 18), num(vid["views"]), 19, Color("333333"), ARIAL_B)
	var lk: int = vid["likes"]
	var dl: int = vid["dislikes"]
	var bw := 150.0
	var fr := 1.0 if lk + dl == 0 else float(lk) / float(lk + dl)
	var bar := Rect2(x + pw - bw, y + 26, bw, 4)
	draw_rect(bar, Color("cccccc") if lk + dl == 0 else Color("cc0000"))
	if lk + dl > 0:
		draw_rect(Rect2(bar.position, Vector2(bw * fr, 4)), Color("2dbe3c"))
	text(Vector2(x + pw - bw, y + 44), "%s нравится, %s не нравится" % [num(lk), num(dl)], 11, Color("777777"))
	var bx := x
	bx += _like_btn(Vector2(bx, y + 4), "Нравится", false) + 2
	bx += _like_btn(Vector2(bx, y + 4), "", true) + 8
	bx += button(Vector2(bx, y + 4), "Добавить в  ▾", "#", 11, 26, 10) + 4
	button(Vector2(bx, y + 4), "Поделиться", "#", 11, 26, 10)
	y += 60
	# описание
	draw_line(Vector2(x, y + 0.5), Vector2(x + pw, y + 0.5), Color("e2e2e2"))
	y += 14
	text(Vector2(x, y + 12), "Добавлено пользователем %s %s" % [vid["author"], vid["date"]], 12, Color("333333"), ARIAL_B)
	y += 22
	y += wrap_text(Vector2(x, y + 12), vid["desc"], pw, 12, Color("333333"), ARIAL, 16) + 16
	# комментарии
	var cm: Array = vid["comments"]
	text(Vector2(x, y + 14), "Все комментарии (%d)" % cm.size(), 13, Color("333333"), ARIAL_B)
	y += 26
	var ib := Rect2(x, y, pw, 40)
	draw_rect(ib, Color("fafafa"))
	frame(ib, Color("d3d3d3"))
	text(ib.position + Vector2(8, 24), "Чтобы оставить комментарий, войдите или зарегистрируйтесь.", 12, Color("999999"))
	y += 52
	for c: Array in cm:
		link(Vector2(x, y + 12), c[0], "#", 12, LINKC, ARIAL_B)
		text(Vector2(x + font_w(c[0], 12, ARIAL_B) + 8, y + 12), c[2], 11, Color("999999"))
		y += 16
		y += wrap_text(Vector2(x, y + 12), c[1], pw, 12, Color("333333"), ARIAL, 16) + 12
	var left_h := y + 30
	# похожие видео справа
	var rx := x + pw + 20
	var rw := size.x - rx - 14
	var ry := 108.0
	for v: Dictionary in VIDEOS:
		if v == vid:
			continue
		var u: String = "/watch?v=" + v["id"]
		var row := Rect2(rx - 4, ry - 4, rw + 8, 76)
		if area(row, u):
			draw_rect(row, Color("eeeeee"))
		thumb_pic(self, Rect2(rx, ry, 120, 68), v)
		var tx := rx + 128
		var h := wrap_text(Vector2(tx, ry + 12), v["title"], rw - 128, 12, LINKC, ARIAL_B, 15, PackedStringArray(), null, 2)
		text(Vector2(tx, ry + h + 12), "от " + v["author"], 11, Color("666666"))
		text(Vector2(tx, ry + h + 26), views(v["views"]), 11, Color("999999"))
		ry += 84
	content_h = maxf(left_h, ry + 20)


## Кнопка «Нравится» / «Не нравится» с пальцем вверх или вниз. Возвращает ширину.
func _like_btn(p: Vector2, label: String, down: bool) -> float:
	var w := 30.0 + (font_w(label, 11, ARIAL_B) + 6 if label != "" else 0.0)
	var r := Rect2(p, Vector2(w, 26))
	var hot := area(r, "#like")
	grad(r, Color("f8f8f8"), Color("e2e2e2") if hot else Color("ececec"))
	frame(r, Color("c6c6c6") if hot else Color("d8d8d8"))
	# палец: манжета + кулак + большой палец; для «вниз» — отражение по вертикали
	var c := Color("555555")
	var o := p + Vector2(10, 13)
	var f := -1.0 if down else 1.0
	var cuff := PackedVector2Array([Vector2(-4, -1), Vector2(-1, -1), Vector2(-1, 6), Vector2(-4, 6)])
	var fist := PackedVector2Array([Vector2(0, -1), Vector2(3, -2), Vector2(4, -7), Vector2(6, -7), Vector2(6, -2),
			Vector2(10, -2), Vector2(10, 5), Vector2(0, 6)])
	for poly: PackedVector2Array in [cuff, fist]:
		var pts := PackedVector2Array()
		for v: Vector2 in poly:
			pts.append(o + Vector2(v.x, v.y * f))
		draw_colored_polygon(pts, c)
	if label != "":
		text(p + Vector2(26, 17), label, 11, Color("444444"), ARIAL_B)
	return w


# ---------- плеер ----------

func _draw_player() -> void:
	var s := player.size
	var vr := Rect2(0, 0, s.x, s.y - 30)
	if t >= vid["dur"] and vid["style"] == "night":
		player.draw_rect(vr, Color("111111"))
		player.draw_string(ARIAL, Vector2(0, vr.size.y * 0.5), "Это видео было удалено пользователем.", HORIZONTAL_ALIGNMENT_CENTER, vr.size.x, 14, Color("aaaaaa"))
	else:
		paint_video(player, vr, vid["style"], t, hash(vid["id"]), vid["dur"])
	if not playing and t < vid["dur"]:
		# большая кнопка «играть» на паузе
		var c := vr.get_center()
		player.draw_circle(c, 30, Color(0, 0, 0, 0.6))
		player.draw_colored_polygon(PackedVector2Array([c + Vector2(-9, -14), c + Vector2(15, 0), c + Vector2(-9, 14)]), Color.WHITE)
	# панель управления 2011: тёмный градиент, красная полоса
	var bar := Rect2(0, s.y - 30, s.x, 30)
	player.draw_polygon(PackedVector2Array([bar.position, Vector2(bar.end.x, bar.position.y), bar.end, Vector2(0, bar.end.y)]),
			PackedColorArray([Color("3a3a3a"), Color("3a3a3a"), Color("171717"), Color("171717")]))
	var pr := Rect2(0, bar.position.y - 3, s.x, 4)
	player.draw_rect(pr, Color("555555"))
	player.draw_rect(Rect2(0, pr.position.y, s.x * minf(1.0, t / vid["dur"] + 0.08), 4), Color("777777"))
	player.draw_rect(Rect2(0, pr.position.y, s.x * t / vid["dur"], 4), Color("cc0000"))
	var c2 := Vector2(18, bar.position.y + 16)
	if playing:
		player.draw_rect(Rect2(c2 + Vector2(-5, -6), Vector2(4, 12)), Color("dddddd"))
		player.draw_rect(Rect2(c2 + Vector2(2, -6), Vector2(4, 12)), Color("dddddd"))
	else:
		player.draw_colored_polygon(PackedVector2Array([c2 + Vector2(-5, -7), c2 + Vector2(7, 0), c2 + Vector2(-5, 7)]), Color("dddddd"))
	# громкость
	var v0 := Vector2(44, bar.position.y + 16)
	player.draw_colored_polygon(PackedVector2Array([v0 + Vector2(0, -3), v0 + Vector2(4, -3), v0 + Vector2(9, -7), v0 + Vector2(9, 7),
			v0 + Vector2(4, 3), v0 + Vector2(0, 3)]), Color("dddddd"))
	player.draw_arc(v0 + Vector2(10, 0), 5, -0.9, 0.9, 6, Color("dddddd"), 1.4)
	player.draw_string(ARIAL, Vector2(70, bar.position.y + 20), "%s / %s" % [dur(int(t)), dur(vid["dur"])], HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("dddddd"))
	# «360p» и полный экран
	player.draw_string(ARIAL_B, Vector2(s.x - 70, bar.position.y + 20), "360p", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("dddddd"))
	var f := Rect2(s.x - 26, bar.position.y + 9, 14, 12)
	player.draw_rect(f, Color("dddddd"), false, 1.5)


## Кадр «ролика» в прямоугольнике r на моменте t (секунды). Всё рисуется внутри r.
static func paint_video(ci: CanvasItem, r: Rect2, style: String, time_s: float, sd: int, length: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = sd
	var w := r.size.x
	var h := r.size.y
	var o := r.position
	match style:
		"snow", "city":
			var top := Color("0b1020") if style == "snow" else Color("140d24")
			var bot := Color("2a3142") if style == "snow" else Color("3a2a40")
			_vgrad(ci, Rect2(o, Vector2(w, h * 0.7)), top, bot)
			_vgrad(ci, Rect2(o + Vector2(0, h * 0.7), Vector2(w, h * 0.3)), Color("a9adb8"), Color("d8dbe2"))
			# дома с окнами
			for i in 5:
				var bx := o.x + w * (0.02 + i * 0.2 + rng.randf() * 0.05)
				var bh := h * (0.3 + rng.randf() * 0.3)
				var br := Rect2(bx, o.y + h * 0.7 - bh, w * 0.15, bh)
				ci.draw_rect(br, Color("161a26"))
				for wy in 6:
					for wx in 3:
						if rng.randf() < 0.35:
							ci.draw_rect(Rect2(br.position + Vector2(br.size.x * (0.15 + wx * 0.28), bh * (0.08 + wy * 0.14)),
									Vector2(br.size.x * 0.14, bh * 0.07)), Color("e0b560") if style == "snow" else Color("ff6a8a"))
			# фонарь
			var lx := o.x + w * 0.72
			ci.draw_line(Vector2(lx, o.y + h * 0.75), Vector2(lx, o.y + h * 0.32), Color("222222"), maxf(1.0, w * 0.008))
			for k in 4:
				ci.draw_circle(Vector2(lx, o.y + h * 0.32), h * (0.05 + k * 0.035), Color(1.0, 0.7, 0.35, 0.18 - k * 0.04))
			if style == "city":
				# ёлка с огоньками
				var ex := o.x + w * 0.4
				var ey := o.y + h * 0.72
				ci.draw_colored_polygon(PackedVector2Array([Vector2(ex, ey - h * 0.55), Vector2(ex + w * 0.11, ey), Vector2(ex - w * 0.11, ey)]), Color("0f4a24"))
				for k in 14:
					var a := rng.randf()
					var yy := ey - h * 0.5 * a
					var xx := ex + (rng.randf() - 0.5) * w * 0.2 * (1.0 - a)
					var blink := 0.5 + 0.5 * sin(time_s * 4.0 + k)
					ci.draw_circle(Vector2(xx, yy), maxf(1.0, w * 0.006), Color(1, 0.3 + 0.6 * float(k % 3 == 0), 0.2, blink))
			# снег
			for k in 70:
				var sx := fposmod(rng.randf() * w + sin(time_s * 0.7 + k) * w * 0.02, w)
				var sy := fposmod(rng.randf() * h + time_s * h * (0.08 + rng.randf() * 0.08), h)
				ci.draw_circle(o + Vector2(sx, sy), maxf(0.6, w * 0.004), Color(1, 1, 1, 0.8))
		"nyan":
			ci.draw_rect(r, Color("0f4d8f"))
			for k in 12:
				var sx2 := fposmod(rng.randf() * w - time_s * w * 0.6, w)
				ci.draw_rect(Rect2(o + Vector2(sx2, rng.randf() * h), Vector2(w * 0.01, w * 0.01)), Color.WHITE)
			var cy := o.y + h * 0.5 + sin(time_s * 8.0) * h * 0.02
			var cx := o.x + w * 0.55
			var band := h * 0.035
			var cols := ["ff0000", "ff9900", "ffff00", "33ff00", "0099ff", "6633ff"]
			for i in 6:
				for seg in 8:
					var wob := band * 0.4 * float((seg + int(time_s * 6.0)) % 2)
					ci.draw_rect(Rect2(o.x + seg * (cx - o.x) / 8.0, cy - band * 3 + i * band + wob, (cx - o.x) / 8.0 + 1, band), Color(cols[i]))
			ci.draw_rect(Rect2(cx - w * 0.02, cy - h * 0.12, w * 0.16, h * 0.22), Color("ffcc99"))
			ci.draw_rect(Rect2(cx - w * 0.005, cy - h * 0.1, w * 0.13, h * 0.18), Color("ff99ff"))
			ci.draw_rect(Rect2(cx + w * 0.11, cy - h * 0.07, w * 0.08, h * 0.13), Color("999999"))
			ci.draw_rect(Rect2(cx + w * 0.13, cy - h * 0.04, w * 0.012, h * 0.025), Color.BLACK)
			ci.draw_rect(Rect2(cx + w * 0.165, cy - h * 0.04, w * 0.012, h * 0.025), Color.BLACK)
		"cats":
			_vgrad(ci, r, Color("f1e2c6"), Color("c9a77c"))
			ci.draw_rect(Rect2(o + Vector2(0, h * 0.72), Vector2(w, h * 0.28)), Color("8a6a4a"))
			var px := o.x + w * (0.3 + 0.4 * absf(sin(time_s * 0.6)))
			var py := o.y + h * 0.62 - absf(sin(time_s * 2.2)) * h * 0.18
			var cat := Color("e08a3c") if sd % 2 == 0 else Color("555555")
			ci.draw_circle(Vector2(px, py), h * 0.13, cat)
			ci.draw_circle(Vector2(px + h * 0.14, py - h * 0.1), h * 0.08, cat)
			ci.draw_colored_polygon(PackedVector2Array([Vector2(px + h * 0.08, py - h * 0.14), Vector2(px + h * 0.1, py - h * 0.24), Vector2(px + h * 0.14, py - h * 0.16)]), cat)
			ci.draw_colored_polygon(PackedVector2Array([Vector2(px + h * 0.15, py - h * 0.16), Vector2(px + h * 0.2, py - h * 0.24), Vector2(px + h * 0.21, py - h * 0.13)]), cat)
			ci.draw_line(Vector2(px - h * 0.12, py), Vector2(px - h * 0.24, py - h * 0.12 * sin(time_s * 5.0)), cat, maxf(1.0, h * 0.03))
			ci.draw_string(WebPage.ARIAL_B, o + Vector2(w * 0.05, h * 0.15), "ПРИКОЛЫ 2011", HORIZONTAL_ALIGNMENT_LEFT, -1, int(maxf(8, h * 0.1)), Color("cc0000"))
		"game":
			_vgrad(ci, r, Color("7ea7ff"), Color("b9d0ff"))
			var bs := maxf(4.0, h / 9.0)
			var shift := fposmod(time_s * bs * 0.6, bs)
			for gx in int(w / bs) + 2:
				var gh := 2 + int(absf(sin(gx * 0.7 + float(sd % 7)))) * 1
				for gy in gh:
					var col := Color("5b8c2e") if gy == gh - 1 else Color("7a5a3a")
					var rr := Rect2(o.x + gx * bs - shift, o.y + h - (gy + 1) * bs, bs, bs)
					rr = rr.intersection(r)
					if rr.has_area():
						ci.draw_rect(rr, col)
						ci.draw_rect(rr, Color(0, 0, 0, 0.15), false, 1.0)
			# дом из блоков
			for k in int(fposmod(time_s * 0.4, 12.0)) + 4:
				var rr2 := Rect2(o.x + w * 0.45 + (k % 4) * bs, o.y + h - 3 * bs - int(k / 4.0) * bs, bs, bs)
				ci.draw_rect(rr2, Color("9c7a4a"))
				ci.draw_rect(rr2, Color(0, 0, 0, 0.2), false, 1.0)
			# прицел
			ci.draw_line(o + Vector2(w * 0.5 - 5, h * 0.5), o + Vector2(w * 0.5 + 5, h * 0.5), Color.WHITE, 1.0)
			ci.draw_line(o + Vector2(w * 0.5, h * 0.5 - 5), o + Vector2(w * 0.5, h * 0.5 + 5), Color.WHITE, 1.0)
		"car":
			_vgrad(ci, Rect2(o, Vector2(w, h * 0.45)), Color("39404c"), Color("6d7380"))
			_vgrad(ci, Rect2(o + Vector2(0, h * 0.45), Vector2(w, h * 0.55)), Color("c9cdd4"), Color("eef0f3"))
			for k in 6:
				var lx2 := fposmod(k * w * 0.25 - time_s * w * 0.5, w * 1.5) - w * 0.25
				ci.draw_rect(Rect2(o.x + clampf(lx2, 0, w), o.y + h * 0.75, clampf(w * 0.1, 0, w - clampf(lx2, 0, w)), h * 0.02), Color("9fa4ad"))
			var ang := sin(time_s * 1.3) * 0.25
			var c := o + Vector2(w * 0.5, h * 0.62)
			var body := PackedVector2Array([Vector2(-0.2, 0.05), Vector2(0.2, 0.05), Vector2(0.2, -0.03), Vector2(0.1, -0.05),
					Vector2(0.05, -0.11), Vector2(-0.1, -0.11), Vector2(-0.16, -0.04), Vector2(-0.2, -0.03)])
			var pts := PackedVector2Array()
			for p: Vector2 in body:
				pts.append(c + (p * w).rotated(ang * 0.3))
			ci.draw_colored_polygon(pts, Color("8a1c1c") if sd % 3 != 0 else Color("2c4a7a"))
			ci.draw_circle(c + (Vector2(-0.12, 0.05) * w).rotated(ang * 0.3), w * 0.03, Color("111111"))
			ci.draw_circle(c + (Vector2(0.12, 0.05) * w).rotated(ang * 0.3), w * 0.03, Color("111111"))
			for k in 40:
				var sx3 := fposmod(rng.randf() * w + time_s * w * 0.3, w)
				var sy3 := fposmod(rng.randf() * h + time_s * h * 0.15, h)
				ci.draw_circle(o + Vector2(sx3, sy3), maxf(0.6, w * 0.004), Color(1, 1, 1, 0.7))
		"music", "trololo":
			var hue := fposmod(time_s * 0.03 + float(sd % 100) / 100.0, 1.0)
			if style == "trololo":
				_vgrad(ci, r, Color("5a4a2a"), Color("2a2010"))
				var hx := o + Vector2(w * 0.5, h * 0.42)
				ci.draw_rect(Rect2(hx + Vector2(-w * 0.12, h * 0.12), Vector2(w * 0.24, h * 0.46)), Color("1d1d22"))
				ci.draw_circle(hx, h * 0.14, Color("d9a888"))
				ci.draw_rect(Rect2(hx + Vector2(-h * 0.12, -h * 0.16), Vector2(h * 0.24, h * 0.06)), Color("4a3524"))
				ci.draw_arc(hx + Vector2(0, h * 0.05), h * 0.05, 0.2, PI - 0.2, 8, Color("6a2a2a"), maxf(1.0, h * 0.015))
				ci.draw_string(WebPage.ARIAL_B, o + Vector2(0, h * 0.92), "ТРОЛОЛО", HORIZONTAL_ALIGNMENT_CENTER, w, int(maxf(8, h * 0.08)), Color("ffe9a0"))
			else:
				_vgrad(ci, r, Color.from_hsv(hue, 0.7, 0.55), Color.from_hsv(fposmod(hue + 0.15, 1.0), 0.8, 0.2))
				var n := 16
				for k in n:
					var bh := h * 0.4 * (0.2 + 0.8 * absf(sin(time_s * (2.0 + k * 0.37) + k)))
					ci.draw_rect(Rect2(o.x + w * 0.1 + k * w * 0.8 / n, o.y + h * 0.85 - bh, w * 0.8 / n - 2, bh), Color(1, 1, 1, 0.55))
				ci.draw_string(WebPage.ARIAL_B, o + Vector2(0, h * 0.3), "ХИТЫ 2011", HORIZONTAL_ALIGNMENT_CENTER, w, int(maxf(8, h * 0.14)), Color.WHITE)
		"vlog":
			_vgrad(ci, r, Color("c8b49a"), Color("8c7a64"))
			ci.draw_rect(Rect2(o + Vector2(w * 0.05, h * 0.1), Vector2(w * 0.25, h * 0.35)), Color("6a8fb0"))   # окно
			ci.draw_rect(Rect2(o + Vector2(w * 0.66, h * 0.05), Vector2(w * 0.3, h * 0.6)), Color("9a2a3a"))   # ковёр на стене
			for k in 6:
				ci.draw_line(o + Vector2(w * 0.66, h * (0.1 + k * 0.1)), o + Vector2(w * 0.96, h * (0.1 + k * 0.1)), Color("c9a03a"), 1.0)
			var fx := o + Vector2(w * 0.48 + sin(time_s * 0.8) * w * 0.01, h * 0.48)
			ci.draw_circle(fx + Vector2(0, -h * 0.02), h * 0.27, Color("3a2416"))      # волосы
			ci.draw_rect(Rect2(fx + Vector2(-h * 0.22, h * 0.25), Vector2(h * 0.44, h * 0.3)), Color("4a5a7a"))
			ci.draw_circle(fx, h * 0.2, Color("e8c0a0"))
			ci.draw_circle(fx + Vector2(-h * 0.07, -h * 0.03), h * 0.02, Color("2a1a10"))
			ci.draw_circle(fx + Vector2(h * 0.07, -h * 0.03), h * 0.02, Color("2a1a10"))
			var mo := h * 0.02 * (0.3 + absf(sin(time_s * 9.0)))
			ci.draw_rect(Rect2(fx + Vector2(-h * 0.05, h * 0.08), Vector2(h * 0.1, mo + 1)), Color("8a3a3a"))
		"night":
			# камера на балконе: почти чернота, шум, дата в углу, вдалеке — фонарь у моста и фигура
			ci.draw_rect(r, Color("070809"))
			var hz := o.y + h * 0.62
			_vgrad(ci, Rect2(o.x, hz, w, h - h * 0.62), Color("15171a"), Color("0b0c0d"))
			var lx3 := o.x + w * 0.58
			for k in 4:
				ci.draw_circle(Vector2(lx3, hz - h * 0.12), h * (0.02 + k * 0.03), Color(1.0, 0.75, 0.45, 0.16 - k * 0.035))
			ci.draw_rect(Rect2(o.x + w * 0.3, hz - h * 0.06, w * 0.5, h * 0.015), Color("1d1f22"))    # мост
			for k in 9:
				ci.draw_rect(Rect2(o.x + w * (0.31 + k * 0.06), hz - h * 0.05, maxf(1.0, w * 0.004), h * 0.06), Color("1a1c1f"))
			var k01 := clampf(time_s / maxf(length, 1.0), 0.0, 1.0)
			if k01 > 0.25 or length <= 0.0:
				# фигура в костюме стоит под фонарём; к концу — ближе
				var near := clampf((k01 - 0.25) / 0.7, 0.0, 1.0)
				var fh := h * (0.09 + near * near * 0.5)
				var fxx := lx3 + w * 0.01
				var fyy := hz + h * 0.01 + near * h * 0.3
				var a := 0.55 + 0.35 * near
				ci.draw_rect(Rect2(fxx - fh * 0.14, fyy - fh * 0.82, fh * 0.28, fh * 0.6), Color(0.13, 0.13, 0.15, a))
				ci.draw_rect(Rect2(fxx - fh * 0.1, fyy - fh * 0.24, fh * 0.08, fh * 0.24), Color(0.1, 0.1, 0.11, a))
				ci.draw_rect(Rect2(fxx + fh * 0.02, fyy - fh * 0.24, fh * 0.08, fh * 0.24), Color(0.1, 0.1, 0.11, a))
				ci.draw_circle(Vector2(fxx, fyy - fh * 0.9), fh * 0.09, Color(0.55, 0.52, 0.5, a))
				ci.draw_rect(Rect2(fxx - fh * 0.02, fyy - fh * 0.8, fh * 0.04, fh * 0.2), Color(0.5, 0.5, 0.52, a * 0.8))  # рубашка
			# шум
			var nr := RandomNumberGenerator.new()
			nr.seed = sd + int(time_s * 12.0)
			for k in 120:
				var g := nr.randf() * 0.25
				ci.draw_rect(Rect2(o + Vector2(nr.randf() * w, nr.randf() * h), Vector2(maxf(1.0, w * 0.006), maxf(1.0, w * 0.006))), Color(g, g, g, 0.8))
			if nr.randf() < 0.08:
				ci.draw_rect(Rect2(o.x, o.y + nr.randf() * h, w, maxf(1.0, h * 0.01)), Color(1, 1, 1, 0.1))
			var sec := 46 * 60 + 12 + int(time_s)
			var stamp := "14.12.2011  23:%02d:%02d" % [int(sec / 60.0) % 60, sec % 60]
			ci.draw_string(WebPage.ARIAL_B, o + Vector2(w * 0.04, h * 0.92), stamp, HORIZONTAL_ALIGNMENT_LEFT, -1, int(maxf(7, h * 0.06)), Color(0.9, 0.85, 0.4, 0.85))
		_:
			ci.draw_rect(r, Color.BLACK)


static func _vgrad(ci: CanvasItem, r: Rect2, top: Color, bottom: Color) -> void:
	ci.draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]),
			PackedColorArray([top, top, bottom, bottom]))


static func dur(sec: int) -> String:
	var m := int(sec / 60.0)
	if sec >= 3600:
		return "%d:%02d:%02d" % [int(sec / 3600.0), m % 60, sec % 60]
	return "%d:%02d" % [m, sec % 60]


static func views(n: int) -> String:
	var m10 := n % 10
	var m100 := n % 100
	var word := "просмотров"
	if m10 == 1 and m100 != 11:
		word = "просмотр"
	elif m10 >= 2 and m10 <= 4 and (m100 < 12 or m100 > 14):
		word = "просмотра"
	return num(n) + " " + word


func _ago(date: String) -> String:
	return "добавлено " + date
