#!/usr/bin/env python3
"""
Static page builder for the clinic site. No dependencies; run:  python3 build.py

- Pages are generated from content/services/*.html and content/blog/*.html.
  Each file has a small front-matter block (key: value) between '---' lines, then HTML.
- The shared header, footer, SVG symbols and booking form are taken from index.html,
  so there is a single source of truth for them.
- Also refreshes the "latest articles" block in index.html and writes sitemap.xml.
"""
import html
import math
import re
import sys
from datetime import date
from pathlib import Path

import build_en

ROOT = Path(__file__).parent
SITE = "https://jahandideh.beauty"
GA_ID = "G-L8PK5F0Y2D"
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
JALALI_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                 "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


# ---------------------------------------------------------------- helpers
def fa(x):
    return str(x).translate(FA_DIGITS)


def to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + g_d_m[gm - 1]
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    jm = 1 + days // 31 if days < 186 else 7 + (days - 186) // 30
    jd = 1 + (days % 31 if days < 186 else (days - 186) % 30)
    return jy, jm, jd


def jalali_str(iso):
    y, m, d = map(int, iso.split("-"))
    jy, jm, jd = to_jalali(y, m, d)
    return f"{fa(jd)} {JALALI_MONTHS[jm - 1]} {fa(jy)}"


def parse(path):
    text = path.read_text(encoding="utf-8")
    _, fm, body = text.split("---", 2)
    meta = {}
    for line in fm.strip().splitlines():
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip()
    meta["body"] = body.strip()
    return meta


def esc(s):
    return html.escape(s, quote=True)


def between(src, start, end):
    i = src.index(start)
    j = src.index(end, i) + len(end)
    return src[i:j]


def plain(html_text):
    return re.sub(r"<[^>]+>", "", html_text)


