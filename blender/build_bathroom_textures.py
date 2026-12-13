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
  bt_smalls.png     атлас 512×512 мелочей — НАРИСОВАН, без вырезок из фото (решение автора 2026-12-09):
                    этикетки баллончиков, бутылок, тюбиков, банок, кружек; сетка мочалок, плетёнка корзинки,
                    тряпка, салфетки, цвета крышек; прямоугольники — blender/bathroom_smalls_atlas.json
"""
import json
import math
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
    w, h = 240, 240                      # 1,0 × 1,0 м: 3 плитки 33 см в ряд, 2 ряда по 50 см (фото 02, 04:
    cols, rows = 3, 2                    #  плитка высокая, примерно 1 : 1,5; над ванной 5 плиток по длине)
    tw, th = w // cols, h // rows        # 80 × 120 px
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
        ln = int(trng.integers(50, 170))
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
    "enamel_in": (192, 0, 512, 160), "enamel_out": (320, 384, 512, 512), "enamel_bot": (0, 400, 192, 512),
    "bath_rim": (192, 160, 352, 224), "sink_in": (352, 160, 512, 320), "sink_out": (192, 224, 352, 320),
    "chrome": (192, 320, 256, 384), "hose": (256, 320, 320, 384), "drain": (320, 320, 384, 384),
    "knob": (384, 320, 416, 352), "threshold": (416, 320, 512, 352),
    "dark": (384, 352, 416, 384), "white": (416, 352, 448, 384), "rubber": (448, 352, 480, 384),
    "shower_face": (192, 384, 256, 448), "leg": (256, 384, 288, 416), "plastic": (288, 384, 320, 416),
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


def bath_stains(img):
    """Потёки на эмали ванны по путям из blender/bath_stains_uv.json (их считает build_bathroom_fixtures.py):
    мягкая неровная полоса, чуть темнее и рыжее; без файла — чистая ванна."""
    path = ROOT / "blender" / "bath_stains_uv.json"
    if not path.exists():
        return
    srng = np.random.default_rng(83)                     # свой генератор — не сдвигает остальные атласы
    for mk in json.load(open(path, encoding="utf-8")):
        x0, y0, x1, y1 = FIX[mk["reg"]]
        col = np.asarray(mk["color"], np.float32)
        pts = np.asarray(mk["pts"], np.float32)
        acc = np.zeros((y1 - y0, x1 - x0), np.float32)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
        wob = srng.uniform(0.75, 1.25, len(pts))
        for i in range(len(pts) - 1):
            (ax, ay, aw, aa), (bx, by, bw, ba) = pts[i], pts[i + 1]
            dx, dy = bx - ax, by - ay
            ll = max(dx * dx + dy * dy, 1e-6)
            t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / ll, 0, 1)
            d = np.hypot(xx - (ax + t * dx), yy - (ay + t * dy))
            w = (aw * wob[i] + (bw * wob[i + 1] - aw * wob[i]) * t) + 0.5
            a = (aa + (ba - aa) * t) * (np.exp(-1.6 * (d / w) ** 2) + 0.35 * np.exp(-0.25 * (d / w) ** 2))
            acc = np.maximum(acc, a)
        acc *= np.clip(0.8 + soft_noise(y1 - y0, x1 - x0, 4, 0.45, srng), 0.35, 1.15)   # неровная, пятнами
        img[y0:y1, x0:x1] *= 1 - acc[..., None] * (1 - col)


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
    put("enamel_in", enamel((300, 760, 500, 900), 320, 160, grime=0.12))
    eo = enamel((200, 935, 600, 975), 192, 128, grime=0.45)
    eo *= (1 - 0.25 * np.clip(soft_noise(128, 192, 20, 1.5), 0, 1))[..., None]   # ржавые пятна снизу
    put("enamel_out", eo)
    eb = enamel((300, 760, 500, 900), 192, 112) * 0.88                            # дно — как низ стенок
    eb = tint(eb, (0.86, 0.82, 0.70), 0.12)                                       # чуть пожелтело от воды
    eb *= (1 - 0.06 * np.clip(soft_noise(112, 192, 16, 1.5), 0, 1))[..., None]
    put("enamel_bot", eb)
    bath_stains(img)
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
    # без RNG — чтобы не сдвинуть случайные числа остальных атласов
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    rr = np.sqrt((xx - 31.5) ** 2 + (yy - 31.5) ** 2)
    sf = np.clip(0.62 - 0.0045 * rr, 0, 1)[..., None] * np.array([1.0, 1.02, 1.04], np.float32)
    for ring, cnt in ((7, 8), (13, 14), (19, 20), (25, 26)):             # дырочки лейки по кругам
        for k in range(cnt):
            a = 2 * math.pi * (k + 0.5 * (ring % 2)) / cnt
            hx, hy = 31.5 + ring * math.cos(a), 31.5 + ring * math.sin(a)
            d = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2)
            sf[d < 1.3] = (0.10, 0.10, 0.11)
            sf[(d >= 1.3) & (d < 2.0) & (rr < 29)] *= 0.8                # известковый налёт вокруг
    sf[(rr > 28) & (rr < 30.5)] *= 1.35                                  # хромовый ободок
    put("shower_face", np.clip(sf, 0, 1))
    t = np.linspace(1, 0, 32)[:, None, None]
    lg = np.array([0.62, 0.61, 0.58], np.float32) * (0.55 + 0.45 * t)  # крашеная чугунная ножка, низ темнее
    lg = np.broadcast_to(lg, (32, 32, 3)).copy()
    lg[(np.arange(32)[:, None] * 7 + np.arange(32)[None, :] * 13) % 89 < 2] = (0.36, 0.26, 0.20)   # редкие сколы
    put("leg", lg)
    put("plastic", np.array([0.50, 0.51, 0.52], np.float32) * (0.75 + 0.25 * t) * np.ones((32, 32, 3), np.float32))
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.4)))
    to_img(img).save(OUT / "bt_fixtures.png")
    json.dump(FIX, open(ROOT / "blender/bathroom_fixtures_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- атлас навесного и мелочей
DECOR = {
    "mirror": (0, 0, 256, 192), "vent": (256, 0, 320, 112), "lamp": (320, 0, 384, 64),
    "chrome": (384, 0, 448, 64), "glass": (448, 0, 512, 64),
    "towel_green": (0, 192, 128, 384), "towel_grey": (128, 192, 256, 384),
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
    # в стекле — размытое отражение комнаты (фото 01): светлая стена, справа косяк двери и тёмный проём,
    # внизу тёмная полоса — отражение полочки с баночками; человека с фото не берём
    glass = np.array([0.50, 0.53, 0.50], np.float32) * (1.10 - 0.25 * gy) * (1.0 - 0.10 * gx)
    door = (gx > 0.78) & (gx < 0.90)
    glass = np.where(door, glass * 0.55, glass)
    glass = np.where((gx > 0.76) & (gx < 0.79) | (gx > 0.90) & (gx < 0.92), glass * 1.12, glass)
    glass = np.where(gy > 0.82, glass * 0.70, glass)
    glass = glass + 0.06 * np.exp(-((gx - 0.25 - 0.4 * gy) / 0.05) ** 2)          # косой блик
    glass = arr(to_img(np.clip(glass, 0, 1)).filter(ImageFilter.GaussianBlur(2.0)))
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
    put("towel_green", tint(photo_patch(p1, (598, 640, 622, 690), (128, 192), radius=20, keep=1.4) * 1.25, (0.62, 0.82, 0.74), 0.8))
    # серое вафельное полотенце — нарисовано (фото 01, 04): клетка ~1,7 см, светлые рёбра, тёмные ямки,
    # кайма по краю; на фото-вырезке клетка выходила в 3 раза крупнее
    yy, xx = np.mgrid[0:192, 0:128].astype(np.float32)
    rib = ((xx % 4) < 1.2) | ((yy % 4) < 1.2)
    tg = np.where(rib[..., None], np.array([0.50, 0.51, 0.53], np.float32), np.array([0.29, 0.30, 0.32], np.float32))
    tg = tg * (1.0 + soft_noise(192, 128, 24, 0.10)[..., None])
    hem = (yy < 8) | (yy > 183) | (xx < 4) | (xx > 123)
    tg = np.where(hem[..., None], np.array([0.44, 0.45, 0.47], np.float32), tg)
    put("towel_grey", arr(to_img(np.clip(tg, 0, 1)).filter(ImageFilter.GaussianBlur(0.4))))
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
    "w_drawer": (8, 6, 74, 44), "w_dial": (91, 11, 117, 37), "shelf_wood": (192, 96, 512, 128),
    "socket": (192, 128, 256, 160), "laundry_lid": (384, 128, 512, 224),
}
MISC_SWATCH = {
    "m_white": (0.86, 0.86, 0.84), "m_dark": (0.12, 0.12, 0.13), "m_grey": (0.50, 0.50, 0.50),
    "m_blue": (0.18, 0.30, 0.55), "m_red": (0.78, 0.16, 0.16), "m_black": (0.05, 0.05, 0.05),
    "m_mop": (0.62, 0.62, 0.58), "m_stick": (0.55, 0.55, 0.60), "m_glass": (0.20, 0.22, 0.24),
    "m_plastic": (0.80, 0.78, 0.72), "m_tip": (0.85, 0.55, 0.62),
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


def wood_plank(w, h):
    """Сосновая доска (рисованная): светлое дерево, волокна вдоль, пара сучков, темнее к краям."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    grain = np.sin(yy * 0.9 + 3 * np.sin(xx / 37.0) + 1.5 * np.sin(xx / 11.0)) * 0.5 + 0.5
    base = np.array([0.74, 0.58, 0.40], np.float32)
    a = base * (0.85 + 0.18 * grain)[..., None]
    for kx, ky in ((70, 14), (230, 20)):
        r2 = ((xx - kx) / 6.0) ** 2 + ((yy - ky) / 3.0) ** 2
        a *= (1 - 0.35 * np.exp(-r2))[..., None]
    a *= (1 - 0.15 * np.exp(-(np.minimum(yy, h - 1 - yy) / 2.0)))[..., None]
    a *= 1.0 + soft_noise(h, w, 12, 0.05)[..., None]
    return np.clip(a, 0, 1)


