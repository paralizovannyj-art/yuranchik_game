## Страница ошибки Chrome 2011: «Веб-страница недоступна» — для всех сайтов, которых в игре нет.
class_name WebError
extends WebPage


func build() -> void:
	title = WebSites.host(url) if WebSites.host(url) != "" else "Веб-страница недоступна"


func paint() -> void:
	var h := WebSites.host(url)
	var x := maxf(40.0, (size.x - 600.0) * 0.5)
	var y := 70.0
	# значок: листок с загнутым углом и грустной рожицей
	var ic := Rect2(x, y, 44, 54)
	draw_colored_polygon(PackedVector2Array([ic.position, Vector2(ic.end.x - 12, ic.position.y), Vector2(ic.end.x, ic.position.y + 12),
			ic.end, Vector2(ic.position.x, ic.end.y)]), Color("f2f2f2"))
	draw_polyline(PackedVector2Array([ic.position, Vector2(ic.end.x - 12, ic.position.y), Vector2(ic.end.x, ic.position.y + 12),
			ic.end, Vector2(ic.position.x, ic.end.y), ic.position]), Color("9a9a9a"), 1.0, true)
	draw_polyline(PackedVector2Array([Vector2(ic.end.x - 12, ic.position.y), Vector2(ic.end.x - 12, ic.position.y + 12),
			Vector2(ic.end.x, ic.position.y + 12)]), Color("9a9a9a"), 1.0, true)
	draw_circle(ic.position + Vector2(15, 24), 2.2, Color("8a8a8a"))
	draw_circle(ic.position + Vector2(29, 24), 2.2, Color("8a8a8a"))
	draw_arc(ic.position + Vector2(22, 42), 7.0, PI * 1.15, PI * 1.85, 10, Color("8a8a8a"), 1.6, true)
	var tx := x + 66
	text(Vector2(tx, y + 18), "Веб-страница недоступна", 20, Color("333333"))
	var msg := "Не удается найти сервер %s, так как не удалось выполнить поиск DNS. DNS — это веб-служба, которая преобразует название сайта в его интернет-адрес. Эта ошибка обычно возникает из-за отсутствия подключения к Интернету или неправильной настройки сети." % h
	var w := minf(520.0, size.x - tx - 30)
	y += 44 + wrap_text(Vector2(tx, y + 46), msg, w, 13, Color("444444"))
	y += 16
	text(Vector2(tx, y + 14), "Рекомендации:", 13, Color("444444"), ARIAL_B)
	y += 22
	for s: String in ["Перезагрузите страницу позже.", "Проверьте подключение к Интернету. Перезагрузите все используемые маршрутизаторы, модемы и другие сетевые устройства.",
			"Проверьте настройки DNS. Если вы не знаете, что это значит, обратитесь к администратору сети."]:
		draw_circle(Vector2(tx + 8, y + 9), 2, Color("666666"))
		y += wrap_text(Vector2(tx + 18, y + 14), s, w - 18, 13, Color("444444")) + 4
	y += 14
	text(Vector2(tx, y + 12), "Ошибка 105 (net::ERR_NAME_NOT_RESOLVED): Не удается преобразовать DNS-адрес сервера.", 11, Color("999999"))
	content_h = y + 40
