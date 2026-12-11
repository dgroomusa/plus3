#!/usr/bin/env python3
"""Build every project page in work/ from the PROJECTS list below.

Run from anywhere:  python3 tools/make-pages.py

THE LAYOUT RULES (applied by this script, so every project page is the same):

  1. Head      Title, then four facts: Client, Discipline, Scope, Touchpoints.
  2. Lead      The first image always runs edge to edge. No title screens. Pick a wide image
               (or set lead_pos to crop a taller one to a wide frame).
  3. Intro     Live text right after the lead image: Project on the left, Description on
               the right. Never a picture of text.
  4. Body      Every other image sits inside the page margins at full width.
               "half" puts two images side by side; use it in pairs.
               Squarish and tall images (page-length screenshots) are narrowed automatically
               to the description column so they don't take over the page.
  5. Close     The last image runs edge to edge when it is a wide image.
  6. Captions  Every image gets a number; a short label is optional.

Each image is (file, caption, alt) with an optional fourth item: "half".
A project can set lead_pos (e.g. "50% 68%") to crop its lead image to a wide frame around
that focus point. The project number comes from its tile on work.html.
"""
import os, re, subprocess, html, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = "13"  # bump when styles.css changes so browsers fetch the new copy

PROJECTS = [
  dict(slug="micro-focus", title="Micro Focus Brand Identity", client="Micro Focus",
       facts=[("Discipline", "Brand identity"), ("Scope", "Branding, graphic design, UI/UX"), ("Touchpoints", "Logo, color, type, icons, product")],
       intro="Developed the brand identity for Micro Focus including the visual and messaging elements. Micro Focus, recently acquired by OpenText, is an innovative software company that specializes in helping organizations maximize the value of their IT investments. We provide cutting-edge technology solutions and unparalleled expertise to drive business success.",
       desc="Micro Focus brand identity by +3: logo, color, typography, photography, pattern, icons and product UI.",
       images=[("micro-focus/b03.jpg", "Brand Central", "Micro Focus Brand Central site on a desktop display and a phone"),
               ("micro-focus/b04.jpg", "Logo", "Micro Focus logo in horizontal and stacked lockups"),
               ("micro-focus/b05.jpg", "Color", "Brand color palette: blue, grey, white and a row of accent colors"),
               ("micro-focus/b06.jpg", "Typography", "Alphabet and numerals set in the brand typeface, white on black", "half"),
               ("micro-focus/b07.jpg", "Typography", "Alphabet and numerals set in the brand typeface, grey on black", "half"),
               ("micro-focus/b08.jpg", "Photography", "Grid of portrait and workplace photographs"),
               ("micro-focus/b09.jpg", "Pattern", "Geometric brand pattern of circles and quarter circles with color variations"),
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
  dict(slug="jaguar-racing", title="Jaguar TCS Racing × Micro Focus", client="Micro Focus",
       facts=[("Discipline", "Sponsorship campaign"), ("Scope", "Graphic design, interaction design, advertising"), ("Touchpoints", "Web, mobile, print, display")],
       intro="",  # no description yet: add one and the Project / Description block appears
       desc="Micro Focus and Jaguar TCS Racing sponsorship campaign by +3: web, mobile, print and display.",
       images=[("jaguar-racing/b01.jpg", "Campaign key visual", "Jaguar Formula E race car in teal light with the Micro Focus mark"),
               ("jaguar-racing/b03.jpg", "Campaign website", "Run and Transform campaign web page with the race car"),
               ("jaguar-racing/b02.jpg", "Mobile", "Campaign pages on two phones"),
               ("jaguar-racing/b04.jpg", "Print", "Campaign print advertisement and editorial spread"),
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
       images=[("mf-website/b12.jpg", "Page set", "Group of microfocus.com page designs overlapping"),
               ("mf-website/b03.jpg", "Home page", "microfocus.com home page on a laptop"),
               ("mf-website/b04.jpg", "Home page, full length", "Full-length view of the microfocus.com home page"),
               ("mf-website/b05.jpg", "Company pages", "Section title Company Pages beside a portrait of a woman holding a tablet"),
               ("mf-website/b06.jpg", "Company", "Company page on a desktop display with a second page beside it", "half"),
               ("mf-website/b07.jpg", "Company", "Company page on a desktop display with a second page beside it", "half"),
               ("mf-website/b08.jpg", "Page templates", "Six company page templates laid out side by side"),
               ("mf-website/b09.jpg", "Template", "Page template on a desktop display", "half"),
               ("mf-website/b10.jpg", "Template", "Page template on a desktop display", "half"),
               ("mf-website/b11.jpg", "Template", "Page template on a desktop display with a second page beside it"),
               ("mf-website/b13.jpg", "Products", "Section title Products beside a portrait of a woman presenting to colleagues"),
               ("mf-website/b14.jpg", "Product page", "Product page on a desktop display"),
               ("mf-website/b15.jpg", "Product family pages", "Rows of product family page designs with colored headers"),
               ("mf-website/b16.jpg", "Product family", "Product family page on a desktop display with a second page beside it")]),
  dict(slug="altra", title="Altra", client="Altra", lead_pos="50% 68%",
       facts=[("Discipline", "Brand identity"), ("Scope", "Logo, footwear graphics"), ("Touchpoints", "Retail, outdoor, campaign")],
       intro="Altra is a Utah-based running company, and this work is a presentation of a new direction for the brand, with FPO images.",
       desc="Altra brand identity by +3: logo, footwear graphics, retail environments and outdoor.",
       images=[("altra/hero.jpg", "Trail running, high alpine", "Three trail runners on a ridge path below glaciated peaks"),
               ("altra/b01.jpg", "Logo", "Altra brand presentation, slide 1: logo on an orange gradient")]
         + [(f"altra/b{i:02d}.jpg", "", f"Altra brand presentation, slide {i}", "half") for i in range(2, 20)]
         + [("altra/08.jpg", "Campaign", "Altra logo over a runner with a headlamp on a mountain trail at night")]),
]

def size(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path], capture_output=True, text=True).stdout
    nums = [int(l.split(":")[1]) for l in out.splitlines() if "pixel" in l]
    return nums[0], nums[1]

WORK = open(os.path.join(ROOT, "work.html")).read()
def number(slug):
    # the project's number is whatever its tile on the Work page says
    m = re.search(r'href="work/' + re.escape(slug) + r'\.html">.*?<span class="num">(\d+)</span>', WORK, re.S)
    if not m: sys.exit(f"work.html has no linked tile for {slug}")
    return m.group(1)

def figures(p):
    imgs, out, warn = p["images"], [], []
    for i, img in enumerate(imgs, 1):
        file, caption, alt = img[:3]
        half = len(img) > 3 and img[3] == "half"
        w, h = size(os.path.join(ROOT, "images/work", file.split("?")[0]))  # "?v=2" on a name forces a refetch
        tall = h > w * 0.85          # squarish or taller: narrowed
        wide = h <= w * 0.7          # wide enough to run edge to edge
        style = ""
        if i == 1:                                   # rule 2: lead
            cls = "bleed"
            if p.get("lead_pos"): cls, style = "bleed lead", f' style="object-position: {p["lead_pos"]}"'
            elif not wide: warn.append(f'{p["slug"]}: the lead image is not wide; choose a wider one or set lead_pos (rule 2)')
        elif half: cls = "half"                      # rule 4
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
    for img in imgs + [("", "", "")]:
        if len(img) > 3 and img[3] == "half": run += 1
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
    if p["intro"]:                                   # rule 3
        intro = f'''    </section>

    <section class="project-intro row" aria-label="About this project">
      <div class="pi-project"><span class="label">Project</span><p>{t}</p></div>
      <div class="pi-desc"><span class="label">Description</span><p>{html.escape(p["intro"])}</p></div>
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

  <main>
    <section class="project-head row">
      <a class="back label" href="../work.html">← All work</a>
      <h1>{t}</h1>
{meta}
    </section>

    <section class="gallery row" aria-label="{t} project images">
{body}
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
    warn, out = page(p)
    with open(os.path.join(ROOT, "work", p["slug"] + ".html"), "w") as f:
        f.write(out)
    print("built work/%s.html (%d images)" % (p["slug"], len(p["images"])))
    for w in warn: print("  note:", w)
