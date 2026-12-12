#!/usr/bin/env python3
"""Altra work card: take the logo off the trail photo, fill the gap from the photo around it,
and put the logo back smaller. Needs Pillow and numpy. Run once on the original card image:
    python3 tools/altra-tile.py <original.jpg> <scale>
Writes images/work/altra.jpg.
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
im = Image.open(sys.argv[1]).convert("RGB"); SCALE = float(sys.argv[2]); W, H = im.size
box = (int(W * .3), int(H * .40), int(W * .7), int(H * .60))     # the logo sits in the middle of the card
reg = im.crop(box); a0 = np.asarray(reg, dtype=np.float32)
lum = a0.mean(axis=2); sat = a0.max(axis=2) - a0.min(axis=2)
core = (lum > 225) & (sat < 22)                                   # the pure white logo
ys, xs = np.where(core); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
print("logo box in crop", x0, x1, y0, y1)
near = np.asarray(Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))) > 0
inside = near                                                     # only the logo and its soft edge
m = np.asarray(Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 0
# the small grey registered mark beside the logo: dimmer, so it is picked out by position
rx0, ry0, rx1, ry1 = 912 - box[0], 348 - box[1], 936 - box[0], 372 - box[1]
reg_mark = np.zeros_like(core); reg_mark[ry0:ry1, rx0:rx1] = True
m |= reg_mark; x1 = max(x1, rx1); y0 = min(y0, ry0)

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
    return settle(a, m, 60)
a = fill(a0.copy(), m)
# give the filled strokes the photo's own grain
away = ~(np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(25))) > 0)
grain = a0 - np.asarray(reg.filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)
rng = np.random.default_rng(5)
noise = np.asarray(Image.fromarray((rng.normal(0, 1, m.shape) * 40 + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)), dtype=np.float32) / 40 - 3.2
noise *= float(grain[away].std()) / max(float(noise.std()), 1e-6) * 0.6
a[m] += noise[..., None][m].reshape(-1, 1)
out = im.copy(); out.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), box[:2])

# the logo as a soft white shape, redrawn smaller around the same centre
alpha = np.maximum(np.clip((lum - 150) / (238 - 150), 0, 1) * inside, np.clip((lum - 120) / (175 - 120), 0, 1) * reg_mark * .75)
A = Image.fromarray((alpha * 255).astype(np.uint8)).crop((x0 - 4, y0 - 4, x1 + 5, y1 + 5))
A = A.resize((round(A.width * SCALE), round(A.height * SCALE)), Image.LANCZOS)
cx, cy = box[0] + (x0 + x1) / 2, box[1] + (y0 + y1) / 2
out.paste(Image.new("RGB", A.size, (255, 255, 255)), (round(cx - A.width / 2), round(cy - A.height / 2)), A)
out.save(os.path.join(ROOT, "images/work/altra.jpg"), quality=90)
print("altra.jpg", out.size, "logo", A.size)
