"""Build the cheshire.gifts static site (Cheshire Gifts brand).

  python tools/images.py      # once, or when assets/ change: responsive AVIF/WebP + manifest
  python build.py             # live build: clean URLs (/christmas/), sitemap, robots
  python build.py --preview   # file/preview build: relative links ending in index.html

Reads data/*.json (products.json is written by the n8n catalog sync; the rest by hand),
renders templates/ with Jinja2, writes public/. No secrets in this repo.
"""
import json, shutil, sys, re, hashlib, datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

ROOT = Path(__file__).parent
PREVIEW = "--preview" in sys.argv
OUT = ROOT / ("public-preview" if PREVIEW else "public")  # public/ is what the server publishes
TODAY = datetime.date.fromisoformat(next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--date=")), datetime.date.today().isoformat()))

def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))

site, cols, over, copy = load("site.json"), load("collections.json"), load("overrides.json"), load("product_copy.json")
landing, help_groups, pages = load("landing.json"), load("help.json"), load("pages.json")
import markdown as md_lib

def load_posts():
    posts = []
    for f in sorted((ROOT / "data" / "blog").glob("*.md")):
        head, body = f.read_text(encoding="utf-8").split("\n---\n", 1)
        h = json.loads(head)
        h["slug"] = f.stem
        h["md"] = body
        h["words"] = len(re.findall(r"\w+", body))
        h["minutes"] = max(2, round(h["words"] / 220))
        h["short"] = h.get("short") or h["title"].split(":")[0]
        posts.append(h)
    posts.sort(key=lambda p: (p["date"], p.get("order", 0)), reverse=True)
    return posts
posts = load_posts()
guides = posts[:3]  # home and collection pages show the newest posts
extra = load("catalog_extra.json") if (ROOT / "data" / "catalog_extra.json").exists() else {}
feed = load("products.json")
MAN = json.loads((ROOT / "img" / "manifest.json").read_text(encoding="utf-8"))

# ---------- season: picks hero copy, featured collection and menu label by date ----------
def season():
    for s in site["seasons"]:
        a, b = (datetime.date.fromisoformat(f"{TODAY.year}-{x}") for x in (s["from"], s["to"]))
        if a <= b and a <= TODAY <= b:
            return s
        if a > b and (TODAY >= a or TODAY <= b):
            return s
    return site["seasons"][-1]
SEASON = season()

# ---------- products ----------
products = []
for p in feed["products"]:
    o = over.get(p["asin"])
    if not o or o.get("hide"):
        continue
    q = {**p, **o, **copy.get(p["asin"], {})}
    q["buy"] = site["amazon_link"].format(asin=p["asin"], tag=site.get("attribution", {}).get(p["asin"], ""))
    q["buy"] = q["buy"].rstrip("?&")
    q["images"] = sum(1 for k in MAN if k.startswith(f"p/{p['asin']}-"))
    if (q.get("rating") or 0) < site["min_rating_shown"]:
        q["rating"] = None
    ranks = (extra.get(p["asin"]) or {}).get("ranks") or []
    top = min(ranks, key=lambda r: r["rank"]) if ranks else None
    q["rank"] = top if top and top["rank"] <= site["max_rank_shown"] else None
    w = (extra.get(p["asin"]) or {}).get("item_weight")
    q["weight"] = f"{w['value']:g} {w['unit']}" if isinstance(w, dict) else None
    products.append(q)
by_asin = {p["asin"]: p for p in products}
for p in products:
    p["siblings"] = sorted([q for q in products if q.get("family") == p.get("family")], key=lambda q: q["order"])
    p["cart"] = site["cart_add"].format(a1=p["asin"], a2=p["pair"]) if p.get("pair") in [x["asin"] for x in feed["products"]] else None

by_col = {c["slug"]: [] for c in cols}
for p in products:
    for c in p["cols"]:
        by_col.setdefault(c, []).append(p)
pins = {c["slug"]: c.get("pin", []) for c in cols}
for k in by_col:
    pin = pins.get(k, [])
    by_col[k].sort(key=lambda p: (not p["in_stock"], pin.index(p["asin"]) if p["asin"] in pin else 99, p["order"]))
by_col["all"] = sorted(products, key=lambda p: (not p["in_stock"], p["cols"][0], p["order"]))
colnames = {c["slug"]: c["title"] for c in cols}
evergreen = [by_asin[a] for a in site["evergreen"] if a in by_asin]

# ---------- jinja ----------
env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
env.filters["fdate"] = lambda d: datetime.date.fromisoformat(d).strftime("%B %-d, %Y")
CSS = (ROOT / "static" / "site.css").read_text(encoding="utf-8")
CSS = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
CSS = re.sub(r"\s*([{};:,>])\s*", r"\1", re.sub(r"\s+", " ", CSS)).replace(";}", "}").strip()
CSS_HASH = hashlib.sha1(CSS.encode()).hexdigest()[:8]
JS = (ROOT / "static" / "site.js").read_text(encoding="utf-8")

