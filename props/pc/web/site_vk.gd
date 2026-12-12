## ВКонтакте конца 2011 (vkontakte.ru): синяя шапка, меню «Мои …» слева, Tahoma 11, ширина 791 px.
## Юрчик залогинен: «Моя Страница» — его профиль. Есть друзья, стена, фото, аудио, видео, группы,
## новости, сообщения (можно написать — сообщение останется, пока идёт игра), поиск людей.
## Все люди, посты, переписка — условные, автор может менять их в USERS / WALL / DIALOGS / AUDIO ниже.
## Хьюга — собака Юрчика: только на фото, не человек.
class_name SiteVK
extends WebPage

const W := 791.0
const BLUE_BAR := Color("597da3")
const HEAD := Color("45688e")
const LNK := Color("2b587a")
const GR := Color("777777")
const LINE := Color("dae1e8")
const TXT := Color("000000")
const ME := 1

## Люди: id → данные. hue — цвет фона аватарки, hair — волосы.
const USERS := {
	1: {"name": "Юра Юрчик", "first": "Юра", "status": "зима. снег. ничего не хочется", "city": "Одесса",
		"school": "Школа №17 (Одесса) '09", "online": true, "hue": 0.58, "hair": "2a2118", "female": false},
	2: {"name": "Дмитрий Ковальчук", "first": "Дмитрий", "status": "кто со мной в среду на футбол?", "city": "Одесса",
		"school": "Школа №17 (Одесса) '09", "online": true, "hue": 0.05, "hair": "3a2a1a", "female": false},
	3: {"name": "Настя Петренко", "first": "Настя", "status": "♥ всё будет хорошо ♥", "city": "Одесса",
		"school": "Школа №52 (Одесса) '10", "online": false, "last": "заходила сегодня в 21:40", "hue": 0.9, "hair": "6a3a1a", "female": true},
	4: {"name": "Алексей Морозов", "first": "Алексей", "status": "ТАЗЫ РУЛЯТ", "city": "Одесса",
		"school": "Школа №17 (Одесса) '08", "online": false, "last": "заходил вчера в 03:12", "hue": 0.33, "hair": "111111", "female": false},
	5: {"name": "Лена Сидоренко", "first": "Лена", "status": "новый влог на ютубе! смотрим, лайкаем", "city": "Одесса",
		"school": "ОНУ им. Мечникова", "online": true, "hue": 0.75, "hair": "c9a25a", "female": true},
	6: {"name": "Саша Бондаренко", "first": "Саша", "status": "", "city": "Ильичёвск",
		"school": "Школа №17 (Одесса) '09", "online": false, "last": "заходил 11 декабря в 18:05", "hue": 0.12, "hair": "5a3a22", "female": false},
	7: {"name": "Ирина Кравец", "first": "Ирина", "status": "Когда же почистят дворы???", "city": "Одесса",
		"school": "", "online": false, "last": "заходила сегодня в 04:02", "hue": 0.45, "hair": "8a4a2a", "female": true},
}
const FRIENDS := {1: [2, 3, 4, 5, 6, 7], 2: [1, 4, 6, 3], 3: [1, 5, 2], 4: [1, 2, 6], 5: [1, 3], 6: [1, 2, 4], 7: [1]}

## Стена: [автор, дата, текст, вложение {}, комментарии [[автор, текст, дата]]].
## Вложение: {"yt": id ролика} или {"photo": стиль} (snow, dog, city, car, selfie).
const WALL := {
	1: [[1, "сегодня в 23:12", "кто-нибудь знает почему у Восточного моста ночью люди в костюмах стоят? уже второй раз вижу с балкона", {},
			[[2, "я ж тебе говорил. не ходи туда ночью", "сегодня в 23:15"], [7, "Юра, я тоже видела. позвонила в милицию, никого не нашли", "сегодня в 23:31"]]],
		[2, "вчера в 19:02", "С ДНЁМ СНЕГА!!! завтра в школу не идём))) а, мы ж уже не ходим", {}, [[1, "ахах", "вчера в 19:10"]]],
		[1, "12 дек в 17:45", "", {"yt": "kT9snow2011"}, [[3, "краси-и-иво", "12 дек в 18:01"]]],
		[1, "8 дек в 21:30", "Хьюга опять сгрыз тапок. третий за месяц", {"photo": "dog"}, [[5, "какой хороший!!!", "8 дек в 21:44"], [4, "собака умнее тебя)", "8 дек в 22:10"]]],
		[1, "1 дек в 00:02", "зима пришла", {"photo": "snow"}, []]],
	2: [[2, "сегодня в 22:50", "", {"yt": "x1412most0"}, [[4, "фейк", "сегодня в 22:58"], [2, "не фейк. я там был", "сегодня в 23:01"]]],
		[2, "10 дек в 14:20", "продаю зимнюю резину R13, почти новая. пишите в лс", {}, []]],
	3: [[3, "вчера в 20:11", "Не бойся, что не получится. Бойся, что не попробуешь ©", {}, [[5, "♥♥♥", "вчера в 20:30"]]]],
	4: [[4, "13 дек в 18:20", "кто купит девятку? 2000 даю, не больше", {"photo": "car"}, [[2, "тебе девятку продают, а не ты", "13 дек в 18:40"]]]],
	5: [[5, "11 дек в 16:00", "Новый влог! Сессия, зима, всё плохо :(", {"yt": "vlog12zima"}, [[3, "Ленка держись!!", "11 дек в 16:12"]]]],
	6: [],
	7: [[7, "сегодня в 04:02", "Опять этот гул со стороны железки. Третью ночь не сплю.", {}, []]],
}
## Переписка: собеседник → [[кто, время, текст], ...] (старые сверху).
const DIALOGS := {
	2: [[2, "21:10", "ты видел видео на ютубе про мост?"], [1, "21:14", "какое"], [2, "21:15", "14.12 мост ночью. там мужик стоит под фонарём"],
		[1, "21:20", "посмотрел. ну и что, пьяный какой-то"], [2, "23:40", "юра он и сейчас там стоит. я из окна вижу"], [2, "23:41", "ты дома? не выходи сегодня"]],
	3: [[3, "вчера", "привет) как дела?"], [1, "вчера", "норм. снег"], [3, "вчера", "у нас тоже. скучно"]],
	4: [[4, "13 дек", "есть знакомые кто девятку продаёт?"], [1, "13 дек", "нет"]],
	7: [[7, "10 дек", "Юра, это соседка с 5 этажа. У вас тоже воды нет?"], [1, "10 дек", "нет, уже дали"]],
}
const AUDIO := [["Каста", "Вокруг шум", 225], ["Noize MC", "Вселенная бесконечна?", 241], ["Сектор Газа", "Лирика", 236],
		["Rihanna", "We Found Love", 215], ["LMFAO", "Party Rock Anthem", 263], ["Adele", "Rolling in the Deep", 228],
		["Ляпис Трубецкой", "Капитал", 214], ["Баста", "Выпускной (Медлячок)", 247], ["Звери", "Районы-кварталы", 219],
		["Кино", "Звезда по имени Солнце", 225]]
