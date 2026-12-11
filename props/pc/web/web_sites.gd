## Какие сайты есть в «интернете 2011» на компе Юрчика и что находит по ним Google.
## Новый сайт: свой класс-наследник WebPage + строчка в page_for() + его страницы в index().
class_name WebSites

const GOOGLE := ["google.com", "google.com.ua", "google.ru", "google.ua"]
const YOUTUBE := ["youtube.com", "youtu.be"]
const PASKOT := ["paskot.od.ua", "paskot.info"]
const VK := ["vkontakte.ru", "vk.com"]


## Хост без «www.», в нижнем регистре: «http://www.YouTube.com/watch» → «youtube.com».
static func host(url: String) -> String:
	var rest := url.get_slice("://", 1) if url.contains("://") else url
	var h := rest.get_slice("/", 0).get_slice("?", 0).get_slice(":", 0).to_lower()
	return h.trim_prefix("www.")


static func page_for(url: String) -> WebPage:
	var h := host(url)
	if h in GOOGLE:
		return SiteGoogle.new()
	if h in YOUTUBE:
		return SiteYouTube.new()
	if h in PASKOT:
		return SitePaskot.new()
	if h in VK:
		return SiteVK.new()
	return WebError.new()


## Всё, что «проиндексировал» Google: {t — заголовок, u — адрес, s — описание, k — слова для поиска}.
static func index() -> Array:
	var out: Array = []
	out.append_array(SitePaskot.search_index())
	out.append_array(SiteYouTube.search_index())
	out.append_array(SiteVK.search_index())
	return out


## Выдача Google по запросу: сначала свои сайты по совпадению слов, потом «чужие» сайты 2011 года
## (Википедия, Ответы Mail.Ru, ВКонтакте…) — они не открываются, как будто сервер не отвечает.
static func search(q: String, page := 0) -> Array:
	var words := words_of(q)
	var scored: Array = []
	for e: Dictionary in (index() if page == 0 else []):
		var hay: String = (e["t"] + " " + e["s"] + " " + e.get("k", "")).to_lower()
		var score := 0
		for w: String in words:
			if hay.contains(w):
				score += 2 if (e["t"] as String).to_lower().contains(w) else 1
		if score > 0:
			scored.append([score, e])
	scored.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var out: Array = []
	for s: Array in scored:
		out.append(s[1])
	var qq := q.strip_edges()
	var cap := qq.left(1).to_upper() + qq.substr(1)
	var slug := qq.replace(" ", "_")
	var filler := [
		{"t": cap + " — Википедия", "u": "http://ru.wikipedia.org/wiki/" + slug.uri_encode(),
			"s": cap + " — материал из Википедии — свободной энциклопедии. Перейти к: навигация, поиск."},
		{"t": cap + " — Ответы@Mail.Ru", "u": "http://otvet.mail.ru/question/" + str(absi(hash(q)) % 70000000),
			"s": "Вопрос: " + qq + "? Лучший ответ: а ты в гугле поискать не пробовал?"},
		{"t": cap + " | ВКонтакте", "u": "http://vkontakte.ru/search?q=" + qq.uri_encode(),
			"s": "ВКонтакте — универсальное средство для общения и поиска друзей и одноклассников."},
		{"t": cap + " — смотреть онлайн бесплатно", "u": "http://kino-online.ucoz.ru/" + slug.uri_encode(),
			"s": "Смотреть " + qq + " онлайн в хорошем качестве без регистрации и смс."},
		{"t": cap + " — Форум Одессы", "u": "http://forumodua.com/showthread.php?t=" + str(absi(hash(q + "f")) % 900000),
			"s": "Одесский форум. " + cap + ". Страница 1 из 3. Кто знает, подскажите."},
		{"t": cap + " — скачать бесплатно", "u": "http://rutracker.org/forum/tracker.php?nm=" + qq.uri_encode(),
			"s": "Скачать " + qq + " торрент. Раздача, сидов: 14."},
		{"t": cap + " — LiveJournal", "u": "http://" + ["odessa-mama", "kotovsky-live", "zimniy-dnevnik"][absi(hash(q)) % 3] + ".livejournal.com/" + str(absi(hash(q + "lj")) % 90000) + ".html",
			"s": "Запись в дневнике. " + cap + "... Читать дальше. Комментарии (12)."},
		{"t": cap + " — Google Картинки", "u": "http://images.google.com.ua/images?q=" + qq.uri_encode(),
			"s": "Найдено изображений по запросу «" + qq + "»."},
		{"t": cap + " — Одесса — OLX (Сландо)", "u": "http://odessa.olx.com.ua/q-" + slug.uri_encode(),
			"s": cap + " — бесплатные объявления в Одессе. Купить, продать, обменять."},
		{"t": cap + " — Яндекс.Словари", "u": "http://slovari.yandex.ru/" + qq.uri_encode(),
			"s": "Значение слова «" + qq + "» в словарях."},
	]
	var i := page * 3
	while out.size() < 10 and i < page * 3 + filler.size():
		var f: Dictionary = filler[i % filler.size()].duplicate()
		if page > 0:
			f["u"] += "&p=%d" % (page + 1) if (f["u"] as String).contains("?") else "/%d" % (page + 1)
		out.append(f)
		i += 1
	return out


static func words_of(q: String) -> PackedStringArray:
	var out := PackedStringArray()
	for w: String in q.to_lower().replace(",", " ").replace(".", " ").split(" ", false):
		if w.length() >= 3:
			out.append(w.left(maxi(3, w.length() - 2)))   # грубо отрезать окончание: «новости» → «новос»
	return out