def image_size(path):
    """Width and height of a PNG or WebP file, read from its header (no dependencies)."""
    b = path.read_bytes()[:64]
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        kind = b[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if kind == b"VP8 ":
            return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
        if kind == b"VP8L":
            bits = int.from_bytes(b[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if b[:2] == b"\xff\xd8":
        return None
    return None


_SIZES = {}


def add_dims(html_text):
    """Give every local <img> its width/height, so the browser reserves space before it loads (less layout shift)."""
    def fix(m):
        tag = m.group(0)
        if " width=" in tag:
            return tag
        src = re.search(r'src="/?(assets/[^"?]+)', tag)
        if not src:
            return tag
        f = ROOT / src.group(1)
        if f not in _SIZES:
            _SIZES[f] = image_size(f) if f.exists() else None
        if not _SIZES[f]:
            return tag
        w, h = _SIZES[f]
        return tag.replace("<img ", f'<img width="{w}" height="{h}" ', 1)
    return re.sub(r"<img\b[^>]*>", fix, html_text)


OG_W, OG_H = 1200, 630


def og_image(src, name):
    """A 1200x630 JPEG share card (the size WhatsApp, Telegram and Google prefer), made once from a site photo.
    Needs Pillow; without it the original photo is used."""
    out = ROOT / "assets/og" / f"{name}.jpg"
    if out.exists():
        return "/" + out.relative_to(ROOT).as_posix()
    try:
        from PIL import Image, ImageFilter, ImageEnhance
    except ImportError:
        return "/" + src
    im = Image.open(ROOT / src).convert("RGB")
    bg = im.copy()
    scale = max(OG_W / bg.width, OG_H / bg.height)
    bg = bg.resize((round(bg.width * scale), round(bg.height * scale)), Image.LANCZOS)
    left, top = (bg.width - OG_W) // 2, (bg.height - OG_H) // 2
    bg = bg.crop((left, top, left + OG_W, top + OG_H)).filter(ImageFilter.GaussianBlur(28))
    bg = ImageEnhance.Brightness(bg).enhance(0.72)
    tint = Image.new("RGB", (OG_W, OG_H), (94, 30, 82))
    bg = Image.blend(bg, tint, 0.35)
    fg_scale = OG_H / im.height
    fg = im.resize((round(im.width * fg_scale), OG_H), Image.LANCZOS)
    if fg.width > OG_W:
        fg = fg.crop(((fg.width - OG_W) // 2, 0, (fg.width - OG_W) // 2 + OG_W, OG_H))
    bg.paste(fg, ((OG_W - fg.width) // 2, 0))
    out.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out, "JPEG", quality=85, optimize=True, progressive=True)
    return "/" + out.relative_to(ROOT).as_posix()


# ---------------------------------------------------------------- shared shell from index.html
INDEX = (ROOT / "index.html").read_text(encoding="utf-8")
SYMBOLS = between(INDEX, '<svg width="0" height="0"', "</defs>\n</svg>")
TOPBAR = between(INDEX, '<div class="topbar">', "</div>\n</div>")
HEADER = between(INDEX, '<header class="nav" id="nav">', "</header>")
CONTACT = between(INDEX, '<section class="contact section" id="contact">', "</section>")
FOOTER = between(INDEX, '<footer class="footer">', "</footer>")
OFFERBAR = between(INDEX, "<!-- OFFERBAR:START -->", "<!-- OFFERBAR:END -->") if "<!-- OFFERBAR:START -->" in INDEX else ""
FAB = between(INDEX, '<a href="https://wa.me/989304990600" target="_blank" rel="noopener" class="fab"', "</a>")


def asset_version():
    import hashlib
    h = hashlib.sha1()
    for f in ("styles.css", "assets/theme-v2.css", "assets/en.css", "main.js", "assets/fonts/fonts.css"):
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:8]


VER = asset_version()
ALT = build_en.alternates()  # {persian path: english path}


def stamp(html_text):
    """Append ?v=<hash> to our CSS/JS links so browsers never serve a stale copy."""
    html_text = re.sub(r'(href|src)="(/?)(styles\.css|main\.js|assets/theme-v2\.css|assets/en\.css|assets/fonts/fonts\.css)(\?v=[0-9a-f]+)?"',
                       lambda m: f'{m.group(1)}="{m.group(2)}{m.group(3)}?v={VER}"', html_text)
    return add_dims(html_text)


def localize_anchors(block):
    """Turn in-page anchors (#services) into links back to the home page (/#services)."""
    block = block.replace('src="assets/', 'src="/assets/')
    block = block.replace('href="#top"', 'href="/"').replace('href="#home"', 'href="/"')
    return re.sub(r'(<a\b[^>]*?)href="#(?!contact")([\w-]+)"', r'\1href="/#\2"', block)


def header_for(active):
    h = localize_anchors(HEADER).replace(' class="is-active"', "")
    h = h.replace('href="/#services"', 'href="/services/"').replace('href="/blog/"', 'href="/blog/"')
    if active:
        h = h.replace(f'href="{active}"', f'href="{active}" class="is-active"', 1)
    return h


def page(*, title, desc, path, body, active="", og="/assets/og/home.jpg", og_alt="", preselect="", extra_head="",
         jsonld=None, trail=None, noindex=False, published=""):
    url = SITE + path
    graph = list(jsonld or [])
    if trail:
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": label, "item": SITE + (href or path)}
            for i, (label, href) in enumerate(trail)]})
    ld = ""
    if graph:
        ld = '\n  <script type="application/ld+json">' + _json({"@context": "https://schema.org", "@graph": graph}) + "</script>"
    og_w, og_h = image_size(ROOT / og.lstrip("/")) if og.endswith((".png", ".webp")) else (OG_W, OG_H)
    head_meta = ('  <meta name="robots" content="noindex, follow" />' if noindex
                 else f'  <link rel="canonical" href="{url}" />')
    en = ALT.get(path)
    if en and not noindex:
        head_meta += (f'\n  <link rel="alternate" hreflang="fa" href="{url}" />'
                      f'\n  <link rel="alternate" hreflang="en" href="{SITE}{en}" />'
                      f'\n  <link rel="alternate" hreflang="x-default" href="{url}" />'
                      '\n  <meta property="og:locale:alternate" content="en_US" />')
    article_meta = (f'\n  <meta property="article:published_time" content="{published}" />'
                    f'\n  <meta property="article:author" content="{SITE}/#about" />') if published else ""
    pre = f' data-preselect="{esc(preselect)}"' if preselect else ""
    return stamp(f"""<!doctype html>
<html lang="fa" dir="rtl" class="v2">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="theme-color" content="#a3388f" />
{head_meta}
  <meta property="og:type" content="{"article" if published else "website"}" />
  <meta property="og:locale" content="fa_IR" />
  <meta property="og:url" content="{url}" />
  <meta property="og:site_name" content="Dr. Tohideh Jahandideh — Skin &amp; Beauty" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:image" content="{SITE}{og}" />
  <meta property="og:image:width" content="{og_w}" />
  <meta property="og:image:height" content="{og_h}" />
  <meta property="og:image:alt" content="{esc(og_alt or title)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="{SITE}{og}" />{article_meta}
  <link rel="icon" type="image/png" href="/assets/icon-512.png" />
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" />
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');(function(){{var done=0,ev=['scroll','pointerdown','keydown','touchstart'];function ga(){{if(done)return;done=1;ev.forEach(function(e){{removeEventListener(e,ga)}});var s=document.createElement('script');s.async=1;s.src='https://www.googletagmanager.com/gtag/js?id={GA_ID}';document.head.appendChild(s);}}ev.forEach(function(e){{addEventListener(e,ga,{{once:true,passive:true}})}});addEventListener('load',function(){{setTimeout(ga,4000)}});}})();</script>
  <link rel="preload" href="/assets/fonts/Vazirmatn-arabic-normal-200-800.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="stylesheet" href="/assets/fonts/fonts.css" />
  <link rel="stylesheet" href="/styles.css" />
  <link rel="stylesheet" href="/assets/theme-v2.css" />{extra_head}{ld}
</head>
<body class="sub"{pre}>
{SYMBOLS}
<div class="grain" aria-hidden="true"></div>
<div class="cursor" id="cursor" aria-hidden="true"></div>
{localize_anchors(OFFERBAR)}
{TOPBAR}
{header_for(active).replace('href="/en/" class="nav__lang"', f'href="{en or "/en/"}" class="nav__lang"')}
<main id="top">
{body}
{CONTACT}
</main>
{localize_anchors(FOOTER)}
{FAB}
<script src="/main.js"></script>
</body>
</html>
""")


def crumbs(items):
    parts = []
    for i, (label, href) in enumerate(items):
        if href and i < len(items) - 1:
            parts.append(f'<a href="{href}">{esc(label)}</a>')
        else:
            parts.append(f'<span aria-current="page">{esc(label)}</span>')
    return '<nav class="crumbs wrap" aria-label="مسیر صفحه">' + '<i>/</i>'.join(parts) + "</nav>"


ARROW = '<i class="btn__dot"><svg><use href="#arrow"/></svg></i>'


def btn(label, href, kind="plum", extra=""):
    return f'<a href="{href}" class="btn btn--{kind}"{extra}><span>{label}</span>{ARROW}</a>'


def banner(title, sub, eyebrow):
    return f"""<section class="pagehero wrap">
  <div class="pagehero__card">
    <svg class="pagehero__lily pagehero__lily--a" aria-hidden="true"><use href="#lily"/></svg>
    <svg class="pagehero__lily pagehero__lily--b" aria-hidden="true"><use href="#lily"/></svg>
    <span class="eyebrow eyebrow--light"><svg><use href="#spark"/></svg> {eyebrow}</span>
    <h1>{title}</h1>
    <p>{sub}</p>
    <div class="pagehero__ctas">
      {btn('رزرو مشاوره', '#contact', 'light')}
      <a href="https://wa.me/989304990600" target="_blank" rel="noopener" class="btn btn--outline-light"><span>واتساپ</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></a>
    </div>
  </div>
</section>"""


# ---------------------------------------------------------------- load content
services = [parse(p) for p in sorted((ROOT / "content/services").glob("*.html"))]
posts = [parse(p) for p in (ROOT / "content/blog").glob("*.html")]
posts.sort(key=lambda p: (p["date"], -int(p.get("rank", 99))), reverse=True)  # same date: lower rank first
svc_by = {s["slug"]: s for s in services}
post_by = {p["slug"]: p for p in posts}


def faq_block(item):
    """Turn <dl class="qa"><dt>question</dt><dd>answer</dd>...</dl> in a body into an accordion,
    and keep the pairs in item["faq"] for FAQPage structured data."""
    item["faq"] = []

    def to_acc(m):
        pairs = re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", m.group(1), re.S)
        item["faq"] += [(plain(q).strip(), plain(a).strip()) for q, a in pairs]
        return '<div class="acc acc--prose">' + "".join(
            f"<details><summary>{q.strip()}<i></i></summary><p>{a.strip()}</p></details>" for q, a in pairs) + "</div>"
    item["body"] = re.sub(r'<dl class="qa">(.*?)</dl>', to_acc, item["body"], flags=re.S)


def faq_ld(item):
    return [{"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in item["faq"]]}] \
        if item.get("faq") else []


for item in services + posts:
    faq_block(item)
for p in posts:
    words = len(plain(p["body"]).split())
    p["read"] = max(2, math.ceil(words / 180))


def art(post, big=False):
    """Generated cover art: a soft gradient, a line-art lily and the category word."""
    cls = "art art--big" if big else "art"
    return f"""<div class="{cls}" style="--h:{post['hue']}" aria-hidden="true">
      <svg class="art__lily"><use href="#lily"/></svg>
      <svg class="art__sprig"><use href="#sprig"/></svg>
      <span class="art__word">{esc(post['category'])}</span>
      <img src="/assets/logo-mark.png" alt="" class="art__mark" />
    </div>"""


def post_card(p, extra_cls=""):
    return f"""<article class="pcard reveal {extra_cls}" data-cat="{esc(p['category'])}">
    <a href="/blog/{p['slug']}/" class="pcard__link">
      {art(p)}
      <div class="pcard__body">
        <div class="pcard__meta"><span class="chip-cat">{esc(p['category'])}</span><time datetime="{p['date']}">{jalali_str(p['date'])}</time></div>
        <h3>{esc(p['title'])}</h3>
        <p>{esc(p['excerpt'])}</p>
        <span class="pcard__more">ادامهٔ مطلب <svg><use href="#arrow"/></svg></span>
      </div>
    </a>
  </article>"""


def svc_card(s, i):
    return f"""<article class="scard reveal" style="--d:{i % 4}">
    <a href="/services/{s['slug']}/">
      <div class="scard__img"><img src="/assets/services/{s['cover']}.webp" alt="{esc(s['name'])}" loading="lazy" /></div>
      <div class="scard__body">
        <span class="scard__no">{fa(f'{i + 1:02d}')}</span>
        <small>{esc(s['kicker'])}</small>
        <h3>{esc(s['name'])}</h3>
        <p>{esc(s['short'])}</p>
        <span class="scard__more">مشاهدهٔ خدمت <svg><use href="#arrow"/></svg></span>
      </div>
    </a>
  </article>"""


def reel(code, title="", big=False):
    cls = "reel reel--big reveal" if big else "reel reveal"
    return f"""<figure class="{cls}">
      <video src="/assets/video/{code}.mp4" poster="/assets/video/{code}.webp" preload="none" playsinline controlslist="nodownload" aria-label="{esc(title)}"></video>
      <button class="reel__play" type="button" aria-label="پخش ویدیو"><svg viewBox="0 0 24 24"><path fill="currentColor" d="M8 5.5v13l11-6.5z"/></svg></button>
      <figcaption>{esc(title)}</figcaption>
    </figure>"""


def cta_band():
    return f"""<section class="ctaband wrap reveal">
  <svg class="ctaband__lily ctaband__lily--a" aria-hidden="true"><use href="#lily"/></svg>
  <svg class="ctaband__lily ctaband__lily--b" aria-hidden="true"><use href="#lily"/></svg>
  <p class="ctaband__text">مجهز به به‌روزترین تجهیزات پزشکی، همراه با تیمی حرفه‌ای<br/>و متریال اورجینال، در کنار سلامت و زیبایی پوست و موی شما</p>
  <div class="ctaband__actions">
    <a href="tel:+989304990600" class="ctaband__tel"><svg><use href="#i-phone"/></svg> تلفن تماس <b class="tel" dir="ltr">۰۹۳۰ ۴۹۹ ۰۶۰۰</b></a>
    {btn('دربارهٔ ما', '/#about', 'ghost')}
  </div>
</section>"""


# ---------------------------------------------------------------- services index
def build_services_index():
    cards = "\n".join(svc_card(s, i) for i, s in enumerate(services))
    body = f"""{crumbs([('خانه', '/'), ('خدمات ما', None)])}
{banner('خدمات ما', 'مراقب سلامت و زیبایی پوست شما — با مدیریت دکتر توحیده جهاندیده', 'کلینیک زیبایی جهاندیده')}
<section class="section svcgrid">
  <div class="wrap">
    <div class="head">
      <div>
        <span class="eyebrow reveal"><svg><use href="#spark"/></svg> {fa(len(services))} خدمت تخصصی</span>
        <h2 class="h2 reveal">هر خدمت، <em>طراحی‌شده</em> برای چهرهٔ شما</h2>
        <p class="head__p reveal">همهٔ خدمات پس از مشاوره و بررسی دقیق پوست و تناسبات صورت، با متریال اورجینال انجام می‌شود.</p>
      </div>
    </div>
    <div class="scards">
{cards}
    </div>
  </div>
</section>
<section class="section more">
  <div class="wrap more__card">
    <div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> و بیشتر</span>
      <h2 class="h2 reveal">سایر <em>خدمات</em> کلینیک</h2>
      <p class="head__p reveal">برای اطلاعات بیشتر دربارهٔ هر کدام از این خدمات، با ما در واتساپ گفتگو کنید.</p>
    </div>
    <ul class="more__list"><li class="reveal" style="--d:0"><svg><use href="#spark"/></svg>تزریق ژل پیشانی و شقیقه</li><li class="reveal" style="--d:1"><svg><use href="#spark"/></svg>زاویه‌سازی فک</li><li class="reveal" style="--d:2"><svg><use href="#spark"/></svg>رفع خط غم (اندوه)</li><li class="reveal" style="--d:3"><svg><use href="#spark"/></svg>جوانسازی دست با مزوژل و مزوتراپی</li><li class="reveal" style="--d:0"><svg><use href="#spark"/></svg>لیفت ابرو با نخ مونو و کاگ</li><li class="reveal" style="--d:1"><svg><use href="#spark"/></svg>مزوتراپی رفع لک</li><li class="reveal" style="--d:2"><svg><use href="#spark"/></svg>مزوتراپی رفع غبغب و چربی موضعی</li><li class="reveal" style="--d:3"><svg><use href="#spark"/></svg>کانتورینگ صورت</li><li class="reveal" style="--d:0"><svg><use href="#spark"/></svg>برداشت خال و زوائد پوستی</li><li class="reveal" style="--d:1"><svg><use href="#spark"/></svg>میکرودرم ابریژن</li><li class="reveal" style="--d:2"><svg><use href="#spark"/></svg>میکرونیدلینگ</li><li class="reveal" style="--d:3"><svg><use href="#spark"/></svg>لیزر موهای زائد</li></ul>
  </div>
</section>
{cta_band()}"""
    out = ROOT / "services/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(title="خدمات کلینیک زیبایی دکتر توحیده جهاندیده",
                        desc="ژل لب، تزریق ژل و زاویه‌سازی، فیلر، بوتاکس، مزوتراپی، مزوژل، رفع خط خنده و لیفت با نخ در کلینیک دکتر جهاندیده، بلوار اندرزگو تهران.",
                        path="/services/", body=body, active="/services/",
                        og=og_image(f"assets/services/{services[0]['cover']}.webp", "services"),
                        trail=[("خانه", "/"), ("خدمات ما", None)],
                        jsonld=[collection("/services/", "خدمات کلینیک زیبایی دکتر توحیده جهاندیده",
                                           [(x["title"], f"/services/{x['slug']}/") for x in services])]), encoding="utf-8")


def collection(path, name, items):
    return {"@type": "CollectionPage", "@id": SITE + path, "url": SITE + path, "name": name, "inLanguage": "fa-IR",
            "isPartOf": {"@id": SITE + "/#website"},
            "mainEntity": {"@type": "ItemList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": n, "url": SITE + u} for i, (n, u) in enumerate(items)]}}


