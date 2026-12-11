"""Текстуры площадки подъезда на этаже Юрчика (у квартиры 47).

Запуск из корня проекта:  python blender/build_landing_textures.py   (нужны Pillow и numpy)
Пишет в locations/apartment/textures/:
  ls_wall.png      192×512 = 1,03 × 2,75 м (вся высота этажа): снизу до 1,6 м — зелёная масляная краска,
                   тёмная полоса-отбивка, сверху — побелка; потёки, затёртости, сколы до штукатурки
  ls_floor.png     256×256 = 1 м: метлахская плитка 12,5 см, коричнево-терракотовая шашка, стёртая
  ls_ceiling.png   256×256 = 2 м: побелка, жёлтые разводы, копоть
  ls_concrete.png  256×256 = 1 м: бетон ступеней и плит, крашеный серым, затоптанный
  ls_props.png     128×128 атлас моделей площадки (blender/build_landing_props.py): плашки 32 px —
                   (0,0) дерево поручня, (32,0) краска балясин, (64,0) стекло лампочки, (96,0) карболит
                   патрона, (0,32) провод, (32,32) — ржавая сталь; низ 128×64 — резиновый коврик
Материалы — locations/apartment/materials/ls_*.tres (мировой triplanar; у стены высота 1:1 с этажом,
поэтому полоса краски у всех стен на одной высоте).
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "locations/apartment/textures"
RNG = np.random.default_rng(48)


def noise(h, w, scale, amp, wrap=True):
    """Мягкий бесшовный шум."""
    gh, gw = max(2, h // scale), max(2, w // scale)
    small = RNG.random((gh, gw)).astype(np.float32)
    if wrap:
        big = np.tile(small, (3, 3))
        n = np.asarray(Image.fromarray((big * 255).astype(np.uint8)).resize((w * 3, h * 3), Image.BICUBIC),
                       dtype=np.float32)[h:2 * h, w:2 * w] / 255.0
    else:
        n = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC),
                       dtype=np.float32) / 255.0
    return (n - 0.5) * amp


def grain(h, w, amp):
    return (RNG.random((h, w)).astype(np.float32) - 0.5) * amp


def img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def make_wall():
    w, h = 192, 512
    H = 2.75
    zs = H - (np.arange(h) + 0.5) / h * H          # высота от пола, м (строка 0 — потолок)
    z = np.repeat(zs[:, None], w, 1)
    paint_top = 1.60
    green = np.array([0.20, 0.33, 0.27])            # масляная зелёная
    white = np.array([0.74, 0.73, 0.66])            # побелка, пожелтевшая
    col = np.where((z < paint_top)[..., None], green, white).astype(np.float32)
    # масляная краска: мазки кистью по горизонтали, неровный слой; побелка — пятнами
    brush = noise(h, w * 4, 3, 0.10)[:, ::4] + noise(h, w, 24, 0.10)
    blot = noise(h, w, 10, 0.14) + noise(h, w, 40, 0.10)
    k = np.where(z < paint_top, 1.0 + brush, 1.0 + blot)
    col *= k[..., None]
    col *= 1.0 + grain(h, w, 0.05)[..., None]
    # отбивка: тёмная полоса 2 см по верху краски
    band = (z >= paint_top - 0.02) & (z < paint_top + 0.005)
    col[band] = np.array([0.10, 0.16, 0.13])
    # грязь: внизу (швабра, ботинки), на уровне рук и плеч — затёрто, жирно темнее
    dirt_low = np.clip(1.0 - z / 0.35, 0, 1) ** 1.3
    hands = np.exp(-((z - 1.15) / 0.30) ** 2) * (0.5 + noise(h, w, 14, 1.0))
    col *= (1.0 - 0.30 * dirt_low - 0.10 * np.clip(hands, 0, 1))[..., None]
    # побелка выше — копоть и жёлтые потёки сверху
    soot = np.clip((z - 2.2) / 0.55, 0, 1) * (0.5 + noise(h, w, 20, 1.0))
    col *= (1.0 - 0.18 * np.clip(soot, 0, 1))[..., None]
    a = img(col)
    d = ImageDraw.Draw(a)
    # сколы краски до серой штукатурки
    for _ in range(9):
        cx, cy = RNG.integers(0, w), RNG.integers(int(h * 0.45), h - 6)
        r = RNG.integers(2, 6)
        d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=(118, 116, 108))
        d.arc((cx - r - 1, cy - r, cx + r + 1, cy + r), 200, 340, fill=(30, 48, 38))
    # потёки с потолка
    for _ in range(4):
        x = int(RNG.integers(4, w - 4))
        l = int(RNG.integers(30, 120))
        for y in range(l):
            if RNG.random() < 0.85:
                d.point((x + int(RNG.integers(-1, 2) * (y % 9 == 0)), y), fill=(150, 140, 110))
    # царапины-надписи ключом на краске (бессмысленные штрихи)
    for _ in range(6):
        x0, y0 = RNG.integers(0, w - 30), RNG.integers(int(h * 0.55), int(h * 0.8))
        d.line((x0, y0, x0 + RNG.integers(5, 28), y0 + RNG.integers(-4, 5)), fill=(105, 118, 105))
    a = a.filter(ImageFilter.SMOOTH)
    a.save(OUT / "ls_wall.png")


def make_floor():
    s = 256
    n = 8
    tile = s // n                                  # 12,5 см
    yy, xx = np.mgrid[0:s, 0:s]
    ix, iy = xx // tile, yy // tile
    checker = (ix + iy) % 2 == 0
    brown = np.array([0.36, 0.24, 0.17])
    terra = np.array([0.50, 0.30, 0.20])
    col = np.where(checker[..., None], brown, terra).astype(np.float32)
    # у каждой плитки свой оттенок
    var = RNG.random((n, n)).astype(np.float32) * 0.14 - 0.07
    col *= (1.0 + var[iy, ix])[..., None]
    col *= (1.0 + grain(s, s, 0.08) + noise(s, s, 6, 0.10))[..., None]
    # швы: серо-коричневая затирка, забита грязью
    fx, fy = xx % tile, yy % tile
    seam = (fx < 2) | (fy < 2)
    col[seam] = np.array([0.20, 0.17, 0.14]) * (1.0 + grain(s, s, 0.2)[seam][..., None])
    # стёртость: по середине проходов светлее и матовее
    wear = np.clip(noise(s, s, 64, 1.0) + 0.2, 0, 1)
    col = col * (1 - 0.25 * wear[..., None]) + np.array([0.42, 0.37, 0.32]) * 0.25 * wear[..., None]
    # сколотые углы плиток
    a = img(col)
    d = ImageDraw.Draw(a)
    for _ in range(10):
        tx, ty = RNG.integers(0, n), RNG.integers(0, n)
        x, y = tx * tile + 2, ty * tile + 2
        d.polygon([(x, y), (x + RNG.integers(3, 7), y), (x, y + RNG.integers(3, 7))], fill=(70, 62, 55))
    a.save(OUT / "ls_floor.png")


def make_ceiling():
    s = 256
    col = np.ones((s, s, 3), np.float32) * np.array([0.70, 0.69, 0.64])
    col *= (1.0 + noise(s, s, 8, 0.10) + noise(s, s, 40, 0.12) + grain(s, s, 0.05))[..., None]
    # жёлтые разводы от протечки и копоть от спичек (кто-то жёг спички у лампы)
    stain = np.clip(noise(s, s, 50, 1.6), 0, 1)
    col = col * (1 - 0.35 * stain[..., None]) + np.array([0.55, 0.46, 0.28]) * 0.35 * stain[..., None]
    # копоть: размытые серые пятна (жгли спички — «стреляли» ими в потолок)
    soot = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(soot)
    for _ in range(7):
        x, y = RNG.integers(10, s - 10), RNG.integers(10, s - 10)
        r = int(RNG.integers(2, 5))
        d.ellipse((x - r, y - r, x + r, y + r), fill=200)
    m = np.asarray(soot.filter(ImageFilter.GaussianBlur(3)), np.float32)[..., None] / 255.0
    col = col * (1 - 0.6 * m) + np.array([0.18, 0.17, 0.16]) * 0.6 * m
    img(col).filter(ImageFilter.GaussianBlur(0.6)).save(OUT / "ls_ceiling.png")


def make_concrete():
    s = 256
    col = np.ones((s, s, 3), np.float32) * np.array([0.40, 0.39, 0.37])
    col *= (1.0 + noise(s, s, 4, 0.16) + noise(s, s, 30, 0.16) + grain(s, s, 0.12))[..., None]
    # затоптано: тёмные пятна, раковины в бетоне
    spots = np.clip(noise(s, s, 18, 2.0) - 0.4, 0, 1)
    col *= (1.0 - 0.4 * spots)[..., None]
    a = img(col)
    d = ImageDraw.Draw(a)
    for _ in range(40):
        x, y = RNG.integers(0, s), RNG.integers(0, s)
        d.point((x, y), fill=(35, 34, 32))
    a.save(OUT / "ls_concrete.png")


def make_props():
    s = 128
    a = np.zeros((s, s, 3), np.float32)

    def sw(x, y, rgb, amp=0.10, scale=4, w=32, h=32, grad=0.0):
        n = 1.0 + noise(h, w, scale, amp, wrap=False) + grain(h, w, amp * 0.5)
        g = 1.0 + grad * (0.5 - np.linspace(0, 1, h))[:, None]
        a[y:y + h, x:x + w] = np.array(rgb) * (n * g)[..., None]

    sw(0, 0, [0.34, 0.20, 0.11], 0.18, 2, grad=0.3)           # поручень: старое дерево, лак затёрт
    a[0:32, 0:32] *= (1.0 + 0.12 * np.sin(np.linspace(0, 40, 32))[None, :, None] * 0.5)
    sw(32, 0, [0.12, 0.16, 0.13], 0.15, 3)                     # балясины: тёмно-зелёная краска
    sw(64, 0, [1.0, 0.86, 0.60], 0.03, 8, grad=0.4)            # лампочка (светится)
    sw(96, 0, [0.06, 0.05, 0.045], 0.10, 4)                    # карболит
    sw(0, 32, [0.08, 0.07, 0.06], 0.10, 4)                     # провод
    sw(32, 32, [0.30, 0.20, 0.13], 0.30, 3)                    # ржавчина
    # коврик: чёрно-серая резина в рубчик, затоптан
    yy, xx = np.mgrid[0:64, 0:128]
    rib = (np.sin(xx * 0.9) > 0.2).astype(np.float32)
    mat = np.array([0.10, 0.10, 0.10]) * (1.0 + 0.5 * rib)[..., None]
    mat *= (1.0 + noise(64, 128, 6, 0.3, wrap=False) + grain(64, 128, 0.2))[..., None]
    mud = np.clip(noise(64, 128, 16, 2.0, wrap=False) - 0.2, 0, 1)
    mat = mat * (1 - mud[..., None]) + np.array([0.22, 0.17, 0.12]) * mud[..., None]
    border = (yy < 3) | (yy > 60) | (xx < 3) | (xx > 124)
    mat[border] *= 0.6
    a[64:128, 0:128] = mat
    img(a).save(OUT / "ls_props.png")


if __name__ == "__main__":
    make_props()
    make_wall()
    make_floor()
    make_ceiling()
    make_concrete()
    print("saved landing textures to", OUT)
