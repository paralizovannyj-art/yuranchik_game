"""Текстуры раковины в ванной и мелочей на ней — по фото автора docs/references/bathroom/01_sink_mirror.webp
и 05_sink_closeup.webp. Нарисованы кодом по настоящим 3D-координатам формы (bt_sink_shape.py), мелкая
фактура фаянса (сеточка трещинок глазури) — высокие частоты фото 05.
  bt_sink.png        512×512 — фаянс: полочка и борт сверху, внешний борт, чаша, низ; хромовый слив с
                     решёткой; щель перелива, серый мокрый след по левой стенке, ржавая дорожка от носа
                     смесителя к сливу, налёт вокруг слива, точки и сколы, пыль у стены, следы мыла под
                     мыльницами; гайка выпуска и белый сифон.
  bt_sink_smalls.png 256×256 — мятная мыльница (рифлёное дно), белая пожелтевшая мыльница с решёткой,
                     обмылок, кусок мыла, жёлтая губка с порами, чёрный абразив.
Свет и тени нарисованы мягко (база → тень → свет), материал в игре матовый.
Запуск обычным Python (Pillow, numpy):  python blender/build_bt_sink_tex.py
Потом модели — blender/build_bt_sink.py в живом Blender.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bt_sink_shape as S  # noqa: E402

ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, "locations", "apartment", "textures")
PHOTO = os.path.join(ROOT, "docs", "references", "bathroom", "05_sink_closeup.webp")
rng = np.random.default_rng(2026_12_13)


def blur(a, r):
    if r <= 0:
        return a
    if a.ndim == 3:
        return np.stack([blur(a[..., i], r) for i in range(a.shape[2])], -1)
    k = int(math.ceil(r * 3))
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / r) ** 2)
    g /= g.sum()
    a = np.pad(a.astype(np.float32), k, mode="reflect")
    a = np.apply_along_axis(lambda m: np.convolve(m, g, mode="valid"), 0, a)
    return np.apply_along_axis(lambda m: np.convolve(m, g, mode="valid"), 1, a).astype(np.float32)


def noise(h, w, r, wrap_x=False):
    """Плавный шум ~N(0, 1) с пятном r пикселей (wrap_x — бесшовно по горизонтали)."""
    if wrap_x:
        n = rng.random((h, w * 3)).astype(np.float32)
        n = blur(n, r)[:, w:2 * w]
    else:
        n = blur(rng.random((h, w)).astype(np.float32), r)
    return (n - n.mean()) / (n.std() + 1e-6)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, col, w):
    w = np.clip(w, 0, 1)[..., None]
    return a * (1 - w) + np.asarray(col, np.float32) * w


def photo_detail(h, w):
    """Мелкая фактура глазури с фото 05 (борт спереди): высокие частоты, ±."""
    ph = Image.open(PHOTO).convert("L")
    tiles = []
    for box in ((830, 380, 1110, 600), (180, 560, 420, 760)):   # гладкий фаянс чаши справа и слева
        t = np.asarray(ph.crop(box).resize((w, max(8, h // 2)), Image.BICUBIC), np.float32) / 255
        tiles.append(np.clip(t - blur(t, 1.2), -0.06, 0.06))
    d = np.concatenate(tiles, 0)
    d = np.asarray(Image.fromarray(((d + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                   np.float32) / 255 - 0.5
    return d


def seg_dist(px, py, pts):
    """Расстояние от точек (px, py) до ломаной pts."""
    best = np.full(px.shape, 1e9, np.float32)
    along = np.zeros(px.shape, np.float32)
    acc = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        t = np.clip(((px - x0) * dx + (py - y0) * dy) / L2, 0, 1)
        d = np.hypot(px - (x0 + t * dx), py - (y0 + t * dy))
        m = d < best
        best = np.where(m, d, best)
        along = np.where(m, acc + t * math.sqrt(L2), along)
        acc += math.sqrt(L2)
    return best, along / acc


PORC = np.array([0.86, 0.855, 0.815], np.float32)     # фаянс: тёплый серо-белый
GREY = (0.50, 0.50, 0.47)
RUST = (0.60, 0.43, 0.25)


def dirt_common(col, p, det, rough):
    """Общая грязь фаянса по 3D-точкам p (…, 3): мокрый след, ржавчина, налёт у слива, точки."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    in_bowl = z < S.Z1 - 0.004
    # серый мокрый след по левой стенке к сливу (фото 05)
    d, t = seg_dist(x, y, [(-0.175, -0.335), (-0.12, -0.30), (-0.06, -0.27), (-0.015, -0.252)])
    w = smooth(0.034, 0.008, d) * (0.30 + 0.12 * rough) * smooth(0.0, 0.25, t) * in_bowl
    col = mix(col, GREY, w)
    # ржавая дорожка от носа смесителя: капает на заднюю стенку и стекает к сливу
    d, t = seg_dist(x, y, [(-0.03, -0.135), (-0.022, -0.175), (-0.012, -0.215), (-0.004, -0.24)])
    w = smooth(0.016, 0.003, d + 0.004 * rough) * (0.22 + 0.25 * t) * in_bowl
    col = mix(col, RUST, w)
    # налёт вокруг слива
    r = np.hypot(x - S.D[0], y - S.D[1])
    w = smooth(0.075, 0.037, r) * 0.32 * (0.8 + 0.3 * rough) * in_bowl
    col = mix(col, (0.55, 0.52, 0.45), w)
    # мелкие тёмные точки и сколы
    dots = noise(*det.shape, 0.7) > 3.0
    col = mix(col, (0.35, 0.34, 0.32), dots * 0.5)
    return col