def make_ctx(path):
    depth = path.count("/")
    r = "../" * depth
    def u(target):
        if PREVIEW:
            return r + target + ("index.html" if target == "" or target.endswith("/") else "")
        return "/" + target
    def pic(key, sizes, alt="", cls="", eager=False, fill=False):
        m = MAN.get(key)
        if not m:
            return Markup("")
        ws = m["w"]
        if PREVIEW:  # preview upload: WebP only, two widths (the live build serves AVIF + WebP at all widths)
            ws = [w for w in ws if w in (640, 960)] or ws[-1:]
        w0 = ws[-1]
        h0 = round(w0 * m["ratio"])
        def ss(ext):
            return ", ".join(f"{r}img/{key}-{w}.{ext} {w}w" for w in ws)
        load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
        style = "" if fill else f' style="background:#e8eef1 url({m["lqip"]}) center/cover"'
        alt_e = Markup.escape(alt)
        avif = "" if PREVIEW else f'<source type="image/avif" srcset="{ss("avif")}" sizes="{sizes}">'
        return Markup(f'<picture{" class=" + chr(34) + cls + chr(34) if cls else ""}>{avif}'
                      f'<img src="{r}img/{key}-{ws[min(1, len(ws)-1)]}.webp" srcset="{ss("webp")}" sizes="{sizes}" alt="{alt_e}" width="{w0}" height="{h0}" {load}{style}></picture>')
    def preload(key, sizes):
        m = MAN.get(key)
        if not m:
            return Markup("")
        if PREVIEW:
            return Markup("")
        ss = ", ".join(f"{r}img/{key}-{w}.avif {w}w" for w in m["w"])
        return Markup(f'<link rel="preload" as="image" type="image/avif" imagesrcset="{ss}" imagesizes="{sizes}" fetchpriority="high">')
    def abs_img(key, w=1000):
        m = MAN.get(key)
        ww = max([x for x in (m or {}).get("w", [w]) if x <= w] or [w])
        return f"{site['domain']}/img/{key}-{ww}.webp"
    return dict(r=r, u=u, pic=pic, abs_img=abs_img, preload=preload)

