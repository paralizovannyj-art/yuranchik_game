"""Картинки декалей (следы пуль, кровь) для системы декалей как в Cry of Fear.

Формат как у декалей CoF (gl_decals.cpp): картинка умножает стену «×2»
(GL_DST_COLOR, GL_SRC_COLOR): серый 128 ничего не меняет, темнее — затемняет,
светлее — осветляет. Поэтому фон картинки — ровно серый 128, без прозрачности.

Картинки рисуются здесь с нуля (шум + формы), а не берутся из игры.
Запуск из папки проекта:  python graphics/cof/make_decals.py
Пишет graphics/cof/decals/*.png и decals.json (группы и размеры).
Размеры групп — в юнитах GoldSrc (1 юнит = 2.54 см), как в decalinfo.txt CoF:
след пули 6×6, кровь 40×40 и 28×28, лужа крови мёртвого 128×128.
"""
import json
import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decals")
GRAY = 128.0 / 255.0


def noise(n: int, rng: np.random.Generator, octaves: int = 5) -> np.ndarray:
	"""Плавный шум 0..1 из нескольких слоёв (без швов не нужно — декаль не тайлится)."""
	acc = np.zeros((n, n))
	amp = 1.0
	total = 0.0
	for o in range(octaves):
		k = 2 ** (o + 2)
		g = rng.random((k + 1, k + 1))
		img = Image.fromarray((g * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)
		acc += np.asarray(img).astype(float) / 255.0 * amp
		total += amp
		amp *= 0.5
	return acc / total


def grid(n: int):
	y, x = np.mgrid[0:n, 0:n].astype(float)
	x = (x + 0.5) / n * 2 - 1
	y = (y + 0.5) / n * 2 - 1
	return x, y, np.sqrt(x * x + y * y), np.arctan2(y, x)


def smooth(e0: float, e1: float, v: np.ndarray) -> np.ndarray:
	t = np.clip((v - e0) / (e1 - e0), 0, 1)
	return t * t * (3 - 2 * t)


def save(name: str, rgb: np.ndarray) -> None:
	# края — строго серые, чтобы на стене не было рамки
	n = rgb.shape[0]
	x, y, r, _ = grid(n)
	edge = smooth(0.92, 1.0, np.maximum(np.abs(x), np.abs(y)))[..., None]
	rgb = rgb * (1 - edge) + GRAY * edge
	Image.fromarray(np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, name + ".png"))


def bullet_hole(seed: int) -> np.ndarray:
	"""След пули: чёрная дырка, вокруг сбитая краска и трещины, светлый скол по краю."""
	n = 64
	rng = np.random.default_rng(seed)
	x, y, r, a = grid(n)
	nz = noise(n, rng)
	wob = 1 + 0.25 * (np.sin(a * rng.integers(3, 7) + rng.random() * 6) * 0.5 + nz - 0.5)
	hole_r = 0.16 + 0.05 * rng.random()
	chip_r = 0.30 + 0.08 * rng.random()
	v = np.full((n, n), GRAY)
	# скол краски: светлее основы
	chip = 1 - smooth(chip_r * 0.8, chip_r, r / wob)
	v = v + chip * (0.03 + 0.05 * nz)
	# пыль/копоть вокруг дырки
	soot = 1 - smooth(hole_r, chip_r * 0.9, r / wob)
	v = v - soot * (0.14 + 0.08 * nz)
	# трещины-лучи
	rays = np.zeros((n, n))
	for _ in range(rng.integers(4, 8)):
		ang = rng.random() * np.pi * 2
		length = 0.45 + rng.random() * 0.4
		d = np.abs(np.sin(a - ang)) * r
		on = (np.cos(a - ang) > 0) & (r < length)
		rays = np.maximum(rays, on * (1 - smooth(0.0, 0.035, d)) * (1 - r / length))
	v = v - rays * 0.22
	# сама дырка
	hole = 1 - smooth(hole_r * 0.7, hole_r, r / wob)
	v = v * (1 - hole) + 0.06 * hole
	return np.repeat(v[..., None], 3, axis=2)


