## Свой браузер внутри окна Chrome на компе Юрчика — «интернет декабря 2011»: настоящего интернета нет,
## все сайты нарисованы в игре (props/pc/web/): Google, YouTube и сайт посёлка Паскот. Остальные адреса —
## страница ошибки Chrome. Адресная строка, «Назад», «Вперёд», «Обновить» — в W7Chrome; здесь история,
## «медленная загрузка» 2011 года и прокрутка страницы.
class_name W7Web
extends Control

const HOME := "http://www.google.com.ua/"
const SEARCH := "http://www.google.com.ua/search?hl=ru&q="

var chrome: W7Chrome
var scroll: ScrollContainer
var page: WebPage
var history: PackedStringArray = []
var pos := -1
var _pending := ""                ## адрес, который сейчас «грузится»
var _push := true
var _wait := 0.0


func setup(p_chrome: W7Chrome) -> W7Web:
	chrome = p_chrome
	return self


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_PASS
	clip_contents = true
	scroll = ScrollContainer.new()
	scroll.name = "Scroll"
	scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = false
	add_child(scroll)
	chrome.navigate_requested.connect(open_text)
	chrome.back_requested.connect(back)
	chrome.forward_requested.connect(forward)
	chrome.reload_requested.connect(reload)


func view_h() -> float:
	return scroll.size.y if scroll else size.y


## Текст из адресной строки: похоже на адрес — открыть, иначе — искать в Google.
func open_text(t: String) -> void:
	t = t.strip_edges()
	if t == "":
		return
	var looks_url := t.contains("://") or (not t.contains(" ") and t.contains(".") and not t.ends_with("."))
	if not looks_url:
		open(SEARCH + t.uri_encode())
	elif not t.contains("://"):
		open("http://" + t)
	else:
		open(t)


## Начать «загрузку» адреса. push = false — переход по истории (Назад/Вперёд/Обновить).
func open(url: String, push := true) -> void:
	_pending = url
	_push = push
	# интернет 2011 года: страница открывается не мгновенно
	_wait = randf_range(0.35, 0.9) if WebSites.host(url) != "" else 0.2
	chrome.loading = true
	if not chrome.omnibox.has_focus():
		chrome.omnibox.text = pretty(url)
	chrome.queue_redraw()


func back() -> void:
	if pos > 0:
		pos -= 1
		open(history[pos], false)


func forward() -> void:
	if pos < history.size() - 1:
		pos += 1
		open(history[pos], false)


func reload() -> void:
	if _pending != "":
		_pending = ""                             # «Остановить»
		chrome.loading = false
		_sync()
	elif pos >= 0:
		open(history[pos], false)


func _process(delta: float) -> void:
	if _pending == "":
		return
	_wait -= delta
	if _wait <= 0.0:
		var u := _pending
		_pending = ""
		_show(u)


func _show(url: String) -> void:
	if page:
		page.queue_free()
	page = WebSites.page_for(url)
	page.setup(self, url)
	page.name = "Page"
	scroll.add_child(page)
	scroll.scroll_vertical = 0
	if _push:
		history.resize(pos + 1)
		history.append(url)
		pos = history.size() - 1
	chrome.show_new_tab(false)
	chrome.loading = false
	_sync()


func _sync() -> void:
	chrome.can_back = pos > 0
	chrome.can_forward = pos < history.size() - 1
	if page:
		chrome.set_tab_title(page.title if page.title != "" else pretty(page.url))
		if not chrome.omnibox.has_focus():
			chrome.omnibox.text = pretty(page.url)
	chrome.queue_redraw()


## Chrome 2011 прятал «http://» в адресной строке.
static func pretty(url: String) -> String:
	return url.trim_prefix("http://").uri_decode()
