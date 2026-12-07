"""Текстуры коробки кухни из фото автора (docs/references/kitchen).

Запуск из корня проекта:  python blender/build_kitchen_textures.py
Нужны Pillow и numpy. Пишет в locations/apartment/textures/:
  kt_wall.png        штукатурка, 256 px = 1 м   (фото 3)
  kt_ceiling.png     потолок,    256 px = 2 м   (фото 4)
  kt_floor.png       плитка 40 см, 256 px = 1,6 м (4×4 плитки, поверхность из фото 2)
  kt_door.png        дверь кухни, 256×256: верх — белая краска, низ — рифлёное
                     коричневое стекло (фото 2)
  kt_backsplash.png  фартук, плитка 12 см, 5 рядов (зелёный, 3 белых, зелёный),
                     256×128 px = 1,2 × 0,6 м (цвета из фото 4)
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "docs/references/kitchen"
OUT = ROOT / "locations/apartment/textures"
RNG = np.random.default_rng(47)


def load(name):
    return Image.open(REF / name).convert("RGB")


def arr(im):
    return np.asarray(im, dtype=np.float32) / 255.0


def to_img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def flatten_light(a, radius):
    """Убрать крупный перепад света с фото, оставить мелкий рисунок поверхности."""
    blur = arr(to_img(a).filter(ImageFilter.GaussianBlur(radius)))
    mean = a.reshape(-1, 3).mean(0)
    return a / np.maximum(blur, 1e-3) * mean


def flatten_wrap(a, radius):
    """Как flatten_light, но для уже бесшовной картинки: размытие с заворотом краёв."""
    h, w, _ = a.shape
    big = np.tile(a, (3, 3, 1))
    blur = arr(to_img(big).filter(ImageFilter.GaussianBlur(radius)))[h:2 * h, w:2 * w]
    return a / np.maximum(blur, 1e-3) * a.reshape(-1, 3).mean(0)


def seamless(a):
    """Бесшовность: смесь с копией, сдвинутой на половину, по маске «дальше от краёв»."""
    h, w, _ = a.shape
    shifted = np.roll(np.roll(a, h // 2, 0), w // 2, 1)
    y = np.abs(np.linspace(-1, 1, h))[:, None]
    x = np.abs(np.linspace(-1, 1, w))[None, :]
    m = np.clip(1.0 - np.maximum(x, y), 0, 1)
    m = np.clip(m * 2.2, 0, 1)[..., None]
    return a * m + shifted * (1 - m)


def soft_noise(h, w, scale, amp):
    """Мягкий шум, бесшовный (сетка повторена 3×3, берём середину)."""
    gh, gw = max(2, h // scale), max(2, w // scale)
    small = RNG.random((gh, gw)).astype(np.float32)
    big = np.tile(small, (3, 3))
    n = np.asarray(Image.fromarray((big * 255).astype(np.uint8)).resize((w * 3, h * 3), Image.BICUBIC),
                   dtype=np.float32)[h:2 * h, w:2 * w] / 255.0
    return (n - 0.5) * amp


def tint(a, rgb, strength):
    return a * (1 - strength) + np.asarray(rgb, np.float32) * strength


# ---------------------------------------------------------------- стена
def make_wall():
    a = arr(load("03_sofa_table.jpg").crop((620, 120, 1220, 720)))  # ~1 м чистой стены
    a = flatten_light(a, 60)
    m = a.reshape(-1, 3).mean(0)
    a = m + (a - m) * 1.7                              # рельеф штукатурки ярче
    a = seamless(a)
    a = flatten_wrap(a, 25)                            # убрать «клетку» от склейки
    im = to_img(a).resize((256, 256), Image.LANCZOS)
    a = arr(im)
    a = tint(a, (0.88, 0.82, 0.64), 0.22)             # кремово-бежевый, как на фото 1 и 3
    a *= 1.0 + soft_noise(256, 256, 64, 0.07)[..., None]  # пятна «венецианки»
    to_img(a).save(OUT / "kt_wall.png")


# ---------------------------------------------------------------- потолок
def make_ceiling():
    a = arr(load("04_kitchen_set.jpg").crop((300, 60, 1100, 360)))
    a = flatten_light(a, 50)
    a = np.concatenate([a, a[::-1]], 0)[:, :600]      # квадрат 600×600 из полосы, зеркально
    a = seamless(a)
    a = flatten_wrap(a, 25)
    a = arr(to_img(a).resize((256, 256), Image.LANCZOS))
    a = tint(a, (0.86, 0.84, 0.76), 0.35)
    a *= 1.0 + soft_noise(256, 256, 64, 0.06)[..., None]
    to_img(a).save(OUT / "kt_ceiling.png")


# ---------------------------------------------------------------- пол
def floor_surface():
    """Поверхность плитки — из почти фронтальных кусков пола на фото 2."""
    src = load("02_from_window_to_door.jpg")
    boxes = [(785, 1755, 915, 1915), (640, 1580, 715, 1645)]
    patches = []
    for b in boxes:
        p = arr(src.crop(b))
        p = flatten_light(p, 20)
        patches.append(p)
    return patches


def make_floor():
    size, n = 256, 4
    t = size // n                       # 64 px = 40 см
    grout = 2
    base = np.array([0.77, 0.72, 0.62], np.float32)   # бежевая плитка (фото 1, 2)
    patches = floor_surface()
    img = np.zeros((size, size, 3), np.float32)
    for j in range(n):
        for i in range(n):
            p = patches[(i + j * 3) % len(patches)]
            p = arr(to_img(p).resize((t, t), Image.LANCZOS))
            if (i + j) % 2:
                p = p[:, ::-1]
            detail = p / p.reshape(-1, 3).mean(0)
            tone = 1.0 + RNG.uniform(-0.035, 0.035)
            tile = base * detail * tone
            # грязь к краям плитки
            yy, xx = np.mgrid[0:t, 0:t].astype(np.float32)
            edge = np.minimum(np.minimum(xx, t - 1 - xx), np.minimum(yy, t - 1 - yy))
            tile *= (1 - 0.10 * np.exp(-edge / 3.0))[..., None]
            img[j * t:(j + 1) * t, i * t:(i + 1) * t] = tile
    g = np.array([0.36, 0.32, 0.27], np.float32)       # серо-коричневые швы
    for k in range(n):
        s = k * t
        for d in range(-grout // 2, grout - grout // 2):
            img[(s + d) % size, :] = g
            img[:, (s + d) % size] = g
    img *= 1.0 + soft_noise(size, size, 32, 0.08)[..., None]  # общая грязь
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.6)))
    to_img(img).save(OUT / "kt_floor.png")


# ---------------------------------------------------------------- фартук
def make_backsplash():
    w, h = 256, 128                    # 1,2 × 0,6 м
    cols, rows = 10, 5                 # плитка 12 × 12 см
    tw, th = w / cols, h / rows
    src = arr(load("04_kitchen_set.jpg").crop((250, 1095, 320, 1150)))  # одна чистая белая плитка
    src = flatten_light(src, 15)
    detail = src / src.reshape(-1, 3).mean(0)
    white = np.array([0.86, 0.87, 0.84], np.float32)
    green = np.array([0.62, 0.72, 0.63], np.float32)   # бледно-зелёный ряд (фото 4)
    g = np.array([0.55, 0.55, 0.52], np.float32)
    img = np.zeros((h, w, 3), np.float32)
    for r in range(rows):
        col = green if r in (0, rows - 1) else white
        y0, y1 = int(round(r * th)), int(round((r + 1) * th))
        for c in range(cols):
            x0, x1 = int(round(c * tw)), int(round((c + 1) * tw))
            d = arr(to_img(detail * 0.5).resize((x1 - x0, y1 - y0), Image.LANCZOS)) * 2.0
            tone = 1.0 + RNG.uniform(-0.03, 0.03)
            cell = col * d * tone
            # мягкий блик-градиент сверху вниз нарисован (света в игре нет)
            cell *= np.linspace(1.03, 0.95, y1 - y0)[:, None, None]
            img[y0:y1, x0:x1] = cell
            img[y0:y1, x0] = g
            img[y0, x0:x1] = g
    img *= 1.0 + soft_noise(h, w, 24, 0.06)[..., None]
    img[-10:] *= np.linspace(1.0, 0.85, 10)[:, None, None]  # жир и грязь у столешницы
    img = arr(to_img(img).filter(ImageFilter.GaussianBlur(0.5)))
    to_img(img).save(OUT / "kt_backsplash.png")


# ---------------------------------------------------------------- дверь
def make_door():
    # краска: мелкий рисунок со стены, но светлый и холодный белый
    wall = arr(load("03_sofa_table.jpg").crop((700, 200, 1000, 500)))
    wall = flatten_light(wall, 30)
    d = wall / wall.reshape(-1, 3).mean(0)
    d = 1.0 + (d - 1.0) * 0.35
    paint = np.array([0.88, 0.87, 0.82], np.float32) * arr(to_img(d * 0.5).resize((256, 128), Image.LANCZOS)) * 2.0
    paint *= 1.0 + soft_noise(128, 256, 32, 0.05)[..., None]
    paint[:, :40] *= np.linspace(0.86, 1.0, 40)[None, :, None]    # засаленный край у ручки
    # стекло: рифление нарисовано шумом (на фото стекло перекрыто рамой и полотенцем),
    # цвет — тёмно-коричневый, как на фото 2
    n = soft_noise(128, 256, 6, 1.0) + soft_noise(128, 256, 14, 0.7) + soft_noise(128, 256, 40, 0.5)
    ridge = np.abs(np.sin(n * 7.0))                          # блики рифления
    shade = 0.75 + 0.55 * ridge
    glass = np.array([0.28, 0.18, 0.10], np.float32) * shade[..., None]
    glass = arr(to_img(glass).filter(ImageFilter.GaussianBlur(0.7)))
    img = np.concatenate([paint, glass], 0)
    to_img(img).save(OUT / "kt_door.png")


if __name__ == "__main__":
    make_wall()
    make_ceiling()
    make_floor()
    make_backsplash()
    make_door()
    print("ok:", [p.name for p in sorted(OUT.glob("kt_*.png"))])
