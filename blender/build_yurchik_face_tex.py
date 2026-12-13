"""Текстура нового лица Юрчика (запуск обычным Python снаружи Blender: numpy + Pillow).

    python blender/build_yurchik_face_tex.py

Берёт треугольники из blender/yurchik_face_uv.json (пишет build_yurchik_face.py) и рисует
в characters/yurchik/yur3_atlas.png (512×512, тот же атлас, что у тела):
- кожа лица — перенос со старого атласа (blender/yurchik_atlas_before_face.png) по форме
  старой головы: цвет и нарисованный свет концепта сохраняются, плотность ~470 px/м;
- веки — тон кожи, ресничная линия, тень складки века, тёмные уголки глаз;
- губы — тон губ, тёмная щель, тёмные уголки рта, мягкая тень под нижней губой;
- глазное яблоко — белок и радужка с фото глаз (docs/references/margo/margo_head_sheet.png,
  крупный план), радужка перекрашена в карий, как на концепте; тень от верхнего века;
- рот изнутри — зубы и язык с фото docs/references/yurchik/open_mouth_photo.jpg
  (Wikimedia Commons, CC BY 4.0, Alina Youshko), сильно затемнены: внутри рта темно.
"""
import json
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DUMP = os.path.join(HERE, "yurchik_face_uv.json")
SRC_ATLAS = os.path.join(HERE, "yurchik_atlas_before_face.png")
OUT_ATLAS = os.path.join(ROOT, "characters", "yurchik", "yur3_atlas.png")
EYE_PHOTO = os.path.join(ROOT, "docs", "references", "margo", "margo_head_sheet.png")
MOUTH_PHOTO = os.path.join(ROOT, "docs", "references", "yurchik", "open_mouth_photo.jpg")

N = 512
SS = 2                      # рисуем вдвое крупнее, потом уменьшаем (сглаживание краёв)


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0


def bilinear(img, x, y):
    h, w = img.shape[:2]
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    a = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx
    b = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# растеризация треугольников в UV
# ---------------------------------------------------------------------------
def raster(tris, size):
    """-> маска, 3D-точка, номер части для каждого пикселя холста size×size"""
    P = np.zeros((size, size, 3), np.float32)
    part = np.full((size, size), -1, np.int32)
    for p, uv, co in tris:
        uv = np.array(uv, np.float64) * size
        uv[:, 1] = size - uv[:, 1]
        co = np.array(co, np.float64)
        x0, y0 = np.floor(uv.min(0)).astype(int)
        x1, y1 = np.ceil(uv.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, size - 1), min(y1, size - 1)
        if x1 < x0 or y1 < y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = uv
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12:
            continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
        l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
        l3 = 1 - l1 - l2
        e = -0.02
        m = (l1 >= e) & (l2 >= e) & (l3 >= e)
        if not m.any():
            continue
        pts = l1[m, None] * co[0] + l2[m, None] * co[1] + l3[m, None] * co[2]
        yy, xx = (ys[m] - 0.5).astype(int), (xs[m] - 0.5).astype(int)
        P[yy, xx] = pts
        part[yy, xx] = p
    return P, part


# ---------------------------------------------------------------------------
# перенос старой кожи
# ---------------------------------------------------------------------------
def old_samples(src_tris, n=14):
    pts, uvs = [], []
    ii = [(i, j) for i in range(n + 1) for j in range(n + 1 - i)]
    B = np.array([[i / n, j / n, 1 - i / n - j / n] for i, j in ii], np.float32)
    for p, uv, co in src_tris:
        pts.append(B @ np.array(co, np.float32))
        uvs.append(B @ np.array(uv, np.float32))
    return np.concatenate(pts), np.concatenate(uvs)


def transfer(P, mask, src_pts, src_uv, atlas):
    q = P[mask]
    out = np.zeros((len(q), 3), np.float32)
    s2 = (src_pts ** 2).sum(1)
    for a in range(0, len(q), 1500):
        b = q[a:a + 1500]
        d = (b ** 2).sum(1)[:, None] - 2 * b @ src_pts.T + s2[None]
        idx = np.argpartition(d, 4, axis=1)[:, :4]
        dd = np.take_along_axis(d, idx, 1).clip(1e-12)
        w = 1.0 / dd
        w /= w.sum(1, keepdims=True)
        uv = (src_uv[idx] * w[..., None]).sum(1)
        out[a:a + 1500] = bilinear(atlas, uv[:, 0] * N - 0.5, (1 - uv[:, 1]) * N - 0.5)
    return out


