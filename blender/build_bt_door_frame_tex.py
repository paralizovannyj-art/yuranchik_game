"""Текстура рамы двери ванной (bt_door_frame) — по фото автора docs/references/bathroom/04_door_towels.webp.
На фото над дверью видны наличник (плоская доска, угол «на ус», толстая серо-зелёная масляная краска,
тёмные точки грязи у кромки) и под ним коробка со стоп-планкой. Из этих полос и собрана текстура.

  bt_door_frame.png 128×512, длина детали идёт снизу вверх (v), поперёк — u:
    u   0– 64  лицо наличника (0 — кромка у проёма, 64 — край у стены): мягкая тень у проёма,
               грязь у кромок, внизу — серость от швабры;
    u  64– 96  коробка изнутри (0 — сторона коридора, 32 — сторона ванной), тень у стоп-планки
               и в углах у наличников;
    u  96–112  торцы и кромки (стоп-планка, бока наличника) — та же краска чуть темнее;
    u 112–128  порожек — тёмное лакированное дерево (с фото: коричневый порожек под дверью).

Запуск обычным Python (Pillow, numpy): python blender/build_bt_door_frame_tex.py
Потом модель — blender -b --python blender/build_bt_door_frame.py
"""
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
PHOTO = os.path.join(ROOT, "docs", "references", "bathroom", "04_door_towels.webp")
rng = np.random.default_rng(210)
W, H = 128, 512


def blur(a, r):
    if r <= 0:
        return a
    if a.ndim == 3:
        return np.stack([blur(a[..., i], r) for i in range(a.shape[2])], -1)
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def flatten(a, r=18):
    """выровнять свет фото: убрать крупный перепад яркости, оставить фактуру краски"""
    low = blur(a, r)
    return np.clip(a - low + low.reshape(-1, 3).mean(0), 0, 1)


def band(photo, box, w, h):
    """полоса с фото -> повернуть вдоль длины -> выровнять -> растянуть на w×h,
    по длине — зеркальная склейка кусков, чтобы не было шва"""
    c = photo.crop(box).rotate(90, expand=True)  # длина детали — по вертикали
    a = np.asarray(c).astype(np.float32) / 255
    a = flatten(a)
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w, a.shape[0] * w // a.shape[1]),
                                                                      Image.LANCZOS)).astype(np.float32) / 255
    out = []
    flip = False
    while sum(p.shape[0] for p in out) < h:
        out.append(a[::-1] if flip else a)
        flip = not flip
    return np.concatenate(out, 0)[:h]


photo = Image.open(PHOTO).convert("RGB")
# координаты на фото 768×1024: лицо наличника над дверью и коробка под ним
# после поворота верхняя кромка фото (край у стены) оказалась слева — отражаем: слева кромка у проёма
casing = band(photo, (535, 9, 768, 82), 64, H)[:, ::-1]
# коробка на фото снята под углом (косая тень от наличника), поэтому её краску берём
# из середины лица наличника — та же доска, та же краска
jamb = np.asarray(Image.fromarray((casing[:, 18:50] * 255).astype(np.uint8)).transpose(
    Image.FLIP_TOP_BOTTOM)).astype(np.float32) / 255

# цвет краски — как на фото, но держим одну зону в одном тоне (серо-зелёный белый)
paint = np.array([0.80, 0.82, 0.76], np.float32)


def retone(a, base, amount=0.75):
    m = a.reshape(-1, 3).mean(0)
    return np.clip((a - m) * amount + base, 0, 1)


casing = retone(casing, paint)
jamb = retone(jamb, paint * 0.97)

img = np.zeros((H, W, 3), np.float32)
img[:, 0:64] = casing
img[:, 64:96] = jamb
img[:, 96:112] = retone(blur(casing[:, 20:36], 0.6), paint * 0.88)

# порожек: тёмное дерево с волокнами вдоль длины (тон — как порожек на фото)
wood = np.array([0.36, 0.20, 0.12], np.float32)
y = np.arange(H)[:, None]
x = np.arange(16)[None, :]
grain = np.sin(x * 1.7 + np.sin(y * 0.05) * 2.0) * 0.5 + 0.5
grain = 0.85 + 0.15 * grain + rng.normal(0, 0.03, (H, 16))
img[:, 112:128] = np.clip(wood[None, None, :] * blur(grain, 0.7)[..., None], 0, 1)

# --- запечённая светотень (база -> тень -> свет) ---
u = np.linspace(0, 1, 64)[None, :]
# наличник: у проёма — тень от угла коробки, у стены — лёгкая тень, середина чуть светлее
shade = 1.0 - 0.16 * np.exp(-u / 0.08) - 0.10 * np.exp(-(1 - u) / 0.06) + 0.03 * np.exp(-((u - 0.55) / 0.25) ** 2)
img[:, 0:64] *= shade[..., None]
# коробка: тень у стоп-планки (сторона коридора, 10–45 мм из 250) и в обоих углах у наличников
uj = np.linspace(0, 1, 32)[None, :]
sj = 1.0 - 0.18 * np.exp(-uj / 0.05) - 0.18 * np.exp(-(1 - uj) / 0.05) \
    - 0.14 * np.exp(-((uj - 0.18) / 0.02) ** 2) - 0.06 * np.exp(-((uj - 0.04) / 0.02) ** 2)
img[:, 64:96] *= sj[..., None]

# грязь: тёмные точки у кромок наличника (как на фото), серость внизу от швабры
dots = (rng.random((H, 64)) > 0.993).astype(np.float32) * rng.random((H, 64))
edge = np.exp(-u / 0.18) + 0.4 * np.exp(-(1 - u) / 0.15)
dots = blur(dots * edge, 0.7) * 2.0
img[:, 0:64] *= (1 - 0.35 * np.clip(dots, 0, 1))[..., None]
v = np.linspace(1, 0, H)[:, None]  # строка 0 — верх картинки = верх детали
floor = 0.22 * np.exp(-v / 0.035) + 0.07 * np.exp(-v / 0.12)
img[:, 0:112] *= (1 - floor)[..., None]
# пожелтевшая краска выше, где касаются руками (на высоте ручки, ~0,9–1,1 м из 2,12 по длине)
hand = np.exp(-((v - 0.47) / 0.06) ** 2) * np.exp(-u / 0.25)
img[:, 0:64] = img[:, 0:64] * (1 - 0.08 * hand[..., None]) + np.array([0.02, 0.015, -0.01]) * hand[..., None]

Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, "bt_door_frame.png"))
print("bt_door_frame.png", W, H)
