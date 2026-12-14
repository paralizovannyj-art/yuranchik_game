"""Текстуры полочки над раковиной и вещей на ней (по фото автора 2026-12-14: полочка крупно + 01_sink_mirror.webp).

Рисуются кодом (как у угловой полки — build_bt_corner_shelf_tex.py, оттуда же берутся помощники: шум, грязь,
мелкий текст, штрихкод), с грязью, потёртостями, налётом и каплями. Пишет в locations/apartment/textures/:
  bt_ss_items.png  512×512 — тюбики (чёрный, белый, Colgate, Lacalut, бирюзовый, маленький), резина складных
                    бутылок, серые крышки, жестянка, банка с медной крышкой, бритва, подставка и стаканы, щетина;
  bt_ss_chrome.png 128×128 — старый хром: потускнел, пятна извести и ржавчинки у стыков;
  bt_ss_glass.png  256×256 RGBA — матовое (пескоструйное) стекло ярусов: белёсое, мыльные пятна, капли, пыль.
Прямоугольники регионов — blender/bt_sink_shelf_atlas.json (их читает build_bt_sink_shelf.py).

Запуск обычным Python (нужны Pillow и numpy):
    python blender/build_bt_sink_shelf_tex.py
"""
import json
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXD = os.path.join(ROOT, "locations", "apartment", "textures")
lib = {"__name__": "bt_cs_tex_lib", "__file__": os.path.join(ROOT, "blender", "build_bt_corner_shelf_tex.py")}
exec(open(os.path.join(ROOT, "blender", "build_bt_corner_shelf_tex.py"), encoding="utf-8").read(), lib)
noise, font, text_lines, barcode, grime, vgrad = (lib[k] for k in ("noise", "font", "text_lines", "barcode", "grime", "vgrad"))
rng = np.random.default_rng(21)
random.seed(21)

# ---------------------------------------------------------------- регионы (x, y, w, h)
ITEMS = {
    # тюбики стоя — по кругу (u — вокруг, v — от крышки вверх)
    "tube_black": (0, 0, 96, 192), "colgate": (96, 0, 96, 192), "tube_white": (192, 0, 96, 192),
    "rubber": (288, 0, 96, 96), "cap_grey_side": (288, 96, 96, 32), "cap_grey_top": (288, 128, 64, 64),
    "lid_top": (352, 128, 64, 64), "tin_side": (384, 0, 128, 32), "lid_side": (384, 32, 128, 24),
    "jar_side": (384, 56, 128, 72), "tin_top": (416, 128, 64, 64),
    # тюбики лёжа и мелочи
    "lacalut": (0, 320, 64, 160), "tube_teal": (64, 320, 48, 128), "tube_mini": (128, 256, 64, 48),
    "base_top": (160, 192, 128, 64), "cup_out": (288, 192, 128, 40), "cup_in": (288, 232, 128, 40),
    "razor": (416, 192, 96, 32), "bristle": (416, 224, 32, 32), "bristle_dark": (448, 224, 32, 32),
    "base_side": (160, 304, 128, 24), "gel": (320, 272, 64, 48), "crimp": (384, 272, 64, 16),
    "wood": (448, 256, 64, 32),
}
SWATCH = ["white", "black", "grey", "silver", "copper", "red", "blue", "navy", "teal", "yellow", "brown",
          "pink", "green", "cream", "dark_grey", "blue_light", "red_dark", "white_dirty"]
COLORS = [(232, 232, 226), (24, 24, 26), (128, 132, 132), (176, 178, 176), (178, 120, 96), (196, 34, 36),
          (40, 90, 170), (28, 36, 66), (70, 190, 196), (224, 196, 40), (110, 70, 44),
          (232, 150, 160), (60, 140, 90), (226, 220, 200), (58, 60, 62), (150, 196, 230), (140, 30, 34),
          (206, 204, 192)]