# ---------------------------------------------------------------------------
# расстояния до контуров (в плоскости лица x-z)
# ---------------------------------------------------------------------------
def poly_dist(px, pz, ring, closed=True):
    """расстояние от точек до ломаной ring [[x,y,z,s],...], и s ближайшей точки"""
    r = np.array(ring, np.float32)
    a = r[:, [0, 2]]
    b = np.roll(a, -1, 0) if closed else a[1:]
    a = a if closed else a[:-1]
    sa = r[:, 3]
    sb = np.roll(sa, -1) if closed else sa[1:]
    sa = sa if closed else sa[:-1]
    p = np.stack([px, pz], -1)[:, None, :]
    ab = (b - a)[None]
    t = np.clip(((p - a[None]) * ab).sum(-1) / ((ab ** 2).sum(-1) + 1e-12), 0, 1)
    c = a[None] + t[..., None] * ab
    d = np.sqrt(((p - c) ** 2).sum(-1))
    k = d.argmin(1)
    s = sa[k] + (sb[k] - sa[k]) * t[np.arange(len(k)), k]
    return d.min(1), s


def inside(px, pz, ring):
    r = np.array(ring, np.float32)[:, [0, 2]]
    x, z = px[:, None], pz[:, None]
    a, b = r[None], np.roll(r, -1, 0)[None]
    cond = (a[..., 1] > z) != (b[..., 1] > z)
    xi = a[..., 0] + (z - a[..., 1]) * (b[..., 0] - a[..., 0]) / (b[..., 1] - a[..., 1] + 1e-12)
    return ((cond & (x < xi)).sum(1) % 2) == 1


def paint_face(P, col, L):
    """веки, ресницы, уголки глаз, губы, щель, тени у рта. P — точки (n,3), col — цвета (n,3)"""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    mul = np.ones(len(P), np.float32)
    # тон кожи для век — щека под глазом
    cheek = (np.abs(np.abs(x) - 0.030) < 0.010) & (np.abs(z - 1.674) < 0.006) & (y < -0.05)
    skin = np.median(col[cheek], 0) if cheek.any() else np.array([0.62, 0.52, 0.48])
    lid_tone = skin * np.array([0.86, 0.80, 0.82])
    for i in range(2):
        side = (x > 0) if L["eye_center"][i][0] > 0 else (x < 0)
        r1, r2, r3 = L["eye_ring1"][i], L["eye_ring2"][i], L["eye_ring3"][i]
        d1, s1 = poly_dist(x, z, r1)
        d2, _ = poly_dist(x, z, r2)
        d3, s3 = poly_dist(x, z, r3)
        in2 = inside(x, z, r2) & side
        in1 = inside(x, z, r1) & side
        # веко: тон кожи вокруг этого глаза (на старой текстуре там были нарисованы глаза)
        ring = side & ~in1 & (d1 < 0.004)
        tone = np.median(col[ring], 0) * np.array([0.92, 0.88, 0.90]) if ring.any() else lid_tone
        k = np.where(in2, 1.0, np.where(in1, 1 - smooth(d2 / 0.0025), 0.0))
        col[:] = col * (1 - k[:, None]) + tone[None] * k[:, None]
        # ресничная линия: сверху плотная, снизу слабее
        up = s3 > 0.05
        lash = np.where(up, 1 - smooth((d3 - 0.0008) / 0.0016), 0.45 * (1 - smooth(d3 / 0.0013)))
        mul *= 1 - 0.85 * lash * side
        # складка верхнего века и тень под бровью
        crease = (s1 > 0.2) & in1
        mul *= 1 - 0.30 * (1 - smooth(d1 / 0.0028)) * (s1 > 0.2) * side
        mul *= 1 - 0.18 * crease * (1 - smooth(d2 / 0.004))
        # уголки глаз
        for v in r3:
            if abs(v[3]) < 0.25 and abs(abs(v[0]) - abs(L["eye_center"][i][0])) > 0.008:
                dc = np.sqrt((x - v[0]) ** 2 + (z - v[2]) ** 2)
                mul *= 1 - 0.40 * (1 - smooth(dc / 0.0032)) * side
    # --- рот
    m1, m2, m3, m4 = (L["mouth_ring%d" % k] for k in (1, 2, 3, 4))
    d2, s2 = poly_dist(x, z, m2)
    d4, s4 = poly_dist(x, z, m4)
    in2 = inside(x, z, m2)
    if L.get("lip_style") == "orig":
        # губы остаются как нарисованы на старой текстуре: только тонкая тёмная щель и мягкие уголки
        mul *= 1 - 0.55 * (1 - smooth((d4 - 0.0003) / 0.0010))
        for v in m4:
            if abs(v[3]) < 0.05:
                dc = np.sqrt((x - v[0]) ** 2 + (z - v[2]) ** 2)
                mul *= 1 - 0.30 * (1 - smooth(dc / 0.0030))
        col *= mul[:, None]
        return col
    lipm = in2 & (y < -0.07)
    lip = np.median(col[lipm], 0) if lipm.any() else np.array([0.55, 0.38, 0.36])
    lip = lip * np.array([1.02, 0.94, 0.94])
    # вокруг губ — тон кожи: нарисованные на концепте губы не вылезают за новую форму
    d1, _ = poly_dist(x, z, m1)
    in1 = inside(x, z, m1)
    ring_skin = ~in1 & (d1 > 0.014) & (d1 < 0.020) & (z > 1.618) & (z < 1.645) & (y < -0.05)   # кожа щёк и над губой, не бинт
    if ring_skin.any():
        sk = np.median(col[ring_skin], 0)
        lip = lip * 0.6 + sk * 0.4                                      # губы Юрчика бледные, почти как кожа
        # старые нарисованные губы концепта (тёмная рамка) закрашиваем кожей до кольца губ
        ko = (np.where(in1, 1.0, 1 - smooth((d1 - 0.003) / 0.011)) * ~in2 * smooth((d2 - 0.0003) / 0.0012)
              * (1 - smooth((z - 1.640) / 0.006)) * 0.88)
        col[:] = col * (1 - ko[:, None]) + sk[None] * ko[:, None]
    k = np.where(in2, 1.0, 1 - smooth(d2 / 0.0012)) * 0.55
    col[:] = col * (1 - k[:, None]) + lip[None] * k[:, None]
    upper = in2 & (z > np.interp(x, [v[0] for v in sorted(m4, key=lambda v: v[0])],
                                 [v[2] for v in sorted(m4, key=lambda v: v[0])]))
    mul *= np.where(upper, 0.84, 1.0)                                  # верхняя губа смотрит вниз
    mul *= 1 - 0.80 * (1 - smooth((d4 - 0.0006) / 0.0016))             # щель рта
    for v in m4:                                                        # уголки рта
        if abs(v[3]) < 0.05:
            dc = np.sqrt((x - v[0]) ** 2 + (z - v[2]) ** 2)
            mul *= 1 - 0.50 * (1 - smooth(dc / 0.0040))
    below = (~in2) & (s2 < -0.4) & (z < 1.624)
    mul *= 1 - 0.32 * below * (1 - smooth(d2 / 0.0045))                 # тень под нижней губой
    col *= mul[:, None]
    return col


