# cheshire.gifts

Static brand site for **Cheshire Gifts** (CK Ventures LLC). Every Buy button opens the Amazon listing; there is no checkout here.

| Folder | What it is |
|---|---|
| `build.py` | Generator (Python 3 + Jinja2 + Markdown). `python build.py` writes `public/` (clean URLs, sitemap, robots, RSS), **which is committed and is what the server publishes**; `--preview` writes `public-preview/` (relative links, not committed) |
| `data/` | Site settings, collections, products (catalog sync), product copy, landing pages, help, policies, `blog/*.md` posts, `blog_plan.json` queue |
| `templates/`, `static/` | Pages, CSS, JS, self-hosted fonts |
| `tools/images.py` | Makes AVIF + WebP in 3 widths from `assets/` into `img/` (originals of product and OpenArt images live on Google Drive) |
| `img/` | Web images used by the pages (generated, committed) |
| `deploy/server-setup.ps1` | One-time server setup: the server pulls `public/` from main every 2 minutes (no token, public repo); Caddy region for cheshire.gifts (www and cheshire-gifts.com redirect). Check the live commit at https://cheshire.gifts/_deploy.json |
| `print/qr/` | Box QR code (https://cheshire.gifts/s/) in SVG, PDF, EPS and PNG, black and teal, plus a box panel mock-up. The code is dynamic: change `short_links.s` in `data/site.json` and push to send it somewhere else; reprinting is never needed |
| `docs/` | Monthly review checklist, weekly blog procedure |

Setup: `pip install jinja2 markdown pillow` then `python tools/images.py && python build.py`.

Rules: no secrets in this repo, ever (keys live as encrypted n8n credentials). No paid or rebated review texts; ratings only from Amazon, and only 4.4 and up. Rank badge only when a product is #1 in its Amazon category.