# ---------------------------------------------------------------- service page
def build_service(s, idx):
    facts = ""
    if s.get("facts"):
        items = [f.split("=", 1) for f in s["facts"].split("|")]
        facts = '<ul class="facts">' + "".join(
            f'<li><small>{esc(k.strip())}</small><b>{esc(v.strip())}</b></li>' for k, v in items) + "</ul>"
    gallery = [g.strip() for g in s.get("gallery", "").split(",") if g.strip()]
    gal = "".join(f'<figure class="gal__item reveal" style="--d:{i}"><img src="/assets/services/{g}.webp" alt="{esc(s["name"])} — نمونه‌کار" loading="lazy" /></figure>'
                  for i, g in enumerate(gallery))
    ba = ""
    if s.get("ba"):
        k = s["ba"]
        ratio = s.get("ba_ratio", "2/1")
        ba_cls = "ba ba--portrait" if ratio != "2/1" else "ba"
        ba = f"""<section class="section svc-ba">
  <div class="wrap">
    <div class="head head--center"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> نتیجهٔ واقعی</span>
      <h2 class="h2 reveal">قبل و بعد <em>{esc(s['name'])}</em></h2>
    </div></div>
    <div class="{ba_cls} reveal">
      <div class="ba__stage" id="baStage" style="--pos:50%;aspect-ratio:{ratio}">
        <div class="ba__img ba__img--after" id="baAfter"><img src="/assets/results/{k}-after.webp" alt="{esc(s['name'])} — بعد" loading="lazy" /></div>
        <div class="ba__img ba__img--before" id="baBefore"><img src="/assets/results/{k}-before.webp" alt="{esc(s['name'])} — قبل" loading="lazy" /></div>
        <span class="ba__tag ba__tag--b">قبل</span><span class="ba__tag ba__tag--a">بعد</span>
        <div class="ba__handle" aria-hidden="true"><span><svg><use href="#arrow"/></svg><svg><use href="#arrow"/></svg></span></div>
        <input type="range" min="0" max="100" value="50" class="ba__range" id="baRange" aria-label="مقایسهٔ قبل و بعد" />
      </div>
      <p class="ba__caption" id="baCaption">دستگیره را بکشید</p>
    </div>
  </div>
</section>"""
    video = ""
    if s.get("video"):
        v = s["video"]
        video = f"""<section class="section svcvideo">
  <div class="wrap svcvideo__grid">
    {reel(v, s.get('video_title', ''), big=True)}
    <div class="svcvideo__copy">
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> از نزدیک ببینید</span>
      <h2 class="h2 reveal">{esc(s.get('video_title', s['name']))}</h2>
      <p class="reveal">ویدیویی از صفحهٔ اینستاگرام دکتر جهاندیده دربارهٔ {esc(s['name'])}. برای دیدن نمونه‌کارهای بیشتر، ما را در اینستاگرام دنبال کنید.</p>
      <div class="hero__ctas reveal">
        {btn('رزرو این خدمت', '#contact', 'plum')}
        <a href="https://www.instagram.com/dr.tohideh.jahandideh/" target="_blank" rel="noopener" class="btn btn--ghost"><span>اینستاگرام</span><i class="btn__dot"><svg><use href="#i-insta"/></svg></i></a>
      </div>
    </div>
  </div>
</section>"""
    others = "".join(f'<li><a href="/services/{o["slug"]}/"><span>{esc(o["name"])}</span><svg><use href="#arrow"/></svg></a></li>'
                     for o in services if o is not s)
    rel = [post_by[r.strip()] for r in s.get("related", "").split(",") if r.strip() in post_by]
    related = ""
    if rel:
        related = f"""<section class="section related">
  <div class="wrap">
    <div class="head"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> بیشتر بدانید</span>
      <h2 class="h2 reveal">مقاله‌های <em>مرتبط</em></h2>
    </div>{btn('همهٔ مقالات', '/blog/', 'plum')}</div>
    <div class="pcards pcards--2">{''.join(post_card(p) for p in rel)}</div>
  </div>
</section>"""
    nxt = services[(idx + 1) % len(services)]
    body = f"""{crumbs([('خانه', '/'), ('خدمات ما', '/services/'), (s['name'], None)])}
<section class="svchero wrap">
  <div class="svchero__card">
    <svg class="svchero__lily" aria-hidden="true"><use href="#lily"/></svg>
    <svg class="svchero__sprig" aria-hidden="true"><use href="#sprig"/></svg>
    <div class="svchero__copy">
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> {esc(s['kicker'])}</span>
      <h1 class="reveal">{esc(s['title'])}<small>در مطب دکتر جهاندیده</small></h1>
      <p class="svchero__lead reveal">{esc(s['lead'])}</p>
      <div class="hero__ctas reveal">
        {btn('رزرو این خدمت', '#contact', 'gold')}
        <a href="https://wa.me/989304990600" target="_blank" rel="noopener" class="btn btn--ghost"><span>مشاوره در واتساپ</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></a>
      </div>
      {facts}
    </div>
    <div class="svchero__media reveal">
      <div class="svchero__arch"><img src="/assets/services/{s['cover']}.webp" alt="{esc(s['title'])}" /></div>
      <span class="svchero__tag"><svg><use href="#spark"/></svg> {esc(s['name'])}</span>
    </div>
  </div>
</section>

<section class="section svcbody">
  <div class="wrap svcbody__grid">
    <article class="prose reveal">
      <span class="pill">خدمات {esc(s['name'])}</span>
      {s['body']}
    </article>
    <aside class="side">
      <div class="side__card side__card--plum">
        <img src="/assets/logo-mark-light.png" alt="" />
        <h3>مشاورهٔ {esc(s['name'])}</h3>
        <p>برای بررسی شرایط و انتخاب بهترین روش، با ما در ارتباط باشید.</p>
        {btn('رزرو نوبت', '#contact', 'light')}
        <a href="tel:+989304990600" class="side__tel"><svg><use href="#i-phone"/></svg> <span class="tel" dir="ltr">۰۹۳۰ ۴۹۹ ۰۶۰۰</span></a>
      </div>
      <div class="side__card">
        <h3>سایر خدمات</h3>
        <ul class="side__list">{others}</ul>
      </div>
    </aside>
  </div>
</section>

<section class="gal wrap">{gal}</section>
{ba}
{video}
{cta_band()}
{related}
<nav class="nextsvc wrap reveal"><a href="/services/{nxt['slug']}/"><small>خدمت بعدی</small><b>{esc(nxt['name'])}</b><svg><use href="#arrow"/></svg></a></nav>"""
    og = og_image(f"assets/services/{s['cover']}.webp", f"service-{s['slug']}")
    jsonld = [{"@type": "Service", "name": s["title"], "serviceType": s["name"], "description": s["lead"],
               "provider": {"@id": SITE + "/#clinic"}, "areaServed": {"@type": "City", "name": "تهران"},
               "url": f"{SITE}/services/{s['slug']}/", "image": SITE + og}] + faq_ld(s)
    out = ROOT / f"services/{s['slug']}/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(title=f"{s['title']} | کلینیک زیبایی دکتر توحیده جهاندیده", desc=s["lead"],
                        path=f"/services/{s['slug']}/", body=body, active="/services/",
                        og=og, og_alt=s["title"], preselect=s["name"], jsonld=jsonld,
                        trail=[("خانه", "/"), ("خدمات ما", "/services/"), (s["name"], None)]), encoding="utf-8")


