"""Маска свечения табло стиралки ванной: locations/apartment/textures/bt_washer_glow.png (512 × 512, как атлас bt_misc.png).

Свечение берётся только с табло пульта (прямоугольник x 124…163, y 13…25 атласа): слабая подсветка экрана
и цифры оставшегося времени «0:38» семисегментником. Остальное — чёрное (не светится).
Цвет и сила свечения задаются в материале Godot (bt_washer_body.tres), здесь только яркость 0…1.
Запуск: python blender/build_bt_washer_glow.py
"""
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "locations", "apartment", "textures", "bt_washer_glow.png")
LCD = (125, 14, 163, 25)          # внутренняя часть экрана, x0, y0, x1, y1 (включительно)
BACK = 0.22                       # подсветка экрана
SEG = {                           # сегменты: a верх, b право-верх, c право-низ, d низ, e лево-низ, f лево-верх, g середина
    "0": "abcdef", "3": "abcdg", "8": "abcdefg",
}


def digit(img, x, y, ch, w=4, h=7):
    s = SEG[ch]
    m = h // 2
    if "a" in s: img[y, x:x + w] = 1
    if "g" in s: img[y + m, x:x + w] = 1
    if "d" in s: img[y + h - 1, x:x + w] = 1
    if "f" in s: img[y:y + m + 1, x] = 1
    if "b" in s: img[y:y + m + 1, x + w - 1] = 1
    if "e" in s: img[y + m:y + h, x] = 1
    if "c" in s: img[y + m:y + h, x + w - 1] = 1


def main():
    g = np.zeros((512, 512), np.float32)
    x0, y0, x1, y1 = LCD
    g[y0:y1 + 1, x0:x1 + 1] = BACK
    d = np.zeros_like(g)
    y = 16
    digit(d, 140, y, "0")
    d[y + 2, 146] = 1                       # двоеточие
    d[y + 4, 146] = 1
    digit(d, 148, y, "3")
    digit(d, 154, y, "8")
    soft = np.array(Image.fromarray((d * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))) / 255.0
    g = np.clip(np.maximum(g, d * 0.9 + soft * 0.4), 0, 1)
    Image.fromarray((g * 255).astype(np.uint8), "L").convert("RGB").save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
