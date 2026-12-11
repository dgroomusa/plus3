#!/usr/bin/env python3
"""Prepare the Altra boards: trim the white border off each one and cut out the pieces the
page rebuilds with live type (the two shoes, the x-ray). Needs Pillow. Run once:
    python3 tools/altra-prep.py
"""
import os, sys
from PIL import Image, ImageChops, ImageFilter
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images/work/altra")

def trim(im):
    # bounding box of everything that isn't (near) white
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 10 else 0)
    box = diff.getbbox()
    return im.crop((box[0] + 1, box[1] + 1, box[2] - 1, box[3] - 1))  # 1px in, to lose the soft edge

for i in range(1, 20):
    im = Image.open(f"{D}/b{i:02d}.jpg").convert("RGB")
    c = trim(im)
    c.save(f"{D}/c{i:02d}.jpg", quality=90)
    print(f"c{i:02d}", c.size)

def cut(src, box, name, up=2):
    c = Image.open(f"{D}/{src}").convert("RGB").crop(box)
    if up > 1:  # flat vector art takes a 2x enlargement well; sharpen lightly afterwards
        c = c.resize((c.width * up, c.height * up), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    c.save(f"{D}/{name}", quality=90); print(name, c.size)

cut("b07.jpg", (150, 170, 870, 520), "shoe-superior.jpg")
cut("b08.jpg", (150, 170, 870, 520), "shoe-lonepeak.jpg")
cut("b14.jpg", (23, 23, 850, 703), "xray.jpg", up=1)

# colours used by the live blocks, sampled from the boards
px = Image.open(f"{D}/b05.jpg").convert("RGB")
for name, xy in [("panel", (100, 100)), ("grad-left", (200, 420)), ("grad-right", (460, 420)), ("400", (760, 310)), ("278", (900, 310)), ("1377", (1040, 310)), ("432", (760, 450)), ("429", (900, 450)), ("428", (1040, 450))]:
    print(name, "#%02x%02x%02x" % px.getpixel(xy))
px = Image.open(f"{D}/b04.jpg").convert("RGB")
print("why-left", "#%02x%02x%02x" % px.getpixel((40, 360)), "why-right", "#%02x%02x%02x" % px.getpixel((1250, 360)))
px = Image.open(f"{D}/b14.jpg").convert("RGB")
print("tech-left", "#%02x%02x%02x" % px.getpixel((40, 650)), "tech-mid", "#%02x%02x%02x" % px.getpixel((700, 650)), "tech-right", "#%02x%02x%02x" % px.getpixel((1250, 650)))
px = Image.open(f"{D}/b07.jpg").convert("RGB")
print("shoe-panel", "#%02x%02x%02x" % px.getpixel((100, 100)), "name-green", "#%02x%02x%02x" % px.getpixel((940, 180)))