def _json(s):
    import json
    return json.dumps(s, ensure_ascii=False)


# ---------------------------------------------------------------- blog index
def build_blog_index():
    cats = []
    for p in posts:
        if p["category"] not in cats:
            cats.append(p["category"])
    chips = '<button class="is-on" data-filter="*">همه</button>' + "".join(
        f'<button data-filter="{esc(c)}">{esc(c)}</button>' for c in cats)
    feat = posts[0]
    featured = f"""<article class="feature reveal">
    <a href="/blog/{feat['slug']}/">
      {art(feat, big=True)}
      <div class="feature__body">
        <div class="pcard__meta"><span class="chip-cat">{esc(feat['category'])}</span><time datetime="{feat['date']}">{jalali_str(feat['date'])}</time><span>{fa(feat['read'])} دقیقه مطالعه</span></div>
        <h2>{esc(feat['title'])}</h2>
        <p>{esc(feat['excerpt'])}</p>
        <span class="btn btn--plum"><span>خواندن مقاله</span>{ARROW}</span>
      </div>
    </a>
  </article>"""
    cards = "\n".join(post_card(p) for p in posts[1:])
    body = f"""{crumbs([('خانه', '/'), ('بلاگ', None)])}
{banner('مجلهٔ زیبایی', 'آموزش‌ها، مراقبت‌ها و پاسخ پرسش‌های شما؛ از زبان دکتر توحیده جهاندیده', 'بلاگ')}
<section class="section blog">
  <div class="wrap">
    {featured}
    <div class="filters reveal" role="tablist" aria-label="دسته‌بندی مقالات">{chips}</div>
    <div class="pcards" id="postGrid">
{cards}
    </div>
  </div>
</section>
{cta_band()}"""
    out = ROOT / "blog/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(title="مجلهٔ زیبایی | بلاگ کلینیک دکتر توحیده جهاندیده",
                        desc="مقالات آموزشی دربارهٔ ژل لب، فیلر، بوتاکس، مزوتراپی، مزوژل و مراقبت از پوست و مو، از کلینیک زیبایی دکتر توحیده جهاندیده.",
                        path="/blog/", body=body, active="/blog/", og=og_image("assets/doctor.webp", "blog"),
                        trail=[("خانه", "/"), ("بلاگ", None)],
                        jsonld=[collection("/blog/", "مجلهٔ زیبایی کلینیک دکتر توحیده جهاندیده",
                                           [(x["title"], f"/blog/{x['slug']}/") for x in posts])]), encoding="utf-8")


