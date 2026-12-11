## paskot.od.ua — сайт посёлка Котовского (Паскот) образца 2011, как сайты на uCoz: синяя шапка со снежинками,
## меню, новости слева, справа блоки (погода, курс, форум, опрос, счётчики 88×31), форум в стиле phpBB.
## Все тексты — условные (новости, форум, объявления), автор может менять их в NEWS / TOPICS / BOARD ниже.
class_name SitePaskot
extends WebPage

const NAVY := Color("1d4475")
const LNK := Color("1d4a8a")
const TXT := Color("1e1e1e")

const NEWS := [
	{"id": 1, "date": "14.12.2011", "title": "Из-за снегопада маршрутки №220 и №118 ходят с перебоями", "views": 412,
		"short": "С ночи в Одессе идёт сильный снег. На Днепропетровской дороге пробки, часть маршруток с Котовского не вышла на линию.",
		"text": "С ночи в Одессе идёт сильный снег. На Днепропетровской дороге многокилометровые пробки, часть маршруток с посёлка Котовского не вышла на линию.\nВ АТП сообщили, что маршруты №220 и №118 будут ходить «по мере возможности». Коммунальщики обещают расчистить основные улицы к вечеру.\nЖители жалуются, что дворы на Добровольского и Паустовского не чистили с понедельника.",
		"comments": [["Ирина_К", "14.12.2011 08:12", "Стою на остановке 40 минут. Ни одной маршрутки."], ["Lexa_Odessa", "14.12.2011 09:47", "Ни разу не чистили и не будут. Каждый год одно и то же."]]},
	{"id": 2, "date": "13.12.2011", "title": "15 декабря отключат свет на Добровольского и Героев Сталинграда", "views": 655,
		"short": "Одесские электросети предупреждают о плановом отключении электроэнергии с 9:00 до 17:00.",
		"text": "ОАО «Одессаоблэнерго» предупреждает о плановом отключении электроэнергии 15 декабря с 9:00 до 17:00 в связи с ремонтом подстанции.\nБез света останутся дома по пр. Добровольского (чётная сторона), ул. Героев Сталинграда, ул. Паустовского, а также часть частного сектора возле железной дороги.\nЛифты в многоэтажках работать не будут.",
		"comments": [["dimon_od", "13.12.2011 21:30", "Опять. На прошлой неделе тоже ночью вырубали, и никто не предупреждал."]]},
	{"id": 3, "date": "12.12.2011", "title": "У Восточного моста снова видели «людей в костюмах»", "views": 2318,
		"short": "Жители домов возле железной дороги жалуются: уже несколько ночей подряд у моста стоят люди в одинаковой офисной одежде.",
		"text": "В редакцию снова пишут жители домов возле железной дороги. По их словам, уже несколько ночей подряд у Восточного ж/д моста стоят несколько мужчин в одинаковых офисных костюмах — без курток, несмотря на мороз.\n«Стоят и смотрят на дома. Не курят, не разговаривают. Утром их нет», — рассказала жительница дома на Паустовского.\nВ райотделе милиции сообщили, что выезжали на вызов дважды и никого не обнаружили. На форуме этих людей уже прозвали «офниками».\nРедакция просит всех, кто видел что-то подобное, писать нам или в тему на форуме.",
		"comments": [["kotovsky_odessa", "12.12.2011 23:58", "Это корпоратив какой-то. Декабрь же."], ["user8814012", "13.12.2011 00:41", "Я снимал их с балкона. Выложу на ютуб."], ["Гость", "13.12.2011 03:15", "не ходите туда ночью"]]},
	{"id": 4, "date": "09.12.2011", "title": "На Марсельской открылся новый супермаркет «Таврия-В»", "views": 980,
		"short": "В пятницу на ул. Марсельской открылся супермаркет. В первые дни — скидки на продукты и подарки покупателям.",
		"text": "В пятницу на ул. Марсельской открылся новый супермаркет «Таврия-В». Магазин работает с 8:00 до 23:00.\nВ первые три дня покупателям обещают скидки до 30% и подарки к Новому году. У входа уже поставили ёлку.",
		"comments": [["Nastya1995", "09.12.2011 19:02", "Были уже. Очередь на кассе как в Новый год."]]},
	{"id": 5, "date": "07.12.2011", "title": "Школьники 17-й школы заняли первое место на районной олимпиаде", "views": 301,
		"short": "Ученики 9-Б класса победили на районной олимпиаде по математике. Поздравляем!",
		"text": "Ученики 9-Б класса школы №17 заняли первое место на районной олимпиаде по математике.\nПоздравляем ребят и их учителя! Следующий этап — городская олимпиада в январе.",
		"comments": []},
]

