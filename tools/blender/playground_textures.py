# Текстуры детской площадки под окном Юрчика (YUR-49, этап 1) — общие для меню и локации.
# Референсы — вложения YUR-49: фото площадки из окна (осень), листы ассетов (облезлая краска, потемневшие рейки,
# мятая оцинковка). Всё — зимой, после метели.
#   pg_wood_yellow — жёлтые доски домика-башни: краска в сколах до старой зелёной и до серого дерева, щели, гвозди
#   pg_wood_green  — зелёные доски лавок и бортов песочницы: под зелёной — старая синяя, местами голое дерево
#   pg_roof_red    — крашеная в красный жесть крыши домика: выгорела до розового, ржавые точки и потёки
#   pg_metal       — крашеный металл рам (светлый — цвет даёт цвет вершин): царапины, сколы до грунта и ржавчины
#   pg_climb       — стенка-скалодром: тёмно-синяя фанера в потёртостях, болты зацепов
#   pg_tire        — покрышка, крашенная поверх резины (цвет — цветом вершин): краска в трещинах, протектор
#   pg_lattice     — решётка оградок: рейки крест-накрест между брусьями, волокна, снег на кромках (альфа)
#   pg_roof        — оцинковка крыши песочницы: «цветы» цинка, белёсые пятна, рыжие потёки
#   pg_mat         — резиновое покрытие под качелями: плитки из крошки, швы, местами притоптанный снег
#   pg_pad         — снег на асфальте площадки: тропки следов, серая каша, где снег вытоптан
#   pg_thuja       — туя в клумбе у парковки: плотные тёмные «лапки», снежная крупа
# Запуск в открытом Blender (через Blender MCP):
#   PG_ROOT = r"<папка проекта>"; exec(open(PG_ROOT + r"\tools\blender\playground_textures.py", encoding="utf-8").read())
import os
import sys
import importlib

ROOT = globals().get("PG_ROOT") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.join(ROOT, "tools", "blender")
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import numpy as np
import tex_lib
import ps2_style
importlib.reload(ps2_style)
importlib.reload(tex_lib)
tex_lib.TEX_DIR = os.path.join(ROOT, "assets", "textures")
from tex_lib import fbm, rgb, save, streaks

_eb = {"EB_ROOT": ROOT, "EB_ONLY": ["-"], "__name__": "pg_eb"}
exec(open(os.path.join(HERE, "east_bridge_textures.py"), encoding="utf-8").read(), _eb)
save_rgba = _eb["save_rgba"]

RUST = rgb((0.38, 0.2, 0.1))
SNOW = rgb((0.88, 0.9, 0.96))


def rng_for(name):
    return np.random.default_rng(sum(map(ord, name)) * 7919 + 49)


def blur(m, k=1):
    """Простая размывка маски (тайлится)."""
    out = m.copy()
    for _ in range(k):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5.0
    return out


def mask(n, thr, sharp):
    return np.clip((n - thr) * sharp, 0, 1)


def mix(a, b, k):
    return a * (1 - k[..., None]) + b * k[..., None]


def grain(w, h, rng, cx=3, cy=48):
    """Волокна дерева вдоль u: шум, сильно вытянутый по x, с извивами."""
    n = fbm(w, h, cx, cy, rng, oct=4)
    warp = fbm(w, h, 2, 6, rng, oct=2)
    yy = np.arange(h, dtype=np.float32)[:, None] + warp * 6.0
    lines = 0.5 + 0.5 * np.sin(yy * 2 * np.pi / (h / cy * 2.2) + n * 9.0)
    return n * 0.6 + lines * 0.4


