"""Текстуры зеркала в ванной (bt_mirror) — по фото автора docs/references/bathroom/01_sink_mirror.webp.
Зеркало двойное, как на фото: большое стекло 0,80 × 0,60 с матовой пескоструйной полосой по краю,
поверх наклеено зеркало поменьше с фаской.
  bt_mirror_frame.png 256×256 — верх 256×192: лицо большого стекла, проекция спереди (видна только
                      матовая полоса по краю: молочно-белая, с налётом и грязью снизу);
                      низ 256×64: торцы стекла (зелёные) — слева, полированная фаска (светлая, с бликом) —
                      посередине, тёмная подложка за стеклом — справа;
  bt_mirror_glass.png 512×384 RGBA — слой поверх отражения (проекция на всю зеркальную часть):
                      RGB — сколько отражения остаётся (тёмные пятна облезшей амальгамы по краям и углам,
                      серебро чуть зелёное), A — матовый налёт (капли, известь, брызги пасты над
                      раковиной, разводы от тряпки, отпечатки пальцев) — он освещается светом комнаты.
Запуск обычным Python (Pillow, numpy): python blender/build_bt_mirror_tex.py
Потом модель — blender/build_bt_mirror.py в живом Blender.
"""
import math
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
PHOTO = os.path.join(ROOT, "docs", "references", "bathroom", "01_sink_mirror.webp")
rng = np.random.default_rng(4747)


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, name))


def blur(a, r):
    if r <= 0:
        return a
    a = np.clip(a, 0, 1)
    if a.ndim == 2:
        return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
    return np.stack([blur(a[..., i], r) for i in range(a.shape[2])], -1)


def noise(h, w, r, amp=1.0):
    """Плавный шум 0..1 с размером пятна r пикселей."""
    n = blur(rng.random((h, w)).astype(np.float32), r)
    n = (n - n.mean()) / (n.std() + 1e-6)
    return np.clip(0.5 + n * 0.18 * amp, 0, 1)


def photo_detail(box, size):
    """Мелкая фактура фото (высокие частоты) — для живости заливок."""
    ph = Image.open(PHOTO).convert("L").crop(box).resize(size, Image.BICUBIC)
    ph = np.asarray(ph).astype(np.float32) / 255
    return ph - blur(ph, 2)


# ================================================================ рамка: матовая полоса, торцы, фаска
W, H = 256, 192                    # лицо большого стекла 0,80 × 0,60 м (проекция спереди)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u = (xx + 0.5) / W                 # 0 — левый край зеркала
v = 1 - (yy + 0.5) / H             # 0 — низ зеркала
mx, my = u * 0.80, v * 0.60        # метры от левого нижнего угла
edge_d = np.minimum(np.minimum(mx, 0.80 - mx), np.minimum(my, 0.60 - my))   # до края, м

# пескоструй: молочно-белое, чуть зеленоватое стекло, мелкое зерно и лёгкие неровности
sand = 0.5 + (rng.random((H, W)).astype(np.float32) - 0.5) * 0.10
sand = blur(sand, 0.45)
cloud = noise(H, W, 6) - 0.5
frost = (0.80 + 0.35 * (sand - 0.5) + 0.06 * cloud)[..., None] * np.array([0.93, 0.98, 0.95], np.float32)
# фактура с фото — с самой матовой полосы (левая сторона рамки на фото), растянутая вдоль
strip = photo_detail((204, 330, 214, 580), (12, 250))
frost += np.resize(np.tile(strip.T, (2, 1)), (H, W))[..., None] * 0.25
# у внешнего края полоса чуть темнее (там фаска и сквозь стекло видна тень от стены)
frost *= (0.90 + 0.10 * np.clip(edge_d / 0.006, 0, 1))[..., None]
# у внутреннего края (переход к зеркалу) тонкая тёмная линия — граница пескоструя
inner = np.abs(edge_d - 0.022)
frost *= (1 - 0.18 * np.exp(-(inner / 0.0016) ** 2))[..., None]
# грязь: снизу — жёлто-серый налёт и потёки от брызг раковины, по углам — пыль
bottom = np.clip((0.09 - my) / 0.09, 0, 1) ** 1.5
grime = bottom * (0.55 + 0.9 * (noise(H, W, 3, 1.6) - 0.5))
corner = np.exp(-((np.minimum(mx, 0.80 - mx) / 0.05) ** 2 + (np.minimum(my, 0.60 - my) / 0.05) ** 2))
grime = np.clip(grime + corner * 0.35 * noise(H, W, 2, 1.5), 0, 1)
frost = frost * (1 - grime[..., None] * np.array([0.22, 0.26, 0.36], np.float32))
# капли, высохшие на матовом: точки светлее с тёмным ободком
for _ in range(70):
    cx, cy = rng.uniform(0, W), rng.uniform(H * 0.55, H)
    r = rng.uniform(0.6, 1.8)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    ringm = np.exp(-((d - r) / 0.5) ** 2) * 0.10
    frost = frost * (1 - ringm[..., None])