const TOPICS := [
	{"id": 1, "title": "Офники у моста — правда или байки?", "author": "kotovsky_odessa", "views": 3410, "last": "14.12.2011 01:12",
		"posts": [["kotovsky_odessa", "11.12.2011 22:40", "Народ, кто видел этих в костюмах у Восточного моста? Соседка говорит, стоят каждую ночь. Я сам не видел, думаю байки.", 1834],
				["dimon_od", "11.12.2011 23:05", "Я видел вчера, когда с остановки шёл. Трое. Стояли прямо на путях. Я быстро ушёл.", 512],
				["Lexa_Odessa", "12.12.2011 00:17", "Да пьяные какие-то после корпоратива. Чё вы паникуете.", 2291],
				["user8814012", "14.12.2011 01:12", "сейчас там один стоит. под фонарём. смотрит на наш дом. я снимаю.", 3]]},
	{"id": 2, "title": "Кто-нибудь ещё слышит гул по ночам со стороны железки?", "author": "Ирина_К", "views": 1187, "last": "13.12.2011 04:02",
		"posts": [["Ирина_К", "12.12.2011 02:30", "Уже третью ночь около двух часов слышу гул. Низкий такой, как будто трансформатор. Окна трясутся. У кого ещё так?", 211],
				["Гость", "12.12.2011 09:14", "Товарняки ночью идут, вот и гул.", 0],
				["Ирина_К", "13.12.2011 04:02", "Товарняки так не гудят по сорок минут без перерыва.", 211]]},
	{"id": 3, "title": "Продам ВАЗ 2109, 1998 г., вишня", "author": "devyatka_od", "views": 640, "last": "13.12.2011 18:20",
		"posts": [["devyatka_od", "10.12.2011 14:05", "Продам девятку 1998 г.в., цвет вишня, двигатель 1.5, пробег 180 тыс. Гнилья нет, зимняя резина. Цена 2700$ торг. Смотреть на Котовского.", 88],
				["tazovod", "13.12.2011 18:20", "2000 и забираю завтра.", 42]]},
	{"id": 4, "title": "Новый год 2012 — где отмечаем?", "author": "Nastya1995", "views": 905, "last": "12.12.2011 20:44",
		"posts": [["Nastya1995", "08.12.2011 17:30", "Кто куда? Мы думаем на Дерибасовскую поехать, только как потом обратно добираться...", 640],
				["dimon_od", "09.12.2011 10:02", "Дома под Иронию судьбы, как нормальные люди)", 512],
				["Lexa_Odessa", "12.12.2011 20:44", "На Дерибасовскую. Обратно пешком, не впервой.", 2291]]},
	{"id": 5, "title": "Нет воды на Добровольского — у всех так?", "author": "Гость", "views": 377, "last": "10.12.2011 11:30",
		"posts": [["Гость", "10.12.2011 08:15", "С утра нет холодной воды. У кого ещё?", 0],
				["Ирина_К", "10.12.2011 11:30", "Дали уже. Звонила в ЖЭК, сказали авария.", 211]]},
]

