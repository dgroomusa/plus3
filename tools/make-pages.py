#!/usr/bin/env python3
"""Build every project page in work/ from the PROJECTS list below.

Run from anywhere:  python3 tools/make-pages.py

THE LAYOUT RULES (applied by this script, so every project page is the same):

  1. Head      Title, then four facts: Client, Discipline, Scope, Touchpoints.
  2. Lead      The first image always runs edge to edge. No title screens. Pick a wide image
               (or set lead_pos to crop a taller one to a wide frame). A collection page can
               use a hero instead. With hero=dict(image=..., label=..., pos=...) it is one
               artwork cropped wide with a small label on it; add color=... to print the artwork
               in black on that colour, and zoom=... with origin=... to move in on one detail. If that image file is missing it
               falls back to the band hero (word, tiles, cols): a field of the page's images
               in black and white crossed by a colour band carrying one word.
  3. Intro     Live text right after the lead image: Project on the left, Description on
               the right. Never a picture of text. A blank line in the text starts a new paragraph.
               The description shows five lines at most; longer text gets a "More +" control.
  4. Body      Every other image sits inside the page margins at full width.
               "half" puts two images side by side; use it in pairs.
               Squarish and tall images (page-length screenshots) are narrowed automatically
               to the description column so they don't take over the page.
  5. Close     The last image runs edge to edge when it is a wide image.
  6. Captions  Every image gets a number; a short label is optional.

Each image is (file, caption, alt) with an optional fourth item: "half", "third", "quarter"
(four across), "wide" (two thirds of a row, as tall as a square "third" beside it; give it an
image about twice as wide as it is tall), "third" (three
across, for lower-resolution boards that must stay small to stay sharp) or "bleed:50% 40%"
(force edge to edge, cropped wide around that focus point).
A project can also mix in live blocks built from real text instead of pictures of text:
chapter(), statement(), panel(), note(), swatches(), feature(), stats(), mosaic(). They are defined below.
A project can set lead_pos (e.g. "50% 68%") to crop its lead image to a wide frame around
that focus point, and accent (a colour) to tint the labels of its live blocks. The project number comes from its tile on work.html.
"""
import os, re, subprocess, html, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = "97"  # bump when styles.css changes so browsers fetch the new copy

E = html.escape
def chapter(label):
    """A small section marker inside a project page."""
    return ("@html", f'      <p class="chapter label">{E(label)}</p>')
def statement(label, text):
    """Live text across the page: a manifesto, a tagline, a brand line. Give text as one string for a single large
    line, or as a list of parts to set it on the grid: each part is a string or (string, columns), numbered in
    order and laid out on three columns under hairline rules."""
    if isinstance(text, str):
        return ("@html", f'      <div class="statement"><span class="label">{E(label)}</span><p>{E(text)}</p></div>')
    parts = [t if isinstance(t, tuple) else (t, 1) for t in text]
    cells = "".join(f'<p{f" class=\"span{n}\"" if n > 1 else ""}><span class="label">{k:02d}</span>{E(t)}</p>' for k, (t, n) in enumerate(parts, 1))
    return ("@html", f'      <div class="statement set"><span class="label">{E(label)}</span><div class="statement-cells">{cells}</div></div>')
def panel(label, text, background, caption, ink="#fff", span="third"):
    """A board rebuilt as live text on its own colour. It takes a number and a caption like an image."""
    return ("@panel", label, text, background, caption, ink, span)
def note(label, text, span="third"):
    """A short piece of live text that sits in the grid beside images."""
    return ("@html", f'      <div class="note {span}"><span class="label">{E(label)}</span><p>{E(text)}</p></div>')
def swatches(lead, others):
    """Colour palette as live circles. lead and others are (name, css colour)."""
    dot = lambda n, c, cls="": f'<div class="swatch{cls}"><i style="background:{c}"></i><span class="label">{E(n)}</span></div>'
    return ("@html", f'      <div class="swatches">\n        {dot(lead[0], lead[1], " lead")}\n        <div class="swatch-grid">' + "".join(dot(n, c) for n, c in others) + '</div>\n      </div>')
def palette(*rows):
    """Colour palette as live bands. Each row is (label, [hex, ...]) or (label, [(hex, weight), ...]); the first row is the tall one."""
    def ink(h):
        r, g, b = (int(h[i:i+2], 16) for i in (1, 3, 5))
        return "#0d0d0d" if (r * 299 + g * 587 + b * 114) / 1000 > 150 else "#ffffff"
    out = []
    for k, (label, cols) in enumerate(rows):
        cols = [(c if isinstance(c, tuple) else (c, 1)) + ("",) for c in cols]   # (hex, weight, optional name)
        bars = "".join(f'<i style="background:{c[0]}; color:{ink(c[0])}; flex-grow:{c[1]}" data-hex="{c[0].upper()}"><span>{"<b>" + E(c[2]) + "</b>" if c[2] else ""}{c[0].upper()}</span></i>' for c in cols)
        solo = " solo" if k == 1 and len(rows) == 2 else ""   # a lone second row runs the full width
        out.append(f'<div class="palette-row{" lead" if k == 0 else ""}{solo}"><span class="label">{E(label)}</span><div class="palette-bars">{bars}</div></div>')
    return ("@html", '      <div class="palette">\n        ' + "\n        ".join(out) + '\n      </div>')
def mark(background, first, second, label):
    """A colour tile for mosaic(): two small squares meeting at a corner, which take turns to light up."""
    return f'<div class="mark" role="img" aria-label="{E(label)}" style="background:{background}"><i style="background:{first}"></i><i style="background:{second}"></i></div>'
def strip(label, *items):
    """A row of small pictures that scrolls sideways; each opens large in a pop-up viewer (project.js).
    Each item is (file without extension, alt): it needs file.jpg, the large picture, and file-t.jpg, a thumbnail 360 px tall."""
    lis = []
    for f, alt in items:
        w, h = size(os.path.join(ROOT, "images/work", f + ".jpg"))
        tw, th = size(os.path.join(ROOT, "images/work", f + "-t.jpg"))
        vf = int(os.path.getmtime(os.path.join(ROOT, "images/work", f + ".jpg"))); vt = int(os.path.getmtime(os.path.join(ROOT, "images/work", f + "-t.jpg")))
        lis.append(f'<li><button type="button" data-full="../images/work/{f}.jpg?v={vf}" data-w="{w}" data-h="{h}" data-alt="{E(alt)}" aria-label="Enlarge: {E(alt)}"><img src="../images/work/{f}-t.jpg?v={vt}" alt="" width="{tw}" height="{th}" loading="lazy"></button></li>')
    return ("@html", f'''      <div class="strip" data-lightbox>
        <ul>
          ''' + "\n          ".join(lis) + f'''
        </ul>
        <p class="label">{E(label)}</p>
      </div>''')
def boxes(label, n, items):
    """A row of examples, each set inside a pale box with an even margin. n is the number per row on wide screens."""
    cells = []
    for f, alt in items:
        w, h = size(os.path.join(ROOT, "images/work", f.split("?")[0]))
        cells.append(f'<li><img src="../images/work/{f}" alt="{E(alt)}" width="{w}" height="{h}" loading="lazy"></li>')
    return ("@html", f'      <div class="boxes"><ul style="--n:{n}">' + "".join(cells) + f'</ul><p class="label">{E(label)}</p></div>')

def wall(*groups):
    """A fluid collage of examples, bucketed by type. Each group is (label, [row, ...]); each row is
    (width %, offset %, [(file, alt), ...]). Pictures in a row share one height and fill the row's width,
    so a row reads as one justified line; rows sit at different widths and offsets for a loose Swiss rhythm.
    project.js shuffles the order inside each row on every visit."""
    out = []
    for label, rows in groups:
        rs = []
        for width, offset, items in rows:
            cells = []
            for f, alt in items:
                w, h = size(os.path.join(ROOT, "images/work", f.split("?")[0]))
                ar = round(w / h, 4)
                cells.append(f'<div class="aw-cell" style="--ar:{ar}"><img src="../images/work/{f}" alt="{E(alt)}" width="{w}" height="{h}" loading="lazy"></div>')
            rs.append(f'<div class="aw-row" data-mix style="--w:{width}%; --o:{offset}%">' + "".join(cells) + '</div>')
        out.append(f'<div class="aw-group"><p class="label aw-label">{E(label)}</p>' + "".join(rs) + '</div>')
    return ("@html", '      <div class="appwall">\n        ' + "\n        ".join(out) + '\n      </div>')
def mosaic(*tiles):
    """A tight grid of square tiles, four across, shown in a new order on every visit (project.js).
    Each tile is (file, alt) with an optional third item: "wide" for a tile two squares wide (give it
    an image twice as wide as it is tall), or ("58% 20%", colour, colour, kind, turn) to work a small
    two-square mark into the picture at that point. kind is "glow" (a pair of lights, for dark surfaces) or
    "print" (ink on the surface, for light ones); turn is an optional CSS transform that leans the mark to
    follow the surface it sits on, and a sixth item sets its width (default 5.5% of the tile). A tile can carry several marks, and "wide" alongside them. Centre it on the
    object and clear anything already printed there out of the image first, so the mark is not sitting on another. A tile can also be mark(...), a colour tile
    carrying the mark large. Keep the squares (a wide one counts as two) to a multiple of four."""
    out = []
    for t in tiles:
        if isinstance(t, str): out.append(t); continue
        w, h = size(os.path.join(ROOT, "images/work", t[0].split("?")[0]))
        opts = t[2:]
        decal = ""
        for opt in opts:
            if not isinstance(opt, tuple): continue
            x, y = opt[0].split()
            kind = opt[3] if len(opt) > 3 else "print"
            turn = f"; --turn:{opt[4]}" if len(opt) > 4 and opt[4] else ""
            if len(opt) > 5: turn += f"; width:{opt[5]}"
            decal += f'<span class="decal {kind}" style="left:{x}; top:{y}{turn}" aria-hidden="true"><i style="color:{opt[1]}"></i><i style="color:{opt[2]}"></i></span>'
        out.append(f'<div class="tile{" wide" if "wide" in opts else ""}"><img src="../images/work/{t[0]}" alt="{E(t[1])}" width="{w}" height="{h}" loading="lazy">{decal}</div>')
    return ("@html", '      <div class="mosaic" data-shuffle>\n        ' + "\n        ".join(out) + '\n      </div>')
def feature(img, alt, panel, big, name, text):
    """A product feature: image on a colour panel, with a big figure, a name and live text."""
    w, h = size(os.path.join(ROOT, "images/work", img.split("?")[0]))
    return ("@html", f'''      <div class="feature">
        <div class="feature-media" style="background:{panel}"><img src="../images/work/{img}" alt="{E(alt)}" width="{w}" height="{h}" loading="lazy"></div>
        <div class="feature-text"><p class="feature-big">{E(big)}</p><h3>{E(name)}</h3><p>{E(text)}</p></div>
      </div>''')
def stats(img, alt, points, figures_):
    """An image beside a list of live points, with a row of big live figures underneath."""
    w, h = size(os.path.join(ROOT, "images/work", img.split("?")[0]))
    pts = "".join(f'<div><span class="label">{E(k)}</span><p>{E(v)}</p></div>' for k, v in points)
    figs = "".join(f'<div><span class="label">{E(k)}</span><p><b>{E(n)}</b> {E(u)}</p></div>' for k, n, u in figures_)
    return ("@html", f'''      <div class="stats">
        <div class="stats-media"><img src="../images/work/{img}" alt="{E(alt)}" width="{w}" height="{h}" loading="lazy"></div>
        <div class="stats-points">{pts}</div>
        <div class="stats-figures">{figs}</div>
      </div>''')

def size(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path], capture_output=True, text=True).stdout
    nums = [int(l.split(":")[1]) for l in out.splitlines() if "pixel" in l]
    return nums[0], nums[1]

