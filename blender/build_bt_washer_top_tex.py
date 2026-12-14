"""Текстуры вещей на стиралке (по фото автора 2026-12-14, docs/references/bathroom/07_washer_top.webp).

Рисуются кодом, как у полок (помощники — из build_bt_corner_shelf_tex.py), с грязью и потёртостями.
Пишет locations/apartment/textures/bt_wt_items.png (512 × 512, RGBA: прозрачность нужна тазу, плетёнке,
перьям и пятнам на крышке) и blender/bt_washer_top_atlas.json (его читает build_bt_washer_top.py).

  tub          — мутный прозрачный таз: пожелтел, бурые потёки и налёт, белая наклейка;
  wicker       — плетёный поднос: прутья крест-накрест, сквозь дырки видно; wicker_bottom — дно плотнее;
  bin / bin_in — бежевая тканевая корзинка снаружи / внутри;
  egg_front    — бок коробки из-под яиц с окошками (видны бурые яйца); egg_side, egg_flap — серый картон;
  cord_white / cord_black — провода; device — чёрная ручка плойки; feather — чёрные перья ушек;
  spray        — белая бутылка пульверизатора с наклейкой; box_teal, box_white — коробочки в корзинке;
  stains       — пятна на крышке стиралки: серые разводы, бурые точки, бирюзовый мазок, пыль у стены.

Запуск обычным Python (нужны Pillow и numpy):
    python blender/build_bt_washer_top_tex.py
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXD = os.path.join(ROOT, "locations", "apartment", "textures")
lib = {"__name__": "bt_cs_tex_lib", "__file__": os.path.join(ROOT, "blender", "build_bt_corner_shelf_tex.py")}
exec(open(lib["__file__"], encoding="utf-8").read(), lib)
noise, grime, text_lines = lib["noise"], lib["grime"], lib["text_lines"]
random.seed(71)
S = 512

ITEMS = {                                      # x, y, w, h
    "stains": (0, 0, 256, 192),
    "tub": (256, 0, 128, 96),
    "wicker": (384, 0, 128, 64),
    "wicker_bottom": (384, 64, 64, 64),
    "egg_front": (448, 64, 64, 128),
    "bin": (256, 96, 128, 64),
    "bin_in": (384, 128, 64, 64),
    "egg_side": (0, 192, 64, 128),
    "spray": (64, 192, 64, 128),
    "egg_flap": (128, 192, 64, 64),
    "feather": (192, 192, 64, 64),
    "device": (256, 160, 64, 32),
    "box_teal": (320, 160, 64, 32),
    "box_white": (128, 256, 64, 32),
    "cord_white": (192, 256, 32, 32),
    "cord_black": (224, 256, 32, 32),
    "red": (256, 192, 16, 16),
    "white": (272, 192, 16, 16),
    "black": (288, 192, 16, 16),
    "grey": (304, 192, 16, 16),
    "silver": (320, 192, 16, 16),
    "egg": (336, 192, 16, 16),
}


def base(w, h, col, var=0.06, seed=0, scale=8):
    n = noise(h, w, scale, 3, seed)
    return np.ones((h, w, 3), np.float32) * np.array(col, np.float32) * (1 - var + 2 * var * n)[..., None]


def rgba(a, alpha=None):
    h, w = a.shape[:2]
    al = np.full((h, w), 255.0) if alpha is None else alpha
    return Image.fromarray(np.dstack([np.clip(a, 0, 255), np.clip(al, 0, 255)]).astype(np.uint8), "RGBA")


def tub():
    """u — вокруг, v снизу (дно) вверх (кромка). Мутный, внизу бурый налёт, потёки сверху вниз."""
    w, h = 128, 96
    a = base(w, h, (222, 216, 192), 0.05, 3)
    al = np.full((h, w), 95.0)
    v = 1 - np.linspace(0, 1, h)[:, None]                         # 0 — центр дна, 1 — кромка
    n = noise(h, w, 6, 3, 5)
    dirt = np.clip((0.45 - v) / 0.45, 0, 1) * (0.4 + 0.6 * n)     # налёт на дне и внизу стенок
    rr = random.Random(7)
    streak = np.zeros((h, w))
    for _ in range(26):                                           # потёки от кромки вниз
        x0, ln, wd = rr.uniform(0, w), rr.uniform(0.3, 0.8), rr.uniform(0.6, 2.2)
        xx = np.arange(w)[None, :]
        streak += np.exp(-((xx - x0) / wd) ** 2) * ((v > 1 - ln) & (v < 0.97)) * rr.uniform(0.3, 0.8)
    dirt = np.clip(dirt + streak * 0.7, 0, 1)
    a = a * (1 - dirt[..., None]) + np.array((120, 92, 58), np.float32) * dirt[..., None]
    al = al + 140 * dirt
    rim = v > 0.94                                                # толстая кромка плотнее
    a[rim[:, 0]] *= 1.02
    al[rim[:, 0]] = 190
    im = rgba(a, al)
    d = ImageDraw.Draw(im)
    d.rectangle((70, 30, 96, 52), fill=(238, 236, 228, 235))      # наклейка на боку
    text_lines(d, (73, 33, 93, 49), (90, 90, 90, 255), 4, 11, h=1, gap=2)
    return im


def wicker():
    """Решётка из прутьев: дырки прозрачные (вырез по маске); вверху — плотный обод."""
    w, h = 128, 64
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s1 = np.abs(((xx + yy) % 10) - 5) < 1.7
    s2 = np.abs(((xx - yy) % 10) - 5) < 1.7
    m = s1 | s2
    rim = yy < 7
    base_c = base(w, h, (128, 88, 52), 0.12, 9, 4)
    shade = np.where(s1 & ~s2, 1.0, 0.82)
    shade = np.where(s1 & s2, 1.1, shade)
    a = base_c * shade[..., None]
    a[rim] = base(w, h, (110, 74, 44), 0.12, 10, 3)[rim] * (0.85 + 0.25 * ((xx[rim] % 6) < 3))[..., None]
    al = np.where(m | rim | (yy > h - 4), 255, 0).astype(np.float32)
    return rgba(a, al)


def wicker_bottom():
    w = h = 64
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot(xx - 31.5, yy - 31.5)
    ring = 0.85 + 0.2 * (np.sin(r * 1.6) > 0)
    a = base(w, h, (122, 84, 50), 0.12, 12, 3) * ring[..., None]
    return rgba(a)


def bin_():
    """Бежевая тканевая корзинка: u — вокруг, v вниз → вверх; шов у кромки, захватано."""
    w, h = 128, 64
    a = base(w, h, (196, 178, 146), 0.07, 14, 3)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a *= (0.92 + 0.08 * ((xx + yy * 0.3) % 3 < 1.5))[..., None]   # переплетение ткани
    a[0:6] *= 0.88
    a[6:7] *= 0.7                                                 # шов под кромкой
    a *= (0.8 + 0.2 * np.clip(yy / 20, 0, 1))[..., None]
    return grime(rgba(a).convert("RGB"), 0.4, 15, bottom=0.3, spots=3)


def bin_in():
    a = base(64, 64, (150, 134, 106), 0.08, 16, 3)
    return rgba(a).convert("RGB")


def egg_front():
    """Коробка из-под 10 яиц стоит торчком: две колонки по пять окошек, в них бурые яйца."""
    w, h = 64, 128
    a = base(w, h, (196, 186, 166), 0.07, 18, 3)
    im = rgba(a)
    d = ImageDraw.Draw(im)
    for c in (16, 46):
        for r in range(5):
            cy = 16 + r * 23
            d.rounded_rectangle((c - 10, cy - 9, c + 10, cy + 9), 5, fill=(70, 52, 40, 255))
            d.ellipse((c - 8, cy - 8, c + 8, cy + 8), fill=(156, 104, 66, 255))     # яйцо
            d.ellipse((c - 5, cy - 6, c + 1, cy - 1), fill=(186, 134, 92, 255))     # блик скорлупы
            d.line((c + 8, cy - 9, c + 8, cy + 9), fill=(150, 140, 124, 255))
    return grime(im.convert("RGB"), 0.35, 19, bottom=0.2, scratches=4)


def egg_side():
    w, h = 64, 128
    a = base(w, h, (186, 178, 160), 0.08, 20, 3)
    im = rgba(a).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((8, 20, 56, 38), fill=(200, 190, 168))
    text_lines(d, (10, 22, 54, 36), (70, 90, 60), 3, 21, h=2, gap=2)
    text_lines(d, (10, 50, 40, 70), (90, 86, 80), 4, 22, h=1, gap=3)
    return grime(im, 0.35, 23, bottom=0.25, scratches=3)


def egg_flap():
    a = base(64, 64, (170, 160, 142), 0.1, 24, 3)
    return grime(rgba(a).convert("RGB"), 0.4, 25, scratches=5)


def spray():
    """Белая бутылка: u — вокруг, v вверх; сзади маленькая наклейка, внизу захватано."""
    w, h = 64, 128
    a = base(w, h, (232, 232, 226), 0.04, 26, 4)
    u = np.arange(w)[None, :] / w
    a *= (0.88 + 0.12 * np.cos((u - 0.5) * 2 * np.pi))[..., None]
    im = rgba(a).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((22, 50, 42, 92), fill=(244, 244, 240))
    d.rectangle((24, 54, 40, 60), fill=(200, 40, 40))
    text_lines(d, (24, 64, 40, 88), (80, 80, 90), 6, 27, h=1, gap=2)
    return grime(im, 0.25, 28, bottom=0.4, light=True)


def feather():
    """Чёрные пёрышки на ушках: мягкие пряди из центра, края прозрачные."""
    w = h = 64
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = random.Random(29)
    for _ in range(90):
        a = r.uniform(-math.pi, 0) if r.random() < 0.8 else r.uniform(0, math.pi)
        ln = r.uniform(14, 30)
        c = r.randint(10, 40)
        d.line((32, 40, 32 + ln * math.cos(a), 40 + ln * math.sin(a)), fill=(c, c, c + 4, 255), width=1)
    return im.filter(ImageFilter.GaussianBlur(0.3))


def device():
    a = base(64, 32, (30, 30, 32), 0.15, 30, 3)
    im = rgba(a).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((40, 10, 50, 22), fill=(60, 60, 64))
    d.ellipse((44, 13, 47, 16), fill=(200, 60, 40))
    return grime(im, 0.3, 31, light=True)


def box(col, seed):
    a = base(64, 32, (236, 236, 232), 0.03, seed, 4)
    im = rgba(a).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 30, 31), fill=col)
    text_lines(d, (34, 6, 60, 26), (60, 60, 70), 5, seed, h=1, gap=2)
    d.rectangle((4, 8, 26, 14), fill=(240, 240, 240))
    return grime(im, 0.25, seed + 1, light=True)


def cord(col, seed):
    a = base(32, 32, col, 0.05, seed, 3)
    u = np.arange(32)[None, :] / 32
    a *= (0.8 + 0.2 * np.cos((u - 0.5) * 2 * np.pi))[..., None]
    return rgba(a).convert("RGB")


def stains():
    """Пятна на крышке (вид сверху; u — вдоль, слева у двери → вправо; v — от переда к стене)."""
    w, h = 256, 192
    al = np.zeros((h, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n1, n2 = noise(h, w, 24, 4, 33), noise(h, w, 6, 3, 34)
    film = np.clip((n1 - 0.45) * 2.2, 0, 1) * 0.55                # серые разводы
    dust = np.clip((yy - h * 0.82) / (h * 0.18), 0, 1) * 0.5      # пыль у стены
    al += (film + dust) * 255 * (0.6 + 0.4 * n2)
    col[:] = (110, 104, 92)
    im = rgba(col, al)
    d = ImageDraw.Draw(im)
    r = random.Random(35)
    for _ in range(60):                                           # бурые точки и капли
        x, y, rr = r.uniform(0, w), r.uniform(0, h), r.uniform(0.6, 2.8)
        c = r.choice([(70, 52, 36), (40, 38, 34), (96, 80, 60)])
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=c + (r.randint(150, 230),))
    for _ in range(5):                                            # тёмные засохшие пятна
        x, y = r.uniform(30, w - 30), r.uniform(10, h * 0.6)
        pts = [(x + r.uniform(5, 12) * math.cos(t), y + r.uniform(4, 9) * math.sin(t))
               for t in np.linspace(0, 2 * math.pi, 9)[:-1]]
        d.polygon(pts, fill=(52, 46, 38, 150))
    d.line((112, 18, 128, 12, 140, 16), fill=(40, 150, 160, 200), width=3)   # бирюзовый мазок у переда (фото)
    d.ellipse((136, 12, 142, 18), fill=(40, 150, 160, 180))
    return im.filter(ImageFilter.GaussianBlur(0.5))


def swatch(col, seed):
    return rgba(base(16, 16, col, 0.06, seed, 2)).convert("RGB")


def main():
    atlas = Image.new("RGBA", (S, S), (128, 128, 128, 255))
    parts = {"stains": stains(), "tub": tub(), "wicker": wicker(), "wicker_bottom": wicker_bottom(),
             "egg_front": egg_front(), "bin": bin_(), "bin_in": bin_in(), "egg_side": egg_side(), "spray": spray(),
             "egg_flap": egg_flap(), "feather": feather(), "device": device(), "box_teal": box((40, 150, 160), 36),
             "box_white": box((60, 110, 190), 38), "cord_white": cord((226, 224, 214), 40),
             "cord_black": cord((26, 26, 28), 41), "red": swatch((196, 30, 36), 42), "white": swatch((236, 236, 230), 43),
             "black": swatch((24, 24, 26), 44), "grey": swatch((120, 120, 118), 45), "silver": swatch((170, 170, 166), 46),
             "egg": swatch((156, 104, 66), 47)}
    for i, (a, (ax, ay, aw, ah)) in enumerate(ITEMS.items()):
        for b, (bx, by, bw, bh) in list(ITEMS.items())[i + 1:]:
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                raise ValueError(f"регионы {a} и {b} пересекаются")
    for n, im in parts.items():
        x, y, w, h = ITEMS[n]
        im = im.convert("RGBA")
        atlas.paste(im.resize((w, h)) if im.size != (w, h) else im, (x, y))
    atlas.save(os.path.join(TEXD, "bt_wt_items.png"))
    json.dump({"items": {"size": S, "regions": ITEMS}}, open(os.path.join(ROOT, "blender", "bt_washer_top_atlas.json"), "w",
                                                            encoding="utf-8"), indent=1)
    print("ok")


if __name__ == "__main__":
    main()
