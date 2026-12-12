"""Текстуры полотенец ванной — по фото автора docs/references/bathroom/01_sink_mirror.webp, 04_door_towels.webp.
Цвета берутся с фото (средний тон ткани на свету и в тени), фактура дорисовывается мелкой — на фото-вырезке
клетка вафли и петли махры выходили размазанными пятнами.
  bt_towel_green.png 256×512 — мятное махровое (0,50 × 1,20 м, ~2 мм на пиксель): петли махры, по краям
                     подрубка, у обоих концов — жаккардовая полоса с меандром (фото 04, низ зелёного);
  bt_towel_grey.png  256×512 — тёмно-серое вафельное (0,70 × 1,40 м, ~2,7 мм на пиксель): клетка ~1,4 см —
                     светлые рёбра, тёмные ямки, гладкая кайма по краю (фото 01, 04).
Вся картинка — всё полотенце: u — поперёк, v — вдоль (низ картинки — нижний край спереди).
Запуск обычным Python (Pillow, numpy): python blender/build_bathroom_towels_tex.py
Потом модели — blender/build_bathroom_towels.py в живом Blender.
"""
import os

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
REF = os.path.join(ROOT, "docs", "references", "bathroom")
W, H = 256, 512
rng = np.random.default_rng(47)


def photo_rgb(name, box):
    a = np.asarray(Image.open(os.path.join(REF, name)).convert("RGB").crop(box), np.float32) / 255
    return a.reshape(-1, 3)


def tones(name, box):
    """Тон ткани на свету и в тени: светлая и тёмная четверти пикселей вырезки."""
    px = photo_rgb(name, box)
    lum = px.mean(1)
    lo, hi = np.quantile(lum, [0.25, 0.75])
    return px[lum <= lo].mean(0), px[lum >= hi].mean(0)


def blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def noise(scale, amp):
    """Мягкий шум: случайная сетка, растянутая до W×H."""
    small = rng.random((max(2, H // scale), max(2, W // scale))).astype(np.float32)
    n = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    return (n - 0.5) * amp


def save(a, name):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, name))


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


# ---------------------------------------------------------------- мятное махровое
def green():
    dark, light = tones("01_sink_mirror.webp", (590, 600, 640, 760))     # висящая часть на фото 01
    base = (dark + light) / 2
    # петли махры: мелкая рябь в 1–2 пикселя, тени между петлями, редкие светлые кончики
    loops = blur(rng.random((H, W, 1)).astype(np.float32).repeat(3, 2), 0.7)[..., :1]
    loops = (loops - loops.mean()) * 1.1
    rows = 0.04 * np.sin(yy * np.pi / 1.5)[..., None]                    # ряды петель вдоль полотна
    t = loops + rows + noise(40, 0.10)[..., None] + noise(9, 0.05)[..., None]
    base = light * 0.75 + dark * 0.25                                    # махра в основном на свету, тени — в петлях
    a = base + (light - dark) * 0.55 * t
    # жаккардовая полоса у обоих концов: гладкая (меньше петель), чуть темнее, с меандром
    for y0 in (int(0.09 * H), int(0.85 * H)):
        band = (yy >= y0) & (yy < y0 + 26)
        k = ((xx // 13) + ((yy - y0) // 13)) % 2                            # шахматка ячеек 13 px
        lx, ly = xx % 13, (yy - y0) % 13
        key = np.where(k == 0, (lx < 3) | (ly < 3) | ((ly > 8) & (lx > 4)),
                       (lx > 9) | (ly > 9) | ((ly < 5) & (lx < 8)))          # крюк меандра в каждой ячейке
        smooth = base * 0.93 + noise(6, 0.03)[..., None]
        pat = np.where(key[..., None], smooth * 0.80, smooth * 1.04)
        a = np.where(band[..., None], pat, a)
        for yl in (y0 - 4, y0 + 28):                                       # тонкие кромки полосы
            a[yl:yl + 2] = a[yl:yl + 2] * 0.85
    # подрубка: торцы — плотный шов 1 см, бока — кромка 4 мм
    hem = (yy < 5) | (yy > H - 6)
    a = np.where(hem[..., None], base * 0.88 + noise(4, 0.04)[..., None], a)
    side = (xx < 2) | (xx > W - 3)
    a = np.where(side[..., None], base * 0.90, a)
    # мягкие пятна потёртости и сырости — полотенцем пользуются
    a = a * (1 + noise(70, 0.10))[..., None]
    save(blur(a, 0.4), "bt_towel_green.png")


# ---------------------------------------------------------------- серое вафельное
def grey():
    dark, light = tones("04_door_towels.webp", (80, 470, 220, 640))     # плоский кусок на штанге, фото 04
    P = 6                                                                # клетка 6 px ≈ 1,6 см
    cx, cy = np.abs(xx % P + 0.5 - P / 2), np.abs(yy % P + 0.5 - P / 2)   # от центра ямки
    pit = np.clip(1.9 - np.maximum(cx, cy), 0, 1)                        # ямка ~4 px, ребро ~2 px, края мягкие
    pit = blur(np.repeat(pit[..., None], 3, 2), 0.5)[..., :1]
    a = light * (1 - pit) + dark * 0.80 * pit
    a = a * (1 + noise(6, 0.10) + noise(50, 0.10))[..., None]
    # гладкая кайма 1,5 см по всему краю, со швом
    m = 6
    hem = (xx < m) | (xx >= W - m) | (yy < m) | (yy >= H - m)
    hem_c = (dark + light) / 2 * (1 + noise(5, 0.05))[..., None]
    a = np.where(hem[..., None], hem_c, a)
    seam = ((xx == m) | (xx == W - m - 1)) & (yy >= m) & (yy < H - m) | \
           ((yy == m) | (yy == H - m - 1)) & (xx >= m) & (xx < W - m)
    a = np.where(seam[..., None], a * 0.75, a)
    a = a * (1 + noise(80, 0.08))[..., None]
    save(blur(a, 0.35), "bt_towel_grey.png")


if __name__ == "__main__":
    green()
    grey()
    print("ok")