const GROUPS := [["Паскот | посёлок Котовского", "Открытая группа · 3 412 участников", "http://paskot.od.ua/"],
		["Типичная Одесса", "Открытая группа · 58 220 участников", ""], ["MDK", "Открытая группа · 1 204 118 участников", ""],
		["Школа №17 г. Одесса", "Закрытая группа · 611 участников", ""], ["Minecraft Россия", "Открытая группа · 302 554 участника", "http://www.youtube.com/watch?v=mCr4ftD0m1"]]
const PHOTOS := ["snow", "dog", "city", "selfie", "car", "dog", "snow"]
const MENU := [["Моя Страница", "/id1"], ["Мои Друзья", "/friends"], ["Мои Фотографии", "/photos"], ["Мои Видеозаписи", "/video"],
		["Мои Аудиозаписи", "/audio"], ["Мои Сообщения", "/mail"], ["Мои Группы", "/groups"], ["Мои Новости", "/news"],
		["Мои Ответы", "/feed"], ["Мои Настройки", "/settings"]]

static var sent := {}             ## что Юрчик написал в этой игре: собеседник → [[время, текст]]
static var playing := -1          ## какая песня «играет» в аудиозаписях

var _x := 0.0
var msg: LineEdit
var uid := 0                     ## чей профиль / с кем диалог


func build() -> void:
	var p := path()
	if p == "/" or p == "/index.php":
		p = "/id1"
	if p.begins_with("/id"):
		uid = int(p.trim_prefix("/id"))
		title = USERS[uid]["name"] if USERS.has(uid) else "Страница удалена"
	elif p == "/mail" and param("sel") != "":
		uid = int(param("sel"))
		title = "Сообщения — " + (USERS[uid]["name"] if USERS.has(uid) else "?")
		msg = make_input(12, TAHOMA)
		msg.placeholder_text = "Напишите сообщение..."
		msg.text_submitted.connect(_send)
	else:
		title = {"/friends": "Друзья", "/photos": "Фотографии", "/video": "Видеозаписи", "/audio": "Аудиозаписи",
				"/mail": "Сообщения", "/groups": "Группы", "/news": "Новости", "/search": "Поиск"}.get(p, "ВКонтакте")
	if title != "ВКонтакте":
		title += " | ВКонтакте"


static func search_index() -> Array:
	var out: Array = []
	for id: int in USERS:
		var u: Dictionary = USERS[id]
		out.append({"t": u["name"] + " | ВКонтакте", "u": "http://vkontakte.ru/id%d" % id,
				"s": "%s. Город: %s. %s" % [u["name"], u["city"], u["school"]], "k": "вконтакте вк vk контакт"})
	out.append({"t": "ВКонтакте", "u": "http://vkontakte.ru/", "s": "ВКонтакте — универсальное средство для общения и поиска друзей и одноклассников, которым ежедневно пользуются десятки миллионов человек.",
			"k": "вконтакте вк vk контакт социальная сеть"})
	return out


func _send(t: String) -> void:
	t = t.strip_edges()
	if t == "":
		return
	if not sent.has(uid):
		sent[uid] = []
	(sent[uid] as Array).append([W7.now_time(), t])
	msg.text = ""
	queue_redraw()


func action(n: String) -> void:
	if n == "send":
		_send(msg.text)
	elif n.begins_with("play"):
		var i := int(n.trim_prefix("play"))
		playing = -1 if playing == i else i
		queue_redraw()


# ---------- общее ----------

