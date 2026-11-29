"""Руки телефона (viewmodel из Cry of Fear) -> руки и куртка Юрчика.

Берёт PNG-копии текстур CoF (их пишет build_phone_viewmodel.py в <SRC>/png) и цвета/ткань
из атласа Юрчика (characters/yurchik/yur3_atlas.png), пишет <SRC>/png/yurchik_*.png.
build_phone_viewmodel.py подхватывает их вместо hand/glove/sleeve.

  hand   — кожа Саймона перекрашена в тон кожи Юрчика, порезы убраны;
  glove  — митенки -> голая кисть (кожа + светотень митенки), вязаный манжет -> тёмный
           манжет куртки;
  sleeve — серый свитер -> ткань куртки Юрчика, резинка внизу тёмная.

Запуск: python blender/phone_yurchik_textures.py [<SRC>]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\mrs\Desktop\tools\cof_extract\v_mobile\out"
PNG = os.path.join(SRC, "png")
ATLAS = os.path.join(ROOT, "characters", "yurchik", "yur3_atlas.png")

# Участки атласа Юрчика (512x512)
SKIN_BOX = (388, 318, 512, 432)  # кисти рук
JACKET_BOX = (174, 34, 292, 188)  # спина куртки без молнии
# Манжет митенки в glove.png (512x512), многоугольник
GLOVE_CUFF = [(192, 412), (447, 197), (503, 248), (252, 508), (192, 478)]
SLEEVE_HEM_Y = 338  # с этой строки в sleeve.png идёт резинка свитера


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)


def save(a, name):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(PNG, name))
    print("TEX", name)


def stats(px):
    return px.mean(0), px.std(0) + 1e-3


def transfer(img, mask, dst_mean, dst_std, keep=0.85):
    """Перенос среднего/разброса цвета на пиксели маски (тень и свет сохраняются)."""
    out = img.copy()
    px = img[mask]
    m, s = stats(px)
    out[mask] = (px - m) / s * (dst_std * keep + s * (1 - keep)) + dst_mean
    return out


atlas = load(ATLAS)
skin_px = atlas[SKIN_BOX[1]:SKIN_BOX[3], SKIN_BOX[0]:SKIN_BOX[2]].reshape(-1, 3)
skin_px = skin_px[skin_px.sum(1) > 240]  # без чёрного фона атласа
skin_mean, skin_std = stats(skin_px)
jacket = atlas[JACKET_BOX[1]:JACKET_BOX[3], JACKET_BOX[0]:JACKET_BOX[2]]
jacket_mean, jacket_std = stats(jacket.reshape(-1, 3))
print("SKIN", skin_mean.round(1), "JACKET", jacket_mean.round(1))

# ---------------------------------------------------------------- hand
hand = load(os.path.join(PNG, "hand.png"))
hmask = hand.sum(2) > 60
r, g, b = hand[..., 0], hand[..., 1], hand[..., 2]
cuts = hmask & (r > g * 1.45) & (r > b * 1.45)  # кровь и порезы Саймона
blur = np.asarray(Image.fromarray(hand.astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
hand[cuts] = blur[cuts]
hand = transfer(hand, hmask, skin_mean, skin_std)
save(hand, "yurchik_hand.png")

# ---------------------------------------------------------------- glove
glove = load(os.path.join(PNG, "glove.png"))
# Маска митенки без дыр: тёмные петли вязки тоже её часть
gm = Image.fromarray(((glove.sum(2) > 18) * 255).astype(np.uint8))
gm = gm.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(5))
gmask = np.asarray(gm) > 0
cuff_img = Image.new("L", (512, 512), 0)
ImageDraw.Draw(cuff_img).polygon(GLOVE_CUFF, fill=255)
cuff = (np.asarray(cuff_img) > 0) & gmask
palm = gmask & ~cuff
# Кожа: ровный кусок ладони из hand.png, растянутый на всю текстуру
patch = Image.fromarray(np.clip(hand[280:480, 60:460], 0, 255).astype(np.uint8)).resize((512, 512), Image.BILINEAR)
skin_tex = np.asarray(patch).astype(np.float32)
# Светотень митенки (крупная), чтобы сохранить объём пальцев и края
lum = glove.mean(2)
lum_soft = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32)
shade = np.clip(lum_soft / max(lum_soft[palm].mean(), 1.0), 0.45, 1.35)[..., None]
out = glove.copy()
out[palm] = (skin_tex * shade)[palm]
out = transfer(out, palm, skin_mean, skin_std, keep=0.6)
out = transfer(out, cuff, jacket_mean * 0.8, jacket_std)
save(out, "yurchik_glove.png")

# ---------------------------------------------------------------- sleeve
sleeve = load(os.path.join(PNG, "sleeve.png"))
fabric = Image.fromarray(jacket.astype(np.uint8)).resize((512, SLEEVE_HEM_Y), Image.BICUBIC)
fabric = np.asarray(fabric).astype(np.float32)
# Немного мелкой фактуры свитера сверху, чтобы ткань не была «мыльной» после растяжения
grain = sleeve[:SLEEVE_HEM_Y].mean(2, keepdims=True)
grain = grain - np.asarray(Image.fromarray(grain[..., 0].astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32)[..., None]
out = sleeve.copy()
out[:SLEEVE_HEM_Y] = fabric + grain * 0.35
hem = np.zeros(sleeve.shape[:2], bool)
hem[SLEEVE_HEM_Y:] = sleeve[SLEEVE_HEM_Y:].sum(2) > 25
out = transfer(out, hem, jacket_mean * 0.8, jacket_std)
save(out, "yurchik_sleeve.png")