PROJECTS = [
  dict(slug="familysearch", title="FamilySearch", client="FamilySearch", accent="#6fb35f",
       facts=[("Discipline", "Brand identity"), ("Scope", "Brand standards, website"), ("Touchpoints", "Logo, color, type, photography, illustration, icons, web, social, email, ads")],
       intro="A refreshed brand system for FamilySearch, built to strengthen family connections. One green, a tree of mosaic frames, and a flexible way of combining photographs, records, textures and type.",
       desc="FamilySearch brand system by +3: logo, color, typography, photography, illustration, icons, the Mosaic System and brand applications.",
       images=[("familysearch/g01.jpg?v=9", "Brand system", "The line Strengthening family connections, past, present and future, in white, centered on FamilySearch green"),

               chapter("Brand"),
               ("@html", '''      <div class="statement small"><span class="label">Brand attributes</span><p>Authentic, inspiring, joyful and trusted.</p></div>'''),

               chapter("Logo"),
               ("@html", '''      <div class="logo-row">
        <div class="lr-logo"><img src="../images/work/familysearch/logo-full.jpg?v=7" alt="FamilySearch logo in white, and below it the logo measured into mosaic tree and logotype, the seven-frame tree, the six-frame tree crossed out, and the logotype alone" width="1600" height="1000" loading="lazy"></div>
        <div><img src="../images/work/familysearch/tree-light.jpg?v=4" alt="The mosaic tree in green on light" width="1200" height="500" loading="lazy"></div>
        <div><img src="../images/work/familysearch/tree-dark.jpg?v=4" alt="The mosaic tree in light green on dark" width="1200" height="500" loading="lazy"></div>
        <div><img src="../images/work/familysearch/tree-green.jpg?v=4" alt="The mosaic tree in white on green" width="1200" height="500" loading="lazy"></div>
        <p class="lr-cap label"><b>Logo</b> Full logo and its parts, and the tree on light, dark and green</p>
      </div>'''),

               chapter("Color"),
               palette(("Primary", [("#4f8e40", 5, "Green 4"), ("#313332", 2, "Neutral 2")]),
                       ("Greens", ["#23372c", "#2a5834", "#2b7036", "#4f8e40", "#83af1d", "#a5c64a", "#c6d64e", "#cfe295", "#deeeb6", "#edf9d7"]),
                       ("Neutrals", ["#000000", "#202322", "#313332", "#545452", "#6a6a68", "#7f7f7c", "#a8a7a3", "#d1cfc9", "#dddbd3", "#e7e6df", "#edede7", "#f2f3ef", "#f9f9f7", "#ffffff", "#a69f88"]),
                       ("Gold", ["#603f00", "#ae841e", "#e4b62a", "#edd56e", "#f3f0d2"]),
                       ("Teal", ["#22505c", "#018293", "#52b6c3", "#87dbdf", "#cef6f4"]),
                       ("Blue", ["#1e4788", "#3a85df", "#56b8fa", "#8bd5ff", "#c9f0ff"]),
                       ("Orange", ["#8a2a2b", "#e7503e", "#ff7a59", "#ffae75", "#ffecdb"]),
                       ("Red", ["#871f42", "#ca3a59", "#fc4a65", "#f2acb8", "#fedadb"]),
                       ("Purple", ["#563d83", "#8466b5", "#a58ace", "#c7ace6", "#efe2ff"]),
                       ("Skin tones", ["#4f361b", "#674221", "#744f33", "#a67346", "#c58e5f", "#deac80", "#ebc6a2", "#f5dabc", "#faf1e7"])),

               chapter("Typography"),
               ("@html", open(os.path.join(ROOT, "tools/fs-type.html")).read().rstrip()),

               ("@html", '''      <div class="statement small"><span class="label">Photography</span><p>Lifestyle, vintage and portraits. Real people, warm light, nothing staged.</p></div>'''),
               ("familysearch/photos-lifestyle-row.jpg", "Lifestyle", "Color photos of families together: women in bright wraps, a girl holding two old portraits, children at a family tree screen, and families sharing photos and phones"),
               ("familysearch/photos-vintage-row.jpg", "Vintage", "Historic photos: a freckled boy, a couple in an early motor car, a 1970s wedding, a young woman's portrait, a graduate and a woman in a hat"),
               ("familysearch/photos-portraits-row.jpg", "Portraits", "Eight people on pastel backgrounds, each holding an old family photo"),

               chapter("Textures"),
               ("familysearch/textures-cultural-row.jpg", "Cultural and historical", "Textile textures from different cultures: a block-printed floral, Kuba cloth, gold dragon brocade, Pacific tapa, indigo resist dye and a wall of cassette tapes"),
               ("familysearch/textures-graphic-row.jpg", "Graphic", "Graphic textures: tree rings, red and green dot painting, a dotted world map and green brush strokes"),

               chapter("Illustration"),
               ("@html", '''      <ul class="grid5"><li><img src="../images/work/familysearch/ill-01.jpg?v=4" alt="A woman planting a young tree" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-03.jpg?v=4" alt="A mother lifting a baby" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-12.jpg?v=4" alt="Three generations embracing" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-13.jpg?v=4" alt="A man studying a record with a magnifying glass" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-16.jpg?v=4" alt="A woman holding up an old framed portrait" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-21.jpg?v=4" alt="A newly married couple" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-26.jpg?v=4" alt="A family arriving by train" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-30.jpg?v=4" alt="Dancers in traditional dress" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-31.jpg?v=4" alt="A family before a temple" width="900" height="900" loading="lazy"></li><li><img src="../images/work/familysearch/ill-33.jpg?v=4" alt="A family searching under a sofa" width="900" height="900" loading="lazy"></li></ul>'''),
               strip("More scenes · select one to enlarge",
                     ("familysearch/ill-02", "A young woman opening a box of keepsakes"),
                     ("familysearch/ill-04", "Two people sharing a laptop"),
                     ("familysearch/ill-05", "A volunteer serving food"),
                     ("familysearch/ill-06", "Two family members at a calendar"),
                     ("familysearch/ill-07", "Two people placing flowers at a gravestone"),
                     ("familysearch/ill-09", "Two people at the start of a path"),
                     ("familysearch/ill-10", "A person reading old papers"),
                     ("familysearch/ill-11", "An archivist among books and documents"),
                     ("familysearch/ill-14", "A woman researching with a magnifying glass"),
                     ("familysearch/ill-15", "Three generations looking into the distance"),
                     ("familysearch/ill-17", "A grandparent and grandchild looking through old photos"),
                     ("familysearch/ill-18", "A couple before a framed soldier's portrait"),
                     ("familysearch/ill-19", "A First World War soldier reading a letter"),
                     ("familysearch/ill-20", "A wedding party"),
                     ("familysearch/ill-22", "Family members at a household shrine"),
                     ("familysearch/ill-24", "A family with luggage and documents, setting out"),
                     ("familysearch/ill-27", "A family flying a kite"),
                     ("familysearch/ill-28", "A family cooking together"),
                     ("familysearch/ill-29", "Neighbors working in a yard"),
                     ("familysearch/ill-32", "A person at a computer with a chat window")),

               chapter("Icons"),
               ("familysearch/icons-story-row.jpg", "Story icons", "Twenty-four flat color icons in three rows"),
               ("@fig", '''      <figure>
        <picture><source media="(max-width: 800px)" srcset="../images/work/familysearch/icons-function-phone.jpg" width="1200" height="1733"><img src="../images/work/familysearch/icons-function-row.jpg" alt="117 white line icons for interface use" width="2400" height="900" loading="lazy"></picture>
        <figcaption class="label"><b>{n}</b> Function icons</figcaption>
      </figure>'''),

               chapter("Shapes"),
               ("familysearch/shapes-sets-row.jpg", "Opaque, outline, transparent", "The shape library three times: solid green, thin outline and transparent gold"),
               ("familysearch/shapes-hand-row.jpg", "Hand-drawn", "Hand-drawn arrows, circles, boxes, underlines and marks"),

               chapter("Mosaic System"),
               ("@html", '''      <div class="statement set mosaic-set"><span class="label">Three ways to compose</span><div class="statement-cells"><p><span class="label">01</span>Shape. Organic shapes that float together.</p><p><span class="label">02</span>Layer. Overlapping, sometimes transparent pieces.</p><p><span class="label">03</span>Grid. Pure rectangles, more structured.</p><img src="../images/work/familysearch/g36.jpg?v=2" alt="A historic photo cut into a scalloped shape with a green sunburst" loading="lazy"><img src="../images/work/familysearch/g37.jpg?v=2" alt="A woman with a phone layered over an orange historic record" loading="lazy"><img src="../images/work/familysearch/g38.jpg?v=2" alt="A photo, a texture and a green message panel set in a grid" loading="lazy"></div></div>'''),

               chapter("Applications"),
               boxes("Social posts", 6, [("familysearch/social-1.jpg", "Black and white photo of a woman eating on a doorstep"), ("familysearch/social-2.jpg", "New Record Spotlight post"), ("familysearch/social-3.jpg", "Post asking Are you related to Theodore Roosevelt?"), ("familysearch/social-4.jpg", "A beginners’ guide to record hints"), ("familysearch/social-5.jpg", "Quote post with a smiling woman in a green flower shape"), ("familysearch/social-6.jpg", "Black and white photo of a family wading in the sea")]),
               boxes("Presentations", 4, [("familysearch/slide-1.jpg", "Title slide with a family looking at photos"), ("familysearch/slide-2.jpg", "Quotation slide with a portrait in a circle"), ("familysearch/slide-4.jpg", "Slide reading 200M on green"), ("familysearch/slide-6.jpg", "Chart slide rising to 2030")]),
               ("@html", '''      <div class="note third"><span class="label">See it live</span><p><a href="https://beta.familysearch.org/en/frontier/prototype/dgroomusa/fshome">The website prototype →</a></p></div>''')]),
  dict(slug="micro-focus", title="Micro Focus Brand Identity", client="Micro Focus",
       facts=[("Discipline", "Brand identity"), ("Scope", "Branding, graphic design, UI/UX"), ("Touchpoints", "Logo, color, type, icons, product")],
       intro="Developed the brand identity for Micro Focus including the visual and messaging elements. Micro Focus, recently acquired by OpenText, is an innovative software company that specializes in helping organizations maximize the value of their IT investments. We provide cutting-edge technology solutions and unparalleled expertise to drive business success.",
       desc="Micro Focus brand identity by +3: logo, color, typography, photography, pattern, icons and product UI.",
       images=[("micro-focus/b03.jpg", "Brand Central", "Micro Focus Brand Central site on a desktop display and a phone"),
               ("micro-focus/b04.jpg", "Logo", "Micro Focus logo in horizontal and stacked lockups"),
               palette(("Color", [("#0073e7", 1, "Royal Blue"), ("#000000", 1, "Black"), ("#7f7f83", 1, "Grey"), ("#ffffff", 1, "White")]),
                       ("Accents", [("#594ae2", 1, "Purple"), ("#4f7df2", 1, "Blue"), ("#3ebed3", 1, "Aqua"), ("#38ba83", 1, "Green"), ("#eed25b", 1, "Yellow"), ("#f0803d", 1, "Orange"), ("#e13c4e", 1, "Red")])),
               ("micro-focus/type.jpg?v=2", "Typography", "Type specimen for Aktiv Grotesk, the primary typeface: a large Aa with cap height, x-height and baseline marked, the alphabet, numerals and eight weights from Hair to Black"),
               ("micro-focus/b08.jpg", "Photography", "Grid of portrait and workplace photographs"),
               ("@html", '''      <figure><div class="patt" role="group" aria-label="Geometric brand pattern of circles, a quarter circle and a triangle, with five color variations">
        <svg viewBox="0 0 2400 1440" aria-hidden="true"><defs><pattern id="patt-hatch" width="17" height="17" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="17" fill="#46474b"/></pattern></defs>
          <circle cx="793" cy="519" r="197" fill="url(#patt-hatch)"/>
          <circle class="tone" cx="1088.5" cy="420.5" r="98.5"/><circle cx="1285.5" cy="420.5" r="98.5" fill="#e9eaec"/><circle cx="1088.5" cy="617.5" r="98.5" fill="#e9eaec"/><circle class="tone" cx="1285.5" cy="617.5" r="98.5"/>
          <path class="tone" d="M596 716H990V1110A394 394 0 0 1 596 716Z"/>
          <path d="M990 716H1384V1110Z" fill="#46474b"/></svg>
        BTNS
      </div><figcaption class="label">Pattern · pick a color variation</figcaption></figure>'''.replace("BTNS", '''<button type="button" class="patt-t t1" style="top:25.347%" aria-label="Purple variation: recolors the large pattern"><img src="../images/work/micro-focus/pattern-1.jpg" alt="" width="375" height="375" loading="lazy"></button><button type="button" class="patt-t t2" style="top:36.319%" aria-label="Green variation: recolors the large pattern"><img src="../images/work/micro-focus/pattern-2.jpg" alt="" width="375" height="375" loading="lazy"></button><button type="button" class="patt-t t3" style="top:46.528%" aria-label="Aqua variation: recolors the large pattern"><img src="../images/work/micro-focus/pattern-3.jpg" alt="" width="375" height="375" loading="lazy"></button><button type="button" class="patt-t t4" style="top:57.986%" aria-label="Yellow variation: recolors the large pattern"><img src="../images/work/micro-focus/pattern-4.jpg" alt="" width="375" height="375" loading="lazy"></button><button type="button" class="patt-t t5" style="top:68.889%" aria-label="Orange variation: recolors the large pattern"><img src="../images/work/micro-focus/pattern-5.jpg" alt="" width="375" height="375" loading="lazy"></button>''')),
               ("micro-focus/b10.jpg", "Icons", "Grid of white line icons on black", "half"),
               ("micro-focus/b11.jpg", "Illustrated icons", "Nine color illustrated icons on black", "half"),
               ("micro-focus/b12.jpg", "Product family", "Row of six round product marks in different colors"),
               ("micro-focus/b13.jpg", "Product sign-in", "Product sign-in screen in a browser window", "half"),
               ("micro-focus/b14.jpg", "Product UI", "Product interface shown during a video call", "half"),
               ("micro-focus/b15.jpg", "Dashboards", "Stack of product dashboard screens with charts")]),
  dict(slug="mf-universe", title="Micro Focus Universe 2021", client="Micro Focus",
       facts=[("Discipline", "Event brand"), ("Scope", "Art direction, branding, web design"), ("Touchpoints", "Web, mobile, signage, stage")],
       intro="Developed and applied visual and messaging elements to our flagship event. Micro Focus Universe is an annual technology conference that brings together industry experts and thought leaders to share insights on the latest trends and advancements in IT. Attendees gain valuable knowledge and networking opportunities.",
       desc="Micro Focus Universe 2021 event brand by +3: identity, pattern system, web, signage and stage.",
       images=[("mf-universe/b04.jpg?v=2", "Pattern system", "Geometric pattern of circles, quarter circles and squares in blue, white and grey"),
               ("mf-universe/b03.jpg", "Website", "Universe 2021 website on a laptop"),
               ("mf-universe/b05.jpg", "Mobile", "Universe 2021 event pages on two phones"),
               ("mf-universe/b06.jpg", "Wayfinding", "Welcome to Universe 2021 sign beside a staircase", "half"),
               ("mf-universe/b08.jpg", "Badge and tote", "Universe 2021 lanyard badge and black tote bag", "half"),
               ("mf-universe/b07.jpg", "Attendees", "Crowd of conference attendees seen from above"),
               ("mf-universe/b09.jpg", "Entrance screen", "Welcome to Universe 2021 on a large screen in a white hall"),
               ("mf-universe/b10.jpg", "Main stage", "Speaker on stage in front of the Universe 2021 backdrop")]),
  dict(slug="universe-2020", title="Micro Focus Universe 2020", client="Micro Focus",
       facts=[("Discipline", "Event brand"), ("Scope", "Art direction, branding, web design"), ("Touchpoints", "Web, mobile, signage, badges")],
       intro="Developed the visual identity for Micro Focus Universe 2020, with editions for The Hague, Netherlands and San Antonio, Texas, under the theme “Solve your digital dilemma.” Micro Focus Universe is an annual technology conference that brings together industry experts and thought leaders to share insights on the latest trends and advancements in IT.",
       desc="Micro Focus Universe 2020 event brand by +3: key visual, location identities, web, mobile, signage and badges.",
       images=[("universe-2020/b01.jpg", "Key visual", "Universe 2020 wordmark over flowing ribbons in purple, pink and teal"),
               ("universe-2020/b02.jpg", "The Hague", "Universe 2020 The Hague: hotel exterior, city waterfront and venue interior", "half"),
               ("universe-2020/b03.jpg", "San Antonio", "Universe 2020 San Antonio: resort from the air, river walk at night and venue interior", "half"),
               ("universe-2020/b05.jpg", "Welcome banner", "Hanging Welcome to Universe 2020 banner in a white hall"),
               ("universe-2020/b06.jpg", "Badge", "Attendee badge on a lanyard with the red and purple key visual", "half"),
               ("universe-2020/b04.jpg", "Mobile", "Universe 2020 event pages on two phones", "half"),
               ("universe-2020/b08.jpg", "Website", "Universe 2020 website on a laptop with the red and orange key visual"),
               ("universe-2020/b07.jpg", "Display banners", "Three tall banners in red, blue and pink reading Universe 2020 and Solve your digital dilemma")]),
  dict(slug="jaguar-racing", title="Jaguar TCS Racing × Micro Focus", client="Micro Focus",
       facts=[("Discipline", "Sponsorship campaign"), ("Scope", "Graphic design, interaction design, advertising"), ("Touchpoints", "Web, mobile, print, display")],
       intro="Micro Focus sponsored Jaguar TCS Racing, and this work carried the partnership across the website, mobile, an e-book, display ads and event banners under one line: “Run and Transform—At 280 kph. Different track. Same race.”",
       desc="Micro Focus and Jaguar TCS Racing sponsorship campaign by +3: web, mobile, print and display.",
       images=[("jaguar-racing/b01.jpg", "Campaign key visual", "Jaguar Formula E race car in teal light with the Micro Focus mark"),
               ("jaguar-racing/b03.jpg", "Campaign website", "Run and Transform campaign web page with the race car"),
               ("jaguar-racing/b02.jpg", "Mobile", "Campaign pages on two phones"),
               ("jaguar-racing/b04.jpg?v=2", "Print", "Campaign print advertisement and editorial spread"),
               ("jaguar-racing/b05.jpg", "Desktop", "Campaign page on a desktop display"),
               ("jaguar-racing/b06.jpg", "Display banners", "Three vertical display banners with the race car")]),
  dict(slug="software-testing", title="Software Testing Campaign", client="Micro Focus",
       facts=[("Discipline", "Product campaign"), ("Scope", "Art direction, campaign identity"), ("Touchpoints", "Web, mobile, ebooks, display")],
       intro="This campaign aimed to emphasize the strengths and capabilities of our integrated software testing solutions. By identifying defects and errors in the software early in the development process, you can reduce the risk of expensive and time-consuming fixes later on leading to higher-quality software and a more positive user experience.",
       desc="Software testing product campaign by +3: campaign identity across web, mobile, ebooks and display.",
       images=[("software-testing/b01.jpg", "Campaign key visual", "Dachshund wearing round glasses and an orange sweater on an orange background"),
               ("software-testing/b03.jpg", "Cast", "Five dogs and a cat in glasses and sweaters on bright color backgrounds"),
               ("software-testing/b04.jpg", "Mobile", "Campaign pages on two phones", "half"),
               ("software-testing/b05.jpg", "Ebooks", "Three campaign ebook covers in green, orange and white", "half"),
               ("software-testing/b06.jpg", "Portrait", "Doberman wearing pink glasses and a pink sweater on a pink background"),
               ("software-testing/b07.jpg", "Landing page", "Campaign landing page on a tablet"),
               ("software-testing/b08.jpg", "Display banners", "Three tall campaign banners with a person standing beside them for scale")]),
  dict(slug="mf-website", title="Micro Focus Website", client="Micro Focus",
       facts=[("Discipline", "Web design"), ("Scope", "UI/UX, site architecture, pattern library"), ("Touchpoints", "microfocus.com")],
       intro="We developed the brand identity for Micro Focus. This project features our key branding touchpoint—microfocus.com, in action. This project included information and site architecture, UI/UX guidelines, unique page template creation, underlying grid and pattern library, global site navigation and the application of our brand identity. See how it comes to life in the digital world.",
       desc="microfocus.com by +3: site architecture, UI/UX guidelines, page templates, grid and pattern library.",
       images=[("mf-website/hero.jpg", "Home page", "microfocus.com home page on a desktop display with a phone beside it"),
               ("mf-website/b04.jpg", "Home page, full length", "Full-length view of the microfocus.com home page", "inset"),
               ("mf-website/b05.jpg", "Company pages", "Section title Company Pages beside a portrait of a woman holding a tablet", "bleed"),
               ("mf-website/b06.jpg", "Company", "Company page on a desktop display with a second page beside it", "half"),
               ("mf-website/b07.jpg", "Company", "Company page on a desktop display with a second page beside it", "half"),
               ("mf-website/b08.jpg", "Page templates", "Six company page templates laid out side by side", "inset"),
               ("mf-website/b09.jpg", "Template", "Page template on a desktop display", "half"),
               ("mf-website/b10.jpg", "Template", "Page template on a desktop display", "half"),
               ("mf-website/b11.jpg", "Template", "Page template on a desktop display with a second page beside it", "inset"),
               ("mf-website/b12.jpg", "Page set", "Group of microfocus.com page designs overlapping"),
               ("mf-website/b13.jpg", "Products", "Section title Products beside a portrait of a woman presenting to colleagues", "bleed"),
               ("mf-website/b14.jpg", "Product page", "Product page on a desktop display"),
               ("mf-website/b15.jpg", "Product family pages", "Rows of product family page designs with colored headers", "inset"),
               ("mf-website/b16.jpg", "Product family", "Product family page on a desktop display with a second page beside it", "inset")]),
  dict(slug="cyberres-privacy", title="CyberRes Privacy Campaign", client="CyberRes, Micro Focus",
       facts=[("Discipline", "Campaign"), ("Scope", "Art direction, campaign identity"), ("Touchpoints", "Print, web, social, email, display, events")],
       intro="Developed a campaign for CyberRes, the cybersecurity business of Micro Focus, now part of OpenText. Privacy and security are serious subjects, so the campaign found a fun way to highlight them. Googly eyes peer out from everyday scenes under the line “Privacy Is Not Funny Business,” a playful reminder that someone may be watching your data. It ran across print, web, social and display. Designed with Hannah Decker.",
       desc="CyberRes privacy campaign by +3: Privacy Is Not Funny Business, across print, web, social and display.",
       images=[("cyberres-privacy/b01.jpg", "Campaign key visual", "CyberRes wordmark beside a pair of googly eyes on a coral half circle"),
               statement("Campaign line", "Privacy is a right. Access is a privilege."),
               ("cyberres-privacy/visuals.jpg", "Visuals", "Six campaign visuals: googly eyes in a cup of coffee, on plain blue, scattered on navy, peering between strips of duct tape on coral and on orange, and in a wedge of pink light on black"),
               statement("Messaging", ["Privacy and security by design", "Data and identity power privacy", "Authorized access, trusted protection"]),
               ("cyberres-privacy/b02.jpg", "Print", "Two magazine spreads with Privacy Is Not Funny Business advertisements"),
               ("cyberres-privacy/b03.jpg", "Website", "Campaign page on a desktop display: green banner scattered with googly eyes"),
               ("cyberres-privacy/b04.jpg", "Social", "Two campaign posts shown in a social feed on tablets", "half"),
               ("cyberres-privacy/b06.jpg", "Mobile", "Campaign banners at the top of two phone screens", "half"),
               ("cyberres-privacy/email.jpg", "Email", "An email banner with googly eyes in a wedge of pink light, and a small violet email signature banner", "half"),
               ("cyberres-privacy/booth.jpg", "Booth", "Violet event booth wall with googly eyes between two strips of duct tape, and a person beside it for scale", "half"),
               ("cyberres-privacy/b05.jpg", "Display banners", "Three tall campaign banners in violet, black and coral with a person beside them for scale")]),
  dict(slug="bee-happy", title="Bee Happy Pediatrics", client="Bee Happy Pediatrics",
       facts=[("Discipline", "Brand identity"), ("Scope", "Brand identity, office space"), ("Touchpoints", "Logo, icons, illustration, web")],
       intro="Developed a simple and playful brand identity for a children’s pediatric company. Bee Happy Pediatrics, located in the Idaho Falls Idaho, and Salt Lake City Utah areas provides high-quality healthcare for children. They focus on the individual, giving personalized medical care to each patient, every time. Designed with Hannah Decker.",
       desc="Bee Happy Pediatrics brand identity by +3: logo, color, icons, illustration, pattern and website.",
       images=[("bee-happy/b11.jpg", "Bandage pattern", "Pattern of colorful dotted bandage shapes in red, teal, green, yellow, orange and pink"),
               ("bee-happy/b03.jpg", "Logo", "Round Bee Happy Pediatrics logo with a bee, shown white on red and red on white"),
               ("bee-happy/b04.jpg", "Color", "A red smiling face as the primary color with six smaller faces in secondary colors"),
               ("bee-happy/b06.jpg", "Icons", "Row of eleven line icons including a carrot, an ice cream, an apple and a car", "half"),
               ("bee-happy/b08.jpg", "Bandages and stickers", "Three colored bandages and four round stickers carrying the icons", "half"),
               ("bee-happy/b07.jpg", "Illustration", "Line illustrations of two fish on red and a sleeping bear on teal"),
               ("bee-happy/b09.jpg?v=5", "Photography", "Grid of ten photographs of young children laughing, playing and smiling"),
               ("bee-happy/b05.jpg", "Dot pattern", "Red polka dots on white"),
               ("bee-happy/b10.jpg", "Website", "Bee Happy Pediatrics home page on a laptop with a smiling child")]),
  dict(slug="xing", title="Xing Cycling", client="Xing",
       facts=[("Discipline", "Brand identity"), ("Scope", "Identity, apparel graphics"), ("Touchpoints", "Kit, caps, tees, campaign")],
       intro="Developed a simple and powerful cycling brand identity to embody the love of a sport that is for the masses. Cycling provides low-impact cardiovascular exercise, muscle strengthening, and stress reduction. It promotes sustainability, offers a sense of freedom and adventure, and can be a social activity. These benefits enhance physical, mental, and social well-being, making cycling a sport suitable for all.",
       desc="Xing cycling brand identity by +3: mark, kit, caps, tees and campaign.",
       images=[("xing/lead.jpg", "Mark", "Mint Xing mark over misty forested mountains"),
               ("xing/w01.jpg?v=3", "Mark and wordmark", "Xing diamond mark in mint on dark green beside the Xing wordmark on white"),
               statement("Manifesto", ["What gets you outta that bed?", "What pushes you to climb that last hill?", "Why do you challenge yourself?",
                                       ("The love of cycling—it’s hard yet rewarding. The sport for the many.", 2), "So pedal & roll those two wheels & achieve great things."]),
               ("xing/b04.jpg", "Riders", "Collage of road cyclists in a town and a mountain biker on a trail"),
               ("xing/b05.jpg?v=2", "Cap, confetti", "Cycling cap with a multicolor speckle pattern on a mannequin head", "half"),
               ("xing/b06.jpg?v=2", "Cap, mint", "Mint cycling cap with the Xing mark on a mannequin head", "half"),
               ("xing/b07.jpg", "", "Wet road running through a tall pine forest"),
               ("xing/b08.jpg", "Kit, mint", "Black jersey and bib shorts with mint cuffs", "half"),
               ("xing/b09.jpg", "Kit, confetti", "Black jersey and bib shorts with speckled cuffs", "half"),
               ("xing/b10.jpg", "Socks", "Two black cycling socks with mint details", "half"),
               ("xing/b17.jpg", "Winter kit", "Black long-sleeve winter kit with mint diagonal stripes, front and back", "half"),
               ("xing/w06.jpg?v=2", "Mark in the landscape", "Mint Xing mark over a black and white canyon"),
               ("xing/b12.jpg", "", "Man in sunglasses and a dark Xing jacket at night", "half"),
               ("xing/b18.jpg", "", "Smiling rider in a cap and gloves shading his eyes", "half"),
               ("xing/b19.jpg", "", "Empty road curving over open moorland"),
               ("xing/b13.jpg", "Tees, UK and Australia", "Two black tees with mint maps of the United Kingdom and Australia", "half"),
               ("xing/b14.jpg", "Tees, slogans", "Black Life Behind Bars tee and white Ride tee", "half"),
               ("xing/b15.jpg", "Tees, New York and USA", "White tee with a map of New York and black tee with a map of the United States"),
               ("xing/b16.jpg", "", "Snow-covered pine trees beside a snowy road")]),
  dict(slug="wordwear", title="Wordwear", client="Wordwear", lead_pos="50% 50%",
       facts=[("Discipline", "Brand identity"), ("Scope", "Brand, apparel graphics, app"), ("Touchpoints", "Tees, socks, mobile app")],
       intro="A t-shirt brand project: “Wordwear” is a creative t-shirt company that focuses on simplifying complex ideas into a single word. Using bold typography and clever wordplay, you can be or say whatever you desire. Whether it’s a word that encapsulates a social movement or a pop culture reference, Wordwear’s shirts are a stylish way to make a statement.",
       desc="Wordwear t-shirt brand by +3: identity, single-word tees, socks and a mobile app.",
       images=[("wordwear/b10.jpg", "Word.", "The word “word.” on a yellow and grey geometric pattern"),
               ("wordwear/b04.jpg", "Logo colorways", "Wordwear wordmark in nine color combinations"),
               ("wordwear/b03.jpg", "Hello", "Man in a white tee printed with the word hello"),
               ("wordwear/b08.jpg", "Runner", "Man in a black tee printed with the word runner", "half"),
               ("wordwear/b09.jpg", "Cyclist", "Woman in a black tee printed with the word cyclist", "half"),
               ("wordwear/b11.jpg", "Collections", "Nine collection names on black: cities, interests, moods, countries, sports, states, days, social, statement"),
               ("wordwear/b13.jpg", "", "A black tee and a white tee, each printed with a single word", "half"),
               ("wordwear/b15.jpg", "", "Black tee printed climb and white tee printed ski", "half"),
               ("wordwear/b16.jpg", "", "A black tee and a white tee, each printed with a single word", "half"),
               ("wordwear/b17.jpg", "", "Black tee printed california and white tee printed canada", "half"),
               ("wordwear/b14.jpg", "Print detail", "Close view of a black tee printed with the word happy and a yellow full stop"),
               ("wordwear/b18.jpg", "Days of the week", "Seven black tees printed with the days of the week"),
               ("wordwear/b19.jpg", "Socks", "Seven black socks printed with the days of the week", "half"),
               ("wordwear/b20.jpg", "Sock detail", "Close view of three black socks printed monday, tuesday and wednesday", "half"),
               ("wordwear/b12.jpg", "A world of words", "An outstretched arm with the line A world of words"),
               ("wordwear/b05.jpg", "App icon and sign-in", "Wordwear app icon beside a phone showing the sign-in screen"),
               ("wordwear/b06.jpg", "App, home and themes", "Two phone screens: a welcome page and a grid of themes", "half"),
               ("wordwear/b07.jpg", "App, product", "Two phone screens: a product page and its details", "half"),
               ("wordwear/b21.jpg", "Wear.", "The word “wear.” on a yellow and grey geometric pattern", "bleed:50% 50%")]),
  dict(slug="blinc", title="Blinc Magazine", client="Blinc, concept", lead_pos="50% 30%",
       facts=[("Discipline", "Editorial design"), ("Scope", "Publication concept, art direction"), ("Touchpoints", "Covers, spreads")],
       intro="“Blinc: The future of humankind” is a thought-provoking publication that explores the possibilities of AI and its impact on society in the next two decades. Authored by renowned AI experts it presents scenarios of how AI may evolve, from the positive and transformative to the dystopian and dangerous. This concept publication offers readers a glimpse into the exciting, yet uncertain, future of AI and its potential to shape our world.",
       desc="Blinc magazine concept by +3: covers and spreads for a publication on the future of AI.",
       images=[("blinc/b07.jpg", "Feature image", "Close portrait of a blonde woman surrounded by glossy pink, teal and orange balloon shapes"),
               ("blinc/b03.jpg", "Cover", "Blinc magazine cover with a close portrait and the line The future of humankind"),
               ("blinc/b04.jpg", "Cover wall", "The Blinc cover repeated in a tight grid"),
               ("blinc/b05.jpg?v=2", "Opener", "Spread with a large numeral 3 opposite a figure among pastel spheres", "half"),
               ("blinc/b06.jpg?v=2", "Feature 01", "Spread with text on the left and a figure in a quilted pastel coat on the right", "half"),
               ("blinc/b08.jpg?v=2", "Feature 02", "Spread with text on the left and a figure among balloons on the right", "half"),
               ("blinc/b09.jpg?v=2", "Feature 03", "Spread with four pastel fashion images opposite a page of text", "half"),
               ("blinc/b14.jpg", "Cover, Asia in Asian form", "Blinc cover with a portrait in ornate dress and flowers"),
               ("blinc/b12.jpg", "Fashionista", "Spread titled Fashionista over a portrait framed by white and red petals"),
               ("blinc/b10.jpg?v=2", "Faux fashion", "Spread with a glowing figure opposite the headline Faux fashion, we need to talk about", "third"),
               ("blinc/b11.jpg?v=2", "Minimalist or maximalist", "Spread with four fashion portraits opposite two columns of text", "third"),
               ("blinc/b13.jpg?v=2", "Profile", "Spread with a portrait in mirrored sunglasses opposite a profile headline", "third"),
               ("blinc/b15.jpg?v=3", "Alice", "Spread titled Alice opposite a portrait with pale hair and a red ruff", "third"),
               ("blinc/b16.jpg?v=3", "Wonderland of the future", "Text spread with two character portraits on the right", "third"),
               ("blinc/b17.jpg?v=3", "The queen of H", "Spread with a figure in red ruffles opposite a serif headline", "third"),
               ("blinc/b25.jpg?v=2", "Cover, Jellyfish", "Blinc cover with a portrait in profile among pale jellyfish and the line The future of humankind"),
               ("blinc/b18.jpg?v=2", "Fashion organic", "Spread titled fashion organic opposite a figure covered in blue and orange growths", "half"),
               ("blinc/b19.jpg?v=2", "Feature", "Spread with a figure crowned in red flowers opposite two numbered columns", "half"),
               ("blinc/b20.jpg?v=2", "Image spread", "Full spread of a figure in profile under a translucent teal veil", "half"),
               ("blinc/b21.jpg?v=2", "Feature", "Numbered text spread opposite a pale figure with orange accents", "half"),
               ("blinc/b22.jpg", "Covers", "Two Blinc covers: an armored figure and a close portrait"),
               ("blinc/b24.jpg", "Cover, Tokyo Island", "Blinc cover illustrated in a Japanese woodblock style"),
               ("blinc/b23.jpg", "Cover series", "Six Blinc covers in a grid")]),
  dict(slug="ck", title="Chris King", client="Chris King",
       facts=[("Discipline", "Brand identity"), ("Scope", "Visual identity"), ("Touchpoints", "Stationery, catalog, apparel, web")],
       intro="Chris King components brand.",
       desc="Chris King components brand by +3: identity, stationery, catalog, apparel and web.",
       images=[("ck/c01.jpg?v=2", "Brand image", "Chris King mark over a black and white photo of a mountain biker throwing up mud"),
               ("ck/c02.jpg?v=2", "Stationery", "Chris King mark on black beside stacks of black business cards", "half"),
               ("ck/c03.jpg?v=2", "Catalog cover", "World of Chris King cover with a bearded man in a cap and sunglasses", "half"),
               ("ck/c04.jpg?v=2", "Hubs", "Catalog spread on hubs with colored hub shells and a mountain rider at sunset", "half"),
               ("ck/c05.jpg?v=2", "Headsets", "Catalog spread on headsets with a black and white portrait and colored headsets", "half"),
               ("ck/c06.jpg?v=2", "Apparel", "Black cycling cap and a woman in a grey Chris King tee", "half"),
               ("ck/c07.jpg?v=2", "Website", "World of Chris King website on a desktop display", "half")]),
  dict(slug="abo", title="ABO Biomedics", client="ABO Holdings, Inc.",
       facts=[("Discipline", "Brand identity"), ("Scope", "Parent company and plasma brand"), ("Touchpoints", "Logo, stationery, signage, building")],
       intro="The name ABO Holdings Inc. comes from a combination of the letters that make up the 4 blood types; A, AB, B, and O. Three is a magic number. There are 3 letters that make up the 4 blood types, A, B, and O. This is the underlying concept from which we derived the ideas for the brand approach. Then these 3 minimized to the simplest form. Designed with Hannah Decker.",
       desc="ABO Holdings and ABO Plasma brand identity by +3: logo, system, stationery, signage and environment.",
       images=[("abo/b06.jpg", "Brand system", "Grid of red and teal circles, portraits and the words Save lives, Be a hero, Hero and Donate"),
               ("abo/b04.jpg", "Logos", "ABO Holdings, Inc. logo in grey on dark and ABO Plasma logo in red on white, each with three circles"),
               ("abo/b03.jpg", "Concept", "The four blood groups A, B, AB and O above diagrams of their red blood cell antigens"),
               ("abo/b05.jpg", "Plasma", "Lab technician at a microscope with a line explaining plasma extraction"),
               ("abo/b07.jpg?v=3", "Business cards", "Black and white business cards with the three-circle mark", "half"),
               ("abo/b08.jpg", "Banners", "Two standing banners reading Be the Hero and Heros Wear Latex", "half"),
               ("abo/b09.jpg", "Purpose", "Lab scene with the words Prevent, Research and Save and a line under each"),
               ("abo/b10.jpg", "Building sign", "ABO Holdings, Inc. sign on the corner of an office building")]),
  dict(slug="cyberres-campaign", title="CyberRes Cloud Security Campaign", client="CyberRes, Micro Focus",
       facts=[("Discipline", "Campaign"), ("Scope", "Art direction, campaign identity"), ("Touchpoints", "Web, mobile, print, outdoor")],
       intro="This project was a campaign directed at current customers to highlight comprehensive powerful cybersecurity solutions. In order to achieve cyber resilience, you need holistic, enterprise-level cloud security solutions—powered by AI and supported by experts—that address threats across applications, data, and operations.",
       desc="CyberRes cloud security campaign by +3: Cloud Security on Your Mind? across web, mobile, print and outdoor.",
       images=[("cyberres-campaign/b03.jpg", "Campaign key visual", "Man in a suit with a dark storm cloud for a head, beside the line Cloud Security on Your Mind?"),
               ("cyberres-campaign/b07.jpg", "Image series", "Six campaign images of people whose heads are hidden in clouds of different colors"),
               ("cyberres-campaign/b04.jpg", "Website", "Campaign page on a laptop: a figure on a sofa under a pink cloud", "half"),
               ("cyberres-campaign/b05.jpg", "Mobile", "Campaign pages on two phones", "half"),
               ("cyberres-campaign/b06.jpg", "Display ads", "Campaign banner ads placed on a web page, shown on a desktop display"),
               ("cyberres-campaign/b08.jpg", "Outdoor", "Campaign poster on a city wall with a bicycle parked below"),
               ("cyberres-campaign/b09.jpg", "Print", "Magazine spread with a campaign advertisement on the right-hand page"),
               ("cyberres-campaign/b10.jpg", "", "Man with folded arms whose head is a dark cloud lit blue from inside")]),
  dict(slug="destination-cloud", title="Destination Cloud", client="Micro Focus",
       facts=[("Discipline", "Product campaign"), ("Scope", "Art direction, campaign identity"), ("Touchpoints", "Web, mobile, social, email, print, outdoor, events")],
       intro="Developed a creative campaign—This campaign helps technical and leadership roles move from the “why” of COBOL and mainframe application modernization to the “how”, using the Micro Focus modernization strategy for cloud.",
       desc="Destination Cloud campaign by +3 for Micro Focus application modernization: web, mobile, print and outdoor.",
       images=[("destination-cloud/b06.jpg", "Campaign key visual", "White arches on a green lawn under a blue sky with a cloud drifting through them"),
               statement("Campaign line", "Your journey to application modernization."),
               ("destination-cloud/visuals.jpg", "Visuals", "Six campaign visuals: clouds drifting over red steps, white arches on a lawn, grey steps, a grey spiral stair, a yellow stepped pyramid in sand, and red arches, all under blue skies", "inset"),
               statement("Three steps", ["Get cloud-ready", "Migrate and optimize", "Go cloud native"]),
               ("destination-cloud/b08.jpg", "Outdoor", "Destination Cloud billboard with red arches and a cloud on a tiled station wall"),
               ("destination-cloud/b03.jpg", "Mobile", "Destination Cloud pages on two phones"),
               ("destination-cloud/b04.jpg", "Display ads", "Destination Cloud banner ads placed on a web page, shown on a desktop display"),
               ("destination-cloud/b05.jpg", "Landing page", "Full-length Destination Cloud landing page with a three-step journey to the cloud", "inset"),
               ("destination-cloud/b07.jpg", "Print", "Magazine spread with a Destination Cloud advertisement on the right-hand page"),
               ("destination-cloud/social.jpg", "Social", "Two Destination Cloud posts in a social feed on tablets: a yellow stepped pyramid and a grey spiral stair", "half"),
               ("destination-cloud/email.jpg", "Email", "A Destination Cloud email banner with red steps and a cloud, and a small email signature banner", "half"),
               ("destination-cloud/booth.jpg", "Booth", "Event booth wall with white arches on a lawn and a cloud, and a person beside it for scale"),
               ("destination-cloud/b09.jpg", "Display banners", "Three tall Destination Cloud banners with a person standing beside them for scale")]),
  dict(slug="mini", title="MINI", client="MINI, concept",
       facts=[("Discipline", "Advertising"), ("Scope", "Concept adverts"), ("Touchpoints", "Print")],
       intro="MINI concept adverts.",
       desc="MINI concept adverts by +3: eleven print spreads.",
       images=[("mini/c01.jpg?v=3", "Peek-a-boo", "Magazine spread reading Peek-a-boo with a black Mini peeking in from the top corner"),
               ("mini/c06.jpg?v=7", "OG", "Magazine spread reading OG with a white classic Mini seen from the front, framed in silver", "half"),
               ("mini/c03.jpg?v=4", "Size matters", "Magazine spread reading Size matters with a Mini towing a caravan", "half"),
               ("mini/c04.jpg?v=3", "Fast", "Magazine spread reading Fast beside a close view of a Mini interior, framed in red", "half"),
               ("mini/c05.jpg?v=3", "X-Machina", "Magazine spread reading X-Machina with an orange and black Mini seen from above, a large white X on its roof, framed in orange", "half"),
               ("mini/c02.jpg?v=3", "Convert able", "Magazine spread reading Convert able with a white Mini convertible entering from the left", "half"),
              ("mini/c10.jpg?v=1", "Fun size", "Magazine spread reading Fun size with a chocolate brown classic Mini seen from the side, framed in brown", "half"),
               ("mini/c08.jpg?v=7", "Brit", "Magazine spread reading Brit with a green classic Mini with a Union Jack roof, framed in dark green", "half"),
               ("mini/c09.jpg?v=7", "Mr. Smith", "Magazine spread reading Mr. Smith with a white classic Mini painted in multicolor stripes, its back end running off the right edge, framed in pink", "half"),
               ("mini/c07.jpg?v=6", "Not a Mini", "Magazine spread reading Not a Mini with a pale blue Volkswagen Beetle seen from the side, framed in pale blue", "half"),
              ("mini/c11.jpg?v=1", "Tight spot", "Magazine spread reading Tight spot with a white Austin racing Mini with a large black spot on its door, framed in blue", "half")]),
  dict(slug="az", title="Andrew Zuckerman", client="Andrew Zuckerman",
       facts=[("Discipline", "Web design"), ("Scope", "Website design"), ("Touchpoints", "andrewzuckerman.com")],
       intro="Andrew Zuckerman website, co-created with David Meredith and Connor Boyack.",
       desc="andrewzuckerman.com by +3: website design for the photographer, co-created with David Meredith and Connor Boyack.",
       images=[("az/b04.jpg", "Photography", "Website page showing a zebra photographed on white"),
               ("az/b02.jpg", "Home", "Website home page with a small furry animal in the lower corner and the menu open"),
               ("az/c06.jpg", "Photography", "Website page showing a black cockatoo with its crest raised", "half"),
               ("az/c07.jpg", "Flora", "Four website pages, each showing a single flower or leaf", "half"),
               ("az/b03.jpg", "Sections", "Four website pages: a parrot in flight, a flower, a quotation and the word Wisdom"),
               ("az/c08.jpg", "Portraits", "Website page showing two men standing side by side", "half"),
               ("az/c09.jpg", "Portraits", "Four website pages, each showing a portrait on white", "half"),
               ("az/b05.jpg", "Creature", "Four website pages: a penguin, a portrait with a quotation, a squirrel and a dove in flight")]),
  dict(slug="sonny-rollins", title="Sonny Rollins Book", client="Concept",
       facts=[("Discipline", "Book design"), ("Scope", "Cover, layout, typography"), ("Touchpoints", "Print")],
       intro="A book design project: “Saxophone Colossus” is a captivating biography of the iconic jazz musician Sonny Rollins. Bob Blumenthal’s writing style paints a vivid picture of Rollins’ life, covering his humble beginnings in Harlem, collaborations with other jazz legends, and personal struggles. This book offers a deep exploration of the remarkable career of one of the most influential saxophonists in history.",
       desc="Saxophone Colossus book design by +3: cover, end sheets and spreads for a portrait of Sonny Rollins.",
       images=[("sonny-rollins/b03.jpg", "Cover", "Book cover: Saxophone Colossus, A Portrait of Sonny Rollins, with a black and white photo of a saxophonist"),
               ("sonny-rollins/b04.jpg", "End sheet", "Dark red striped end sheet pattern"),
               ("sonny-rollins/b05.jpg", "Contents", "Spread with a portrait in red holding a saxophone opposite the table of contents", "half"),
               ("sonny-rollins/b06.jpg", "Opening", "Spread with a stage photo opposite a page of large text", "half"),
               ("sonny-rollins/b07.jpg", "St. Thomas", "Chapter opener titled St. Thomas opposite a sepia portrait in sunglasses", "half"),
               ("sonny-rollins/b08.jpg", "Text", "Text spread set in two columns", "half"),
               ("sonny-rollins/b09.jpg", "Spreads", "Two open books: a close portrait, and a text page opposite a photo with a saxophone"),
               ("sonny-rollins/b10.jpg", "Strode Rode", "Chapter opener titled Strode Rode opposite a portrait with a saxophone", "half"),
               ("sonny-rollins/b11.jpg", "Text and image", "Text page opposite a black and white photo of hands on a saxophone", "half"),
               ("sonny-rollins/b12.jpg", "Image spread", "Full-spread profile portrait in sunglasses and a patterned headscarf"),
               ("sonny-rollins/b13.jpg", "Moritat", "Chapter opener titled Moritat opposite a portrait in a red coat", "half"),
               ("sonny-rollins/b15.jpg", "Appendix", "Appendix spread set in small type", "half"),
               ("sonny-rollins/b14.jpg", "Image spread", "Full-spread photo of the saxophonist playing, in profile"),
               ("sonny-rollins/b17.jpg", "Back cover", "Back cover with a colour profile portrait and the bell of a saxophone")]),
  dict(slug="goyo", title="Goyo", client="Goyo, concept",
       facts=[("Discipline", "Brand identity"), ("Scope", "Creative concept"), ("Touchpoints", "Logo, packaging, signage")],
       intro="Creative concept for goyo. Yogurt stop.",
       desc="Goyo frozen yogurt brand concept by +3: logo, packaging, flavor system and signage.",
       images=[("goyo/b01.jpg", "Logo", "Red goyo wordmark in a white circle on a mint background"),
               ("goyo/b03.jpg", "Flavors", "Six fruit photographs, each with the goyo ring mark: blueberry, raspberry, apricot, banana, kiwi and blackberry"),
               ("goyo/c02.jpg", "Cups", "Three frozen yogurt cups in green, yellow and teal with the goyo logo", "half"),
               ("goyo/c04.jpg", "Spoons and banners", "Three colored spoons beside two standing banners reading bliss and yum", "half"),
               ("goyo/b05.jpg", "Campaign", "Two delighted children with the red goyo logo between them")]),
  dict(slug="jcrew", title="J.Crew", client="J.Crew",
       facts=[("Discipline", "Editorial design"), ("Scope", "Catalog design, creative direction"), ("Touchpoints", "Print")],
       intro="J.Crew catalog design and creative direction, working with David Meredith.",
       desc="J.Crew catalog by +3: design and creative direction, working with David Meredith.",
       images=[("jcrew/b01.jpg", "Cover", "Catalog cover: a leg in grey flannel, a blue sock and a burgundy brogue"),
               ("jcrew/b02.jpg", "Opener", "Spread with pink text on a yellow page opposite a man in a blue blazer and yellow patterned trousers"),
               ("jcrew/b04.jpg", "Feature", "Spread with a blue page opposite a woman in a blue wrap top against floral wallpaper", "half"),
               ("jcrew/b05.jpg", "Pattern", "Full spread of a model repeated in rows wearing different outfits", "half"),
               ("jcrew/b03.jpg", "Product", "Two spreads of folded shirts, knitwear, a jacket and a sweater", "half"),
               ("jcrew/b07.jpg", "Story", "Two spreads of photographs: a beach, a boat and a woman in a white top", "half"),
               ("jcrew/b06.jpg", "Image spread", "Full-spread close photograph of a figure lying on a beach in white swimwear")]),
  dict(slug="absolut", title="Absolut", client="Absolut, concept",
       facts=[("Discipline", "Advertising"), ("Scope", "Ad concept"), ("Touchpoints", "Poster")],
       intro="Absolut Tube, an ad concept with the London Underground subway map.",
       desc="Absolut Tube by +3: an ad concept built on the London Underground map.",
       images=[("absolut/c01.jpg?v=2", "Absolut Tube.", "The line Absolut Tube. London Underground in white on grey"),
               ("absolut/c02.jpg?v=2", "Bottle", "Absolut Vodka bottle on a light background", "half"),
               ("absolut/c03.jpg?v=2", "Poster", "Poster with the London Underground lines forming a bottle shape above the line Absolut Tube.", "half")]),
  dict(slug="led-zeppelin", title="Led Zeppelin Book", client="Concept",
       facts=[("Discipline", "Book design"), ("Scope", "Cover, layout, typography"), ("Touchpoints", "Print")],
       intro="A book design project: “Good Times Bad Times” is a visually captivating biography of Led Zeppelin, featuring a trove of rare photos, artwork, and memorabilia. With commentary from band members and insiders, the book chronicles the band’s rise to fame and explores the highs and lows of their career, offering a fascinating glimpse into their world. Designed with David Meredith.",
       desc="Good Times Bad Times, a Led Zeppelin book design by +3 with David Meredith: cover, end sheets and spreads.",
       images=[("led-zeppelin/b05.jpg?v=2", "End sheet", "Wall of vintage concert ticket stubs on red"),
               ("led-zeppelin/b03.jpg?v=3", "Cover", "Black book cover reading Good Times Bad Times, with Bad in red"),
               ("led-zeppelin/b04.jpg", "Preface", "Spread with the band’s logotype on black opposite a page of text", "half"),
               ("led-zeppelin/b06.jpg", "Text and image", "Spread with a block of bold text opposite a colour concert photo", "half"),
               ("led-zeppelin/b07.jpg", "Image spread", "Full-spread black and white photo of a figure sitting in long grass"),
               ("led-zeppelin/b08.jpg", "Group portrait", "Spread with a black and white group portrait of four men", "half"),
               ("led-zeppelin/b09.jpg", "Photo pages", "Spread with two colour photos above captions", "half"),
               ("led-zeppelin/b10.jpg", "Image spread", "Dark full-spread portrait with a face half hidden by curly hair"),
               ("led-zeppelin/b11.jpg", "Text on black", "Spread with white text on black opposite a guitarist", "half"),
               ("led-zeppelin/b14.jpg", "Text on black", "Spread with a guitarist on stage opposite white text on black", "half"),
               ("led-zeppelin/b12.jpg", "Image spread", "Full-spread colour photo of a painted truck outside a large house"),
               ("led-zeppelin/b13.jpg", "Spreads", "Two open books showing live concert photographs"),
               ("led-zeppelin/b15.jpg", "Image spread", "Full-spread view from behind a drum kit over a huge stadium crowd"),
               ("led-zeppelin/b16.jpg", "Portraits", "Spread with three warm-toned portraits above columns of text", "half"),
               ("led-zeppelin/b18.jpg", "Pull quote", "Spread with a large bold quotation opposite a guitarist in a spotlight", "half"),
               ("led-zeppelin/b17.jpg", "Image spread", "Full-spread black and white photo of people dancing on a garden path"),
               ("led-zeppelin/b19.jpg", "Image spread", "Full-spread black and white photo of a singer on stage at a microphone")]),
  dict(slug="identities-1", title="Identities 1", client="Various",
       facts=[("Discipline", "Logo design"), ("Scope", "Logos and marks"), ("Touchpoints", "Identity")],
       intro="Misc logos.",
       desc="Identities 1 by +3: a collection of logos and marks for clients including PlayBox, Chris King, Goyo and Four Winds Interactive.",
       hero=dict(image="identities/faces.jpg", label="Identities 1", pos="50% 38%", color="#ffe500", alt="Black line drawing of overlapping faces on cream paper",
                 word="identities/1", cols=6, tiles=[f"identities-1/b{n:02d}.jpg" for n in (1, 8, 3, 10, 7, 4, 16, 14, 12, 9, 2, 17)]),
       images=[("identities-1/b10.jpg", "Comedy Bailout", "Round Route 66 badge with a caravan, white on black", "third"),
               ("identities-1/b01.jpg", "Cat Poncho Clothing", "Cat Poncho wordmark in a black circle", "third"),
               ("identities-1/b02.jpg", "Lacrosse West", "White head silhouette with an orange L/W dot", "third"),
               ("identities-1/b03.jpg", "ABO Plasma", "Three red circles", "third"),
               ("identities-1/b04.jpg", "Chris King Components", "Chris King in white on a black square", "third"),
               ("identities-1/b05.jpg", "B&B Attorneys at Law", "Buhman & Buhman set small in a thin rectangle", "third"),
               ("identities-1/b06.jpg", "Expressware Inc.", "Mark of three horizontal and three vertical bars", "third"),
               ("identities-1/b07.jpg", "Lego PlayBox", "Play Box in red inside a red outlined square", "third"),
               ("identities-1/b08.jpg", "Bee Happy Pediatrics", "Round Bee Happy Pediatrics badge with a bee, on black", "third"),
               ("identities-1/b09.jpg", "Comedy Bailout", "Comedy Bailout Tour lettering inside a black caravan shape", "third"),
               ("identities-1/b11.jpg", "Comedy Bailout", "The caravan badge in five colors", "third"),
               ("identities-1/b12.jpg", "Four Winds Interactive", "FWI in heavy grey letters", "third"),
               ("identities-1/b13.jpg", "Four Winds Interactive", "FWI in three versions: green gradient, black circle and outline", "third"),
               ("identities-1/b14.jpg", "Goyo Yogurt", "Red goyo wordmark in a pale circle", "third"),
               ("identities-1/b15.jpg", "Goyo Yogurt", "White ring mark with a small mint dot", "third"),
               ("identities-1/b16.jpg", "Xing Cycling", "White X in a black rounded diamond", "third"),
               ("identities-1/b17.jpg", "Umobile Technologies", "umo wordmark in white with an orange dot, on grey", "third"),
               ("identities-1/b18.jpg", "Umobile Technologies", "umo in an orange circle and in a dark circle", "third")]),
  dict(slug="identities-2", title="Identities 2", client="Various",
       facts=[("Discipline", "Logo design"), ("Scope", "Identity badges"), ("Touchpoints", "Identity")],
       intro="A variety of identity badges or logos.",
       desc="Identities 2 by +3: a collection of identity badges, most of them for cycling brands.",
       hero=dict(image="identities/faces.jpg", label="Identities 2", pos="50% 34%", zoom=1.55, origin="30% 52%", color="#ff4f9a", alt="Black line drawing of overlapping faces on cream paper",
                 word="identities/2", cols=5, tiles=[f"identities-2/c{n:02d}.jpg" for n in (1, 9, 3, 6, 5, 2, 10, 7, 4, 8)]),
       images=[("identities-2/c10.jpg", "Mad Dog Cycles", "Orange Mad Dog Cycles badge with a dog’s head", "half"),
               ("identities-2/c01.jpg", "Canyon Cycles", "Round grey Canyon Cycles badge", "half"),
               ("identities-2/c02.jpg", "Timpanogos Cyclery", "Dark hexagon Timp Cyclery badge", "half"),
               ("identities-2/c03.jpg", "Rocky Mountain Search", "Red dog with a white cross above the letters RMS", "half"),
               ("identities-2/c04.jpg", "SBR Cycles", "Green SBR Cycles shield", "third"),
               ("identities-2/c05.jpg", "Racer Cycle", "Mint cog-shaped Racer Cycle badge", "third"),
               ("identities-2/c06.jpg", "Rays Cycles", "Orange and black round badge with a letter R", "third"),
               ("identities-2/c07.jpg", "Noble Sports", "Red Noble Sports pennant badge", "third"),
               ("identities-2/c08.jpg", "Chickshop Bikes", "Round pink and grey mark of two birds", "third"),
               ("identities-2/c09.jpg", "ACMB Cycles", "Blue and magenta ACMB Cycles badge", "third")]),
  dict(slug="lw", title="Lacrosse/West", client="Lacrosse/West, concept",
       facts=[("Discipline", "Brand identity"), ("Scope", "Creative and concepts"), ("Touchpoints", "Logo, stationery, product, retail")],
       intro="Creative and concepts for Lacrosse/West.",
       desc="Lacrosse/West brand concept by +3: logo, identity, icons, product and retail.",
       images=[("lw/w04.jpg", "Brand image", "Lacrosse player in a helmet, lit from above against black"),
               ("lw/c01.jpg", "Mark", "White head silhouette with an orange L/W dot, on light grey", "half"),
               ("lw/c03.jpg", "Identity", "L/W wordmark, a dark business card and the Lacrosse/West name on orange", "half"),
               ("lw/w03.jpg", "Icons", "Five white icons on orange: two figures, a dog, a car and a van"),
               ("lw/c05.jpg", "Product", "Close view of a lacrosse net beside a black backpack with a stick", "half"),
               ("lw/c06.jpg", "Bottle and retail", "White water bottle with an orange cap beside a store display reading Get your head in the game", "half"),
               ("lw/w07.jpg?v=3", "Brand image", "Lacrosse player in a helmet holding a stick, in near darkness")]),
  dict(slug="3181", title="31/81", client="31/81 Photography",
       facts=[("Discipline", "Brand identity"), ("Scope", "Brand development"), ("Touchpoints", "Stationery, apparel, calendar, storefront")],
       intro="Brand development for 31/81 photography.",
       desc="31/81 photography brand development by +3: mark, stationery, apparel, calendar and storefront.",
       images=[("3181/b01.jpg?v=2", "Mark", "31/81 mark in white over rippling blue water"),
               ("3181/b03.jpg?v=2", "Stationery", "A silver camera beside 31/81 cards on a walnut board", "half"),
               ("3181/b04.jpg?v=2", "Apparel and chair", "Woman in a pale blue 31/81 sweatshirt beside a black director's chair with the mark", "half"),
               ("3181/b05.jpg?v=2", "Parts", "A camera taken apart, its pieces laid out in rows", "half"),
               ("3181/b06.jpg", "Calendar", "Four calendar pages, each with a photograph above the month", "half"),
               ("3181/b07.jpg", "Storefront", "Dark storefront with the 31/81 mark on the glass")]),
  dict(slug="novell", title="Novell", client="Novell",
       facts=[("Discipline", "Brand identity"), ("Scope", "Brand applications"), ("Touchpoints", "Stationery, icons, app, print")],
       intro="Novell misc brand applications.",
       desc="Novell brand applications by +3: mark, stationery, icons, app, badges, magazine and print.",
       images=[("novell/w01.jpg?v=2", "Mark", "Outlined Novell N mark on red"),
               ("novell/b01.jpg", "Stationery and signage", "Business cards above a line drawing of an office building with Novell signage"),
               ("novell/b02.jpg", "Guides", "Three red and white guide books standing upright", "half"),
               ("novell/b03.jpg?v=2", "Icons", "Three rows of round icons in red and grey", "half"),
               ("novell/b04.jpg", "App", "Novell Filr sign-in screens on three phones", "half"),
               ("novell/b05.jpg", "Badges", "Six ID badges for employees, visitors and contingent staff", "half"),
               ("novell/b07.jpg", "Connection online", "Connection magazine site on a laptop"),
               ("novell/b06.jpg", "Magazine", "Stack of Connection magazines", "half"),
               ("novell/b08.jpg", "Digital", "A news page on a phone and two laptops", "half"),
               ("novell/b09.jpg?v=2", "Brochure cover", "Brochure cover reading Open over the back of a man in a suit facing a chalkboard", "inset"),
               ("novell/b11.jpg", "Print, China", "Two brochure spreads set in Chinese"),
               ("novell/b10.jpg", "Print", "Two brochure spreads, one titled Open Enterprise")]),
  dict(slug="novell-2", title="Novell Campaign", client="Novell",
       facts=[("Discipline", "Campaign"), ("Scope", "Marketing campaign"), ("Touchpoints", "Web, tablet, outdoor, display")],
       intro="Working with Turnstyle and Tyler Bingham, developed “We know what your world looks like” Novell Marketing Campaign.",
       desc="Novell marketing campaign by +3 with Turnstyle and Tyler Bingham: We know what your world looks like.",
       images=[("novell-2/w01.jpg?v=2", "Campaign key visual", "Black and white city seen from above with the line Novell. Because we know what your world looks like."),
               ("novell-2/b03.jpg", "Website", "Campaign page on a desktop display beside a white coffee cup with a red N", "half"),
               ("novell-2/b05.jpg", "Outdoor", "A framed campaign poster and a bus-shelter poster, each with a portrait", "half"),
               ("novell-2/b01.jpg", "Tablet", "Campaign pages on two tablets with statistics in red"),
               ("novell-2/b02.jpg", "Landing page", "Top of the dark campaign landing page with a video and the line Discover 6 IT trends", "half"),
               ("novell-2/b04.jpg", "Product page", "Product page headed Your world is on the move, with devices and three features", "half"),
               ("novell-2/b06.jpg", "Display banners", "Three tall campaign banners, each with a portrait")]),
  dict(slug="attachmate", title="Attachmate", client="Attachmate",
       facts=[("Discipline", "Brand identity"), ("Scope", "Creative direction, visual brand"), ("Touchpoints", "Web, product, print")],
       intro="Working with Tyler Bingham, creative direction and visual brand development.",
       desc="Attachmate visual brand by +3 with Tyler Bingham: imagery, product marks, web, print and merchandise.",
       images=[("attachmate/b01.jpg", "Brand imagery", "Collage of photographs and teal and green colour blocks labelled Proven, Human, Fresh and Modern"),
               ("attachmate/b02.jpg", "Product marks", "Attachmate Databridge mark beside a sign-in screen and three small product marks"),
               ("attachmate/b03.jpg", "Website", "Home page on a desktop display with a white helmet and the line Use protection", "half"),
               ("attachmate/b04.jpg", "Website", "A dark product page on a desktop display with the line Capture the power of legacy", "half"),
               ("attachmate/b05.jpg", "Tablet", "Site pages on two tablets, one with an astronaut and the line No exposure"),
               ("attachmate/b06.jpg", "Case study", "Two printed pages, one with a worker in a hard hat at a plant", "half"),
               ("attachmate/b07.jpg", "Brochure covers", "Two brochure covers with diamond line marks on grey and on a blue to green gradient", "half"),
               ("attachmate/b08.jpg", "Brochure spread", "Teal spread of a data centre aisle with the line Your legacy just became your future", "half"),
               ("attachmate/b09.jpg", "Brochure spread", "Spread with the line If it ain’t broke, emulate it beside a seated man", "half"),
               ("attachmate/b10.jpg", "Merchandise", "Black cycling jersey, a name badge and a white mug with the Attachmate mark")]),
  dict(slug="simplifile", title="Simplifile", client="Simplifile",
       facts=[("Discipline", "Brand identity"), ("Scope", "Visual brand"), ("Touchpoints", "Posters, outdoor, print, web")],
       intro="Working with Tyler Bingham, developed the Simplifile visual brand.",
       desc="Simplifile visual brand by +3 with Tyler Bingham: mark, pattern, the Simplifile smile, posters, outdoor, print and web.",
       images=[("simplifile/b01.jpg", "Mark", "Simplifile mark in white over a pale desk with a cup and notebook"),
               ("simplifile/b02.jpg", "Pattern", "Triangles in green, teal and navy above the line E-recording made simple", "half"),
               ("simplifile/b03.jpg", "The Simplifile smile", "A simple white smile on green", "half"),
               ("simplifile/b04.jpg", "State posters", "Three posters with smiling Texas, Florida and Idaho shapes"),
               ("simplifile/b05.jpg", "Portraits", "Black and white portraits of seven people", "half"),
               ("simplifile/b06.jpg", "Outdoor", "Three bus-shelter posters with tinted portraits", "half"),
               ("simplifile/b07.jpg", "Brochure", "Green and white brochure spreads with a portrait of an older man", "half"),
               ("simplifile/b08.jpg", "Merchandise", "A name badge and two green T-shirts with the mark and an Idaho shape", "half"),
               ("simplifile/b09-mugs.jpg", "Mugs", "Two white mugs, one with a smiling green Texas shape and one with the Simplifile logo", "half"),
               ("simplifile/b09-web.jpg", "Website", "Simplifile home page on a tablet, with the headline Did you know a file can make me smile?", "half")]),
  dict(slug="susecon", title="SUSECON", client="SUSE",
       facts=[("Discipline", "Event identity"), ("Scope", "Brand development, website"), ("Touchpoints", "Web, signage, outdoor, apparel")],
       intro="Brand development for SUSE Linux event, and website.",
       desc="SUSECON event identity by +3: mark, website, signage, outdoor, apparel and posters.",
       images=[("susecon/w01.jpg", "Next stop, Nuremberg", "Black and white train station with the line Next stop / Nuremberg Germany"),
               ("susecon/b02.jpg", "Badge and T-shirt", "A name badge beside a man in a green SUSECON T-shirt", "half"),
               ("susecon/b05.jpg", "Caps, drive and banners", "Two caps, a USB drive and two tall welcome banners", "half"),
               ("susecon/b03.jpg", "Website", "Event site on a desktop display", "half"),
               ("susecon/b04.jpg", "Home page", "Event home page reading 3 Days. Everything Linux. above a Stay informed sign-up", "half"),
               ("susecon/b06.jpg", "Flags and app", "Pole flags beside the event app on three phones", "half"),
               ("susecon/b07.jpg", "Poster and outdoor", "A person holding up a green poster beside a bus-shelter poster", "half"),
               ("susecon/b01.jpg", "SUSECON 14", "White SUSECON 14 mark on a teal to green gradient")]),
  dict(slug="center7", title="Center7/INC", client="Center7/INC",
       facts=[("Discipline", "Brand identity"), ("Scope", "Complete brand solution"), ("Touchpoints", "Stationery, ads, event, brochure")],
       intro="This was a complete brand solution completed for Center7/INC. Designed with Chris Taylor.",
       desc="Center7/INC brand solution by +3: mark, stationery, ads, event banners, product sheets and brochure.",
       images=[("center7/lead.jpg", "Mark", "Center7/INC mark in white on blue"),
               ("center7/wide06.jpg", "Event banners", "Five hanging banners with black and white photos of men in suits", "wide"),
               ("center7/b02.jpg", "Stationery", "Letterhead, envelope and business cards", "third"),
               ("center7/b03.jpg", "Ad", "Ad headed Solutions to liberate your soul with a black and white street photo", "third"),
               ("center7/b04.jpg", "Ad", "Ad headed You’re free to choose with a man standing at a fork in the road", "third"),
               ("center7/b05.jpg", "Ad", "Ad headed Freedom, it’s not just a state of mind with a man sitting by water", "third"),
               ("center7/b07.jpg", "APPCenter", "Product sheet with a man pushing another in a shopping cart beside a blue letter A", "quarter"),
               ("center7/b08.jpg", "PROFITCenter", "Product sheet with a man in a shopping cart beside an orange letter P", "quarter"),
               ("center7/b09.jpg", "PILOTCenter", "Product sheet with a man holding a briefcase beside a green letter P", "quarter"),
               ("center7/b10.jpg", "Product sheet, back", "Text page with a green band across the top", "quarter"),
               ("center7/b12.jpg", "Folder", "Open blue and grey folder holding a brochure", "third"),
               ("center7/wide15.jpg", "US>U", "Spread with a man pushing another in a shopping cart opposite a grey page", "wide"),
               ("center7/b13.jpg", "Brochure cover", "Brochure cover with a man in a dark suit", "quarter"),
               ("center7/b14.jpg", "E2U", "Spread with a pale blue page opposite the heading E2U", "quarter"),
               ("center7/b17.jpg", "E2B", "Spread headed E2B with a man in a suit seen from behind", "quarter"),
               ("center7/b18.jpg", "V2R", "Spread headed V2R with a man sitting in a shopping cart", "quarter"),
               ("center7/b16.jpg", "Spread", "Spread with a headless dark suit holding papers above an office block", "third"),
               ("center7/b19.jpg", "End", "Closing spread with a pale blue page and the word End", "third"),
               ("center7/b20.jpg", "Back cover", "Blue back cover with pale bars", "third")]),
  dict(slug="klein", title="Klein Bicycles", client="Klein Bicycles",
       facts=[("Discipline", "Brand identity"), ("Scope", "Rebrand, product brochure"), ("Touchpoints", "Brochure")],
       intro="Klein rebrand and product brochure design. Designed with Chris Taylor.",
       desc="Klein Bicycles rebrand and product brochure by +3.",
       images=[("klein/lead.jpg", "Mark", "Klein mark in white on orange"),
               ("klein/b02.jpg", "Cover", "Brochure cover with part of a bicycle wheel and BE.01", "third"),
               ("klein/wide05.jpg", "Spread", "Black and white photo of two bare feet and a hand holding a wrench", "wide"),
               ("klein/b03.jpg", "Opening", "Spread with an orange page opposite the numbers 20 and 01", "third"),
               ("klein/b04.jpg", "Spread", "Spread with a black and white photo of a twisting figure", "third"),
               ("klein/b06.jpg", "Proven", "Text spread with a man in goggles at the foot of the page", "third"),
               ("klein/b07.jpg", "Process", "Crash-test dummy head beside a photo of a frame tube", "quarter"),
               ("klein/b08.jpg", "Process", "Spread with small parts photos and columns of text", "quarter"),
               ("klein/b09.jpg", "Driven", "Spread with a black and white portrait of a bare-chested man", "quarter"),
               ("klein/b13.jpg", "Cranks", "Crank arms in a column beside a black and white photo", "quarter"),
               ("klein/b10.jpg", "Headsets", "Section opener with a blue page", "quarter"),
               ("klein/b11.jpg", "Frames", "Section opener with a yellow page", "quarter"),
               ("klein/b12.jpg", "Cranks", "Section opener with a slate page", "quarter"),
               ("klein/b15.jpg", "The end", "Closing spread with an orange page", "quarter"),
               ("klein/wide14.jpg", "Spread", "Black and white photo of a bare rider on a track bike", "wide"),
               ("klein/b16.jpg", "Back cover", "White back cover with the Klein mark", "third")]),
  dict(slug="kuali", title="Kuali", client="Kuali",
       facts=[("Discipline", "Brand identity"), ("Scope", "Identity system"), ("Touchpoints", "Stationery, events, print")],
       intro="Brand identity for Kuali, an education software company. A friendly green wordmark and a set of geometric K shapes carry across business cards, flags, an event stand, badges and print, under lines like “Inspired Education Starts with Kuali.”",
       desc="Kuali brand identity by +3: mark, stationery, flags, event stand, badges and print.",
       images=[("kuali/lead.jpg?v=2", "Mark", "Kuali wordmark in white on green with a faint pattern of K shapes"),
               ("kuali/w05.jpg?v=3", "Event stand", "Exhibition stand with a pull-up banner, a counter and a wall showing a dog and the line Educations Best Friend", "half"),
               ("kuali/w03.jpg?v=2", "Business cards", "Two business cards, one green and one white with a green K", "half"),
               ("kuali/w04.jpg", "Flags", "Three hanging flags with geometric K shapes and short headlines", "half"),
               ("kuali/w06.jpg?v=2", "Badges", "Two name badges on lanyards, one white and one grey", "half"),
               ("kuali/w07.jpg?v=2", "Print", "Three book covers with geometric K shapes in green and blue")]),
  dict(slug="marimekko", title="Marimekko", client="Marimekko",
       facts=[("Discipline", "Packaging"), ("Scope", "Packaging"), ("Touchpoints", "Boxes, tags, bags")],
       intro="Packaging for Marimekko. Boxes, tags and a shopping bag are built around bold poppy and wave patterns in blue, red and black, with a quiet lowercase wordmark. Designed with Hannah Decker.",
       desc="Marimekko packaging by +3: boxes, tags, pattern and shopping bag.",
       images=[("marimekko/w01.jpg", "Mark", "Black and white profile of a woman in a wide-brimmed hat with the Marimekko wordmark"),
               ("marimekko/w03.jpg?v=2", "Boxes", "Three patterned boxes in blue, red and black", "half"),
               ("marimekko/w04.jpg?v=2", "Tags", "Black, white and red tags laid in a row", "half"),
               ("marimekko/w06.jpg", "Shopping bag", "White paper bag with a band of red poppy pattern and the Marimekko wordmark"),
               ("marimekko/w05.jpg", "Pattern", "Large red and orange poppies with black centres on pink")]),
  dict(slug="wonderland", title="Wonderland", client="Wonderland",
       facts=[("Discipline", "Editorial"), ("Scope", "Magazine design"), ("Touchpoints", "Covers, features")],
       intro="Editorial design for Wonderland magazine: two covers and a run of feature spreads that pair large black and white portraits with oversized type and shots of red, pink and purple. Designed with Hannah Decker.",
       desc="Wonderland magazine design by +3: covers and feature spreads.",
       images=[("wonderland/w01.jpg", "Covers", "Two Wonderland covers, one with a pink-haired figure holding an ice cream and one with a pale face on black"),
               ("wonderland/w04.jpg?v=3", "Feature opener", "Spread with a woman in a black dress opposite a large letter M", "third"),
               ("wonderland/w05.jpg?v=3", "Feature", "Spread with a close portrait opposite columns of text", "third"),
               ("wonderland/w06.jpg?v=3", "Feature", "Spread with text opposite a grid of four photos and a pull quote", "third"),
               ("wonderland/w07.jpg?v=3", "Feature", "Spread with a pull quote opposite a figure in a red coat on red", "third"),
               ("wonderland/w08.jpg?v=3", "Feature", "Spread with a laughing black and white portrait opposite text", "third"),
               ("wonderland/w09.jpg?v=3", "Feature opener", "Dark spread in purple and pink with a headline and a portrait", "third"),
               ("wonderland/w10.jpg?v=3", "Feature", "Spread with a black and white portrait opposite pink text on black", "third"),
               ("wonderland/w11.jpg?v=3", "Feature", "Black spread with very large white numerals 007", "third"),
               ("wonderland/w12.jpg?v=3", "Feature", "Spread with a reclining figure in black under a pink and purple pull quote", "third")]),
  dict(slug="8kinds", title="8 Kinds of Wonderful", client="Novell",
       facts=[("Discipline", "Editorial"), ("Scope", "Brochure"), ("Touchpoints", "Print")],
       intro="A Novell brochure built on the number eight: eight colored circles, eight numbered offers, and a cover that invites readers to “see the color of saving.”",
       desc="8 Kinds of Wonderful, a Novell brochure by +3: cover, eight numbered offers and back cover.",
       images=[("8kinds/lead.jpg", "Cover", "Brochure cover titled 8 Kinds of Wonderful with a woman wearing a red nose"),
               ("8kinds/b01.jpg?v=3", "Eight is great", "Spread with eight numbered circles in different colors", "half"),
               ("8kinds/b03.jpg", "Back cover", "Spread with a red page of white text opposite a mint page", "half"),
               ("8kinds/b04.jpg", "Offers", "Two spreads, each with a black page opposite a numbered offer", "half"),
               ("8kinds/b05.jpg", "Offers", "Six small spreads, each with a numbered offer", "half")]),
  dict(slug="chester-zoo", title="Chester Zoo", client="Chester Zoo",
       facts=[("Discipline", "Brand identity"), ("Scope", "Identity, visitor guide, signage"), ("Touchpoints", "Icons, guide, map, tickets, banners, wayfinding, badges")],
       intro="Brand identity for Chester Zoo: a bold rounded mark, a family of twelve animal icons in bright colors, and a visitor guide with color-coded sections and an illustrated map.\n\nTickets, banners, wayfinding and badges carry the same icons and colors through the visit. Designed with Hannah Decker.",
       desc="Chester Zoo brand identity by +3: mark, animal icons, visitor guide, map, tickets and signage.",
       images=[("chester-zoo/z21.jpg", "Mark", "Red macaw holding its foot to its beak, with the Chester Zoo mark in white"),

               chapter("Identity"),
               ("chester-zoo/z01.jpg", "Mark", "Chester Zoo mark in black, in two arrangements"),
               ("chester-zoo/z02.jpg", "Gotham Rounded", "Alphabet and numerals in Gotham Rounded, white on red", "third"),
               ("chester-zoo/z03.jpg", "Animal icons", "Twelve black animal icons in a grid", "third"),
               ("chester-zoo/z04.jpg", "Exhibit colors", "Twelve ring marks, each in two colors", "third"),

               chapter("Visitor guide"),
               ("chester-zoo/z05.jpg", "Cover", "Red guide cover with the zoo mark beside a back cover in a red and green pattern", "half"),
               ("chester-zoo/z06.jpg", "Welcome", "Spread with a green giraffe icon on purple opposite the words Welcome to the Chester Zoo", "half"),
               ("chester-zoo/z07.jpg", "Exhibits", "Close view of a yellow spread headed Exhibits with round animal icons"),
               ("chester-zoo/z08.jpg", "Plains", "Blue spread headed Plains with two gazelles and a zebra", "half"),
               ("chester-zoo/z12.jpg", "Wetlands", "Green spread headed Wetlands with a frog and a tortoise", "half"),
               ("chester-zoo/z09.jpg", "Forest", "Close view of a green spread headed Forest with a macaw and an elephant"),
               ("chester-zoo/z10.jpg", "Desert, Shrublands, Rainforest, Tundra", "Four spreads in orange, red, teal and green, with a vulture, a lion, a mandrill and a bear", "half"),
               ("chester-zoo/z14.jpg", "Outback, Woodlands, Grasslands, Freshwater", "Four spreads in coral, blue, purple and pink, with a kangaroo, a rhino, a sea lion and a flamingo", "half"),
               ("chester-zoo/z13.jpg", "Savanna", "Close view of a yellow spread headed Savanna with a crane and a giraffe"),

               chapter("Map"),
               ("chester-zoo/z11.jpg", "Map", "Folded illustrated zoo map in blue and green with numbered markers"),

               chapter("Signage"),
               ("chester-zoo/z17.jpg", "Street banners", "Four pairs of pole banners with animal icons beside a photo of two banners on a lamp post", "half"),
               ("chester-zoo/z18.jpg", "Welcome banners", "Hanging banners reading Welcome to the Chester Zoo, one with a red monkey and one with an orange camel", "half"),
               ("chester-zoo/z19.jpg", "Wayfinding", "Three wayfinding signs with exhibit names, icons and arrows beside a photo of them in place", "half"),
               ("chester-zoo/z20.jpg", "Badges", "Four round pin badges with animal icons and the zoo mark", "half"),

               chapter("Tickets"),
               ("chester-zoo/z15.jpg", "Tickets", "Striped tickets and ticket stubs in several colors"),
               ("chester-zoo/z16.jpg", "Ticket pattern", "Tickets in many colors laid edge to edge on a diagonal")]),
  dict(slug="nixie", title="Nixie", client="Nixie",
       facts=[("Discipline", "Brand identity"), ("Scope", "Identity, campaign"), ("Touchpoints", "Product, wearable, outdoor")],
       intro="Brand identity and campaign for Nixie, a small camera drone. “A world of outside” speaks to the learner, the adventurer, the dreamer and the traveler, and carries through to the watch app, posters and a billboard.",
       desc="Nixie brand identity by +3: mark, campaign, wearable and outdoor.",
       images=[("nixie/w01.jpg", "A world of outside", "Man asleep in an orange hammock by a lake, with the line A world of outside"),
               ("nixie/w03.jpg", "Mark", "Nixie wordmark in white on a pink to orange gradient"),
               ("nixie/w04.jpg?v=4", "For the learner", "Crowd in front of a glass pyramid and a palace", "half"),
               ("nixie/w05.jpg?v=4", "For the adventurer", "Climber standing on a snowy ridge above mountains", "half"),
               ("nixie/w06.jpg?v=5", "For the dreamer", "Smiling woman in a red hat looking out of a van window", "half"),
               ("nixie/w07.jpg?v=4", "For the traveler", "Hitchhiker with a backpack holding out a thumb on a forest road", "half"),
               ("nixie/w08.jpg", "Product", "Two small camera drones on pale grey"),
               ("nixie/w09.jpg", "Watch", "Smartwatch with a round red control screen", "half"),
               ("nixie/w10.jpg", "Outdoor", "Two bus-shelter posters with portraits", "half"),
               ("nixie/w11.jpg", "Billboard", "Large building billboard with a man blowing a kiss and the line Capturing lifes greatest moments"),
               ("nixie/w12.jpg", "Life flies by", "Forest road seen from above with the line Life flies by")]),
  dict(slug="pero", title="Pero", client="Pero",
       facts=[("Discipline", "Brand identity"), ("Scope", "Identity, packaging"), ("Touchpoints", "Packaging, apparel, posters")],
       intro="Brand identity and packaging for Pero, a coffee substitute. A soft wordmark, four flavor colors (mint, hazelnut, original and vanilla) and black tins, with posters built on the line “I am not coffee.” Designed with Hannah Decker.",
       desc="Pero brand identity by +3: mark, packaging, flavor colors, apparel and posters.",
       images=[("pero/w01.jpg", "Mark", "Pero wordmark in white on black with a faint pattern of rounded shapes"),
               ("pero/w03.jpg", "Tin, original", "Pale grey tin labelled Pero coffee substitute original", "half"),
               ("pero/w04.jpg", "Flavors", "Four color bands labelled mint, hazelnut, original and vanilla", "half"),
               ("pero/w06.jpg", "Tins", "Three black Pero tins in a row", "half"),
               ("pero/w07.jpg", "Tin, back", "Back of a black tin with text and a mint side panel", "half"),
               ("pero/w08.jpg", "Poster", "Poster of a hand holding a black cup with the line I am not coffee", "half"),
               ("pero/w09.jpg", "Poster", "White poster headed The perfect break from coffee with a pile of grounds", "half"),
               ("pero/w05.jpg", "Apparel", "Man in a dark Pero T-shirt against a warm grey wall")]),
  dict(slug="slab", title="Slab", client="Slab",
       facts=[("Discipline", "Brand identity"), ("Scope", "Identity system"), ("Touchpoints", "Icons, packaging, signage, app")],
       intro="Brand identity for Slab. The mark is a circle with one quarter cut out, and a set of round icons in the same spirit runs across cups, bags, apparel, signage, the interior and an app.",
       desc="Slab brand identity by +3: mark, icons, packaging, signage, interior and app.",
       images=[("slab/w01.jpg", "Mark", "White circle with a quarter cut out, on orange"),
               ("slab/w03.jpg?v=2", "Space", "Timber-roofed room with people at tables and a round black Slab mark over it", "half"),
               ("slab/w04.jpg?v=2", "Cups", "Two white cups with straws, one with a black Slab mark and one with the orange mark", "half"),
               ("slab/w06.jpg?v=2", "Icons", "Three round white icons on grey", "half"),
               ("slab/w05.jpg?v=3", "Icons and T-shirt", "Rows of round icons beside a man in a black printed T-shirt", "half"),
               ("slab/w07.jpg?v=2", "Beanie and signage", "Grey beanie beside two photos of Slab signs", "half"),
               ("slab/w09.jpg?v=2", "App and bags", "Phone with an orange app screen beside two paper bags", "half"),
               ("slab/w08.jpg?v=3", "Interior", "Stone wall with Slab cards beside a dining room with tables and chairs")]),
  dict(slug="sprouts", title="Sprouts", client="Sprouts Farmers Market",
       facts=[("Discipline", "Brand identity"), ("Scope", "Identity system"), ("Touchpoints", "Badges, vehicle, signage")],
       intro="Brand identity for Sprouts Farmers Market: a badge mark with a small truck, extended into a color-coded family of badges and applied to delivery trucks, signage and totes.",
       desc="Sprouts Farmers Market brand identity by +3: badge mark, color system, truck, signage and tote.",
       images=[("sprouts/w01.jpg", "Mark", "White Sprouts Farmers Market badge on red"),
               ("sprouts/w03.jpg", "Badge system", "Grid of small badges in many colors beside one large black badge", "half"),
               ("sprouts/w04.jpg", "Departments", "Six badges in pink, green, yellow, orange, blue and brown", "half"),
               ("sprouts/w05.jpg", "Badge", "Red Sprouts Farmers Market badge on pale grey", "half"),
               ("sprouts/w07.jpg", "Sign and tote", "Red hanging sign on a building beside a white tote bag with a black badge", "half"),
               ("sprouts/w06.jpg", "Truck", "Delivery truck with a red Sprouts panel along its side")]),
  dict(slug="basic", title="Basic", client="Basic",
       facts=[("Discipline", "Packaging"), ("Scope", "Packaging system"), ("Touchpoints", "Bottles, cartons, cans, pouches")],
       intro="Packaging for Basic, a range of everyday goods. One plain system (a letter B, a simple icon and a single accent color) runs across bottles, cartons, cans and pouches, from stock and milk to coffee and cleaning products.",
       desc="Basic packaging by +3: one system across bottles, cartons, cans and pouches.",
       images=[("basic/w01.jpg", "Mark", "Basic wordmark in white on a dark band above pale grey"),
               ("basic/w03.jpg", "Stock, black", "Three black bottles with a cow, a pig and a chicken", "half"),
               ("basic/w04.jpg", "Stock, silver", "Three silver bottles with a cow, a pig and a chicken", "half"),
               ("basic/w05.jpg", "Cleaning", "Spray bottle and two small bottles with green, blue and yellow bands", "third"),
               ("basic/w06.jpg", "Dry goods", "Two tan boxes, one of spaghetti and one of crackers", "third"),
               ("basic/w07.jpg", "Milk", "Three white cartons with green, blue and brown cows", "third"),
               ("basic/w08.jpg", "Water", "Three white cartons with green, black and blue drops", "third"),
               ("basic/w09.jpg", "Oil and spices", "Olive oil tin beside four small spice jars", "third"),
               ("basic/w10.jpg", "Drinks", "Three silver cans with a bolt, a share symbol and a cross", "third"),
               ("basic/w11.jpg", "Coffee", "Two pouches, one black and one white, with coffee beans", "half"),
               ("basic/w12.jpg", "Juice", "Three white cartons with red and orange fruit", "half")]),
  dict(slug="movo", title="Movo", client="Movo, concept", lead_pos="50% 12%", accent="#fe6c30",
       facts=[("Discipline", "Brand identity"), ("Scope", "Brand, app design"), ("Touchpoints", "App, outdoor, apparel, social")],
       intro="Say hi to movo: an AI-powered travel platform that learns your preferences and automatically creates personalized trips, adjusts itineraries instantly, and handles bookings, recommendations, and travel disruptions.\n\nMost travel tools focus on booking. Few focus on becoming a trusted travel companion. The positioning, “The AI that knows how you travel”, makes the brand feel less like a booking platform and more like an AI co-pilot for life experiences.",
       desc="Movo, a concept brand and app by +3: the AI that knows how you travel. Identity, imagery, out-of-home, apparel and app design.",
       images=[
         ("movo/hero.jpg?v=2", "Brand imagery", "Two cyclists in orange riding past a red wall"),

         chapter("Foundation"),
         note("Why movo exists", "To remove the stress of travel planning and help people experience the world in ways that feel uniquely theirs."),
         note("Mission", "Use AI to transform travel planning from a tedious task into an inspiring experience."),
         note("Vision", "A future where every journey feels personally designed."),
         ("movo/logo.jpg", "Logo", "Movo logo in white on orange", "third"),
         ("movo/archetype.png", "Archetype wheel", "Wheel of twelve brand archetypes with the Explorer segment marked in orange", "third"),
         note("Archetype", "Primary, the Explorer: freedom, discovery, adventure. The goal is to help people experience more of the world. Secondary, the Sage: knowledge, guidance, insight. The goal is to provide trustworthy recommendations."),

         chapter("Imagery"),
         ("movo/photo-01.jpg", "Centered, symmetrical, saturated", "Two travelers with orange cases against a teal wall with two red fish", "third"),
         ("movo/photo-03.jpg", "", "A couple in yellow coats with luggage and a dog before a yellow hotel", "third"),
         ("movo/photo-05.jpg", "", "Two young travelers standing in a cobbled street", "third"),
         ("movo/photo-09.jpg", "", "Two people in orange suits with orange cases and a pale blue scooter", "third"),
         ("movo/photo-11.jpg", "", "Three travelers in coats with cases and a cat before a blue door", "third"),
         ("movo/photo-15.jpg", "", "Two travelers with orange backpacks facing orange and blue doors", "third"),
         strip("More imagery · select one to enlarge",
               ("movo/more-01", "A man in an orange suit and a woman in a spotted dress with a suitcase, against a teal wall of orange fish"),
               ("movo/more-02", "A couple in yellow and tweed with green luggage and a dog before Big Ben"),
               ("movo/more-03", "A traveler with an orange backpack facing a grand pale building across a pool"),
               ("movo/more-04", "Two figures in dark coats with suitcases between tall hedges"),
               ("movo/more-05", "A girl with a backpack standing between tall hedges"),
               ("movo/more-06", "A woman in a yellow coat holding a green suitcase on a garden path"),
               ("movo/more-07", "A traveler with a cream suitcase at a pink hotel desk marked Tokyo"),
               ("movo/more-08", "A couple in black, each holding a green suitcase, by the sea"),
               ("movo/more-09", "A couple in yellow and orange with stacked luggage before pastel apartment blocks"),
               ("movo/more-10", "A woman in a gold patterned coat beside an orange trunk, against a green wall of fish"),
               ("movo/more-11", "Three travelers sitting on a curb with luggage, facing two teal buses"),
               ("movo/more-12", "Two travelers with pink backpacks on pink scooters against a blue sky"),
               ("movo/more-13", "Two travelers in yellow with red cases before a door painted as a yellow fish"),
               ("movo/more-14", "A couple in yellow and green coats with luggage and a large frog on a city street")),

         chapter("Supergraphics"),
         ("@html", '''      <figure class="half"><canvas class="movo-sg" data-kind="dots" role="img" aria-label="Animated field of dots in the brand colors that swell near the pointer"></canvas><figcaption class="label">Dots · move over it, click for a bloom</figcaption></figure>
      <figure class="half"><canvas class="movo-sg" data-kind="bands" role="img" aria-label="Animated vertical bands in the brand colors that reach toward the pointer"></canvas><figcaption class="label">Bands · move over it, click for a ripple</figcaption></figure>
      <script src="../movo-supergraphics.js" defer></script>'''),

         chapter("Examples"),
         ("movo/billboard.jpg", "Out-of-home", "Wide station billboard in pink reading Your Smart Travel Companion", "half"),
         ("movo/airport.jpg", "Airport display", "Tall airport screen with a woman in yellow in a hedge garden", "half"),
         ("movo/cardigan.jpg", "Apparel", "Orange cardigan over a white Movo T-shirt", "half"),
         ("movo/merch.jpg", "Merchandise", "Orange tote, watch, pouch, beanie and luggage tags", "half"),
         ("movo/suitcase.jpg", "Luggage", "Orange hard-shell suitcase with a white Movo logo", "half"),
         ("movo/instagram.jpg", "Social", "Three social posts with travelers above green, yellow and orange bands", "half"),

         chapter("App"),
         ("movo/phone-hand.jpg?v=3", "The app", "Hand holding a phone showing bands of orange, pink and yellow with the Movo logo"),
         ("movo/flow.png?v=2", "App flow", "Flow diagram of the app from welcome through taste check to trips and the day plan", "wide"),
         ("@fig", '''      <div class="movo-row">
        <figure>
          <img src="../images/work/movo/screens-splash.png?v=2" alt="Three splash screens: the movo mark on orange, then on stripes of pink, gold, cream and olive" width="3368" height="822" loading="lazy">
          <figcaption class="label"><b>{n}</b> Splash</figcaption>
        </figure>
        <div class="note"><span class="label">See it live</span><p><a href="https://dgroomusa.github.io/movo/movo-prototype.html">The app prototype →</a></p></div>
      </div>'''),
         ("movo/screens-dark.png?v=3", "Onboarding, dark", "Five onboarding screens in dark mode: a welcome, then a quick taste check", "inset"),
         ("movo/screens-light-1.png?v=3", "Planning, light", "Six planning screens in light mode", "inset"),
         ("movo/screens-light-2.png?v=3", "The trip, light", "Five trip screens in light mode", "inset"),
         chapter("Brand flip"),
         ("@html", '''      <figure><video class="movo-video" src="../images/work/movo/brand-flip.mp4" poster="../images/work/movo/brand-flip-poster.jpg" controls muted loop playsinline preload="none"></video><figcaption class="label">The whole brand, one slide a second</figcaption></figure>'''),
       ]),
  dict(slug="oktiv", title="Oktiv", client="Oktiv", accent="#ff5146",
       facts=[("Discipline", "Brand identity"), ("Scope", "Brand strategy, identity"), ("Touchpoints", "Logo, color, type, applications")],
       intro="Oktiv is the modern operating platform for title and escrow professionals, bringing clarity, automation, and confidence to every real estate closing.\n\nThe brand exists to empower the people behind every closing with software that removes complexity, builds confidence, and helps every transaction move forward with certainty.",
       desc="Oktiv brand identity by +3: strategy, logo, color, typography, graphic elements and applications for title and escrow software.",
       images=[
         ("oktiv/app2.jpg?v=3", "App", "Hand holding a phone with a coral Oktiv screen"),

         chapter("Foundation"),
         note("Purpose", "To modernize title and escrow operations so professionals can focus on people instead of paperwork."),
         note("Vision", "A future where every real estate closing is effortless, transparent, and trusted."),
         note("Mission", "Build software that helps title professionals close faster, serve better, and grow confidently."),

         chapter("Identity"),
         ("oktiv/logo1.jpg?v=3", "Logo", "Oktiv logo in coral on white and on black", "third"),
         ("oktiv/colors.jpg?v=2", "Palette", "Coral, pale blue and cream blocks above secondary pinks, blues, olives and a row of neutrals", "third"),
         ("oktiv/type1.jpg", "Archivo", "Alphabet and numerals set in Archivo, in regular, medium and semi bold", "third"),

         chapter("Elements"),
         ("oktiv/elements.jpg", "Shapes", "Rows of round and pill shapes: rings, discs and clusters of dots", "half"),
         ("oktiv/maskot.jpg", "Mascot", "Three small octopus marks in grey, the last in outline", "half"),
         ("oktiv/pattern1.jpg", "Pattern", "Dark pattern of stacked horizontal bars", "third"),
         ("oktiv/pattern3.jpg", "Pattern", "Halftone dot waves in white and in dark grey", "third"),
         ("oktiv/pattern2.jpg", "Form", "Curved grey architectural form of stacked layers", "third"),

         chapter("Photography"),
         ("oktiv/images1.jpg?v=2", "People", "Five photos of people smiling at work and outdoors", "half"),
         ("oktiv/images2.jpg?v=2", "Duotone", "Portraits in sunglasses treated in coral, lilac and navy", "half"),

         chapter("Applications"),
         ("oktiv/app1.jpg?v=2", "Cap", "Person in a black cap with a coral pill-shaped mark", "half"),
         ("oktiv/app4.jpg?v=3", "Keynote", "Conference stage with a large screen showing the Oktiv logo beside three duotone portraits", "half"),
         ("oktiv/app3.jpg?v=3", "Print", "Hand holding a coral Oktiv folder with white concentric arcs", "inset"),
         ("oktiv/app5.jpg?v=3", "Keynote", "Conference stage with a large screen showing the Oktiv logo beside a coral and pale green curved form"),
       ]),
  dict(slug="ngentix", title="Ngentix", client="Ngentix", accent="#00b26e",
       facts=[("Discipline", "Brand identity"), ("Scope", "Visual identity"), ("Touchpoints", "Logo, color, type, icons, website")],
       intro="Building the Agentic Enterprise: the unified platform for autonomous business execution. Ngentix is a comprehensive platform for building, deploying, and managing multi-agent systems.\n\nFeaturing a modular, scalable architecture for autonomous agents that can communicate, learn, collaborate, and accomplish complex tasks. Designed for flexibility, security, and extensibility, Ngentix supports diverse domains, including task automation, distributed problem-solving, and autonomous operations.",
       desc="Ngentix brand identity by +3: logo, color, typography and iconography for a multi-agent software platform.",
       images=[
         ("ngentix/tagline.jpg", "Tagline", "The OS for Next-Gen Enterprises, in white on green"),

         chapter("Logo"),
         ("ngentix/logo-light.jpg?v=2", "Wordmark", "Ngentix wordmark in near-black on white, with a small stepped square ahead of the n", "third"),
         ("ngentix/logo-dark.jpg?v=2", "Wordmark, reversed", "Ngentix wordmark in green on near-black", "third"),
         ("ngentix/logo-mark.jpg", "Mark", "The green n mark with its small stepped square, on white", "third"),

         chapter("Color"),
         palette(("Primary", [("#00b26e", 5), ("#d3fdb1", 3), ("#000000", 1), ("#ffffff", 1)]),
                 ("Secondary", ["#042222", "#184a4b", "#006d5a", "#30c986", "#92e2af"]),
                 ("Tertiary", ["#032f98", "#8fceed", "#add0ee", "#d2fdfe", "#6c2d58", "#f06838", "#4fddc5", "#e2dc54", "#e7faa1", "#f6f4dd"]),
                 ("Semantic", ["#58c67d", "#f09348", "#e85f56", "#579ceb"]),
                 ("Neutrals", ["#141518", "#192023", "#242d2e", "#424549", "#5a5c5f", "#858587", "#9d9d9f", "#b4b4b5", "#cacacb", "#e1e1e2", "#ededed", "#f8f8f8"])),
         ("ngentix/wheel.jpg", "Color study", "Color wheel with five marked points: two warm, and three in the green range with the main green largest"),

         chapter("Typography"),
         ("ngentix/type1.jpg", "Manrope", "Alphabet and numerals set in Manrope, in light, medium and bold", "half"),
         ("ngentix/type2.jpg", "Type in use", "Headline, intro and body text with a button, on a light panel and a dark panel", "half"),

         chapter("Agents"),
         mosaic(("ngentix/bot-family.jpg?v=2", "Four white rounded robots in a row: a cube on wheels, a pod on legs, a low disc and an upright figure", "wide",
                 ("18.95% 54.3%", "#00b26e", "#042222", "print", "", "2.3%"), ("40.75% 51.7%", "#00b26e", "#042222", "print", "", "2.3%"),
                 ("60.25% 71%", "#00b26e", "#042222", "print", "", "1.6%"), ("81.65% 47.7%", "#00b26e", "#042222", "print", "", "2.3%")),
                ("ngentix/bot-desk.jpg?v=2", "Small black and white robot on two round feet on a desk", ("67% 37.8%", "#d3fdb1", "#00b26e", "glow", "perspective(40px) rotateY(-30deg)", "4.9%")),
                ("ngentix/bot-sphere.jpg", "White sphere built from layered panels with one green segment", ("59.5% 46.5%", "#00b26e", "#042222", "print soft", "rotate(12deg) skewX(-8deg)", "7%")),
                ("ngentix/bot-pods.jpg?v=2", "Black and white egg-shaped robot on two legs, between two smaller pods", ("51.9% 57.9%", "#d3fdb1", "#00b26e", "glow", "", "5.6%")),
                ("ngentix/bot-claw.jpg?v=2", "Grey and white egg-shaped robot with two curved claw arms and green lights", ("49.3% 55.6%", "#d3fdb1", "#00b26e", "glow", "", "4.7%")),
                ("ngentix/bot-egg.jpg?v=2", "White egg-shaped robot with black arms carrying green light bars", ("43.8% 59.4%", "#00b26e", "#042222", "print", "skewY(-3deg)", "4.7%")),
                ("ngentix/bot-orb.jpg?v=2", "White round robot with a dark visor, green lights and two curved arms", ("59.3% 34.6%", "#00b26e", "#042222", "print", "rotate(-30deg)", "3.4%")),
                mark("#141518", "#d3fdb1", "#00b26e", "Ngentix mark in pale green and green on near-black"),
                mark("#00b26e", "#d3fdb1", "#042222", "Ngentix mark in pale green and deep green on green"),
                mark("#d3fdb1", "#00b26e", "#042222", "Ngentix mark in green and deep green on pale green"),
                mark("#042222", "#00b26e", "#d3fdb1", "Ngentix mark in green and pale green on deep green")),

         chapter("Iconography"),
         ("ngentix/icons1.jpg", "Color icons", "Two rows of five line icons with green and pale green accents", "half"),
         ("ngentix/icons2.jpg", "Stroke and fill", "A set of interface icons shown in stroke and in fill", "half"),

         chapter("Brand in use"),
         ("ngentix/board.jpg?v=3", "Brand board", "Grid of nine brand tiles: photos, the tagline on green, the logo, an arrow, a green room, a dot pattern and a robot", "half"),
         ("ngentix/web-home-tall.jpg", "Home", "Dark home page with the headline No Code. No IT. Just Prompt. beside a laptop, above a panel reading Empowering the world's best operators", "half"),

         chapter("Website"),
         ("ngentix/web-noit.jpg", "Home, no IT", "Home page panel reading No IT? No Problem. with a gear marked IT and a green head marked AI", "half"),
         ("ngentix/web-hub.jpg", "Agent Hub", "Agent Hub page with a search field and three agent cards", "half"),
         ("ngentix/web-agents.jpg", "Home, agents", "Six cards under the heading Common Agents and Use Cases", "third"),
         ("ngentix/web-about.jpg", "About", "About Ngentix page with three white robot shapes", "third"),
         ("ngentix/web-waitlist.jpg", "Waitlist", "Join our Waitlist page with a short form", "third"),
         ("@html", '''      <div class="note third"><span class="label">See it live</span><p><a href="https://ngentix.ai/">ngentix.ai →</a></p></div>'''),
       ]),
  dict(slug="stitcherai", title="StitcherAI", client="StitcherAI", accent="#2b9faa",
       facts=[("Discipline", "Brand identity"), ("Scope", "Visual identity, booth"), ("Touchpoints", "Logo, color, type, icons, website, app, event")],
       intro="FinOps Redefined for Cloud+. By streamlining cloud spending, FinOps empowers teams to uncover hidden savings, enhance performance, and drive smarter decisions, ultimately significantly boosting agility and financial control.\n\nAchieve these benefits by integrating robust analytics, automating cost monitoring, fostering cross-team collaboration, and adopting agile cloud management practices. Regular evaluation and adjustments ensure optimized resource allocation and financial planning.",
       desc="StitcherAI brand identity by +3: logo, color, typography, iconography, website and a trade show booth for FinOps software.",
       images=[
         ("stitcherai/tagline.jpg", "Tagline", "Achieve 100x Better FinOps Outcomes with StitcherAI, in white on teal"),

         chapter("Logo"),
         ("stitcherai/logo-light.jpg", "Logo, light", "StitcherAI logo in near-black on white, with a teal four-point star", "half"),
         ("stitcherai/logo-dark.jpg?v=3", "Logo, dark", "StitcherAI logo in white on near-black, with a teal four-point star", "half"),

         chapter("Color"),
         palette(("Primary", [("#2a9faa", 5), ("#6be0d6", 3), ("#000000", 1), ("#ffffff", 1)]),
                 ("Secondary", ["#284c56", "#2d8396", "#17a6b4", "#34c8d5", "#41edfe", "#8ff6ff", "#a1e4de", "#b8f5ef", "#bde7ec"]),
                 ("Tertiary", ["#8ac398", "#b1d292", "#c8dfbb", "#aecc5e", "#d9dc67", "#4d6aae", "#7f95c0", "#b8c6e1", "#de6b3e"]),
                 ("Semantic", ["#58c67d", "#f09348", "#e85f56", "#579ceb"]),
                 ("Neutrals", ["#141518", "#192023", "#242d2e", "#424549", "#5a5c5f", "#858587", "#9d9d9f", "#b4b4b5", "#cacacb", "#e1e1e2", "#ededed", "#f8f8f8"])),

         chapter("Imagery"),
         ("stitcherai/board.jpg", "Brand board", "Columns of teal, pale blue and green panels with short headlines, photos and an abstract teal shape", "half"),
         ("stitcherai/photography.jpg", "Photography", "Collage of people at work in bright offices, with teal color blocks and two abstract teal textures", "half"),

         chapter("Typography"),
         ("stitcherai/type1.jpg", "Sora", "Alphabet and numerals set in Sora, in light, medium and bold", "half"),
         ("stitcherai/type2.jpg", "Type in use", "Headline and body text with a button, on a light panel and a dark panel", "half"),

         chapter("Iconography"),
         ("stitcherai/icons1.jpg", "Color icons", "A round teal mark beside fifteen small color icons", "half"),
         ("stitcherai/icons2.jpg", "Stroke and fill", "A set of interface icons shown in stroke and in fill", "half"),

         chapter("Website"),
         ("stitcherai/web-stats.jpg?v=3", "In numbers", "Shaping the Future of FinOps, in white on a dotted texture that fades into the page, above six figures: 100x better FinOps outcomes, 14 years solving FinOps and cloud challenges, the industry's first adaptive data model for FinOps, Cloud+, low-code data engineering, and FinOps X 2025 official sponsor"),
         ("stitcherai/web-laptop-1.jpg?v=2", "Home, light", "Laptop showing the home page in light mode: Shaping the Future of FinOps beside flowing teal shapes", "third"),
         ("@fig", '''      <figure class="third">
        <div class="st-laptop"><img src="../images/work/stitcherai/web-laptop-2.jpg?v=3" alt="Laptop showing a dark home page reading FinOps Data That Adapts With You, beside a moving sphere of blue dots" width="1600" height="1000" loading="lazy"><video src="../images/work/stitcherai/web-laptop-2.mp4?v=2" autoplay loop muted playsinline preload="metadata" aria-hidden="true" tabindex="-1"></video></div>
        <figcaption class="label"><b>{n}</b> Home, dark</figcaption>
      </figure>'''),
         ("@fig", '''      <figure class="third">
        <div class="st-laptop"><img src="../images/work/stitcherai/web-laptop-3.jpg?v=3" alt="Laptop showing a dark home page reading Your Cloud Spend, Taking Shape, beside a moving shape of teal dots" width="1600" height="1000" loading="lazy"><video src="../images/work/stitcherai/web-laptop-3.mp4?v=2" autoplay loop muted playsinline preload="metadata" aria-hidden="true" tabindex="-1"></video></div>
        <figcaption class="label"><b>{n}</b> Home, dark teal</figcaption>
      </figure>'''),
         ("@fig", '''      <div class="st-web">
      <figure class="st-phone">
        <img src="../images/work/stitcherai/web-phone.jpg?v=2" alt="Phone showing the home page: Shaping the Future of FinOps above a teal panel of text" width="1200" height="1800" loading="lazy">
        <figcaption class="label"><b>{n}</b> Mobile</figcaption>
      </figure>'''),
         ("@fig", '''      <figure class="st-home">
        <img src="../images/work/stitcherai/web-home.jpg?v=2" alt="The full home page: hero, three benefits, a teal We Get It panel with a speaker on stage, who it is for, two founders, and a waitlist form" width="2000" height="6066" loading="lazy">
        <figcaption class="label"><b>{n}</b> Home page</figcaption>
      </figure>
      </div>'''),

         chapter("App"),
         ("stitcherai/app-light.jpg", "Dashboard, light", "Pipeline Runs dashboard in light mode: two teal figure cards, a ring chart and a table of recent runs", "half"),
         ("stitcherai/app-dark.jpg", "Dashboard, dark", "The same Pipeline Runs dashboard in dark mode with the side menu collapsed", "half"),

         chapter("Mark and booth"),
         ("stitcherai/mark.jpg", "Mark", "The four-point star mark alone on white, in teal, pale teal and near-black", "beside"),
         ("stitcherai/booth.jpg", "Booth", "Trade show stand with a StitcherAI panel, a monitor and a white counter, with a visitor taking a photo", "small"),
       ]),
  dict(slug="flyleaf", title="Flyleaf", client="Flyleaf", accent="#39b54a",
       facts=[("Discipline", "Brand identity"), ("Scope", "Visual identity"), ("Touchpoints", "Logo, color, type, app, print, badge, apparel, outdoor")],
       intro="Brand identity for Flyleaf, an online marketing plan builder: “Marketing plans made simple.” A leaf-shaped mark and a rounded wordmark lead a green palette, with Darker Grotesque and DM Mono as the typefaces, carried across business cards, an app, apparel and outdoor.",
       desc="Flyleaf brand identity by +3: logo, mark, color, typography and applications for an online marketing plan builder.",
       images=[
         ("flyleaf/logo-colors.jpg?v=2", "Logo on color", "The white Flyleaf wordmark, small, on each of five tall bands of color: red, pale grey, green, teal and slate"),

         chapter("Mark"),
         ("@html", open(os.path.join(ROOT, "tools/flyleaf-logo.html")).read()),

         chapter("Color"),
         palette(("Primary", [("#39b54a", 1, "Green")]),
                 ("Supporting", ["#27aae1", "#00cfb6", "#8dc63f", "#d7eb3e", "#ef4136"]),
                 ("Neutrals", ["#676c72", "#939598", "#f1f2f2"])),

         chapter("Typography"),
         ("flyleaf/type.jpg?v=9", "Darker Grotesque and DM Mono", "Type specimen on black: a dark tone-on-tone Aa beside oversized light green numerals, with the seven weights of Darker Grotesque from Light to Black, its alphabet, and a line of DM Mono", "bleed"),

         chapter("Applications"),
         ("flyleaf/badges.jpg?v=2", "Badge", "Front and back of a staff badge on a dark lanyard: the green Flyleaf wordmark, a job title and a portrait on the front, the mark and a QR code on the back", "third"),
         ("flyleaf/cap.jpg", "Cap", "Charcoal cap with a green Flyleaf wordmark on pale grey", "third"),
         ("flyleaf/outdoor.jpg?v=3", "Outdoor", "Green Flyleaf poster in a bus shelter: the logo over a white rule, the headline This little piggy went to market in large white type, and a giant tone-on-tone leaf mark running off the bottom corner", "third"),
         ("flyleaf/cards-app.jpg?v=6", "Business cards and app", "Front and back of a business card beside two phones: the app launch screen in a green leaf pattern, and a white login screen with the Flyleaf logo, two fields and a green Log in button")]),
  dict(slug="rocky-mountain-waterfowl", title="Rocky Mountain Waterfowl", client="Rocky Mountain Waterfowl", accent="#c4ac44",
       facts=[("Discipline", "Brand identity"), ("Scope", "Logo, color"), ("Touchpoints", "Badge, apparel")],
       intro="An identity for Rocky Mountain Waterfowl. The mark is a round badge: a duck decoy on the water above a pair of mountain peaks, ringed by the name. It is drawn in a single line weight so it holds up in one color, and it sits on a palette of earth tones, from pale clay and gold to dark greens and slate.",
       desc="Rocky Mountain Waterfowl brand identity by +3: a round badge logo, an earth-tone palette, and the mark on a cap and a vest.",
       images=[
         ("rocky-mountain-waterfowl/reeds.jpg", "Reeds at sunset", "Tall reeds lit gold against a pale evening sky"),

         chapter("Logo"),
         ("rocky-mountain-waterfowl/badge.jpg", "Badge", "Round white badge on dark olive: a duck decoy above two mountain peaks, ringed by the words Rocky Mountain Waterfowl", "half"),
         ("rocky-mountain-waterfowl/badge-pair.jpg", "Light and dark", "The badge in dark on white beside the badge in grey on dark olive", "half"),

         chapter("Color"),
         ("rocky-mountain-waterfowl/colors.jpg", "Palette", "The badge on nine color blocks: pale clay, gold, khaki, olive, two deep teals, rust, navy and charcoal", "half"),
         ("rocky-mountain-waterfowl/duck.jpg", "Mallard", "Mallard drake swimming on calm grey water", "half"),

         chapter("Applications"),
         ("rocky-mountain-waterfowl/cap.jpg", "Cap", "Black trucker cap with the badge on the front panel", "half"),
         ("rocky-mountain-waterfowl/vest.jpg", "Vest", "Hunter in a flat cap aiming a shotgun, with the badge on the chest of his vest", "half"),
       ]),
  dict(slug="altra", title="Altra", client="Altra", lead_pos="50% 68%", accent="#b8d054",
       facts=[("Discipline", "Brand identity"), ("Scope", "Logo, footwear graphics"), ("Touchpoints", "Retail, outdoor, campaign")],
       intro="Altra is a Utah-based running company, and this work is a presentation of a new direction for the brand. Altra wasn’t started in a corporate office brainstorm session, but in the back room of a Wasatch Mountain running store. Its founders, elite athletes and running store managers, wanted a shoe that let you run the way you were born to. What began as experimental shoe alterations has transformed into the only shoe company to provide a cushioned Zero Drop™ platform and FootShape™ toe box.\n\nThe new direction carries that story through the whole brand: a refreshed logo and color palette, sub-brand marks for fitness, men’s and women’s, footwear graphics and pattern series, a technology story, and a Born to Run campaign across retail and outdoor.",
       desc="Altra brand identity by +3: logo, color, footwear graphics, technology story, campaign and retail.",
       images=[
         ("altra/hero.jpg", "Trail running, high alpine", "Three trail runners on a ridge path below glaciated peaks"),

         chapter("Identity"),
         ("altra/c01.jpg", "Logo", "White Altra logo on an orange gradient", "third"),
         ("altra/c02.jpg", "Logo in the landscape", "White Altra logo over a snowy mountain range", "third"),
         panel("Why Altra?", "We weren’t started in some corporate office brainstorm session, but in the back room of a Wasatch Mountain running store. Our founders, elite athletes and running store managers, wanted a shoe that let you run the way you were born to. What began as experimental shoe alterations has transformed into the only shoe company to provide a cushioned Zero Drop™ platform and FootShape™ toe box.",
               "linear-gradient(90deg, #bcd253, #80c455)", "Brand story", ink="#14210f"),

         chapter("Color"),
         swatches(("Pantone 382", "linear-gradient(90deg, #b8d054, #80c455)"),
                  [("Pantone 400", "#80c455"), ("Pantone 278", "#ced758"), ("Pantone 1377", "#f25b62"),
                   ("Pantone 432", "#31312f"), ("Pantone 429", "#9d9c9a"), ("Pantone 428", "#d0d4d5")]),

         chapter("Sub-brands"),
         ("altra/c03.jpg", "Fitness", "Fitness sub-brand mark in green beside a woman in a lime and white running top", "third"),
         ("altra/c09.jpg", "Men’s", "Men’s sub-brand mark in orange over a runner at sunrise", "third"),
         ("altra/c10.jpg", "Women’s", "Women’s sub-brand mark in red over a woman stretching in a city", "third"),

         chapter("Footwear"),
         feature("altra/shoe-superior.jpg?v=2", "Superior trail shoe in blue, lime and red", "#f1f1f3", "v3.0", "Superior",
                 "Claw your way to the top with the all-new Superior. The Superior 2.0 updates our versatile, lightweight trail running shoe with more grip and less weight. The FootShape™ toe box lets your toes relax and spread out in uphill and downhill trail conditions while the fully cushioned Zero Drop™ platform helps you maintain proper form across long distances. TrailClaw™ outsole technology features canted lugs beneath your metatarsals for ultimate gripping in the gnarliest of terrain. A removable StoneGuard™ rock protection plate protects your feet from sharp rocks and can be removed when being used on less demanding terrain. InnerFlex™ midsole technology gives your foot that extra degree of responsiveness across unpredictable terrain. Improve your rocky relationship with the new Superior 2.0."),
         feature("altra/shoe-lonepeak.jpg?v=2", "Lone Peak trail shoe in yellow, lime and black", "#f1f1f3", "v2.0", "Lone Peak",
                 "The Lone Peak 2.0™ was inspired by one of the most rocky, rugged mountains in the Wasatch Range and was designed to tackle the gnarly terrain of the Wasatch 100. The FootShape™ toe box allows your toes to relax and spread out naturally for more comfort and stability in uphill and downhill trail conditions."),
         ("altra/c11.jpg", "Colorways", "Four trail shoes in green, blue, lime and red colorways", "third"),
         ("altra/c12.jpg", "Pattern series", "Four trail shoes with halftone, harlequin, hexagon and doodle patterns", "third"),
         ("altra/c13.jpg", "Pattern series", "Four trail shoes with dot, circle and triangle patterns", "third"),

         chapter("Technology"),
         stats("altra/xray.jpg?v=2", "X-ray of a foot on a lime to green gradient with three callouts",
               [("Flex_Free", "Simple motion free to flow as the Altra construction is set at the proper angle and weight distribution."),
                ("Zero_Drop", "Encourages low-impact landing with a bent knee and a soft foot strike."),
                ("Foot_Shape", "Lets toes relax and spread out naturally for more speed and stability.")],
               [("Run stats", "344K", "/ 2015"), ("Run injuries", "65%", "uptake"), ("Run form", "15%", "increase")]),

         chapter("Campaign"),
         ("altra/c06.jpg", "Born to run", "Born to run headline over a green alpine valley", "third"),
         ("altra/c15.jpg", "Run like a girl", "Run like a girl headline beside a woman in a black Altra top, with red diagonal shapes", "third"),
         ("altra/c19.jpg", "Brand in the landscape", "Altra logo over two runners below misty rock towers", "third"),
         ("altra/c16.jpg", "Billboard", "Born to run billboard with a runner at sunrise", "third"),
         ("altra/c17.jpg", "Storefront", "Store window with a large photo of a runner on a pier", "third"),
         ("altra/c18.jpg", "Retail", "Store interior with a curved Altra display wall and a shoe on a plinth", "third"),

         ("altra/dusk.jpg", "Dusk", "Runner in a blue jacket moving fast across a dark hillside at dusk", "bleed:50% 45%"),
       ]),
]