func paint() -> void:
	_x = roundf(maxf(0.0, (size.x - W) * 0.5))
	_header()
	var y0 := _menu()
	var x := _x + 130
	var w := W - 130
	var p := path()
	if p == "/" or p == "/index.php":
		p = "/id1"
	var y: float
	if p.begins_with("/id"):
		y = _profile(x, w)
	elif p == "/friends":
		y = _friends(x, w)
	elif p == "/mail":
		y = _dialog(x, w) if param("sel") != "" else _mail(x, w)
	elif p == "/photos":
		y = _photos(x, w)
	elif p == "/audio":
		y = _audio(x, w)
	elif p == "/video":
		y = _video(x, w)
	elif p == "/groups":
		y = _groups(x, w)
	elif p == "/news":
		y = _news(x, w)
	elif p == "/search":
		y = _search(x, w)
	else:
		y = _closed(x, w)
	content_h = maxf(y, y0) + 40
	# подвал
	var fy := content_h - 26
	draw_line(Vector2(_x + 130, fy), Vector2(_x + W, fy), LINE)
	var dx := _x + 130
	for s: String in ["о сайте", "помощь", "блог", "правила", "реклама", "разработчикам", "вакансии"]:
		dx += link(Vector2(dx, fy + 16), s, "#", 11, LNK, TAHOMA) + 12
	text(Vector2(_x, fy + 16), "ВКонтакте © 2006-2011", 11, GR, TAHOMA, W, HORIZONTAL_ALIGNMENT_RIGHT)


func _header() -> void:
	draw_rect(Rect2(0, 0, size.x, 42), BLUE_BAR)
	draw_line(Vector2(0, 41.5), Vector2(size.x, 41.5), Color("4a6c91"))
	area(Rect2(_x, 4, 120, 34), "/id1")
	# логотип: белая плашка «В» + «Контакте»
	var lr := Rect2(_x + 4, 11, 20, 20)
	W7.fill(get_canvas_item(), lr, 3, [[0.0, "ffffff"], [1.0, "e8eef4"]])
	text(Vector2(_x + 7, 27), "В", 15, BLUE_BAR, TAHOMA_B)
	text(Vector2(_x + 28, 27), "Контакте", 16, Color.WHITE, TAHOMA_B)
	# поиск
	var sr := Rect2(_x + 130, 11, 180, 21)
	draw_rect(sr, Color.WHITE)
	area(sr, "/search")
	draw_arc(sr.position + Vector2(11, 10), 4, 0, TAU, 12, Color("a0b3c8"), 1.5, true)
	draw_line(sr.position + Vector2(14, 13), sr.position + Vector2(18, 17), Color("a0b3c8"), 1.8, true)
	text(sr.position + Vector2(24, 15), "Поиск", 11, Color("a0a0a0"), TAHOMA)
	var tx := _x + W
	for s: Array in [["выйти", "#"], ["помощь", "#"], ["музыка", "/audio"], ["игры", "#"], ["сообщества", "/groups"], ["люди", "/search"]]:
		tx -= font_w(s[0], 11, TAHOMA_B) + 14
		var r := Rect2(tx - 4, 8, font_w(s[0], 11, TAHOMA_B) + 8, 26)
		if area(r, s[1]):
			draw_rect(r, Color("6d8fb3"))
		text(Vector2(tx, 25), s[0], 11, Color.WHITE, TAHOMA_B)


func _menu() -> float:
	var y := 56.0
	var cur := path()
	for m: Array in MENU:
		var r := Rect2(_x, y - 4, 120, 20)
		if area(r, m[1]):
			draw_rect(r, Color("e1e7ed"))
		var label: String = m[0]
		var mw := text(Vector2(_x + 6, y + 10), label, 11, LNK, TAHOMA_B if cur == m[1] else TAHOMA)
		if m[1] == "/mail":
			text(Vector2(_x + 10 + mw, y + 10), "(1)", 11, LNK, TAHOMA_B)
		if m[1] == "/id1":
			text(Vector2(_x + 98, y + 10), "ред.", 10, Color("a0a0a0"), TAHOMA)
		y += 20
	y += 6
	draw_line(Vector2(_x + 6, y), Vector2(_x + 114, y), LINE)
	y += 8
	for s: String in ["Приложения", "Документы"]:
		link(Vector2(_x + 6, y + 10), s, "#", 11, LNK, TAHOMA)
		y += 20
	# напоминание
	y += 8
	var br := Rect2(_x, y, 118, 74)
	draw_rect(br, Color("edf1f5"))
	frame(br, LINE)
	text(Vector2(_x + 8, y + 16), "Напоминание", 11, HEAD, TAHOMA_B)
	text(Vector2(_x + 8, y + 34), "Сегодня день", 11, TXT, TAHOMA)
	text(Vector2(_x + 8, y + 48), "рождения у", 11, TXT, TAHOMA)
	link(Vector2(_x + 8, y + 62), "Саши Бондаренко", "/id6", 11, LNK, TAHOMA_B)
	return y + 80


## Серо-голубая полоса заголовка блока: «Друзья   6 друзей».
func _bar(x: float, y: float, w: float, left: String, right := "", tgt := "") -> float:
	draw_rect(Rect2(x, y, w, 22), Color("e1e7ed"))
	draw_line(Vector2(x, y + 0.5), Vector2(x + w, y + 0.5), Color("c4d1dd"))
	if tgt != "":
		link(Vector2(x + 8, y + 15), left, tgt, 11, HEAD, TAHOMA_B)
	else:
		text(Vector2(x + 8, y + 15), left, 11, HEAD, TAHOMA_B)
	if right != "":
		text(Vector2(x, y + 15), right, 11, Color("8da2b8"), TAHOMA, w - 8, HORIZONTAL_ALIGNMENT_RIGHT)
	return 22.0