frame = np.zeros((256, 256, 3), np.float32)
frame[:H] = frost

# низ атласа: торец стекла (левые 96 px) — бутылочно-зелёный, полосы от шлифовки
ey, ex = np.mgrid[0:64, 0:96].astype(np.float32)
streak = blur(rng.random((1, 96)).astype(np.float32).repeat(64, 0), 0.6)
edge = (0.38 + 0.18 * (ey / 63) + 0.08 * (streak - 0.5))[..., None] * np.array([0.55, 0.78, 0.66], np.float32)
frame[192:, :96] = edge
# полированная фаска (96..192): светлая, с полосой блика по длине и зеленью к краю
fy, fx = np.mgrid[0:64, 0:96].astype(np.float32)
t = fy / 63                                    # 0 — у края стекла, 1 — у зеркала
facet = 0.48 + 0.30 * np.exp(-((t - 0.35) / 0.12) ** 2) + 0.05 * (noise(64, 96, 4) - 0.5)
facet = facet[..., None] * (np.array([0.80, 0.92, 0.86], np.float32) * (1 - t[..., None]) +
                            np.array([0.86, 0.90, 0.88], np.float32) * t[..., None])
frame[192:, 96:192] = facet
# подложка за стеклом (192..256): тёмный клей и стена в тени
frame[192:, 192:] = (0.10 + 0.05 * noise(64, 64, 3))[..., None] * np.array([1.0, 1.0, 0.95], np.float32)
save(frame, "bt_mirror_frame.png")

# ================================================================ слой поверх отражения
GW, GH = 512, 384                              # зеркальная часть 0,756 × 0,556 м
gy, gx = np.mgrid[0:GH, 0:GW].astype(np.float32)
gu = (gx + 0.5) / GW
gv = 1 - (gy + 0.5) / GH
px, py = gu * 0.756, gv * 0.556                # метры от левого нижнего угла
dist = np.minimum(np.minimum(px, 0.756 - px), np.minimum(py, 0.556 - py))

# --- отражение: серебро чуть зелёное (толстое стекло), к краям темнее
refl = np.ones((GH, GW, 3), np.float32) * np.array([0.86, 0.90, 0.87], np.float32)
refl *= (0.94 + 0.06 * np.clip(dist / 0.06, 0, 1))[..., None]
# облезшая амальгама: от сырости по низу и в углах — тёмные пятна с рваным «ветвистым» краем
wet = np.clip((0.06 - py) / 0.06, 0, 1) ** 2 * 0.8
for cx, cy in ((0.0, 0.0), (0.756, 0.0), (0.0, 0.556), (0.756, 0.556)):
    wet = np.maximum(wet, np.exp(-(((px - cx) / 0.05) ** 2 + ((py - cy) / 0.045) ** 2)) *
                     (0.95 if cy == 0 else 0.7))