WORK = open(os.path.join(ROOT, "work.html")).read()
def number(slug):
    # the project's number is whatever its tile on the Work page says
    m = re.search(r'href="work/' + re.escape(slug) + r'\.html">.*?<span class="num">(\d+)</span>', WORK, re.S)
    if not m: sys.exit(f"work.html has no linked tile for {slug}")
    return m.group(1)

# every linked tile on the Work page, in order: the "next project" block at the foot of each page follows it
TILES = [dict(slug=m.group(1), art=m.group(2).strip().replace('src="images/', 'src="../images/'), num=m.group(3), title=m.group(4), what=m.group(5))
         for m in re.finditer(r'<li class="tile"><a href="work/([^"]+)\.html">(.*?)<p><span class="num">(\d+)</span><span class="title">(.*?) <span class="go".*?<span class="what">(.*?)</span>', WORK, re.S)]
def onward(slug):
    i = [t["slug"] for t in TILES].index(slug)
    nxt, prev = TILES[(i + 1) % len(TILES)], TILES[i - 1]
    return f'''
    <nav class="onward row" aria-label="More projects">
      <a class="onward-prev label" href="{prev["slug"]}.html">← Previous <span>{prev["title"]}</span></a>
      <a class="onward-next label" href="{nxt["slug"]}.html">Next <span>{nxt["title"]}</span> <i aria-hidden="true">→</i></a>
    </nav>'''

