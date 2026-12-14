"""Текстуры двойной розетки над стиралкой и вилки стиралки (по фото автора 2026-12-14,
docs/references/bathroom/06_washer_socket.png).

Рисуются кодом, как у полок (помощники — из build_bt_corner_shelf_tex.py): белый пластик пожелтел,
серые захватанные пятна вокруг гнёзд, пыль по краям рамки; в гнёздах — тени и две чёрные дырки;
вилка белая с рифлёной ручкой, провод белый, снизу запылённый.
Пишет locations/apartment/textures/bt_socket.png (256 × 256) и blender/bt_socket_atlas.json
(их читает build_bt_socket.py).

Запуск обычным Python (нужны Pillow и numpy):
    python blender/build_bt_socket_tex.py
"""
import json
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXD = os.path.join(ROOT, "locations", "apartment", "textures")
lib = {"__name__": "bt_cs_tex_lib", "__file__": os.path.join(ROOT, "blender", "build_bt_corner_shelf_tex.py")}
exec(open(lib["__file__"], encoding="utf-8").read(), lib)
noise, grime = lib["noise"], lib["grime"]
random.seed(61)

S = 256
ITEMS = {                                    # x, y, w, h
    "frame": (0, 0, 128, 64),
    "cup_bottom": (128, 0, 64, 64),
    "plug_side": (0, 64, 128, 32),
    "cord": (128, 64, 64, 32),
    "frame_side": (0, 96, 64, 16),
    "cup": (64, 96, 64, 16),
    "silver": (128, 96, 16, 16),
    "white": (144, 96, 16, 16),
    "dark": (160, 96, 16, 16),
}
WHITE = np.array((226, 222, 210), np.float32)          # пожелтевший белый пластик


def plastic(w, h, seed, base=WHITE, var=0.035):
    n = noise(h, w, 8, 3, seed)
    a = np.ones((h, w, 3), np.float32) * base * (1.0 - var + 2 * var * n)[..., None]
    return a


def frame():
    """Рамка на две розетки: два квадратных поля, между ними шов; захватано вокруг гнёзд, по краю пыль."""
    w, h = 128, 64
    a = plastic(w, h, 3)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy])
    a *= (0.86 + 0.14 * np.clip(edge / 6.0, 0, 1))[..., None]                  # мягкая тень к краю
    for cx in (32, 96):                                                         # серые пальцы вокруг гнезда
        r = np.hypot(xx - cx, yy - 32)                                          # гнездо Ø 39 мм ≈ радиус 17 px
        smudge = np.clip(1 - (r - 17) / 13, 0, 1) * (0.5 + 0.5 * noise(h, w, 6, 3, cx))
        a *= (1 - 0.22 * smudge)[..., None]
        a *= (1 - 0.35 * np.clip(1 - np.abs(r - 18.5) / 2.0, 0, 1))[..., None]  # тень у края гнезда
    a[:, 63:65] *= 0.82                                                         # шов между полями
    for (x0, x1) in ((4, 60), (68, 124)):                                       # квадратные поля чуть светлее
        a[4:60, x0:x1] *= 1.03
        a[4:60, x0] *= 0.9
        a[59, x0:x1] *= 0.9
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return grime(im, 0.35, 11, bottom=0.25, spots=4, scratches=3, light=True)


def frame_side():
    a = plastic(64, 16, 5) * 0.9
    a[12:] *= 0.8
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def cup_bottom():
    """Дно гнезда: две дырки (Ø 4,8 мм через 19 мм), вокруг тень; пыль."""
    w = h = 64
    a = plastic(w, h, 7) * 0.8
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot(xx - 31.5, yy - 31.5)
    a *= (1 - 0.35 * np.clip((r - 18) / 14, 0, 1))[..., None]                 # к стенке темнее
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for cx in (15.5, 47.5):
        d.ellipse((cx - 6, 31.5 - 6, cx + 6, 31.5 + 6), fill=(150, 146, 136))
        d.ellipse((cx - 4.2, 31.5 - 4.2, cx + 4.2, 31.5 + 4.2), fill=(12, 12, 12))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    return grime(im, 0.4, 13, spots=2, light=True)


def cup():
    """Стенка гнезда (v = 0 у дна, 1 — у края): у дна темно."""
    a = plastic(64, 16, 9)
    t = np.linspace(0, 1, 16)[:, None]                                          # строка 0 — край (v = 1)
    a *= (0.95 - 0.45 * t)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def plug_side():
    """Вилка: u — вокруг, v — от стены к торцу. Сзади гладкая, на ручке рифление, торец захватан."""
    w, h = 128, 32
    a = plastic(w, h, 17)
    v = 1 - np.linspace(0, 1, h)[:, None]                                       # 0 у стены, 1 у торца
    grip = (v > 0.35) & (v < 0.85)
    rib = 0.5 + 0.5 * np.cos(np.arange(w) * 2 * np.pi / 4.0)[None, :]
    a *= np.where(grip, 1 - 0.13 * rib, 1.0)[..., None]
    a *= (1 - 0.18 * np.clip((v - 0.85) / 0.15, 0, 1) * noise(h, w, 5, 2, 4))[..., None]
    a *= (0.85 + 0.15 * np.clip(v / 0.12, 0, 1))[..., None]                      # тень у рамки
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return grime(im, 0.3, 19, light=True)


def cord():
    """Провод: u — вокруг, v — вдоль (0 — у вилки). Пыль ложится сверху, книзу провод серее."""
    w, h = 64, 32
    a = plastic(w, h, 23, base=np.array((218, 216, 206), np.float32))
    u = np.arange(w)[None, :] / w
    a *= (0.88 + 0.12 * np.cos((u - 0.5) * 2 * np.pi))[..., None]
    v = 1 - np.linspace(0, 1, h)[:, None]
    a *= (1 - 0.18 * v)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return grime(im, 0.45, 29, spots=3, light=True)


def swatch(col, seed):
    a = np.ones((16, 16, 3), np.float32) * np.array(col, np.float32)
    a *= (0.94 + 0.12 * np.random.default_rng(seed).random((16, 16)))[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main():
    atlas = Image.new("RGB", (S, S), (128, 128, 128))
    parts = {"frame": frame(), "cup_bottom": cup_bottom(), "plug_side": plug_side(), "cord": cord(),
             "frame_side": frame_side(), "cup": cup(), "silver": swatch((170, 168, 160), 1),
             "white": swatch(tuple(WHITE), 2), "dark": swatch((20, 20, 20), 3)}
    for n, im in parts.items():
        x, y, w, h = ITEMS[n]
        atlas.paste(im.resize((w, h)) if im.size != (w, h) else im, (x, y))
    atlas.save(os.path.join(TEXD, "bt_socket.png"))
    json.dump({"items": {"size": S, "regions": ITEMS}}, open(os.path.join(ROOT, "blender", "bt_socket_atlas.json"), "w",
                                                            encoding="utf-8"), indent=1)
    print("ok")


if __name__ == "__main__":
    main()