frac = 0.6 * noise(GH, GW, 2.5, 2.0) + 0.4 * noise(GH, GW, 8, 2.0)
desilver = np.clip((wet * 1.0 + (frac - 0.5) * 0.9 - 0.70) / 0.14, 0, 1) * 0.8   # пятна доходят до самого края
spots = np.zeros((GH, GW), np.float32)        # отдельные чёрные точки рядом с пятнами
for _ in range(90):
    cx, cy = rng.uniform(0, GW), rng.uniform(0, GH)
    w = wet[int(cy), int(cx)]
    if rng.random() > w * 1.8:
        continue
    r = rng.uniform(0.5, 1.4)
    spots = np.maximum(spots, np.exp(-(((gx - cx) ** 2 + (gy - cy) ** 2) / (r * r))))
dark = np.clip(np.maximum(desilver, spots * 0.7), 0, 1)
dark = blur(dark, 1.0)
# край пятна рыжевато-бурый (окисленное серебро), середина тёмная, но отражение сквозь неё видно
rim = np.clip(dark * (1 - dark) * 4, 0, 1)
refl = refl * (1 - dark[..., None] * 0.62)
refl = refl * (1 - rim[..., None] * np.array([0.05, 0.12, 0.25], np.float32))

# --- матовый налёт поверх стекла
haze = np.zeros((GH, GW), np.float32)
# общий тонкий слой мыла и пыли, гуще внизу
haze += 0.035 + 0.05 * np.clip((0.30 - py) / 0.30, 0, 1) + 0.03 * (noise(GH, GW, 20, 1.5) - 0.5)
# разводы от тряпки: дуги по диагонали
for _ in range(7):
    cx, cy = rng.uniform(0.1, 0.65), rng.uniform(-0.2, 0.4)
    R = rng.uniform(0.25, 0.5)
    d = np.sqrt((px - cx) ** 2 + (py - cy) ** 2)
    band = np.exp(-((d - R) / rng.uniform(0.008, 0.02)) ** 2)
    ang = np.arctan2(py - cy, px - cx)
    a0 = rng.uniform(0, math.pi)
    arc = np.clip(1 - np.abs(((ang - a0 + math.pi) % (2 * math.pi)) - math.pi) / 0.9, 0, 1)
    haze += band * arc * rng.uniform(0.03, 0.07)
# высохшие капли — круглые, светлый ободок
for _ in range(240):
    cx, cy = rng.uniform(0, GW), GH - abs(rng.normal(0, GH * 0.45))
    if cy < 0:
        continue
    r = rng.uniform(1.0, 4.2) if rng.random() < 0.85 else rng.uniform(4, 7)
    d = np.sqrt((gx - cx) ** 2 + (gy - cy) ** 2)
    m = d < r + 2
    if not m.any():
        continue
    haze[m] += (np.exp(-((d[m] - r) / 0.7) ** 2) * 0.11 + (d[m] < r) * 0.03)
# брызги зубной пасты над раковиной: белые точки внизу посередине
for _ in range(140):
    cx = rng.normal(GW * 0.5, GW * 0.12)
    cy = GH - abs(rng.normal(GH * 0.12, GH * 0.12))
    r = rng.uniform(0.5, 1.6)
    d2 = (gx - cx) ** 2 + (gy - cy) ** 2
    haze = np.maximum(haze, np.exp(-d2 / (r * r)) * rng.uniform(0.35, 0.7))
# отпечатки пальцев у правого края (там берутся за зеркало)
for _ in range(3):
    cx, cy = rng.uniform(0.69, 0.74), rng.uniform(0.18, 0.40)
    d = np.sqrt(((px - cx) / 0.6) ** 2 + (py - cy) ** 2)
    lines = 0.5 + 0.5 * np.sin(d / 0.0011)
    haze += np.exp(-(d / 0.011) ** 2) * lines * 0.12
haze = np.clip(blur(haze, 0.5), 0, 0.8)
glass = np.concatenate([refl, haze[..., None]], -1)
Image.fromarray((np.clip(glass, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(
    os.path.join(TEX, "bt_mirror_glass.png"))
print("ok")
