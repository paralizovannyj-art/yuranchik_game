"""Текстуры коробки ванной из фото автора (docs/references/bathroom).

Запуск из корня проекта:  python blender/build_bathroom_textures.py
Нужны Pillow и numpy. Пишет в locations/apartment/textures/:
  bt_plaster.png    штукатурка «шуба» с пятнами сырости, 256 px = 1 м
                    (пятна и цвет — фото 02, рельеф — фото 04)
  bt_tile_wall.png  бледно-зелёная плитка 25 × 35 см, 4 × 2 плитки, 256 × 224 px = 1,0 × 0,7 м
                    (фото 02 и 04), ржавые потёки по швам, сколы
  bt_floor.png      светлая плитка 30 см, 4 × 4 = 256 px = 1,2 м (поверхность — фото 04)
  bt_ceiling.png    белый потолок, жёлтые пятна сырости, 256 px = 2 м (фото 01/02)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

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
    w, h = 256, 224                      # 1,0 × 0,7 м: 4 плитки 25 см в ряд, 2 ряда по 35 см
    cols, rows = 4, 2
    tw, th = w // cols, h // rows        # 64 × 112 px
    src = arr(load("02_bath.webp").crop((165, 400, 232, 555)))  # одна чистая плитка над ванной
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
        ln = int(trng.integers(30, 110))
        for y in range(y0, y0 + ln):
            yy = y % h
            fade = 1.0 - (y - y0) / ln
            xs = (x + int(round(np.sin(y * 0.15) * 0.8))) % w
            img[yy, xs] *= 1.0 - 0.45 * fade * np.array([0.85, 1.0, 1.1], np.float32)
            img[yy, (xs + 1) % w] *= 1.0 - 0.2 * fade
    # сколы на углах двух плиток
    for (cx, cy) in ((tw * 2, th), (tw * 3, 0)):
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


if __name__ == "__main__":
    make_plaster()
    make_tile_wall()
    make_floor()
    make_ceiling()
    print("готово:", ", ".join(f"bt_{n}.png" for n in ("plaster", "tile_wall", "floor", "ceiling")))