def socket_face():
    """Двойная розетка (рисованная): белая рамка, два гнезда с дырочками, тень по краю."""
    im = Image.new("RGB", (256, 128), _rgb((0.90, 0.90, 0.87)))
    d = ImageDraw.Draw(im)
    d.rectangle((2, 2, 253, 125), outline=_rgb((0.70, 0.70, 0.68)), width=4)
    for cx in (68, 188):
        d.ellipse((cx - 46, 18, cx + 46, 110), fill=_rgb((0.80, 0.80, 0.78)), outline=_rgb((0.62, 0.62, 0.60)), width=3)
        for dx in (-16, 16):
            d.ellipse((cx + dx - 7, 57, cx + dx + 7, 71), fill=_rgb((0.10, 0.10, 0.10)))
    a = arr(im.resize((64, 32), Image.LANCZOS))
    return a * (1.0 + soft_noise(32, 64, 6, 0.04)[..., None])


def laundry_lid():
    """Крышка корзины для белья (рисованная, по фото 01, 04): белый пластик, выпуклая середина,
    пять косых прорезей у переднего левого края, грязь по краю. Низ картинки — перед корзины."""
    im = Image.new("RGB", (512, 384), _rgb((0.90, 0.90, 0.88)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, 472, 344), 40, outline=_rgb((0.76, 0.76, 0.74)), width=6)     # выпуклая панель
    d.rounded_rectangle((300, 120, 440, 300), 30, fill=_rgb((0.86, 0.86, 0.84)))              # углубление под руку
    for k in range(5):
        x, y = 70 + k * 14, 210 + k * 22
        d.polygon([(x, y), (x + 150, y - 26), (x + 150, y - 14), (x, y + 12)], fill=_rgb((0.20, 0.20, 0.21)))
    d.rectangle((0, 0, 511, 383), outline=_rgb((0.72, 0.72, 0.70)), width=12)
    a = arr(im.resize((128, 96), Image.LANCZOS))
    return a * (1.0 + soft_noise(96, 128, 8, 0.05)[..., None])