def boards(w, h, n_boards, rng):
    """Номер доски, координата поперёк (0…1) и маска щели; у каждой доски свой стык по длине."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ph = h / n_boards
    idx = (yy // ph).astype(int)
    k = (yy % ph) / ph
    gap = np.clip(1 - np.minimum(k, 1 - k) * ph / 1.4, 0, 1)
    joints = rng.uniform(0, w, n_boards)
    jd = np.abs(((xx - joints[idx]) + w / 2) % w - w / 2)
    gap = np.maximum(gap, np.clip(1 - jd / 1.2, 0, 1) * 0.9)
    shade = rng.uniform(0.88, 1.08, n_boards)[idx]
    nails = np.zeros((h, w), np.float32)
    for b in range(n_boards):
        for dx in (-5.0, 5.0):
            for fy in (0.3, 0.7):
                cx, cy = (joints[b] + dx) % w, (b + fy) * ph
                d = np.hypot(((xx - cx) + w / 2) % w - w / 2, yy - cy)
                nails = np.maximum(nails, np.clip(1.6 - d, 0, 1))
    return idx, k, gap, shade, nails


def painted_wood(name, paint, under, n_boards=5, size=256, seed_wear=0.6):
    """Крашеные доски: под верхним слоем — старая краска другого цвета, под ней — серое дерево."""
    rng = rng_for(name)
    w = h = size
    idx, k, gap, shade, nails = boards(w, h, n_boards, rng)
    g = grain(w, h, rng)
    wood = rgb((0.47, 0.43, 0.37)) * (0.72 + g[..., None] * 0.45)
    wood *= shade[..., None]
    old = rgb(under) * (0.85 + fbm(w, h, 8, 8, rng, oct=3)[..., None] * 0.2)
    top = rgb(paint) * (0.86 + fbm(w, h, 5, 5, rng, oct=4)[..., None] * 0.18) * shade[..., None]
    top *= 0.94 + g[..., None] * 0.08                                  # волокна проступают сквозь краску
    edge = np.clip((np.abs(k - 0.5) - 0.36) * 7.0, 0, 1)             # кромки досок вытерты сильнее
    wear_n = fbm(w, h, 10, 16, rng, oct=5) + edge * 0.25 + streaks(w, h, rng, 0.6) * 0.1
    chips_top = mask(wear_n, seed_wear, 18.0)
    chips_old = mask(wear_n, seed_wear + 0.06, 18.0)
    arr = mix(top, old, chips_top)
    arr = mix(arr, wood, chips_old)
    rim = np.clip(blur(chips_top, 1) - chips_top, 0, 1) * 2.0          # отслоившаяся кромка краски — светлее
    arr = arr * (1 + rim[..., None] * 0.12)
    arr *= 1 - gap[..., None] * 0.8
    arr = mix(arr, rgb((0.12, 0.1, 0.09)), nails * 0.8)
    rs = streaks(w, h, rng, 0.8) * mask(fbm(w, h, 6, 2, rng, oct=2), 0.5, 3.0)   # рыжие потёки от гвоздей
    arr = mix(arr, RUST * 1.1, rs * 0.25)
    dirt = fbm(w, h, 4, 4, rng, oct=3)
    arr *= (0.9 + dirt[..., None] * 0.12)
    save(name, arr)


def wood_yellow():
    painted_wood("pg_wood_yellow", (0.92, 0.74, 0.22), (0.36, 0.5, 0.34), n_boards=6, seed_wear=0.66)


def wood_green():
    painted_wood("pg_wood_green", (0.25, 0.55, 0.3), (0.3, 0.4, 0.5), n_boards=4, seed_wear=0.68)


def roof_red():
    """Крашеная жесть: рёбра через 0.2 м, красный выгорел к розовому сверху, ржавые точки и потёки к кромке."""
    rng = rng_for("pg_roof_red")
    w = h = 128
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rib = np.cos((xx % (w / 5)) / (w / 5) * 2 * np.pi)
    fade = fbm(w, h, 3, 3, rng, oct=3)
    arr = mix(rgb((0.74, 0.2, 0.2)), rgb((0.9, 0.5, 0.5)), np.clip(fade * 1.2 - 0.2, 0, 1))
    arr *= (0.9 + rib[..., None] * 0.1)
    spots = mask(fbm(w, h, 24, 24, rng, oct=3), 0.68, 10.0)
    arr = mix(arr, RUST, spots * 0.85)
    rs = streaks(w, h, rng, 1.1) * mask(fbm(w, h, 5, 2, rng, oct=2), 0.45, 3.0)
    arr = mix(arr, RUST * 1.2, rs * 0.45)
    arr *= 0.9 + fbm(w, h, 12, 12, rng, oct=3)[..., None] * 0.14
    save("pg_roof_red", arr)


def metal():
    """Краска по металлу (почти белая — тон даёт цвет вершин): мелкие сколы до грунта и ржавчины, царапины, потёки."""
    rng = rng_for("pg_metal")
    w = h = 256
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    arr = rgb((0.86, 0.86, 0.84)) * (0.88 + fbm(w, h, 6, 6, rng, oct=4)[..., None] * 0.14)
    n = fbm(w, h, 18, 18, rng, oct=5)
    primer = mask(n, 0.64, 12.0)
    rust = mask(n, 0.69, 12.0)
    arr = mix(arr, rgb((0.55, 0.5, 0.46)), primer)
    arr = mix(arr, RUST * (0.8 + fbm(w, h, 30, 30, rng, oct=2)[..., None] * 0.5), rust)
    scr = np.zeros((h, w), np.float32)
    for _ in range(18):                                                # царапины
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(-0.5, 0.5) + (np.pi / 2 if rng.random() < 0.5 else 0.0)
        L = rng.uniform(8, 40)
        for t in np.linspace(0, L, int(L * 2)):
            px, py = int(x0 + np.cos(a) * t) % w, int(y0 + np.sin(a) * t) % h
            scr[py, px] = 1.0
    arr = mix(arr, rgb((0.55, 0.52, 0.48)), scr * 0.35)
    arr *= 1 - streaks(w, h, rng, 0.7)[..., None] * 0.2
    save("pg_metal", arr)


def climb():
    """Стенка-скалодром: тёмно-синяя фанера, потёртости до светлого шпона, грязь от подошв, болты под зацепы."""
    rng = rng_for("pg_climb")
    w, h = 128, 256
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    arr = rgb((0.13, 0.17, 0.3)) * (0.8 + fbm(w, h, 5, 10, rng, oct=4)[..., None] * 0.35)
    worn = mask(fbm(w, h, 10, 20, rng, oct=5), 0.63, 10.0)
    arr = mix(arr, rgb((0.55, 0.5, 0.42)), worn * 0.8)
    scuff = mask(fbm(w, h, 20, 40, rng, oct=3), 0.6, 6.0) * np.clip((yy / h - 0.4) * 2.0, 0, 1)
    arr = mix(arr, rgb((0.3, 0.27, 0.24)), scuff * 0.5)
    for gy in range(1, 8):
        for gx in range(1, 4):
            cx, cy = gx * w / 4 + rng.uniform(-6, 6), gy * h / 8 + rng.uniform(-6, 6)
            d = np.hypot(xx - cx, yy - cy)
            arr = mix(arr, rgb((0.6, 0.6, 0.58)), np.clip(2.2 - d, 0, 1))
    arr = mix(arr, rgb((0.05, 0.05, 0.06)), np.clip(1.5 - np.minimum(xx, w - 1 - xx), 0, 1))
    save("pg_climb", arr)


def tire():
    """Покрышка, крашенная поверх резины: светлая краска (цвет — вершинами) в сетке трещин, протектор поперёк."""
    rng = rng_for("pg_tire")
    w, h = 128, 64
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    paint = rgb((0.9, 0.9, 0.88)) * (0.85 + fbm(w, h, 6, 3, rng, oct=3)[..., None] * 0.2)
    rubber = rgb((0.1, 0.1, 0.11)) * (0.8 + fbm(w, h, 20, 10, rng, oct=2)[..., None] * 0.4)
    cells = fbm(w, h, 24, 12, rng, oct=2)
    cracks = np.clip(1 - np.abs(cells - 0.5) * 60.0, 0, 1)            # сетка трещин по краске
    flake = mask(fbm(w, h, 10, 5, rng, oct=4), 0.68, 10.0)
    tread = (np.abs(((xx % 8) - 4)) < 1.0) & (np.abs(yy - h / 2) < h * 0.3)
    k = np.clip(cracks * 0.7 + flake + tread * 0.35, 0, 1)
    arr = mix(paint, rubber, k)
    save("pg_tire", arr)


def lattice():
    """Решётка оградки: рейки 3.5 см крест-накрест (верхняя ложится на нижнюю — тень на стыках), брусья сверху и
    снизу, волокна вдоль реек. 256 × 128 на 1 × 0.5 м, альфа — по дереву. На брусе и кромках реек — снег."""
    rng = rng_for("pg_lattice")
    w, h = 256, 128
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s, t = 64.0, 9.0
    u1, u2 = (xx + yy) % s, (xx - yy) % s
    d1, d2 = u1 < t, u2 < t
    rail = (yy < 12) | (yy >= h - 12)
    al = d1 | d2 | rail
    g1 = fbm(w, h, 6, 6, rng, oct=3)
    wood = rgb((0.36, 0.26, 0.18)) * (0.7 + g1[..., None] * 0.4)
    gr = grain(w, h, rng, 4, 40)
    along = np.where(rail, gr, np.where(d1, fbm(w, h, 24, 24, rng, oct=3), fbm(w, h, 24, 24, rng, oct=3)))
    wood *= (0.85 + along[..., None] * 0.25)
    wood = mix(wood, rgb((0.5, 0.47, 0.42)), mask(fbm(w, h, 12, 6, rng, oct=4), 0.6, 6.0) * 0.6)   # выгорело до серого
    under = d2 & ~d1                                                   # нижняя рейка у стыка в тени верхней
    near1 = (np.abs(u1 - t / 2) < t / 2 + 2.5) & ~d1
    wood = np.where((d2 & near1)[..., None], wood * 0.6, wood)
    edge = (np.minimum(u1, t - u1) < 1.2) & d1 | (np.minimum(u2, t - u2) < 1.2) & under
    wood = np.where(edge[..., None], wood * 0.75, wood)
    wood = np.where(rail[..., None], wood * 0.9, wood)
    above = np.zeros_like(al)
    above[2:] = al[:-2]
    topedge = al & ~above
    lumps = mask(fbm(w, h, 24, 6, rng, oct=2), 0.45, 5.0) > 0.5
    snow = (topedge & lumps & ~rail) | (yy < 5) | ((yy >= h - 12) & (yy < h - 9) & lumps)
    arr = np.zeros((h, w, 4), np.float32)
    arr[..., :3] = np.where(snow[..., None], SNOW * (0.9 + fbm(w, h, 20, 10, rng, oct=2)[..., None] * 0.1), wood)
    arr[..., 3] = al.astype(np.float32)
    save_rgba("pg_lattice", arr)


def roof():
    """Оцинковка: цинковые «цветы» (мозаика оттенков), белёсый налёт, рёбра через 0.25 м, рыжие потёки к кромке."""
    rng = rng_for("pg_roof")
    w = h = 128
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    pts = rng.uniform(0, w, (220, 2))
    best = np.full((h, w), 1e9, np.float32)
    val = np.zeros((h, w), np.float32)
    shades = rng.uniform(0.93, 1.05, len(pts))
    for (px, py), sh in zip(pts, shades):
        dx = ((xx - px) + w / 2) % w - w / 2
        dy = ((yy - py) + h / 2) % h - h / 2
        d = dx * dx + dy * dy
        sel = d < best
        best = np.where(sel, d, best)
        val = np.where(sel, sh, val)
    arr = rgb((0.6, 0.62, 0.63)) * val[..., None]
    rib = np.cos((xx % 32) / 32 * 2 * np.pi)
    arr *= (0.9 + rib[..., None] * 0.1)
    white = mask(fbm(w, h, 6, 6, rng, oct=4), 0.58, 5.0)
    arr = mix(arr, rgb((0.82, 0.83, 0.8)), white * 0.5)
    rs = streaks(w, h, rng, 1.3) * mask(fbm(w, h, 6, 2, rng, oct=2), 0.45, 4.0) * np.clip(yy / h * 1.6 - 0.3, 0, 1)
    arr = mix(arr, RUST, rs * 0.6)
    save("pg_roof", arr)


def rubber_mat():
    """Плитки из резиновой крошки 0.5 м (2 м на тайл), швы, кое-где притоптанный снег поверх."""
    rng = rng_for("pg_mat")
    w = h = 256
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    crumb = rng.random((h, w)).astype(np.float32)
    arr = rgb((0.11, 0.11, 0.12)) * (0.7 + crumb[..., None] * 0.6)
    tile = rng.uniform(0.85, 1.15, (4, 4))[(yy // 64).astype(int), (xx // 64).astype(int)]
    arr *= tile[..., None]
    seam = (np.minimum(xx % 64, 64 - xx % 64) < 1.2) | (np.minimum(yy % 64, 64 - yy % 64) < 1.2)
    arr = np.where(seam[..., None], arr * 0.45, arr)
    snow = mask(fbm(w, h, 5, 5, rng, oct=5), 0.36, 5.0)
    arr = mix(arr, SNOW * (0.85 + fbm(w, h, 30, 30, rng, oct=2)[..., None] * 0.12), snow)
    save("pg_mat", arr)


def pad():
    """Снег на асфальте площадки (4 м на тайл): вытоптанные пятна до серой каши, цепочки следов."""
    rng = rng_for("pg_pad")
    w = h = 256
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    arr = SNOW * (0.9 + fbm(w, h, 8, 8, rng, oct=4)[..., None] * 0.1)
    trod = mask(fbm(w, h, 4, 4, rng, oct=4), 0.55, 4.0)
    prints = np.zeros((h, w), np.float32)
    for _ in range(6):                                                 # цепочки следов
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(0, 2 * np.pi)
        for k in range(22):
            side = 1 if k % 2 else -1
            cx = x + np.cos(a) * k * 9 - np.sin(a) * side * 3
            cy = y + np.sin(a) * k * 9 + np.cos(a) * side * 3
            dx = ((xx - cx) + w / 2) % w - w / 2
            dy = ((yy - cy) + h / 2) % h - h / 2
            u = dx * np.cos(a) + dy * np.sin(a)
            v = -dx * np.sin(a) + dy * np.cos(a)
            prints = np.maximum(prints, np.clip(1.5 - np.hypot(u / 3.2, v / 1.6), 0, 1))
            a += rng.normal(0, 0.08)
    slush = rgb((0.58, 0.59, 0.63)) * (0.8 + fbm(w, h, 16, 16, rng, oct=3)[..., None] * 0.3)
    arr = mix(arr, slush, np.clip(trod * 0.5 + prints * 0.45, 0, 0.8))
    arr *= 0.96 + fbm(w, h, 40, 40, rng, oct=2)[..., None] * 0.05
    save("pg_pad", arr)


def thuja():
    """Туя: плотные тёмно-зелёные лапки чешуйками, просветы, снежная крупа."""
    rng = rng_for("pg_thuja")
    w = h = 128
    n1 = fbm(w, h, 16, 16, rng, oct=4)
    n2 = fbm(w, h, 40, 40, rng, oct=2)
    arr = mix(rgb((0.07, 0.14, 0.07)), rgb((0.2, 0.33, 0.15)), np.clip(n1 * 1.6 - 0.4, 0, 1))
    arr *= (0.75 + n2[..., None] * 0.45)
    holes = mask(n1, 0.66, 8.0)
    arr = mix(arr, rgb((0.03, 0.05, 0.03)), holes * 0.8)
    speck = mask(rng.random((h, w)).astype(np.float32), 0.93, 20.0) * mask(fbm(w, h, 6, 6, rng, oct=2), 0.45, 4.0)
    arr = mix(arr, SNOW, speck * 0.8)
    save("pg_thuja", arr)


ALL = (wood_yellow, wood_green, roof_red, metal, climb, tire, lattice, roof, rubber_mat, pad, thuja)


def main():
    made = []
    only = globals().get("PG_ONLY")
    for fn in ALL:
        if only and fn.__name__ not in only:
            continue
        fn()
        made.append(fn.__name__)
    return {"made": made}


result = main()
print(result)