const BOARD := [
	["Продам", "Детская коляска зима-лето, б/у один сезон. 600 грн.", "067 ***-**-14"],
	["Продам", "Ёлка искусственная 1,8 м + игрушки. 150 грн.", "093 ***-**-71"],
	["Куплю", "Б/у системный блок, можно нерабочий.", "050 ***-**-02"],
	["Услуги", "Ремонт компьютеров, установка Windows 7, антивирус. Выезд на дом.", "063 ***-**-45"],
	["Сдам", "1-комн. квартира на Паустовского, 9 этаж, без мебели. 1800 грн/мес.", "097 ***-**-38"],
	["Разное", "Отдам котят в добрые руки, 2 месяца, к лотку приучены.", "066 ***-**-90"],
]

const MENU := [["Главная", "/"], ["Новости", "/news/"], ["Форум", "/forum/"], ["Объявления", "/board/"], ["Фотоальбом", "/photo/"], ["Контакты", "/contacts/"]]

var _w := 0.0     ## ширина сайта (вёрстка фиксированной ширины, как тогда)
var _x := 0.0


func build() -> void:
	var p := path()
	var nid := int(p.trim_prefix("/news/")) if p.begins_with("/news/") else 0
	var tid := int(p.trim_prefix("/forum/t/")) if p.begins_with("/forum/t/") else 0
	if nid > 0 and not _news(nid).is_empty():
		title = _news(nid)["title"] + " - Паскот.info"
	elif tid > 0 and not _topic(tid).is_empty():
		title = _topic(tid)["title"] + " - Форум - Паскот.info"
	elif p.begins_with("/forum"):
		title = "Форум - Паскот.info"
	elif p.begins_with("/board"):
		title = "Объявления - Паскот.info"
	else:
		title = "Паскот.info — посёлок Котовского, Одесса"


static func _news(id: int) -> Dictionary:
	for n: Dictionary in NEWS:
		if n["id"] == id:
			return n
	return {}


static func _topic(id: int) -> Dictionary:
	for t: Dictionary in TOPICS:
		if t["id"] == id:
			return t
	return {}


static func search_index() -> Array:
	var out: Array = []
	out.append({"t": "Паскот.info — посёлок Котовского, Одесса. Новости, форум, объявления", "u": "http://paskot.od.ua/",
			"s": "Сайт посёлка Котовского (Паскот). Новости посёлка, форум жителей, бесплатные объявления, погода в Одессе.",
			"k": "паскот котовского одесса посёлок сайт новости форум"})
	for n: Dictionary in NEWS:
		out.append({"t": n["title"] + " - Паскот.info", "u": "http://paskot.od.ua/news/%d" % n["id"],
				"s": n["date"] + " ... " + n["short"], "k": "паскот котовского новости одесса"})
	for t: Dictionary in TOPICS:
		var first: Array = t["posts"][0]
		out.append({"t": t["title"] + " - Форум Паскот.info", "u": "http://paskot.od.ua/forum/t/%d" % t["id"],
				"s": "%s — %s Ответов: %d." % [first[0], first[2], (t["posts"] as Array).size() - 1], "k": "паскот котовского форум"})
	out.append({"t": "Бесплатные объявления — Паскот.info", "u": "http://paskot.od.ua/board/",
			"s": "Продам, куплю, сдам, услуги — объявления жителей посёлка Котовского.", "k": "паскот объявления продам куплю"})
	return out