def blood_color(depth: np.ndarray) -> np.ndarray:
	"""Кровь в формате «×2»: стена × 2 × цвет. depth 0 — нет крови, 1 — густая."""
	thick = np.array([0.24, 0.018, 0.016])  # густая: тёмно-красная, почти чёрная
	thin = np.array([0.42, 0.20, 0.19])     # тонкий слой: темнит и слегка красит
	d = depth[..., None]
	c = thin + (thick - thin) * np.clip(d * 1.4 - 0.2, 0, 1)
	return GRAY * (1 - np.clip(d * 3, 0, 1)) + c * np.clip(d * 3, 0, 1)


def blood_splat(seed: int, n: int = 256, drops: int = 18, streaks: int = 6, pool: bool = False) -> np.ndarray:
	"""Брызги крови: неровное пятно, капли вокруг, вытянутые следы от центра."""
	rng = np.random.default_rng(seed)
	x, y, r, a = grid(n)
	nz = noise(n, rng)
	nz2 = noise(n, rng, 3)
	base_r = (0.55 if pool else 0.32) + 0.08 * rng.random()
	shape = base_r * (1 + 0.35 * (nz - 0.5) * 2 + 0.15 * np.sin(a * rng.integers(3, 6) + rng.random() * 6))
	m = 1 - smooth(shape * 0.92, shape, r)
	for _ in range(0 if pool else streaks):
		ang = rng.random() * np.pi * 2
		length = base_r + 0.25 + rng.random() * 0.35
		width = 0.012 + rng.random() * 0.025
		d = np.abs(np.sin(a - ang)) * r
		on = (np.cos(a - ang) > 0) & (r < length)
		taper = width * (1 - r / length)
		m = np.maximum(m, on * (1 - smooth(taper * 0.6, taper + 1e-4, d)))
	for _ in range(drops if not pool else drops // 3):
		ang = rng.random() * np.pi * 2
		dist = base_r + rng.random() * (0.85 - base_r)
		cx, cy = np.cos(ang) * dist, np.sin(ang) * dist
		rr = 0.012 + rng.random() * 0.035 * (1 - dist)
		dd = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
		m = np.maximum(m, 1 - smooth(rr * 0.7, rr, dd))
	# густота: в середине и по краю пятна гуще (засохший край), с шумом
	depth = m * (0.35 + 0.65 * nz2 ** 1.5)
	# засохший край пятна темнее середины
	rim = m * (1 - smooth(0.0, 0.08, shape - r)) * (r < shape) * 0.35
	depth = np.clip(depth + rim, 0, 1)
	return blood_color(depth)


def main() -> None:
	os.makedirs(OUT, exist_ok=True)
	for i in range(1, 6):
		save(f"shot{i}", bullet_hole(100 + i))
	for i in range(1, 7):
		save(f"blood{i}", blood_splat(200 + i))
	for i in range(1, 4):
		save(f"bloodpool{i}", blood_splat(300 + i, pool=True))
	# Группы и размеры — по decalinfo.txt CoF (размер полный, в юнитах; overlay —
	# насколько близко новая декаль того же размера заменяет старую).
	blood = [f"blood{i}" for i in range(1, 7)]
	groups = {
		"shot": [[f"shot{i}", 6, 6, 0.5] for i in range(1, 6)],
		"redblood": [[b, 40, 40, 0.2] for b in blood] + [[b, 28, 28, 0.2] for b in blood],
		"bloodofdead": [[f"bloodpool{i}", 128, 128, 0.2] for i in range(1, 4)],
	}
	with open(os.path.join(OUT, "decals.json"), "w", encoding="utf-8", newline="\n") as f:
		json.dump(groups, f, ensure_ascii=False, indent=1)
	print("готово:", sorted(os.listdir(OUT)))


if __name__ == "__main__":
	main()
