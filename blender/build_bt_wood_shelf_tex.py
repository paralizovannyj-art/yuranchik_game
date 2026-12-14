"""Текстуры полки над стиралкой и вещей на ней (по фото автора 2026-12-14: полка крупно
+ docs/references/bathroom/03_washer_shelf.webp).

Рисуются кодом, как у угловой полки (помощники — из build_bt_corner_shelf_tex.py), с грязью, потёртостями,
каплями и пылью. Пишет в locations/apartment/textures/:
  bt_ws_items.png 512×512 — доска (светлая сосна-ламинат с пятнами), косметичка, тряпка, свеча, коробки,
                   этикетки баллончиков, бутылок и банок, кружки, щётка-массажёр, заколка, сетка ситечка и т. д.
Стекло свечи, бокала и прозрачной бутылки берёт bt_cs_glass.png (общее со стеклом угловой полки).
Прямоугольники регионов — blender/bt_wood_shelf_atlas.json (их читает build_bt_wood_shelf.py).

Запуск обычным Python (нужны Pillow и numpy):
    python blender/build_bt_wood_shelf_tex.py
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXD = os.path.join(ROOT, "locations", "apartment", "textures")
lib = {"__name__": "bt_cs_tex_lib", "__file__": os.path.join(ROOT, "blender", "build_bt_corner_shelf_tex.py")}
exec(open(lib["__file__"], encoding="utf-8").read(), lib)
noise, font, text_lines, barcode, grime, vgrad = (lib[k] for k in ("noise", "font", "text_lines", "barcode", "grime", "vgrad"))
rng = np.random.default_rng(31)
random.seed(31)

SIZES = {                                          # размеры регионов; места раскладывает pack()
    "board_top": (256, 96),
    "board_edge": (256, 16),
    "board_bottom": (256, 32),
    "bag": (128, 64),
    "cloth": (64, 64),
    "kraft": (64, 96),
    "mug_picture": (128, 64),
    "tub": (64, 96),
    "candle_wax": (64, 64),
    "brush_red": (64, 64),
    "jar_lid": (48, 48),
    "jar_label": (80, 24),
    "tin_top": (48, 48),
    "medbox": (96, 64),
    "blister": (32, 32),
    "yellow_bottle": (64, 96),
    "can_black": (48, 128),
    "can_grey": (48, 128),
    "green_label": (64, 32),
    "pen_cup": (96, 32),
    "papers": (64, 64),
    "pack": (64, 48),
    "leopard": (64, 32),
    "strainer": (64, 64),
    "card": (48, 96),
    "sachet": (48, 32),
    "teal_ridges": (64, 32),
    "bulb_label": (64, 16),
    "thread": (64, 16),
}


def pack(sizes, width=512, height=480):
    """Раскладка по рядам: сначала высокие; без пересечений."""
    out, x, y, row = {}, 0, 0, 0
    for n, (w, h) in sorted(sizes.items(), key=lambda kv: (-kv[1][1], -kv[1][0])):
        if x + w > width:
            x, y, row = 0, y + row, 0
        out[n] = (x, y, w, h)
        x += w
        row = max(row, h)
    assert y + row <= height, "атлас переполнен"
    return out


ITEMS = pack(SIZES)
SWATCH = ["white", "black", "grey", "silver", "red", "blue_light", "teal", "orange", "pink", "brown", "dark_grey",
          "kraft_sw", "beige", "wax_red", "green", "white_dirty", "bristle_black", "pencil", "teal_dark", "frost"]
COLORS = [(236, 234, 228), (22, 22, 24), (126, 128, 128), (182, 184, 182), (182, 30, 40), (150, 190, 222),
          (40, 170, 160), (226, 112, 30), (222, 110, 140), (112, 74, 50), (52, 54, 56), (178, 140, 96),
          (214, 200, 170), (150, 26, 30), (40, 120, 70), (206, 204, 194), (26, 24, 24), (196, 150, 96),
          (30, 110, 104), (226, 228, 222)]
for i, n in enumerate(SWATCH):
    ITEMS[n] = (i * 16 % 512, 480 + (i * 16 // 512) * 16, 16, 16)


def plastic(w, h, base, seed, var=0.05):
    a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    a *= (1 - var + 2 * var * noise(h, w, 8, 3, seed))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def board_top():
    """Ламинат «светлая сосна»: продольные волокна, круги от кружек, пятна воды и пыль у стены (верх региона)."""
    w, h = ITEMS["board_top"][2:]
    x = np.arange(w)[None, :]
    y = np.arange(h)[:, None]
    n = noise(h, w, 6, 3, 300)
    grain = 0.5 + 0.5 * np.sin(y * 0.9 + 3.0 * noise(h, w, 24, 2, 301) * 6 + x * 0.02)
    a = np.array((222, 196, 156), np.float32)[None, None] * (0.86 + 0.08 * grain + 0.08 * n)[..., None]
    a *= (1.0 - 0.18 * np.clip(1 - y / 18.0, 0, 1))[..., None]          # пыль и грязь у стены
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    r = random.Random(302)
    for _ in range(9):                                                   # круги от кружек и банок
        cx, cy, rr = r.uniform(10, w - 10), r.uniform(20, h - 10), r.uniform(8, 14)
        d.ellipse((cx - rr, cy - rr * 0.9, cx + rr, cy + rr * 0.9), outline=(176, 148, 110), width=1)
    for _ in range(6):                                                   # тёмные пятна
        cx, cy, rr = r.uniform(0, w), r.uniform(0, h), r.uniform(3, 9)
        d.ellipse((cx - rr, cy - rr * 0.6, cx + rr, cy + rr * 0.6), fill=(190, 160, 120))
    return grime(im, 0.25, 303, spots=30, scratches=20)


def board_edge():
    w, h = ITEMS["board_edge"][2:]
    im = plastic(w, h, (210, 184, 146), 304, 0.06)
    d = ImageDraw.Draw(im)
    for _ in range(12):                                                  # сколы кромки
        x = random.uniform(0, w)
        d.rectangle((x, 0, x + random.uniform(1, 4), random.uniform(1, 4)), fill=(150, 126, 96))
    return grime(im, 0.3, 305)


def board_bottom():
    """Низ — некрашеная ДСП: серо-бежевая крошка."""
    w, h = ITEMS["board_bottom"][2:]
    a = np.ones((h, w, 3), np.float32) * np.array((184, 164, 130), np.float32)
    a *= (0.8 + 0.4 * rng.random((h, w)))[..., None] ** 0.6
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def bag():
    """Чёрная нейлоновая косметичка: лёгкая ткань в клетку-рипстоп, молния по верху, пыль."""
    w, h = ITEMS["bag"][2:]
    im = plastic(w, h, (30, 30, 32), 306, 0.15)
    d = ImageDraw.Draw(im)
    for x in range(0, w, 6):
        d.line((x, 0, x, h), fill=(36, 36, 38))
    for y in range(0, h, 6):
        d.line((0, y, w, y), fill=(36, 36, 38))
    d.rectangle((0, 2, w, 7), fill=(18, 18, 18))
    for x in range(0, w, 3):
        d.point((x, 4), fill=(80, 80, 80))
    return grime(im, 0.1, 307, spots=12)


def cloth():
    w, h = ITEMS["cloth"][2:]
    a = np.ones((h, w, 3), np.float32) * np.array((96, 98, 100), np.float32)
    knit = 0.92 + 0.08 * np.sin(np.arange(w)[None, :] * 2.2) * np.sin(np.arange(h)[:, None] * 1.6)
    a *= (knit * (0.85 + 0.3 * noise(h, w, 10, 3, 308)))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def kraft():
    """Крафтовая коробка: бурый картон, надпись, снизу белая полоса."""
    w, h = ITEMS["kraft"][2:]
    im = plastic(w, h, (184, 146, 102), 309, 0.06)
    d = ImageDraw.Draw(im)
    d.text((6, 24), "sedavanah", font=font("arial.ttf", 9), fill=(70, 50, 36))
    d.line((10, 37, 54, 37), fill=(110, 84, 60))
    d.rectangle((0, 70, w, h), fill=(232, 230, 222))
    text_lines(d, (6, 76, w - 6, h - 4), (150, 150, 150), 4, 310, h=1)
    return grime(im, 0.3, 311, spots=8, scratches=6)


def mug_picture():
    """Жёлтая кружка: синие фигурки, чёрные точки по краю, красное сердце (u — вокруг)."""
    w, h = ITEMS["mug_picture"][2:]
    im = Image.new("RGB", (w, h), (230, 196, 40))
    d = ImageDraw.Draw(im)
    for x in range(2, w, 6):
        d.ellipse((x, 6, x + 3, 9), fill=(30, 24, 20))
    for k in range(3):                                                    # синие фигуры-«кувшины»
        x = 10 + k * 40
        d.polygon([(x, h - 6), (x + 10, 22), (x + 20, h - 6)], fill=(40, 70, 170))
        d.ellipse((x + 6, 16, x + 14, 26), fill=(40, 70, 170))
        for j in range(4):
            d.line((x + 10, 22, x + 4 + j * 4, 12), fill=(140, 90, 40))
    d.ellipse((96, 20, 118, 44), fill=(200, 36, 40))                     # сердце
    d.polygon([(96, 34), (107, 54), (118, 34)], fill=(200, 36, 40))
    d.ellipse((60, 30, 74, 44), fill=(40, 40, 36))                        # «лев»
    return grime(im, 0.2, 312, spots=6)


def tub():
    """Белая банка Farmona: синий квадрат, надпись."""
    w, h = ITEMS["tub"][2:]
    im = plastic(w, h, (236, 236, 230), 313, 0.03)
    d = ImageDraw.Draw(im)
    d.rectangle((20, 34, 46, 74), fill=(30, 74, 180))
    d.text((18, 20), "Farmona", font=font("arialbd.ttf", 8), fill=(40, 60, 120))
    text_lines(d, (4, 30, 16, 80), (150, 150, 150), 12, 314, h=1)
    return grime(im, 0.25, 315, spots=10, light=True)


def candle_wax():
    w, h = ITEMS["candle_wax"][2:]
    a = np.ones((h, w, 3), np.float32) * np.array((150, 28, 34), np.float32)
    a *= (0.75 + 0.4 * noise(h, w, 6, 3, 316))[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.ellipse((26, 26, 38, 38), fill=(60, 16, 18))                        # ямка от фитиля
    d.line((32, 32, 33, 27), fill=(20, 20, 20), width=2)
    return im


def brush_red():
    """Красная резиновая щётка-массажёр: шипики рядами."""
    w, h = ITEMS["brush_red"][2:]
    im = Image.new("RGB", (w, h), (170, 34, 46))
    d = ImageDraw.Draw(im)
    for yy in range(3, h, 6):
        for xx in range(3 + (yy // 6 % 2) * 3, w, 6):
            d.ellipse((xx - 2, yy - 2, xx + 2, yy + 2), fill=(206, 60, 72))
            d.point((xx + 1, yy + 1), fill=(120, 20, 30))
    return grime(im, 0.3, 317, spots=10)


def jar_lid():
    w, h = ITEMS["jar_lid"][2:]
    im = Image.new("RGB", (w, h), (238, 238, 234))
    d = ImageDraw.Draw(im)
    d.ellipse((6, 10, 42, 38), fill=(120, 170, 220))
    d.ellipse((17, 12, 31, 26), fill=(236, 200, 170))                     # лицо
    d.rectangle((15, 8, 33, 13), fill=(240, 240, 240))                    # колпак повара
    d.rectangle((16, 26, 32, 36), fill=(200, 60, 60))
    return grime(im, 0.2, 318, spots=4, light=True)


def jar_label():
    w, h = ITEMS["jar_label"][2:]
    im = plastic(w, h, (236, 236, 232), 319, 0.03)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 6, 14, 18), fill=(100, 160, 200))
    text_lines(d, (18, 4, w - 4, h - 4), (110, 120, 130), 4, 320, h=1)
    return grime(im, 0.25, 321, light=True)


def tin_top():
    w, h = ITEMS["tin_top"][2:]
    im = plastic(w, h, (108, 72, 48), 322, 0.1)
    ImageDraw.Draw(im).ellipse((3, 3, 45, 45), outline=(130, 92, 64), width=2)
    return grime(im, 0.25, 323, spots=4, scratches=6)


def medbox():
    """Белая коробка таблеток: текст, штрихкод, синяя полоса."""
    w, h = ITEMS["medbox"][2:]
    im = plastic(w, h, (240, 240, 236), 324, 0.02)
    d = ImageDraw.Draw(im)
    text_lines(d, (4, 4, w - 4, 40), (90, 90, 96), 10, 325, h=1)
    d.rectangle((4, 44, w - 4, 48), fill=(60, 90, 170))
    barcode(d, 8, 50, 30, 10, 326)
    return grime(im, 0.25, 327, spots=6, light=True)


def blister():
    w, h = ITEMS["blister"][2:]
    a = np.ones((h, w, 3), np.float32) * np.array((150, 130, 170), np.float32)
    a *= (0.7 + 0.5 * noise(h, w, 4, 2, 328))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def yellow_bottle():
    w, h = ITEMS["yellow_bottle"][2:]
    im = vgrad(w, h, (226, 222, 170), (214, 210, 150))
    d = ImageDraw.Draw(im)
    d.ellipse((12, 30, 40, 70), fill=(196, 206, 120))
    d.text((8, 14), "fresh", font=font("arialbd.ttf", 9), fill=(110, 130, 60))
    text_lines(d, (w // 2 + 4, 20, w - 4, 80), (130, 130, 100), 12, 329, h=1)
    return grime(im, 0.2, 330, spots=8, light=True)


def can_label(name, base, ink, title, seed):
    w, h = ITEMS[name][2:]
    a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    a *= (0.92 + 0.16 * rng.random((h, w)))[..., None] ** 0.5
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    t = Image.new("RGBA", (90, 14), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((2, 0), title, font=font("arialbd.ttf", 11), fill=ink + (255,))
    t = t.rotate(90, expand=True)
    im.paste(t, (w // 4 - 7, 24), t)
    text_lines(d, (w // 2 + 4, 20, w - 4, 110), tuple(int(c * 0.6 + 50) for c in base), 26, seed, h=1)
    return grime(im, 0.15, seed + 1, bottom=0.2, spots=8, scratches=10)


def green_label():
    w, h = ITEMS["green_label"][2:]
    im = plastic(w, h, (236, 240, 230), 331, 0.03)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 10), fill=(60, 130, 60))
    d.ellipse((20, 13, 44, 30), fill=(110, 170, 80))
    return grime(im, 0.25, 332, light=True)


def pen_cup():
    w, h = ITEMS["pen_cup"][2:]
    im = plastic(w, h, (226, 112, 30), 333, 0.06)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 20, w, 26), fill=(30, 26, 24))
    d.rectangle((0, 0, w, 3), fill=(240, 150, 70))
    return grime(im, 0.3, 334, spots=6, scratches=8)


def papers():
    w, h = ITEMS["papers"][2:]
    im = plastic(w, h, (236, 236, 230), 335, 0.03)
    d = ImageDraw.Draw(im)
    text_lines(d, (6, 6, w - 6, 40), (120, 120, 120), 8, 336, h=1)
    d.rectangle((40, 44, 58, 56), fill=(160, 160, 160))
    return grime(im, 0.25, 337, light=True)


def pack():
    """Прозрачный пакетик с бело-голубыми штучками."""
    w, h = ITEMS["pack"][2:]
    im = Image.new("RGB", (w, h), (200, 214, 226))
    d = ImageDraw.Draw(im)
    for k in range(10):
        x, y = 4 + (k % 5) * 12, 6 + (k // 5) * 20
        d.rectangle((x, y, x + 9, y + 14), fill=(70, 130, 200))
        d.rectangle((x + 2, y + 2, x + 7, y + 6), fill=(236, 240, 244))
    d.rectangle((0, h - 10, w, h), fill=(80, 100, 170))
    return grime(im, 0.15, 338, light=True)


def leopard():
    w, h = ITEMS["leopard"][2:]
    im = Image.new("RGB", (w, h), (214, 190, 150))
    d = ImageDraw.Draw(im)
    r = random.Random(339)
    for _ in range(30):
        x, y = r.uniform(0, w), r.uniform(0, h)
        d.ellipse((x - 2, y - 1.5, x + 2, y + 1.5), fill=(40, 28, 20))
    return grime(im, 0.2, 340)


def strainer():
    w, h = ITEMS["strainer"][2:]
    im = plastic(w, h, (182, 184, 182), 341, 0.05)
    d = ImageDraw.Draw(im)
    for yy in range(4, h, 5):
        for xx in range(4 + (yy // 5 % 2) * 2, w, 5):
            if (xx - 32) ** 2 + (yy - 32) ** 2 < 27 ** 2:
                d.ellipse((xx - 1, yy - 1, xx + 1, yy + 1), fill=(60, 62, 60))
    return grime(im, 0.2, 342, spots=6)


def card():
    w, h = ITEMS["card"][2:]
    im = plastic(w, h, (226, 222, 210), 343, 0.04)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 8, h), fill=(200, 60, 40))
    text_lines(d, (12, 6, w - 4, h - 6), (110, 100, 90), 20, 344, h=1)
    return grime(im, 0.3, 345)


def sachet():
    w, h = ITEMS["sachet"][2:]
    im = plastic(w, h, (220, 220, 228), 346, 0.05)
    d = ImageDraw.Draw(im)
    d.rectangle((4, 8, w - 4, 20), fill=(120, 90, 160))
    return grime(im, 0.2, 347)


def teal_ridges():
    w, h = ITEMS["teal_ridges"][2:]
    im = plastic(w, h, (40, 170, 160), 348, 0.04)
    d = ImageDraw.Draw(im)
    for y in range(3, h, 6):
        d.line((0, y, w, y), fill=(26, 120, 114), width=2)
    return grime(im, 0.2, 349, spots=4)


def bulb_label():
    w, h = ITEMS["bulb_label"][2:]
    im = plastic(w, h, (236, 236, 232), 350, 0.02)
    text_lines(ImageDraw.Draw(im), (4, 4, w - 4, h - 4), (120, 120, 120), 2, 351, h=1)
    return im


def thread():
    """Резьба цоколя: светлые и тёмные косые полосы."""
    w, h = ITEMS["thread"][2:]
    a = np.zeros((h, w, 3), np.float32)
    x = np.arange(w)[None, :]
    y = np.arange(h)[:, None]
    s = 0.5 + 0.5 * np.sin((x * 0.25 + y * 0.8))
    a[:] = (120 + 90 * s)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def check():
    boxes = list(ITEMS.items())
    for i, (a, (ax, ay, aw, ah)) in enumerate(boxes):
        assert ax + aw <= 512 and ay + ah <= 512, a
        for b, (bx, by, bw, bh) in boxes[i + 1:]:
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                raise ValueError(f"регионы {a} и {b} пересекаются")


def main():
    check()
    atlas = Image.new("RGB", (512, 512), (128, 128, 128))
    put = lambda n, im: atlas.paste(im.resize(ITEMS[n][2:]) if im.size != tuple(ITEMS[n][2:]) else im, ITEMS[n][:2])
    for n, fn in [("board_top", board_top), ("board_edge", board_edge), ("board_bottom", board_bottom), ("bag", bag),
                  ("cloth", cloth), ("kraft", kraft), ("mug_picture", mug_picture), ("tub", tub),
                  ("candle_wax", candle_wax), ("brush_red", brush_red), ("jar_lid", jar_lid), ("jar_label", jar_label),
                  ("tin_top", tin_top), ("medbox", medbox), ("blister", blister), ("yellow_bottle", yellow_bottle),
                  ("green_label", green_label), ("pen_cup", pen_cup), ("papers", papers), ("pack", pack),
                  ("leopard", leopard), ("strainer", strainer), ("card", card), ("sachet", sachet),
                  ("teal_ridges", teal_ridges), ("bulb_label", bulb_label), ("thread", thread)]:
        put(n, fn())
    put("can_black", can_label("can_black", (26, 26, 28), (236, 236, 236), "Gillette", 352))
    put("can_grey", can_label("can_grey", (150, 152, 154), (40, 40, 44), "DRY", 354))
    for n, c in zip(SWATCH, COLORS):
        a = np.ones((16, 16, 3), np.float32) * np.array(c, np.float32) * (0.94 + 0.12 * rng.random((16, 16)))[..., None]
        put(n, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    atlas.save(os.path.join(TEXD, "bt_ws_items.png"))
    json.dump({"items": {"size": 512, "regions": ITEMS}}, open(os.path.join(ROOT, "blender", "bt_wood_shelf_atlas.json"), "w",
                                                               encoding="utf-8"), indent=1)
    print("ok")


if __name__ == "__main__":
    main()