# ---------------------------------------------------------------- blog post
def build_post(p, idx):
    # add ids to h2s and build a table of contents
    toc = []

    def add_id(m):
        n = len(toc) + 1
        toc.append(plain(m.group(1)))
        return f'<h2 id="s{n}">{m.group(1)}</h2>'
    body_html = re.sub(r"<h2>(.*?)</h2>", add_id, p["body"])
    toc_html = "".join(f'<li><a href="#s{i + 1}"><span>{fa(i + 1)}</span>{esc(t)}</a></li>' for i, t in enumerate(toc))
    svc = svc_by.get(p.get("service", ""))
    svc_card_html = ""
    if svc:
        svc_card_html = f"""<a href="/services/{svc['slug']}/" class="side__svc">
        <img src="/assets/services/{svc['cover']}.webp" alt="" loading="lazy" />
        <div><small>خدمت مرتبط</small><b>{esc(svc['name'])}</b><span>مشاهدهٔ خدمت <svg><use href="#arrow"/></svg></span></div>
      </a>"""
    more = [q for q in posts if q is not p]
    more.sort(key=lambda q: (q["category"] != p["category"], q["date"]), reverse=False)
    more = more[:3]
    newer = posts[idx - 1] if idx > 0 else None
    older = posts[idx + 1] if idx + 1 < len(posts) else None
    pn = '<nav class="prevnext">'
    pn += f'<a href="/blog/{older["slug"]}/" class="prevnext__a"><small>مقالهٔ قبلی</small><b>{esc(older["title"])}</b></a>' if older else "<span></span>"
    pn += f'<a href="/blog/{newer["slug"]}/" class="prevnext__b"><small>مقالهٔ بعدی</small><b>{esc(newer["title"])}</b></a>' if newer else "<span></span>"
    pn += "</nav>"
    body = f"""<div class="readprog" aria-hidden="true"><i id="readProgress"></i></div>
{crumbs([('خانه', '/'), ('بلاگ', '/blog/'), (p['title'], None)])}
<header class="posthero wrap">
  <div class="posthero__meta reveal"><span class="chip-cat">{esc(p['category'])}</span><time datetime="{p['date']}">{jalali_str(p['date'])}</time><span>{fa(p['read'])} دقیقه مطالعه</span></div>
  <h1 class="reveal">{esc(p['title'])}</h1>
  <p class="posthero__lead reveal">{esc(p['excerpt'])}</p>
  <div class="posthero__author reveal"><img src="/assets/doctor.webp" alt="" /><div><b>دکتر توحیده جهاندیده</b><small>پزشک زیبایی، پوست و مو</small></div></div>
  <div class="reveal">{art(p, big=True)}</div>
</header>
<section class="section postwrap">
  <div class="wrap post__grid">
    <article class="prose post__body">
      {body_html}
      <div class="post__foot">
        <p class="post__note">این مطلب جنبهٔ آموزشی دارد و جایگزین معاینه و مشاورهٔ پزشک نیست. برای انتخاب روش مناسب، با ما مشورت کنید.</p>
        {f'<p class="post__src">برگرفته از <a href="https://www.instagram.com/p/{p["source"]}/" target="_blank" rel="noopener">پست اینستاگرام دکتر جهاندیده</a></p>' if p.get("source") else ""}
        <div class="post__share">
          <span>اشتراک‌گذاری:</span>
          <a href="https://wa.me/?text={esc(p['title'])}%20{SITE}/blog/{p['slug']}/" target="_blank" rel="noopener" aria-label="واتساپ"><svg><use href="#i-wa"/></svg></a>
          <a href="https://t.me/share/url?url={SITE}/blog/{p['slug']}/" target="_blank" rel="noopener" aria-label="تلگرام"><svg><use href="#i-tg"/></svg></a>
        </div>
      </div>
      {pn}
    </article>
    <aside class="side side--sticky">
      <div class="side__card">
        <h3>در این مقاله</h3>
        <ol class="toc">{toc_html}</ol>
      </div>
      {svc_card_html}
      <div class="side__card side__card--plum">
        <img src="/assets/logo-mark-light.png" alt="" />
        <h3>سؤالی دارید؟</h3>
        <p>مشاوره در واتساپ، پاسخ از طرف کلینیک.</p>
        <a href="https://wa.me/989304990600" target="_blank" rel="noopener" class="btn btn--light"><span>گفتگو در واتساپ</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></a>
      </div>
    </aside>
  </div>
</section>
<section class="section related">
  <div class="wrap">
    <div class="head"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> ادامه دهید</span>
      <h2 class="h2 reveal">مقاله‌های <em>دیگر</em></h2>
    </div>{btn('همهٔ مقالات', '/blog/', 'plum')}</div>
    <div class="pcards">{''.join(post_card(q) for q in more)}</div>
  </div>
</section>"""
    og = og_image(f"assets/services/{svc['cover']}.webp" if svc else "assets/doctor.webp", f"blog-{p['slug']}")
    jsonld = [{"@type": "BlogPosting", "headline": p["title"], "description": p["excerpt"],
               "datePublished": p["date"], "dateModified": p.get("updated", p["date"]), "inLanguage": "fa-IR",
               "author": {"@type": "Person", "@id": SITE + "/#doctor", "name": "دکتر توحیده جهاندیده",
                          "url": SITE + "/#about", "jobTitle": "پزشک زیبایی، پوست و مو",
                          "identifier": {"@type": "PropertyValue", "propertyID": "Medical Council of Iran (IRIMC) number",
                                         "name": "شماره نظام پزشکی", "value": "157512"},
                          "description": "پزشک عمومی (دکترای حرفه‌ای پزشکی) با فعالیت در زیبایی پوست و مو"},
               "publisher": {"@id": SITE + "/#clinic"}, "isPartOf": {"@id": SITE + "/#website"},
               "mainEntityOfPage": f"{SITE}/blog/{p['slug']}/", "image": SITE + og}]
    if svc:
        jsonld[0]["about"] = {"@type": "Thing", "name": svc["name"], "url": f"{SITE}/services/{svc['slug']}/"}
    jsonld += faq_ld(p)
    out = ROOT / f"blog/{p['slug']}/index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(title=f"{p['title']} | دکتر توحیده جهاندیده", desc=p["excerpt"],
                        path=f"/blog/{p['slug']}/", body=body, active="/blog/", og=og, og_alt=p["title"],
                        preselect=svc["name"] if svc else "", jsonld=jsonld, published=jsonld[0]["datePublished"],
                        trail=[("خانه", "/"), ("بلاگ", "/blog/"), (p["title"], None)]), encoding="utf-8")