func paint() -> void:
	_w = minf(size.x - 16.0, 860.0)
	_x = roundf((size.x - _w) * 0.5)
	draw_rect(Rect2(Vector2.ZERO, size), Color("d6dde6"))
	var top := _header()
	var p := path()
	var main_w := _w - 222.0
	var y: float
	if p.begins_with("/news/") and p != "/news/":
		y = _article(Vector2(_x + 10, top + 12), main_w - 10, int(p.trim_prefix("/news/")))
	elif p.begins_with("/forum/t/"):
		y = _topic_page(Vector2(_x + 10, top + 12), _w - 20, int(p.trim_prefix("/forum/t/")))
	elif p.begins_with("/forum"):
		y = _forum(Vector2(_x + 10, top + 12), _w - 20)
	elif p.begins_with("/board"):
		y = _board(Vector2(_x + 10, top + 12), main_w - 10)
	elif p == "/" or p == "/news/" or p == "/index.php":
		y = _news_list(Vector2(_x + 10, top + 12), main_w - 10)
	else:
		y = _not_found(Vector2(_x + 10, top + 12), main_w - 10)
	var side_y := top
	if not p.begins_with("/forum"):
		side_y = _sidebar(Vector2(_x + _w - 210, top + 12), 200)
	var bottom := maxf(y, side_y) + 16
	# подвал
	draw_rect(Rect2(_x, bottom, _w, 46), Color("2a4f80"))
	text(Vector2(_x, bottom + 19), "Паскот.info © 2008—2011. При копировании материалов ссылка на сайт обязательна.", 11, Color("c9d6e8"),
			TAHOMA, _w, HORIZONTAL_ALIGNMENT_CENTER)
	text(Vector2(_x, bottom + 35), "Хостинг от uCoz", 11, Color("8fa6c6"), TAHOMA, _w, HORIZONTAL_ALIGNMENT_CENTER)
	draw_rect(Rect2(0, bottom + 46, size.x, maxf(view_h(), bottom + 100) - bottom), Color("d6dde6"))
	content_h = bottom + 46 + 10


