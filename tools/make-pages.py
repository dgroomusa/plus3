#!/usr/bin/env python3
"""Build project pages in work/ from the PROJECTS list below.

Run from anywhere:  python3 tools/make-pages.py
Each image entry is (file, layout, caption, alt) with an optional fifth item, the focus point
for a cropped image (CSS object-position, e.g. "50% 68%"). layout is "" (in the page margins),
"half" (two side by side), "bleed" (edge to edge) or "bleed hero" (edge to edge, cropped to a
wide frame). "intro" is live text shown after the first image, set on the page grid.
Edit the list, run the script, done.
"""
import os, subprocess, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = "10"  # bump when styles.css changes so browsers fetch the new copy

PROJECTS = [
  dict(slug="altra", num="007", title="Altra", client="Altra",
       facts=[("Discipline", "Brand identity"), ("Scope", "Logo, footwear graphics"), ("Touchpoints", "Retail, outdoor, campaign")],
       intro="Altra is a Utah-based running company, and this work is a presentation of a new direction for the brand, with FPO images.",
       desc="Altra brand identity by +3: logo, footwear graphics, retail environments and outdoor.",
       images=[("altra/hero.jpg", "bleed hero", "Trail running, high alpine", "Three trail runners on a ridge path below glaciated peaks", "50% 68%")]
         + [(f"altra/b{i:02d}.jpg", "half", "", f"Altra brand presentation, slide {i}") for i in range(1, 20)]
         + [("altra/08.jpg", "bleed", "Campaign", "Altra logo over a runner with a headlamp on a mountain trail at night")]),
  dict(slug="mf-universe", num="002", title="Micro Focus Universe 2021", client="Micro Focus",
       facts=[("Discipline", "Event brand"), ("Scope", "Art direction, branding, web design"), ("Touchpoints", "Web, mobile, signage, stage")],
       intro="Developed and applied visual and messaging elements to our flagship event. Micro Focus Universe is an annual technology conference that brings together industry experts and thought leaders to share insights on the latest trends and advancements in IT. Attendees gain valuable knowledge and networking opportunities.",
       desc="Micro Focus Universe 2021 event brand by +3: identity, pattern system, web, signage and stage.",
       images=[("mf-universe/b01.jpg", "bleed", "Event identity", "Universe 2021 wordmark on black"),
               ("mf-universe/b04.jpg", "bleed", "Pattern system", "Geometric pattern of circles, quarter circles and squares in blue, white and grey"),
               ("mf-universe/b03.jpg", "", "Website", "Universe 2021 website on a laptop"),
               ("mf-universe/b05.jpg", "", "Mobile", "Universe 2021 event pages on two phones"),
               ("mf-universe/b06.jpg", "half", "Wayfinding", "Welcome to Universe 2021 sign beside a staircase"),
               ("mf-universe/b08.jpg", "half", "Badge and tote", "Universe 2021 lanyard badge and black tote bag"),
               ("mf-universe/b07.jpg", "", "Attendees", "Crowd of conference attendees seen from above"),
               ("mf-universe/b09.jpg", "", "Entrance screen", "Welcome to Universe 2021 on a large screen in a white hall"),
               ("mf-universe/b10.jpg", "bleed", "Main stage", "Speaker on stage in front of the Universe 2021 backdrop")]),
  dict(slug="jaguar-racing", num="003", title="Jaguar TCS Racing × Micro Focus", client="Micro Focus",
       facts=[("Discipline", "Sponsorship campaign"), ("Scope", "Graphic design, interaction design, advertising"), ("Touchpoints", "Web, mobile, print, display")],
       intro="",
       desc="Micro Focus and Jaguar TCS Racing sponsorship campaign by +3: web, mobile, print and display.",
       images=[("jaguar-racing/b01.jpg", "bleed", "Campaign key visual", "Jaguar Formula E race car in teal light with the Micro Focus mark"),
               ("jaguar-racing/b03.jpg", "", "Campaign website", "Run and Transform campaign web page with the race car"),
               ("jaguar-racing/b02.jpg", "", "Mobile", "Campaign pages on two phones"),
               ("jaguar-racing/b04.jpg", "", "Print", "Campaign print advertisement and editorial spread"),
               ("jaguar-racing/b05.jpg", "", "Desktop", "Campaign page on a desktop display"),
               ("jaguar-racing/b06.jpg", "", "Display banners", "Three vertical display banners with the race car")]),
]

def size(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path], capture_output=True, text=True).stdout
    nums = [l.split(":")[1].strip() for l in out.splitlines() if "pixel" in l]
    return nums[0], nums[1]

def figure(i, img):
    file, layout, caption, alt = img[:4]
    pos = f' style="object-position: {img[4]}"' if len(img) > 4 else ""
    w, h = size(os.path.join(ROOT, "images/work", file))
    cls = f' class="{layout}"' if layout else ""
    lazy = "" if i == 1 else ' loading="lazy"'
    cap = f"<b>{i:02d}</b> {html.escape(caption)}" if caption else f"<b>{i:02d}</b>"
    return f'''      <figure{cls}>
        <img src="../images/work/{file}" alt="{html.escape(alt)}" width="{w}" height="{h}"{lazy}{pos}>
        <figcaption class="label">{cap}</figcaption>
      </figure>'''

def page(p):
    facts = [("Client", p["client"])] + p["facts"]
    meta = "\n".join(
        f'      <div class="meta"><span class="label">{"<b>" + p["num"] + "</b> " if k == "Client" else ""}{k}</span><p>{html.escape(v)}</p></div>'
        for k, v in facts)
    figs = [figure(i, img) for i, img in enumerate(p["images"], 1)]
    t = html.escape(p["title"])
    if p["intro"]:
        # live text block: sits after the opening image, on the same 12 columns as everything else
        intro = f'''    </section>

    <section class="project-intro row" aria-label="About this project">
      <div class="pi-project"><span class="label">Project</span><p>{t}</p></div>
      <div class="pi-desc"><span class="label">Description</span><p>{html.escape(p["intro"])}</p></div>
    </section>

    <section class="gallery row" aria-label="{t} project images, continued">'''
        figs = figs[:1] + [intro] + figs[1:]
    figs = "\n".join(figs)
    return f'''<!DOCTYPE html>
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

  <main>
    <section class="project-head row">
      <a class="back label" href="../work.html">← All work</a>
      <h1>{t}</h1>
{meta}
    </section>

    <section class="gallery row" aria-label="{t} project images">
{figs}
    </section>
  </main>

  <footer class="footer row">
    <p class="label">© 2026 +3 Design studio</p>
    <p class="label"><a href="../work.html">All work →</a></p>
  </footer>
</body>
</html>
'''

for p in PROJECTS:
    with open(os.path.join(ROOT, "work", p["slug"] + ".html"), "w") as f:
        f.write(page(p))
    print("built work/%s.html (%d images)" % (p["slug"], len(p["images"])))