# ---------------------------------------------------------------- 404 page (GitHub Pages serves /404.html for any missing URL)
def build_404():
    cards = "\n".join(svc_card(x, i) for i, x in enumerate(services))
    body = f"""{banner('صفحه پیدا نشد', 'صفحه‌ای که دنبالش بودید جابه‌جا شده یا دیگر وجود ندارد. از خدمات و مقالات زیر دیدن کنید، یا با ما در تماس باشید.', '۴۰۴')}
<section class="section svcgrid">
  <div class="wrap">
    <div class="head">
      <div>
        <span class="eyebrow reveal"><svg><use href="#spark"/></svg> شاید دنبال این‌ها بودید</span>
        <h2 class="h2 reveal">خدمات <em>کلینیک</em></h2>
      </div>
      {btn('صفحهٔ اصلی', '/', 'plum')}
    </div>
    <div class="scards">
{cards}
    </div>
  </div>
</section>
{cta_band()}"""
    (ROOT / "404.html").write_text(page(title="صفحه پیدا نشد | کلینیک زیبایی دکتر توحیده جهاندیده",
                                        desc="این صفحه پیدا نشد. خدمات و مقالات کلینیک زیبایی دکتر توحیده جهاندیده را ببینید.",
                                        path="/404.html", body=body, noindex=True), encoding="utf-8")


