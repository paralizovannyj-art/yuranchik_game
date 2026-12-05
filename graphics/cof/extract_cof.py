"""Достаёт графику Cry of Fear из установленной игры в graphics/cof/textures.

Запуск (нужен Python 3 и Pillow):
    python graphics/cof/extract_cof.py
    python graphics/cof/extract_cof.py "D:/другая/папка/Cry of Fear"

Что берётся:
  gfx/flashlight*.tga, gfx/spotlight*.tga  -> рисунок пятна фонарика и прожекторов
  textures/noise.tga                       -> карта искажения (эффект «вода»)
  sprites/*.spr                            -> шум, полосы ТВ, свечения ламп, блики,
                                              погода, трава, частицы
  gfx/env/*.tga                            -> небо (graphics/cof/sky)
  aurora/*.aur                             -> описания частиц (graphics/cof/aurora/*.json)
  gfx/decals/*.tga + decalinfo.txt         -> декали (graphics/cof/decals/*.png + decals.json)
  models/props/blandat/drips.mdl           -> капля dripper (graphics/cof/models/drips.obj + png)
  sound/ambience/drip.wav                  -> звук капли (graphics/cof/sounds)
Спрайт GoldSrc (.spr) — палитра 256 цветов + кадры. Несколько кадров
складываются в одну картинку-сетку (кадры слева направо, сверху вниз),
размер сетки пишется в имени: name_4x5.png = 4 столбца, 5 строк.
"""
import json
import os
import shutil
import struct
import sys

from PIL import Image

DEFAULT_GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Cry of Fear"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures")

TGA_FILES = {
    "gfx/flashlight.tga": "flashlight.png",
    "gfx/flashlight2.tga": "flashlight2.png",
    "textures/noise.tga": "water_noise.png",
    # прицел подзорной трубы (Scope_guess.cpp), с прозрачностью
    "gfx/vgui/telescope_scope.tga": "telescope_scope.png",
}
# эти картинки сохраняются с прозрачностью
TGA_RGBA = {"telescope_scope.png"}
TGA_FILES.update({f"gfx/spotlight{i}.tga": f"spotlight{i}.png" for i in range(1, 9)})

SPRITES = [
    # экранный шум и полосы (CNeffect)
    "subtle_noise", "camnoise", "tv_scanlines",
    # свечения ламп (glows.cpp) и блики
    "glow_cof", "custom_glow", "glowfog1", "glow01", "glow02", "glow03",
    "glow04", "glow05", "animglow01", "flare1", "flare2", "flare3", "flare4",
    "flare5", "lensflare", "sun_flare", "blueflare1", "redflare1", "yelflare1",
    "cof_flashspot", "flashlight_beam",
    # погода (rain.cpp, tri.cpp): капля, снежинка, круг на воде, брызги
    "hi_rain", "snowflake", "waterring", "wsplash_x",
    # трава (grass.cpp, env_grass_sprite)
    "cof_grass", "ruMpel/c2_ris", "ruMpel/c2_grankvist",
    # частицы (aurora/*.aur, particlesys.cpp)
    "ballsmoke", "blacksmoke", "bloodspray", "bubble", "cexplo", "cof_bloodgore",
    "cof_lov", "fexplo", "fire", "firesprite", "fittsprite", "flier_spit", "fog2",
    "muz8", "muzzleflash", "rjet1", "sparks", "splash_main", "tile", "tinyspit",
    "vomit", "xfireball3", "xflare3", "xspark3", "yelflare2",
]

# небо (gfx/env/<имя><сторона>.tga): rt bk lf ft up dn
SKIES = ["sorgard", "blue22", "black"]
SKY_SIDES = ["rt", "bk", "lf", "ft", "up", "dn"]

# сведения о спрайтах (сколько кадров, размер) — нужны частицам и траве
MANIFEST = {}

SPR_NORMAL, SPR_ADDITIVE, SPR_INDEXALPHA, SPR_ALPHTEST = 0, 1, 2, 3


