"""Текстура входной двери квартиры 47 — атлас 512×512 (locations/apartment/textures/ap_entry_door.png).

Запуск из корня проекта:  python blender/build_entry_door_tex.py   (нужны Pillow и numpy)

Дверь — стальная, как в панельках нулевых:
  • изнутри (квартира) обита бордовым дерматином со стёжкой ромбами: шнур по линиям ромбов,
    на пересечениях — латунные шляпки гвоздей, каждый ромб чуть вспучен (свет сверху-слева нарисован);
  • снаружи (подъезд) — коричневая «молотковая» краска, выдавленная рамка-филёнка, потёртости у ручки,
    грязь снизу от ботинок.
Ромбы в текстуре совпадают с геометрией (blender/build_entry_door.py берёт те же числа отсюда).

Раскладка атласа (пиксели, от левого верхнего угла):
  x   0..208  — лицо изнутри (дерматин), вся высота
  x 216..424  — лицо снаружи (сталь), вся высота
  x 432..512  — плашки по 64 px высотой: (0) торец/коробка — тёмная сталь, (1) латунь, (2) хром,
                (3) стекло глазка, (4) чёрная резина уплотнителя, (5) табличка «47», (6) шнур, (7) порог
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "locations/apartment/textures/ap_entry_door.png"
RNG = np.random.default_rng(4747)

S = 512
# размеры полотна, м (общие с build_entry_door.py)
W, H = 0.86, 2.03
BORDER = 0.06            # полоса гладкого дерматина по краю
DIAM_X, DIAM_Z = 4, 8    # ромбов по ширине и высоте
FACE_IN = (0, 208)       # x-диапазон лица изнутри
FACE_OUT = (216, 424)    # x-диапазон лица снаружи
SW_X = (432, 512)        # плашки
SWATCH = ["edge", "brass", "chrome", "lens", "rubber", "plate", "cord", "sill"]


def soft_noise(h, w, scale, amp, seed_shift=0):
    gh, gw = max(2, h // scale), max(2, w // scale)
    small = RNG.random((gh, gw)).astype(np.float32)
    n = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                   dtype=np.float32) / 255.0
    return (n - 0.5) * amp


def grain(h, w, amp):
    return (RNG.random((h, w)).astype(np.float32) - 0.5) * amp


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def face_coords(x0, x1):
    """Координаты лица двери в метрах: xm (0..W), zm (0 внизу..H вверху)."""
    w = x1 - x0
    xs = (np.arange(w) + 0.5) / w * W
    zs = H - (np.arange(S) + 0.5) / S * H
    return np.meshgrid(xs, zs)


def quilt_field(xm, zm):
    """Высота вспучивания ромбов (0 у шнура, 1 в середине ромба) и маска поля ромбов."""
    dx = (W - 2 * BORDER) / DIAM_X
    dz = (H - 2 * BORDER) / DIAM_Z
    a = (xm - BORDER) / dx
    b = (zm - BORDER) / dz
    u = a + b
    v = a - b
    fu = u - np.floor(u)
    fv = v - np.floor(v)
    h = np.sin(np.pi * fu) * np.sin(np.pi * fv)
    inside = (xm > BORDER) & (xm < W - BORDER) & (zm > BORDER) & (zm < H - BORDER)
    return h, inside, a, b


def make_inside():
    x0, x1 = FACE_IN
    w = x1 - x0
    xm, zm = face_coords(x0, x1)
    base = np.array([0.30, 0.085, 0.075], np.float32)       # бордовый дерматин
    h, inside, a, b = quilt_field(xm, zm)
    # свет сверху-слева: производная высоты
    gz, gx = np.gradient(np.where(inside, h, 0.0))
    shade = 1.0 + (-gx * 6.0 + gz * 9.0)                     # gz>0 — к верху картинки темнее… строки вниз
    shade = np.where(inside, np.clip(shade, 0.75, 1.3) * (0.86 + 0.22 * h), 1.0)
    # складочки у шнура (дерматин стянут к гвоздям)
    crease = np.where(inside, np.clip(1.0 - h * 9.0, 0, 1) * 0.22, 0.0)
    col = base[None, None, :] * shade[..., None] * (1.0 - crease[..., None])
    # фактура кожзама: мелкое зерно + пятна, затёртости (светлее) на выпуклостях
    col *= 1.0 + soft_noise(S, w, 6, 0.10)[..., None] + grain(S, w, 0.06)[..., None]
    col += np.where(inside, h ** 3, 0.0)[..., None] * np.array([0.05, 0.03, 0.025])
    # гладкая полоса по краю, обрезанная шнуром
    edge = ~inside
    col[edge] = (base * 0.92)[None, :] * (1.0 + soft_noise(S, w, 5, 0.08)[edge][..., None])
    cord = np.array([0.20, 0.06, 0.05])
    for xb in (BORDER, W - BORDER):
        m = np.abs(xm - xb) < 0.006
        col[m & (zm > BORDER - 0.006) & (zm < H - BORDER + 0.006)] = cord
    for zb in (BORDER, H - BORDER):
        m = np.abs(zm - zb) < 0.006
        col[m & (xm > BORDER - 0.006) & (xm < W - BORDER + 0.006)] = cord
    # потёртость у ручки и у глазка (руки), темнее внизу (обувь)
    hand = np.exp(-(((xm - (W - 0.09)) / 0.10) ** 2 + ((zm - 1.0) / 0.22) ** 2))
    col *= (1.0 - 0.18 * hand)[..., None]
    col *= (0.82 + 0.18 * np.clip(zm / 0.35, 0, 1))[..., None]
    img = to_img(col)
    # шляпки гвоздей на пересечениях шнура (латунь с бликом)
    d = ImageDraw.Draw(img)
    dx = (W - 2 * BORDER) / DIAM_X
    dz = (H - 2 * BORDER) / DIAM_Z
    nails = []
    for i in range(DIAM_X * 2 + 1):
        for j in range(DIAM_Z * 2 + 1):
            if (i + j) % 2:
                continue
            nails.append((BORDER + i * dx / 2, BORDER + j * dz / 2))
    # гвозди и по краю — частым рядом
    step = 0.075
    for xb in (BORDER, W - BORDER):
        for k in range(int((H - 2 * BORDER) / step) + 1):
            nails.append((xb, BORDER + k * (H - 2 * BORDER) / int((H - 2 * BORDER) / step)))
    for zb in (BORDER, H - BORDER):
        for k in range(int((W - 2 * BORDER) / step) + 1):
            nails.append((BORDER + k * (W - 2 * BORDER) / int((W - 2 * BORDER) / step), zb))
    uniq = []
    for p in nails:
        if all(abs(p[0] - q[0]) > 0.03 or abs(p[1] - q[1]) > 0.03 for q in uniq):
            uniq.append(p)
    for (nx, nz) in uniq:
        px = nx / W * w
        py = (H - nz) / H * S
        d.ellipse((px - 2.4, py - 2.4, px + 2.4, py + 2.4), fill=(70, 52, 22))
        d.ellipse((px - 1.8, py - 1.8, px + 1.6, py + 1.6), fill=(150, 116, 52))
        d.point((px - 0.6, py - 0.7), fill=(225, 196, 120))
    return img


def make_outside():
    x0, x1 = FACE_OUT
    w = x1 - x0
    xm, zm = face_coords(x0, x1)
    base = np.array([0.27, 0.19, 0.13], np.float32)         # коричневая молотковая эмаль
    # «молоток»: ячеистый узор — размытый шум с порогом, светлые края ячеек
    cells = soft_noise(S, w, 2, 1.0) + soft_noise(S, w, 5, 0.7)
    hammer = np.abs(cells) * 0.45 + soft_noise(S, w, 24, 0.12)
    col = base[None, None, :] * (1.0 + hammer[..., None] - 0.08) * (1.0 + grain(S, w, 0.05)[..., None])
    # выдавленная рамка-филёнка: прямоугольник с отступом 0.11 м, внутри — второй 0.17 м
    shade = np.ones_like(xm)
    for inset, depth in ((0.10, 1.0), (0.16, -0.7)):
        l, r, bt, tp = inset, W - inset, inset + 0.02, H - inset
        band = 0.012
        on_l = (np.abs(xm - l) < band) & (zm > bt) & (zm < tp)
        on_r = (np.abs(xm - r) < band) & (zm > bt) & (zm < tp)
        on_t = (np.abs(zm - tp) < band) & (xm > l) & (xm < r)
        on_b = (np.abs(zm - bt) < band) & (xm > l) & (xm < r)
        shade[on_l | on_t] *= 1.0 + 0.30 * depth          # свет сверху-слева
        shade[on_r | on_b] *= 1.0 - 0.38 * depth
    # горизонтальная перемычка-выдавка посередине
    mid = (np.abs(zm - 1.0) < 0.010) & (xm > 0.16) & (xm < W - 0.16)
    shade[mid & (zm > 1.0)] *= 1.25
    shade[mid & (zm <= 1.0)] *= 0.7
    col *= shade[..., None]
    # грязь снизу (ботинки, мытьё пола), потёртость краски у ручки и замков — проступает тёмный металл
    dirt = np.clip(1.0 - zm / 0.4, 0, 1) ** 1.5
    col *= (1.0 - 0.35 * dirt * (0.7 + soft_noise(S, w, 4, 0.8)))[..., None]
    hand = np.exp(-(((xm - (W - 0.08)) / 0.07) ** 2 + ((zm - 1.05) / 0.25) ** 2))
    wear = (hand * (0.6 + soft_noise(S, w, 2, 1.2)) > 0.55)
    col[wear] = col[wear] * 0.55 + np.array([0.10, 0.09, 0.08]) * 0.45
    # царапины ключом вокруг замков
    img = to_img(col)
    d = ImageDraw.Draw(img)
    for zc in (1.0 - 0.09, 1.30):
        cx, cy = (W - 0.075) / W * w, (H - zc) / H * S
        for _ in range(14):
            ang = RNG.uniform(0, 2 * np.pi)
            r0, r1 = RNG.uniform(3, 5), RNG.uniform(6, 11)
            d.line((cx + np.cos(ang) * r0, cy + np.sin(ang) * r0, cx + np.cos(ang) * r1, cy + np.sin(ang) * r1),
                   fill=(110, 100, 90), width=1)
    # мелом нацарапанное число на двери снизу (кто-то из соседей считал квартиры)
    return img.filter(ImageFilter.SMOOTH)


def swatch(name, w, h):
    sn = soft_noise(h, w, 4, 0.10)[..., None] + grain(h, w, 0.05)[..., None]
    yy = np.linspace(0, 1, h)[:, None, None]
    if name == "edge":
        c = np.array([0.14, 0.11, 0.09]) * (1 + sn)
    elif name == "brass":
        c = np.array([0.62, 0.47, 0.22]) * (1.25 - 0.55 * yy) * (1 + sn * 0.6)
    elif name == "chrome":
        c = np.array([0.66, 0.66, 0.64]) * (1.3 - 0.8 * yy) * (1 + sn * 0.5)
    elif name == "lens":
        c = np.array([0.05, 0.06, 0.07]) + 0.25 * np.exp(-((yy - 0.3) / 0.12) ** 2)
    elif name == "rubber":
        c = np.array([0.045, 0.04, 0.04]) * (1 + sn)
    elif name == "cord":
        c = np.array([0.20, 0.06, 0.05]) * (1 + sn)
    elif name == "sill":
        c = np.array([0.30, 0.28, 0.25]) * (1 + sn * 1.5)
    else:  # plate — латунная табличка с номером
        c = np.array([0.55, 0.42, 0.20]) * (1.15 - 0.3 * yy) * (1 + sn * 0.4)
    a = np.broadcast_to(c, (h, w, 3)).copy()
    img = to_img(a)
    if name == "plate":
        d = ImageDraw.Draw(img)
        d.rectangle((1, 1, w - 2, h - 2), outline=(80, 58, 24))
        try:
            font = ImageFont.truetype("arialbd.ttf", 40)
        except OSError:
            font = ImageFont.load_default()
        d.text((w / 2 + 1, h / 2 + 1), "47", fill=(50, 36, 14), font=font, anchor="mm")
        d.text((w / 2, h / 2), "47", fill=(28, 20, 8), font=font, anchor="mm")
    return img


def main():
    atlas = Image.new("RGB", (S, S), (20, 16, 14))
    atlas.paste(make_inside(), (FACE_IN[0], 0))
    atlas.paste(make_outside(), (FACE_OUT[0], 0))
    sw = SW_X[1] - SW_X[0]
    for i, name in enumerate(SWATCH):
        atlas.paste(swatch(name, sw, 64), (SW_X[0], i * 64))
    atlas.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
