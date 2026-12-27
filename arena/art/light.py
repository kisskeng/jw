"""Turns baked light_<n>.npy into light_<n>.webp for the app. Usage: light.py BAKEDIR ASSETDIR"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

RANGE = 3.0


def smooth(a, radius=3, near=2.0, alike=.055):
    """Takes the grain out of the baked light but keeps the edges of shadows. a: square root of light, 0..1."""
    total, weight = np.zeros_like(a), np.zeros(a.shape[:2] + (1,), "f4")
    guide = sum(np.roll(a, (y, x), (0, 1)) for y in (-1, 0, 1) for x in (-1, 0, 1)) / 9
    filled = a.sum(-1, keepdims=True) > 0
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            b, g = np.roll(a, (y, x), (0, 1)), np.roll(guide, (y, x), (0, 1))
            w = np.exp(-(x * x + y * y) / (2 * near * near) - ((g - guide) ** 2).sum(-1, keepdims=True) / (2 * alike * alike)) * np.roll(filled, (y, x), (0, 1))
            total += b * w
            weight += w
    return np.where(filled, total / np.maximum(weight, 1e-6), 0)


def convert(f):
    a = np.load(f).astype("f4")
    # what is brighter than the range keeps its colour
    peak = a.max(-1, keepdims=True)
    a = np.where(peak > RANGE, a * RANGE / np.maximum(peak, 1e-6), a)
    im = Image.fromarray((smooth(np.sqrt(np.clip(a / RANGE, 0, 1))) * 255 + .5).astype("u1"))
    out = Path(sys.argv[2], f.stem + ".webp")
    im.save(out, quality=94, method=6)
    print(f.stem, out.stat().st_size)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(convert, sorted(Path(sys.argv[1]).glob("light_*.npy"))))