def read_spr(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"IDSP":
        raise ValueError(f"{path}: не спрайт GoldSrc")
    (version, spr_type, tex_format, _radius, _w, _h, numframes, _beam,
     _sync) = struct.unpack_from("<iiifiiifi", data, 4)
    if version != 2:
        raise ValueError(f"{path}: версия {version}, нужна 2 (Half-Life)")
    pos = 4 + 36
    (ncolors,) = struct.unpack_from("<h", data, pos)
    pos += 2
    palette = [tuple(data[pos + i * 3: pos + i * 3 + 3]) for i in range(ncolors)]
    pos += ncolors * 3
    frames = []
    for _ in range(numframes):
        (group,) = struct.unpack_from("<i", data, pos)
        pos += 4
        count = 1
        if group != 0:  # группа кадров: число, интервалы, потом кадры
            (count,) = struct.unpack_from("<i", data, pos)
            pos += 4 + 4 * count
        for _ in range(count):
            _ox, _oy, w, h = struct.unpack_from("<iiii", data, pos)
            pos += 16
            idx = data[pos: pos + w * h]
            pos += w * h
            frames.append((w, h, idx))
    return tex_format, palette, frames, spr_type


def frame_image(tex_format, palette, w, h, idx):
    img = Image.new("RGBA", (w, h))
    px = []
    last = palette[255] if len(palette) > 255 else palette[-1]
    for i in idx:
        if tex_format == SPR_INDEXALPHA:
            px.append((*last, i))
        elif tex_format == SPR_ALPHTEST and i == 255:
            px.append((0, 0, 0, 0))
        else:
            px.append((*palette[i], 255))
    img.putdata(px)
    return img


def convert_spr(src, name):
    tex_format, palette, frames, spr_type = read_spr(src)
    w = max(f[0] for f in frames)
    h = max(f[1] for f in frames)
    n = len(frames)
    cols = 1
    while cols * cols < n:
        cols += 1
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGBA", (w * cols, h * rows), (0, 0, 0, 0))
    for i, (fw, fh, idx) in enumerate(frames):
        sheet.paste(frame_image(tex_format, palette, fw, fh, idx), ((i % cols) * w, (i // cols) * h))
    name = os.path.basename(name)
    out = f"{name}.png" if n == 1 else f"{name}_{cols}x{rows}.png"
    # аддитивные спрайты не нуждаются в альфе: чёрное = прозрачное при сложении
    if tex_format == SPR_ADDITIVE:
        sheet = sheet.convert("RGB")
    sheet.save(os.path.join(OUT, out))
    kind = {0: "normal", 1: "additive", 2: "indexalpha", 3: "alphatest"}.get(tex_format, "?")
    # как спрайт поворачивается к камере (spritegn.h): 0 vp_parallel_upright, 1 facing_upright,
    # 2 vp_parallel (как экран), 3 oriented (по углам энтити), 4 vp_parallel_oriented
    orient = {0: "vp_parallel_upright", 1: "facing_upright", 2: "vp_parallel", 3: "oriented",
              4: "vp_parallel_oriented"}.get(spr_type, "vp_parallel")
    MANIFEST[name] = {"file": out, "frames": n, "cols": cols, "rows": rows,
                      "width": w, "height": h, "format": kind, "type": orient}
    print(f"  {name}.spr -> {out}  ({n} кадр., {w}x{h}, {kind})")


def main():
    game = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_GAME
    mod = os.path.join(game, "cryoffear")
    if not os.path.isdir(mod):
        sys.exit(f"Не найдена папка игры: {mod}")
    os.makedirs(OUT, exist_ok=True)
    print("TGA:")
    for rel, out in TGA_FILES.items():
        img = Image.open(os.path.join(mod, rel))
        img.convert("RGBA" if out in TGA_RGBA else "RGB").save(os.path.join(OUT, out))
        print(f"  {rel} -> {out}  {img.size}")
    print("SPR:")
    # все спрайты игры (cryoffear/sprites и подпапки) + те, что CoF берёт из Half-Life
    names = list(SPRITES)
    spr_dir = os.path.join(mod, "sprites")
    for root, _dirs, files in os.walk(spr_dir):
        for f in files:
            if f.lower().endswith(".spr"):
                rel = os.path.relpath(os.path.join(root, f), spr_dir)[:-4].replace(os.sep, "/")
                if rel not in names and os.path.basename(rel) not in [os.path.basename(n) for n in names]:
                    names.append(rel)
    for name in names:
        # чего нет в моде, берётся из Half-Life (папка valve рядом)
        for base in (mod, os.path.join(game, "valve")):
            src = os.path.join(base, "sprites", name + ".spr")
            if os.path.isfile(src):
                convert_spr(src, name)
                break
        else:
            print(f"  {name}.spr — нет в игре, пропущен")
    with open(os.path.join(OUT, "sprites.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(MANIFEST, f, indent=1, sort_keys=True)
    print("Небо:")
    sky_out = os.path.join(os.path.dirname(OUT), "sky")
    os.makedirs(sky_out, exist_ok=True)
    env = os.path.join(mod, "gfx", "env")
    files = {f.lower(): f for f in os.listdir(env)}
    for sky in SKIES:
        for side in SKY_SIDES:
            src = os.path.join(env, files[f"{sky}{side}.tga"])
            Image.open(src).convert("RGB").save(os.path.join(sky_out, f"{sky}{side}.png"))
        print(f"  {sky}: 6 сторон")
    print("Частицы (aurora/*.aur):")
    aur_out = os.path.join(os.path.dirname(OUT), "aurora")
    os.makedirs(aur_out, exist_ok=True)
    n = 0
    for f in sorted(os.listdir(os.path.join(mod, "aurora"))):
        if f.lower().endswith(".aur"):
            # текст .aur внутри .json: Godot сам кладёт .json в собранную игру
            with open(os.path.join(mod, "aurora", f), encoding="latin-1") as src:
                text = src.read()
            with open(os.path.join(aur_out, f[:-4] + ".json"), "w", encoding="utf-8", newline="\n") as dst:
                json.dump({"source": "aurora/" + f, "text": text}, dst, ensure_ascii=False, indent=1)
            n += 1
    print(f"  скопировано {n}")
    print("Декали (gfx/decals):")
    extract_decals(mod)
    print("Модели и звуки:")
    extract_models_and_sounds(mod)


def parse_decalinfo(text):
    """Разбор decalinfo.txt как в gl_decals.cpp (LoadDecals): несколько имён групп подряд,
    потом { имя ширина высота overlay ... } — все эти группы получают один список.
    Комментарии // как в COM_ParseFile."""
    tokens = []
    for line in text.splitlines():
        line = line.split("//", 1)[0]
        tokens += line.replace("{", " { ").replace("}", " } ").split()
    groups = {}
    i = 0
    while i < len(tokens):
        names = []
        while i < len(tokens) and tokens[i] != "{":
            names.append(tokens[i])
            i += 1
        i += 1
        entries = []
        while i < len(tokens) and tokens[i] != "}":
            entries.append([tokens[i].lower(), float(tokens[i + 1]), float(tokens[i + 2]), float(tokens[i + 3])])
            i += 4
        i += 1
        for n in names:
            if entries:
                groups[n] = entries
    return groups


def extract_decals(mod):
    """Декали CoF: картинки «×2» (серый 128 = без изменений), как есть, только в PNG."""
    src = os.path.join(mod, "gfx", "decals")
    out = os.path.join(os.path.dirname(OUT), "decals")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith(".png"):
            os.remove(os.path.join(out, f))
    names = []
    for f in sorted(os.listdir(src)):
        if f.lower().endswith(".tga"):
            name = f[:-4].lower()
            Image.open(os.path.join(src, f)).convert("RGB").save(os.path.join(out, name + ".png"))
            names.append(name)
    with open(os.path.join(src, "decalinfo.txt"), encoding="latin-1") as fh:
        groups = parse_decalinfo(fh.read())
    # картинки, которых нет в decalinfo (в CoF их не вызывает ни один код) — своя группа
    # с именем картинки и размером 1 пиксель = 1 юнит, чтобы их можно было поставить вручную
    used = {e[0] for g in groups.values() for e in g}
    for name in names:
        if name not in used:
            w, h = Image.open(os.path.join(out, name + ".png")).size
            groups[name] = [[name, float(w), float(h), 0.2]]
    with open(os.path.join(out, "decals.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(groups, fh, indent=1)
    print(f"  картинок {len(names)}, групп {len(groups)}")

# Статичные модели GoldSrc (.mdl v10), которые нужны графике (капля dripper).
# Пишутся в graphics/cof/models/<имя>.obj + <имя>_<текстура>.png, оси переведены в Godot:
# GoldSrc x вперёд, y влево, z вверх → Godot (-y, z, -x), 1 юнит = 0.0254 м.
MODELS = ["models/props/blandat/drips.mdl"]
SOUNDS = ["sound/ambience/drip.wav"]
# искры env_spark (DoSpark, buttons.cpp) и взрыв env_explosion (TE_EXPLOSION, CL_TENT.C)
SOUNDS += [f"sound/buttons/spark{i}.wav" for i in range(1, 7)]
SOUNDS += [f"sound/weapons/explode{i}.wav" for i in range(3, 6)]
# обломки func_breakable (func_break.cpp, R_BreakModel в CL_TENT.C): в CoF есть только эти модели,
# остальных (металл, бетон, камень, плитка, компьютер, мясо) в игре нет — там только звук
GIB_MODELS = ["models/glassgibs.mdl", "models/woodgibs.mdl", "models/generic_gore.mdl",
              "models/debris/door1.mdl", "models/debris/door2.mdl", "models/debris/door3.mdl",
              "models/debris/c3_door2.mdl", "models/debris/sewer_bar_gib.mdl"]
# звук поломки (bust*) и удара куска (CL_TempEntPlaySound); bustflesh1 и bustceiling в CoF нет
SOUNDS += [f"sound/debris/{n}.wav" for n in ["bustglass1", "bustglass2", "bustcrate1", "bustcrate2",
           "bustmetal1", "bustmetal2", "bustflesh2", "bustconcrete1", "bustconcrete2"]]
SOUNDS += [f"sound/debris/{m}{i}.wav" for m in ["glass", "wood", "metal", "concrete"] for i in (1, 2, 3)]
SOUNDS += [f"sound/debris/flesh{i}.wav" for i in (1, 2, 3, 5, 6, 7)]
SOUNDS += ["sound/player/vocal/water_breathe.wav"]


def _quat_from_angles(a):
    import math
    sy, cy = math.sin(a[2] * 0.5), math.cos(a[2] * 0.5)
    sp, cp = math.sin(a[1] * 0.5), math.cos(a[1] * 0.5)
    sr, cr = math.sin(a[0] * 0.5), math.cos(a[0] * 0.5)
    return (sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy,
            cr * cp * sy - sr * sp * cy, cr * cp * cy + sr * sp * sy)


def _quat_matrix(q, pos):
    x, y, z, w = q
    return [[1 - 2 * y * y - 2 * z * z, 2 * x * y - 2 * w * z, 2 * x * z + 2 * w * y, pos[0]],
            [2 * x * y + 2 * w * z, 1 - 2 * x * x - 2 * z * z, 2 * y * z - 2 * w * x, pos[1]],
            [2 * x * z - 2 * w * y, 2 * y * z + 2 * w * x, 1 - 2 * x * x - 2 * y * y, pos[2]]]


def _mul(a, b):
    r = [[0.0] * 4 for _ in range(3)]
    for i in range(3):
        for j in range(4):
            r[i][j] = sum(a[i][k] * b[k][j] for k in range(3)) + (a[i][3] if j == 3 else 0.0)
    return r


def convert_mdl(path, out_dir, per_body=False):
    """per_body: каждая подмодель (body) — свой файл <имя>_<номер>.obj (обломки *gibs.mdl:
    движок берёт для каждого куска случайный body, R_BreakModel)."""
    with open(path, "rb") as f:
        d = f.read()
    if d[:4] != b"IDST" or struct.unpack_from("<i", d, 4)[0] != 10:
        raise ValueError(f"{path}: не модель GoldSrc v10")
    o = 4 + 4 + 64 + 4 + 15 * 4 + 4
    (numbones, boneindex, _nbc, _bci, _nhb, _hbi, _nseq, _seqi, _nsg, _sgi, numtextures, texindex,
     _tdi, numskinref, _nsf, skinindex, numbodyparts, bodypartindex) = struct.unpack_from("<18i", d, o)
    # кости в позе по умолчанию
    mats = []
    for b in range(numbones):
        bo = boneindex + b * 112
        parent = struct.unpack_from("<i", d, bo + 32)[0]
        val = struct.unpack_from("<6f", d, bo + 32 + 4 + 4 + 24)
        m = _quat_matrix(_quat_from_angles(val[3:6]), val[0:3])
        mats.append(_mul(mats[parent], m) if parent >= 0 else m)
    # текстуры: индексы 8 бит + палитра
    name = os.path.splitext(os.path.basename(path))[0]
    texnames = []
    for i in range(numtextures):
        tname, flags, w, h, idx = struct.unpack_from("<64siiii", d, texindex + i * 80)
        tname = tname.split(b"\0")[0].decode("latin-1").lower().rsplit(".", 1)[0]
        pix = d[idx: idx + w * h]
        pal = d[idx + w * h: idx + w * h + 768]
        img = Image.new("RGB", (w, h))
        img.putdata([tuple(pal[c * 3: c * 3 + 3]) for c in pix])
        out = f"{name}_{tname}.png"
        img.save(os.path.join(out_dir, out))
        texnames.append((out, w, h, flags))
    skins = struct.unpack_from(f"<{numskinref}h", d, skinindex)
    lines = [f"# {os.path.basename(path)} из Cry of Fear (extract_cof.py)"]
    vt_lines, f_lines, v_lines = [], [], []
    nv = 0
    nt = 0
    for bp in range(numbodyparts):
        _bpname, nummodels, _base, modelindex = struct.unpack_from("<64siii", d, bodypartindex + bp * 76)
        for mi in range(nummodels if per_body else (1 if nummodels else 0)):
            if per_body:
                vt_lines, f_lines, v_lines = [], [], []
                nv = 0
                nt = 0
            mo = modelindex + mi * 112
            (_mn, _t, _r, nummesh, meshindex, numverts, vertinfo, vertindex, _nn, _ni, _nidx,
             _ng, _gi) = struct.unpack_from("<64sifiiiiiiiiii", d, mo)
            vbone = d[vertinfo: vertinfo + numverts]
            base = nv
            for v in range(numverts):
                x, y, z = struct.unpack_from("<3f", d, vertindex + v * 12)
                m = mats[vbone[v]]
                wx = m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3]
                wy = m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3]
                wz = m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3]
                v_lines.append(f"v {-wy * 0.0254:.6f} {wz * 0.0254:.6f} {-wx * 0.0254:.6f}")
                nv += 1
            for me in range(nummesh):
                numtris, triindex, skinref, _numnorms, _normindex = struct.unpack_from("<5i", d, meshindex + me * 20)
                tex = texnames[skins[skinref]]
                f_lines.append(f"usemtl {tex[0][:-4]}")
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
                        vi, _ni2, s_, t_ = struct.unpack_from("<4h", d, pos)
                        pos += 8
                        vt_lines.append(f"vt {s_ / tex[1]:.6f} {1.0 - t_ / tex[2]:.6f}")
                        nt += 1
                        vs.append((base + vi + 1, nt))
                    for k in range(2, cnt):
                        if fan:
                            tri = (vs[0], vs[k - 1], vs[k])
                        elif k % 2 == 0:
                            tri = (vs[k - 2], vs[k - 1], vs[k])
                        else:
                            tri = (vs[k - 1], vs[k - 2], vs[k])
                        # GoldSrc рисует по часовой (glCullFace FRONT) — разворачиваем для Godot
                        tri = (tri[0], tri[2], tri[1])
                        f_lines.append("f " + " ".join(f"{a}/{b}" for a, b in tri))
            if per_body and not f_lines:
                continue  # пустая часть (у glassgibs последняя) — файла нет
            if per_body:
                body = f"{name}_{mi}"
                with open(os.path.join(out_dir, body + ".obj"), "w", encoding="utf-8", newline="\n") as f:
                    f.write("\n".join(lines + v_lines + vt_lines + f_lines) + "\n")
                print(f"  {path} -> {body}.obj ({nv} вершин)")
    if per_body:
        return
    with open(os.path.join(out_dir, name + ".obj"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines + v_lines + vt_lines + f_lines) + "\n")
    print(f"  {path} -> {name}.obj ({nv} вершин), текстуры: {', '.join(t[0] for t in texnames)}")


def extract_models_and_sounds(mod):
    out = os.path.join(os.path.dirname(OUT), "models")
    os.makedirs(out, exist_ok=True)
    for rel in MODELS:
        convert_mdl(os.path.join(mod, rel), out)
    gibs = os.path.join(out, "gibs")
    os.makedirs(gibs, exist_ok=True)
    for rel in GIB_MODELS:
        convert_mdl(os.path.join(mod, rel), gibs, per_body=True)
    snd = os.path.join(os.path.dirname(OUT), "sounds")
    os.makedirs(snd, exist_ok=True)
    for rel in SOUNDS:
        shutil.copyfile(os.path.join(mod, rel), os.path.join(snd, os.path.basename(rel)))
        print(f"  {rel}")


if __name__ == "__main__":
    main()