def figures(p):
    entries, out, warn = p["images"], [], []
    imgs = [e for e in entries if e[0] != "@html"]
    i = 0
    for e in entries:
        if e[0] == "@html":                          # a live block: goes in as it is
            out.append(e[1]); continue
        i += 1
        if e[0] == "@fig":                           # a live block numbered like an image: {n} becomes its number
            out.append(e[1].replace("{n}", f"{i:02d}")); continue
        if e[0] == "@panel":                         # a board rebuilt as live text; numbered like an image
            _, label, text, background, caption, ink, span = e
            out.append(f'''      <figure class="{span}">
        <div class="panel" style="background: {background}; color: {ink}"><span class="panel-label">{E(label)}</span><p>{E(text)}</p></div>
        <figcaption class="label"><b>{i:02d}</b> {E(caption)}</figcaption>
      </figure>''')
            continue
        file, caption, alt = e[:3]
        flag = e[3] if len(e) > 3 else ""
        w, h = size(os.path.join(ROOT, "images/work", file.split("?")[0]))  # "?v=2" on a name forces a refetch
        tall = h > w * 0.85          # squarish or taller: narrowed
        wide = h <= w * 0.7          # wide enough to run edge to edge
        style = ""
        if i == 1 and not p.get("hero"):             # rule 2: lead
            cls = "bleed"
            if p.get("lead_pos"): cls, style = "bleed lead", f' style="object-position: {p["lead_pos"]}"'
            elif not wide: warn.append(f'{p["slug"]}: the lead image is not wide; choose a wider one or set lead_pos (rule 2)')
        elif flag.startswith("bleed:"): cls, style = "bleed lead", f' style="object-position: {flag[6:]}"'
        elif flag == "bleed": cls = "bleed"         # runs to the screen edges, uncropped
        elif flag in ("half", "third", "wide", "quarter"): cls = flag   # rule 4
        elif flag == "small": cls = "small"         # a single image held to two thirds of the width
        elif flag == "beside": cls = "beside"       # a narrow companion in the left third, as tall as the "small" image that follows it
        elif flag == "inset": cls = ""              # stays inside the margins even when it closes the page
        elif tall: cls = "tall"                      # rule 4
        elif i == len(imgs) and wide: cls = "bleed"  # rule 5: close
        else: cls = ""
        cap = f"<b>{i:02d}</b> {html.escape(caption)}" if caption else f"<b>{i:02d}</b>"   # rule 6
        out.append(f'''      <figure{f' class="{cls}"' if cls else ""}>
        <img src="../images/work/{file}" alt="{html.escape(alt)}" width="{w}" height="{h}"{"" if i == 1 else ' loading="lazy"'}{style}>
        <figcaption class="label">{cap}</figcaption>
      </figure>''')
    # halves must come in pairs
    run = 0
    for e in imgs + [("", "", "")]:
        if len(e) > 3 and e[3] == "half": run += 1
        else:
            if run % 2: warn.append(f'{p["slug"]}: a run of {run} "half" images is odd; one will sit alone')
            run = 0
    return out, warn