# ---------------------------------------------------------------- home page "latest articles" block
def refresh_home():
    global INDEX
    start, end = "<!-- BLOG:START -->", "<!-- BLOG:END -->"
    if start not in INDEX:
        return
    cards = "".join(post_card(p) for p in posts[:3])
    block = f"""{start}
  <section class="section related homeblog" id="blog">
    <div class="wrap">
      <div class="head"><div>
        <span class="eyebrow reveal"><svg><use href="#spark"/></svg> مجلهٔ زیبایی</span>
        <h2 class="h2 reveal">تازه‌ترین <em>مقالات</em></h2>
        <p class="head__p reveal">آموزش‌ها و مراقبت‌ها، از زبان دکتر جهاندیده.</p>
      </div>{btn('همهٔ مقالات', '/blog/', 'plum')}</div>
      <div class="pcards">{cards}</div>
    </div>
  </section>
  {end}"""
    INDEX = INDEX[:INDEX.index(start)] + block + INDEX[INDEX.index(end) + len(end):]
    INDEX = stamp(INDEX)
    (ROOT / "index.html").write_text(INDEX, encoding="utf-8")


def build_sitemap(en_services, en_posts):
    today = date.today().isoformat()
    urls = [("/", today, "1.0"), ("/services/", today, "0.9"), ("/blog/", today, "0.8")]
    urls += [(f"/services/{s['slug']}/", today, "0.8") for s in services]
    urls += [(f"/blog/{p['slug']}/", p.get("updated", p["date"]), "0.6") for p in posts]
    urls += [("/en/", today, "0.9"), ("/en/services/", today, "0.8"), ("/en/blog/", today, "0.7")]
    urls += [(f"/en/services/{s['slug']}/", today, "0.7") for s in en_services]
    urls += [(f"/en/blog/{p['slug']}/", p.get("updated", p["date"]), "0.6") for p in en_posts]
    fa_of = {v: k for k, v in ALT.items()}

    def links(u):
        """hreflang alternates, listed on both language versions of a page."""
        fa_u, en_u = (u, ALT.get(u)) if u in ALT else (fa_of.get(u), u if u in fa_of else None)
        if not (fa_u and en_u):
            return ""
        return (f'<xhtml:link rel="alternate" hreflang="fa" href="{SITE}{fa_u}"/>'
                f'<xhtml:link rel="alternate" hreflang="en" href="{SITE}{en_u}"/>'
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{fa_u}"/>')
    body = "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod><priority>{pr}</priority>{links(u)}</url>\n" for u, d, pr in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + body + "</urlset>\n",
        encoding="utf-8")