def make_misc():
    img = np.zeros((512, 512, 3), np.float32) + 0.5
    p1, p3, p4 = "01_sink_mirror.webp", "03_washer_shelf.webp", "04_door_towels.webp"

    def put(name, a):
        x0, y0, x1, y1 = MISC[name]
        img[y0:y1, x0:x1] = a[:y1 - y0, :x1 - x0]

    for name, a in washer_parts().items():
        put(name, a)
    put("shelf_wood", wood_plank(320, 32))
    put("socket", socket_face())
    put("laundry_lid", laundry_lid())
    for k, name in enumerate(MISC_SWATCH):
        x0, y0 = 192 + (k % 10) * 32, 256 + (k // 10) * 32
        MISC[name] = (x0, y0, x0 + 32, y0 + 32)
        img[y0:y0 + 32, x0:x0 + 32] = np.array(MISC_SWATCH[name], np.float32) *             (0.85 + 0.3 * np.linspace(1, 0, 32))[:, None, None]
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.4)))
    to_img(img).save(OUT / "bt_misc.png")
    json.dump(MISC, open(ROOT / "blender/bathroom_misc_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- атлас мелочей (рисованный)
def _rgb(c):
    return tuple(int(255 * max(0.0, min(1.0, x))) for x in c)


def wrap_label(base, label=None, band=(0.25, 0.75), text=(0.15, 0.15, 0.15), lines=4, logo=None, stripe=None,
               metal=False, glass=False, size=64):
    """Этикетка для тела вращения: u — по кругу (перед вещи — u = 0,75), v — снизу вверх.
    База с мягким бликом слева от переда и тенью сзади, полоса этикетки, строки «текста», кружок-логотип."""
    k = 4
    n = size * k
    im = Image.new("RGB", (n, n), _rgb(base))
    d = ImageDraw.Draw(im)
    row = lambda v: int((1 - v) * n)
    col = lambda u: int(u * n)
    if label:
        d.rectangle((col(0.52), row(band[1]), col(0.98), row(band[0])), fill=_rgb(label))
    if stripe:
        c, v0, v1 = stripe
        d.rectangle((0, row(v1), n, row(v0)), fill=_rgb(c))
    if logo:
        cy = (band[0] + band[1]) / 2 + (band[1] - band[0]) * 0.22
        r = (band[1] - band[0]) * 0.16 * n
        d.ellipse((col(0.75) - r, row(cy) - r, col(0.75) + r, row(cy) + r), fill=_rgb(logo))
    for i in range(lines):                                       # строки текста под логотипом
        v = band[0] + (band[1] - band[0]) * (0.18 + 0.12 * i)
        w = 0.16 - 0.03 * (i % 2)
        d.rectangle((col(0.75 - w / 2), row(v + 0.018), col(0.75 + w / 2), row(v)), fill=_rgb(text))
    a = arr(im.resize((size, size), Image.LANCZOS))
    u = np.linspace(0, 1, size)[None, :, None]
    if metal or glass:
        sh = 0.70 + 0.55 * np.exp(-((u - 0.66) / 0.05) ** 2) + 0.25 * np.exp(-((u - 0.86) / 0.04) ** 2) \
            - 0.25 * np.exp(-(((u - 0.25) % 1.0) / 0.2) ** 2)
    else:
        sh = 0.82 + 0.30 * np.exp(-((u - 0.66) / 0.08) ** 2) - 0.15 * np.exp(-((u - 0.25) / 0.2) ** 2)
    a = a * sh
    a *= 1.0 + soft_noise(size, size, 8, 0.03)[..., None]
    return np.clip(a, 0, 1)


def net_pattern(base, line, size=64, cell=6, soft=True):
    """Сетка мочалки/авоськи: ромбики, тени в ячейках."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    a = ((xx + yy) % cell < 1.6) | ((xx - yy) % cell < 1.6)
    out = np.ones((size, size, 3), np.float32) * np.array(line, np.float32)
    out[~a] = np.array(base, np.float32)
    out *= 0.85 + 0.3 * soft_noise(size, size, 10, 0.5)[..., None] if soft else 1
    return np.clip(out, 0, 1)


def weave(size=64):
    """Плетёнка корзинки: ряды «прутьев», каждый второй сдвинут."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    rowi = (yy // 6).astype(int)
    ph = (xx + (rowi % 2) * 4) % 8
    bump = 0.75 + 0.35 * np.sin(ph / 8 * math.pi) * np.sin((yy % 6) / 6 * math.pi)
    base = np.array([0.62, 0.47, 0.30], np.float32)
    out = base * bump[..., None]
    out[(xx % 8 < 1)] *= 0.7
    return np.clip(out, 0, 1)


SMALLS_SPEC = [
    # имя, функция-рисовалка
    ("can_red", lambda: wrap_label((0.72, 0.10, 0.12), None, (0.2, 0.85), (0.95, 0.92, 0.85), 4, (0.95, 0.80, 0.35),
                                   ((0.85, 0.70, 0.30), 0.05, 0.12), metal=True)),
    ("can_plum", lambda: wrap_label((0.36, 0.08, 0.20), None, (0.2, 0.85), (0.85, 0.70, 0.40), 5, (0.85, 0.70, 0.40),
                                    ((0.20, 0.05, 0.12), 0.0, 0.08), metal=True)),
    ("can_gold", lambda: wrap_label((0.80, 0.64, 0.28), None, (0.2, 0.85), (0.25, 0.18, 0.10), 4, (0.95, 0.90, 0.80),
                                    ((0.55, 0.40, 0.15), 0.85, 0.92), metal=True)),
    ("can_black", lambda: wrap_label((0.09, 0.09, 0.10), None, (0.25, 0.85), (0.70, 0.72, 0.75), 3, (0.20, 0.45, 0.85),
                                     ((0.55, 0.57, 0.60), 0.08, 0.12), metal=True)),
    ("can_black2", lambda: wrap_label((0.12, 0.12, 0.13), None, (0.2, 0.8), (0.85, 0.30, 0.20), 4, (0.85, 0.85, 0.85),
                                      metal=True)),
    ("bottle_navy", lambda: wrap_label((0.08, 0.10, 0.26), (0.96, 0.78, 0.18), (0.18, 0.66), (0.15, 0.12, 0.10), 4,
                                       (0.80, 0.20, 0.15))),
    ("bottle_red", lambda: wrap_label((0.75, 0.12, 0.13), (0.95, 0.93, 0.90), (0.22, 0.70), (0.70, 0.12, 0.12), 4,
                                      (0.20, 0.20, 0.25))),
    ("bottle_teal", lambda: wrap_label((0.15, 0.55, 0.55), (0.92, 0.95, 0.95), (0.25, 0.70), (0.15, 0.40, 0.45), 3,
                                       (0.95, 0.70, 0.20))),
    ("pump_white", lambda: wrap_label((0.93, 0.93, 0.91), (0.92, 0.48, 0.62), (0.15, 0.60), (0.98, 0.95, 0.95), 4,
                                      (0.35, 0.70, 0.40))),
    ("tube_white", lambda: wrap_label((0.92, 0.92, 0.90), None, (0.3, 0.85), (0.20, 0.45, 0.55), 5, (0.20, 0.55, 0.65),
                                      ((0.20, 0.55, 0.65), 0.0, 0.12))),
    ("tube_paste", lambda: wrap_label((0.93, 0.93, 0.93), None, (0.25, 0.85), (0.15, 0.30, 0.70), 3, (0.85, 0.12, 0.15),
                                      ((0.15, 0.35, 0.80), 0.40, 0.52))),
    ("jar_cream", lambda: wrap_label((0.94, 0.94, 0.92), (0.14, 0.34, 0.74), (0.25, 0.80), (0.95, 0.95, 0.95), 3,
                                     (0.95, 0.95, 0.95))),
    ("jar_pink", lambda: wrap_label((0.90, 0.78, 0.74), (0.95, 0.95, 0.93), (0.30, 0.75), (0.70, 0.40, 0.45), 3, None)),
    ("candle", lambda: wrap_label((0.55, 0.06, 0.08), None, (0.4, 0.6), (0.65, 0.10, 0.12), 0, None,
                                  ((0.80, 0.25, 0.22), 0.85, 1.0), glass=True)),
    ("mug_pic", lambda: wrap_label((0.96, 0.86, 0.38), (0.25, 0.50, 0.85), (0.15, 0.85), (0.95, 0.30, 0.25), 2,
                                   (0.98, 0.95, 0.90))),
    ("mug_blue", lambda: wrap_label((0.20, 0.36, 0.72), None, (0.3, 0.7), (0.20, 0.36, 0.72), 0, None,
                                    ((0.95, 0.95, 0.95), 0.88, 0.94))),
    ("cup_white", lambda: wrap_label((0.92, 0.92, 0.90), None, (0.3, 0.7), (0.9, 0.9, 0.9), 0, None)),
    ("cup_mint", lambda: wrap_label((0.55, 0.82, 0.74), None, (0.3, 0.7), (0.5, 0.8, 0.7), 0, None)),
    ("cup_orange", lambda: wrap_label((0.92, 0.48, 0.12), None, (0.3, 0.7), (0.9, 0.5, 0.1), 0, None,
                                      ((0.20, 0.20, 0.25), 0.55, 0.65))),
    ("glass", lambda: wrap_label((0.62, 0.68, 0.70), None, (0.3, 0.7), (0.6, 0.6, 0.6), 0, None, glass=True)),
    ("soap_red", lambda: wrap_label((0.78, 0.13, 0.16), None, (0.3, 0.7), (0.7, 0.1, 0.1), 0, None)),
    ("soap_bar", lambda: wrap_label((0.93, 0.86, 0.70), None, (0.3, 0.7), (0.9, 0.8, 0.7), 0, None)),
    ("plastic", lambda: wrap_label((0.86, 0.84, 0.78), None, (0.3, 0.7), (0.8, 0.8, 0.8), 0, None)),
    ("dark_bucket", lambda: wrap_label((0.14, 0.14, 0.16), None, (0.3, 0.7), (0.1, 0.1, 0.1), 0, None)),
    ("spray_white", lambda: wrap_label((0.94, 0.94, 0.94), (0.30, 0.60, 0.85), (0.20, 0.55), (0.95, 0.95, 0.95), 3,
                                       (0.95, 0.30, 0.25))),
    ("loofah_white", lambda: net_pattern((0.80, 0.78, 0.74), (0.97, 0.96, 0.93))),
    ("loofah_pink", lambda: net_pattern((0.75, 0.25, 0.48), (0.96, 0.52, 0.70))),
    ("net_brown", lambda: net_pattern((0.42, 0.24, 0.20), (0.80, 0.55, 0.48), cell=8)),
    ("wicker", weave),
    ("can_white", lambda: wrap_label((0.94, 0.93, 0.90), None, (0.2, 0.85), (0.80, 0.62, 0.25), 4, (0.85, 0.68, 0.30),
                                     ((0.85, 0.68, 0.30), 0.85, 0.92), metal=True)),
    ("mug_black", lambda: wrap_label((0.08, 0.08, 0.09), None, (0.3, 0.7), (0.1, 0.1, 0.1), 0, None)),
    ("bottle_blue", lambda: wrap_label((0.12, 0.35, 0.50), (0.92, 0.95, 0.96), (0.25, 0.60), (0.10, 0.30, 0.60), 3,
                                       (0.90, 0.25, 0.30))),
    ("wipes", lambda: wrap_label((0.92, 0.95, 0.98), (0.25, 0.50, 0.85), (0.20, 0.80), (0.95, 0.97, 1.0), 2,
                                 (0.95, 0.97, 1.0))),
    ("cardboard", lambda: wrap_label((0.62, 0.46, 0.30), (0.92, 0.88, 0.80), (0.35, 0.75), (0.30, 0.22, 0.15), 3,
                                     None)),
]


def tissue_box(size=64):
    im = Image.new("RGB", (size * 4, size * 4), _rgb((0.92, 0.88, 0.92)))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(5)
    for _ in range(26):                                            # цветочки
        x, y = rng.uniform(0, size * 4, 2)
        c = [(0.85, 0.45, 0.65), (0.55, 0.70, 0.90), (0.95, 0.80, 0.40)][int(rng.integers(3))]
        for a in range(5):
            dx, dy = 7 * math.cos(a * 1.256), 7 * math.sin(a * 1.256)
            d.ellipse((x + dx - 6, y + dy - 6, x + dx + 6, y + dy + 6), fill=_rgb(c))
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=_rgb((0.98, 0.95, 0.80)))
    return arr(im.resize((size, size), Image.LANCZOS))


def pill_box(size=64):
    im = Image.new("RGB", (size * 4, size * 4), _rgb((0.95, 0.95, 0.94)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 150, 256, 200), fill=_rgb((0.20, 0.62, 0.40)))
    d.text((30, 40), "+", fill=_rgb((0.85, 0.15, 0.15)))
    d.rectangle((30, 60, 70, 100), fill=_rgb((0.85, 0.15, 0.15)))
    d.rectangle((44, 46, 56, 114), fill=_rgb((0.85, 0.15, 0.15)))
    d.rectangle((16, 54, 84, 106), outline=_rgb((0.85, 0.15, 0.15)))
    for i in range(4):
        d.rectangle((110, 50 + 18 * i, 230 - 20 * (i % 2), 58 + 18 * i), fill=_rgb((0.35, 0.35, 0.38)))
    return arr(im.resize((size, size), Image.LANCZOS))


def rag(size=64):
    a = np.ones((size, size, 3), np.float32) * np.array([0.72, 0.32, 0.28], np.float32)
    yy, xx = np.mgrid[0:size, 0:size]
    a[(xx % 16 < 3) | (yy % 16 < 3)] = np.array([0.88, 0.80, 0.70], np.float32)     # клетка
    a *= 0.8 + 0.35 * soft_noise(size, size, 6, 0.6)[..., None]
    return np.clip(a, 0, 1)


def make_smalls():
    img = np.zeros((512, 512, 3), np.float32) + 0.5
    atlas = {}
    spec = SMALLS_SPEC + [("tissue", tissue_box), ("pills", pill_box), ("rag", rag)]
    for i, (name, fn) in enumerate(spec):
        x0, y0 = (i % 8) * 64, (i // 8) * 64
        atlas[name] = (x0, y0, x0 + 64, y0 + 64)
        img[y0:y0 + 64, x0:x0 + 64] = fn()[:64, :64]
    sw = {                                                         # крышки, ручки щёток, щетина — плашки 16×16
        "s_white": (0.93, 0.93, 0.92), "s_black": (0.07, 0.07, 0.08), "s_grey": (0.50, 0.51, 0.53),
        "s_chrome": (0.78, 0.80, 0.82), "s_red": (0.82, 0.14, 0.14), "s_blue": (0.20, 0.45, 0.85),
        "s_mint": (0.45, 0.82, 0.70), "s_pink": (0.92, 0.45, 0.65), "s_yellow": (0.95, 0.80, 0.20),
        "s_gold": (0.85, 0.68, 0.30), "s_orange": (0.95, 0.52, 0.15), "s_green": (0.30, 0.65, 0.35),
        "s_purple": (0.55, 0.30, 0.65), "s_wax": (0.95, 0.90, 0.80), "s_paper": (0.98, 0.98, 0.97),
        "s_teal": (0.15, 0.55, 0.55), "s_brown": (0.40, 0.26, 0.16), "s_navy": (0.08, 0.10, 0.26),
        "s_cream": (0.86, 0.84, 0.78), "s_plum": (0.36, 0.08, 0.20),
    }
    y0 = 512 - 64
    for i, (name, c) in enumerate(sw.items()):
        x, y = (i % 32) * 16, y0 + (i // 32) * 16
        atlas[name] = (x, y, x + 16, y + 16)
        img[y:y + 16, x:x + 16] = np.array(c, np.float32) * (0.9 + 0.2 * np.linspace(1, 0, 16))[:, None, None]
    to_img(img).save(OUT / "bt_smalls.png")
    json.dump(atlas, open(ROOT / "blender/bathroom_smalls_atlas.json", "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    make_plaster()
    make_tile_wall()
    make_floor()
    make_ceiling()
    make_fixtures()
    make_decor()
    make_misc()
    make_smalls()
    print("готово:", ", ".join(f"bt_{n}.png" for n in ("plaster", "tile_wall", "floor", "ceiling")))