def page(p):
    t = html.escape(p["title"])
    num = number(p["slug"])
    facts = [("Client", p["client"])] + p["facts"]
    assert len(facts) == 4, f'{p["slug"]}: rule 1 needs exactly three facts besides the client'
    meta = "\n".join(
        f'      <div class="meta"><span class="label">{"<b>" + num + "</b> " if k == "Client" else ""}{k}</span><p>{html.escape(v)}</p></div>'
        for k, v in facts)
    figs, warn = figures(p)
    if p.get("hero") and p["hero"].get("image") and os.path.exists(os.path.join(ROOT, "images/work", p["hero"]["image"])):
        # artwork hero: one image cropped wide, with a small label on it
        hero = p["hero"]
        w, h = size(os.path.join(ROOT, "images/work", hero["image"]))
        tint = f' tint" style="--hero: {hero["color"]}' if hero.get("color") else ""
        figs = [f'''      <div class="art-hero{tint}">
        <img src="../images/work/{hero["image"]}" alt="{html.escape(hero.get("alt", ""))}" width="{w}" height="{h}" style="object-position: {hero.get("pos", "50% 50%")}{("; transform: scale(" + str(hero["zoom"]) + "); transform-origin: " + hero.get("origin", "50% 50%")) if hero.get("zoom") else ""}">
        <span class="art-tag">{html.escape(hero["label"])}</span>
      </div>'''] + figs
    elif p.get("hero"):
        hero = p["hero"]
        tiles = "".join(f'<i><img src="../images/work/{f}" alt="" loading="eager"></i>' for f in hero["tiles"])
        figs = [f'''      <div class="band-hero" style="--cols: {hero["cols"]}" role="img" aria-label="{html.escape(p["title"])}: a field of the marks in black and white, crossed by a band reading {html.escape(hero["word"])}">
        <div class="bh-grid" aria-hidden="true">{tiles}</div>
        <div class="bh-band" aria-hidden="true"><span>{html.escape(hero["word"])}</span></div>
      </div>'''] + figs
    if p["intro"]:                                   # rule 3
        intro = f'''    </section>

    <section class="project-intro row" aria-label="About this project">
      <div class="pi-project"><span class="label">Project</span><p>{t}</p></div>
      <div class="pi-desc"><span class="label">Description</span>
        <div class="pi-text" id="description">{"".join("<p>" + html.escape(x.strip()) + "</p>" for x in p["intro"].split(chr(10) * 2))}</div>
        <button class="more label" type="button" aria-expanded="false" aria-controls="description" hidden>More +</button>
      </div>
    </section>

    <section class="gallery row" aria-label="{t} project images, continued">'''
        figs = figs[:1] + [intro] + figs[1:]
    else:
        warn.append(f'{p["slug"]}: no description yet, so the Project / Description block is missing (rule 3)')
    body = "\n".join(figs)
    return warn, f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0d0d0d">
  <title>{t} · +3</title>
  <meta name="description" content="{html.escape(p["desc"])}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="../styles.css?v={V}">