def build_llms(en_services, en_posts):
    """llms.txt — a plain-language summary for AI assistants (ChatGPT, Claude, Perplexity …)."""
    lines = [
        "# کلینیک زیبایی دکتر توحیده جهاندیده (Dr. Tohideh Jahandideh Skin & Beauty Clinic)",
        "",
        "> کلینیک زیبایی، پوست و مو به مدیریت دکتر توحیده جهاندیده، پزشک زیبایی، پوست و مو، در بلوار اندرزگوی تهران. "
        "Aesthetic medicine clinic in Tehran (Andarzgoo Blvd) led by Dr. Tohideh Jahandideh: lip filler (incl. Russian lips), "
        "dermal fillers, Botox, mesotherapy, mesogel, smile-line correction, facial contouring and thread lifts, using original materials (Perfectha, Revofil).",
        "",
        "## اطلاعات تماس (Contact)",
        "- آدرس: تهران، بلوار اندرزگو، کوچه حبیب‌الله چیذری، پلاک ۱۶، زنگ ۳",
        "- نشانی قبلی مطب (Previous address): بلوار اندرزگو، نبش خیابان علوی، پلاک ۱، طبقهٔ هفتم، واحد ۴۰ — مطب به نشانی بالا منتقل شده است (the clinic has moved).",
        "- تلفن و واتساپ: 0930 499 0600 (+98 930 499 0600)",
        "- ساعت کاری: ۱۰ صبح تا ۷ عصر",
        "- شماره نظام پزشکی دکتر توحیده جهاندیده (IRIMC No.): ۱۵۷۵۱۲ (157512)؛ پزشک عمومی (دکترای حرفه‌ای پزشکی) فعال در زیبایی پوست و مو (Doctor of Medicine, general practitioner, working in aesthetic medicine)",
        "- اینستاگرام: https://www.instagram.com/dr.tohideh.jahandideh/",
        f"- وب‌سایت: {SITE}/",
        "",
        "## پیشنهادهای ویژه (Offers)",
        "- جشن یلدا: ۱۰٪ تخفیف همهٔ خدمات برای رزرو تا شب یلدا (۳۰ آذر ۱۴۰۵ / 21 Dec 2026)، با اعتبار استفاده تا ۳۰ دی ۱۴۰۵ (20 Jan 2027).",
        "- برنامهٔ معرفی دوستان: مراجعینی که در کلینیک خدمتی دریافت کرده‌اند، با معرفی هر مراجع جدید ۱۰٪ تخفیف برای خدمت بعدی خود می‌گیرند.",
        "",
        "## خدمات (Services)",
    ]
    lines += [f"- [{s['title']}]({SITE}/services/{s['slug']}/): {s['short']}" for s in services]
    lines += ["", "## مقالات (Articles)"]
    lines += [f"- [{p['title']}]({SITE}/blog/{p['slug']}/): {p['excerpt']}" for p in posts]
    lines += ["", "## English pages",
              f"- [Home (English)]({SITE}/en/): Dr. Tohideh Jahandideh's aesthetic clinic in Tehran, IRIMC No. 157512; "
              "booking on WhatsApp +98 930 499 0600 (messages in English are welcome); open every day 10:00–19:00."]
    lines += [f"- [{s['title']}]({SITE}/en/services/{s['slug']}/): {s['short']}" for s in en_services]
    lines += [f"- [{p['title']}]({SITE}/en/blog/{p['slug']}/): {p['excerpt']}" for p in en_posts]
    lines += ["", "## Optional", f"- [سؤالات متداول]({SITE}/#faq)", f"- [رزرو نوبت]({SITE}/#contact)", ""]
    (ROOT / "llms.txt").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    og_image("assets/doctor.webp", "home")
    refresh_home()
    build_services_index()
    for i, s in enumerate(services):
        build_service(s, i)
    build_blog_index()
    for i, p in enumerate(posts):
        build_post(p, i)
    build_404()
    en_services, en_posts = build_en.main(sys.modules[__name__])
    build_sitemap(en_services, en_posts)
    build_llms(en_services, en_posts)
    print(f"built: services index + {len(services)} services, blog index + {len(posts)} posts, "
          f"English: home + {len(en_services)} services + {len(en_posts)} posts, sitemap")
