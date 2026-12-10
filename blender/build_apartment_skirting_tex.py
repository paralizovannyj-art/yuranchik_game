"""Текстура плинтусов квартиры 47: locations/apartment/textures/ap_skirting.png, 128 × 64.

Верхняя половина (строки 0–31) — деревянный плинтус, крашенный тёмно-коричневой половой краской (коридор,
комната Юрчика): мазки кисти вдоль, светлый скруглённый верх, грязь и пыль у пола, сбитая краска.
Нижняя половина (строки 32–63) — плинтус из той же плитки, что пол кухни (вырезка из kt_floor.png, фото кухни 02):
плитка 0,4 м, шов, сверху край плитки.

Ширина 128 px = 0,8 м плинтуса (u повторяется вдоль стены). Модели — build_apartment_skirting.py.

Запуск обычным Python (нужен Pillow):
    python blender/build_apartment_skirting_tex.py
"""
import os
import random

from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
W, H = 128, 64


def clamp(v):
    return max(0, min(255, int(v)))


def wood(img, rnd):
    """Строки 0–31: низ плинтуса — строка 31, верх (скругление у стены) — строка 0."""
    base = (82, 46, 32)                       # половая краска, тёмно-коричневая
    for y in range(32):
        t = y / 31.0                          # 0 — верх, 1 — у пола
        # верх скруглён и ловит свет, низ в тени и пыли; тень чуть насыщеннее (сдвиг тона на пару градусов)
        k = 1.28 - 0.22 * t if t < 0.25 else 1.0 - 0.18 * max(0.0, t - 0.8) / 0.2
        if t < 0.08:
            k = 1.42
        for x in range(W):
            streak = 1.0 + 0.05 * ((hash((y // 2, x // 9)) % 7) - 3) / 3.0   # мазки кисти вдоль
            n = rnd.uniform(-0.035, 0.035)
            r, g, b = (c * k * streak * (1 + n) for c in base)
            if t > 0.86:                      # пыль у пола — сероватая
                d = (t - 0.86) / 0.14 * 0.35
                r, g, b = r + (110 - r) * d, g + (100 - g) * d, b + (88 - b) * d
            img.putpixel((x, y), (clamp(r), clamp(g * 0.98), clamp(b * 0.95)))
    # сбитая краска — светлое дерево под ней, у пола и на ребре
    for _ in range(8):
        cx, cy = rnd.randrange(W), rnd.choice([rnd.randrange(1, 5), rnd.randrange(20, 31)])
        for dx in range(rnd.randrange(2, 6)):
            for dy in range(rnd.randrange(1, 3)):
                x, y = (cx + dx) % W, min(31, cy + dy)
                img.putpixel((x, y), (clamp(150 + rnd.randrange(-12, 12)), clamp(112 + rnd.randrange(-10, 10)), 74))
    # потёртости (тусклые мазки) — где шваброй и ногами
    for _ in range(6):
        cx, cy, ln = rnd.randrange(W), rnd.randrange(12, 28), rnd.randrange(6, 18)
        for dx in range(ln):
            x = (cx + dx) % W
            r, g, b = img.getpixel((x, cy))
            img.putpixel((x, cy), (clamp(r * 1.12 + 6), clamp(g * 1.1 + 5), clamp(b * 1.1 + 4)))


def tile(img):
    """Строки 32–63: плитка пола кухни, верх плитки (срез) — строка 32, у пола — строка 63."""
    src = Image.open(os.path.join(TEX, "kt_floor.png")).convert("RGB")
    # полоса из середины ряда плиток: 128 px = две плитки по 0,4 м, швы на x = 0 и 64 (как на полу)
    strip = src.crop((0, 72, 128, 88)).resize((W, 32), Image.BILINEAR)
    img.paste(strip, (0, 32))
    for x in range(W):
        for y in (32, 33):                   # срез плитки сверху — светлый край, под ним тонкая тень
            r, g, b = img.getpixel((x, y))
            k = 1.15 if y == 32 else 0.9
            img.putpixel((x, y), (clamp(r * k), clamp(g * k), clamp(b * k)))
        for y in range(58, 64):              # грязь в шве у пола
            r, g, b = img.getpixel((x, y))
            k = 1.0 - 0.05 * (y - 57)
            img.putpixel((x, y), (clamp(r * k), clamp(g * k * 0.98), clamp(b * k * 0.95)))
    # вертикальные швы: в исходной полосе на x = 0..1 и 64..65 они уже есть; подтемнить, чтобы читались
    for x in (0, 1, 63, 64, 65, 127):
        for y in range(34, 64):
            r, g, b = img.getpixel((x, y))
            img.putpixel((x, y), (clamp(r * 0.62), clamp(g * 0.6), clamp(b * 0.6)))


def main():
    rnd = random.Random(47)
    img = Image.new("RGB", (W, H))
    wood(img, rnd)
    img.paste(img.crop((0, 0, W, 32)).filter(ImageFilter.SMOOTH), (0, 0))
    tile(img)
    out = os.path.join(TEX, "ap_skirting.png")
    img.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()
