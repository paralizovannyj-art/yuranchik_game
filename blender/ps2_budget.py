# Бюджет треугольников персонажей (решение 2026-11-22, .claude/skills/ps2-style/SKILL.md):
#   главный герой ≤ 8 000, остальные персонажи ≤ 5 000, массовка ≤ 2 000.
# Голова, лицо и волосы в лимит НЕ входят — у всех персонажей (решение автора 2026-12-07): их треугольники
# передаются в check() как free и вычитаются.
# Скрипты сборки вызывают check() и кладут результат в info["budget"]; при превышении — громкое предупреждение
# в консоль (сборку не останавливает: решать, резать модель или нет, — человеку).
LIMITS = {"hero": 8000, "character": 5000, "crowd": 2000}


def check(name, tris, role="character", free=0):
    """tris — все треугольники модели, free — голова, лицо и волосы (без лимита)."""
    limit = LIMITS[role]
    counted = tris - free
    ok = counted <= limit
    msg = "%s: %d / %d треугольников без головы и волос (%s; голова+волосы %d — без лимита)" % (
        name, counted, limit, role, free)
    if not ok:
        print("!!! PS2 BUDGET: превышен бюджет — " + msg)
    return {"tris": tris, "counted": counted, "free": free, "limit": limit, "role": role, "ok": ok}
