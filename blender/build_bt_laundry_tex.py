"""Текстура мокрого белья в барабане стиралки ванной: locations/apartment/textures/bt_laundry.png (192 × 128).

Шесть тканей по 64 × 64 (порядок плиток — TILES, координаты — в blender/build_bt_washer_laundry.py):
джинса, красное махровое полотенце, белая футболка в полоску, серый вязаный свитер, тёмно-зелёная футболка,
чёрный носок. Всё нарисовано: база → складки (мягкие тени и светлые гребни) → фактура ткани.
Бельё мокрое — цвета чуть темнее и насыщеннее сухих.
Запуск: python blender/build_bt_laundry_tex.py
"""
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "locations", "apartment", "textures", "bt_laundry.png")
T = 64
TILES = ["denim", "towel", "tee_stripe", "sweater", "tee_green", "sock"]   # слева направо, сверху вниз, по 3 в ряд
rng = np.random.default_rng(7)


def smooth_noise(scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((T // scale + 2, T // scale + 2))
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((T + 2 * scale, T + 2 * scale), Image.BICUBIC)
    return np.asarray(img, np.float32)[scale:scale + T, scale:scale + T] / 255.0


def folds(seed):
    """Складки: вытянутые мягкие волны, перекрученные шумом; тёмные впадины и светлые гребни."""
    y, x = np.mgrid[0:T, 0:T].astype(np.float32) / T
    warp = smooth_noise(16, seed) * 2.0
    a = rng.uniform(0, np.pi)
    w = np.sin((x * np.cos(a) + y * np.sin(a)) * 9.0 + warp * 3.0)
    w2 = np.sin((x * np.cos(a + 1.3) + y * np.sin(a + 1.3)) * 5.0 + warp * 2.0)
    f = 0.6 * w + 0.4 * w2
    shade = 1.0 + 0.16 * f
    crease = np.clip(-f - 0.55, 0, 1) * 0.9            # глубокие заломы
    return shade - crease * 0.35


def tile(kind, seed):
    y, x = np.mgrid[0:T, 0:T]
    grain = rng.random((T, T)).astype(np.float32)
    if kind == "denim":
        base = np.array([58, 78, 118], np.float32)
        twill = ((x + y) % 4 < 2).astype(np.float32)
        col = base * (0.9 + 0.12 * twill)[..., None] + (grain[..., None] - 0.5) * 18
        col += (smooth_noise(8, seed + 1)[..., None] - 0.5) * np.array([20, 22, 26])   # потёртости
    elif kind == "towel":
        base = np.array([150, 38, 40], np.float32)
        terry = np.asarray(Image.fromarray((grain * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)),
                           np.float32) / 255
        col = base * (0.75 + 0.45 * terry)[..., None]
    elif kind == "tee_stripe":
        base = np.array([196, 196, 190], np.float32)
        stripe = ((y // 5) % 3 == 0)
        col = np.where(stripe[..., None], np.array([70, 84, 118], np.float32), base)
        col = col + (grain[..., None] - 0.5) * 10
    elif kind == "sweater":
        base = np.array([108, 106, 102], np.float32)
        knit = np.abs(((x % 4) - 1.5)) / 1.5 * 0.5 + ((y % 3) == 0) * 0.3
        col = base * (0.85 + 0.25 * knit)[..., None] + (grain[..., None] - 0.5) * 12
    elif kind == "tee_green":
        base = np.array([40, 72, 52], np.float32)
        col = base + (grain[..., None] - 0.5) * 10
    else:  # sock
        base = np.array([32, 31, 34], np.float32)
        rib = ((x % 3) == 0)
        col = base * (1.0 + 0.25 * rib)[..., None] + (grain[..., None] - 0.5) * 8
    col = col * folds(seed)[..., None]
    col = col * np.array([0.86, 0.87, 0.9])                # мокрое — темнее, чуть холоднее
    return np.clip(col, 0, 255)


def main():
    atlas = np.zeros((128, 192, 3), np.float32)
    for i, k in enumerate(TILES):
        cx, cy = (i % 3) * T, (i // 3) * T
        atlas[cy:cy + T, cx:cx + T] = tile(k, 100 + i)
    Image.fromarray(atlas.astype(np.uint8), "RGB").save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