## Синяя кнопка ВК 2011.
func vk_button(p: Vector2, s: String, tgt: String, w := 0.0) -> float:
	var bw := w if w > 0.0 else font_w(s, 11, TAHOMA_B) + 32
	var r := Rect2(p, Vector2(bw, 25))
	var hot := area(r, tgt)
	grad(r, Color("7495b8") if hot else Color("6a8cb0"), Color("5b7ea4") if hot else Color("50729a"))
	frame(r, Color("45688e"))
	draw_line(r.position + Vector2(1, 1.5), Vector2(r.end.x - 1, r.position.y + 1.5), Color(1, 1, 1, 0.25))
	text(Vector2(p.x, p.y + 17), s, 11, Color.WHITE, TAHOMA_B, bw, HORIZONTAL_ALIGNMENT_CENTER)
	return bw


func _nm(id: int) -> String:
	return USERS[id]["name"] if USERS.has(id) else "DELETED"


# ---------- рисунки: аватарки и фото ----------

## Аватарка: цветной фон и силуэт (голова, волосы, плечи). У каждого человека своя.
static func ava(ci: CanvasItem, r: Rect2, id: int) -> void:
	var u: Dictionary = USERS.get(id, {})
	var hue: float = u.get("hue", 0.6)
	ci.draw_polygon(PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]),
			PackedColorArray([Color.from_hsv(hue, 0.25, 0.85), Color.from_hsv(hue, 0.25, 0.85), Color.from_hsv(hue, 0.35, 0.55), Color.from_hsv(hue, 0.35, 0.55)]))
	var s := minf(r.size.x, r.size.y)
	var c := Vector2(r.get_center().x, r.position.y + r.size.y * 0.42)
	var hair := Color(u.get("hair", "333333"))
	var skin := Color("e9c4a6")
	# плечи
	var sh := Rect2(r.get_center().x - s * 0.36, c.y + s * 0.22, s * 0.72, r.end.y - c.y - s * 0.22)
	ci.draw_rect(sh, Color.from_hsv(fposmod(hue + 0.5, 1.0), 0.4, 0.35))
	ci.draw_circle(Vector2(sh.position.x + s * 0.12, sh.position.y + s * 0.1), s * 0.12, Color.from_hsv(fposmod(hue + 0.5, 1.0), 0.4, 0.35))
	ci.draw_circle(Vector2(sh.end.x - s * 0.12, sh.position.y + s * 0.1), s * 0.12, Color.from_hsv(fposmod(hue + 0.5, 1.0), 0.4, 0.35))
	ci.draw_rect(Rect2(c.x - s * 0.06, c.y + s * 0.1, s * 0.12, s * 0.14), skin)
	if u.get("female", false):
		ci.draw_rect(Rect2(c.x - s * 0.2, c.y - s * 0.04, s * 0.4, s * 0.32), hair)
	ci.draw_circle(c, s * 0.17, skin)
	ci.draw_circle(c + Vector2(0, -s * 0.06), s * 0.17, hair)
	ci.draw_circle(c + Vector2(0, s * 0.03), s * 0.15, skin)
	ci.draw_circle(c + Vector2(-s * 0.055, s * 0.01), maxf(0.7, s * 0.018), Color("3a2a20"))
	ci.draw_circle(c + Vector2(s * 0.055, s * 0.01), maxf(0.7, s * 0.018), Color("3a2a20"))


## Аватарка и фото — картинками страницы (WebPage.picture): при наведении на ссылки не перерисовываются.
func _ava(r: Rect2, id: int) -> void:
	picture("ava:%d" % id, r, func(ci: CanvasItem, pr: Rect2) -> void: ava(ci, pr, id))


func _photo(r: Rect2, style: String, sd: int) -> void:
	picture("photo:%s:%d" % [style, sd], r, func(ci: CanvasItem, pr: Rect2) -> void: photo(ci, pr, style, sd))


