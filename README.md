# +3

+3, David Groom's design studio site. Plain HTML and CSS, no build step, hosted on GitHub Pages.

## Preview locally

```bash
python3 serve.py
```

Then open http://127.0.0.1:8765/ (pass a port number to use another: `python3 serve.py 8800`).

## Files

- `index.html` + `home.js` — home page: interactive dot field (+3), three rotating featured projects, about, contact
- `work.html` — the full project grid
- `work/` — one page per project; copy `project-one.html` to add another
- `styles.css` — the whole look; change the tokens at the top to restyle
- `images/` — put project images here (keep them web-sized, under ~500 KB each)

## Publish

Every push to `main` updates the live site on GitHub Pages.