def make_sink():
    img = np.zeros((S.SIZE, S.SIZE, 3), np.float32)

    def unwrap(sec):
        x0, y0, x1, y1 = S.REG[sec]
        h, w = y1 - y0, x1 - x0
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = (xx + 0.5) / w, (yy + 0.5) / h
        return (x0, y0, x1, y1), u, v, S.point(sec, u, v)

    # ---------------------------------------------------------- полочка сверху (проекция)
    x0, y0, x1, y1 = S.REG["deck"]
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    X = S.DECK_X[0] + (xx + 0.5) / w * (S.DECK_X[1] - S.DECK_X[0])
    Y = S.DECK_Y[0] + (yy + 0.5) / h * (S.DECK_Y[1] - S.DECK_Y[0])
    det = photo_detail(h, w)
    rough = noise(h, w, 6)
    col = np.broadcast_to(PORC, (h, w, 3)).copy()
    col *= (1.0 + det[..., None] * 0.9 + rough[..., None] * 0.012)
    # свет лампы над зеркалом — чуть светлее сзади-по центру, к краям мягко темнее
    col *= (0.96 + 0.05 * smooth(-0.42, 0.0, Y) - 0.04 * smooth(0.16, 0.25, np.abs(X)))[..., None]
    # пыль и серость у стены
    col = mix(col, (0.58, 0.56, 0.50), smooth(-0.025, 0.0, Y) * (0.45 + 0.1 * rough))
    # следы под мыльницами: зеленоватый ореол у мятной, жёлто-мыльный у белой
    e = np.hypot((X + 0.175) / 0.075, (Y + 0.065) / 0.057)
    col = mix(col, (0.70, 0.76, 0.70), smooth(1.15, 0.95, e) * 0.35)
    e = np.maximum(np.abs(X - 0.165) / 0.068, np.abs(Y + 0.06) / 0.052)
    col = mix(col, (0.82, 0.78, 0.62), smooth(1.12, 0.96, e) * 0.35)
    # у губки — серая мокрая полоса
    e = np.maximum(np.abs(X + 0.06) / 0.065, np.abs(Y + 0.045) / 0.045)
    col = mix(col, (0.66, 0.65, 0.60), smooth(1.15, 0.9, e) * 0.25)
    # рядом с краем чаши — блик глазури (лампа отражается в скруглении)
    p = np.stack([X, Y, np.full_like(X, S.Z1)], -1)
    col = dirt_common(col, p, det, rough)
    img[y0:y1, x0:x1] = col

    # ---------------------------------------------------------- чаша (развёртка)
    (x0, y0, x1, y1), u, v, p = unwrap("bowl")
    h, w = y1 - y0, x1 - x0
    det = photo_detail(h, w)
    rough = noise(h, w, 5, wrap_x=True)
    X, Y, Z = p[..., 0], p[..., 1], p[..., 2]
    col = np.broadcast_to(PORC, (h, w, 3)).copy()
    col *= (1.0 + det[..., None] * 0.8 + rough[..., None] * 0.012)
    # передняя внутренняя стенка смотрит на лампу — светлее; задняя под полочкой — в тени; дно — мягкая тень
    front = smooth(-0.13, -0.36, Y)
    depth = (S.Z1 - Z) / (S.Z1 - S.ZB)
    shade = 0.90 + 0.08 * front - 0.08 * smooth(0.5, 1.0, depth) * (1 - front) - 0.05 * smooth(0.0, 0.15, depth) * (1 - front)
    col *= shade[..., None]
    # блик-полоса на скруглении края (глазурь)
    col *= (1.0 + 0.10 * np.exp(-((v - 0.03) / 0.02) ** 2) * (0.6 + 0.4 * front))[..., None]
    # щель перелива на задней стенке
    zc = S.Z1 - 0.036
    slot = np.maximum(np.abs(X) / 0.028, np.abs(Z - zc) / 0.0055)
    back = Y > -0.2
    col = mix(col, (0.62, 0.61, 0.58), smooth(1.45, 1.2, slot) * back * 0.6)       # ободок
    col = mix(col, (0.06, 0.06, 0.06), smooth(1.05, 0.9, slot) * back)              # дыра
    col = mix(col, (0.45, 0.42, 0.36), smooth(0.03, 0.0, Z - (zc - 0.007)) * smooth(0.0, 0.03, Z - (zc - 0.035)) *
              smooth(0.03, 0.012, np.abs(X)) * back * 0.35)                          # потёк под щелью
    col = dirt_common(col, p, det, rough)
    img[y0:y1, x0:x1] = col

    # ---------------------------------------------------------- внешний борт (развёртка)
    (x0, y0, x1, y1), u, v, p = unwrap("apron")
    h, w = y1 - y0, x1 - x0
    det = photo_detail(h, w)
    rough = noise(h, w, 5, wrap_x=True)
    X, Y, Z = p[..., 0], p[..., 1], p[..., 2]
    col = np.broadcast_to(PORC, (h, w, 3)).copy()
    col *= (1.0 + det[..., None] * 0.9 + rough[..., None] * 0.015)
    # скругление сверху — блик, вниз борт уходит в тень, нижнее скругление тёмное
    sh = 1.04 - 0.10 * smooth(0.25, 0.95, v) - 0.14 * smooth(0.78, 1.0, v)
    sh += 0.10 * np.exp(-((v - 0.16) / 0.05) ** 2)
    col *= sh[..., None]
    # вертикальные серые потёки по переду от края вниз
    streak = noise(h, w * 1, 1.2, wrap_x=True)
    streak = blur(np.repeat(streak[:1], h, 0), 0.6)
    col = mix(col, (0.62, 0.61, 0.57), smooth(1.4, 2.2, streak) * smooth(0.15, 0.4, v) * smooth(1.0, 0.6, v) * 0.18 * (Y < -0.25))
    # сколы на скруглении
    chips = (noise(h, w, 0.8, wrap_x=True) > 2.6) & (v < 0.35)
    col = mix(col, (0.48, 0.47, 0.44), chips * 0.7)
    img[y0:y1, x0:x1] = col

    # ---------------------------------------------------------- низ
    (x0, y0, x1, y1), u, v, p = unwrap("under")
    h, w = y1 - y0, x1 - x0
    rough = noise(h, w, 3, wrap_x=True)
    col = np.broadcast_to(PORC * 0.62, (h, w, 3)).copy()
    col *= (1.0 + rough[..., None] * 0.04)[..., :]
    col *= (0.85 + 0.15 * smooth(0.0, 1.0, v))[..., None]
    col = mix(col, (0.36, 0.34, 0.30), smooth(0.2, -0.5, v - 0.3) * 0.2)
    img[y0:y1, x0:x1] = col

    # ---------------------------------------------------------- слив: хромовое кольцо и решётка
    x0, y0, x1, y1 = S.REG["drain"]
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rpx = w / 2 - 2
    dx, dy = (xx + 0.5 - w / 2) / rpx * S.DR_UV, -(yy + 0.5 - h / 2) / rpx * S.DR_UV
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    rough = noise(h, w, 2)
    chrome = 0.56 + 0.16 * np.cos(a - 2.2) + 0.04 * rough             # блик сверху-слева
    col = np.stack([chrome * 0.98, chrome, chrome * 1.02], -1)
    flange = (r > S.GRATE_R) & (r < S.RD)
    col *= np.where(flange, 1.0 + 0.18 * np.exp(-((r - 0.0335) / 0.0015) ** 2), 1.0)[..., None]
    # стенка углубления — тёмная
    col = mix(col, (0.22, 0.22, 0.22), smooth(0.0315, 0.0295, r) * smooth(0.0285, 0.0295, r))
    # решётка: тусклее, шесть дырочек по кругу и винт в центре
    grate = r < S.GRATE_R
    col = mix(col, (0.40, 0.40, 0.39), grate * 0.45)
    for k in range(6):
        hx, hy = 0.0165 * math.cos(math.pi / 3 * k + 0.3), 0.0165 * math.sin(math.pi / 3 * k + 0.3)
        dh = np.hypot(dx - hx, dy - hy)
        col = mix(col, (0.30, 0.29, 0.27), smooth(0.0062, 0.0048, dh) * 0.8)     # фаска
        col = mix(col, (0.03, 0.03, 0.03), smooth(0.0046, 0.0036, dh))
    dc = np.hypot(dx, dy)
    col = mix(col, (0.30, 0.30, 0.29), smooth(0.0045, 0.0035, dc))
    col = mix(col, (0.70, 0.70, 0.70), smooth(0.0032, 0.0022, dc) * 0.8)
    col = mix(col, (0.18, 0.18, 0.17), (np.abs(dx) < 0.0005) * (dc < 0.003))
    # грязь у кольца и в дырочках
    col = mix(col, (0.38, 0.33, 0.26), smooth(0.031, 0.036, r) * 0.25 * (r < 0.037) + (rough > 1.2) * grate * 0.2)
    col = np.where((r > S.RD)[..., None], np.asarray(PORC) * 0.78, col)
    img[y0:y1, x0:x1] = col

    # ---------------------------------------------------------- сифон (белый пластик) и гайка (хром)
    x0, y0, x1, y1 = S.REG["pipe"]
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx + 0.5) / w
    sh = 0.78 + 0.14 * np.cos(2 * np.pi * u - 0.6)
    col = np.stack([sh * 0.86, sh * 0.85, sh * 0.80], -1) * (1 + noise(h, w, 2)[..., None] * 0.02)
    col = mix(col, (0.45, 0.42, 0.36), smooth(0.4, 1.0, (yy + 0.5) / h) * 0.25)
    img[y0:y1, x0:x1] = col
    x0, y0, x1, y1 = S.REG["nut"]
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (xx + 0.5) / w
    sh = 0.45 + 0.2 * np.cos(2 * np.pi * u - 0.6) + 0.05 * np.sin(yy * 1.7)
    img[y0:y1, x0:x1] = np.stack([sh, sh, sh * 1.02], -1)

    img = np.clip(img, 0, 1)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, "bt_sink.png"))