## «Фотография» в рамке r.
static func photo(ci: CanvasItem, r: Rect2, style: String, sd: int) -> void:
	match style:
		"dog":
			# Хьюга на полу в комнате
			ci.draw_rect(r, Color("b89a72"))
			ci.draw_rect(Rect2(r.position + Vector2(0, r.size.y * 0.62), Vector2(r.size.x, r.size.y * 0.38)), Color("7a5a3c"))
			ci.draw_rect(Rect2(r.position + Vector2(r.size.x * 0.6, r.size.y * 0.08), Vector2(r.size.x * 0.32, r.size.y * 0.45)), Color("8a2a34"))
			var h := r.size.y
			var c := r.position + Vector2(r.size.x * 0.45 + float(sd % 5) * r.size.x * 0.01, h * 0.66)
			var fur := Color("e8e2d8")
			var dark := Color("6a4a2a")
			ci.draw_circle(c, h * 0.16, fur)
			ci.draw_circle(c + Vector2(-h * 0.14, h * 0.04), h * 0.13, fur)
			ci.draw_circle(c + Vector2(h * 0.17, -h * 0.13), h * 0.11, fur)
			ci.draw_colored_polygon(PackedVector2Array([c + Vector2(h * 0.1, -h * 0.2), c + Vector2(h * 0.12, -h * 0.33), c + Vector2(h * 0.17, -h * 0.22)]), dark)
			ci.draw_colored_polygon(PackedVector2Array([c + Vector2(h * 0.19, -h * 0.22), c + Vector2(h * 0.25, -h * 0.33), c + Vector2(h * 0.26, -h * 0.18)]), dark)
			ci.draw_circle(c + Vector2(h * 0.22, -h * 0.1), h * 0.025, Color.BLACK)
			ci.draw_circle(c + Vector2(h * 0.14, -h * 0.15), h * 0.015, Color.BLACK)
			ci.draw_circle(c + Vector2(h * 0.21, -h * 0.17), h * 0.015, Color.BLACK)
			ci.draw_rect(Rect2(c + Vector2(-h * 0.35, h * 0.1), Vector2(h * 0.16, h * 0.06)), Color("4a6a9a"))   # тапок
		"selfie":
			ava(ci, r, ME)
		"snow", "city", "car":
			SiteYouTube.paint_video(ci, r, style, 3.0 + float(sd % 7), sd, 0.0)
		_:
			ci.draw_rect(r, Color("cccccc"))
	# лёгкая «мыльница»: светлая рамка внутри
	ci.draw_rect(r.grow(-0.5), Color(1, 1, 1, 0.15), false, 1.0)


# ---------- страницы ----------

func _profile(x: float, w: float) -> float:
	if not USERS.has(uid):
		return _closed(x, w)
	var u: Dictionary = USERS[uid]
	var y := 50.0
	# полоса с именем
	draw_rect(Rect2(x, y, w, 24), Color("edf1f5"))
	text(Vector2(x + 8, y + 16), u["name"], 11, HEAD, TAHOMA_B)
	var on: bool = u["online"]
	text(Vector2(x, y + 16), "Online" if on else u.get("last", ""), 11, Color("8da2b8"), TAHOMA, w - 8, HORIZONTAL_ALIGNMENT_RIGHT)
	y += 34
	# левая колонка
	var lw := 200.0
	var ar := Rect2(x, y, lw, 240)
	_ava(ar, uid)
	var ly := y + 248
	if uid == ME:
		vk_button(Vector2(x, ly), "Редактировать страницу", "#", lw)
	else:
		vk_button(Vector2(x, ly), "Отправить сообщение", "/mail?sel=%d" % uid, lw)
		ly += 31
		link(Vector2(x + 4, ly + 12), "Добавить в друзья" if not (FRIENDS[ME] as Array).has(uid) else "У Вас в друзьях", "#", 11, LNK, TAHOMA)
	ly += 40
	var fr: Array = FRIENDS.get(uid, [])
	ly += _bar(x, ly, lw, "Друзья", "%d %s" % [fr.size(), _plural(fr.size(), "друг", "друга", "друзей")], "/friends" if uid == ME else "") + 8
	for i in mini(6, fr.size()):
		var fid: int = fr[i]
		var cx := x + (i % 3) * 68
		var cy := ly + int(i / 3.0) * 86
		var r := Rect2(cx + 3, cy, 60, 60)
		area(r, "/id%d" % fid)
		_ava(r, fid)
		text(Vector2(cx, cy + 74), USERS[fid]["first"], 11, LNK, TAHOMA, 66, HORIZONTAL_ALIGNMENT_CENTER)
	ly += ceilf(mini(6, fr.size()) / 3.0) * 86 + 6
	var onl: Array = fr.filter(func(f: int) -> bool: return USERS[f]["online"])
	ly += _bar(x, ly, lw, "Друзья онлайн", str(onl.size())) + 8
	for f: int in onl:
		link(Vector2(x + 6, ly + 10), _nm(f), "/id%d" % f, 11, LNK, TAHOMA)
		ly += 18
	# правая колонка
	var rx := x + lw + 15
	var rw := w - lw - 15
	var ry := y
	text(Vector2(rx, ry + 12), u["name"], 13, TXT, TAHOMA_B)
	ry += 20
	var st: String = u["status"]
	if st != "" or uid == ME:
		ry += wrap_text(Vector2(rx, ry + 12), st if st != "" else "изменить статус", rw, 11, Color("333333") if st != "" else GR, TAHOMA, 15) + 4
	draw_line(Vector2(rx, ry + 4), Vector2(rx + rw, ry + 4), LINE)
	ry += 12
	for row: Array in [["Город:", u["city"]], ["Образование:", u["school"]], ["Языки:", "Русский, Українська"]]:
		if row[1] == "":
			continue
		text(Vector2(rx, ry + 12), row[0], 11, GR, TAHOMA)
		link(Vector2(rx + 110, ry + 12), row[1], "/search?q=" + (row[1] as String).uri_encode(), 11, LNK, TAHOMA)
		ry += 18
	link(Vector2(rx + 110, ry + 12), "Показать подробную информацию", "#", 11, LNK, TAHOMA)
	ry += 28
	if uid == ME:
		ry += _bar(rx, ry, rw, "%d фотографий" % PHOTOS.size(), "все", "/photos") + 8
		var pw := (rw - 18) / 4.0
		for i in 4:
			var r2 := Rect2(rx + i * (pw + 6), ry, pw, pw * 0.75)
			area(r2, "/photos")
			_photo(r2, PHOTOS[i], i * 7 + 3)
		ry += pw * 0.75 + 14
	var wall: Array = WALL.get(uid, [])
	ry += _bar(rx, ry, rw, "%d %s" % [wall.size(), _plural(wall.size(), "запись", "записи", "записей")]) + 8
	var ib := Rect2(rx, ry, rw, 28)
	draw_rect(ib, Color.WHITE)
	frame(ib, Color("c0cad5"))
	text(ib.position + Vector2(6, 18), "Что у Вас нового?" if uid == ME else "Написать сообщение...", 11, Color("a0a0a0"), TAHOMA)
	ry += 38
	if wall.is_empty():
		text(Vector2(rx, ry + 14), "На стене пока нет ни одной записи.", 11, GR, TAHOMA, rw, HORIZONTAL_ALIGNMENT_CENTER)
		ry += 30
	for post: Array in wall:
		ry = _post(rx, ry, rw, post)
	return maxf(ly, ry)


