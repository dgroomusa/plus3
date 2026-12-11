#!/usr/bin/env python3
"""Xing lead image: take the lettering off the misty-forest photo and put the Xing mark in
the middle. Needs Pillow and numpy. Run:  python3 tools/xing-lead.py
Reads images/work/xing/b03.jpg, writes images/work/xing/lead.jpg.
"""
import os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images/work/xing")
im = Image.open(f"{D}/b03.jpg").convert("RGB")
W, H = im.size

# ---- 1. find the lettering: only the thin letter strokes themselves, so the mist between them is kept
box = (int(W * 0.15), int(H * 0.36), int(W * 0.86), int(H * 0.72))
reg = im.crop(box)
lumi = reg.convert("L")
lum = np.asarray(lumi, dtype=np.int16)
m = lum > 170                                           # the white manifesto lettering
# the small grey "XING" signature under it is much dimmer: find it against its own surroundings
sx0, sy0, sx1, sy1 = int(W * 0.755) - box[0], int(H * 0.655) - box[1], int(W * 0.83) - box[0], int(H * 0.70) - box[1]
sig = reg.crop((sx0, sy0, sx1, sy1)).convert("L")
sbg = np.asarray(sig.filter(ImageFilter.MedianFilter(31)), dtype=np.int16)
m[sy0:sy1, sx0:sx1] |= (np.asarray(sig, dtype=np.int16) - sbg) > 8
m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(15))) > 0   # cover the soft edges

# ---- 2. fill each stroke from the mist right beside it. Worked out coarse to fine, so even the
#         thick strokes settle fully and keep none of the white they started with.
def settle(a, m, rounds):
    for _ in range(rounds):
        p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
        a[m] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[m]
    return a
def fill(a, m):
    h, w = m.shape
    if min(h, w) > 48 and m.any():
        h2, w2 = h // 2 * 2, w // 2 * 2
        blocks = lambda x: x[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2, *x.shape[2:])
        keep = (~m).astype(np.float32)[..., None]
        num = blocks(a * keep).sum(axis=(1, 3)); den = blocks(keep).sum(axis=(1, 3))
        small = np.where(den > 0, num / np.maximum(den, 1), 0).astype(np.float32)
        small = fill(small, den[..., 0] == 0)
        up = np.repeat(np.repeat(small, 2, axis=0), 2, axis=1)
        up = np.pad(up, ((0, h - h2), (0, w - w2), (0, 0)), mode="edge")
        a[m] = up[m]
    return settle(a, m, 80)
a = fill(np.asarray(reg, dtype=np.float32).copy(), m)
# match the photo's fine grain so the filled strokes don't look airbrushed
away = ~(np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(25))) > 0)
grain = np.asarray(reg, dtype=np.float32) - np.asarray(reg.filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)
sigma = float(grain[away].std()) if away.any() else 1.0
noise = np.random.default_rng(3).normal(0, sigma, a.shape[:2])[..., None]
a[m] = a[m] + np.repeat(noise, 3, axis=2)[m]
out = im.copy()
out.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), box[:2])

# ---- 3. the Xing mark, redrawn sharp: mint rounded diamond, dark X and dot
MINT, DARK = (0, 254, 183), (38, 49, 51)
size = int(W * 0.085)            # mark width on the photo
S = 8                            # draw 8x and scale down for clean edges
u = size * S / 610.0             # the mark was measured on a 610-unit diamond
side = int(489 * u)                 # square that, once rounded and turned 45 degrees, is 610 units across
sq = Image.new("L", (side, side), 0)
ImageDraw.Draw(sq).rounded_rectangle((0, 0, side - 1, side - 1), radius=int(98 * u), fill=255)
diamond = sq.rotate(45, expand=True, resample=Image.BICUBIC)
c = diamond.width / 2
layer = Image.new("RGB", diamond.size, MINT)
d = ImageDraw.Draw(layer)
P = lambda x, y: (c + x * u, c + y * u)
d.polygon([P(-128, -132), P(-70, -132), P(140, 133), P(82, 133)], fill=DARK)   # one arm of the X
d.polygon([P(128, -132), P(70, -132), P(-140, 133), P(-82, 133)], fill=DARK)   # the other
r = 17 * u
d.ellipse((c + 255 * u - r, c + 6 * u - r, c + 255 * u + r, c + 6 * u + r), fill=DARK)  # the dot
final = (diamond.width // S, diamond.height // S)
layer = layer.resize(final, Image.LANCZOS); alpha = diamond.resize(final, Image.LANCZOS)
out.paste(layer, ((W - final[0]) // 2, (H - final[1]) // 2), alpha)

out.save(f"{D}/lead.jpg", quality=88)
print("lead.jpg", out.size, "lettering pixels filled:", int(m.sum()), "grain", round(sigma, 2))