# ---------------------------------------------------------------------------
# глаз и рот изнутри
# ---------------------------------------------------------------------------
def eyeball_tex(size=128):
    ph = load(EYE_PHOTO)
    cx, cy = 968, 645                                                   # левый глаз на крупном плане
    R = 33.0
    yy, xx = np.mgrid[0:size, 0:size] + 0.5
    u = (xx / size - 0.5) * 2                                           # -1..1 по сфере (вид спереди)
    v = (0.5 - yy / size) * 2
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)
    IR, PR = 0.48, 0.20                                                 # радиус радужки/зрачка в R глаза
    # радужка с фото: берём нижнюю, не закрытую веком половину, сверху — зеркало
    a = np.where(np.sin(ang) > 0, -ang, ang)
    rr = np.clip(r / IR, 0, 1) * R
    iris = bilinear(ph, cx + rr * np.cos(a), cy - rr * np.sin(a))
    lum = iris.mean(-1, keepdims=True)
    brown = np.array([0.30, 0.20, 0.135])                               # тёмно-карий, как на концепте
    iris = np.clip(lum / max(lum.mean(), 1e-3), 0.35, 1.6) * brown
    # белок с фото
    reg = ph[600:720, 880:1070].reshape(-1, 3)                          # белок: самые светлые точки глаза
    sclera = reg[np.argsort(reg.mean(1))[-400:]].mean(0)
    sclera = sclera / sclera.mean() * 0.50                              # на фото белок в тени — оттенок тот же
    col = np.broadcast_to(sclera, (size, size, 3)).copy()
    col *= (1 - 0.25 * smooth((np.abs(u) - 0.45) / 0.5))[..., None]   # белок темнее к уголкам
    ki = 1 - smooth((r - IR) / 0.04)
    col = col * (1 - ki[..., None]) + iris * ki[..., None]
    ring = np.exp(-((r - IR) / 0.03) ** 2) * 0.5                        # тёмный ободок радужки
    col *= (1 - ring)[..., None]
    kp = 1 - smooth((r - PR) / 0.03)
    col = col * (1 - kp[..., None]) + np.array([0.03, 0.025, 0.025]) * kp[..., None]
    col *= (1 - 0.55 * smooth((v - 0.05) / 0.45))[..., None]           # тень от верхнего века
    col *= (1 - 0.20 * smooth((-v - 0.30) / 0.4))[..., None]
    return col