## Запись на стене: аватарка, имя, текст, вложение, дата, комментарии.
func _post(x: float, y: float, w: float, post: Array) -> float:
	var a: int = post[0]
	var r := Rect2(x, y, 50, 50)
	area(r, "/id%d" % a)
	_ava(r, a)
	var tx := x + 60
	var tw := w - 60
	link(Vector2(tx, y + 12), _nm(a), "/id%d" % a, 11, LNK, TAHOMA_B)
	var ty := y + 20
	var body: String = post[2]
	if body != "":
		ty += wrap_text(Vector2(tx, ty + 12), body, tw, 11, TXT, TAHOMA, 15) + 4
	var at: Dictionary = post[3]
	if at.has("yt"):
		var v := SiteYouTube.find(at["yt"])
		if not v.is_empty():
			var u: String = "http://www.youtube.com/watch?v=" + v["id"]
			var vr := Rect2(tx, ty + 4, 240, 135)
			area(vr, u)
			SiteYouTube.thumb_pic(self, vr, v, false, true)
			ty += 143
			link(Vector2(tx, ty + 12), v["title"], u, 11, LNK, TAHOMA_B)
			ty += 18
	elif at.has("photo"):
		var pr := Rect2(tx, ty + 4, 200, 150)
		area(pr, "/photos")
		_photo(pr, at["photo"], hash(body))
		ty += 158
	text(Vector2(tx, ty + 12), post[1], 11, Color("999999"), TAHOMA)
	link(Vector2(tx + font_w(post[1], 11, TAHOMA) + 10, ty + 12), "Комментировать", "#", 11, LNK, TAHOMA)
	ty += 20
	for c: Array in post[4]:
		var cid: int = c[0]
		var cy := ty + 4
		draw_line(Vector2(tx, cy - 2), Vector2(tx + tw, cy - 2), Color("edf1f5"))
		var cr := Rect2(tx, cy + 2, 32, 32)
		area(cr, "/id%d" % cid)
		_ava(cr, cid)
		link(Vector2(tx + 40, cy + 13), _nm(cid), "/id%d" % cid, 11, LNK, TAHOMA_B)
		var h := wrap_text(Vector2(tx + 40, cy + 28), c[1], tw - 40, 11, TXT, TAHOMA, 15)
		text(Vector2(tx + 40, cy + 30 + h), c[2], 11, Color("999999"), TAHOMA)
		ty = cy + maxf(40.0, 34 + h)
	ty = maxf(ty, y + 56) + 8
	draw_line(Vector2(x, ty + 0.5), Vector2(x + w, ty + 0.5), LINE)
	return ty + 12


func _friends(x: float, w: float) -> float:
	var y := 50.0
	var fr: Array = FRIENDS[ME]
	y += _bar(x, y, w, "У Вас %d %s" % [fr.size(), _plural(fr.size(), "друг", "друга", "друзей")]) + 10
	for f: int in fr:
		var u: Dictionary = USERS[f]
		var r := Rect2(x, y, 80, 80)
		area(r, "/id%d" % f)
		_ava(r, f)
		link(Vector2(x + 95, y + 14), u["name"], "/id%d" % f, 11, LNK, TAHOMA_B)
		text(Vector2(x + 95, y + 30), u["school"], 11, GR, TAHOMA)
		text(Vector2(x + 95, y + 46), "Online" if u["online"] else "", 11, Color("8da2b8"), TAHOMA)
		var bx := x + w - 170
		link(Vector2(bx, y + 14), "Написать сообщение", "/mail?sel=%d" % f, 11, LNK, TAHOMA)
		link(Vector2(bx, y + 32), "Просмотреть друзей", "/id%d" % f, 11, LNK, TAHOMA)
		link(Vector2(bx, y + 50), "Убрать из друзей", "#", 11, LNK, TAHOMA)
		y += 92
		draw_line(Vector2(x, y - 6.5), Vector2(x + w, y - 6.5), LINE)
	return y


