"""Карты рельефа и блеска «как в Cry of Fear» для текстур наших локаций.

В Cry of Fear у текстуры стены есть пара в gfx/bumpmaps/: <имя>.tga — карта нормалей
(рельеф: трещины, швы, кирпичи), <имя>_glosshi.tga — карта блеска (где блестит сильнее).
Свои карты CoF делал только для своих текстур, поэтому для наших — делаем похожие сами
из самой картинки: тёмные щели = углубления, светлое = выпуклое и блестит сильнее.

Силу подобрали по картам CoF (замер 2026-11-30 по 12 картам c2_*):
  - наклон нормали: 90 % пикселей отклоняются не больше чем на ~0.35 (у CoF 0.1–0.65);
  - блеск: в среднем ~140 из 255, светлые места до ~220.

Запуск из папки проекта:  python graphics/cof/make_bumpmaps.py
Рядом с каждой картинкой locations/<место>/textures/<имя>.png появятся
<имя>_n.png (рельеф) и, если поверхность не матовая, <имя>_g.png (блеск).
Узел CofSurfaces (cof_surfaces.gd) находит их по имени сам.
"""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOCATIONS = ["apartment", "east_bridge"]

# Не трогаем: светящееся, стекло, экраны, лампы, чистый чёрный
SKIP = ("glow", "glass", "emission", "lamp_", "screen", "gc_black", "eb_white")
# Блестит только то, что блестит в жизни: металл, пластик, краска, лак, лёд, мокрый асфальт.
# В самой CoF карта блеска есть лишь у ~1/5 текстур (197 из 1021) — у металла, плитки,
# асфальта. Обои, штукатурка, бетон, ткань, дерево, трава — матовые (только рельеф).
# Решение автора 2026-11-30: блеск на обоях выглядел «как будто стены маслом обмазали».
# Число — сила блеска (1 — как в картах CoF).
GLOSSY = {
	# квартира
	"rd_metal": 1.0, "radiator": 0.6, "gc_plastic": 0.7, "rw_pvc": 0.5, "rd_paint": 0.4,
	"ap_door_white": 0.4, "ap_trim": 0.3, "ap_laminate": 0.3, "yr_laminate": 0.3,
	# восточный мост
	"metal": 1.0, "eb_container": 0.6, "eb_tank": 0.6, "eb_coach": 0.6, "eb_gondola": 0.5,
	"eb_cabinet": 0.5, "eb_booth": 0.5, "garage_doors": 0.5, "door": 0.5, "kiosk": 0.4,
	"eb_corrugated": 0.6, "eb_girder": 0.5, "eb_lattice": 0.5, "eb_mesh": 0.5,
	"eb_blue_paint": 0.5, "eb_ice": 1.3, "eb_road": 0.4, "snow": 0.3,
}

TARGET_TILT = 0.22   # 90-й процентиль наклона нормали, как у стен CoF (c2_baswall1 — 0.22)
GLOSS_MEAN = 140.0   # средний блеск, как у CoF


def blur(a: np.ndarray, r: int) -> np.ndarray:
	"""Размытие квадратом радиуса r с заворотом краёв (текстуры тайлятся)."""
	if r <= 0:
		return a
	out = a.copy()
	for axis in (0, 1):
		acc = np.zeros_like(out)
		for d in range(-r, r + 1):
			acc += np.roll(out, d, axis=axis)
		out = acc / (2 * r + 1)
	return out


def make(path: str) -> str:
	img = Image.open(path).convert("RGBA")
	a = np.asarray(img).astype(np.float64) / 255.0
	lum = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
	h, w = lum.shape
	# высота: мелкие детали картинки; крупные пятна запечённого света убираем
	big = max(2, min(h, w) // 16)
	height = blur(lum, 1) - blur(lum, big)
	dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
	dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
	g = np.sqrt(dx * dx + dy * dy)
	p90 = float(np.percentile(g, 90))
	if p90 < 1e-6:
		return "плоская — пропуск"
	# сила: чтобы 90 % наклонов были ~TARGET_TILT
	t = TARGET_TILT / np.sqrt(max(1.0 - TARGET_TILT ** 2, 1e-6))
	k = t / p90
	# нормаль в стиле OpenGL (зелёный — вверх по картинке), как ждёт Godot
	nx = -dx * k
	ny = dy * k
	nz = np.ones_like(nx)
	ln = np.sqrt(nx * nx + ny * ny + nz * nz)
	n = np.stack([nx / ln, ny / ln, nz / ln], axis=-1)
	rgb = np.clip((n * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)
	base = os.path.splitext(path)[0]
	Image.fromarray(rgb, "RGB").save(base + "_n.png")
	name = os.path.basename(base)
	if name not in GLOSSY:
		for gpath in (base + "_g.png", base + "_g.png.import"):
			if os.path.exists(gpath):
				os.remove(gpath)
		return "рельеф (матовая)"
	# блеск: светлое блестит, тёмные щели и грязь — нет
	lo, hi = np.percentile(lum, 5), np.percentile(lum, 97)
	s = np.clip((lum - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
	s = s ** 1.3
	scale = GLOSSY[name]
	gl = s * (GLOSS_MEAN / max(float(s.mean()) * 255.0, 1.0)) * 255.0 * scale
	# прозрачное (вырезки) не блестит
	gl *= a[..., 3]
	Image.fromarray(np.clip(gl + 0.5, 0, 255).astype(np.uint8), "L").save(base + "_g.png")
	return f"рельеф + блеск x{scale}"


def main() -> None:
	only = sys.argv[1:]
	for loc in LOCATIONS:
		d = os.path.join(ROOT, "locations", loc, "textures")
		for f in sorted(os.listdir(d)):
			if not f.lower().endswith(".png") or f.endswith("_n.png") or f.endswith("_g.png"):
				continue
			if any(s in f for s in SKIP):
				continue
			if only and not any(o in f for o in only):
				continue
			print(f"{loc}/{f}: {make(os.path.join(d, f))}")


if __name__ == "__main__":
	main()
