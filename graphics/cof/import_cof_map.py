"""Переносит уровень Cry of Fear (maps/<имя>.bsp) в Godot как эталон для сверки графики.

Запуск (нужен Python 3 и Pillow):
    python graphics/cof/import_cof_map.py c_apartment1
    python graphics/cof/import_cof_map.py c_apartment1 "D:/другая/папка/Cry of Fear"

Что получается в locations/cof_reference/<имя>/:
  map.json     — список поверхностей (текстура, режим, рельеф), объекты карты (энтити),
                 настройки игрока (gl_contrast и т. п. из config.cfg);
  map.bin      — вершины: позиция (метры, оси Godot), UV текстуры, UV карты освещения, нормаль;
  textures/    — текстуры карты (встроены в .bsp, палитра 256 цветов; «{» — с дырками);
  bump/        — карты рельефа gfx/bumpmaps/<текстура>.tga (сырые, как их берёт DOT3);
  light_base.png, light_add.png, light_vecs.png — карты освещения, собранные
                 ТОЧНО как в CoF (cl_dll/gl_lightmap.cpp, UpdateLightmaps):
    * обычная поверхность: ApplyGamma(стиль 0) / 2 (BuildLightMap_FromOriginal);
    * с рельефом и картой нормалей: стили 61 (основной), 62 (добавочный), 63 (направления),
      основной и добавочный × ApplyGamma(2·комб) / (2·комб) (BuildLightMap_FromBumpStyle);
    * с рельефом, но без карты нормалей: ApplyGamma(2·(осн + доб·dot)) / 2 (BuildLightMap_Combine);
    * только стиль 61: ApplyGamma(осн) (BuildLightMap_FromBaselight);
    ApplyGamma(v) = pow(v, gl_gamma) · gl_contrast + gl_brightness, Clamp — с сохранением оттенка.
Рисует карту узел CofMap (graphics/cof/cof_map.gd) шейдером cof_map.gdshader.
Оси: Godot (x, y, z) = (−y, z, −x) × 0.0254 от осей GoldSrc.
"""
import json
import math
import os
import re
import struct
import sys

from PIL import Image

DEFAULT_GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Cry of Fear"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UNIT = 0.0254
BASE, ADD, VECS = 61, 62, 63  # BUMP_*_STYLE, gl_renderer.h:117
# не рисуются никогда (служебные текстуры компилятора)
SKIP_TEX = {"aaatrigger", "clip", "origin", "null", "sky", "skip", "hint", "bevel"}
# служебные энтити-кисти: в игре невидимы
SKIP_CLASSES = ("trigger_", "func_ladder", "func_clip", "env_bubbles", "func_buyzone")


def to_godot(v):
    return (-v[1] * UNIT, v[2] * UNIT, -v[0] * UNIT)


def read_cfg(game):
    cfg = {}
    for name in ("config.cfg", "autoexec.cfg"):
        p = os.path.join(game, "cryoffear", name)
        if os.path.exists(p):
            for line in open(p, encoding="latin-1"):
                m = re.match(r'\s*(\S+)\s+"([^"]*)"', line)
                if m:
                    cfg[m.group(1)] = m.group(2)
    return cfg