func _header() -> float:
	# фон сайта (белый лист по центру)
	draw_rect(Rect2(_x, 0, _w, 100000), Color.WHITE)
	draw_line(Vector2(_x - 0.5, 0), Vector2(_x - 0.5, 100000), Color("aab6c6"))
	draw_line(Vector2(_x + _w + 0.5, 0), Vector2(_x + _w + 0.5, 100000), Color("aab6c6"))
	var hr := Rect2(_x, 0, _w, 104)
	grad(hr, Color("2c5d97"), Color("0f2547"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 2011
	for i in 26:
		var c := Vector2(_x + rng.randf() * _w, rng.randf() * 100)
		var r := 2.0 + rng.randf() * 5.0
		var a := 0.15 + rng.randf() * 0.35
		for k in 3:
			var ang := PI / 3.0 * k
			draw_line(c - Vector2(cos(ang), sin(ang)) * r, c + Vector2(cos(ang), sin(ang)) * r, Color(1, 1, 1, a), 1.0, true)
	area(Rect2(_x + 20, 20, 300, 60), "/")
	text(Vector2(_x + 22, 56), "ПАСКОТ", 34, Color(0, 0, 0, 0.35), TAHOMA_B)
	var w1 := text(Vector2(_x + 20, 54), "ПАСКОТ", 34, Color.WHITE, TAHOMA_B)
	text(Vector2(_x + 22 + w1, 54), ".info", 20, Color("ffd36a"), TAHOMA_B)
	text(Vector2(_x + 22, 80), "Посёлок Котовского — Одесса. Новости, форум, объявления", 12, Color("c9daf0"), TAHOMA)
	# дата и «Вход» справа
	text(Vector2(_x, 24), "Среда, 14 декабря 2011", 11, Color("c9daf0"), TAHOMA, _w - 16, HORIZONTAL_ALIGNMENT_RIGHT)
	text(Vector2(_x, 42), "Гость  |  Вход  |  Регистрация", 11, Color("ffffff"), TAHOMA, _w - 16, HORIZONTAL_ALIGNMENT_RIGHT)
	# меню
	var mr := Rect2(_x, 104, _w, 30)
	grad(mr, Color("eef3fa"), Color("c4d4e8"))
	draw_line(Vector2(_x, 133.5), Vector2(_x + _w, 133.5), Color("8aa2c4"))
	var mx := _x + 6
	var cur := path()
	for m: Array in MENU:
		var mw := font_w(m[0], 12, TAHOMA_B) + 24
		var r2 := Rect2(mx, 104, mw, 30)
		var on: bool = (m[1] == "/" and (cur == "/" or cur == "/news/")) or (m[1] != "/" and cur.begins_with(m[1]))
		var hot := area(r2, m[1])
		if on or hot:
			grad(r2, Color("ffffff"), Color("dbe6f4"))
		text(Vector2(mx + 12, 124), m[0], 12, NAVY if not on else Color("b0261c"), TAHOMA_B)
		draw_line(Vector2(mx + mw + 0.5, 110), Vector2(mx + mw + 0.5, 128), Color("a9bbd4"))
		mx += mw
	return 134.0


## Заголовок блока: синяя плашка с белым текстом.
func _block_title(p: Vector2, w: float, s: String) -> float:
	var r := Rect2(p, Vector2(w, 22))
	grad(r, Color("3a6aa5"), Color("234a7c"))
	text(p + Vector2(8, 15), s, 11, Color.WHITE, TAHOMA_B)
	return 22.0


func _news_list(p: Vector2, w: float) -> float:
	var y := p.y
	y += _block_title(Vector2(p.x, y), w, "Новости посёлка") + 10
	for n: Dictionary in NEWS:
		var u := "/news/%d" % n["id"]
		text(Vector2(p.x, y + 12), n["date"], 11, Color("888888"), TAHOMA)
		y += 18
		y += _link_wrap(Vector2(p.x, y + 13), n["title"], u, w, 14) + 4
		y += wrap_text(Vector2(p.x, y + 12), n["short"], w, 12, TXT, TAHOMA, 17)
		var dx := p.x
		dx += link(Vector2(dx, y + 14), "Подробнее »", u, 11, LNK, TAHOMA_B)
		text(Vector2(dx + 14, y + 14), "Просмотров: %d  |  Комментарии: %d" % [n["views"], (n["comments"] as Array).size()], 11, Color("888888"), TAHOMA)
		y += 26
		draw_line(Vector2(p.x, y + 0.5), Vector2(p.x + w, y + 0.5), Color("dde3ea"))
		y += 12
	return y


## Ссылка-заголовок с переносом (кликабельна вся область).
func _link_wrap(p: Vector2, s: String, u: String, w: float, sz: int) -> float:
	var h := wrap_h(s, w, sz, TAHOMA_B, sz + 5)
	var hot := area(Rect2(p.x, p.y - sz, w, h), u)
	wrap_text(p, s, w, sz, Color("b0261c") if hot else LNK, TAHOMA_B, sz + 5)
	return h


func _article(p: Vector2, w: float, id: int) -> float:
	var n := _news(id)
	if n.is_empty():
		return _not_found(p, w)
	var y := p.y
	link(Vector2(p.x, y + 12), "« Все новости", "/", 11, LNK, TAHOMA)
	y += 26
	y += wrap_text(Vector2(p.x, y + 16), n["title"], w, 17, Color("1a1a1a"), TAHOMA_B, 22) + 4
	text(Vector2(p.x, y + 12), "%s  |  Просмотров: %d" % [n["date"], n["views"]], 11, Color("888888"), TAHOMA)
	y += 24
	for para: String in (n["text"] as String).split("\n"):
		y += wrap_text(Vector2(p.x, y + 13), para, w, 13, TXT, TAHOMA, 19) + 8
	y += 10
	var cm: Array = n["comments"]
	y += _block_title(Vector2(p.x, y), w, "Комментарии (%d)" % cm.size()) + 8
	if cm.is_empty():
		text(Vector2(p.x, y + 12), "Комментариев пока нет.", 12, Color("888888"), TAHOMA)
		y += 24
	for c: Array in cm:
		var r := Rect2(p.x, y, w, 0)
		var ch := wrap_h(c[2], w - 16, 12, TAHOMA, 17) + 30
		r.size.y = ch
		draw_rect(r, Color("f3f6fa"))
		frame(r, Color("dde3ea"))
		text(Vector2(p.x + 8, y + 15), c[0], 11, LNK, TAHOMA_B)
		text(Vector2(p.x + 8 + font_w(c[0], 11, TAHOMA_B) + 10, y + 15), c[1], 11, Color("888888"), TAHOMA)
		wrap_text(Vector2(p.x + 8, y + 33), c[2], w - 16, 12, TXT, TAHOMA, 17)
		y += ch + 6
	y += 8
	text(Vector2(p.x, y + 12), "Добавлять комментарии могут только зарегистрированные пользователи.", 11, Color("888888"), TAHOMA)
	return y + 24


func _forum(p: Vector2, w: float) -> float:
	var y := p.y
	text(Vector2(p.x, y + 13), "Форум Паскот.info » Общение", 12, LNK, TAHOMA_B)
	y += 24
	var cols := [w - 360.0, 70.0, 100.0, 190.0]
	var head := ["Тема", "Ответов", "Просмотров", "Последнее сообщение"]
	var hr := Rect2(p.x, y, w, 24)
	grad(hr, Color("3a6aa5"), Color("234a7c"))
	var cx := p.x
	for i in 4:
		text(Vector2(cx + 8, y + 16), head[i], 11, Color.WHITE, TAHOMA_B)
		cx += cols[i]
	y += 24
	var row := 0
	for t: Dictionary in TOPICS:
		var u := "/forum/t/%d" % t["id"]
		var rr := Rect2(p.x, y, w, 40)
		draw_rect(rr, Color("f3f6fa") if row % 2 == 0 else Color("e8eef6"))
		draw_line(Vector2(p.x, y + 39.5), Vector2(p.x + w, y + 39.5), Color("c9d4e2"))
		# значок темы
		draw_rect(Rect2(p.x + 8, y + 12, 14, 16), Color("ffd36a") if row == 0 else Color("9db6d6"))
		frame(Rect2(p.x + 8, y + 12, 14, 16), Color("6f86a6"))
		link(Vector2(p.x + 30, y + 18), t["title"], u, 12, LNK, TAHOMA_B)
		text(Vector2(p.x + 30, y + 33), "Автор: " + t["author"], 11, Color("777777"), TAHOMA)
		cx = p.x + cols[0]
		var ps: Array = t["posts"]
		text(Vector2(cx, y + 24), str(ps.size() - 1), 12, TXT, TAHOMA, cols[1], HORIZONTAL_ALIGNMENT_CENTER)
		cx += cols[1]
		text(Vector2(cx, y + 24), num(t["views"]), 12, TXT, TAHOMA, cols[2], HORIZONTAL_ALIGNMENT_CENTER)
		cx += cols[2]
		text(Vector2(cx + 8, y + 18), t["last"], 11, Color("555555"), TAHOMA)
		text(Vector2(cx + 8, y + 33), "от " + (ps[-1] as Array)[0], 11, LNK, TAHOMA)
		y += 40
		row += 1
	y += 12
	text(Vector2(p.x, y + 12), "Сейчас на форуме: гостей — 7, пользователей — 2 (dimon_od, user8814012)", 11, Color("666666"), TAHOMA)
	return y + 24


func _topic_page(p: Vector2, w: float, id: int) -> float:
	var t := _topic(id)
	if t.is_empty():
		return _not_found(p, w)
	var y := p.y
	var dx := p.x
	dx += link(Vector2(dx, y + 13), "Форум Паскот.info", "/forum/", 12, LNK, TAHOMA_B)
	dx += text(Vector2(dx, y + 13), " » ", 12, TXT, TAHOMA)
	text(Vector2(dx, y + 13), t["title"], 12, TXT, TAHOMA_B)
	y += 26
	var lw := 150.0
	for i in (t["posts"] as Array).size():
		var post: Array = t["posts"][i]
		var bw := w - lw
		var bh := maxf(110.0, wrap_h(post[2], bw - 20, 13, TAHOMA, 19) + 46)
		var r := Rect2(p.x, y, w, bh + 24)
		# полоса с датой
		grad(Rect2(p.x, y, w, 24), Color("3a6aa5"), Color("234a7c"))
		text(Vector2(p.x + 8, y + 16), post[1], 11, Color.WHITE, TAHOMA)
		text(Vector2(p.x, y + 16), "#%d" % (i + 1), 11, Color.WHITE, TAHOMA_B, w - 8, HORIZONTAL_ALIGNMENT_RIGHT)
		var by := y + 24
		draw_rect(Rect2(p.x, by, lw, bh), Color("e8eef6"))
		draw_rect(Rect2(p.x + lw, by, bw, bh), Color("f6f8fb"))
		frame(r, Color("a9bbd4"))
		draw_line(Vector2(p.x + lw + 0.5, by), Vector2(p.x + lw + 0.5, by + bh), Color("c9d4e2"))
		# автор: ник, аватарка, сообщений
		var nick: String = post[0]
		text(Vector2(p.x + 10, by + 18), nick, 12, LNK if nick != "Гость" else Color("777777"), TAHOMA_B)
		var av := Rect2(p.x + 10, by + 26, 48, 48)
		var hc := absi(hash(nick))
		draw_rect(av, Color.from_hsv(float(hc % 360) / 360.0, 0.25, 0.75))
		draw_circle(av.position + Vector2(24, 19), 9, Color(1, 1, 1, 0.7))
		draw_rect(Rect2(av.position + Vector2(10, 32), Vector2(28, 16)), Color(1, 1, 1, 0.7))
		frame(av, Color("8a9ab0"))
		if nick != "Гость":
			text(Vector2(p.x + 10, by + 90), "Сообщений: %d" % post[3], 11, Color("666666"), TAHOMA)
			text(Vector2(p.x + 10, by + 104), "Откуда: Котовского", 11, Color("666666"), TAHOMA)
		wrap_text(Vector2(p.x + lw + 10, by + 22), post[2], bw - 20, 13, TXT, TAHOMA, 19)
		y += bh + 24 + 10
	var nr := Rect2(p.x, y, w, 36)
	draw_rect(nr, Color("f3f6fa"))
	frame(nr, Color("c9d4e2"))
	text(Vector2(p.x + 10, y + 22), "Чтобы ответить в теме, войдите на сайт или зарегистрируйтесь.", 12, Color("666666"), TAHOMA)
	return y + 46


func _board(p: Vector2, w: float) -> float:
	var y := p.y
	y += _block_title(Vector2(p.x, y), w, "Бесплатные объявления") + 10
	for b: Array in BOARD:
		var tag: String = b[0]
		var tw := font_w(tag, 11, TAHOMA_B) + 12
		var tag_r := Rect2(p.x, y, tw, 18)
		draw_rect(tag_r, Color("e0562b") if tag == "Продам" else (Color("3a8a3a") if tag == "Куплю" else Color("5577aa")))
		text(Vector2(p.x + 6, y + 13), tag, 11, Color.WHITE, TAHOMA_B)
		y += 2
		y += wrap_text(Vector2(p.x + tw + 10, y + 11), b[1], w - tw - 10, 12, TXT, TAHOMA, 17)
		text(Vector2(p.x + tw + 10, y + 12), "Тел.: " + b[2] + "   |   Котовского", 11, Color("888888"), TAHOMA)
		y += 22
		draw_line(Vector2(p.x, y + 0.5), Vector2(p.x + w, y + 0.5), Color("dde3ea"))
		y += 10
	return y


func _not_found(p: Vector2, w: float) -> float:
	var y := p.y
	y += _block_title(Vector2(p.x, y), w, "Ошибка") + 20
	text(Vector2(p.x, y + 14), "Раздел временно недоступен.", 14, TXT, TAHOMA_B)
	y += 26
	y += wrap_text(Vector2(p.x, y + 12), "Страница находится на реконструкции или была удалена. Приносим извинения за неудобства.", w, 12, TXT, TAHOMA, 17)
	link(Vector2(p.x, y + 20), "« На главную", "/", 12, LNK, TAHOMA_B)
	return y + 40


func _sidebar(p: Vector2, w: float) -> float:
	var y := p.y
	# погода
	y += _block_title(Vector2(p.x, y), w, "Погода в Одессе") + 8
	draw_circle(Vector2(p.x + 26, y + 22), 13, Color("b8c6d8"))
	draw_circle(Vector2(p.x + 38, y + 26), 11, Color("a6b6ca"))
	for k in 5:
		draw_circle(Vector2(p.x + 16 + k * 7, y + 42 + (k % 2) * 4), 1.6, Color("7d93b0"))
	text(Vector2(p.x + 62, y + 22), "−7 °C, снег", 13, TXT, TAHOMA_B)
	text(Vector2(p.x + 62, y + 38), "Ветер С-В, 6 м/с", 11, Color("666666"), TAHOMA)
	text(Vector2(p.x + 62, y + 52), "Ночью до −11 °C", 11, Color("666666"), TAHOMA)
	y += 66
	# курс
	y += _block_title(Vector2(p.x, y), w, "Курс НБУ на 14.12") + 8
	for c: Array in [["USD", "7,99"], ["EUR", "10,42"], ["RUB", "0,25"]]:
		text(Vector2(p.x + 8, y + 12), c[0], 12, TXT, TAHOMA_B)
		text(Vector2(p.x, y + 12), c[1] + " грн", 12, TXT, TAHOMA, w - 8, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 18
	y += 10
	# форум
	y += _block_title(Vector2(p.x, y), w, "Последнее на форуме") + 8
	for t: Dictionary in TOPICS.slice(0, 4):
		y += _link_wrap(Vector2(p.x + 4, y + 11), t["title"], "/forum/t/%d" % t["id"], w - 8, 11)
		text(Vector2(p.x + 4, y + 11), t["last"], 10, Color("999999"), TAHOMA)
		y += 20
	y += 6
	# опрос
	y += _block_title(Vector2(p.x, y), w, "Опрос") + 8
	y += wrap_text(Vector2(p.x + 4, y + 11), "Где встречаете Новый 2012 год?", w - 8, 11, TXT, TAHOMA_B, 15) + 4
	for o: Array in [["Дома", 0.58], ["В гостях", 0.21], ["В центре города", 0.14], ["Работаю", 0.07]]:
		text(Vector2(p.x + 4, y + 11), "%s — %d%%" % [o[0], int(o[1] * 100)], 11, TXT, TAHOMA)
		y += 14
		draw_rect(Rect2(p.x + 4, y, (w - 8) * o[1], 6), Color("3a6aa5"))
		y += 12
	text(Vector2(p.x + 4, y + 10), "Всего ответов: 312", 10, Color("999999"), TAHOMA)
	y += 24
	# счётчики 88×31
	var c1 := Rect2(p.x + 4, y, 88, 31)
	grad(c1, Color("4a8a3a"), Color("2d5a22"))
	text(c1.position + Vector2(4, 13), "LiveInternet", 9, Color.WHITE, TAHOMA_B)
	text(c1.position + Vector2(4, 26), "314  |  1 220", 9, Color("d8f0c8"), TAHOMA)
	var c2 := Rect2(p.x + 100, y, 88, 31)
	grad(c2, Color("f0f0f0"), Color("cfcfcf"))
	frame(c2, Color("999999"))
	text(c2.position + Vector2(8, 20), "uCoz", 14, Color("c0392b"), TAHOMA_B)
	return y + 40