</head>
<body>
  <!-- Generated by tools/make-pages.py: edit the PROJECTS list there, not this file. -->
  <nav class="nav row">
    <a class="logo" href="../"><span>+</span>3</a>
    <ul>
      <li><a href="../work.html">Work</a></li>
      <li><a href="../#about">About</a></li>
      <li><a href="../#contact">Contact</a></li>
    </ul>
  </nav>

  <main{f' style="--project: {p["accent"]}"' if p.get("accent") else ""}>
    <section class="project-head row">
      <a class="back label" href="../work.html">← All work</a>
      <h1>{t}</h1>
{meta}
    </section>

    <section class="gallery row" aria-label="{t} project images">
{body}
    </section>
{onward(p["slug"])}
  </main>

  <footer class="footer row">
    <p class="label">© 2026 +3 Design studio</p>
    <p class="label"><a href="../work.html">All work →</a></p>
  </footer>
  <script src="../project.js?v={V}"></script>
  <script src="../totop.js?v={V}"></script>
</body>
</html>
'''

for p in PROJECTS:
    warn, out = page(p)
    with open(os.path.join(ROOT, "work", p["slug"] + ".html"), "w") as f:
        f.write(out)
    print("built work/%s.html (%d images)" % (p["slug"], len([e for e in p["images"] if e[0] != "@html"])))
    for w in warn: print("  note:", w)
