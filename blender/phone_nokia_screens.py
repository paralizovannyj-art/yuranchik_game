"""Экраны телефона из Cry of Fear (SMS, «батарея садится», выключен) -> широкий экран Nokia X2 (4:3).

В CoF экран Sony Ericsson узкий (портретный), у Nokia X2 — широкий. Картинку экрана вырезаем из
текстуры CoF, вписываем по высоте и добиваем края цветом фона каждой строки (полоски статуса и
«Options / Back» тянутся на всю ширину, текст не искажается).

Берёт PNG-копии текстур CoF (<SRC>/png/*.png, их пишет build_phone_viewmodel.py) и пишет
<SRC>/png/nokia_*.png — build_phone_viewmodel.py кладёт их на экран Нокии.

Запуск: python blender/phone_nokia_screens.py [<SRC>]
"""
import os
import sys

import numpy as np
from PIL import Image

SRC = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\mrs\Desktop\tools\cof_extract\v_mobile\out"
PNG = os.path.join(SRC, "png")
LCD = (41, 50, 192, 242)  # экран без рамки на всех текстурах CoF (512x512)
OUT_W, OUT_H = 256, 192  # 4:3, как экран Nokia X2
WIDEN = 1.2  # картинку чуть растянуть вширь — шрифт остаётся читаемым, полей меньше
FEATHER = 10.0  # пикселей плавного перехода на шве
SCREENS = ["fullbright_mess%d" % i for i in range(1, 8)] + ["fullbright_lowbattery", "phone_off"]


def convert(name):
    im = Image.open(os.path.join(PNG, name + ".png")).convert("RGB").crop(LCD)
    w = round(im.width * OUT_H / im.height * WIDEN)
    im = im.resize((w, OUT_H), Image.LANCZOS)
    a = np.asarray(im)
    left = (OUT_W - w) // 2
    # цвет фона строки — медиана по всей строке (буквы и значки её не сдвигают), чуть сглаженная по вертикали
    bg = np.median(a, axis=1).astype(float)
    k = np.ones(5) / 5
    bg = np.stack([np.convolve(np.pad(bg[:, c], 2, mode="edge"), k, "valid") for c in range(3)], axis=1)
    col = bg[:, None, :].astype(np.uint8)
    out = np.repeat(col, OUT_W, axis=1).astype(float)
    # шов размыт: края картинки плавно переходят в фон
    ramp = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / FEATHER, 0, 1)[None, :, None]
    out[:, left:left + w] = a * ramp + out[:, left:left + w] * (1 - ramp)
    a = out.astype(np.uint8)
    Image.fromarray(a).save(os.path.join(PNG, "nokia_" + name + ".png"))


for s in SCREENS:
    convert(s)
print("NOKIA SCREENS", len(SCREENS))