def mouth_tex(w=160, h=80):
    ph = load(MOUTH_PHOTO)
    teeth = ph[1690:1890, 430:1420]                                     # нижние передние зубы
    tongue = ph[380:900, 520:1500]
    gum = np.median(ph[1880:1990, 700:1200].reshape(-1, 3), 0)
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    s = xx / w
    t = 1 - yy / h                                                      # 1 — верх
    tt = np.abs(t - 0.5) * 2                                            # 1 у щели, 0 в глубине
    col = np.zeros((h, w, 3), np.float32) + np.array([0.04, 0.02, 0.02])
    mucosa = gum * 0.22                                                 # изнанка губ — в тени
    k = smooth((tt - 0.66) / 0.05)
    col = col * (1 - k[..., None]) + mucosa * k[..., None]
    band = (tt > 0.30) & (tt <= 0.70) & (np.abs(s - 0.5) < 0.28)         # передние зубы
    tv = np.clip((tt - 0.30) / 0.40, 0, 1)
    tv = np.where(t > 0.5, tv, tv)                                      # снизу — как есть, сверху зеркально
    ty = (1 - tv) * (teeth.shape[0] - 1)
    tx = s * (teeth.shape[1] - 1)
    tx = (s - 0.22) / 0.56 * (teeth.shape[1] - 1)
    tc = bilinear(teeth, tx, np.where(t > 0.5, teeth.shape[0] - 1 - ty, ty)) * 0.70
    tc = tc * (1 - smooth((np.abs(s - 0.5) - 0.12) / 0.16))[..., None]  # к уголкам зубы уходят в тень
    col = np.where(band[..., None], tc, col)
    tg = (t < 0.5) & (tt <= 0.30)                                       # язык
    gc = bilinear(tongue, s * (tongue.shape[1] - 1), (1 - tt / 0.30) * (tongue.shape[0] - 1)) * 0.28
    col = np.where(tg[..., None], gc, col)
    col *= (0.35 + 0.65 * smooth(tt / 0.7))[..., None]                  # глубже — темнее
    return col


def put(atlas, rect, img):
    x0, y0, x1, y1 = rect
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((x1 - x0, y1 - y0), Image.LANCZOS)
    atlas[y0:y1, x0:x1, :3] = np.asarray(im, np.float32) / 255.0


def dilate(img, mask, steps):
    img, mask = img.copy(), mask.copy()
    for _ in range(steps):
        acc = np.zeros_like(img)
        cnt = np.zeros(mask.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            m = np.roll(mask, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * m[..., None]
            cnt += m
        new = (~mask) & (cnt > 0)
        img[new] = acc[new] / cnt[new, None]
        mask = mask | new
    return img


def main():
    d = json.load(open(DUMP))
    L = d["lines"]
    L["lip_style"] = d.get("lip_style")
    src = load(SRC_ATLAS)
    rgba = np.asarray(Image.open(SRC_ATLAS).convert("RGBA"), np.float32) / 255.0
    atlas = rgba.copy()

    # --- кожа лица
    skin_tris = [t for t in d["YurchikHead"] if t[0] == 0]
    size = N * SS
    P, part = raster(skin_tris, size)
    mask = part == 0
    sp, su = old_samples(d["YurchikHeadSkinSrc"])
    col = transfer(P, mask, sp, su, src)
    col = paint_face(P[mask], col, L)
    big = np.zeros((size, size, 3), np.float32)
    big[mask] = col
    big = dilate(big, mask, 6 * SS)
    # прямоугольник старой кожи: пустое место заливаем соседним цветом
    us = [u for t in d["YurchikHeadSkinSrc"] for u, v in t[1]]
    vs = [v for t in d["YurchikHeadSkinSrc"] for u, v in t[1]]
    rx0, rx1 = int(min(us) * N) - 1, int(np.ceil(max(us) * N)) + 1
    ry0, ry1 = int((1 - max(vs)) * N) - 1, int(np.ceil((1 - min(vs)) * N)) + 1
    small = big.reshape(N, SS, N, SS, 3).mean((1, 3))
    region = small[ry0:ry1, rx0:rx1]
    known = region.sum(-1) > 0
    region = dilate(region, known, 120)
    atlas[ry0:ry1, rx0:rx1, :3] = region

    # --- глаз, рот изнутри, изнанка век
    R = d["rects"]
    put(atlas, R["eye"], eyeball_tex())
    put(atlas, R["mouth"], mouth_tex())
    x0, y0, x1, y1 = R["lining"]
    atlas[y0:y1, x0:x1, :3] = np.array([0.30, 0.15, 0.14])
    for r in (R["eye"], R["mouth"], R["lining"]):
        atlas[r[1]:r[3], r[0]:r[2], 3] = 1.0

    Image.fromarray((np.clip(atlas, 0, 1) * 255).astype(np.uint8), "RGBA").save(OUT_ATLAS)
    print("ok", OUT_ATLAS)


if __name__ == "__main__":
    main()
