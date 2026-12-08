"""Текстуры коробки кухни из фото автора (docs/references/kitchen).

Запуск из корня проекта:  python blender/build_kitchen_textures.py
Нужны Pillow и numpy. Пишет в locations/apartment/textures/:
  kt_wall.png        штукатурка, 256 px = 1 м   (фото 3)
  kt_ceiling.png     потолок,    256 px = 2 м   (фото 4)
  kt_floor.png       плитка 40 см, 256 px = 1,6 м (4×4 плитки, поверхность из фото 2)
  kt_door.png        дверь кухни, 256×256: верх — белая краска, низ — рифлёное
                     коричневое стекло (фото 2)
  kt_set.png         атлас гарнитура и техники 512×512 (фасады, плита, холодильник,
                     микроволновка, вытяжка, мойка, столешница, гофра, решётка — фото 2 и 4);
                     прямоугольники атласа — blender/kitchen_atlas.json
  kt_soft.png        атлас дивана, стола, скатерти, доски, стула, табурета, мультиварки
                     512×512 (фото 1 и 3); прямоугольники — blender/kitchen_soft_atlas.json
  kt_props.png       атлас мелочей 512×512 с прозрачностью (ножи, картинка, шторы, цветок,
                     цвета мелочей); прямоугольники — blender/kitchen_props_atlas.json
  kt_seats.png, kt_tablecloth.png, kt_details.png, kt_furniture.png, kt_appliances.png —
                     атласы дивана и стульев, скатерти, мелочей, мебели, холодильника и плиты
                     (у каждого свой blender/kitchen_*_atlas.json)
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
    cols, rows = 8, 4                  # плитка 15 × 15 см: зелёный ряд, два белых, зелёный (фото 4)
    tw, th = w / cols, h / rows
    src = arr(load("04_kitchen_set.jpg").crop((250, 1095, 320, 1150)))  # одна чистая белая плитка
    src = flatten_light(src, 15)
    detail = src / src.reshape(-1, 3).mean(0)
    white = np.array([0.86, 0.87, 0.84], np.float32)
    green = np.array([0.62, 0.72, 0.63], np.float32)   # бледно-зелёный ряд (фото 4)
    g = np.array([0.55, 0.55, 0.52], np.float32)
    img = np.zeros((h, w, 3), np.float32)
    trng = np.random.default_rng(160)  # свой шум плитки; общий RNG сдвигаем как раньше (50 плиток),
    RNG.uniform(-0.03, 0.03, 50)       # чтобы остальные текстуры не поменялись
    for r in range(rows):
        col = green if r in (0, rows - 1) else white
        y0, y1 = int(round(r * th)), int(round((r + 1) * th))
        for c in range(cols):
            x0, x1 = int(round(c * tw)), int(round((c + 1) * tw))
            d = arr(to_img(detail * 0.5).resize((x1 - x0, y1 - y0), Image.LANCZOS)) * 2.0
            tone = 1.0 + trng.uniform(-0.03, 0.03)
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

# ---------------------------------------------------------------- атлас гарнитура
# прямоугольники в пикселях (x0, y0, x1, y1), начало — левый верхний угол
ATLAS = {
    "fridge":    (0, 0, 96, 296),      # дверь холодильника целиком, с магнитами
    "door":      (96, 0, 192, 144),    # фасад шкафа: деревянные кромки + ручка
    "glassdoor": (192, 0, 256, 128),   # дверца со стеклом
    "oven":      (256, 0, 352, 164),   # перед плиты: ручки + духовка
    "micro":     (352, 0, 480, 74),    # перед микроволновки
    "hood":      (352, 74, 480, 96),   # перед вытяжки
    "drawer":    (352, 96, 448, 140),  # ящик
    "grille":    (448, 96, 512, 172),  # решётка вентиляции
    "sink":      (96, 144, 256, 240),  # мойка сверху: чаша + сушилка
    "hob":       (256, 164, 352, 280), # варочная панель сверху
    "counter":   (352, 172, 512, 236), # столешница
    "steel":     (352, 236, 432, 296), # нержавейка
    "duct":      (432, 236, 512, 296), # гофра
    "carcass":   (0, 296, 128, 424),   # кремовый бок шкафа
    "wood":      (128, 296, 192, 424), # светлое дерево кромок
    "black":     (192, 296, 256, 360), # чёрный пластик
    "white":     (192, 360, 256, 424), # белая эмаль
    "kettle":    (256, 296, 320, 360), # стекло чайника
    "basecab":   (320, 296, 448, 424), # тумба 0,6 м: две дверцы (фото 4)
    "hoodcab":   (448, 296, 512, 360), # короткий шкаф над вытяжкой
}

QUADS = {  # углы на фото 4: верх-лево, низ-лево, низ-право, верх-право
    "fridge":    (1320, 865, 1325, 1530, 1490, 1560, 1500, 880),
    "door":      (548, 665, 553, 1035, 738, 1025, 740, 685),
    "glassdoor": (1062, 727, 1060, 995, 1165, 1000, 1170, 737),
    "oven":      (770, 1310, 775, 1645, 965, 1580, 972, 1300),
    "hood":      (740, 880, 742, 930, 985, 925, 985, 882),
    "drawer":    (597, 1370, 599, 1440, 752, 1415, 752, 1350),
    "basecab":   (975, 1290, 980, 1560, 1195, 1500, 1200, 1255),
    "hoodcab":   (745, 695, 745, 880, 930, 880, 930, 700),
}


def quad(src, q, size):
    return src.transform(size, Image.QUAD, data=q, resample=Image.BICUBIC)


def flat(color, size, amp=0.06, scale=8):
    w, h = size
    a = np.ones((h, w, 3), np.float32) * np.asarray(color, np.float32)
    return a * (1.0 + soft_noise(h, w, scale, amp)[..., None])


def make_set():
    import json
    photo4 = load("04_kitchen_set.jpg")
    photo2 = load("02_from_window_to_door.jpg")
    atlas = np.zeros((512, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = ATLAS[name]
        if isinstance(a, Image.Image):
            a = arr(a)
        atlas[y0:y1, x0:x1] = a[: y1 - y0, : x1 - x0]

    def size(name):
        x0, y0, x1, y1 = ATLAS[name]
        return (x1 - x0, y1 - y0)

    for name, q in QUADS.items():
        a = arr(quad(photo4, q, size(name)))
        a = a * 0.92                                   # фото солнечное — чуть приглушить
        if name == "hood":
            # вытяжка чёрная: убрать тёплый свет лампы и цветную наклейку с фото — оставить яркость
            lum = a.mean(2, keepdims=True)
            a = np.clip(lum, 0, 0.5) * np.array([0.95, 0.97, 1.05], np.float32)
            a[:3] *= 0.6
            a[-3:] *= 0.6
            a[:, int(a.shape[1] * 0.76):] *= 0.5        # светлое пятно справа (блик и наклейка)
        put(name, a)
    # решётка: на фото её наполовину закрывает гофра — рисуем деревянные планки
    w, h = size("grille")
    g = flat((0.70, 0.52, 0.32), (w, h), 0.08, 4)
    for y in range(6, h - 6, 6):
        g[y:y + 2, 5:w - 5] *= 0.45
    g[:4], g[-4:], g[:, :4], g[:, -4:] = (g[:4] * 1.1, g[-4:] * 0.8, g[:, :4] * 1.05, g[:, -4:] * 0.85)
    put("grille", g)
    # микроволновка: на фото её закрывает чайник — рисуем: чёрная дверца с окном,
    # справа панель с зелёными часами и кнопками
    w, h = size("micro")
    mc = flat((0.07, 0.07, 0.08), (w, h), 0.10, 6)
    mc[10:h - 10, 8:86] = flat((0.03, 0.03, 0.035), (78, h - 20), 0.25, 3)       # окно дверцы
    mc[6:h - 6, 92:94] = (0.18, 0.18, 0.18)                                      # шов дверцы
    mc[10:18, 99:121] = (0.20, 0.75, 0.30)                                       # часы
    for y in range(26, h - 8, 10):
        mc[y:y + 5, 101:119] = (0.22, 0.22, 0.24)                                # кнопки
    put("micro", mc)
    # нарисованное
    cream, wood = (0.86, 0.83, 0.74), (0.74, 0.50, 0.30)
    put("carcass", flat(cream, size("carcass"), 0.05, 16))
    put("wood", flat(wood, size("wood"), 0.10, 4))
    put("black", flat((0.08, 0.08, 0.09), size("black"), 0.15, 8))
    put("white", flat((0.88, 0.88, 0.85), size("white"), 0.04, 8))
    put("counter", flat((0.30, 0.19, 0.12), size("counter"), 0.12, 6))
    st = flat((0.62, 0.62, 0.60), size("steel"), 0.06, 4)
    st *= (1 + 0.05 * np.sin(np.arange(st.shape[1]) * 2.1))[None, :, None]   # шлифовка
    put("steel", st)
    k = flat((0.55, 0.60, 0.58), size("kettle"), 0.10, 4)
    k[:12] *= 0.6                                       # крышка
    put("kettle", k)
    # гофра: светлые и тёмные полосы витков
    w, h = size("duct")
    rib = 0.70 + 0.25 * np.sin(np.arange(w) * 2 * np.pi / 4.0)
    put("duct", np.ones((h, w, 3), np.float32) * np.array([0.70, 0.66, 0.55]) * rib[None, :, None])
    # мойка сверху: левая чаша, правая сушилка с рёбрами (вид сверху, перед — снизу)
    w, h = size("sink")
    m = flat((0.60, 0.60, 0.58), (w, h), 0.05, 6)
    bx0, bx1, by0, by1 = 8, 78, 12, 84
    yy, xx = np.mgrid[0:by1 - by0, 0:bx1 - bx0].astype(np.float32)
    cx, cy = (bx1 - bx0) / 2, (by1 - by0) / 2
    d = np.maximum(np.abs(xx - cx) / cx, np.abs(yy - cy) / cy)
    m[by0:by1, bx0:bx1] *= (0.45 + 0.35 * d)[..., None]                       # тень чаши
    m[by0 + 30:by0 + 42, bx0 + 29:bx0 + 41] = (0.15, 0.15, 0.15)              # слив
    for x in range(92, w - 8, 7):
        m[16:82, x:x + 2] *= 0.72                                              # рёбра сушилки
    put("sink", m)
    # варочная панель: 4 конфорки с чёрными решётками
    w, h = size("hob")
    hb = flat((0.55, 0.55, 0.54), (w, h), 0.05, 6)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for cx, cy in ((26, 30), (70, 30), (26, 80), (70, 80)):
        r = np.hypot(xx - cx, yy - cy)
        hb[r < 18] *= 0.55
        hb[r < 9] = (0.10, 0.10, 0.10)
    hb[::14, :] = (0.08, 0.08, 0.08)                                           # прутья решёток
    hb[:, ::16] = (0.08, 0.08, 0.08)
    hb[104:] = (0.35, 0.35, 0.36)                                              # край у стены
    put("hob", hb)
    to_img(atlas).save(OUT / "kt_set.png")
    json.dump({k: list(v) for k, v in ATLAS.items()},
              open(ROOT / "blender" / "kitchen_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- атлас «мягкой» мебели
SOFT = {
    "cloth_top":  (0, 0, 256, 256),    # скатерть сверху, рисунок с фото 3
    "cloth_side": (256, 0, 512, 64),   # свисающий край: рисунок + фестоны + синяя клеёнка
    "board":      (256, 64, 384, 256), # разделочная доска (фото 3)
    "fabric":     (384, 64, 512, 192), # обивка дивана (фото 1)
    "navy":       (384, 192, 512, 256),# синяя основа дивана (фото 1)
    "wood":       (0, 256, 128, 320),  # светлое дерево ножек
    "chairblue":  (128, 256, 256, 320),# синий чехол стула
    "cooker":     (256, 256, 384, 320),# бок мультиварки с панелью
    "cookerw":    (258, 266, 290, 318),# белый пластик (часть "cooker" без панели)
    "black":      (384, 256, 448, 320),
    "towel":      (448, 256, 512, 320),# жёлтое полотенце
    "pillow":     (0, 320, 128, 448),  # подушка дивана
}


def make_soft():
    import json
    p1 = load("01_from_door.webp")
    p3 = load("03_sofa_table.jpg")
    atlas = np.zeros((512, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = SOFT[name]
        atlas[y0:y1, x0:x1] = a[: y1 - y0, : x1 - x0]

    def size(name):
        x0, y0, x1, y1 = SOFT[name]
        return (x1 - x0, y1 - y0)

    # скатерть: чистый кусок рисунка (между ножом и доской), зеркально размножен
    patch = arr(quad(p3, (945, 1370, 945, 1500, 1045, 1500, 1045, 1370), (100, 130)))
    tile = np.concatenate([patch, patch[:, ::-1]], 1)
    tile = np.concatenate([tile, tile[::-1]], 0)            # 200×260
    big = np.tile(tile, (2, 2, 1))
    top = arr(to_img(big).resize((256, 256), Image.LANCZOS)) * 0.9
    put("cloth_top", top)
    # свисающий край спереди (фото 3), растянут в полосу
    side = arr(quad(p3, (680, 1600, 680, 1690, 1430, 1715, 1430, 1625), size("cloth_side"))) * 0.9
    put("cloth_side", side)
    put("board", arr(quad(p3, (1050, 1305, 1115, 1595, 1390, 1598, 1272, 1308), size("board"))) * 0.9)
    # обивка — кусок спинки, бесшовно
    fab = arr(quad(p1, (1290, 680, 1290, 800, 1410, 800, 1410, 680), (128, 128)))
    fab = flatten_light(fab, 30)
    fab = seamless(fab)
    fab = fab / fab.reshape(-1, 3).mean(0)                 # рисунок ткани с фото, цвет — бежевый (просьба автора)
    put("fabric", np.array([0.74, 0.64, 0.50], np.float32) * (1 + (fab - 1) * 0.7))
    nav = arr(quad(p1, (1300, 940, 1300, 1060, 1440, 1060, 1440, 940), size("navy")))
    nav = nav / nav.reshape(-1, 3).mean(0)                 # рисунок ткани с фото, цвет — синий
    put("navy", np.array([0.13, 0.18, 0.34], np.float32) * (1 + (nav - 1) * 0.6))
    put("pillow", flat((0.55, 0.44, 0.34), size("pillow"), 0.12, 8))
    put("wood", flat((0.70, 0.50, 0.30), size("wood"), 0.10, 4))
    put("chairblue", flat((0.10, 0.16, 0.36), size("chairblue"), 0.12, 6))
    put("black", flat((0.07, 0.07, 0.08), size("black"), 0.12, 6))
    put("towel", flat((0.80, 0.66, 0.30), size("towel"), 0.15, 6))
    w, h = size("cooker")
    ck = flat((0.86, 0.85, 0.82), (w, h), 0.05, 6)
    ck[20:44, 40:88] = (0.12, 0.12, 0.13)                  # панель
    ck[26:34, 48:66] = (0.85, 0.30, 0.20)                  # красные цифры
    ck[:6] = (0.12, 0.12, 0.12)                            # чёрный обод крышки
    put("cooker", ck)
    to_img(atlas).save(OUT / "kt_soft.png")
    json.dump({k: list(v) for k, v in SOFT.items()},
              open(ROOT / "blender" / "kitchen_soft_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- атлас мелочей (RGBA)
PROPS = {
    "picture":  (0, 0, 64, 80),       # картинка с зимним домиком (фото 2)
    "knives":   (64, 0, 256, 140),    # планка с ножами и рейлинг с лопатками — карточка (фото 2)
    "curtain":  (256, 0, 384, 256),   # нитяная штора — карточка
    "macrame":  (384, 0, 512, 160),   # макраме-штора — карточка
    "plant":    (384, 160, 448, 256), # цветок — карточка
    "socket":   (448, 160, 480, 192), # розетка
    "meter":    (480, 160, 512, 192), # газовый счётчик
    "towelpink": (0, 80, 64, 208),    # розовое полотенце (фото 2)
    "white":    (64, 140, 96, 172),
    "steel":    (96, 140, 128, 172),
    "black":    (128, 140, 160, 172),
    "orange":   (160, 140, 192, 172),
    "red":      (192, 140, 224, 172),
    "blue":     (224, 140, 256, 172),
    "cream":    (64, 172, 96, 204),
    "amber":    (96, 172, 128, 204),  # стеклянные банки
    "yellow":   (128, 172, 160, 204),
    "navy":     (160, 172, 192, 204),
    "bag":      (192, 172, 224, 204), # белый пакет
    "lamp":     (224, 172, 256, 204), # плафон
    "green":    (448, 192, 480, 224),
    "terracotta": (480, 192, 512, 224),
    "darkred":  (448, 224, 480, 256),
    "mug":      (480, 224, 512, 256),
}


def make_props():
    import json
    p2 = load("02_from_window_to_door.jpg")
    atlas = np.zeros((512, 512, 4), np.float32)

    def put(name, a, alpha=None):
        x0, y0, x1, y1 = PROPS[name]
        a = a[: y1 - y0, : x1 - x0]
        atlas[y0:y1, x0:x1, :3] = a
        atlas[y0:y1, x0:x1, 3] = 1.0 if alpha is None else alpha[: y1 - y0, : x1 - x0]

    def size(name):
        x0, y0, x1, y1 = PROPS[name]
        return (x1 - x0, y1 - y0)

    put("picture", arr(quad(p2, (768, 662, 768, 742, 830, 742, 830, 662), size("picture"))) * 0.9)
    # ножи: всё, что не светлая стена, — непрозрачно
    kn = arr(quad(p2, (920, 735, 920, 940, 1200, 940, 1200, 735), size("knives")))
    sat = kn.max(2) - kn.min(2)
    lum = kn.mean(2)
    wall = np.percentile(lum, 85, axis=0)[None, :]                    # яркость стены в каждом столбце
    alpha = ((lum < wall * 0.80) | (sat > 0.25)).astype(np.float32)
    am = to_img(np.repeat(alpha[..., None], 3, 2)).filter(ImageFilter.MedianFilter(3))
    am = am.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))   # убрать крошки стены
    alpha = arr(am)[..., 0]
    put("knives", kn * 0.9, (alpha > 0.5).astype(np.float32))
    # нитяная штора: вертикальные бежевые нити с просветами
    w, h = size("curtain")
    cur = np.zeros((h, w, 3), np.float32)
    al = np.zeros((h, w), np.float32)
    rng = np.random.default_rng(5)
    for x in range(1, w, 3):
        c = np.array([0.72, 0.62, 0.48]) * rng.uniform(0.75, 1.1)
        sway = (np.sin(np.arange(h) / rng.uniform(20, 50) + rng.uniform(0, 6)) * rng.uniform(0, 1.2)).astype(int)
        end = h - int(rng.uniform(0, 14))
        for y in range(end):
            xx = min(w - 1, max(0, x + sway[y]))
            cur[y, xx] = c
            al[y, xx] = 1
    cur[:6], al[:6] = 0.6, 1                                # верхняя кромка
    put("curtain", cur, al)
    # макраме: узлы-ромбы сверху, ниже свободные нити с кисточками
    w, h = size("macrame")
    mc = np.zeros((h, w, 3), np.float32)
    al = np.zeros((h, w), np.float32)
    col = np.array([0.80, 0.74, 0.62])
    for x in range(2, w, 4):
        end = h - int(rng.uniform(0, 40))
        mc[:end, x] = col * rng.uniform(0.8, 1.05)
        al[:end, x] = 1
        mc[end - 6:end, x - 1:x + 2] = col
        al[end - 6:end, x - 1:x + 2] = 1
    for k in range(0, 60, 12):                              # узлы
        for x in range(0, w, 16):
            cx = x + (8 if (k // 12) % 2 else 0)
            mc[10 + k:16 + k, max(0, cx - 4):cx + 4] = col * 0.9
            al[10 + k:16 + k, max(0, cx - 4):cx + 4] = 1
    mc[:6], al[:6] = col, 1
    put("macrame", mc, al)
    # цветок: несколько длинных листьев
    w, h = size("plant")
    pl = np.zeros((h, w, 3), np.float32)
    al = np.zeros((h, w), np.float32)
    for i in range(9):
        ang = rng.uniform(-0.9, 0.9)
        ln = rng.uniform(0.5, 0.95) * h
        for t in np.linspace(0, 1, 120):
            x = int(w / 2 + np.sin(ang) * t * ln * 0.6)
            y = int(h - 1 - t * ln)
            r = int(3 * np.sin(np.pi * t)) + 1
            if 0 <= y < h:
                x0, x1 = max(0, x - r), min(w, x + r)
                pl[y, x0:x1] = np.array([0.20, 0.42, 0.18]) * rng.uniform(0.8, 1.1)
                al[y, x0:x1] = 1
    put("plant", pl, al)
    # розетка и счётчик
    w, h = size("socket")
    so = flat((0.90, 0.89, 0.85), (w, h), 0.03, 4)
    so[13:19, 9:13] = 0.1
    so[13:19, 19:23] = 0.1
    put("socket", so)
    w, h = size("meter")
    me = flat((0.80, 0.80, 0.76), (w, h), 0.04, 4)
    me[8:16, 6:26] = (0.12, 0.12, 0.12)
    me[10:14, 8:24] = (0.75, 0.75, 0.70)                   # цифры
    put("meter", me)
    tw = arr(quad(p2, (110, 640, 120, 960, 300, 960, 290, 640), size("towelpink")))
    put("towelpink", tw * 0.9)
    for name, c in (("white", (0.90, 0.90, 0.88)), ("steel", (0.62, 0.62, 0.60)), ("black", (0.08, 0.08, 0.08)),
                    ("orange", (0.90, 0.40, 0.10)), ("red", (0.60, 0.08, 0.08)), ("blue", (0.35, 0.55, 0.80)),
                    ("cream", (0.88, 0.85, 0.75)), ("amber", (0.55, 0.40, 0.22)), ("yellow", (0.85, 0.75, 0.30)),
                    ("navy", (0.12, 0.16, 0.32)), ("bag", (0.92, 0.92, 0.90)), ("lamp", (0.95, 0.93, 0.85)),
                    ("green", (0.25, 0.45, 0.20)), ("terracotta", (0.62, 0.35, 0.22)),
                    ("darkred", (0.45, 0.10, 0.10)), ("mug", (0.92, 0.92, 0.95))):
        put(name, flat(c, size(name), 0.06, 4))
    img = Image.fromarray((np.clip(atlas, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    img.save(OUT / "kt_props.png")
    json.dump({k: list(v) for k, v in PROPS.items()},
              open(ROOT / "blender" / "kitchen_props_atlas.json", "w", encoding="utf-8"), indent=1)



SEATS = {  # атлас kt_seats.png: диван и стул в чехле по референсам автора (фото 06 и 07)
    "sofa_top":   (0, 0, 256, 128),     # верх подушек и подлокотников — светлее, с кантом
    "sofa_front": (256, 0, 512, 128),   # вертикальные грани: сверху светлее, к полу темнее
    "sofa_back":  (0, 128, 256, 256),   # перед спинки — складки ткани с фото
    "sofa_dark":  (256, 128, 384, 256), # низ, зад, щели между подушками
    "feet":       (384, 128, 448, 192), # тёмные ножки
    "chair_top":  (0, 256, 256, 384),   # сиденье и верх спинки
    "chair_side": (256, 256, 512, 384), # юбка чехла и спинка — к полу темнее
    "chair_dark": (0, 384, 128, 512),   # изнанка юбки, видна в арках
}


def make_seats():
    import json
    sofa = load("07_sofa_ref.webp")
    chair = load("06_chair_ref.webp")
    atlas = np.zeros((512, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = SEATS[name]
        atlas[y0:y1, x0:x1] = arr(to_img(a).resize((x1 - x0, y1 - y0), Image.LANCZOS))

    def ramp(a, lo, hi):
        """Нарисованный свет: верх грани светлее, низ темнее."""
        h = a.shape[0]
        return a * np.linspace(hi, lo, h, dtype=np.float32)[:, None, None]

    def piping(a, k=0.72, w=3):
        """Кант по краю подушки — тёмная полоска шва."""
        a = a.copy()
        a[:w] *= k; a[-w:] *= k; a[:, :w] *= k; a[:, -w:] *= k
        return a

    def fabric(src, box, radius=25):
        a = arr(src.crop(box))
        return flatten_light(a, radius)            # грань берёт прямоугольник целиком — тайлить не нужно

    top = fabric(sofa, (330, 395, 510, 485))             # сиденье левой подушки
    put("sofa_top", piping(top * 1.08))
    front = fabric(sofa, (300, 630, 520, 740))          # перед основы
    put("sofa_front", ramp(front, 0.62, 1.02))
    back = arr(sofa.crop((500, 80, 980, 320)))         # спинка: оставляем свет и складки фото
    put("sofa_back", ramp(back, 0.80, 1.05))
    put("sofa_dark", front * 0.42)
    put("feet", flat((0.12, 0.09, 0.07), (64, 64), 0.05, 4))
    ch = fabric(chair, (440, 640, 840, 700), 20)
    put("chair_top", piping(ch * 1.10, 0.75, 2))
    side = fabric(chair, (660, 760, 940, 900), 20)
    put("chair_side", ramp(side, 0.70, 1.05))
    put("chair_dark", side * 0.35)
    to_img(atlas).save(OUT / "kt_seats.png")
    json.dump({k: list(v) for k, v in SEATS.items()},
              open(ROOT / "blender/kitchen_seats_atlas.json", "w", encoding="utf-8"), indent=1)




# ---------------------------------------------------------------- скатерть в два слоя (референс 08)
CLOTH = {
    "top":     (0, 0, 256, 256),     # верх скатерти — рисунок с фото 3 (настоящая скатерть)
    "side":    (256, 0, 512, 64),    # свисающий край узорной скатерти (референс 08)
    "frill":   (256, 64, 512, 96),   # рюша по низу края
    "blue":    (256, 96, 512, 192),  # синяя нижняя скатерть, к низу темнее, по краю — подрубка
    "side_in": (256, 192, 384, 256), # изнанка узорного края — тёмная
    "blue_in": (384, 192, 512, 256), # изнанка синей — тёмная
}


def make_tablecloth():
    import json
    global RNG
    RNG = np.random.default_rng(47)        # свой шум, не зависит от того, что запускалось раньше
    p3 = load("03_sofa_table.jpg")
    ref = load("08_tablecloth_ref.webp")
    atlas = np.zeros((256, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = CLOTH[name]
        atlas[y0:y1, x0:x1] = arr(to_img(a).resize((x1 - x0, y1 - y0), Image.LANCZOS))

    def ramp(a, lo, hi):
        return a * np.linspace(hi, lo, a.shape[0], dtype=np.float32)[:, None, None]

    patch = arr(quad(p3, (945, 1370, 945, 1500, 1045, 1500, 1045, 1370), (100, 130)))
    tile = np.concatenate([patch, patch[:, ::-1]], 1)
    tile = np.concatenate([tile, tile[::-1]], 0)
    put("top", np.tile(tile, (2, 2, 1)) * 0.9)
    side = flatten_light(arr(ref.crop((585, 300, 925, 455))), 40)
    side = np.concatenate([side, side[:, ::-1]], 1)   # зеркально — на углах края сходятся без шва
    put("side", ramp(side, 0.80, 0.97))
    frill = flatten_light(arr(quad(ref, (505, 488, 505, 522, 790, 541, 790, 508), (285, 34))), 30)
    put("frill", ramp(np.concatenate([frill, frill[:, ::-1]], 1), 0.62, 0.92))
    blue = flatten_light(arr(quad(ref, (560, 552, 560, 586, 760, 593, 760, 566), (200, 34))), 12)
    mean = blue.reshape(-1, 3).mean(0)
    blue = mean + (blue - mean) * 0.45                 # ткань ровнее, без пятен
    blue = np.concatenate([blue, blue[:, ::-1]], 1)
    blue = arr(to_img(np.concatenate([blue, blue[::-1]], 0)).resize((256, 96), Image.LANCZOS))
    x = np.linspace(0, 1, 256, dtype=np.float32)
    folds = 1 + 0.10 * np.sin(x * np.pi * 14) + 0.05 * np.sin(x * np.pi * 34 + 1.3)
    depth = np.linspace(0.3, 1.0, 96, dtype=np.float32)[:, None]   # складки сильнее к низу
    blue = blue * (1 + (folds[None, :] - 1) * depth)[..., None]
    blue = ramp(blue, 0.62, 0.95)
    blue[-4:] *= 0.7                                   # подрубка по краю
    put("blue", blue)
    put("side_in", side * 0.42)
    put("blue_in", blue * 0.40)
    to_img(atlas).save(OUT / "kt_tablecloth.png")
    json.dump({k: list(v) for k, v in CLOTH.items()},
              open(ROOT / "blender/kitchen_tablecloth_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- мелочи получше (фото 02 и 03)
DETAILS = {
    "board_top":    (0, 0, 128, 192),     # доска сверху (фото 3)
    "board_edge":   (128, 0, 192, 32),    # торец доски
    "panel":        (192, 0, 256, 64),    # панель мультиварки: чёрная с серебристой рамкой и кнопкой
    "cooker_black": (256, 0, 384, 128),   # чаша и изнанка крышки (фото 2)
    "cream":        (384, 0, 448, 64),    # кремовый пластик решётки (фото 2)
    "clamp":        (448, 0, 512, 64),    # хомут гофры
    "cooker_white": (128, 64, 256, 192),  # корпус мультиварки: к низу темнее
    "metal_black":  (384, 64, 448, 128),  # стойка мисок
    "dark":         (448, 64, 512, 128),  # глубина, изнанки
    "grille":       (256, 128, 384, 256), # жалюзи решётки (фото 2)
    "steel_in":     (0, 192, 128, 320),   # миска внутри (фото 2)
    "steel_out":    (128, 192, 256, 256), # миска снаружи
    "duct":         (256, 256, 512, 320), # гофра: u — по кругу, v — кусок 4 см вдоль
}


def make_details():
    import json
    global RNG
    RNG = np.random.default_rng(47)        # свой шум, не зависит от того, что запускалось раньше
    rng = np.random.default_rng(202)
    p2 = load("02_from_window_to_door.jpg")
    p3 = load("03_sofa_table.jpg")
    atlas = np.zeros((512, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = DETAILS[name]
        atlas[y0:y1, x0:x1] = arr(to_img(a).resize((x1 - x0, y1 - y0), Image.LANCZOS))

    def ramp(a, lo, hi):
        return a * np.linspace(hi, lo, a.shape[0], dtype=np.float32)[:, None, None]

    def crop(src, box, radius=None):
        a = arr(src.crop(box))
        return flatten_light(a, radius) if radius else a

    board = arr(quad(p3, (1050, 1305, 1115, 1595, 1390, 1598, 1272, 1308), (128, 192))) * 0.92
    put("board_top", board)
    put("board_edge", np.rot90(board, 1)[:40] * 0.72)
    white = crop(p2, (198, 1358, 282, 1400), 15)
    white = tint(white, (0.86, 0.86, 0.84), 0.55)
    put("cooker_white", ramp(white, 0.62, 1.0))
    put("cooker_black", crop(p2, (150, 1202, 228, 1274)) * 0.9)
    panel = crop(p2, (291, 1310, 354, 1382))
    put("panel", panel)
    cream = crop(p2, (523, 260, 537, 340), 10)
    put("cream", cream * 1.05)
    put("grille", crop(p2, (540, 265, 620, 345), 20) * 1.02)
    put("clamp", flat((0.48, 0.47, 0.45), (64, 64), 0.08, 6))
    put("metal_black", flat((0.10, 0.09, 0.085), (64, 64), 0.05, 4))
    put("dark", flat((0.05, 0.045, 0.04), (64, 64), 0.03, 4))
    put("steel_in", crop(p2, (765, 1362, 815, 1396), 10))
    put("steel_out", ramp(crop(p2, (757, 1383, 820, 1407), 10), 0.55, 1.0))
    # гофра: серебристые кольца (цвета с фото 2) — 4 гребня на кусок, свет по гребню нарисован
    base = arr(p2.crop((730, 280, 880, 380))).reshape(-1, 3).mean(0)
    v = np.linspace(0, 1, 64, dtype=np.float32)
    ridge = 0.75 + 0.45 * np.clip(np.sin(v * np.pi * 8), -0.6, 1.0)
    base = base * 0.5 + base.mean() * 0.5                # серебро, тёплый свет с фото приглушён
    duct = np.ones((64, 256, 3), np.float32) * base * 1.15 * ridge[:, None, None]
    duct *= 1 + rng.normal(0, 0.04, (64, 256, 1)).astype(np.float32)
    put("duct", duct)
    to_img(atlas).save(OUT / "kt_details.png")
    json.dump({k: list(v) for k, v in DETAILS.items()},
              open(ROOT / "blender/kitchen_details_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- мебель кухни подробнее (фото 01 и 04)
FURN = {
    "door":     (0, 0, 128, 256),     # кремовая дверца (фото 4)
    "beech":    (128, 0, 192, 256),   # светлое дерево: боковины, торцы дверей, стол, табурет (фото 4)
    "glass":    (192, 0, 256, 128),   # рифлёное коричневое стекло шкафа (фото 4)
    "black":    (192, 128, 256, 192), # ножки тумб
    "white":    (192, 192, 256, 256), # водонагреватель над мойкой
    "counter":  (256, 0, 384, 64),    # столешница сверху — тёмная коричневая
    "c_edge":   (384, 0, 448, 64),    # кромка столешницы
    "handle":   (448, 0, 512, 64),    # стальные ручки-скобы
    "steel":    (256, 64, 384, 192),  # мойка: гладкая сталь (фото 4)
    "drainer":  (256, 192, 384, 320), # сушилка мойки с рёбрами (фото 4)
    "bowl":     (384, 64, 448, 128),  # чаша мойки — темнее
    "drain":    (448, 64, 512, 128),  # дно чаши со сливом
    "dark":     (384, 128, 448, 192), # щели, изнанка
}


def make_furniture():
    import json
    global RNG
    RNG = np.random.default_rng(47)        # свой шум, не зависит от того, что запускалось раньше
    rng = np.random.default_rng(404)
    p4 = load("04_kitchen_set.jpg")
    atlas = np.zeros((512, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = FURN[name]
        atlas[y0:y1, x0:x1] = arr(to_img(a).resize((x1 - x0, y1 - y0), Image.LANCZOS))

    def crop(box, radius=None):
        a = arr(p4.crop(box))
        return flatten_light(a, radius) if radius else a

    door = crop((360, 680, 500, 880), 40) * 0.95
    door[:3] *= 1.06; door[-3:] *= 0.82                     # верхний край светлее, нижний в тени
    put("door", door)
    wood = arr(p4.crop((294, 760, 301, 940))).reshape(-1, 3).mean(0)   # цвет торца с фото 4
    gx = rng.random((4, 24)).astype(np.float32)
    grain = arr(to_img(np.repeat(gx[..., None], 3, 2)).resize((64, 256), Image.BICUBIC))[..., :1]
    beech = np.ones((256, 64, 3), np.float32) * wood * (0.88 + 0.22 * grain)    # волокна вдоль
    beech *= 1 + rng.normal(0, 0.03, (256, 64, 1)).astype(np.float32)
    put("beech", beech)
    put("glass", crop((960, 747, 1025, 880)) * 0.95)
    put("black", flat((0.07, 0.07, 0.075), (64, 64), 0.10, 6))
    put("white", flat((0.86, 0.86, 0.83), (64, 64), 0.04, 8))
    c = flat((0.29, 0.18, 0.115), (128, 64), 0.10, 5)
    c *= 1 + rng.normal(0, 0.035, (64, 128, 1)).astype(np.float32)     # мелкая крапинка пластика
    put("counter", c)
    put("c_edge", c[:, :64] * np.linspace(1.05, 0.62, 64, dtype=np.float32)[:, None, None])
    h = flat((0.70, 0.70, 0.69), (64, 64), 0.03, 8)
    h *= (0.75 + 0.45 * np.sin(np.linspace(0, np.pi, 64, dtype=np.float32)))[:, None, None]   # блик по скобе
    put("handle", h)
    steel = crop((360, 1305, 430, 1380), 20)
    steel = steel * 0.5 + steel.reshape(-1, 3).mean(0) * 0.5
    put("steel", steel * 1.35)
    put("drainer", crop((360, 1305, 555, 1380), 25) * 1.25)
    put("bowl", steel * 0.85)
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    dr = np.ones((64, 64, 3), np.float32) * steel.reshape(-1, 3).mean(0) * 0.8
    r = np.hypot(xx - 32, yy - 32)
    dr[r < 9] *= 0.45
    dr[r < 6] = (0.06, 0.06, 0.06)
    put("drain", dr)
    put("dark", flat((0.10, 0.085, 0.07), (64, 64), 0.05, 4))
    to_img(atlas).save(OUT / "kt_furniture.png")
    json.dump({k: list(v) for k, v in FURN.items()},
              open(ROOT / "blender/kitchen_furniture_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- холодильник и плита подробнее (фото 04)
APPL = {
    "fr_top":    (0, 0, 128, 256),     # верхняя дверь холодильника с магнитами
    "fr_bottom": (128, 0, 256, 192),   # нижняя дверь
    "fr_side":   (256, 0, 320, 256),   # белые бока: к низу темнее
    "st_door":   (320, 0, 448, 160),   # дверца духовки: чёрная со стеклом
    "st_panel":  (320, 160, 448, 192), # панель с ручками (ручки — ещё и геометрией)
    "st_drawer": (320, 192, 448, 224), # ящик под духовкой
    "steel":     (448, 0, 512, 128),   # шлифованная сталь
    "hob":       (0, 256, 128, 384),   # стол плиты сверху: сталь, темнее вокруг конфорок
    "black":     (128, 256, 192, 320), # решётки, ручки, ножки
    "burner":    (192, 256, 256, 320), # рассекатель конфорки
    "dark":      (256, 256, 320, 320), # щели
    "fr_white":  (128, 192, 256, 256), # белый пластик (уплотнитель, верх)
}


def make_appliances():
    import json
    global RNG
    RNG = np.random.default_rng(47)        # свой шум, не зависит от того, что запускалось раньше
    rng = np.random.default_rng(505)
    p4 = load("04_kitchen_set.jpg")
    atlas = np.zeros((512, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = APPL[name]
        atlas[y0:y1, x0:x1] = arr(to_img(a).resize((x1 - x0, y1 - y0), Image.LANCZOS))

    def q(corners, size, radius=None):
        a = arr(quad(p4, corners, size))
        return flatten_light(a, radius) if radius else a

    def ramp(a, lo, hi):
        return a * np.linspace(hi, lo, a.shape[0], dtype=np.float32)[:, None, None]

    put("fr_top", q((1330, 890, 1335, 1235, 1490, 1245, 1495, 895), (128, 256), 60) * 0.95)
    warm = (0.90, 0.89, 0.85)                       # на фото белый ушёл в голубой — вернуть тёплый белый
    put("fr_bottom", ramp(tint(q((1333, 1262, 1336, 1500, 1472, 1512, 1480, 1268), (128, 192), 60), warm, 0.55), 0.80, 0.97))
    white = tint(arr(p4.crop((1380, 1300, 1440, 1460))).reshape(-1, 3).mean(0), warm, 0.6)
    side = np.ones((256, 64, 3), np.float32) * white * 0.9
    side *= 1 + rng.normal(0, 0.015, (256, 64, 1)).astype(np.float32)
    put("fr_side", ramp(side, 0.70, 1.0))
    put("fr_white", np.ones((64, 128, 3), np.float32) * white * 0.85)
    put("st_door", q((775, 1365, 778, 1552, 968, 1538, 970, 1350), (128, 160)) * 0.95)
    put("st_panel", q((775, 1305, 777, 1362, 970, 1350, 972, 1290), (128, 32)) * 0.95)
    put("st_drawer", q((782, 1572, 784, 1640, 965, 1610, 965, 1545), (128, 32), 20))
    st = flat((0.58, 0.58, 0.57), (64, 128), 0.05, 4)
    st *= (1 + 0.04 * np.sin(np.arange(64) * 2.3))[None, :, None]           # шлифовка
    put("steel", st)
    hob = flat((0.50, 0.50, 0.49), (128, 128), 0.05, 6)
    yy, xx = np.mgrid[0:128, 0:128].astype(np.float32)
    for cx, cy in ((33, 37), (95, 37), (33, 93), (95, 93)):                  # копоть вокруг конфорок
        r = np.hypot(xx - cx, yy - cy)
        hob *= (1 - 0.45 * np.clip(1 - (r - 12) / 16, 0, 1))[..., None]
    put("hob", hob)
    put("black", flat((0.06, 0.06, 0.065), (64, 64), 0.12, 6))
    bur = flat((0.16, 0.15, 0.14), (64, 64), 0.08, 4)
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    bur[np.abs(np.hypot(xx - 32, yy - 32) - 22) < 2] *= 0.5                  # отверстия по кругу
    put("burner", bur)
    put("dark", flat((0.04, 0.04, 0.045), (64, 64), 0.05, 4))
    to_img(atlas).save(OUT / "kt_appliances.png")
    json.dump({k: list(v) for k, v in APPL.items()},
              open(ROOT / "blender/kitchen_appliances_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- мелочи кухни подробнее (фото 02 и 04)
SMALL = {
    "micro_front": (0, 0, 192, 128),     # микроволновка спереди: чёрная дверца с окном, панель справа (фото 4)
    "bread":       (192, 0, 384, 96),    # стальная хлебница-купол спереди (фото 4)
    "kettle_glass": (384, 0, 448, 128),  # стеклянный чайник с водой (фото 4)
    "kettle_steel": (448, 0, 512, 64),   # стальные крышка и низ чайника
    "strip":       (448, 64, 512, 96),   # удлинитель сверху: гнёзда
    "leaf":        (448, 96, 512, 128),  # листья цветка
    "crock":       (0, 128, 128, 192),   # кремовая банка под лопатки с наклейкой (вокруг)
    "cup_blue":    (128, 128, 256, 192), # чашка с синим рисунком (вокруг)
    "mug_dots":    (256, 128, 384, 192), # белая кружка с чёрными листиками (вокруг)
    "basket":      (384, 128, 512, 192), # голубая корзинка с прорезями
    "brass_out":   (0, 192, 128, 256),   # латунный ковш снаружи
    "pan_out":     (128, 192, 256, 256), # стальная кастрюля снаружи
    "jar_white":   (256, 192, 320, 256), # банка с сахаром
    "jar_brown":   (320, 192, 384, 256), # банка с чаем/крупой
    "teapot":      (384, 192, 448, 256), # тёмный стеклянный заварник
    "soap":        (448, 192, 512, 256), # бутылка моющего
    "brass_in":    (0, 256, 64, 320),    # ковш внутри
    "pan_in":      (64, 256, 128, 320),  # кастрюля внутри
    "jar_lid":     (128, 256, 192, 288), # крышки банок
    "lid_white":   (128, 288, 192, 320), # белые крышки
    "picture":     (192, 256, 256, 320), # картинка с домиком (фото 2)
    "plafond":     (320, 256, 448, 384), # стеклянный плафон люстры
    "terracotta":  (448, 256, 512, 320), # горшок
    "black":       (0, 320, 64, 384),
    "steel":       (64, 320, 128, 384),
    "white":       (128, 320, 192, 384),
    "dark":        (192, 320, 256, 384),
    "wood":        (256, 320, 320, 384), # доска под хлебницей, деревянная ложка
    "cream":       (448, 320, 512, 384),
    "orange":      (0, 384, 64, 448),    # пластиковые лопатки
    "red":         (64, 384, 128, 448),  # ручки ножей
    "blade":       (128, 384, 192, 448), # лезвия
    "sponge":      (192, 384, 256, 448),
    "soil":        (256, 384, 320, 448),
    "frame":       (320, 384, 384, 448), # рамка картинки
    "micro_side":  (384, 384, 512, 448), # бока микроволновки
    "sink_steel":  (0, 448, 128, 512),   # мойка сверху: шлифованная сталь с разводами
    "sink_drainer": (128, 448, 256, 512), # сушилка мойки: выдавленные рёбра
    "sink_bowl":   (256, 448, 320, 512), # стенки чаши
    "sink_drain":  (320, 448, 384, 512), # дно чаши со сливом
    "mat":         (384, 448, 448, 512), # плетёный коврик в чаше
    "plate":       (448, 448, 512, 512), # белая посуда с мелким рисунком
}


def make_smalls():
    import json
    global RNG
    RNG = np.random.default_rng(47)        # свой шум, не зависит от того, что запускалось раньше
    p4 = load("04_kitchen_set.jpg")
    p2 = load("02_from_window_to_door.jpg")
    atlas = np.zeros((512, 512, 3), np.float32)

    def put(name, a):
        x0, y0, x1, y1 = SMALL[name]
        atlas[y0:y1, x0:x1] = arr(to_img(np.clip(a, 0, 1)).resize((x1 - x0, y1 - y0), Image.LANCZOS))

    def c(box, k=0.92, src=None):
        return arr((src or p4).crop(box)) * k

    def wrap(a):
        """Фото — только передняя половина: зеркалим на заднюю (перед ложится на u = 0.75)."""
        return np.concatenate([a[:, ::-1], a], 1)

    def ramp(a, lo, hi):
        return a * np.linspace(hi, lo, a.shape[0], dtype=np.float32)[:, None, None]

    # микроволновка: окно и панель с фото, но фото тёмное — подтянуть, нарисовать табло
    mf = c((1022, 1100, 1165, 1210), 1.25)
    mf = tint(mf, (0.06, 0.06, 0.07), 0.35)
    h, w = mf.shape[:2]
    y0, y1, x0, x1 = int(h * 0.10), int(h * 0.90), int(w * 0.05), int(w * 0.72)
    mf[y0:y1, x0:x1] *= 0.55                                  # окно дверцы темнее
    mf[y0:y0 + 2, x0:x1] = mf[y1 - 2:y1, x0:x1] = (0.16, 0.16, 0.17)
    mf[y0:y1, x0:x0 + 2] = mf[y0:y1, x1 - 2:x1] = (0.16, 0.16, 0.17)
    mf[int(h * 0.12):int(h * 0.20), int(w * 0.86):int(w * 0.97)] = (0.15, 0.70, 0.28)   # зелёные часы
    for k in range(4):                                        # кнопки
        yb = int(h * (0.32 + 0.13 * k))
        mf[yb:yb + 3, int(w * 0.84):int(w * 0.98)] = (0.20, 0.20, 0.22)
    put("micro_front", mf)
    put("micro_side", flat((0.07, 0.07, 0.08), (128, 64), 0.12, 6))
    # хлебница: на фото снята сбоку и криво — рисуем ровную шлифованную сталь купола:
    # цвет с фото, шлифовка вдоль, светлая полоса отражения сверху, к низу темнее, тёмный край крышки
    steel_c = arr(p4.crop((1000, 1040, 1100, 1070))).reshape(-1, 3).mean(0)
    steel_c = tint(steel_c / steel_c.mean() * 0.58, (0.60, 0.60, 0.59), 0.6)
    bh, bw = 96, 192
    br = np.ones((bh, bw, 3), np.float32) * steel_c
    rng_b = np.random.default_rng(77)
    streak = rng_b.normal(0, 0.035, (bh, 1)).astype(np.float32)          # шлифовка — полосы вдоль
    br *= 1 + streak[..., None] + rng_b.normal(0, 0.012, (bh, bw, 1)).astype(np.float32)
    v = np.linspace(1, 0, bh, dtype=np.float32)                           # 1 — верх купола
    light = 0.72 + 0.30 * v + 0.28 * np.exp(-((v - 0.70) / 0.08) ** 2) + 0.12 * np.exp(-((v - 0.30) / 0.05) ** 2)
    br *= light[:, None, None]
    xs = np.linspace(0, 1, bw, dtype=np.float32)
    br *= (0.90 + 0.10 * np.sin(np.pi * xs))[None, :, None]               # к бокам чуть темнее
    br[-4:] *= 0.45                                                        # край крышки у доски
    br[-5] *= 1.25
    put("bread", br)
    # стекло чайника: на фото полосы от отражений — рисуем светлое стекло, вода до 60 %, блики
    kg = flat((0.60, 0.64, 0.62), (64, 128), 0.04, 4)
    u = np.linspace(0, 1, 64, dtype=np.float32)
    kg *= (0.85 + 0.35 * np.exp(-((u - 0.70) / 0.05) ** 2) + 0.2 * np.exp(-((u - 0.80) / 0.03) ** 2))[None, :, None]
    lvl = int(128 * 0.40)
    kg[lvl:] *= np.array([0.78, 0.84, 0.84], np.float32)           # вода темнее и чуть голубее
    kg[lvl - 2:lvl + 1] *= 1.3                                      # край воды блестит
    for y in range(12, 128, 22):                                    # шкала объёма
        kg[y:y + 1, 40:48] *= 0.6
    put("kettle_glass", kg)
    put("kettle_steel", c((950, 1114, 1000, 1140), 1.0))
    st = flat((0.86, 0.85, 0.82), (64, 32), 0.04, 4)
    for x in (6, 22, 38, 54):                                          # гнёзда с дырками
        st[8:24, x - 5:x + 5] *= 0.8
        st[13:15, x - 3:x - 1] = 0.1
        st[13:15, x + 1:x + 3] = 0.1
    st[10:22, 58:62] = (0.75, 0.15, 0.10)                                # красная кнопка
    put("strip", st)
    lf = flat((0.22, 0.42, 0.18), (64, 32), 0.10, 4)
    lf[:, 30:34] *= 1.25                                                 # светлая жилка по центру
    put("leaf", ramp(lf, 0.7, 1.05))
    put("crock", wrap(c((462, 1186, 525, 1276))))
    put("cup_blue", wrap(c((701, 1228, 737, 1280))))
    put("mug_dots", wrap(c((666, 1246, 699, 1310))))
    put("basket", c((336, 1248, 460, 1294), 1.0))
    # ковш и кастрюля: на фото ручки перекрывают бока — рисуем по цветам с фото:
    # сверху светлый ободок, к низу темнее, вертикальные блики от окна
    def pot(col, n_hi):
        a = flat(col, (128, 64), 0.05, 4)
        u = np.linspace(0, 1, 128, dtype=np.float32)
        hi = 1 + 0.35 * np.exp(-((u - 0.62) / 0.04) ** 2) + 0.2 * np.exp(-((u - 0.88) / 0.05) ** 2)
        a *= hi[None, :, None]
        a = ramp(a, 0.45, 1.0)
        a[:5] = np.asarray(col) * n_hi                     # ободок
        return a
    brass = arr(p4.crop((740, 1200, 800, 1230))).reshape(-1, 3).mean(0)
    brass = tint(brass / brass.max() * 0.45, (0.42, 0.30, 0.16), 0.5)   # фото в тени — латунь светлее
    put("brass_out", pot(brass * 1.15, 1.7))
    put("pan_out", pot((0.50, 0.49, 0.47), 1.5))
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    rr = np.hypot(xx - 32, yy - 32) / 32
    for name, col in (("brass_in", brass * 0.9), ("pan_in", (0.42, 0.41, 0.40))):
        a = np.ones((64, 64, 3), np.float32) * np.asarray(col, np.float32)
        a *= (0.55 + 0.45 * rr)[..., None]                  # дно темнее, стенки светлее
        put(name, a)
    put("jar_white", c((601, 1190, 637, 1234)))
    put("jar_brown", c((638, 1182, 679, 1230)))
    lid = flat((0.55, 0.40, 0.22), (64, 32), 0.06, 4)
    lid[::4] *= 0.8                                           # рифление крышки
    put("jar_lid", lid)
    put("teapot", wrap(c((551, 1230, 599, 1272))))
    put("lid_white", flat((0.88, 0.88, 0.86), (64, 32), 0.04, 4))
    put("soap", c((393, 1203, 429, 1252)))
    put("picture", c((768, 662, 830, 742), 0.9, p2))
    # плафон: матовое кремовое стекло с рисунком лучами
    yy, xx = np.mgrid[0:128, 0:128].astype(np.float32)
    r = np.hypot(xx - 64, yy - 64) / 64
    ang = np.arctan2(yy - 64, xx - 64)
    pl = np.ones((128, 128, 3), np.float32) * np.array([0.93, 0.86, 0.70], np.float32)
    pl *= (0.88 + 0.08 * np.cos(ang * 12))[..., None] * (1.0 - 0.18 * r)[..., None]
    pl[(np.abs(r - 0.62) < 0.03)] *= 0.8                                 # кольцо узора
    pl[(np.abs(r - 0.92) < 0.04)] *= 0.75
    put("plafond", pl)
    for name, col in (("terracotta", (0.58, 0.33, 0.21)), ("black", (0.06, 0.06, 0.065)), ("white", (0.90, 0.90, 0.88)),
                      ("dark", (0.04, 0.04, 0.045)), ("wood", (0.62, 0.42, 0.24)), ("cream", (0.88, 0.85, 0.75)),
                      ("orange", (0.92, 0.38, 0.10)), ("red", (0.50, 0.08, 0.07)), ("sponge", (0.85, 0.78, 0.25)),
                      ("soil", (0.16, 0.11, 0.08)), ("frame", (0.10, 0.09, 0.08))):
        put(name, flat(col, (64, 64), 0.08, 4))
    s = flat((0.62, 0.62, 0.60), (64, 64), 0.05, 4)
    s *= (1 + 0.05 * np.sin(np.arange(64) * 2.1))[None, :, None]
    put("steel", s)
    put("blade", ramp(flat((0.70, 0.70, 0.70), (64, 64), 0.05, 4), 0.55, 1.0))
    # мойка (фото автора): сталь светлая, шлифовка вдоль, пятна от воды
    sr = np.random.default_rng(88)
    def brushed(col, size, amp=0.04):
        w, h = size
        a = np.ones((h, w, 3), np.float32) * np.asarray(col, np.float32)
        a *= 1 + sr.normal(0, amp, (h, 1, 1)).astype(np.float32)          # полосы шлифовки вдоль
        a *= 1 + soft_noise(h, w, 10, 0.08)[..., None]                    # разводы
        return a
    put("sink_steel", brushed((0.60, 0.60, 0.58), (128, 64)))
    dr = brushed((0.56, 0.56, 0.54), (128, 64))
    for k in range(9):                                                   # рёбра поперёк, свет сверху
        y = 4 + k * 7
        dr[y:y + 2] *= 1.30
        dr[y + 2:y + 4] *= 0.62
    put("sink_drainer", dr)
    bw = brushed((0.50, 0.50, 0.49), (64, 64), 0.03)
    put("sink_bowl", ramp(bw, 0.55, 1.05))
    yy, xx = np.mgrid[0:64, 0:64].astype(np.float32)
    rr = np.hypot(xx - 32, yy - 32)
    bd = brushed((0.44, 0.44, 0.43), (64, 64), 0.03)
    bd *= (0.8 + 0.2 * np.clip(rr / 32, 0, 1))[..., None]
    bd[rr < 9] = (0.20, 0.20, 0.20)                                       # слив
    bd[(rr > 7) & (rr < 9)] = (0.55, 0.55, 0.53)
    for k in (-4, 0, 4):
        bd[(np.abs(yy - 32 - k) < 1) & (rr < 7)] = (0.40, 0.40, 0.40)
    put("sink_drain", bd)
    mt = np.ones((64, 64, 3), np.float32) * np.array([0.42, 0.28, 0.16], np.float32)
    weave = ((xx // 4 + yy // 4) % 2).astype(np.float32)
    mt *= (0.75 + 0.35 * weave)[..., None] * (1 + soft_noise(64, 64, 8, 0.1)[..., None])
    put("mat", mt)
    pl = flat((0.92, 0.91, 0.88), (64, 64), 0.03, 4)
    ring = (rr > 26) & (rr < 29) & (np.sin(np.arctan2(yy - 32, xx - 32) * 10) > 0.3)
    pl[ring] = (0.70, 0.45, 0.42)                                         # цветочки по краю
    put("plate", pl)
    to_img(atlas).save(OUT / "kt_smalls.png")
    json.dump({k: list(v) for k, v in SMALL.items()},
              open(ROOT / "blender/kitchen_smalls_atlas.json", "w", encoding="utf-8"), indent=1)


# ---------------------------------------------------------------- свет лампочек вытяжки (фото автора)
def make_hood_glow():
    """Карточка света: слева — пятно на плитке под тремя лампочками, справа — отсвет на боку шкафа.
    Чёрное = нет света (материал складывает, режим Add)."""
    h, w = 128, 256
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.zeros((h, w), np.float32)
    v = yy / h                                             # 0 — у вытяжки, 1 — низ карточки
    for cx in (0.2, 0.5, 0.8):                             # три лампочки
        u = xx / 128
        g += np.exp(-((u - cx) / 0.16) ** 2) * np.exp(-v / 0.45) * (xx < 128)
        g += 0.9 * np.exp(-((u - cx) ** 2 + v ** 2) / 0.004) * (xx < 128)   # яркое пятно прямо под лампой
    u = (xx - 128) / 128                                   # бок шкафа: свет от ближней лампы (у стены, сверху)
    g += 0.9 * np.exp(-u / 0.35) * np.exp(-v / 0.6) * (xx >= 128)
    g = np.clip(g / 1.1, 0, 1)
    g[:, 126:130] = 0                                       # шов между половинами
    a = np.repeat(g[..., None], 3, 2)
    to_img(a).save(OUT / "kt_hood_glow.png")


if __name__ == "__main__":
    make_wall()
    make_ceiling()
    make_floor()
    make_backsplash()
    make_door()
    make_set()
    make_soft()
    make_props()
    make_seats()
    make_tablecloth()
    make_details()
    make_furniture()
    make_appliances()
    make_smalls()
    make_hood_glow()
    print("ok:", [p.name for p in sorted(OUT.glob("kt_*.png"))])
