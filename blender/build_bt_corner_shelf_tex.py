"""Текстуры угловой полки над ванной и вещей на ней (по фото автора 2026-12-14, полка крупно с трёх сторон).

Рисуются кодом (как bt_smalls — решение автора 2026-12-09: без вырезок из фото), с грязью, потёртостями,
известковым налётом и следами воды. Пишет в locations/apartment/textures/:
  bt_cs_items.png  512×512 — этикетки баллончиков и бутылок, тюбики, миска, бумажки, игрушка, цвета крышек;
  bt_cs_chrome.png 128×128 — хром стойки: полосы отражений, пятна от воды, налёт у стыков;
  bt_cs_glass.png  256×256 RGBA — стекло полки сверху: прозрачное, с налётом, разводами и пылью;
  bt_cs_net.png    256×256 RGBA — вязаная сетка-мочалка: нитки и дырки (прозрачность).
Прямоугольники регионов — blender/bt_corner_shelf_atlas.json (их читает build_bt_corner_shelf.py).

Запуск обычным Python (нужны Pillow и numpy):
    python blender/build_bt_corner_shelf_tex.py
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXD = os.path.join(ROOT, "locations", "apartment", "textures")
FONTS = r"C:\Windows\Fonts"
rng = np.random.default_rng(14)
random.seed(14)

# ---------------------------------------------------------------- регионы атласа вещей (x, y, w, h в пикселях)
ITEMS = {
    # ряд A — этикетки по кругу (u — вокруг, v — снизу вверх)
    "can_red": (0, 0, 80, 192), "can_plum": (80, 0, 80, 192), "can_gold": (160, 0, 80, 192),
    "can_black": (240, 0, 80, 192), "can_gel": (320, 0, 80, 192), "bottle_white": (400, 0, 96, 192),
    # ряд B
    "bottle_navy": (0, 192, 96, 160), "pump": (96, 192, 96, 160), "tube_white": (192, 192, 112, 160),
    "tube_teal": (304, 192, 96, 160), "wrapper": (400, 192, 112, 80), "leaflet": (400, 272, 112, 80),
    # ряд C
    "bowl_out": (0, 352, 160, 48), "bowl_in": (0, 400, 160, 48), "bowl_bottom": (160, 352, 96, 96),
    "roll": (256, 352, 96, 64), "cloth_blue": (256, 416, 96, 64), "toy": (352, 352, 96, 96),
    "stick": (448, 352, 64, 16), "soap": (448, 368, 64, 32), "cap_dark_top": (448, 400, 32, 32),
    "can_bottom": (480, 400, 32, 32), "pump_collar": (448, 432, 64, 32), "crimp": (448, 464, 64, 16),
    "cap_gold_side": (160, 448, 96, 32), "cap_dark_side": (160, 480, 96, 32),
}
SWATCH = ["cap_dark", "cap_gold", "white", "black", "red_cap", "grey", "navy_cap", "metal", "pink", "cord",
          "beige", "clear"]
for i, n in enumerate(SWATCH):
    ITEMS[n] = (496, i * 16, 16, 16)


def noise(h, w, scale, octaves=4, seed=0):
    """Плавный шум 0..1 (сумма октав с билинейным увеличением)."""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(1, int(scale / (2 ** o)))
        g = r.random((h // s + 2, w // s + 2))
        im = Image.fromarray((g * 255).astype(np.uint8)).resize(((w // s + 2) * s, (h // s + 2) * s), Image.BILINEAR)
        out += amp * (np.asarray(im)[:h, :w] / 255.0)
        tot += amp
        amp *= 0.5
    return out / tot


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def text_lines(d, box, col, rows, seed, h=2, gap=2):
    """Мелкий нечитаемый текст: строки «слов» разной длины."""
    r = random.Random(seed)
    x0, y0, x1, y1 = box
    y = y0
    for _ in range(rows):
        if y + h > y1:
            break
        x = x0
        end = x1 - r.randint(0, (x1 - x0) // 3)
        while x < end:
            wl = r.randint(3, 11)
            d.rectangle((x, y, min(x + wl, end), y + h - 1), fill=col)
            x += wl + r.randint(2, 3)
        y += h + gap


def barcode(d, x, y, w, h, seed):
    r = random.Random(seed)
    d.rectangle((x - 2, y - 2, x + w + 2, y + h + 4), fill=(238, 238, 232))
    xx = x
    while xx < x + w:
        bw = r.choice((1, 1, 1, 2))
        if r.random() < 0.55:
            d.rectangle((xx, y, xx + bw - 1, y + h), fill=(25, 25, 25))
        xx += bw
    text_lines(d, (x, y + h + 1, x + w, y + h + 3), (60, 60, 60), 1, seed + 1, h=1)


def grime(img, amount=0.25, seed=0, bottom=0.0, spots=0, scratches=0, light=False):
    """Грязь поверх готовой этикетки: пятна, потемнение снизу (там стоит вода), точки налёта, царапины."""
    a = np.asarray(img).astype(np.float32)
    h, w = a.shape[:2]
    n = noise(h, w, 10, 3, seed)
    if light:                                                       # светлый пластик: грязь слабее и мельче
        amount *= 0.45
    dark = 1.0 - amount * np.clip(n - 0.5, 0, 1) * 1.4
    if bottom:
        yy = np.linspace(0, 1, h)[:, None]                         # 0 — верх, 1 — низ
        dark *= 1.0 - bottom * np.clip((yy - 0.82) / 0.18, 0, 1) ** 1.5
    a[..., :3] *= dark[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    r = random.Random(seed)
    for _ in range(spots):                                          # высохшие капли
        x, y, rr = r.uniform(0, w), r.uniform(h * 0.3, h), r.uniform(0.6, 1.8)
        c = (205, 205, 196) if light else (150, 150, 140)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=c)
    for _ in range(scratches):                                      # царапины по краске
        x, y = r.uniform(0, w), r.uniform(0, h)
        dx, dy = r.uniform(-5, 5), r.uniform(-2, 2)
        d.line((x, y, x + dx, y + dy), fill=(200, 196, 186), width=1)
    return out


def vgrad(w, h, top, bot):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top, np.float32)[None, None] * (1 - t) + np.array(bot, np.float32)[None, None] * t
    return Image.fromarray(np.repeat(a, w, axis=1).astype(np.uint8))


def metallic_paint(w, h, base, seed):
    """Металлизированная краска баллончика: мелкие искры и лёгкие вертикальные полосы проката."""
    a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    sp = rng.random((h, w))
    a *= (0.92 + 0.16 * sp)[..., None] ** 0.5
    stripes = noise(1, w, 6, 2, seed)[0]
    a *= (0.94 + 0.12 * stripes)[None, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- этикетки
def can_label(w, h, base, accent, title, seed, diamond=True, script=None, band=True):
    """Баллончик лака/спрея: металлик, тонкие полосы, ромбик-логотип, название по вертикали."""
    im = metallic_paint(w, h, base, seed)
    d = ImageDraw.Draw(im)
    cx = w // 2
    if band:
        for yy in (int(h * 0.30), int(h * 0.33), int(h * 0.80)):
            d.line((0, yy, w, yy), fill=accent, width=1)
    if title:                                                       # название вертикально, читается снизу вверх
        f = font("arialbd.ttf", 11)
        tw = int(d.textlength(title, font=f)) + 4
        t = Image.new("RGBA", (tw, 14), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((2, 0), title, font=f, fill=accent + (255,))
        t = t.rotate(90, expand=True)
        im.paste(t, (cx - 14, int(h * 0.36)), t)
        f2 = font("arial.ttf", 7)
        s = Image.new("RGBA", (tw, 10), (0, 0, 0, 0))
        ImageDraw.Draw(s).text((2, 0), "volume & care", font=f2, fill=accent + (200,))
        s = s.rotate(90, expand=True)
        im.paste(s, (cx + 2, int(h * 0.40)), s)
    if script:
        f = font("segoeprb.ttf", 14)
        t = Image.new("RGBA", (120, 22), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((2, 0), script, font=f, fill=(245, 240, 235, 255))
        t = t.rotate(90, expand=True)
        im.paste(t, (cx - 10, int(h * 0.18)), t)
    if diamond:                                                     # белый ромбик в нижней трети
        y = int(h * 0.70)
        d.polygon([(cx, y - 6), (cx + 6, y), (cx, y + 6), (cx - 6, y)], fill=(240, 236, 230))
        d.polygon([(cx, y - 3), (cx + 3, y), (cx, y + 3), (cx - 3, y)], fill=base)
    # задняя сторона (края развёртки): состав мелким текстом, штрихкод
    text_lines(d, (2, int(h * 0.2), 14, int(h * 0.85)), tuple(int(c * 0.75 + 45) for c in base), 40, seed, h=1, gap=2)
    text_lines(d, (w - 14, int(h * 0.2), w - 2, int(h * 0.85)), tuple(int(c * 0.75 + 45) for c in base), 40, seed + 3,
               h=1, gap=2)
    # верх развёртки (плечо) — край темнее, у дна — блестящий закатанный край
    d.rectangle((0, h - 4, w, h), fill=(150, 150, 150))
    return grime(im, 0.18, seed, bottom=0.25, spots=10, scratches=14)


def bottle_white():
    w, h = ITEMS["bottle_white"][2:]
    im = vgrad(w, h, (236, 233, 226), (226, 222, 214))
    d = ImageDraw.Draw(im)
    cx = w * 3 // 4                                                 # перед — u 0.5…1 (бутылка повёрнута)
    cx = w // 2
    d.rectangle((cx - 22, 40, cx + 22, 150), fill=(242, 238, 230))
    d.rectangle((cx - 22, 52, cx + 22, 58), fill=(196, 150, 96))
    f = font("arialbd.ttf", 10)
    d.text((cx - 20, 62), "REPAIR", font=f, fill=(150, 110, 70))
    d.text((cx - 18, 74), "& CARE", font=font("arial.ttf", 8), fill=(150, 110, 70))
    for k in range(3):                                               # «золотые» капли на этикетке
        d.ellipse((cx - 14 + 10 * k, 98, cx - 6 + 10 * k, 112), fill=(212, 170, 104))
    text_lines(d, (cx - 20, 120, cx + 20, 146), (150, 140, 130), 6, 7)
    text_lines(d, (4, 40, 28, 140), (140, 140, 140), 26, 8, h=1)
    barcode(d, w - 30, 120, 22, 14, 9)
    return grime(im, 0.22, 11, bottom=0.35, spots=14, light=True)


def bottle_navy():
    w, h = ITEMS["bottle_navy"][2:]
    im = vgrad(w, h, (22, 26, 44), (18, 22, 38))
    d = ImageDraw.Draw(im)
    cx = w // 2
    d.rectangle((cx - 26, 30, cx + 26, 132), fill=(232, 182, 34))   # жёлтая этикетка спереди
    d.rectangle((cx - 26, 30, cx + 26, 36), fill=(30, 30, 30))
    f = font("arialbd.ttf", 9)
    d.text((cx - 24, 40), "PROFESSIONAL", font=font("arialbd.ttf", 7), fill=(30, 24, 20))
    text_lines(d, (cx - 23, 52, cx + 23, 112), (40, 30, 20), 14, 21, h=1, gap=2)
    barcode(d, cx - 8, 114, 26, 10, 22)
    d.rectangle((2, 40, 22, 120), fill=(232, 182, 34))               # задняя этикетка (края развёртки)
    d.rectangle((w - 22, 40, w - 2, 120), fill=(232, 182, 34))
    text_lines(d, (3, 44, 21, 116), (50, 40, 20), 20, 23, h=1)
    text_lines(d, (w - 21, 44, w - 3, 116), (50, 40, 20), 20, 24, h=1)
    return grime(im, 0.15, 25, bottom=0.2, spots=18, light=True)


def pump_label():
    w, h = ITEMS["pump"][2:]
    im = vgrad(w, h, (228, 230, 226), (214, 216, 210))             # мутный белый пластик
    d = ImageDraw.Draw(im)
    cx = w // 2
    d.rectangle((cx - 28, 20, cx + 28, 112), fill=(246, 244, 240))
    d.rectangle((cx - 28, 70, cx + 28, 92), fill=(232, 120, 104))   # лососевая полоса
    d.rectangle((cx - 28, 50, cx + 28, 62), fill=(38, 160, 150))    # бирюзовая полоса
    d.text((cx - 22, 74), "SENSITIVE", font=font("arialbd.ttf", 8), fill=(250, 244, 240))
    d.text((cx - 18, 51), "gentle", font=font("arial.ttf", 8), fill=(240, 250, 248))
    text_lines(d, (cx - 24, 26, cx + 24, 46), (110, 110, 110), 5, 31, h=1)
    text_lines(d, (cx - 24, 96, cx + 24, 110), (120, 120, 120), 4, 32, h=1)
    d.line((0, 130, w, 130), fill=(190, 192, 186))                  # уровень мыла внутри
    return grime(im, 0.2, 33, bottom=0.3, spots=12, light=True)


def tube_label(name, panel=None, seed=40):
    w, h = ITEMS[name][2:]
    im = vgrad(w, h, (238, 238, 234), (228, 228, 222))
    d = ImageDraw.Draw(im)
    if panel:
        d.rectangle((0, 70, w, 128), fill=panel)
        d.rectangle((0, 70, w, 72), fill=(30, 90, 120))
    # перед (u 0…0.5) и зад (0.5…1): текст мелко, штрихкод сзади, «ступеньки» от выдавливания
    text_lines(d, (6, 16, w // 2 - 6, 64), (120, 120, 120), 14, seed, h=1)
    d.text((8, 4), "HYDRA", font=font("arialbd.ttf", 9), fill=(90, 100, 110))
    text_lines(d, (w // 2 + 6, 16, w - 6, 96), (110, 110, 110), 22, seed + 1, h=1)
    barcode(d, w // 2 + 8, 104, 30, 14, seed + 2)
    for k in range(5):                                               # складки-заломы смятого тюбика
        y = 20 + k * 22 + random.randint(-4, 4)
        d.line((0, y, w, y + random.randint(-3, 3)), fill=(205, 205, 200))
    return grime(im, 0.2, seed + 3, bottom=0.0, spots=8, light=True)


def bowl(name):
    w, h = ITEMS[name][2:]
    a = np.ones((h, w, 3), np.float32) * np.array((240, 240, 236), np.float32)
    n = noise(h, w, 8, 3, 50 + len(name))
    a *= (0.94 + 0.06 * n)[..., None]
    if name != "bowl_out":                                           # мыльный налёт и серые потёки внутри
        n2 = noise(h, w, 8, 3, 51)
        a = a * (1 - 0.25 * np.clip(n2 - 0.5, 0, 1)[..., None] * 2) + np.array((40, 36, 20)) * 0.0
        a[..., 1] *= 1 + 0.03 * n2
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return grime(im, 0.35, 52, spots=30, light=True)


def toy():
    """Розовая звезда-игрушка: лицо и шорты спереди (вид спереди, по фото — как Патрик)."""
    w, h = ITEMS["toy"][2:]
    im = Image.new("RGB", (w, h), (236, 120, 142))
    d = ImageDraw.Draw(im)
    for _ in range(14):
        x, y = random.uniform(0, w), random.uniform(0, h * 0.6)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(214, 96, 120))
    d.rectangle((0, int(h * 0.62), w, int(h * 0.8)), fill=(132, 196, 64))        # зелёные шорты
    for k in range(5):
        x = 8 + k * 18
        d.ellipse((x - 3, h * 0.66, x + 3, h * 0.72), fill=(150, 90, 170))       # фиолетовые цветочки
    cx = w // 2
    for sx in (-1, 1):                                               # глаза
        d.ellipse((cx + sx * 9 - 7, 18, cx + sx * 9 + 7, 34), fill=(250, 250, 246), outline=(40, 40, 40))
        d.ellipse((cx + sx * 7 - 2, 24, cx + sx * 7 + 2, 29), fill=(20, 20, 20))
    d.line((cx - 12, 14, cx - 4, 17), fill=(30, 30, 30), width=2)
    d.line((cx + 12, 14, cx + 4, 17), fill=(30, 30, 30), width=2)
    d.arc((cx - 12, 30, cx + 12, 50), 20, 160, fill=(120, 30, 40), width=2)       # рот
    return grime(im, 0.25, 60, spots=4)


def paper(name, ink, seed):
    w, h = ITEMS[name][2:]
    im = Image.new("RGB", (w, h), (236, 234, 226))
    d = ImageDraw.Draw(im)
    if name == "wrapper":                                            # обёртка мыла: зелёный рисунок
        d.rectangle((10, 10, w - 10, h - 10), fill=(220, 236, 220))
        d.ellipse((30, 18, 80, 60), fill=(110, 170, 110))
        d.text((36, 32), "FRESH", font=font("arialbd.ttf", 9), fill=(246, 250, 240))
    else:                                                            # листок-инструкция
        text_lines(d, (6, 6, w - 6, h - 6), ink, 20, seed, h=1, gap=2)
        d.rectangle((70, 30, 100, 60), outline=ink)
    n = noise(h, w, 6, 3, seed)
    a = np.asarray(im).astype(np.float32) * (0.85 + 0.15 * n)[..., None]     # мятая бумага
    return grime(Image.fromarray(a.astype(np.uint8)), 0.3, seed, spots=6, light=True)


def cloth(name, base, seed):
    w, h = ITEMS[name][2:]
    a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    weave = (np.sin(np.arange(w) * 1.9)[None, :] * np.sin(np.arange(h) * 1.9)[:, None]) * 0.05
    n = noise(h, w, 10, 3, seed)
    a *= (0.86 + 0.14 * n + weave)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def swatch(col, var=0.06, seed=0):
    a = np.ones((16, 16, 3), np.float32) * np.array(col, np.float32)
    a *= (1 - var + 2 * var * rng.random((16, 16)))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def cap_side(name, base, seed):
    w, h = ITEMS[name][2:]
    a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    ribs = 0.9 + 0.1 * (np.arange(w) % 3 == 0)                       # мелкие вертикальные рифли
    a *= ribs[None, :, None]
    a[:3] *= 1.15                                                    # светлый край сверху
    return grime(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 0.2, seed, spots=3)


def make_items():
    W = 512
    atlas = Image.new("RGB", (W, W), (128, 128, 128))
    put = lambda n, im: atlas.paste(im.resize(ITEMS[n][2:]) if im.size != ITEMS[n][2:] else im, ITEMS[n][:2])
    w, h = 80, 192
    put("can_red", can_label(w, h, (168, 22, 34), (226, 190, 120), "STYLE FIX", 1))
    put("can_plum", can_label(w, h, (82, 18, 40), (214, 172, 110), "FULL BODY", 2))
    put("can_gold", can_label(w, h, (186, 148, 74), (250, 244, 228), "SHINE", 3))
    blk = can_label(w, h, (24, 24, 26), (240, 240, 240), None, 4, diamond=False, band=False)
    d = ImageDraw.Draw(blk)
    f = font("impact.ttf", 20)
    t = Image.new("RGBA", (110, 26), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((2, 0), "AIR DRY", font=f, fill=(244, 244, 244, 255))
    t = t.rotate(90, expand=True)
    blk.paste(t, (w // 2 - 12, 40), t)
    d.text((w // 2 - 14, 14), "syoss", font=font("arialbd.ttf", 9), fill=(230, 230, 230))
    put("can_black", blk)
    put("can_gel", can_label(w, h, (196, 30, 30), (250, 250, 250), None, 5, diamond=False, script="Old Spice"))
    put("bottle_white", bottle_white())
    put("bottle_navy", bottle_navy())
    put("pump", pump_label())
    put("tube_white", tube_label("tube_white", None, 41))
    put("tube_teal", tube_label("tube_teal", (122, 196, 206), 45))
    put("wrapper", paper("wrapper", (60, 120, 60), 70))
    put("leaflet", paper("leaflet", (40, 40, 40), 71))
    put("bowl_out", bowl("bowl_out"))
    put("bowl_in", bowl("bowl_in"))
    put("bowl_bottom", bowl("bowl_bottom"))
    roll = cloth("roll", (238, 238, 234), 80)
    d = ImageDraw.Draw(roll)
    for x in range(0, 96, 12):
        d.line((x, 0, x, 64), fill=(214, 214, 210))
    put("roll", roll)
    put("cloth_blue", cloth("cloth_blue", (150, 196, 222), 81))
    put("toy", toy())
    stick = vgrad(64, 16, (214, 196, 160), (176, 156, 120))
    put("stick", grime(stick, 0.3, 90))
    put("soap", grime(Image.fromarray((np.ones((32, 64, 3)) * np.array((238, 236, 226)) *
                                       (0.9 + 0.1 * noise(32, 64, 6, 2, 91))[..., None]).astype(np.uint8)), 0.2, 92))
    cap = Image.new("RGB", (32, 32), (58, 60, 64))
    dc = ImageDraw.Draw(cap)
    dc.ellipse((4, 4, 28, 28), fill=(64, 66, 70))
    dc.rectangle((13, 2, 19, 12), fill=(30, 30, 32))                 # прорезь распылителя
    put("cap_dark_top", cap)
    bot = Image.new("RGB", (32, 32), (178, 178, 172))
    ImageDraw.Draw(bot).ellipse((6, 6, 26, 26), fill=(150, 150, 146))
    put("can_bottom", grime(bot, 0.4, 93, spots=4))
    put("pump_collar", cap_side("pump_collar", (170, 172, 172), 94))
    put("crimp", cap_side("crimp", (226, 226, 222), 95))
    put("cap_gold_side", cap_side("cap_gold_side", (198, 160, 92), 96))
    put("cap_dark_side", cap_side("cap_dark_side", (58, 60, 64), 97))
    for n, c in zip(SWATCH, [(58, 60, 64), (204, 166, 96), (236, 236, 232), (22, 22, 24), (190, 28, 30),
                             (166, 168, 168), (24, 28, 46), (190, 190, 186), (236, 120, 142), (214, 190, 120),
                             (212, 196, 160), (220, 226, 224)]):
        put(n, swatch(c))
    atlas.save(os.path.join(TEXD, "bt_cs_items.png"))


# ---------------------------------------------------------------- хром, стекло, сетка
def make_chrome():
    """Хром трубок: u — вокруг трубы, v — вдоль. Отражения нарисованы: светлая полоса (лампа и белая ванна),
    тёмная (тёмный угол), зеленоватые полосы от плитки; поверх — пятна высохших капель и тусклые места."""
    s = 128
    u = np.linspace(0, 1, s, endpoint=False)

    def band(c, w, k):
        d = np.minimum(np.abs(u - c), 1 - np.abs(u - c))
        return k * np.exp(-(d / w) ** 2)
    lum = 0.42 + band(0.18, 0.06, 0.55) + band(0.62, 0.09, 0.32) - band(0.42, 0.07, 0.22) - band(0.86, 0.05, 0.18)
    tint = np.stack([np.ones(s) * 0.97, np.ones(s) * 1.0, np.ones(s) * 0.98], -1)
    tint[:, 0] -= band(0.62, 0.09, 0.08)                             # зеленоватое отражение плитки
    tint[:, 2] -= band(0.62, 0.09, 0.05)
    a = np.repeat((lum[:, None] * tint)[None], s, axis=0)
    a *= (0.96 + 0.04 * noise(s, s, 16, 3, 100))[..., None]
    im = Image.fromarray(np.clip(a * 235, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    r = random.Random(101)
    for _ in range(70):                                              # высохшие капли
        x, y, rr = r.uniform(0, s), r.uniform(0, s), r.uniform(0.8, 2.4)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(214, 216, 208))
    for _ in range(10):                                              # потускневшие пятна
        x, y, rr = r.uniform(0, s), r.uniform(0, s), r.uniform(3, 7)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(140, 142, 136))
    im = im.filter(ImageFilter.GaussianBlur(0.7))
    im.save(os.path.join(TEXD, "bt_cs_chrome.png"))


def make_glass():
    """Стекло полки сверху: почти прозрачное зеленоватое, известковый налёт пятнами, круги от бутылок, пыль."""
    s = 256
    n = noise(s, s, 40, 5, 110)
    alpha = 0.05 + 0.20 * np.clip(n - 0.4, 0, 1) * 1.6
    rgb = np.ones((s, s, 3)) * np.array((206, 222, 214))
    im = Image.fromarray(np.dstack([rgb, alpha[..., None] * 255]).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    r = random.Random(111)
    for _ in range(7):                                               # еле видные кольца от донышек
        x, y, rr = r.uniform(30, 226), r.uniform(30, 226), r.uniform(12, 18)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(236, 240, 232, 38), width=1)
    for _ in range(170):                                             # капли и точки извести
        x, y, rr = r.uniform(0, s), r.uniform(0, s), r.uniform(0.5, 1.8)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(240, 242, 236, r.randint(30, 90)))
    for _ in range(10):                                              # потёки к переднему краю
        x = r.uniform(0, s)
        d.line((x, r.uniform(0, 128), x + r.uniform(-8, 8), s), fill=(226, 232, 224, 60), width=r.randint(2, 5))
    im = im.filter(ImageFilter.GaussianBlur(0.5))
    im.save(os.path.join(TEXD, "bt_cs_glass.png"))


def make_net():
    """Вязаная сетка-мочалка: ромбы из ниток, нитки неровные и пушистые, местами порваны."""
    s = 256
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    jit = noise(s, s, 20, 3, 120) * 3.0
    cell = 16.0
    a1 = np.abs(((xx + yy + jit) / cell) % 1.0 - 0.5)
    a2 = np.abs(((xx - yy + jit * 0.7) / cell) % 1.0 - 0.5)
    th = 0.30 + 0.05 * noise(s, s, 8, 2, 121)                         # толщина нитки
    yarn = np.maximum(a1 > th, a2 > th)
    knots = (a1 > 0.30) & (a2 > 0.30)
    m = yarn | knots
    fuzz = rng.random((s, s)) < 0.06 * (np.abs(a1 - th) < 0.08)
    m = m | fuzz
    holes = noise(s, s, 30, 2, 122) > 0.83                            # прорехи
    m &= ~holes
    base = np.array((172, 124, 108), np.float32)
    shade = 0.75 + 0.3 * noise(s, s, 6, 3, 123)
    rgb = base[None, None] * shade[..., None]
    rgb *= np.where(knots, 0.85, 1.0)[..., None]
    alpha = np.where(m, 255, 0)
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), "RGBA")
    im.save(os.path.join(TEXD, "bt_cs_net.png"))


def main():
    make_items()
    make_chrome()
    make_glass()
    make_net()
    json.dump({"items": {"size": 512, "regions": ITEMS}, "chrome": {"size": 128}, "glass": {"size": 256},
               "net": {"size": 256}},
              open(os.path.join(ROOT, "blender", "bt_corner_shelf_atlas.json"), "w", encoding="utf-8"), indent=1)
    print("ok")


if __name__ == "__main__":
    main()