class Bsp:
    def __init__(self, path):
        d = self.d = open(path, "rb").read()
        if struct.unpack_from("<i", d, 0)[0] != 30:
            raise ValueError("не карта GoldSrc v30")
        self.lumps = [struct.unpack_from("<ii", d, 4 + 8 * i) for i in range(15)]
        ents = self.lump(0).decode("latin-1")
        self.entities = [dict(re.findall(r'"([^"]*)"\s*"([^"]*)"', b)) for b in re.findall(r"\{([^}]*)\}", ents)]
        self.planes = [struct.unpack_from("<4fi", self.lump(1), i * 20) for i in range(len(self.lump(1)) // 20)]
        self.verts = [struct.unpack_from("<3f", self.lump(3), i * 12) for i in range(len(self.lump(3)) // 12)]
        self.texinfo = [struct.unpack_from("<8fii", self.lump(6), i * 40) for i in range(len(self.lump(6)) // 40)]
        self.faces = [struct.unpack_from("<HHiHH4Bi", self.lump(7), i * 20) for i in range(len(self.lump(7)) // 20)]
        self.light = self.lump(8)
        self.edges = [struct.unpack_from("<2H", self.lump(12), i * 4) for i in range(len(self.lump(12)) // 4)]
        self.surfedges = struct.unpack_from(f"<{len(self.lump(13)) // 4}i", self.lump(13))
        self.models = [struct.unpack_from("<9f7i", self.lump(14), i * 64) for i in range(len(self.lump(14)) // 64)]
        self.textures = self._textures()
        n5 = self.lump(5)
        self.nodes = []
        for i in range(len(n5) // 24):
            pl, c0, c1 = struct.unpack_from("<ihh", n5, i * 24)
            ff, nf = struct.unpack_from("<HH", n5, i * 24 + 20)
            self.nodes.append((pl, c0, c1, ff, nf))

    def lump(self, i):
        o, n = self.lumps[i]
        return self.d[o:o + n]

    def _textures(self):
        to = self.lumps[2][0]
        d = self.d
        n = struct.unpack_from("<i", d, to)[0]
        out = []
        for o in struct.unpack_from(f"<{n}i", d, to + 4):
            if o < 0:
                out.append(None)
                continue
            name, w, h, m0, m1, m2, m3 = struct.unpack_from("<16sII4i", d, to + o)
            name = name.split(b"\0")[0].decode("latin-1")
            img = None
            if m0:
                pix = d[to + o + m0: to + o + m0 + w * h]
                pal_o = to + o + m3 + (w // 8) * (h // 8) + 2
                pal = d[pal_o: pal_o + 768]
                img = (pix, pal)
            out.append({"name": name, "w": w, "h": h, "img": img})
        return out

    def face_verts(self, f):
        first, num = f[2], f[3]
        out = []
        for i in range(first, first + num):
            e = self.surfedges[i]
            out.append(self.verts[self.edges[e][0]] if e >= 0 else self.verts[self.edges[-e][1]])
        return out


def apply_gamma(v, g, c, b):
    if g == 1.0:
        return v * c + b
    return (math.copysign(abs(v) ** g, v)) * c + b


def clamp_col(col):
    """Clamp из gl_lightmap.cpp: ×255, при выходе за 255 — уменьшить все каналы одинаково."""
    v = [x * 255.0 for x in col]
    m = max(v)
    if m > 255.0:
        s = 255.0 / m
        v = [x * s for x in v]
    return tuple(max(0, int(x)) if x > 0 else 0 for x in v)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    mapname = sys.argv[1]
    game = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_GAME
    mod = os.path.join(game, "cryoffear")
    bsp = Bsp(os.path.join(mod, "maps", mapname + ".bsp"))
    cfg = read_cfg(game)
    gamma = float(cfg.get("gl_gamma", "1"))
    if gamma < 0:
        gamma = 1.0
    contrast = min(float(cfg.get("gl_contrast", "1")), 2.0)  # UpdateLightmaps: > 2 → 2
    bright = min(float(cfg.get("gl_brightness", "0")), 0.3)  # > 0.3 → 0.3
    use_bump = float(cfg.get("gl_bump", "1")) != 0
    ag = lambda v: apply_gamma(v, gamma, contrast, bright)  # noqa: E731
    print(f"{mapname}: граней {len(bsp.faces)}, gl_gamma {gamma}, gl_contrast {contrast}, "
          f"gl_brightness {bright}, gl_bump {use_bump}")

    out = os.path.join(ROOT, "locations", "cof_reference", mapname)
    os.makedirs(os.path.join(out, "textures"), exist_ok=True)
    os.makedirs(os.path.join(out, "bump"), exist_ok=True)

    # --- текстуры и карты нормалей ---
    has_normal = {}
    for t in bsp.textures:
        if t is None or t["img"] is None:
            continue
        name = t["name"]
        pix, pal = t["img"]
        transparent = name.startswith("{")
        rgba = bytearray()
        for p in pix:
            if transparent and p == 255:
                rgba += b"\0\0\0\0"
            else:
                rgba += bytes(pal[p * 3: p * 3 + 3]) + b"\xff"
        fn = safe(name)
        Image.frombytes("RGBA", (t["w"], t["h"]), bytes(rgba)).save(os.path.join(out, "textures", fn + ".png"))
        # gl_texloader.cpp CreateExtDataForTextures: «+» и «−» (анимированные) без карт нормалей
        nm = os.path.join(mod, "gfx", "bumpmaps", name + ".tga")
        ok = use_bump and not name.startswith(("+", "-")) and os.path.exists(nm)
        if ok:
            Image.open(nm).convert("RGB").save(os.path.join(out, "bump", fn + ".png"))
        has_normal[name] = ok

    # --- грани: какие рисуем и к какой модели (0 — мир, 1… — кисти энтити) ---
    face_model = {}
    for mi, m in enumerate(bsp.models):
        first, num = m[14], m[15]
        for fi in range(first, first + num):
            face_model[fi] = mi

    # --- карты освещения: укладка по полкам ---
    ATLAS = 2048
    blocks = []  # (fi, smax, tmax)
    face_info = {}
    for fi, f in enumerate(bsp.faces):
        ti = bsp.texinfo[f[4]]
        tex = bsp.textures[ti[8]]
        if tex is None or tex["name"].lower() in SKIP_TEX:
            continue
        vs = bsp.face_verts(f)
        ss = [v[0] * ti[0] + v[1] * ti[1] + v[2] * ti[2] + ti[3] for v in vs]
        ts = [v[0] * ti[4] + v[1] * ti[5] + v[2] * ti[6] + ti[7] for v in vs]
        mins = (math.floor(min(ss) / 16), math.floor(min(ts) / 16))
        maxs = (math.ceil(max(ss) / 16), math.ceil(max(ts) / 16))
        smax, tmax = maxs[0] - mins[0] + 1, maxs[1] - mins[1] + 1
        special = bool(ti[9] & 1)  # TEX_SPECIAL: небо и вода без карты освещения
        face_info[fi] = {"vs": vs, "ss": ss, "ts": ts, "mins": mins, "smax": smax, "tmax": tmax,
                         "tex": tex, "lit": not special and f[9] >= 0}
        if face_info[fi]["lit"]:
            blocks.append((fi, smax, tmax))
    blocks.sort(key=lambda b: -b[2])
    x = y = shelf = 0
    pos = {}
    for fi, w, h in blocks:
        if x + w + 2 > ATLAS:
            x, y, shelf = 0, y + shelf, 0
        pos[fi] = (x + 1, y + 1)
        x += w + 2
        shelf = max(shelf, h + 2)
    H = 1
    while H < y + shelf:
        H *= 2
    img_base = Image.new("RGB", (ATLAS, H))
    img_add = Image.new("RGB", (ATLAS, H))
    img_vec = Image.new("RGB", (ATLAS, H), (127, 127, 255))
    pb, pa, pv = img_base.load(), img_add.load(), img_vec.load()

    def sample(f, idx, size, i):
        o = f[9] + (idx * size + i) * 3
        return bsp.light[o] / 255.0, bsp.light[o + 1] / 255.0, bsp.light[o + 2] / 255.0

    for fi, (bx, by) in pos.items():
        f = bsp.faces[fi]
        info = face_info[fi]
        styles = [s for s in f[5:9]]
        sidx = {s: k for k, s in enumerate(styles) if s != 255}
        smax, tmax = info["smax"], info["tmax"]
        size = smax * tmax
        name = info["tex"]["name"]
        bump_ready = all(s in sidx for s in (BASE, ADD, VECS)) and has_normal.get(name, False)
        info["bumped"] = bump_ready
        for i in range(size):
            px, py = bx + i % smax, by + i // smax
            if BASE not in sidx:
                c = sample(f, sidx.get(0, 0), size, i)
                base = clamp_col([ag(v) / 2 for v in c])
                pb[px, py] = base
                continue
            b = sample(f, sidx[BASE], size, i)
            if ADD in sidx and VECS in sidx:
                a = sample(f, sidx[ADD], size, i)
                lv_raw = bsp.light[f[9] + (sidx[VECS] * size + i) * 3: f[9] + (sidx[VECS] * size + i) * 3 + 3]
                dot = lv_raw[2] / 127.0 - 1.0
                comb = [b[k] + a[k] * dot for k in range(3)]
            if bump_ready:
                r = [comb[k] * 2 for k in range(3)]
                scale = [ag(r[k]) / r[k] if r[k] else 0.0 for k in range(3)]
                pb[px, py] = clamp_col([b[k] * scale[k] for k in range(3)])
                pa[px, py] = clamp_col([a[k] * scale[k] for k in range(3)])
                pv[px, py] = tuple(lv_raw)
            elif ADD in sidx and VECS in sidx:
                pb[px, py] = clamp_col([ag(comb[k] * 2) / 2 for k in range(3)])
            else:
                pb[px, py] = clamp_col([ag(v) for v in b])
    for fn in os.listdir(os.path.join(out, "textures")):
        if fn.endswith(".png"):
            write_import(os.path.join(out, "textures", fn), True)
    for fn in os.listdir(os.path.join(out, "bump")):
        if fn.endswith(".png"):
            write_import(os.path.join(out, "bump", fn), True)
    for fn in ("light_base.png", "light_add.png", "light_vecs.png"):
        write_import(os.path.join(out, fn), False)
    img_base.save(os.path.join(out, "light_base.png"))
    img_add.save(os.path.join(out, "light_add.png"))
    img_vec.save(os.path.join(out, "light_vecs.png"))

    # --- сетки по (модель, текстура, рельеф) ---
    groups = {}
    for fi, info in face_info.items():
        mi = face_model.get(fi, 0)
        key = (mi, info["tex"]["name"], bool(info.get("bumped")))
        groups.setdefault(key, []).append(fi)
    blob = bytearray()
    surfaces = []
    for (mi, name, bumped), fis in sorted(groups.items()):
        tex = next(t for t in bsp.textures if t and t["name"] == name)
        floats = []
        for fi in fis:
            info = face_info[fi]
            vs = info["vs"]
            if fi in pos:
                bx, by = pos[fi]
            else:
                bx = by = None
            pts = []
            f = bsp.faces[fi]
            pl = bsp.planes[f[0]]
            ng = to_godot([-pl[0], -pl[1], -pl[2]] if f[1] else list(pl[0:3]))
            ng = [x / UNIT for x in ng]
            for k, v in enumerate(vs):
                g = to_godot(v)
                u, t = info["ss"][k] / tex["w"], info["ts"][k] / tex["h"]
                if bx is not None:
                    lu = (bx + (info["ss"][k] - info["mins"][0] * 16) / 16 + 0.5) / ATLAS
                    lt = (by + (info["ts"][k] - info["mins"][1] * 16) / 16 + 0.5) / H
                else:
                    lu = lt = -1.0  # без карты освещения
                pts.append((*g, u, t, lu, lt, *ng))
            # лицевая сторона и в GoldSrc, и в Godot — по часовой, если смотреть спереди: порядок тот же
            for k in range(1, len(pts) - 1):
                for p in (pts[0], pts[k], pts[k + 1]):
                    floats.extend(p)
        surfaces.append({"model": mi, "texture": safe(name), "name": name, "bumped": bumped,
                         "offset": len(blob), "count": len(floats) // 10,
                         "transparent": name.startswith("{"),
                         "water": name.startswith("!"), "sky": name.lower() == "sky"})
        blob += struct.pack(f"<{len(floats)}f", *floats)
    # декали infodecal — свои поверхности (картинка с дырками, свет карты под ней)
    extra = []
    place_decals(bsp, face_info, pos, (ATLAS, H), mod, out, bsp.entities, extra)
    for fn, name, quad in extra:
        floats = []
        for k in range(1, len(quad) - 1):
            # обход как у граней: по часовой
            for p in (quad[0], quad[k], quad[k + 1]):
                floats.extend(p)
        surfaces.append({"model": 0, "texture": fn, "name": name, "bumped": False, "offset": len(blob),
                         "count": len(floats) // 10, "transparent": True, "water": False, "sky": False,
                         "decal": True})
        blob += struct.pack(f"<{len(floats)}f", *floats)
    open(os.path.join(out, "map.bin"), "wb").write(blob)

    # энтити: что кистевая модель — пусть решает Godot (по полю model "*N")
    ents = [e for e in bsp.entities]
    for e in ents:
        if "origin" in e:
            e["origin_godot"] = to_godot([float(v) for v in e["origin"].split()])

    # модели .mdl у энтити: сетки + свет из карты освещения под точкой (EXT_LightPoint)
    os.makedirs(os.path.join(out, "models"), exist_ok=True)
    mdl_cache = {}
    mblob = bytearray()
    for e in ents:
        mdl_rel = e.get("model", "")
        if not mdl_rel.lower().endswith(".mdl"):
            continue
        seq = int(float(e.get("sequence", "0") or 0))
        key = (mdl_rel.lower(), seq)
        if key not in mdl_cache:
            try:
                mdl_cache[key] = load_mdl(mod, mdl_rel, out, os.path.join(out, "models"), seq)
            except Exception as ex:  # noqa: BLE001
                print("  модель не прочитана:", mdl_rel, ex)
                mdl_cache[key] = None
        mdl = mdl_cache[key]
        if mdl is None:
            continue
        body = int(float(e.get("body", "0") or 0))
        skin = int(float(e.get("skin", "0") or 0))
        e["mdl_surfaces"] = model_surfaces(mdl, max(body, 0), max(skin, 0), mblob)
        if "origin" in e:
            org = [float(v) for v in e["origin"].split()]
            e["light"] = light_point(bsp, face_info, org, ag)
    open(os.path.join(out, "models.bin"), "wb").write(mblob)
    meta = {"map": mapname, "atlas": [ATLAS, H], "surfaces": surfaces, "entities": ents,
            "skip_classes": list(SKIP_CLASSES),
            "cfg": {"gl_gamma": gamma, "gl_contrast": contrast, "gl_brightness": bright, "gl_bump": use_bump}}
    with open(os.path.join(out, "map.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=0)
    print(f"готово: {out}  поверхностей {len(surfaces)}, вершин {len(blob) // 40}, атлас {ATLAS}x{H}")


# ---------------------------------------------------------------------------
# Модели (env_model и т. п.): сетка в позе кадра 0 последовательности 0, нормали из модели.
STUDIO_FLAGS = {1: "flatshade", 2: "chrome", 32: "additive"}


def _angle_quat(a):
    sy, cy = math.sin(a[2] * 0.5), math.cos(a[2] * 0.5)
    sp, cp = math.sin(a[1] * 0.5), math.cos(a[1] * 0.5)
    sr, cr = math.sin(a[0] * 0.5), math.cos(a[0] * 0.5)
    return (sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy, cr * cp * cy + sr * sp * sy)


def _quat_mat(q, pos):
    x, y, z, w = q
    return [[1 - 2 * y * y - 2 * z * z, 2 * x * y - 2 * w * z, 2 * x * z + 2 * w * y, pos[0]],
            [2 * x * y + 2 * w * z, 1 - 2 * x * x - 2 * z * z, 2 * y * z - 2 * w * x, pos[1]],
            [2 * x * z - 2 * w * y, 2 * y * z + 2 * w * x, 1 - 2 * x * x - 2 * y * y, pos[2]]]


def _mat_mul(a, b):
    r = [[0.0] * 4 for _ in range(3)]
    for i in range(3):
        for j in range(4):
            r[i][j] = sum(a[i][k] * b[k][j] for k in range(3)) + (a[i][3] if j == 3 else 0.0)
    return r


def _anim_frame0(d, panim_ofs, offs, j):
    """Значение канала j в кадре 0 (StudioCalcBoneAdj / CalcBonePosition для frame 0)."""
    if offs[j] == 0:
        return 0.0
    pv = panim_ofs + offs[j]
    # mstudioanimvalue_t: num.valid, num.total (байты), дальше значения short
    valid = d[pv]
    if valid == 0:
        return 0.0
    return float(struct.unpack_from("<h", d, pv + 2)[0])


def load_mdl(mod, rel, out, tex_dir, seq=0):
    path = os.path.join(mod, rel.replace("\\", "/"))
    if not os.path.exists(path):
        return None
    d = open(path, "rb").read()
    if d[:4] != b"IDST":
        return None
    o = 4 + 4 + 64 + 4 + 15 * 4 + 4
    (numbones, boneindex, _nbc, _bci, _nhb, _hbi, numseq, seqindex, _nsg, _sgi, numtextures, texindex,
     _tdi, numskinref, numskinfam, skinindex, numbodyparts, bodypartindex) = struct.unpack_from("<18i", d, o)
    td = d
    if numtextures == 0:
        tp = path[:-4] + "t.mdl"
        if os.path.exists(tp):
            td = open(tp, "rb").read()
            numtextures, texindex, _tdi, numskinref, numskinfam, skinindex = struct.unpack_from("<6i", td, o + 40)
    # кадр 0 последовательности 0 (mstudioseqdesc_t: … numblends, animindex, blendtype[2],
    # blendstart[2], blendend[2], blendparent, seqgroup); анимации из других файлов не берём
    anim_ofs = None
    if numseq > 0:
        seq = seq if 0 <= seq < numseq else 0
        sq = struct.unpack_from("<32sf10i3f2i3f3f2i2i2f2f2i", d, seqindex + seq * 176)
        animindex, seqgroup = sq[-9], sq[-1]
        if seqgroup == 0:
            anim_ofs = animindex
    mats = []
    for b in range(numbones):
        bo = boneindex + b * 112
        parent = struct.unpack_from("<i", d, bo + 32)[0]
        offs = None
        val = list(struct.unpack_from("<6f", d, bo + 32 + 4 + 4 + 24))
        scale = struct.unpack_from("<6f", d, bo + 32 + 4 + 4 + 24 + 24)
        if anim_ofs is not None:
            pa = anim_ofs + b * 12
            offs = struct.unpack_from("<6H", d, pa)
            for j in range(6):
                val[j] += _anim_frame0(d, pa, offs, j) * scale[j]
        m = _quat_mat(_angle_quat(val[3:6]), val[0:3])
        mats.append(_mat_mul(mats[parent], m) if parent >= 0 else m)
    name = os.path.splitext(os.path.basename(path))[0].lower()
    texinfo = []
    for i in range(numtextures):
        tname, flags, w, h, idx = struct.unpack_from("<64siiii", td, texindex + i * 80)
        tname = tname.split(b"\0")[0].decode("latin-1").lower().rsplit(".", 1)[0]
        pix = td[idx: idx + w * h]
        pal = td[idx + w * h: idx + w * h + 768]
        masked = bool(flags & 64)
        rgba = bytearray()
        for c in pix:
            rgba += b"\0\0\0\0" if (masked and c == 255) else bytes(pal[c * 3: c * 3 + 3]) + b"\xff"
        fn = safe(f"{name}_{tname}")
        png = os.path.join(tex_dir, fn + ".png")
        Image.frombytes("RGBA", (w, h), bytes(rgba)).save(png)
        write_import(png, True)
        tags = " ".join(v for k, v in STUDIO_FLAGS.items() if flags & k)
        if "fullbright" in tname:
            tags += " fullbright"
        texinfo.append({"file": fn, "name": tname, "w": w, "h": h, "flags": flags, "tags": tags.strip(),
                        "masked": masked})
    skins = struct.unpack_from(f"<{numskinref * max(numskinfam, 1)}h", td, skinindex) if numskinref else ()
    parts = []
    for bp in range(numbodyparts):
        _bpname, nummodels, base, modelindex = struct.unpack_from("<64siii", d, bodypartindex + bp * 76)
        subs = []
        for mi in range(nummodels):
            mo = modelindex + mi * 112
            (_mn, _t, _r, nummesh, meshindex, numverts, vertinfo, vertindex, numnorms, norminfo, normindex,
             _ng, _gi) = struct.unpack_from("<64sifiiiiiiiiii", d, mo)
            vb = d[vertinfo: vertinfo + numverts]
            nb = d[norminfo: norminfo + numnorms]
            vw, nw = [], []
            for v in range(numverts):
                x, y, z = struct.unpack_from("<3f", d, vertindex + v * 12)
                m = mats[vb[v]]
                vw.append(tuple(m[i][0] * x + m[i][1] * y + m[i][2] * z + m[i][3] for i in range(3)))
            for v in range(numnorms):
                x, y, z = struct.unpack_from("<3f", d, normindex + v * 12)
                m = mats[nb[v]]
                nw.append(tuple(m[i][0] * x + m[i][1] * y + m[i][2] * z for i in range(3)))
            meshes = []
            for me in range(nummesh):
                numtris, triindex, skinref, _nn, _ni = struct.unpack_from("<5i", d, meshindex + me * 20)
                tris = []
                pos = triindex
                while True:
                    (cnt,) = struct.unpack_from("<h", d, pos)
                    pos += 2
                    if cnt == 0:
                        break
                    fan = cnt < 0
                    cnt = abs(cnt)
                    vs = []
                    for _ in range(cnt):
                        vs.append(struct.unpack_from("<4h", d, pos))
                        pos += 8
                    for k in range(2, cnt):
                        if fan:
                            tri = (vs[0], vs[k - 1], vs[k])
                        elif k % 2 == 0:
                            tri = (vs[k - 2], vs[k - 1], vs[k])
                        else:
                            tri = (vs[k - 1], vs[k - 2], vs[k])
                        tris.append((tri[0], tri[2], tri[1]))  # обход для Godot
                meshes.append((skinref, tris))
            subs.append((vw, nw, meshes))
        parts.append((base, subs))
    return {"name": name, "tex": texinfo, "skins": skins, "numskinref": numskinref, "parts": parts}


def model_surfaces(mdl, body, skin, blob):
    """Поверхности модели для body/skin: [{texture…, offset, count}], вершины: pos3 normal3 uv2."""
    out = []
    by_tex = {}
    for base, subs in mdl["parts"]:
        if not subs:
            continue
        idx = (body // max(base, 1)) % len(subs)
        vw, nw, meshes = subs[idx]
        for skinref, tris in meshes:
            sk = skinref
            if mdl["skins"] and skin < len(mdl["skins"]) // max(mdl["numskinref"], 1):
                sk = mdl["skins"][skin * mdl["numskinref"] + skinref]
            if sk >= len(mdl["tex"]):
                continue
            t = mdl["tex"][sk]
            fl = by_tex.setdefault(sk, [])
            for tri in tris:
                for vi, ni, s_, t_ in tri:
                    p = to_godot(vw[vi])
                    n = nw[ni]
                    fl.extend((*p, -n[1], n[2], -n[0], s_ / t["w"], t_ / t["h"]))
    for sk, fl in by_tex.items():
        t = mdl["tex"][sk]
        out.append({"texture": t["file"], "tags": t["tags"], "masked": t["masked"], "name": t["name"],
                    "offset": len(blob), "count": len(fl) // 8})
        blob += struct.pack(f"<{len(fl)}f", *fl)
    return out


# ---------------------------------------------------------------------------
# Свет модели из карты освещения под ней (gl_studiomodel.cpp EXT_LightPoint / EXT_RecursiveLightPoint).
def light_point(bsp, face_info, pos, ag):
    nodes = bsp.nodes
    end = (pos[0], pos[1], pos[2] - 256)

    def rec(ni, start, end):
        if ni < 0:
            return None
        plane_i, c0, c1, firstface, numfaces = nodes[ni]
        pl = bsp.planes[plane_i]
        n = pl[0:3]
        front = start[0] * n[0] + start[1] * n[1] + start[2] * n[2] - pl[3]
        back = end[0] * n[0] + end[1] * n[1] + end[2] * n[2] - pl[3]
        side = 1 if front < 0 else 0
        ch = (c0, c1)
        if (back < 0) == bool(side):
            return rec(ch[side], start, end)
        frac = front / (front - back)
        mid = tuple(start[k] + (end[k] - start[k]) * frac for k in range(3))
        r = rec(ch[side], start, mid)
        if r is not None:
            return r
        if (back < 0) == bool(side):
            return None
        for fi in range(firstface, firstface + numfaces):
            f = bsp.faces[fi]
            ti = bsp.texinfo[f[4]]
            if ti[9] & 1:
                continue  # SURF_DRAWTILED
            tex = bsp.textures[ti[8]]
            if tex and tex["name"].lower() == "sky":
                continue
            info = face_info.get(fi)
            if info is None:
                continue
            s = int(mid[0] * ti[0] + mid[1] * ti[1] + mid[2] * ti[2] + ti[3])
            t = int(mid[0] * ti[4] + mid[1] * ti[5] + mid[2] * ti[6] + ti[7])
            tm = (info["mins"][0] * 16, info["mins"][1] * 16)
            ext = ((info["smax"] - 1) * 16, (info["tmax"] - 1) * 16)
            if s < tm[0] or t < tm[1]:
                continue
            ds, dt = s - tm[0], t - tm[1]
            if ds > ext[0] or dt > ext[1]:
                continue
            if f[9] < 0:
                continue
            ds >>= 4
            dt >>= 4
            size = info["smax"] * info["tmax"]
            o = f[9] + (dt * info["smax"] + ds) * 3
            orig = amb = diff = (0.0, 0.0, 0.0)
            lightvec = (0.0, 0.0, 0.0)
            dot = 0.0
            not_normal = False
            for st in f[5:9]:
                if st == 255:
                    break
                c = (bsp.light[o] / 255.0, bsp.light[o + 1] / 255.0, bsp.light[o + 2] / 255.0)
                if st == 0:
                    orig = c
                elif st == VECS:
                    vx = _norm(ti[0:3])
                    vy = _norm(ti[4:7])
                    pn = bsp.planes[f[0]][0:3]
                    if f[1]:
                        pn = (-pn[0], -pn[1], -pn[2])
                    dot = c[2] * 2 - 1
                    lightvec = tuple((c[0] * 2 - 1) * vx[k] + (c[1] * 2 - 1) * vy[k] + (c[2] * 2 - 1) * pn[k]
                                     for k in range(3))
                elif st == ADD:
                    diff = c
                elif st == BASE:
                    amb = c
                    not_normal = True
                o += size * 3
            if not_normal:
                temp = [(diff[k] * dot + amb[k]) * 2 for k in range(3)]
                sc = [ag(temp[k]) / temp[k] if temp[k] else 0.0 for k in range(3)]
                return {"ambient": [amb[k] * sc[k] for k in range(3)], "add": [diff[k] * sc[k] for k in range(3)],
                        "dir": list(lightvec)}
            return {"ambient": [ag(v) / 2 for v in orig], "add": [0.0, 0.0, 0.0], "dir": [0.0, 0.0, 0.0]}
        return rec(ch[1 - side], mid, end)

    r = rec(0, tuple(pos), end)
    if r is None:
        r = {"ambient": [0.0] * 3, "add": [0.0] * 3, "dir": [0.0, 0.0, 1.0], "sky": True}
    # «нам нужен вектор ОТ света, а не К свету» (VectorInverse)
    dgs = [-v for v in r["dir"]]
    r["dir_godot"] = [-dgs[1], dgs[2], -dgs[0]]
    return r


def _norm(v):
    ln = math.sqrt(sum(x * x for x in v)) or 1.0
    return tuple(x / ln for x in v)



# ---------------------------------------------------------------------------
# infodecal: картинка из decals.wad на ближайшей стене (engine_hw R_DecalShoot / R_DrawDecals).
def read_wad(path):
    d = open(path, "rb").read()
    if d[:4] not in (b"WAD3", b"WAD2"):
        return {}
    n, ofs = struct.unpack_from("<ii", d, 4)
    out = {}
    for i in range(n):
        filepos, _disk, _size, typ, _comp, _pad, name = struct.unpack_from("<iiibbh16s", d, ofs + i * 32)
        name = name.split(b"\0")[0].decode("latin-1").lower()
        if typ != 0x43:
            continue
        _nm, w, h, m0, _m1, _m2, m3 = struct.unpack_from("<16sII4i", d, filepos)
        pix = d[filepos + m0: filepos + m0 + w * h]
        pal_o = filepos + m3 + (w // 8) * (h // 8) + 2
        out[name] = (w, h, pix, d[pal_o: pal_o + 768])
    return out


def place_decals(bsp, face_info, pos_atlas, atlas_size, mod, out, ents, groups_extra):
    wad = None
    for e in ents:
        if e.get("classname") != "infodecal" or "origin" not in e:
            continue
        if wad is None:
            wad = read_wad(os.path.join(mod, "decals.wad"))
        tname = e.get("texture", "").lower()
        if tname not in wad:
            print("  нет декали", tname)
            continue
        org = [float(v) for v in e["origin"].split()]
        # ближайшая к точке грань мира (до 8 юнитов), в пределах которой точка
        best = None
        for fi in range(bsp.models[0][14], bsp.models[0][14] + bsp.models[0][15]):
            info = face_info.get(fi)
            if info is None or fi not in pos_atlas:
                continue
            f = bsp.faces[fi]
            pl = bsp.planes[f[0]]
            nrm = pl[0:3] if not f[1] else (-pl[0], -pl[1], -pl[2])
            dist = sum(org[k] * pl[k] for k in range(3)) - pl[3]
            if f[1]:
                dist = -dist
            if abs(dist) > 8:
                continue

            ti = bsp.texinfo[f[4]]
            s_ = org[0] * ti[0] + org[1] * ti[1] + org[2] * ti[2] + ti[3]
            t_ = org[0] * ti[4] + org[1] * ti[5] + org[2] * ti[6] + ti[7]
            if not (min(info["ss"]) <= s_ <= max(info["ss"]) and min(info["ts"]) <= t_ <= max(info["ts"])):
                continue
            if best is None or abs(dist) < best[0]:
                best = (abs(dist), fi, nrm, dist)
        if best is None:
            print("  декаль без стены", tname, org)
            continue
        _d, fi0, nrm, dist = best
        w, h, pix, pal = wad[tname]
        # decals.wad: цвет — последняя ячейка палитры, прозрачность — номер цвета (0 — пусто).
        # Исключение движка: палитра с синим (0,0,255) в конце — цветная картинка, 255 — дырка.
        rgba = bytearray()
        keyed = tuple(pal[765:768]) == (0, 0, 255)
        for c in pix:
            if keyed:
                rgba += b"\0\0\0\0" if c == 255 else bytes(pal[c * 3: c * 3 + 3]) + b"\xff"
            else:
                rgba += bytes(pal[765:768]) + bytes((c,))
        fn = "decal_" + safe(tname)
        png = os.path.join(out, "textures", fn + ".png")
        Image.frombytes("RGBA", (w, h), bytes(rgba)).save(png)
        write_import(png, True)
        f0 = bsp.faces[fi0]
        ti = bsp.texinfo[f0[4]]
        sx = _norm(ti[0:3])
        ty = _norm(ti[4:7])
        c = [org[k] - nrm[k] * dist for k in range(3)]  # точка на стене
        quad = [[c[k] + sx[k] * du * w / 2 + ty[k] * dv * h / 2 for k in range(3)]
                for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        # как R_DecalSurface / R_DecalVertsClip: на каждую грань той же плоскости (и стороны),
        # которую задевает картинка, — свой кусок, обрезанный по краю грани
        for fi in range(bsp.models[0][14], bsp.models[0][14] + bsp.models[0][15]):
            f = bsp.faces[fi]
            if f[0] != f0[0] or f[1] != f0[1] or fi not in pos_atlas or face_info.get(fi) is None:
                continue
            poly = _clip_convex(quad, face_info[fi]["vs"], nrm)
            if len(poly) < 3:
                continue
            info = face_info[fi]
            fti = bsp.texinfo[f[4]]
            bx, by = pos_atlas[fi]
            ng = [x / UNIT for x in to_godot(nrm)]
            corners = []
            for p in poly:
                du = sum((p[k] - c[k]) * sx[k] for k in range(3)) / (w / 2)
                dv = sum((p[k] - c[k]) * ty[k] for k in range(3)) / (h / 2)
                s_ = p[0] * fti[0] + p[1] * fti[1] + p[2] * fti[2] + fti[3]
                t_ = p[0] * fti[4] + p[1] * fti[5] + p[2] * fti[6] + fti[7]
                lu = (bx + min(max((s_ - info["mins"][0] * 16) / 16, 0), info["smax"] - 1) + 0.5) / atlas_size[0]
                lt = (by + min(max((t_ - info["mins"][1] * 16) / 16, 0), info["tmax"] - 1) + 0.5) / atlas_size[1]
                lift = [p[k] + nrm[k] * 0.1 for k in range(3)]  # на 0.1 юнита перед стеной
                corners.append((*to_godot(lift), (du + 1) / 2, (dv + 1) / 2, lu, lt, *ng))
            cr = [0.0, 0.0, 0.0]  # обход как у грани GoldSrc: по часовой, если смотреть спереди
            for k in range(1, len(poly) - 1):
                a = [poly[k][j] - poly[0][j] for j in range(3)]
                b = [poly[k + 1][j] - poly[0][j] for j in range(3)]
                cr = [cr[0] + a[1] * b[2] - a[2] * b[1], cr[1] + a[2] * b[0] - a[0] * b[2],
                      cr[2] + a[0] * b[1] - a[1] * b[0]]
            if sum(cr[k] * nrm[k] for k in range(3)) > 0:
                corners.reverse()
            groups_extra.append((fn, "{" + tname, corners))


def _clip_convex(poly, face, nrm):
    """Обрезать многоугольник poly по выпуклой грани face (обе в одной плоскости с нормалью nrm)."""
    n = len(face)
    # направление обхода грани относительно нормали
    cr = 0.0
    for k in range(1, n - 1):
        a = [face[k][j] - face[0][j] for j in range(3)]
        b = [face[k + 1][j] - face[0][j] for j in range(3)]
        cr += sum(x * y for x, y in zip((a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
                                         a[0] * b[1] - a[1] * b[0]), nrm))
    sgn = 1.0 if cr > 0 else -1.0
    out = [list(p) for p in poly]
    for i in range(n):
        e0, e1 = face[i], face[(i + 1) % n]
        ed = [e1[j] - e0[j] for j in range(3)]
        # внутрь грани: nrm × ребро (для обхода против часовой относительно nrm)
        inw = [sgn * (nrm[1] * ed[2] - nrm[2] * ed[1]), sgn * (nrm[2] * ed[0] - nrm[0] * ed[2]),
               sgn * (nrm[0] * ed[1] - nrm[1] * ed[0])]
        side = [sum((p[j] - e0[j]) * inw[j] for j in range(3)) for p in out]
        res = []
        for k in range(len(out)):
            p, q = out[k], out[(k + 1) % len(out)]
            dp, dq = side[k], side[(k + 1) % len(out)]
            if dp >= 0:
                res.append(p)
            if (dp >= 0) != (dq >= 0):
                t = dp / (dp - dq)
                res.append([p[j] + (q[j] - p[j]) * t for j in range(3)])
        out = res
        if len(out) < 3:
            return []
    return out


def write_import(png, mipmaps):
    """Настройки импорта Godot: без сжатия; мипмапы у текстур (gl_texturemode linear_mipmap_linear),
    у карт освещения — нет (UploadLightmaps без мипмапов). Уже импортированный файл правится."""
    p = png + ".import"
    want = {"compress/mode": "0", "mipmaps/generate": "true" if mipmaps else "false",
            "detect_3d/compress_to": "0"}
    if os.path.exists(p):
        lines = open(p, encoding="utf-8").read().split(chr(10))
        lines = [ln for ln in lines if ln.split("=", 1)[0] not in want]
    else:
        lines = ['[remap]', '', 'importer="texture"', 'type="CompressedTexture2D"', '', '[params]', '']
    lines += [f"{k}={v}" for k, v in want.items()]
    with open(p, "w", encoding="utf-8", newline=chr(10)) as f:
        f.write(chr(10).join(ln for ln in lines if ln is not None) + chr(10))


def safe(name):
    return re.sub(r"[^A-Za-z0-9_]", lambda m: "_%02x" % ord(m.group(0)), name).lower()


if __name__ == "__main__":
    main()
