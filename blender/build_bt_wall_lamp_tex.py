"""Текстуры светильника в ванной (bt_wall_lamp) — по фото автора docs/references/bathroom/01_sink_mirror.webp.
Плафон — «ракушка» из прессованного стекла: гладкая середина, по краю ~28 радиальных рёбер.
  bt_lamp_glass.png      128×128 — цвет стекла (проекция спереди: центр плафона в центре картинки);
  bt_lamp_glass_glow.png 128×128 — как стекло светится, когда лампа горит: ярко напротив лампочки,
                         рёбра дают лучи, пыль и мёртвые мошки на дне плафона темнеют силуэтами;
  bt_lamp_base.png        32×32  — пожелтевший белый пластик основания и патрона.
Запуск обычным Python (Pillow, numpy): python blender/build_bt_wall_lamp_tex.py
Потом модель — blender/build_bt_wall_lamp.py в живом Blender.
"""
import math
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
PHOTO = os.path.join(ROOT, "docs", "references", "bathroom", "01_sink_mirror.webp")
S = 128
RIBS = 28
rng = np.random.default_rng(47)


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, name))


def blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


# координаты: r — от центра плафона (1 — край), ang — угол; y вверх (как на стене)
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
x = (xx + 0.5) / S * 2 - 1
y = 1 - (yy + 0.5) / S * 2
r = np.sqrt(x * x + y * y)
ang = np.arctan2(y, x)

# фото: неровности прессованного стекла (высокие частоты пятна плафона на фото)
ph = Image.open(PHOTO).convert("L").crop((378, 178, 466, 272)).resize((S, S), Image.BICUBIC)
ph = np.asarray(ph).astype(np.float32) / 255
detail = ph - blur(ph, 3)                                   # мелкая фактура, без засвета середины

# рёбра: резкий гребень, слегка неровный по кругу, только во внешнем кольце
wob = 0.08 * np.sin(ang * 3 + 1.3) + 0.05 * np.sin(ang * 7)
rib = np.abs(np.cos(ang * RIBS / 2 + wob))
rib = rib ** 6
ring = np.clip((r - 0.36) / 0.12, 0, 1) * np.clip((0.97 - r) / 0.06, 0, 1)
rib *= ring

# пыль и мошки на дне плафона (плафон на стене — дно внизу, по краю у основания)
dust = np.clip((-y - 0.35) / 0.5, 0, 1) * np.clip((r - 0.45) / 0.35, 0, 1)
dust = blur(dust * (0.6 + 0.4 * rng.random((S, S)).astype(np.float32)), 3) * 0.9
flies = np.zeros((S, S), np.float32)
for _ in range(6):
    a = rng.uniform(-math.pi * 0.85, -math.pi * 0.15)       # нижняя половина
    rr = rng.uniform(0.6, 0.88)
    cx, cy = (math.cos(a) * rr + 1) / 2 * S, (1 - math.sin(a) * rr) / 2 * S
    sz = rng.uniform(1.0, 2.2)
    flies = np.maximum(flies, np.exp(-(((xx - cx) / sz) ** 2 + ((yy - cy) / (sz * 0.7)) ** 2)))
flies = np.clip(blur(flies, 0.6) * 1.6, 0, 1)

# ---- цвет стекла: молочно-прозрачный, чуть холодный, рёбра светлее, край плотнее
base = np.array([0.86, 0.89, 0.86], np.float32)
lum = 0.92 + 0.10 * rib - 0.05 * np.clip((r - 0.85) / 0.15, 0, 1) + detail * 0.5
col = lum[..., None] * base
col = col * (1 - dust[..., None] * np.array([0.25, 0.30, 0.38], np.float32))   # жёлто-серый налёт
col = col * (1 - flies[..., None] * 0.75)
save(col, "bt_lamp_glass.png")

# ---- свечение: горячее пятно напротив лампочки, мягкий спад к краю, лучи по рёбрам
hot = np.exp(-(r / 0.22) ** 2)
soft = np.clip(1 - r * 0.55, 0, 1) ** 1.5
glow = 0.35 * soft + 0.75 * hot + 0.22 * rib * soft + detail * 0.25
glow = glow * (1 - dust * 0.55) * (1 - flies * 0.9)                    # пыль и мошки — силуэтами
glow = np.clip(glow, 0, 1)
save(glow[..., None] * np.ones(3, np.float32), "bt_lamp_glass_glow.png")

# ---- пластик основания: пожелтевший белый, грязнее к краю
T = 32
by, bx = np.mgrid[0:T, 0:T].astype(np.float32)
v = (by + 0.5) / T
n = blur(rng.random((T, T)).astype(np.float32), 1.2)
plast = (0.80 + 0.06 * (n - 0.5) - 0.10 * np.clip((v - 0.75) / 0.25, 0, 1))[..., None] \
    * np.array([1.0, 0.97, 0.88], np.float32)
save(plast, "bt_lamp_base.png")
print("ok")
