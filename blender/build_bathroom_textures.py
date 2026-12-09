"""Текстуры коробки ванной из фото автора (docs/references/bathroom).

Запуск из корня проекта:  python blender/build_bathroom_textures.py
Нужны Pillow и numpy. Пишет в locations/apartment/textures/:
  bt_plaster.png    штукатурка «шуба» с пятнами сырости, 256 px = 1 м
                    (пятна и цвет — фото 02, рельеф — фото 04)
  bt_tile_wall.png  бледно-зелёная плитка 40 × 50 см, 3 × 2 плитки, 240 × 200 px = 1,2 × 1,0 м
                    (фото 02 и 04), ржавые потёки по швам, сколы
  bt_floor.png      светлая плитка 30 см, 4 × 4 = 256 px = 1,2 м (поверхность — фото 04)
  bt_ceiling.png    белый потолок, жёлтые пятна сырости, 256 px = 2 м (фото 01/02)
  bt_fixtures.png   атлас 512×512 двери, коробки, ванны, раковины, смесителя и душа (фото 01, 02, 04);
                    прямоугольники атласа — blender/bathroom_fixtures_atlas.json
  bt_decor.png      атлас 512×512 навесного и мелочей: зеркало, решётка, плафон, стекло полок, полотенца,
                    мочалки, баллончики, бутылки, цвета мелочей (фото 01, 02); прямоугольники —
                    blender/bathroom_decor_atlas.json
  bt_misc.png       атлас 512×512 вещей у стиралки и на полу: стиралка, полка и мелочи на ней, розетка,
                    таз, корзина для белья, цвета мелочей (фото 01, 03, 04); прямоугольники —
                    blender/bathroom_misc_atlas.json
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "docs/references/bathroom"
OUT = ROOT / "locations/apartment/textures"
RNG = np.random.default_rng(1947)


def load(name):
    return Image.open(REF / name).convert("RGB")


def arr(im):
    return np.asarray(im, dtype=np.float32) / 255.0


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def blur_wrap(a, radius):
    """Размытие бесшовной картинки с заворотом краёв."""
    h, w = a.shape[:2]
    big = np.tile(a, (3, 3, 1))
    return arr(to_img(big).filter(ImageFilter.GaussianBlur(radius)))[h:2 * h, w:2 * w]


def flatten_light(a, radius):
    """Убрать крупный перепад света с фото, оставить мелкий рисунок поверхности."""
    blur = arr(to_img(a).filter(ImageFilter.GaussianBlur(radius)))
    return a / np.maximum(blur, 1e-3) * a.reshape(-1, 3).mean(0)


def seamless(a):
    """Бесшовность: смесь с копией, сдвинутой на половину, по маске «дальше от краёв»."""
    h, w, _ = a.shape
    shifted = np.roll(np.roll(a, h // 2, 0), w // 2, 1)
    y = np.abs(np.linspace(-1, 1, h))[:, None]
    x = np.abs(np.linspace(-1, 1, w))[None, :]
    m = np.clip((1.0 - np.maximum(x, y)) * 2.2, 0, 1)[..., None]
    return a * m + shifted * (1 - m)


def soft_noise(h, w, scale, amp, rng=RNG):
    """Мягкий бесшовный шум."""
    gh, gw = max(2, h // scale), max(2, w // scale)
    small = rng.random((gh, gw)).astype(np.float32)
    big = np.tile(small, (3, 3))
    n = np.asarray(Image.fromarray((big * 255).astype(np.uint8)).resize((w * 3, h * 3), Image.BICUBIC),
                   dtype=np.float32)[h:2 * h, w:2 * w] / 255.0
    return (n - 0.5) * amp


def tint(a, rgb, strength):
    return a * (1 - strength) + np.asarray(rgb, np.float32) * strength


def square_from_strip(a):
    """Полосу шире, чем высота, превратить в квадрат зеркальной склейкой."""
    h, w, _ = a.shape
    while a.shape[0] < w:
        a = np.concatenate([a, a[::-1]], 0)
    return a[:w]


# ---------------------------------------------------------------- штукатурка
def relief_detail(size):
    """Рельеф «шубы» с фото 04 (крупный план стены у двери): только мелкий перепад яркости."""
    a = arr(load("04_door_towels.webp").crop((0, 0, 430, 370)))
    a = flatten_light(a, 30)
    a = square_from_strip(a) if a.shape[1] > a.shape[0] else a[:a.shape[1]]
    a = seamless(a)
    g = a.mean(2, keepdims=True)
    g = g / np.maximum(blur_wrap(g.repeat(3, 2), 12)[..., :1], 1e-3)
    # фото 04 снято вплотную (≈0,5 м на кадр) — повторяем рельеф 2 × 2 на метр
    tile = arr(to_img(np.clip(g.repeat(3, 2) * 0.5, 0, 1)).resize((size // 2, size // 2), Image.LANCZOS))[..., :1] * 2
    return np.tile(tile, (2, 2, 1))


def make_plaster():
    size = 256
    a = arr(load("02_bath.webp").crop((40, 0, 480, 340)))   # ≈1,0 × 0,77 м стены над ванной
    a = flatten_light(a, 70)
    a = square_from_strip(a)
    m = a.reshape(-1, 3).mean(0)
    a = m + (a - m) * 1.5                                     # пятна сырости заметнее
    a = seamless(a)
    a = arr(to_img(a).resize((size, size), Image.LANCZOS))
    a = tint(a, (0.80, 0.80, 0.76), 0.25)                     # серо-белая, чуть холодная (фото 02)
    a *= 1.0 + 1.6 * (relief_detail(size) - 1.0)               # рельеф «шубы»
    # редкие серые разводы плесени и сырости (крупные, неровные)
    stain = np.clip(soft_noise(size, size, 96, 2.4) + soft_noise(size, size, 24, 0.6) - 0.45, 0, 1)
    stain = blur_wrap(stain[..., None].repeat(3, 2), 4)
    a *= 1.0 - 0.45 * stain * np.array([1.0, 0.97, 0.92], np.float32)
    a *= 1.0 + soft_noise(size, size, 64, 0.06)[..., None]
    to_img(a).save(OUT / "bt_plaster.png")


# ---------------------------------------------------------------- плитка на стене
def make_tile_wall():
    w, h = 240, 200                      # 1,2 × 1,0 м: 3 плитки 40 см в ряд, 2 ряда по 50 см
    cols, rows = 3, 2
    tw, th = w // cols, h // rows        # 80 × 100 px
    src = arr(load("02_bath.webp").crop((260, 395, 355, 560)))  # одна чистая плитка над ванной
    src = flatten_light(src, 18)
    detail = src / src.reshape(-1, 3).mean(0)
    green = np.array([0.72, 0.78, 0.69], np.float32)           # бледно-зелёная (фото 02, 04)
    grout = np.array([0.44, 0.45, 0.38], np.float32)
    trng = np.random.default_rng(35)
    img = np.zeros((h, w, 3), np.float32)
    for r in range(rows):
        for c in range(cols):
            d = detail if (r + c) % 2 == 0 else detail[::-1, ::-1]
            d = arr(to_img(d * 0.5).resize((tw, th), Image.LANCZOS)) * 2.0
            cell = green * d * (1.0 + trng.uniform(-0.035, 0.035))
            # каждая плитка чуть «выпуклая»: светлее к середине, темнее у краёв
            yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
            edge = np.minimum(np.minimum(xx, tw - 1 - xx), np.minimum(yy, th - 1 - yy))
            cell *= (1 - 0.08 * np.exp(-edge / 3.0))[..., None]
            cell *= np.linspace(1.03, 0.96, th)[:, None, None]
            img[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = cell
    for k in range(cols):
        img[:, k * tw] = grout
        img[:, (k * tw + 1) % w] = grout * 1.15
    for k in range(rows):
        img[k * th] = grout
        img[(k * th + 1) % h] = grout * 1.15
    # ржавые и грязные потёки вниз от швов (фото 02: тёмные полосы по вертикальным швам)
    for _ in range(5):
        x = int(trng.choice([k * tw for k in range(cols)])) + int(trng.integers(-1, 3))
        y0 = int(trng.integers(0, h))
        ln = int(trng.integers(40, 140))
        for y in range(y0, y0 + ln):
            yy = y % h
            fade = 1.0 - (y - y0) / ln
            xs = (x + int(round(np.sin(y * 0.15) * 0.8))) % w
            img[yy, xs] *= 1.0 - 0.45 * fade * np.array([0.85, 1.0, 1.1], np.float32)
            img[yy, (xs + 1) % w] *= 1.0 - 0.2 * fade
    # сколы на углах двух плиток
    for (cx, cy) in ((tw * 2, th), (tw, 0)):
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if dx * dx + dy * dy < 9:
                    img[(cy + dy) % h, (cx + dx) % w] = np.array([0.62, 0.60, 0.52], np.float32)
    img *= 1.0 + soft_noise(h, w, 28, 0.06)[..., None]
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.5)))
    to_img(img).save(OUT / "bt_tile_wall.png")


# ---------------------------------------------------------------- пол
def make_floor():
    size, n = 256, 4
    t = size // n                        # 64 px = 30 см
    patch = arr(load("04_door_towels.webp").crop((440, 958, 545, 1016)))
    patch = flatten_light(patch, 20)
    detail = (patch / patch.reshape(-1, 3).mean(0)) ** 0.5   # рисунок поверхности мягче
    base = np.array([0.80, 0.79, 0.74], np.float32)            # светлая серо-бежевая (фото 04)
    frng = np.random.default_rng(30)
    img = np.zeros((size, size, 3), np.float32)
    for j in range(n):
        for i in range(n):
            d = detail[:, ::-1] if (i + j) % 2 else detail
            # через 6 × 6 px: остаются только пятна, линии с фото пропадают
            d = to_img(d * 0.5).resize((6, 6), Image.BOX)
            d = arr(d.resize((t, t), Image.BICUBIC)) * 2.0
            tile = base * d * (1.0 + frng.uniform(-0.04, 0.04))
            yy, xx = np.mgrid[0:t, 0:t].astype(np.float32)
            edge = np.minimum(np.minimum(xx, t - 1 - xx), np.minimum(yy, t - 1 - yy))
            tile *= (1 - 0.12 * np.exp(-edge / 3.0))[..., None]
            img[j * t:(j + 1) * t, i * t:(i + 1) * t] = tile
    g = np.array([0.42, 0.41, 0.37], np.float32)
    for k in range(n):
        s = k * t
        img[s % size, :] = g
        img[(s + 1) % size, :] = g
        img[:, s % size] = g
        img[:, (s + 1) % size] = g
    img *= 1.0 + soft_noise(size, size, 32, 0.10)[..., None]
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.6)))
    to_img(img).save(OUT / "bt_floor.png")


# ---------------------------------------------------------------- потолок
def make_ceiling():
    size = 256
    a = arr(load("02_bath.webp").crop((180, 0, 760, 300)))
    a = flatten_light(a, 50)
    a = square_from_strip(a)
    m = a.reshape(-1, 3).mean(0)
    a = m + (a - m) * 0.6                                     # потолок глаже стены
    a = seamless(a)
    a = arr(to_img(a).resize((size, size), Image.LANCZOS))
    a = a / np.maximum(blur_wrap(a, 40), 1e-3) * a.reshape(-1, 3).mean(0)
    a = tint(a, (0.90, 0.90, 0.87), 0.5)
    # жёлто-коричневые разводы сырости
    stain = np.clip(soft_noise(size, size, 64, 2.0, np.random.default_rng(7)) - 0.45, 0, 1)
    stain = blur_wrap(stain[..., None].repeat(3, 2), 10)
    a *= 1.0 - 0.22 * stain * np.array([0.7, 0.9, 1.25], np.float32)
    a *= 1.0 + soft_noise(size, size, 64, 0.05)[..., None]
    to_img(a).save(OUT / "bt_ceiling.png")


# ---------------------------------------------------------------- атлас сантехники и двери
FIX = {
    "door": (0, 0, 160, 400), "frame": (160, 0, 192, 400),
    "enamel_in": (192, 0, 352, 160), "enamel_out": (352, 0, 512, 160),
    "bath_rim": (192, 160, 352, 224), "sink_in": (352, 160, 512, 320), "sink_out": (192, 224, 352, 320),
    "chrome": (192, 320, 256, 384), "hose": (256, 320, 320, 384), "drain": (320, 320, 384, 384),
    "knob": (384, 320, 416, 352), "threshold": (416, 320, 512, 352),
    "dark": (384, 352, 416, 384), "white": (416, 352, 448, 384), "rubber": (448, 352, 480, 384),
}


def photo_patch(name, box, size, radius=None, keep=1.0):
    a = arr(load(name).crop(box))
    if radius:
        a = flatten_light(a, radius)
    m = a.reshape(-1, 3).mean(0)
    a = m + (a - m) * keep
    return arr(to_img(a).resize(size, Image.LANCZOS))


def chrome(w, h, horizontal=True):
    """Хром на PS2: полосы отражения (светлая, тёмная, светлая) поперёк трубки, цвета с фото 01."""
    t = np.linspace(0, 1, h if horizontal else w)
    band = 0.55 + 0.30 * np.exp(-((t - 0.3) / 0.12) ** 2) - 0.25 * np.exp(-((t - 0.65) / 0.10) ** 2) \
        + 0.15 * np.exp(-((t - 0.9) / 0.06) ** 2)
    col = np.array([0.80, 0.82, 0.84], np.float32)
    a = band[:, None, None] * col if horizontal else band[None, :, None] * col
    return np.broadcast_to(a, (h, w, 3)).copy()


def door_leaf(w, h):
    """Белое филёнчатое полотно (фото 04): верхняя высокая филёнка с аркой, нижняя прямоугольная.
    Филёнки нарисованы тенями, полотно в модели плоское. 200 px = 1 м, низ полотна — низ картинки."""
    paint = photo_patch("04_door_towels.webp", (705, 520, 755, 600), (w, h), radius=25, keep=0.35)
    paint = tint(paint, (0.90, 0.90, 0.87), 0.6)
    paint *= 1.0 + soft_noise(h, w, 16, 0.05)[..., None]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    px = lambda z: h - z * h / 2.0                       # высота над низом (м) -> строка
    st = 0.10 * w / 0.8                                  # боковой брусок 10 см
    out = paint.copy()

    def panel(mask, inner):
        nonlocal out
        out = np.where(inner[..., None], out * 0.95, out)               # филёнка чуть утоплена
        edge = mask & ~inner
        # тень сверху-слева, свет снизу-справа (свет в игре не рисует филёнки — рисуем мы)
        gy = np.gradient(mask.astype(np.float32), axis=0)
        gx = np.gradient(mask.astype(np.float32), axis=1)
        shade = np.clip(-(gy + gx) * 4, -1, 1)
        out = np.where(edge[..., None], out * (1.0 - 0.32 * (shade[..., None] > 0) + 0.08 * (shade[..., None] < 0)), out)

    x0, x1 = st, w - st
    # верхняя филёнка: 0,95…1,72 м, сверху арка до 1,86
    zb, zs, za = 0.95, 1.72, 1.86
    cx, rx = w / 2, (x1 - x0) / 2
    arch = px(zs) - (px(zs) - px(za)) * np.sqrt(np.clip(1 - ((xx - cx) / rx) ** 2, 0, 1))
    up = (xx >= x0) & (xx <= x1) & (yy >= arch) & (yy <= px(zb))
    up_in = (xx >= x0 + 4) & (xx <= x1 - 4) & (yy >= arch + 4) & (yy <= px(zb) - 4)
    panel(up, up_in)
    lo = (xx >= x0) & (xx <= x1) & (yy >= px(0.78)) & (yy <= px(0.14))
    lo_in = (xx >= x0 + 4) & (xx <= x1 - 4) & (yy >= px(0.78) + 4) & (yy <= px(0.14) - 4)
    panel(lo, lo_in)
    # грязь у ручки и внизу, края полотна темнее
    kx, ky = w - 0.07 * w / 0.8, px(1.0)
    out *= (1 - 0.12 * np.exp(-(((xx - kx) / 14) ** 2 + ((yy - ky) / 30) ** 2)))[..., None]
    out *= (1 - 0.10 * np.clip((yy - px(0.25)) / (h - px(0.25)), 0, 1))[..., None]
    out *= (1 - 0.08 * np.exp(-np.minimum(xx, w - 1 - xx) / 2))[..., None]
    return out


def enamel(box, w, h, grime=0.0, src="02_bath.webp"):
    a = photo_patch(src, box, (w, h), radius=20, keep=0.9)
    a = tint(a, (0.90, 0.90, 0.88), 0.5)
    yy = np.linspace(0, 1, h)[:, None, None]
    a *= 1.0 - grime * yy                                # к низу серее (подтёки к сливу)
    a *= 1.0 + soft_noise(h, w, 12, 0.05)[..., None]
    return a


def make_fixtures():
    img = np.zeros((512, 512, 3), np.float32) + 0.5

    def put(name, a):
        x0, y0, x1, y1 = FIX[name]
        img[y0:y1, x0:x1] = a[:y1 - y0, :x1 - x0]

    put("door", door_leaf(160, 400))
    fr = photo_patch("04_door_towels.webp", (462, 150, 492, 380), (32, 400), radius=20, keep=0.9)
    fr = tint(fr, (0.86, 0.85, 0.78), 0.5)
    fr[:, :3] *= 0.85                                     # край наличника
    put("frame", fr)
    put("enamel_in", enamel((300, 760, 500, 900), 160, 160, grime=0.12))
    eo = enamel((200, 935, 600, 975), 160, 160, grime=0.45)
    eo *= (1 - 0.25 * np.clip(soft_noise(160, 160, 20, 1.5), 0, 1))[..., None]   # ржавые пятна снизу
    put("enamel_out", eo)
    put("bath_rim", enamel((200, 922, 600, 952), 160, 64, grime=0.15))
    si = enamel((320, 800, 480, 880), 160, 160, grime=0.0, src="01_sink_mirror.webp")
    yy, xx = np.mgrid[0:160, 0:160].astype(np.float32)
    r = np.sqrt((xx - 80) ** 2 + (yy - 80) ** 2)
    si *= (1 - 0.18 * np.clip(1 - r / 80, 0, 1))[..., None]                       # глубже к сливу
    put("sink_in", si)
    put("sink_out", enamel((440, 870, 500, 915), 160, 96, grime=0.2, src="01_sink_mirror.webp"))
    put("chrome", chrome(64, 64))
    hs = chrome(64, 64)
    hs *= (0.85 + 0.15 * (np.arange(64) % 6 < 3))[None, :, None]                 # витой шланг
    put("hose", hs)
    dr = chrome(64, 64) * 0.9
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    rr = np.sqrt((xx - 32) ** 2 + (yy - 32) ** 2)
    dr[(rr < 26) & ((np.abs(xx - 32) < 2) | (np.abs(yy - 32) < 2) | (np.abs(rr - 14) < 2))] *= 0.35
    dr[rr > 29] *= 0.6
    put("drain", dr)
    put("knob", np.broadcast_to(np.array([0.60, 0.36, 0.20], np.float32), (32, 32, 3)) *
        (0.8 + 0.4 * np.linspace(1, 0, 32))[:, None, None])
    th = photo_patch("04_door_towels.webp", (430, 886, 590, 904), (96, 32), keep=0.9)
    put("threshold", tint(th, (0.36, 0.20, 0.13), 0.4))
    put("dark", np.full((32, 32, 3), 0.16, np.float32))
    put("white", np.full((32, 32, 3), 0.86, np.float32) * (1 + soft_noise(32, 32, 8, 0.04)[..., None]))
    put("rubber", np.full((32, 32, 3), 0.07, np.float32))
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.4)))
    to_img(img).save(OUT / "bt_fixtures.png")
    json.dump(FIX, open(ROOT / "blender/bathroom_fixtures_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- атлас навесного и мелочей
DECOR = {
    "mirror": (0, 0, 256, 192), "vent": (256, 0, 320, 112), "lamp": (320, 0, 384, 64),
    "chrome": (384, 0, 448, 64), "glass": (448, 0, 512, 64), "sponges": (320, 64, 384, 128),
    "towel_green": (0, 192, 128, 384), "towel_grey": (128, 192, 256, 384),
    "cans": (256, 192, 384, 320), "bottles": (384, 192, 512, 320),
}
SWATCH = {                                # цвета мелочей с фото 01 (стаканы, щётки, тюбики)
    "c_white": (0.88, 0.88, 0.85), "c_mint": (0.55, 0.80, 0.74), "c_pink": (0.88, 0.45, 0.62),
    "c_blue": (0.25, 0.55, 0.80), "c_red": (0.75, 0.15, 0.15), "c_yellow": (0.92, 0.80, 0.20),
    "c_black": (0.08, 0.08, 0.09), "c_grey": (0.45, 0.46, 0.47), "c_jar": (0.85, 0.75, 0.70),
    "c_teal": (0.20, 0.60, 0.60), "c_brown": (0.42, 0.28, 0.18), "c_net": (0.62, 0.42, 0.36),
}


def make_decor():
    img = np.zeros((512, 512, 3), np.float32) + 0.5
    p1, p2 = "01_sink_mirror.webp", "02_bath.webp"

    def put(name, a):
        x0, y0, x1, y1 = DECOR[name]
        img[y0:y1, x0:x1] = a[:y1 - y0, :x1 - x0]

    # зеркало: матовая рамка с фото, внутри — тёмное стекло (отражения нет, человека с фото не берём)
    mr = photo_patch(p1, (206, 309, 577, 591), (256, 192), keep=1.0)
    gy = np.linspace(0, 1, 192)[:, None, None]
    gx = np.linspace(0, 1, 256)[None, :, None]
    glass = np.array([0.20, 0.23, 0.24], np.float32) * (1.25 - 0.5 * gy) * (1.05 - 0.15 * gx)
    glass = glass + 0.10 * np.exp(-((gx - 0.25 - 0.4 * gy) / 0.05) ** 2)          # косой блик
    m = 18
    mr[m:-m, m:-m] = glass[m:-m, m:-m]
    mr[m:m + 2, m:-m] *= 0.7
    mr[-m:] = mr[:m][::-1]                    # низ рамки закрыт баночками на фото — берём верх зеркально
    put("mirror", mr)
    put("vent", photo_patch(p1, (100, 75, 163, 188), (64, 112), keep=1.1))
    lp = photo_patch(p1, (378, 178, 466, 272), (64, 64))
    put("lamp", np.clip(0.55 + (lp - 0.55) * 0.6, 0, 0.92) * np.array([1.0, 0.98, 0.92], np.float32))  # выключен
    put("chrome", chrome(64, 64))
    gl = np.ones((64, 64, 3), np.float32) * np.array([0.72, 0.80, 0.80], np.float32)
    gl[:, :6] *= 0.75
    gl[:, -6:] *= 0.75
    put("glass", gl)
    put("sponges", photo_patch(p2, (375, 545, 475, 655), (64, 64)))
    put("towel_green", tint(photo_patch(p1, (598, 640, 622, 690), (128, 192), radius=20, keep=1.4) * 1.25, (0.62, 0.82, 0.74), 0.8))
    put("towel_grey", photo_patch(p1, (660, 560, 760, 780), (128, 192), keep=1.1))
    put("cans", photo_patch(p2, (645, 352, 762, 445), (128, 128)))
    put("bottles", photo_patch(p2, (588, 528, 700, 622), (128, 128)))
    keys = list(SWATCH)
    for k, name in enumerate(keys):                  # плашки цветов 32×32 под атласом полотенец
        x0, y0 = 256 + (k % 8) * 32, 320 + (k // 8) * 32
        DECOR[name] = (x0, y0, x0 + 32, y0 + 32)
        col = np.array(SWATCH[name], np.float32)
        img[y0:y0 + 32, x0:x0 + 32] = col * (0.85 + 0.3 * np.linspace(1, 0, 32))[:, None, None]
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.4)))
    to_img(img).save(OUT / "bt_decor.png")
    json.dump(DECOR, open(ROOT / "blender/bathroom_decor_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- атлас стиралки и вещей на полу
MISC = {
    "w_panel": (0, 0, 192, 48), "w_body": (0, 48, 192, 224), "w_side": (0, 224, 64, 272),
    "w_ring": (64, 224, 192, 240), "w_rubber": (64, 240, 96, 272), "w_drum": (96, 240, 128, 272),
    "w_glass": (128, 240, 160, 272), "w_laundry": (160, 240, 192, 272), 
    "w_drawer": (8, 6, 74, 44), "w_dial": (91, 11, 117, 37), "shelf_items": (192, 0, 512, 96), "shelf_wood": (192, 96, 512, 128),
    "socket": (192, 128, 256, 160), "basin": (256, 128, 384, 256), "laundry_lid": (384, 128, 512, 224),
    "laundry_side": (384, 224, 512, 288), "basket": (192, 160, 256, 256),
}
MISC_SWATCH = {
    "m_white": (0.86, 0.86, 0.84), "m_dark": (0.12, 0.12, 0.13), "m_grey": (0.50, 0.50, 0.50),
    "m_blue": (0.18, 0.30, 0.55), "m_red": (0.78, 0.16, 0.16), "m_black": (0.05, 0.05, 0.05),
    "m_mop": (0.62, 0.62, 0.58), "m_stick": (0.55, 0.55, 0.60), "m_glass": (0.20, 0.22, 0.24),
    "m_plastic": (0.80, 0.78, 0.72),
}


def washer_parts():
    """Стиралка (фото 03) — части по отдельности, чтобы люк и пульт были объёмными:
    пульт (лоток для порошка, кнопки-«крестовина», табло, кнопка питания, ржавчина по нижнему краю),
    перед корпуса (белый, грязь, ржавые потёки под пультом), бок, серый пластик люка, резина, барабан,
    стекло люка, бельё в барабане."""
    white = np.array([0.80, 0.80, 0.77], np.float32)
    rust = np.array([0.36, 0.20, 0.10], np.float32)
    out = {}

    # пульт 0,60 × 0,15 м → 192 × 48, рисуем в 4 раза крупнее
    k = 4
    im = Image.new("RGB", (192 * k, 48 * k), tuple(int(c * 255) for c in white * 1.02))
    d = ImageDraw.Draw(im)
    g = lambda c: tuple(int(255 * x) for x in c)
    d.rectangle((8 * k, 6 * k, 74 * k, 44 * k), outline=g((0.62, 0.62, 0.60)), width=k)        # лоток
    d.rectangle((9 * k, 37 * k, 73 * k, 43 * k), fill=g((0.70, 0.70, 0.68)))                    # ручка лотка
    for i, (x, y) in enumerate(((18, 14), (36, 14), (54, 14), (18, 24), (36, 24), (54, 24))):  # значки программ
        d.rectangle((x * k, y * k, (x + 6) * k, (y + 1) * k), fill=g((0.35, 0.35, 0.38)))
        d.ellipse(((x - 3) * k, y * k, (x - 2) * k, (y + 1) * k), fill=g((0.35, 0.35, 0.38)))
    cx, cy = 104, 24                                                                           # крестовина
    d.ellipse(((cx - 13) * k, (cy - 13) * k, (cx + 13) * k, (cy + 13) * k), fill=g((0.66, 0.66, 0.66)))
    for dx, dy in ((0, -8), (8, 0), (0, 8), (-8, 0)):
        d.ellipse(((cx + dx - 4) * k, (cy + dy - 4) * k, (cx + dx + 4) * k, (cy + dy + 4) * k), fill=g((0.86, 0.86, 0.85)))
    d.ellipse(((cx - 4) * k, (cy - 4) * k, (cx + 4) * k, (cy + 4) * k), fill=g((0.50, 0.50, 0.52)))
    d.rectangle((124 * k, 13 * k, 164 * k, 26 * k), fill=g((0.10, 0.11, 0.10)))                # табло
    d.rectangle((127 * k, 16 * k, 150 * k, 23 * k), fill=g((0.16, 0.20, 0.17)))
    for i in range(6):                                                                         # кнопки под табло
        d.rectangle(((124 + i * 7) * k, 31 * k, (129 + i * 7) * k, 34 * k), fill=g((0.55, 0.55, 0.56)))
    d.ellipse((174 * k, 16 * k, 184 * k, 26 * k), fill=g((0.12, 0.12, 0.13)))                 # питание
    d.text((166 * k, 31 * k), "~~~", fill=g((0.45, 0.45, 0.47)))
    pan = arr(im.resize((192, 48), Image.LANCZOS))
    pan *= 1.0 + soft_noise(48, 192, 6, 0.05)[..., None]
    t = np.linspace(0, 1, 192)
    edge = np.clip(1.6 * np.exp(-((t - 0.62) / 0.12) ** 2) + 0.5 * np.exp(-((t - 0.12) / 0.2) ** 2), 0, 1)
    for r in range(40, 48):                                                                    # ржавчина по краю
        w = edge * (r - 40) / 8 * (0.6 + 0.4 * soft_noise(1, 192, 2, 1.0)[0])
        pan[r] = pan[r] * (1 - w[:, None]) + rust * w[:, None]
    out["w_panel"] = pan

    # перед корпуса 0,60 × 0,60 м → 192 × 176
    body = np.ones((176, 192, 3), np.float32) * white
    body *= 1.0 + soft_noise(176, 192, 10, 0.05)[..., None]
    body *= 1.0 - 0.10 * np.linspace(0, 1, 176)[:, None, None] ** 2                              # грязнее к полу
    mask = np.zeros((176, 192), np.float32)                                                    # потёки под пультом
    rng = np.random.default_rng(47)
    for x0, ln, wd in ((60, 30, 34), (118, 60, 44), (150, 22, 12), (176, 14, 8)):
        for x in range(max(0, x0 - wd // 2), min(192, x0 + wd // 2)):
            edge = 1 - abs(x - x0) / (wd / 2)
            n = int(ln * edge ** 0.5 * rng.uniform(0.3, 1.0))
            mask[:n, x] = np.maximum(mask[:n, x], (1 - np.arange(n) / max(n, 1)) ** 1.3 * rng.uniform(0.6, 1.0))
    mask[:4] = np.maximum(mask[:4], 0.5)
    mask = arr(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)).convert("RGB"))[..., :1]
    body = body * (1 - 0.85 * mask) + rust * 0.85 * mask
    out["w_body"] = np.clip(body, 0, 1)
    side = np.ones((48, 64, 3), np.float32) * white * 0.97
    side *= 1.0 + soft_noise(48, 64, 6, 0.05)[..., None]
    out["w_side"] = side
    ring = np.ones((16, 128, 3), np.float32) * np.array([0.30, 0.31, 0.33], np.float32)
    ring *= (0.85 + 0.3 * np.linspace(1, 0, 16))[:, None, None]
    out["w_ring"] = ring
    out["w_rubber"] = np.ones((32, 32, 3), np.float32) * np.array([0.13, 0.13, 0.14], np.float32) *         (0.8 + 0.4 * np.linspace(0, 1, 32))[:, None, None]
    yy, xx = np.mgrid[0:32, 0:32]
    drum = np.ones((32, 32, 3), np.float32) * 0.52
    drum[((xx % 6) < 2) & ((yy % 6) < 2)] = 0.18                                                # дырочки барабана
    out["w_drum"] = drum
    gl = np.ones((32, 32, 3), np.float32) * np.array([0.16, 0.18, 0.19], np.float32)
    gl += 0.12 * np.exp(-((xx - yy - 4) / 4.0) ** 2)[..., None]                                 # блик
    out["w_glass"] = gl
    out["w_laundry"] = photo_patch("03_washer_shelf.webp", (220, 860, 275, 905), (32, 32), keep=1.2)
    return out


def make_misc():
    img = np.zeros((512, 512, 3), np.float32) + 0.5
    p1, p3, p4 = "01_sink_mirror.webp", "03_washer_shelf.webp", "04_door_towels.webp"

    def put(name, a):
        x0, y0, x1, y1 = MISC[name]
        img[y0:y1, x0:x1] = a[:y1 - y0, :x1 - x0]

    for name, a in washer_parts().items():
        put(name, a)
    put("shelf_items", photo_patch(p3, (0, 445, 385, 560), (320, 96)))
    put("shelf_wood", photo_patch(p3, (0, 560, 385, 590), (320, 32)))
    put("socket", photo_patch(p3, (105, 628, 172, 662), (64, 32)))
    put("basin", photo_patch(p3, (432, 692, 578, 800), (128, 128)))
    put("laundry_lid", photo_patch(p4, (30, 850, 200, 960), (128, 96)))
    put("laundry_side", photo_patch(p1, (520, 940, 640, 1000), (128, 64), radius=15))
    put("basket", photo_patch(p3, (250, 615, 318, 740), (64, 96)))
    for k, name in enumerate(MISC_SWATCH):
        x0, y0 = 192 + (k % 10) * 32, 256 + (k // 10) * 32
        MISC[name] = (x0, y0, x0 + 32, y0 + 32)
        img[y0:y0 + 32, x0:x0 + 32] = np.array(MISC_SWATCH[name], np.float32) *             (0.85 + 0.3 * np.linspace(1, 0, 32))[:, None, None]
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.4)))
    to_img(img).save(OUT / "bt_misc.png")
    json.dump(MISC, open(ROOT / "blender/bathroom_misc_atlas.json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    make_plaster()
    make_tile_wall()
    make_floor()
    make_ceiling()
    make_fixtures()
    make_decor()
    make_misc()
    print("готово:", ", ".join(f"bt_{n}.png" for n in ("plaster", "tile_wall", "floor", "ceiling")))