def ld(obj):
    return Markup('<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>")

def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": f"{site['domain']}/{h}"} for i, (n, h) in enumerate(items)]}

pages_out = []

def render(tpl, path, **ctx):
    c = make_ctx(path)
    canon = f"{site['domain']}/{path}"
    html = env.get_template(tpl).render(site=site, path=path, canon=canon, css=Markup(CSS), js=Markup(JS), css_hash=CSS_HASH,
                                        season=SEASON, colnames=colnames, preview=PREVIEW, nav_landing=landing, guides=guides, latest=posts[:3], policy_pages=[p for p in pages if p.get('policy')], **c, **ctx)
    html = re.sub(r"\n\s*\n+", "\n", html)
    dest = OUT / path / "index.html" if path and not path.endswith(".html") else OUT / (path or "index.html")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")
    if not path.endswith(".html"):
        pages_out.append(path)

def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "img", OUT / "img", ignore=shutil.ignore_patterns("manifest.json"))
    shutil.copytree(ROOT / "static" / "fonts", OUT / "static" / "fonts")
    (OUT / "static" / "site.css").write_text(CSS, encoding="utf-8")
    (OUT / "static" / "site.js").write_text(JS, encoding="utf-8")
    for f in ("favicon.svg", "favicon-32.png", "apple-touch-icon.png", "og.jpg"):
        if (ROOT / "static" / f).exists():
            shutil.copy(ROOT / "static" / f, OUT / f)

    org = {"@context": "https://schema.org", "@type": "Organization", "name": site["name"], "url": site["domain"] + "/",
           "logo": site["domain"] + "/apple-touch-icon.png", "email": site["email"], "parentOrganization": {"@type": "Organization", "name": site["company"]},
           "sameAs": [site["amazon_store"]], "foundingDate": "2020"}
    webs = {"@context": "https://schema.org", "@type": "WebSite", "name": site["name"], "url": site["domain"] + "/"}

    feat = by_col.get(SEASON["collection"], [])[:8] or evergreen
    render("home.html", "", title=site["home_title"], description=site["home_description"], cols=by_col, feat=feat,
           movie_home=[p for p in by_col["movie-night"] if "christmas" not in p["cols"]][:3] + by_col["snack-trays"][:1],
           products=products, ldj=[ld(org), ld(webs)])

    for c in cols:
        items = by_col.get(c["slug"], [])
        ldl = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{site['domain']}/p/{p['slug']}/", "name": p["title"]} for i, p in enumerate(items)]}
        render("collection.html", c["slug"] + "/", title=c.get("seo_title", c["title"]), description=c["meta"], c=c, items=items,
               evergreen=evergreen, allcols=cols, ldj=[ld(crumbs_ld([("Home", ""), (c["title"], c["slug"] + "/")])), ld(ldl)])

    for lp in landing:
        items = [by_asin[a] for a in lp["asins"] if a in by_asin]
        render("landing.html", lp["slug"] + "/", title=lp["title"], description=lp["meta"], lp=lp, items=items,
               ldj=[ld(crumbs_ld([("Home", ""), (lp["title"], lp["slug"] + "/")]))])


    for p in products:
        related = [q for q in by_col[p["cols"][0]] if q["asin"] != p["asin"]][:4]
        bundle = by_asin.get(p.get("pair")) if p.get("pair") else None
        c0 = make_ctx(f"p/{p['slug']}/")
        prod = {"@context": "https://schema.org", "@type": "Product", "name": p["title"], "sku": p["asin"], "brand": {"@type": "Brand", "name": site["name"]},
                "description": " ".join(p.get("story", [p["short"]])), "image": [c0["abs_img"](f"p/{p['asin']}-{i}") for i in range(min(p["images"], 4))],
                "offers": {"@type": "Offer", "price": f"{p['price']:.2f}", "priceCurrency": "USD", "url": p["buy"],
                           "availability": "https://schema.org/InStock" if p["in_stock"] else "https://schema.org/OutOfStock",
                           "seller": {"@type": "Organization", "name": "Amazon.com"}}}
        faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p.get("faq", [])]}
        lds = [ld(prod), ld(crumbs_ld([("Home", ""), (colnames[p["cols"][0]], p["cols"][0] + "/"), (p["name"], f"p/{p['slug']}/")]))]
        if p.get("faq"):
            lds.append(ld(faq))
        render("product.html", f"p/{p['slug']}/", title=p["title"], description=p["short"], p=p, related=related, bundle=bundle, mbar=True, ldj=lds,
               og_img=c0["abs_img"](f"p/{p['asin']}-0"))

    # ---------- blog ----------
    cats = sorted({p["category"] for p in posts})
    for i, g in enumerate(posts):
        c0 = make_ctx(f"blog/{g['slug']}/")
        html = md_lib.markdown(g["md"], extensions=["tables", "sane_lists"])
        html = re.sub(r'href="@([^"]*)"', lambda m: f'href="{c0["u"](m.group(1))}"', html)
        html = html.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
        toc = re.findall(r"<h2>(.*?)</h2>", html)
        for n, t in enumerate(toc):
            html = html.replace(f"<h2>{t}</h2>", f'<h2 id="s{n+1}">{t}</h2>', 1)
        items = [by_asin[a] for a in g.get("products", []) if a in by_asin]
        related = [x for x in posts if x is not g and x["category"] == g["category"]][:3]
        related += [x for x in posts if x is not g and x not in related][: 3 - len(related)]
        img_abs = c0["abs_img"](g["img"], 1600)
        art = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": g["title"], "description": g["description"], "image": [img_abs],
               "datePublished": g["date"], "dateModified": g.get("updated", g["date"]), "wordCount": g["words"], "keywords": g.get("keyword", ""),
               "articleSection": g["category"], "mainEntityOfPage": f"{site['domain']}/blog/{g['slug']}/",
               "author": {"@type": "Organization", "name": "Cheshire Gifts team", "url": site["domain"] + "/about/"},
               "publisher": {"@type": "Organization", "name": site["name"], "logo": {"@type": "ImageObject", "url": site["domain"] + "/apple-touch-icon.png"}}}
        lds = [ld(crumbs_ld([("Home", ""), ("Blog", "blog/"), (g["short"], f"blog/{g['slug']}/")])), ld(art)]
        if g.get("faq"):
            lds.append(ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in g["faq"]]}))
        render("post.html", f"blog/{g['slug']}/", title=g["title"], description=g["description"], g=g, body=Markup(html), toc=toc,
               items=items, related=related, og_img=img_abs, ldj=lds)
    blog_ld = {"@context": "https://schema.org", "@type": "Blog", "name": "The Cheshire Gifts blog", "url": site["domain"] + "/blog/",
               "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f"{site['domain']}/blog/{p['slug']}/", "datePublished": p["date"]} for p in posts]}
    render("blog.html", "blog/", title="Blog: gift ideas and movie night tips", description="Gift ideas for men, Christmas traditions and movie night tips from Cheshire Gifts.",
           posts=posts, cats=cats, ldj=[ld(blog_ld)])
    feed = "".join(f"<item><title>{Markup.escape(p['title'])}</title><link>{site['domain']}/blog/{p['slug']}/</link><guid>{site['domain']}/blog/{p['slug']}/</guid>"
                   f"<pubDate>{datetime.date.fromisoformat(p['date']).strftime('%a, %d %b %Y')} 12:00:00 +0000</pubDate><description>{Markup.escape(p['description'])}</description></item>" for p in posts[:20])
    (OUT / "blog" / "feed.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>The Cheshire Gifts blog</title><link>{site["domain"]}/blog/</link>'
                                           f'<description>Gift ideas and movie night tips</description><language>en-us</language>{feed}</channel></rss>', encoding="utf-8")

    gq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}} for g in help_groups for q, a in g["items"]]}
    cl = "../contact/index.html" if PREVIEW else "/contact/"
    groups = [{**g, "items": [[q, a.replace("{{contact}}", cl)] for q, a in g["items"]]} for g in help_groups]
    render("help.html", "help/", title="Help center", description="Ordering, delivery, returns and questions about Cheshire Gifts, answered.", groups=groups, ldj=[ld(gq)])
    render("about.html", "about/", title="About us: a family business since 2020", description="Cheshire Gifts is a family-owned American small business making gift baskets since 2020.", ldj=[ld(org)])
    render("finder.html", "gift-finder/", title="Gift finder", description="Answer three quick questions and get gift ideas from Cheshire Gifts.",
           finder=[{"asin": p["asin"], "name": p["name"], "slug": p["slug"], "price": p["price"], "for": p.get("for", []), "occ": p.get("occasions", []),
                    "in": p["in_stock"], "buy": p["buy"]} for p in products], ldj=[])
    for page in pages:
        c0 = make_ctx(page["slug"] + "/")
        body = page["body"].replace("{{email}}", f'<a href="mailto:{site["email"]}">{site["email"]}</a>' if page.get("policy") else site["email"]).replace("{{endpoint}}", site["contact_webhook"]).replace("{{contact}}", cl)
        body = body.replace("{{company}}", site["company"]).replace("{{updated}}", site["policies_updated"])
        body = body.replace("{{seller}}", site.get("amazon_seller", site["amazon_store"]))
        body = re.sub(r"\{\{u:([^}]*)\}\}", lambda m: c0["u"](m.group(1)), body)
        render("page.html", page["slug"] + "/", title=page["title"], description=page["description"], body=Markup(body), form=page.get("form", False), policy=page.get("policy", False), ldj=[])
    # dynamic QR short links: /<key>/ sends visitors on to the target in site.json (not in the sitemap, not indexed)
    for key, target in site.get("short_links", {}).items():
        if key.startswith("_"):
            continue
        c0 = make_ctx(f"{key}/")
        dest = target if target.startswith("http") else (c0["r"] + target.split("?")[0] + ("index.html" if PREVIEW else "") + ("?" + target.split("?", 1)[1] if "?" in target and not PREVIEW else "")) if PREVIEW else "/" + target
        d = OUT / key
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex"><title>Cheshire Gifts</title>'
            f'<meta http-equiv="refresh" content="0;url={Markup.escape(dest)}"><script>location.replace({json.dumps(dest)})</script></head>'
            f'<body><p><a href="{Markup.escape(dest)}">Continue to Cheshire Gifts help</a></p></body></html>', encoding="utf-8")

    render("policies.html", "policies/", title="Policies", description="Privacy, terms, returns, shipping, allergens, accessibility and cookies at Cheshire Gifts.",
           policies=[p for p in pages if p.get("policy")], ldj=[])
    render("404.html", "404.html", title="Page not found", description="This page does not exist.", products=evergreen, ldj=[], noindex=True)

    # keep only image files the pages use (the gift finder also uses p/<ASIN>-0-320.webp)
    used = set()
    for f in OUT.rglob("*.html"):
        used.update(re.findall(r"img/([\w./-]+\.(?:avif|webp))", f.read_text(encoding="utf-8")))
    used.update(f"p/{p['asin']}-0-320.webp" for p in products)
    for f in (OUT / "img").rglob("*.*"):
        if f.relative_to(OUT / "img").as_posix() not in used:
            f.unlink()

    if not PREVIEW:
        urls = [x for x in pages_out]
        (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{site['domain']}/{x}</loc><lastmod>{TODAY.isoformat()}</lastmod></url>\n" for x in urls) + "</urlset>\n", encoding="utf-8")
        (OUT / "robots.txt").write_text(("User-agent: *\nDisallow: /\n" if site["noindex"] else f"User-agent: *\nAllow: /\nSitemap: {site['domain']}/sitemap.xml\n"), encoding="utf-8")
    print(f"built {len(pages_out)} pages, {len(products)} products, season {SEASON['id']} -> {OUT}")

if __name__ == "__main__":
    main()
