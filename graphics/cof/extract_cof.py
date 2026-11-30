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
}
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
    (version, _type, tex_format, _radius, _w, _h, numframes, _beam,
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
    return tex_format, palette, frames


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
    tex_format, palette, frames = read_spr(src)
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
    MANIFEST[name] = {"file": out, "frames": n, "cols": cols, "rows": rows,
                      "width": w, "height": h, "format": kind}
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
        img.convert("RGB").save(os.path.join(OUT, out))
        print(f"  {rel} -> {out}  {img.size}")
    print("SPR:")
    for name in SPRITES:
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


if __name__ == "__main__":
    main()