# ================================================================ мелочи
def make_smalls():
    img = np.zeros((S.SMALL, S.SMALL, 3), np.float32) + 0.5

    def planar(reg):
        x0, y0, x1, y1 = S.SREG[reg]
        ex, ey = S.SEXT[reg]
        h, w = y1 - y0, x1 - x0
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        X = ((xx + 0.5) / w - 0.5) * 2 * ex
        Y = (0.5 - (yy + 0.5) / h) * 2 * ey
        return (x0, y0, x1, y1), X, Y, h, w

    # мятная мыльница
    (x0, y0, x1, y1), X, Y, h, w = planar("mint")
    e = np.hypot(X / 0.066, Y / 0.049)
    ang = np.arctan2(Y / 0.049, X / 0.066)
    rough = noise(h, w, 2)
    base = np.array([0.50, 0.78, 0.70], np.float32)
    col = np.broadcast_to(base, (h, w, 3)).copy() * (1 + rough[..., None] * 0.025)
    light = 0.06 * np.cos(ang - 2.3)                                   # свет сверху-сзади-слева
    col *= (1.0 + np.where(e > 0.93, 0.10 + light * 2, 0.0) - np.where((e > 0.80) & (e < 0.93), 0.10, 0.0))[..., None]
    col *= (1.0 + 0.12 * np.exp(-((e - 0.975) / 0.012) ** 2) * (np.cos(ang - 2.3) > 0))[..., None]
    # рифлёное дно: овальные рёбра и прорези-«капли»
    inner = e < 0.78
    rib = 0.5 + 0.5 * np.cos(e * 2 * np.pi / 0.13)
    col *= (1 + inner * (rib - 0.5) * 0.16)[..., None]
    for k in range(-2, 3):
        d = np.maximum(np.abs(X - k * 0.018) / 0.004, np.abs(Y) / 0.022)
        col = mix(col, base * 0.45, smooth(1.1, 0.9, d) * inner)
    # мыльный налёт в рёбрах и грязь у бортика
    col = mix(col, (0.86, 0.88, 0.82), inner * smooth(1.6, 2.4, noise(h, w, 1)) * 0.5)
    col = mix(col, (0.35, 0.45, 0.40), smooth(0.80, 0.86, e) * smooth(0.95, 0.88, e) * 0.35)
    img[y0:y1, x0:x1] = col

    # белая мыльница (пожелтевший пластик)
    (x0, y0, x1, y1), X, Y, h, w = planar("white")
    rough = noise(h, w, 2)
    base = np.array([0.88, 0.85, 0.75], np.float32)
    col = np.broadcast_to(base, (h, w, 3)).copy() * (1 + rough[..., None] * 0.03)
    box = np.maximum(np.abs(X) / 0.06, np.abs(Y) / 0.045)
    col *= (1 + 0.10 * smooth(0.93, 0.97, box) * smooth(1.0, 0.98, box) - 0.12 * smooth(0.9, 0.94, box) * smooth(0.97, 0.94, box))[..., None]
    grate = (np.abs(X) < 0.050) & (np.abs(Y) < 0.035)
    col *= np.where(grate, 0.97, 1.0)[..., None]
    for ry in (-0.022, 0.0, 0.022):                                       # прорези в три ряда
        for rx in np.linspace(-0.038, 0.038, 7):
            d = np.maximum(np.abs(X - rx) / 0.0035, np.abs(Y - ry) / 0.0075)
            col = mix(col, (0.30, 0.27, 0.22), smooth(1.15, 0.9, d))
    col = mix(col, (0.55, 0.45, 0.30), (noise(h, w, 0.8) > 2.5) * 0.45)    # бурые точки
    col = mix(col, (0.72, 0.66, 0.50), smooth(0.85, 1.0, box) * 0.25)
    img[y0:y1, x0:x1] = col

    # обмылок и кусок мыла
    for reg, base, sz in (("soap_worn", (0.88, 0.86, 0.80), (0.039, 0.022)), ("soap_bar", (0.93, 0.88, 0.74), (0.0375, 0.0235))):
        (x0, y0, x1, y1), X, Y, h, w = planar(reg)
        rough = noise(h, w, 2)
        e = np.hypot(X / sz[0], Y / sz[1])
        col = np.broadcast_to(np.array(base, np.float32), (h, w, 3)).copy()
        col *= (1.04 - 0.16 * smooth(0.55, 1.0, e) + 0.05 * smooth(0.3, 0.0, np.hypot(X / sz[0] + 0.3, Y / sz[1] - 0.3)) +
                rough * 0.02)[..., None]
        if reg == "soap_worn":
            col = mix(col, (0.45, 0.43, 0.40), (np.abs(noise(h, w, 1.5)) < 0.06) * smooth(0.9, 0.6, e) * 0.5)  # трещинки
        else:
            d = np.maximum(np.abs(X) / 0.02, np.abs(Y) / 0.009)
            col *= (1 - 0.06 * smooth(0.85, 1.0, d) * smooth(1.15, 1.0, d))[..., None]                      # оттиск
        img[y0:y1, x0:x1] = col

    # губка: поролон с порами (развёртка по периметру, верх — у абразива)
    x0, y0, x1, y1 = S.SREG["sponge"]
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = (yy + 0.5) / h
    col = np.broadcast_to(np.array([0.93, 0.68, 0.24], np.float32), (h, w, 3)).copy()
    col *= (1 + noise(h, w, 1.5, wrap_x=True)[..., None] * 0.04)
    pores = np.zeros((h, w), np.float32)
    for _ in range(170):
        cx, cy, rr = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.8, 2.6)
        dd = np.hypot(np.minimum(np.abs(xx - cx), w - np.abs(xx - cx)), (yy - cy) * 1.0)
        pores = np.maximum(pores, smooth(rr, rr * 0.5, dd))
    col = mix(col, (0.55, 0.33, 0.07), pores * 0.85)
    col *= (0.82 + 0.18 * smooth(0.0, 0.25, v) - 0.15 * smooth(0.7, 1.0, v))[..., None]   # тень под абразивом, низ
    img[y0:y1, x0:x1] = col

    # чёрный абразив
    x0, y0, x1, y1 = S.SREG["pad"]
    h, w = y1 - y0, x1 - x0
    fib = noise(h, w, 0.7) * 0.6 + noise(h, w, 2) * 0.4
    col = np.stack([0.12 + 0.05 * fib, 0.13 + 0.05 * fib, 0.12 + 0.05 * fib], -1)
    col = mix(col, (0.45, 0.45, 0.42), (fib > 1.6) * 0.5)                  # засохшая пена
    img[y0:y1, x0:x1] = col

    img = np.clip(img, 0, 1)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, "bt_sink_smalls.png"))


if __name__ == "__main__":
    make_sink()
    make_smalls()
    print("ok: bt_sink.png, bt_sink_smalls.png")