for i, n in enumerate(SWATCH):
    ITEMS[n] = (i * 16 % 512, 480 + (i * 16 // 512) * 16, 16, 16)


def plastic(w, h, base, seed, var=0.05):
    a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    a *= (1 - var + 2 * var * noise(h, w, 8, 3, seed))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- тюбики
def tube_black():
    """Чёрный мужской гель (стоит на серебристой крышке): белые и серые строчки сбоку, логотип-полоса."""
    w, h = ITEMS["tube_black"][2:]
    im = vgrad(w, h, (30, 30, 32), (22, 22, 24))
    d = ImageDraw.Draw(im)
    cx = w // 4                                                       # перед — u 0…0.5, центр 0.25
    d.rectangle((cx - 18, 30, cx + 18, 34), fill=(170, 172, 176))
    d.text((cx - 16, 40), "MEN", font=font("arialbd.ttf", 12), fill=(236, 236, 236))
    t = Image.new("RGBA", (100, 14), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((2, 0), "SENSITIVE", font=font("arialbd.ttf", 11), fill=(220, 220, 224, 255))
    t = t.rotate(90, expand=True)
    im.paste(t, (cx - 4, 64), t)
    text_lines(d, (cx - 20, 60, cx - 8, 170), (150, 150, 154), 30, 3, h=1, gap=3)
    for k in range(9):                                                # белые «ступеньки» текста — видны на фото
        y = 66 + k * 11
        d.rectangle((cx + 14, y, cx + 22, y + 4), fill=(226, 226, 226))
    text_lines(d, (w // 2 + 6, 20, w - 6, 140), (120, 120, 124), 28, 4, h=1)
    barcode(d, w // 2 + 12, 146, 28, 12, 5)
    return grime(im, 0.15, 6, spots=16, scratches=8)


def colgate():
    """Большой тюбик пасты (красный, белый, синий; стоит на крышке у правой стойки)."""
    w, h = ITEMS["colgate"][2:]
    im = vgrad(w, h, (240, 240, 236), (232, 232, 228))
    d = ImageDraw.Draw(im)
    cx = w // 4
    d.polygon([(0, 0), (w // 2, 0), (w // 2, 70), (0, 110)], fill=(204, 30, 36))      # красная косая плашка
    d.rectangle((0, 110, w // 2, 150), fill=(36, 70, 150))
    t = Image.new("RGBA", (110, 18), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((2, 0), "Colgate", font=font("arialbi.ttf", 15), fill=(250, 250, 250, 255))
    t = t.rotate(90, expand=True)
    im.paste(t, (cx - 9, 10), t)
    d.text((cx - 12, 160), "128", font=font("arialbd.ttf", 10), fill=(36, 70, 150))
    d.text((cx - 18, 118), "TOTAL", font=font("arialbd.ttf", 8), fill=(250, 250, 250))
    text_lines(d, (cx - 20, 132, cx + 20, 146), (200, 210, 240), 3, 9, h=1)
    text_lines(d, (w // 2 + 6, 20, w - 6, 140), (120, 120, 120), 28, 10, h=1)
    barcode(d, w // 2 + 10, 146, 30, 14, 11)
    return grime(im, 0.25, 12, spots=14, light=True)


def tube_white():
    """Белый крем на чёрной крышке: серые блоки текста, штрихкод (на фото виден сзади)."""
    w, h = ITEMS["tube_white"][2:]
    im = vgrad(w, h, (236, 236, 230), (222, 222, 214))
    d = ImageDraw.Draw(im)
    cx = w // 4
    d.rectangle((cx - 20, 24, cx + 20, 30), fill=(150, 150, 150))
    d.text((cx - 18, 34), "Face", font=font("arialbd.ttf", 10), fill=(90, 90, 96))
    d.rectangle((cx - 20, 50, cx + 20, 80), fill=(206, 206, 202))
    text_lines(d, (cx - 18, 54, cx + 18, 78), (130, 130, 130), 6, 20, h=1)
    text_lines(d, (cx - 20, 86, cx + 20, 130), (140, 140, 140), 10, 21, h=1)
    barcode(d, cx - 14, 140, 28, 14, 22)
    text_lines(d, (w // 2 + 6, 16, w - 6, 150), (130, 130, 130), 32, 23, h=1)
    for k in range(4):
        y = 30 + k * 30 + random.randint(-4, 4)
        d.line((0, y, w, y + random.randint(-3, 3)), fill=(206, 206, 200))
    return grime(im, 0.25, 24, spots=10, light=True)


def lacalut():
    """Паста лёжа: рисуется «лёжа» (слева крышка, справа шов), потом поворачивается: в регионе вдоль тюбика — v
    (крышка внизу), вокруг — u (верх тюбика — середина региона)."""
    h, w = ITEMS["lacalut"][2:]
    im = vgrad(w, h, (242, 242, 238), (236, 236, 232))
    d = ImageDraw.Draw(im)
    d.text((44, 4), "LACALUT", font=font("arialbd.ttf", 15), fill=(206, 34, 40))
    d.rectangle((60, 26, 150, 38), fill=(30, 120, 80))
    d.text((66, 26), "sensitive", font=font("arial.ttf", 9), fill=(240, 250, 240))
    d.ellipse((134, 6, 150, 22), fill=(30, 120, 80))
    text_lines(d, (30, 42, 150, 60), (140, 140, 140), 4, 30, h=1)
    d.rectangle((0, 0, 8, h), fill=(232, 232, 226))
    return grime(im, 0.3, 31, spots=10, light=True).rotate(90, expand=True)


def tube_teal():
    h, w = ITEMS["tube_teal"][2:]
    im = vgrad(w, h, (86, 196, 204), (70, 180, 190))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 18, h), fill=(236, 240, 238))                  # белый носик-крышка
    d.text((30, 6), "aqua", font=font("arialbd.ttf", 11), fill=(244, 250, 250))
    text_lines(d, (30, 24, 120, 40), (40, 110, 120), 4, 33, h=1)
    return grime(im, 0.2, 34, spots=6).rotate(90, expand=True)


def tube_mini():
    w, h = ITEMS["tube_mini"][2:]
    im = vgrad(w, h, (240, 238, 234), (230, 228, 222))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 8, w // 2, 22), fill=(200, 40, 44))
    text_lines(d, (4, 26, w // 2 - 4, 44), (150, 150, 150), 5, 35, h=1)
    return grime(im, 0.25, 36, spots=4, light=True)


# ---------------------------------------------------------------- бутылки, крышки, жестянка, банка
def rubber():
    """Чёрный силикон складной бутылки: матовый, пыльный, белёсые следы воды."""
    w, h = ITEMS["rubber"][2:]
    im = plastic(w, h, (20, 20, 21), 40, 0.12)
    d = ImageDraw.Draw(im)
    r = random.Random(42)
    for _ in range(14):                                               # мелкие белёсые следы капель
        x, y = r.uniform(0, w), r.uniform(0, h)
        d.point((x, y), fill=(70, 72, 70))
    return grime(im, 0.1, 41)


def cap_grey(side):
    if side:
        w, h = ITEMS["cap_grey_side"][2:]
        a = np.ones((h, w, 3), np.float32) * np.array((120, 124, 126), np.float32)
        a *= (0.9 + 0.1 * (np.arange(w) % 4 == 0))[None, :, None]
        a[:3] *= 1.12
        return grime(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 0.2, 42, spots=4)
    w, h = ITEMS["cap_grey_top"][2:]
    im = plastic(w, h, (126, 130, 132), 43)
    d = ImageDraw.Draw(im)
    d.ellipse((22, 22, 42, 42), fill=(104, 108, 110))                 # вдавленный кружок клапана
    d.ellipse((27, 27, 37, 37), fill=(90, 92, 96))
    return grime(im, 0.2, 44, spots=5)


def tin():
    side = plastic(*ITEMS["tin_side"][2:], (178, 180, 178), 45, 0.06)
    d = ImageDraw.Draw(side)
    d.rectangle((20, 10, 108, 24), fill=(226, 224, 216))
    text_lines(d, (24, 13, 104, 22), (110, 110, 110), 3, 46, h=1)
    top = plastic(*ITEMS["tin_top"][2:], (188, 190, 188), 47, 0.05)
    dt = ImageDraw.Draw(top)
    dt.ellipse((4, 4, 60, 60), outline=(150, 152, 150), width=2)
    dt.ellipse((14, 18, 50, 46), fill=(226, 224, 216))
    text_lines(dt, (18, 26, 46, 40), (120, 120, 120), 3, 48, h=1)
    return grime(side, 0.25, 49, spots=10, scratches=10), grime(top, 0.3, 50, spots=8, scratches=10)


def jar():
    """Стеклянная баночка с серым кремом внутри (мутное стекло) и медно-розовой жестяной крышкой."""
    side = plastic(*ITEMS["jar_side"][2:], (150, 152, 146), 51, 0.08)
    d = ImageDraw.Draw(side)
    d.rectangle((0, 0, 128, 10), fill=(170, 172, 166))                # верх — пустое стекло над кремом
    for _ in range(18):
        x, y = random.uniform(0, 128), random.uniform(10, 72)
        d.line((x, y, x + random.uniform(-3, 3), y + random.uniform(4, 10)), fill=(168, 170, 164))
    lid_side = plastic(*ITEMS["lid_side"][2:], (176, 122, 98), 52, 0.06)
    ImageDraw.Draw(lid_side).rectangle((0, 0, 128, 3), fill=(206, 160, 140))
    lid_top = plastic(*ITEMS["lid_top"][2:], (190, 138, 116), 53, 0.07)
    dl = ImageDraw.Draw(lid_top)
    dl.ellipse((3, 3, 61, 61), outline=(210, 168, 150), width=2)
    for _ in range(6):                                                # царапины на крышке
        x, y = random.uniform(10, 54), random.uniform(10, 54)
        dl.line((x, y, x + random.uniform(-8, 8), y + random.uniform(-3, 3)), fill=(220, 186, 170))
    return grime(side, 0.2, 54, spots=6), grime(lid_side, 0.3, 55), grime(lid_top, 0.3, 56, spots=6)


def razor():
    """Ручка бритвы: чёрная с серыми резиновыми вставками-точками (u — вдоль, v — вокруг)."""
    w, h = ITEMS["razor"][2:]
    im = plastic(w, h, (26, 26, 28), 57, 0.08)
    d = ImageDraw.Draw(im)
    for k in range(7):
        x = 30 + k * 8
        d.ellipse((x - 2, 4, x + 2, 9), fill=(150, 152, 156))
        d.ellipse((x - 2, 20, x + 2, 25), fill=(150, 152, 156))
    d.rectangle((84, 0, 96, h), fill=(160, 162, 164))                 # хромированная шейка
    return grime(im, 0.15, 58, spots=4)


# ---------------------------------------------------------------- подставка, стаканы, щетина, гель
def ceramic(name, seed, inside=False):
    w, h = ITEMS[name][2:]
    im = plastic(w, h, (234, 232, 224), seed, 0.04)
    if inside:                                                        # на дне стакана — серые потёки
        a = np.asarray(im).astype(np.float32)
        yy = np.linspace(0, 1, h)[:, None, None]
        a *= 1 - 0.35 * yy * (0.6 + 0.4 * noise(h, w, 8, 3, seed + 1))[..., None]
        im = Image.fromarray(a.astype(np.uint8))
    return grime(im, 0.4, seed + 2, bottom=0.2 if not inside else 0.0, spots=20, light=True)


def bristle(dark):
    w, h = ITEMS["bristle"][2:]
    base = (40, 60, 120) if dark else (236, 236, 236)
    a = np.ones((h, w, 3), np.float32) * np.array(base, np.float32)
    tufts = ((np.arange(w)[None, :] % 5 < 3) & (np.arange(h)[:, None] % 5 < 3))
    a *= np.where(tufts, 1.0, 0.6)[..., None]
    if not dark:
        a[:, : w // 3] = np.array((60, 110, 190)) * np.where(tufts[:, : w // 3], 1.0, 0.6)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def gel():
    """Маленький белый флакон-гель с розовой крышкой (в левом стаканчике)."""
    w, h = ITEMS["gel"][2:]
    im = plastic(w, h, (238, 236, 232), 60, 0.03)
    d = ImageDraw.Draw(im)
    d.rectangle((w // 4 - 8, 14, w // 4 + 8, 30), fill=(232, 140, 156))
    text_lines(d, (4, 32, w - 4, 44), (150, 150, 150), 3, 61, h=1)
    return grime(im, 0.2, 62, spots=4, light=True)


def wood():
    w, h = ITEMS["wood"][2:]
    a = np.ones((h, w, 3), np.float32) * np.array((120, 78, 48), np.float32)
    a *= (0.85 + 0.3 * noise(h, w, 4, 2, 63))[..., None] * (0.9 + 0.1 * np.sin(np.arange(h) * 1.3))[:, None, None]
    return grime(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 0.2, 64)


def crimp():
    w, h = ITEMS["crimp"][2:]
    a = np.ones((h, w, 3), np.float32) * np.array((228, 228, 222), np.float32)
    a *= (0.88 + 0.12 * (np.arange(w) % 3 == 0))[None, :, None]
    return Image.fromarray(a.astype(np.uint8))


def make_items():
    atlas = Image.new("RGB", (512, 512), (128, 128, 128))
    put = lambda n, im: atlas.paste(im.resize(ITEMS[n][2:]) if im.size != tuple(ITEMS[n][2:]) else im, ITEMS[n][:2])
    put("tube_black", tube_black())
    put("colgate", colgate())
    put("tube_white", tube_white())
    put("lacalut", lacalut())
    put("tube_teal", tube_teal())
    put("tube_mini", tube_mini())
    put("rubber", rubber())
    put("cap_grey_side", cap_grey(True))
    put("cap_grey_top", cap_grey(False))
    s, t = tin()
    put("tin_side", s)
    put("tin_top", t)
    js, ls, lt = jar()
    put("jar_side", js)
    put("lid_side", ls)
    put("lid_top", lt)
    put("razor", razor())
    put("base_top", ceramic("base_top", 70))
    put("base_side", ceramic("base_side", 73))
    put("cup_out", ceramic("cup_out", 76))
    put("cup_in", ceramic("cup_in", 79, inside=True))
    put("bristle", bristle(False))
    put("bristle_dark", bristle(True))
    put("gel", gel())
    put("wood", wood())
    put("crimp", crimp())
    for n, c in zip(SWATCH, COLORS):
        a = np.ones((16, 16, 3), np.float32) * np.array(c, np.float32) * (0.94 + 0.12 * rng.random((16, 16)))[..., None]
        put(n, Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    atlas.save(os.path.join(TEXD, "bt_ss_items.png"))


# ---------------------------------------------------------------- хром и стекло
def make_chrome():
    """Старый хром: отражения нарисованы (как у угловой полки), но тусклее; известь, мутные пятна, ржавчинка."""
    s = 128
    u = np.linspace(0, 1, s, endpoint=False)

    def band(c, w, k):
        d = np.minimum(np.abs(u - c), 1 - np.abs(u - c))
        return k * np.exp(-(d / w) ** 2)
    lum = 0.66 + band(0.18, 0.07, 0.42) + band(0.62, 0.1, 0.25) - band(0.42, 0.07, 0.16) - band(0.86, 0.05, 0.12)
    tint = np.stack([np.ones(s) * 0.96, np.ones(s) * 1.0, np.ones(s) * 0.97], -1)
    tint[:, 0] -= band(0.62, 0.1, 0.08)
    a = np.repeat((lum[:, None] * tint)[None], s, axis=0)
    a *= (0.9 + 0.1 * noise(s, s, 12, 3, 200))[..., None]
    im = Image.fromarray(np.clip(a * 230, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    r = random.Random(201)
    for _ in range(90):
        x, y, rr = r.uniform(0, s), r.uniform(0, s), r.uniform(0.8, 2.6)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(206, 208, 200))
    for _ in range(18):
        x, y, rr = r.uniform(0, s), r.uniform(0, s), r.uniform(3, 9)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(128, 130, 124))
    for _ in range(6):                                                # рыжие точки там, где облез хром
        x, y, rr = r.uniform(0, s), r.uniform(0, s), r.uniform(1, 2.2)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(130, 96, 70))
    im = im.filter(ImageFilter.GaussianBlur(0.7))
    im.save(os.path.join(TEXD, "bt_ss_chrome.png"))


def make_glass():
    """Матовое стекло: белёсое полупрозрачное, мыльные разводы, круги от стаканов, капли, пыль у краёв."""
    s = 256
    n = noise(s, s, 40, 5, 210)
    alpha = 0.50 + 0.22 * np.clip(n - 0.35, 0, 1)
    shade = 0.92 + 0.08 * noise(s, s, 10, 3, 211)
    rgb = np.ones((s, s, 3)) * np.array((214, 226, 220)) * shade[..., None]
    im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha[..., None] * 255]).astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(im)
    r = random.Random(212)
    for _ in range(9):
        x, y, rr = r.uniform(30, 226), r.uniform(30, 226), r.uniform(14, 24)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(196, 200, 190, 200), width=2)
    for _ in range(240):
        x, y, rr = r.uniform(0, s), r.uniform(0, s), r.uniform(0.5, 2.0)
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(244, 246, 240, r.randint(150, 230)))
    for _ in range(14):                                               # серые мыльные потёки
        x = r.uniform(0, s)
        d.line((x, r.uniform(0, 128), x + r.uniform(-10, 10), s), fill=(170, 176, 168, 140), width=r.randint(2, 6))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im.save(os.path.join(TEXD, "bt_ss_glass.png"))


def check():
    boxes = list(ITEMS.items())
    for i, (a, (ax, ay, aw, ah)) in enumerate(boxes):
        assert ax + aw <= 512 and ay + ah <= 512, a
        for b, (bx, by, bw, bh) in boxes[i + 1:]:
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                raise ValueError(f"регионы {a} и {b} пересекаются")


def main():
    check()
    make_items()
    make_chrome()
    make_glass()
    json.dump({"items": {"size": 512, "regions": ITEMS}, "chrome": {"size": 128}, "glass": {"size": 256}},
              open(os.path.join(ROOT, "blender", "bt_sink_shelf_atlas.json"), "w", encoding="utf-8"), indent=1)
    print("ok")


if __name__ == "__main__":
    main()
