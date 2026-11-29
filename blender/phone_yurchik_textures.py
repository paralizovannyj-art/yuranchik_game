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
# Кожа: кусок ладони из hand.png в родном разрешении, зеркальной плиткой (без швов и мыла)
patch = np.clip(hand[280:480, 60:460], 0, 255)
row = np.concatenate([patch, patch[:, ::-1]], 1)
skin_tex = np.tile(np.concatenate([row, row[::-1]], 0), (2, 1, 1))[:512, :512]
# Светотень митенки: средне размытая (вязка не превращается в грязь) ...
lum = glove.mean(2)
# размытие только по самой митенке: чёрный фон текстуры не должен затемнять края
_b = lambda a: np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32)
lum_soft = _b(lum * palm) / np.maximum(_b(palm * 255.0) / 255.0, 0.05)
shade = np.clip((lum_soft / max(lum_soft[palm].mean(), 1.0)) ** 1.2, 0.4, 1.35)
# ... плюс тёмный край по контуру кожи: пальцы и большой палец отделяются от ладони,
# а не «склеиваются» с ней
m = Image.fromarray((palm * 255).astype(np.uint8))
edge = np.asarray(m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32) / 255


def read_seams():
    """Рёбра, где кусок «митенки» стыкуется с пальцами из hand.png (по SMD): [(uv_glove, uv_hand), ...]."""
    tris = {"glove.bmp": [], "hand.bmp": []}
    lines = open(os.path.join(SRC, "fuck_butt.smd"), encoding="latin-1").read().split("\n")
    i = lines.index("triangles") + 1
    while i + 3 < len(lines) and lines[i].strip() != "end":
        mat = lines[i].strip()
        vs = []
        for k in range(1, 4):
            p = lines[i + k].split()
            vs.append((tuple(round(float(x), 3) for x in p[1:4]), (float(p[7]) * 512, (1 - float(p[8])) * 512)))
        if mat in tris:
            tris[mat].append(vs)
        i += 4
    hand_uv = {pos: uv for t in tris["hand.bmp"] for pos, uv in t}
    seams = []
    for t in tris["glove.bmp"]:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            pa, pb = t[a][0], t[b][0]
            if pa in hand_uv and pb in hand_uv:
                seams.append(((t[a][1], t[b][1]), (hand_uv[pa], hand_uv[pb])))
    return seams


# На стыке с пальцами кайма не нужна, а цвет должен совпасть с hand.png — иначе палец
# выглядит склеенным из двух кусков
SEAM_SIGMA = 10
seams = read_seams()
seam_img = Image.new("L", (512, 512), 0)
d = ImageDraw.Draw(seam_img)
for (ga, gb), _ in seams:
    d.line([ga, gb], fill=255, width=3)
near_seam = np.asarray(seam_img.filter(ImageFilter.GaussianBlur(SEAM_SIGMA))).astype(np.float32) / 255
near_seam = np.clip(near_seam * 8, 0, 1)
edge = np.maximum(edge, near_seam)
# у митенки на кончиках тёмный вязаный край — на стыке с пальцем его не должно быть
shade = shade * (1 - near_seam) + np.maximum(shade, 0.95) * near_seam
print("SEAMS", len(seams))

shade = (shade * (0.5 + 0.5 * edge))[..., None]
out = glove.copy()
out[palm] = (skin_tex * shade)[palm]
out = transfer(out, palm, skin_mean, skin_std, keep=0.4)


def sample(img, uv, r=3):
    x, y = int(round(uv[0])), int(round(uv[1]))
    win = img[max(y - r, 0):y + r + 1, max(x - r, 0):x + r + 1].reshape(-1, 3)
    win = win[win.sum(1) > 60]
    return win.mean(0) if len(win) else None


# Поправка цвета: разница «кончик пальца − основание» на стыке, плавно растекается от шва
delta = np.zeros((512, 512, 3), np.float32)
weight = np.zeros((512, 512), np.float32)
for (ga, gb), (ha, hb) in seams:
    for t in np.linspace(0, 1, 6):
        g = (ga[0] + (gb[0] - ga[0]) * t, ga[1] + (gb[1] - ga[1]) * t)
        h = (ha[0] + (hb[0] - ha[0]) * t, ha[1] + (hb[1] - ha[1]) * t)
        cg, ch = sample(out, g), sample(hand, h)
        if cg is None or ch is None:
            continue
        x, y = int(round(g[0])), int(round(g[1]))
        if 0 <= x < 512 and 0 <= y < 512:
            delta[y, x] += ch - cg
            weight[y, x] += 1
def blur(a, s=SEAM_SIGMA):
    k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2)
    k /= k.sum()
    a = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 0, a)
    return np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, a)



w = blur(weight)
corr = np.stack([blur(delta[..., c]) for c in range(3)], -1) / np.maximum(w, 1e-6)[..., None]
out[palm] += (corr * near_seam[..., None])[palm]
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