func _mail(x: float, w: float) -> float:
	var y := 50.0
	y += _bar(x, y, w, "Диалоги", "%d %s" % [DIALOGS.size(), _plural(DIALOGS.size(), "диалог", "диалога", "диалогов")]) + 6
	for f: int in DIALOGS:
		var msgs: Array = DIALOGS[f]
		var last: Array = msgs[-1]
		var mine: Array = sent.get(f, [])
		var unread := f == 2 and mine.is_empty()
		var row := Rect2(x, y, w, 62)
		var hot := area(row, "/mail?sel=%d" % f)
		if unread or hot:
			draw_rect(row, Color("edf1f5"))
		_ava(Rect2(x + 6, y + 6, 50, 50), f)
		text(Vector2(x + 66, y + 20), _nm(f), 11, LNK, TAHOMA_B)
		text(Vector2(x + 66, y + 36), "Online" if USERS[f]["online"] else "", 11, Color("8da2b8"), TAHOMA)
		var lt: String = last[2] if mine.is_empty() else mine[-1][1]
		var lw: int = last[0] if mine.is_empty() else ME
		var px := x + 230
		if lw == ME:
			_ava(Rect2(px, y + 12, 26, 26), ME)
			px += 32
		text(Vector2(px, y + 30), lt.left(60), 11, Color("333333"), TAHOMA)
		text(Vector2(x, y + 20), last[1] if mine.is_empty() else mine[-1][0], 11, Color("999999"), TAHOMA, w - 8, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 62
		draw_line(Vector2(x, y + 0.5), Vector2(x + w, y + 0.5), LINE)
	return y + 10


func _dialog(x: float, w: float) -> float:
	var y := 50.0
	var dx := link(Vector2(x + 8, y + 15), "« Все диалоги", "/mail", 11, LNK, TAHOMA)
	text(Vector2(x + dx + 20, y + 15), "Диалог: " + _nm(uid), 11, HEAD, TAHOMA_B)
	y += 30
	var all: Array = (DIALOGS.get(uid, []) as Array).duplicate()
	for m: Array in sent.get(uid, []):
		all.append([ME, m[0], m[1]])
	var prev := -1
	for m: Array in all:
		var who: int = m[0]
		var h := wrap_h(m[2], w - 160, 11, TAHOMA, 15)
		if who != prev:
			y += 8
			var r := Rect2(x, y, 36, 36)
			area(r, "/id%d" % who)
			_ava(r, who)
			link(Vector2(x + 46, y + 12), USERS[who]["first"], "/id%d" % who, 11, LNK, TAHOMA_B)
			y += 16
		text(Vector2(x, y + 11), m[1], 11, Color("999999"), TAHOMA, w - 6, HORIZONTAL_ALIGNMENT_RIGHT)
		wrap_text(Vector2(x + 46, y + 11), m[2], w - 160, 11, TXT, TAHOMA, 15)
		y += maxf(h, 15) + 4
		prev = who
	y += 16
	draw_rect(Rect2(x, y, w, 70), Color("edf1f5"))
	_ava(Rect2(x + 8, y + 10, 36, 36), ME)
	msg.position = Vector2(x + 54, y + 10)
	msg.size = Vector2(w - 160, 26)
	vk_button(Vector2(x + w - 96, y + 10), "Отправить", "#send", 88)
	text(Vector2(x + 54, y + 54), "Enter — отправить", 10, Color("999999"), TAHOMA)
	return y + 80


func _photos(x: float, w: float) -> float:
	var y := 50.0
	y += _bar(x, y, w, "Мои фотографии", "%d фотографий" % PHOTOS.size()) + 10
	var pw := (w - 30) / 4.0
	for i in PHOTOS.size():
		var r := Rect2(x + (i % 4) * (pw + 10), y + int(i / 4.0) * (pw * 0.75 + 12), pw, pw * 0.75)
		area(r, "#")
		_photo(r, PHOTOS[i], i * 7 + 3)
	return y + ceilf(PHOTOS.size() / 4.0) * (pw * 0.75 + 12)


func _audio(x: float, w: float) -> float:
	var y := 50.0
	y += _bar(x, y, w, "Мои аудиозаписи", "%d аудиозаписей" % AUDIO.size()) + 8
	for i in AUDIO.size():
		var a: Array = AUDIO[i]
		var row := Rect2(x, y, w, 26)
		var hot := area(row, "#play%d" % i)
		if hot or playing == i:
			draw_rect(row, Color("edf1f5"))
		# круглая кнопка «играть» ВК 2011
		var c := Vector2(x + 14, y + 13)
		draw_circle(c, 8, Color("6a8cb0"))
		if playing == i:
			draw_rect(Rect2(c + Vector2(-3.5, -4), Vector2(2.5, 8)), Color.WHITE)
			draw_rect(Rect2(c + Vector2(1, -4), Vector2(2.5, 8)), Color.WHITE)
		else:
			draw_colored_polygon(PackedVector2Array([c + Vector2(-2.5, -4), c + Vector2(4, 0), c + Vector2(-2.5, 4)]), Color.WHITE)
		var ax := x + 32
		ax += text(Vector2(ax, y + 17), a[0], 11, LNK, TAHOMA_B)
		text(Vector2(ax, y + 17), " – " + a[1], 11, Color("333333"), TAHOMA)
		text(Vector2(x, y + 17), SiteYouTube.dur(a[2]), 11, Color("999999"), TAHOMA, w - 8, HORIZONTAL_ALIGNMENT_RIGHT)
		y += 26
		if playing == i:
			draw_rect(Rect2(x + 32, y - 4, w - 80, 3), Color("c9d6e4"))
			draw_rect(Rect2(x + 32, y - 4, (w - 80) * 0.3, 3), Color("5b7ea4"))
			y += 4
	return y + 10


func _video(x: float, w: float) -> float:
	var y := 50.0
	var ids := ["kT9snow2011", "x1412most0", "vlog12zima", "QH2-TGUlwu4", "tr0l0l0l0l"]
	y += _bar(x, y, w, "Мои видеозаписи", "%d видеозаписей" % ids.size()) + 10
	for id: String in ids:
		var v := SiteYouTube.find(id)
		var u: String = "http://www.youtube.com/watch?v=" + id
		var r := Rect2(x, y, 160, 90)
		area(r, u)
		SiteYouTube.thumb_pic(self, r, v)
		link(Vector2(x + 172, y + 14), v["title"], u, 11, LNK, TAHOMA_B)
		text(Vector2(x + 172, y + 32), SiteYouTube.views(v["views"]), 11, GR, TAHOMA)
		y += 102
	return y


func _groups(x: float, w: float) -> float:
	var y := 50.0
	y += _bar(x, y, w, "Мои группы", "%d групп" % GROUPS.size()) + 10
	var i := 0
	for g: Array in GROUPS:
		var r := Rect2(x, y, 60, 60)
		var tgt: String = g[2] if g[2] != "" else "#"
		area(r, tgt)
		_group_pic(r, i)
		link(Vector2(x + 72, y + 16), g[0], tgt, 11, LNK, TAHOMA_B)
		text(Vector2(x + 72, y + 34), g[1], 11, GR, TAHOMA)
		y += 72
		draw_line(Vector2(x, y - 6.5), Vector2(x + w, y - 6.5), LINE)
		i += 1
	return y


func _group_pic(r: Rect2, i: int) -> void:
	match i:
		0:
			picture("group:0", r, func(ci: CanvasItem, pr: Rect2) -> void: SiteYouTube.paint_video(ci, pr, "snow", 4.0, 77, 0.0))
		1:
			grad(r, Color("3a7bd5"), Color("1a4a9a"))
			text(r.position + Vector2(0, 38), "ОДС", 16, Color("ffe14a"), TAHOMA_B, r.size.x, HORIZONTAL_ALIGNMENT_CENTER)
		2:
			draw_rect(r, Color("111111"))
			text(r.position + Vector2(0, 38), "MDK", 18, Color.WHITE, TAHOMA_B, r.size.x, HORIZONTAL_ALIGNMENT_CENTER)
		3:
			grad(r, Color("e9e2c8"), Color("b8a878"))
			text(r.position + Vector2(0, 40), "17", 22, Color("5a3a1a"), TAHOMA_B, r.size.x, HORIZONTAL_ALIGNMENT_CENTER)
		_:
			picture("group:game", r, func(ci: CanvasItem, pr: Rect2) -> void: SiteYouTube.paint_video(ci, pr, "game", 10.0, 5, 0.0))


func _news(x: float, w: float) -> float:
	var y := 50.0
	y += _bar(x, y, w, "Новости друзей") + 12
	for f: int in [2, 7, 1, 5, 4, 3]:
		var wall: Array = WALL.get(f, [])
		if not wall.is_empty():
			y = _post(x, y, w, wall[0])
	return y


func _search(x: float, w: float) -> float:
	var q := param("q").strip_edges()
	var y := 50.0
	var found: Array = []
	for id: int in USERS:
		var u: Dictionary = USERS[id]
		var hay: String = (u["name"] + " " + u["city"] + " " + u["school"]).to_lower()
		var ok := q == ""
		for word: String in WebSites.words_of(q):
			if hay.contains(word):
				ok = true
		if ok:
			found.append(id)
	y += _bar(x, y, w, "Поиск людей" + (" — «%s»" % q if q != "" else ""), "Найдено %d %s" % [found.size(), _plural(found.size(), "человек", "человека", "человек")]) + 10
	if found.is_empty():
		text(Vector2(x, y + 20), "Ни одного человека не найдено.", 11, GR, TAHOMA, w, HORIZONTAL_ALIGNMENT_CENTER)
		return y + 40
	for id: int in found:
		var u: Dictionary = USERS[id]
		area(Rect2(x, y, 80, 80), "/id%d" % id)
		_ava(Rect2(x, y, 80, 80), id)
		link(Vector2(x + 95, y + 14), u["name"], "/id%d" % id, 11, LNK, TAHOMA_B)
		text(Vector2(x + 95, y + 30), u["city"], 11, GR, TAHOMA)
		text(Vector2(x + 95, y + 46), u["school"], 11, GR, TAHOMA)
		y += 92
	return y


func _closed(x: float, w: float) -> float:
	var y := 50.0
	y += _bar(x, y, w, "Ошибка") + 20
	text(Vector2(x, y + 14), "Раздел временно недоступен. Попробуйте зайти позже.", 11, TXT, TAHOMA, w, HORIZONTAL_ALIGNMENT_CENTER)
	link(Vector2(x + w * 0.5 - 50, y + 40), "Вернуться на мою страницу", "/id1", 11, LNK, TAHOMA)
	return y + 60


static func _plural(n: int, one: String, few: String, many: String) -> String:
	var m10 := n % 10
	var m100 := n % 100
	if m10 == 1 and m100 != 11:
		return one
	if m10 >= 2 and m10 <= 4 and (m100 < 12 or m100 > 14):
		return few
	return many
