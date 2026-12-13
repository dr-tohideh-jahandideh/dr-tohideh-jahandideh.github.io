"""
English pages under /en/ — run by build.py (python3 build.py), not on its own.

- Content: content/en/services/*.html (same slugs as the Persian services) and content/en/blog/*.html.
  An English post may name its Persian counterpart with `fa: <persian-slug>`; the two pages then link
  to each other with hreflang, and the language switch goes straight to the other version.
- The shell (header, contact form, footer) is written here in English; icons, cards, share images and
  helpers come from build.py, so the look stays the same. assets/en.css turns the layout left-to-right.
"""
import math
import re
from pathlib import Path

ROOT = Path(__file__).parent
EN_DIR = ROOT / "content/en"


def _parse(path):
    text = path.read_text(encoding="utf-8")
    _, fm, body = text.split("---", 2)
    meta = {k.strip(): v.strip() for k, v in (l.split(":", 1) for l in fm.strip().splitlines())}
    meta["body"] = body.strip()
    return meta


def load():
    services = [_parse(p) for p in sorted((EN_DIR / "services").glob("*.html"))]
    posts = [_parse(p) for p in (EN_DIR / "blog").glob("*.html")]
    posts.sort(key=lambda p: (p["date"], -int(p.get("rank", 99))), reverse=True)
    return services, posts


def alternates():
    """{persian path: english path} for every page that exists in both languages."""
    services, posts = load()
    pairs = {"/": "/en/", "/services/": "/en/services/", "/blog/": "/en/blog/"}
    pairs.update({f"/services/{s['slug']}/": f"/en/services/{s['slug']}/" for s in services})
    pairs.update({f"/blog/{p['fa']}/": f"/en/blog/{p['slug']}/" for p in posts if p.get("fa")})
    return pairs


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]


def en_date(iso):
    y, m, d = map(int, iso.split("-"))
    return f"{d} {MONTHS[m - 1]} {y}"


PHONE = '<span class="tel" dir="ltr">+98 930 499 0600</span>'
WA = "https://wa.me/989304990600"
IG = "https://www.instagram.com/dr.tohideh.jahandideh/"
ADDRESS = "No. 16 (bell 3), Habibollah Chizari Alley, Andarzgoo Blvd, Tehran, Iran"
OLD_ADDRESS = "corner of Alavi St, No. 1, 7th floor, unit 40, Andarzgoo Blvd"
FA_NAMES = {"gel-injection": "تزریق ژل", "lip-gel": "ژل لب", "filler": "فیلر", "botox": "بوتاکس",
            "mesotherapy": "مزوتراپی", "mesogel": "مزوژل", "smile-lines": "رفع خط خنده", "thread-lift": "لیفت با نخ"}


def main(b):
    """b is the build module (build.py), passed in so its helpers and shared SVG symbols are reused."""
    esc, plain, SITE = b.esc, b.plain, b.SITE
    services, posts = load()
    svc_by = {s["slug"]: s for s in services}
    post_by = {p["slug"]: p for p in posts}
    for item in services + posts:
        b.faq_block(item)
    for p in posts:
        p["read"] = max(2, math.ceil(len(plain(p["body"]).split()) / 220))
    fa_posts = {p["slug"] for p in b.posts}
    for p in posts:
        if p.get("fa") and p["fa"] not in fa_posts:
            raise SystemExit(f"content/en/blog/{p['slug']}: fa: {p['fa']} is not a Persian post")

    def option_value(slug):
        return f"{svc_by[slug]['name']} — {FA_NAMES[slug]}"

    btn = b.btn

    # ------------------------------------------------------------ shell
    def topbar():
        return f"""<div class="topbar">
  <div class="wrap topbar__in">
    <p>Skin, Hair &amp; Beauty Clinic of <strong>Dr. Tohideh Jahandideh</strong> · Tehran</p>
    <div class="topbar__social">
      <a href="{IG}" target="_blank" rel="noopener" aria-label="Instagram"><svg><use href="#i-insta"/></svg></a>
      <a href="{WA}" target="_blank" rel="noopener" aria-label="WhatsApp"><svg><use href="#i-wa"/></svg></a>
      <a href="tel:+989304990600" aria-label="Call"><svg><use href="#i-phone"/></svg></a>
    </div>
  </div>
</div>"""

    def header(active, fa_path):
        links = [("/en/", "Home"), ("/en/services/", "Treatments"), ("/en/#about", "About"),
                 ("/en/blog/", "Journal"), ("/en/#faq", "FAQ"), ("#contact", "Contact")]
        nav = "\n      ".join(f'<a href="{h}"{" class=\"is-active\"" if h == active else ""}>{t}</a>' for h, t in links)
        return f"""<header class="nav" id="nav">
  <div class="wrap nav__in">
    <a href="/en/" class="brand" aria-label="Home">
      <img src="/assets/logo-mark.png" alt="Dr. Jahandideh clinic logo" />
      <span class="brand__text"><b>Dr. Jahandideh</b><i>Skin &amp; Beauty</i></span>
    </a>
    <nav class="nav__links" id="navLinks" aria-label="Main menu">
      {nav}
    </nav>
    <a href="{fa_path}" class="nav__lang" hreflang="fa" lang="fa" title="فارسی">فا</a>
    <a href="#contact" class="btn btn--plum btn--sm nav__cta"><span>Book a consultation</span><i class="btn__dot"><svg><use href="#arrow"/></svg></i></a>
    <button class="burger" id="burger" aria-label="Menu" aria-expanded="false"><span></span><span></span></button>
  </div>
</header>"""

    def contact():
        opts = '<option value="Consultation — مشاوره">Free consultation</option>' + "".join(
            f'<option value="{esc(option_value(s["slug"]))}">{esc(s["name"])}</option>' for s in services)
        return f"""<section class="contact section" id="contact">
    <div class="wrap contact__card">
      <svg class="contact__lily" aria-hidden="true"><use href="#lily"/></svg>
      <div class="contact__info">
        <span class="eyebrow reveal"><svg><use href="#spark"/></svg> Book a visit</span>
        <h2 class="h2 reveal">Let's begin <em>with you</em></h2>
        <p class="reveal">Fill in the form and your message opens straight in the clinic's WhatsApp. You can write in English; we reply as soon as we can.</p>
        <ul class="contact__list">
          <li class="reveal"><i><svg><use href="#i-phone"/></svg></i><div><small>Phone &amp; WhatsApp</small><a href="tel:+989304990600" dir="ltr" class="tel">+98 930 499 0600</a></div></li>
          <li class="reveal"><i><svg><use href="#i-pin"/></svg></i><div><small>Address</small><span>{ADDRESS}</span><em class="contact__old">Previous address: {OLD_ADDRESS}. The clinic has moved to the address above.</em></div></li>
          <li class="reveal"><i><svg><use href="#i-clock"/></svg></i><div><small>Opening hours</small><span>Every day, 10:00–19:00 (Tehran time)</span></div></li>
          <li class="reveal"><i><svg><use href="#i-insta"/></svg></i><div><small>Instagram</small><a href="{IG}" target="_blank" rel="noopener" dir="ltr">@dr.tohideh.jahandideh</a></div></li>
        </ul>
      </div>

      <form class="form reveal" id="bookForm" novalidate>
        <div class="field">
          <input id="fName" name="name" type="text" placeholder=" " required autocomplete="name" />
          <label for="fName">Full name</label>
        </div>
        <div class="field">
          <input id="fPhone" name="phone" type="tel" placeholder=" " required autocomplete="tel" inputmode="tel" />
          <label for="fPhone">Phone (with country code)</label>
        </div>
        <div class="field field--select">
          <select id="fService" name="service">{opts}</select>
          <label for="fService" class="is-fixed">Treatment</label>
        </div>
        <div class="field">
          <textarea id="fMsg" name="message" rows="4" placeholder=" "></textarea>
          <label for="fMsg">Your message (optional)</label>
        </div>
        <button type="submit" class="btn btn--plum btn--block"><span>Send on WhatsApp</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></button>
        <p class="form__note" id="formNote" role="status"></p>
      </form>
    </div>
  </section>"""

    def footer():
        return f"""<footer class="footer">
  <svg class="footer__sprig" aria-hidden="true"><use href="#sprig"/></svg>
  <div class="wrap footer__in">
    <div class="footer__brand">
      <img src="/assets/logo-mark-light.png" alt="Clinic logo" />
      <h3>Jahandideh Beauty Clinic</h3>
      <p>Caring for the health and beauty of your skin<br/>under the direction of Dr. Tohideh Jahandideh</p>
    </div>
    <nav class="footer__nav" aria-label="Footer links">
      <a href="/en/services/">Treatments</a>
      <a href="/en/blog/">Journal</a>
      <a href="/en/#about">About</a>
      <a href="/en/#faq">FAQ</a>
      <a href="#contact">Contact</a>
      <a href="/" hreflang="fa" lang="fa">نسخهٔ فارسی</a>
    </nav>
    <div class="footer__contact">
      <p><svg><use href="#i-pin"/></svg> {ADDRESS}</p>
      <p><svg><use href="#i-clock"/></svg> Every day, 10:00–19:00</p>
      <p><svg><use href="#spark"/></svg> Medical Council of Iran (IRIMC) No. 157512</p>
      <p><svg><use href="#i-phone"/></svg> <a href="tel:+989304990600">{PHONE}</a></p>
      <div class="footer__social">
        <a href="{IG}" target="_blank" rel="noopener" aria-label="Instagram"><svg><use href="#i-insta"/></svg></a>
        <a href="{WA}" target="_blank" rel="noopener" aria-label="WhatsApp"><svg><use href="#i-wa"/></svg></a>
        <a href="tel:+989304990600" aria-label="Call"><svg><use href="#i-phone"/></svg></a>
      </div>
    </div>
  </div>
  <div class="wrap footer__bottom">
    <p>© <span id="year"></span> Dr. Tohideh Jahandideh Beauty Clinic. All rights reserved.</p>
    <p class="footer__latin">دکتر توحیده جهاندیده · پوست و زیبایی</p>
  </div>
</footer>"""

    def page(*, title, desc, path, body, fa_path=None, active="", og="/assets/og/home.jpg", og_alt="",
             preselect="", jsonld=None, trail=None, published=""):
        url = SITE + path
        graph = list(jsonld or [])
        if trail:
            graph.append({"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": label, "item": SITE + (href or path)}
                for i, (label, href) in enumerate(trail)]})
        ld = '\n  <script type="application/ld+json">' + b._json({"@context": "https://schema.org", "@graph": graph}) + "</script>" if graph else ""
        alt = f'\n  <link rel="alternate" hreflang="en" href="{url}" />'
        if fa_path:
            alt += (f'\n  <link rel="alternate" hreflang="fa" href="{SITE}{fa_path}" />'
                    f'\n  <link rel="alternate" hreflang="x-default" href="{SITE}{fa_path}" />'
                    '\n  <meta property="og:locale:alternate" content="fa_IR" />')
        article_meta = (f'\n  <meta property="article:published_time" content="{published}" />'
                        f'\n  <meta property="article:author" content="{SITE}/en/#about" />') if published else ""
        pre = f' data-preselect="{esc(preselect)}"' if preselect else ""
        return b.stamp(f"""<!doctype html>
<html lang="en" dir="ltr" class="v2">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}" />
  <meta name="theme-color" content="#a3388f" />
  <link rel="canonical" href="{url}" />{alt}
  <meta property="og:type" content="{"article" if published else "website"}" />
  <meta property="og:locale" content="en_US" />
  <meta property="og:url" content="{url}" />
  <meta property="og:site_name" content="Dr. Tohideh Jahandideh — Skin &amp; Beauty" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(desc)}" />
  <meta property="og:image" content="{SITE}{og}" />
  <meta property="og:image:width" content="{b.OG_W}" />
  <meta property="og:image:height" content="{b.OG_H}" />
  <meta property="og:image:alt" content="{esc(og_alt or title)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:image" content="{SITE}{og}" />{article_meta}
  <link rel="icon" type="image/png" href="/assets/icon-512.png" />
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" />
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{b.GA_ID}');(function(){{var done=0,ev=['scroll','pointerdown','keydown','touchstart'];function ga(){{if(done)return;done=1;ev.forEach(function(e){{removeEventListener(e,ga)}});var s=document.createElement('script');s.async=1;s.src='https://www.googletagmanager.com/gtag/js?id={b.GA_ID}';document.head.appendChild(s);}}ev.forEach(function(e){{addEventListener(e,ga,{{once:true,passive:true}})}});addEventListener('load',function(){{setTimeout(ga,4000)}});}})();</script>
  <link rel="preload" href="/assets/fonts/Vazirmatn-latin-normal-200-800.woff2" as="font" type="font/woff2" crossorigin />
  <link rel="stylesheet" href="/assets/fonts/fonts.css" />
  <link rel="stylesheet" href="/styles.css" />
  <link rel="stylesheet" href="/assets/theme-v2.css" />
  <link rel="stylesheet" href="/assets/en.css" />{ld}
</head>
<body class="sub"{pre}>
{b.SYMBOLS}
<div class="grain" aria-hidden="true"></div>
<div class="cursor" id="cursor" aria-hidden="true"></div>
{topbar()}
{header(active, fa_path or "/")}
<main id="top">
{body}
{contact()}
</main>
{footer()}
<a href="{WA}" target="_blank" rel="noopener" class="fab" aria-label="Chat on WhatsApp"><svg><use href="#i-wa"/></svg></a>
<script src="/main.js"></script>
</body>
</html>
""")

    def write(path, html_text):
        out = ROOT / path.lstrip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html_text, encoding="utf-8")

    # ------------------------------------------------------------ pieces
    def crumbs(items):
        parts = [f'<a href="{h}">{esc(l)}</a>' if h and i < len(items) - 1 else f'<span aria-current="page">{esc(l)}</span>'
                 for i, (l, h) in enumerate(items)]
        return '<nav class="crumbs wrap" aria-label="Breadcrumb">' + "<i>/</i>".join(parts) + "</nav>"

    def banner(title, sub, eyebrow):
        return f"""<section class="pagehero wrap">
  <div class="pagehero__card">
    <svg class="pagehero__lily pagehero__lily--a" aria-hidden="true"><use href="#lily"/></svg>
    <svg class="pagehero__lily pagehero__lily--b" aria-hidden="true"><use href="#lily"/></svg>
    <span class="eyebrow eyebrow--light"><svg><use href="#spark"/></svg> {eyebrow}</span>
    <h1>{title}</h1>
    <p>{sub}</p>
    <div class="pagehero__ctas">
      {btn('Book a consultation', '#contact', 'light')}
      <a href="{WA}" target="_blank" rel="noopener" class="btn btn--outline-light"><span>WhatsApp</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></a>
    </div>
  </div>
</section>"""

    def art(p, big=False):
        return f"""<div class="{"art art--big" if big else "art"}" style="--h:{p['hue']}" aria-hidden="true">
      <svg class="art__lily"><use href="#lily"/></svg>
      <svg class="art__sprig"><use href="#sprig"/></svg>
      <span class="art__word">{esc(p['category'])}</span>
      <img src="/assets/logo-mark.png" alt="" class="art__mark" />
    </div>"""

    def post_card(p):
        return f"""<article class="pcard reveal" data-cat="{esc(p['category'])}">
    <a href="/en/blog/{p['slug']}/" class="pcard__link">
      {art(p)}
      <div class="pcard__body">
        <div class="pcard__meta"><span class="chip-cat">{esc(p['category'])}</span><time datetime="{p['date']}">{en_date(p['date'])}</time></div>
        <h3>{esc(p['title'])}</h3>
        <p>{esc(p['excerpt'])}</p>
        <span class="pcard__more">Read more <svg><use href="#arrow"/></svg></span>
      </div>
    </a>
  </article>"""

    def svc_card(s, i):
        return f"""<article class="scard reveal" style="--d:{i % 4}">
    <a href="/en/services/{s['slug']}/">
      <div class="scard__img"><img src="/assets/services/{s['cover']}.webp" alt="{esc(s['name'])}" loading="lazy" /></div>
      <div class="scard__body">
        <span class="scard__no">{i + 1:02d}</span>
        <small>{esc(s['kicker'])}</small>
        <h3>{esc(s['name'])}</h3>
        <p>{esc(s['short'])}</p>
        <span class="scard__more">View treatment <svg><use href="#arrow"/></svg></span>
      </div>
    </a>
  </article>"""

    def cta_band():
        return f"""<section class="ctaband wrap reveal">
  <svg class="ctaband__lily ctaband__lily--a" aria-hidden="true"><use href="#lily"/></svg>
  <svg class="ctaband__lily ctaband__lily--b" aria-hidden="true"><use href="#lily"/></svg>
  <p class="ctaband__text">Up-to-date medical equipment, a professional team<br/>and original, licensed materials, for the health and beauty of your skin and hair</p>
  <div class="ctaband__actions">
    <a href="tel:+989304990600" class="ctaband__tel"><svg><use href="#i-phone"/></svg> Call us <b>{PHONE}</b></a>
    {btn('About the clinic', '/en/#about', 'ghost')}
  </div>
</section>"""

    def collection(path, name, items):
        return {"@type": "CollectionPage", "@id": SITE + path, "url": SITE + path, "name": name, "inLanguage": "en",
                "isPartOf": {"@id": SITE + "/en/#website"},
                "mainEntity": {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "name": n, "url": SITE + u} for i, (n, u) in enumerate(items)]}}

    doctor = {"@type": "Person", "@id": SITE + "/#doctor", "name": "Dr. Tohideh Jahandideh",
              "alternateName": "دکتر توحیده جهاندیده", "url": SITE + "/en/#about",
              "jobTitle": "Aesthetic medicine physician (skin, hair and beauty)", "image": SITE + "/assets/doctor.webp",
              "description": "Doctor of Medicine (general practitioner) working in aesthetic medicine; IRIMC No. 157512.",
              "hasCredential": {"@type": "EducationalOccupationalCredential", "credentialCategory": "Doctor of Medicine (MD), general practitioner",
                                "recognizedBy": {"@type": "Organization", "name": "Medical Council of the Islamic Republic of Iran (IRIMC)"}},
              "identifier": {"@type": "PropertyValue", "propertyID": "Medical Council of Iran (IRIMC) number",
                             "name": "IRIMC No.", "value": "157512"},
              "sameAs": [IG]}

    # ------------------------------------------------------------ home
    faq = [
        ("How do I book an appointment?",
         "Fill in the form at the bottom of the page, or message or call +98 930 499 0600 on WhatsApp. You can write in English. The clinic will reply to arrange a time."),
        ("Do you see patients who live outside Iran?",
         "Yes. Many visitors plan treatment around a trip to Tehran. Message us before you travel so we can suggest a schedule that leaves time for swelling to settle and for a follow-up visit before your flight."),
        ("Is there a consultation before treatment?",
         "Yes. Every treatment starts with a consultation and an assessment of your skin and facial proportions, so the plan suits you and the result looks natural."),
        ("Which products do you use?",
         "Only original, licensed products from reputable brands, including Perfectha (France) and Revofil (South Korea) hyaluronic-acid fillers. The sealed box is opened in front of you, and you can check its authenticity label before treatment."),
        ("Who performs the treatments?",
         "Treatments are performed by Dr. Tohideh Jahandideh, a Doctor of Medicine (general practitioner) working in aesthetic medicine, registered with the Medical Council of Iran (IRIMC No. 157512)."),
        ("Where is the clinic?",
         f"{ADDRESS}. The clinic was previously at {OLD_ADDRESS}, and has moved to this address. It is open every day from 10:00 to 19:00. Message us on WhatsApp for directions."),
    ]
    faq_html = "".join(f'<details class="reveal"{" open" if i == 0 else ""}><summary>{esc(q)}<i></i></summary><p>{esc(a)}</p></details>'
                       for i, (q, a) in enumerate(faq))
    home_body = f"""<section class="svchero wrap" id="home">
  <div class="svchero__card">
    <svg class="svchero__lily" aria-hidden="true"><use href="#lily"/></svg>
    <svg class="svchero__sprig" aria-hidden="true"><use href="#sprig"/></svg>
    <div class="svchero__copy">
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> Skin &amp; Beauty Clinic · Tehran</span>
      <h1 class="reveal">Natural, considered aesthetic medicine<small>with Dr. Tohideh Jahandideh</small></h1>
      <p class="svchero__lead reveal">Lip filler, facial contouring, Botox, mesotherapy, mesogel and thread lifts in Tehran, planned around your own features and performed by a registered physician with original, licensed products.</p>
      <div class="hero__ctas reveal">
        {btn('Book a consultation', '#contact', 'gold')}
        <a href="{WA}" target="_blank" rel="noopener" class="btn btn--ghost"><span>Ask on WhatsApp</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></a>
      </div>
      <ul class="facts"><li><small>Medical Council No.</small><b>157512</b></li><li><small>Open</small><b>Every day, 10:00–19:00</b></li><li><small>Location</small><b>Andarzgoo Blvd, Tehran</b></li></ul>
    </div>
    <div class="svchero__media reveal">
      <div class="svchero__arch"><img src="/assets/doctor.webp" alt="Dr. Tohideh Jahandideh, aesthetic medicine physician in Tehran" fetchpriority="high" /></div>
      <span class="svchero__tag"><svg><use href="#spark"/></svg> Dr. Tohideh Jahandideh</span>
    </div>
  </div>
</section>

<section class="about section" id="about">
  <div class="wrap about__grid">
    <div class="about__media reveal">
      <div class="about__frame"><img src="/assets/at-work.webp" alt="Dr. Jahandideh performing a treatment at the clinic" loading="lazy" /></div>
      <div class="about__inset"><img src="/assets/clinic-doctor.webp" alt="Dr. Tohideh Jahandideh at the clinic" loading="lazy" /></div>
      <div class="about__badge"><img src="/assets/logo-mark.png" alt="" /><span>Skin &amp; Beauty<br/>Clinic</span></div>
      <svg class="about__lily" aria-hidden="true"><use href="#lily"/></svg>
    </div>
    <div class="about__copy">
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> About the clinic</span>
      <h2 class="h2 reveal">A calm space, <em>medical precision</em><br/>and an artist's eye</h2>
      <p class="reveal">Dr. Tohideh Jahandideh's clinic on Andarzgoo Boulevard in north Tehran is bright and quiet, with up-to-date equipment and a professional team. Our belief is simple: the best result is one that looks <b>natural</b> and gives you back your confidence.</p>
      <p class="about__cred reveal">Dr. Tohideh Jahandideh, Doctor of Medicine (general practitioner) working in aesthetic medicine · Medical Council of Iran (IRIMC) No. <b>157512</b></p>
      <ul class="pillars">
        <li class="reveal"><span class="pillars__n">01</span><div><h3>Original materials</h3><p>Reputable, licensed brands, opened in front of you, with full hygiene standards.</p></div></li>
        <li class="reveal"><span class="pillars__n">02</span><div><h3>Designed for your face</h3><p>Every treatment is planned after a consultation and a careful look at your proportions.</p></div></li>
        <li class="reveal"><span class="pillars__n">03</span><div><h3>Care after treatment</h3><p>Follow-up and answers after your session, for a lasting result you're happy with.</p></div></li>
      </ul>
      {btn('Book a consultation', '#contact', 'plum')}
    </div>
  </div>
</section>

<section class="section svcgrid" id="services">
  <div class="wrap">
    <div class="head">
      <div>
        <span class="eyebrow reveal"><svg><use href="#spark"/></svg> {len(services)} treatments</span>
        <h2 class="h2 reveal">Every treatment, <em>designed</em> for your face</h2>
        <p class="head__p reveal">From subtle lip shaping to deep skin rejuvenation, each treatment is done with care, precision and original materials.</p>
      </div>
      {btn('All treatments', '/en/services/', 'plum')}
    </div>
    <div class="scards">
{"".join(svc_card(s, i) for i, s in enumerate(services))}
    </div>
  </div>
</section>

<section class="section more">
  <div class="wrap more__card">
    <div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> Visiting from abroad</span>
      <h2 class="h2 reveal">Planning treatment <em>around a trip</em> to Tehran</h2>
      <p class="head__p reveal">Many of our visitors live outside Iran and book their treatment for a trip home. A little planning makes it easy.</p>
      {btn('Read the travel guide', '/en/blog/visiting-tehran/', 'plum')}
    </div>
    <ul class="more__list"><li class="reveal" style="--d:0"><svg><use href="#spark"/></svg>Message us before you travel; you can write in English</li><li class="reveal" style="--d:1"><svg><use href="#spark"/></svg>Book early in your stay, not the day before your flight</li><li class="reveal" style="--d:2"><svg><use href="#spark"/></svg>Leave time for swelling to settle and for a follow-up visit</li><li class="reveal" style="--d:3"><svg><use href="#spark"/></svg>Ask to see the sealed product and its authenticity label</li></ul>
  </div>
</section>

<section class="faq section" id="faq">
  <div class="wrap faq__grid">
    <div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> FAQ</span>
      <h2 class="h2 reveal">Answers to <em>your</em> questions</h2>
      <p class="head__p reveal">Have a question that isn't here? Ask us on WhatsApp; we're happy to help.</p>
      <svg class="faq__lily" aria-hidden="true"><use href="#lily"/></svg>
    </div>
    <div class="acc">{faq_html}</div>
  </div>
</section>

<section class="section related homeblog" id="blog">
  <div class="wrap">
    <div class="head"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> The Journal</span>
      <h2 class="h2 reveal">Latest <em>articles</em></h2>
      <p class="head__p reveal">Guides and aftercare, written by Dr. Jahandideh's clinic.</p>
    </div>{btn('All articles', '/en/blog/', 'plum')}</div>
    <div class="pcards">{"".join(post_card(p) for p in posts[:3])}</div>
  </div>
</section>
{cta_band()}"""
    clinic = {"@type": "BeautySalon", "@id": SITE + "/#clinic", "name": "Dr. Tohideh Jahandideh Skin & Beauty Clinic",
              "alternateName": "کلینیک زیبایی دکتر توحیده جهاندیده", "url": SITE + "/en/",
              "image": SITE + "/assets/og/home.jpg", "logo": SITE + "/assets/icon-512.png", "telephone": "+989304990600",
              "address": {"@type": "PostalAddress", "streetAddress": "No. 16, Habibollah Chizari Alley, Andarzgoo Blvd",
                          "addressLocality": "Tehran", "addressCountry": "IR"},
              "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
                                             "dayOfWeek": ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                                             "opens": "10:00", "closes": "19:00"}],
              "founder": doctor, "sameAs": [IG], "areaServed": {"@type": "City", "name": "Tehran"},
              "knowsAbout": [s["name"] for s in services], "availableLanguage": ["fa", "en"]}
    website = {"@type": "WebSite", "@id": SITE + "/en/#website", "url": SITE + "/en/",
               "name": "Dr. Tohideh Jahandideh Skin & Beauty Clinic", "inLanguage": "en", "publisher": {"@id": SITE + "/#clinic"}}
    faq_ld = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    write("/en/", page(title="Dr. Tohideh Jahandideh | Lip Filler, Botox & Aesthetic Clinic in Tehran",
                       desc="Aesthetic clinic of Dr. Tohideh Jahandideh (IRIMC 157512) on Andarzgoo Blvd, Tehran: lip filler, facial contouring, Botox, mesotherapy, mesogel and thread lifts with original materials. Book on WhatsApp.",
                       path="/en/", fa_path="/", body=home_body, active="/en/",
                       og_alt="Dr. Tohideh Jahandideh, aesthetic medicine physician in Tehran",
                       jsonld=[clinic, website, faq_ld]))

    # ------------------------------------------------------------ services index
    body = f"""{crumbs([('Home', '/en/'), ('Treatments', None)])}
{banner('Our treatments', 'Caring for the health and beauty of your skin, under the direction of Dr. Tohideh Jahandideh', 'Jahandideh Beauty Clinic')}
<section class="section svcgrid">
  <div class="wrap">
    <div class="head"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> {len(services)} treatments</span>
      <h2 class="h2 reveal">Every treatment, <em>designed</em> for your face</h2>
      <p class="head__p reveal">Every treatment follows a consultation and a careful look at your skin and facial proportions, and uses original materials.</p>
    </div></div>
    <div class="scards">
{"".join(svc_card(s, i) for i, s in enumerate(services))}
    </div>
  </div>
</section>
{cta_band()}"""
    write("/en/services/", page(title="Treatments | Dr. Tohideh Jahandideh Aesthetic Clinic, Tehran",
                                desc="Lip filler, facial contouring with gel, dermal filler, Botox, mesotherapy, mesogel, smile-line correction and thread lifts at Dr. Jahandideh's clinic on Andarzgoo Blvd, Tehran.",
                                path="/en/services/", fa_path="/services/", body=body, active="/en/services/",
                                og="/assets/og/services.jpg", trail=[("Home", "/en/"), ("Treatments", None)],
                                jsonld=[collection("/en/services/", "Treatments at Dr. Tohideh Jahandideh's clinic",
                                                   [(s["title"], f"/en/services/{s['slug']}/") for s in services])]))

    # ------------------------------------------------------------ service pages
    for idx, s in enumerate(services):
        facts = ""
        if s.get("facts"):
            facts = '<ul class="facts">' + "".join(
                f'<li><small>{esc(k.strip())}</small><b>{esc(v.strip())}</b></li>'
                for k, v in (f.split("=", 1) for f in s["facts"].split("|"))) + "</ul>"
        gal = "".join(f'<figure class="gal__item reveal" style="--d:{i}"><img src="/assets/services/{g.strip()}.webp" alt="{esc(s["name"])}: example of our work" loading="lazy" /></figure>'
                      for i, g in enumerate(x for x in s.get("gallery", "").split(",") if x.strip()))
        ba = ""
        if s.get("ba"):
            k, ratio = s["ba"], s.get("ba_ratio", "2/1")
            ba = f"""<section class="section svc-ba">
  <div class="wrap">
    <div class="head head--center"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> Real result</span>
      <h2 class="h2 reveal">{esc(s['name'])}: <em>before and after</em></h2>
    </div></div>
    <div class="{"ba ba--portrait" if ratio != "2/1" else "ba"} reveal">
      <div class="ba__stage" id="baStage" style="--pos:50%;aspect-ratio:{ratio}">
        <div class="ba__img ba__img--after" id="baAfter"><img src="/assets/results/{k}-after.webp" alt="{esc(s['name'])}: after" loading="lazy" /></div>
        <div class="ba__img ba__img--before" id="baBefore"><img src="/assets/results/{k}-before.webp" alt="{esc(s['name'])}: before" loading="lazy" /></div>
        <span class="ba__tag ba__tag--b">Before</span><span class="ba__tag ba__tag--a">After</span>
        <div class="ba__handle" aria-hidden="true"><span><svg><use href="#arrow"/></svg><svg><use href="#arrow"/></svg></span></div>
        <input type="range" min="0" max="100" value="50" class="ba__range" id="baRange" aria-label="Compare before and after" />
      </div>
      <p class="ba__caption" id="baCaption">Drag the handle. Individual results vary.</p>
    </div>
  </div>
</section>"""
        others = "".join(f'<li><a href="/en/services/{o["slug"]}/"><span>{esc(o["name"])}</span><svg><use href="#arrow"/></svg></a></li>'
                         for o in services if o is not s)
        rel = [post_by[r.strip()] for r in s.get("related", "").split(",") if r.strip() in post_by]
        related = f"""<section class="section related">
  <div class="wrap">
    <div class="head"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> Learn more</span>
      <h2 class="h2 reveal">Related <em>articles</em></h2>
    </div>{btn('All articles', '/en/blog/', 'plum')}</div>
    <div class="pcards pcards--2">{"".join(post_card(p) for p in rel)}</div>
  </div>
</section>""" if rel else ""
        nxt = services[(idx + 1) % len(services)]
        body = f"""{crumbs([('Home', '/en/'), ('Treatments', '/en/services/'), (s['name'], None)])}
<section class="svchero wrap">
  <div class="svchero__card">
    <svg class="svchero__lily" aria-hidden="true"><use href="#lily"/></svg>
    <svg class="svchero__sprig" aria-hidden="true"><use href="#sprig"/></svg>
    <div class="svchero__copy">
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> {esc(s['kicker'])}</span>
      <h1 class="reveal">{esc(s['title'])}<small>at Dr. Jahandideh's clinic, Tehran</small></h1>
      <p class="svchero__lead reveal">{esc(s['lead'])}</p>
      <div class="hero__ctas reveal">
        {btn('Book this treatment', '#contact', 'gold')}
        <a href="{WA}" target="_blank" rel="noopener" class="btn btn--ghost"><span>Ask on WhatsApp</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></a>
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
      <span class="pill">{esc(s['name'])}</span>
      {s['body']}
    </article>
    <aside class="side">
      <div class="side__card side__card--plum">
        <img src="/assets/logo-mark-light.png" alt="" />
        <h3>{esc(s['name'])} consultation</h3>
        <p>Get in touch to talk through your goals and the right approach for you.</p>
        {btn('Book a visit', '#contact', 'light')}
        <a href="tel:+989304990600" class="side__tel"><svg><use href="#i-phone"/></svg> {PHONE}</a>
      </div>
      <div class="side__card">
        <h3>Other treatments</h3>
        <ul class="side__list">{others}</ul>
      </div>
    </aside>
  </div>
</section>

<section class="gal wrap">{gal}</section>
{ba}
{cta_band()}
{related}
<nav class="nextsvc wrap reveal"><a href="/en/services/{nxt['slug']}/"><small>Next treatment</small><b>{esc(nxt['name'])}</b><svg><use href="#arrow"/></svg></a></nav>"""
        og = f"/assets/og/service-{s['slug']}.jpg"
        jsonld = [{"@type": "Service", "name": s["title"], "serviceType": s["name"], "description": s["lead"],
                   "provider": {"@id": SITE + "/#clinic"}, "areaServed": {"@type": "City", "name": "Tehran"},
                   "url": f"{SITE}/en/services/{s['slug']}/", "image": SITE + og, "inLanguage": "en"}] + b.faq_ld(s)
        write(f"/en/services/{s['slug']}/",
              page(title=f"{s['seo_title'] if s.get('seo_title') else s['title'] + ' in Tehran'} | Dr. Tohideh Jahandideh",
                   desc=s.get("description", s["lead"]), path=f"/en/services/{s['slug']}/", fa_path=f"/services/{s['slug']}/",
                   body=body, active="/en/services/", og=og, og_alt=s["title"], preselect=option_value(s["slug"]),
                   jsonld=jsonld, trail=[("Home", "/en/"), ("Treatments", "/en/services/"), (s["name"], None)]))

    # ------------------------------------------------------------ blog index
    cats = list(dict.fromkeys(p["category"] for p in posts))
    chips = '<button class="is-on" data-filter="*">All</button>' + "".join(f'<button data-filter="{esc(c)}">{esc(c)}</button>' for c in cats)
    feat = posts[0]
    body = f"""{crumbs([('Home', '/en/'), ('Journal', None)])}
{banner('The Beauty Journal', 'Guides, aftercare and answers to your questions, from Dr. Tohideh Jahandideh\'s clinic', 'Journal')}
<section class="section blog">
  <div class="wrap">
    <article class="feature reveal">
      <a href="/en/blog/{feat['slug']}/">
        {art(feat, big=True)}
        <div class="feature__body">
          <div class="pcard__meta"><span class="chip-cat">{esc(feat['category'])}</span><time datetime="{feat['date']}">{en_date(feat['date'])}</time><span>{feat['read']} min read</span></div>
          <h2>{esc(feat['title'])}</h2>
          <p>{esc(feat['excerpt'])}</p>
          <span class="btn btn--plum"><span>Read the article</span>{b.ARROW}</span>
        </div>
      </a>
    </article>
    <div class="filters reveal" role="tablist" aria-label="Article categories">{chips}</div>
    <div class="pcards" id="postGrid">
{"".join(post_card(p) for p in posts[1:])}
    </div>
  </div>
</section>
{cta_band()}"""
    write("/en/blog/", page(title="The Beauty Journal | Dr. Tohideh Jahandideh, Tehran",
                            desc="Articles on lip filler, Botox, dermal fillers, aftercare, choosing a safe injector and planning treatment around a trip to Tehran, from Dr. Tohideh Jahandideh's clinic.",
                            path="/en/blog/", fa_path="/blog/", body=body, active="/en/blog/", og="/assets/og/blog.jpg",
                            trail=[("Home", "/en/"), ("Journal", None)],
                            jsonld=[collection("/en/blog/", "The Beauty Journal", [(p["title"], f"/en/blog/{p['slug']}/") for p in posts])]))

    # ------------------------------------------------------------ posts
    for idx, p in enumerate(posts):
        toc = []

        def add_id(m):
            toc.append(plain(m.group(1)))
            return f'<h2 id="s{len(toc)}">{m.group(1)}</h2>'
        body_html = re.sub(r"<h2>(.*?)</h2>", add_id, p["body"])
        toc_html = "".join(f'<li><a href="#s{i + 1}"><span>{i + 1}</span>{esc(t)}</a></li>' for i, t in enumerate(toc))
        svc = svc_by.get(p.get("service", ""))
        svc_html = f"""<a href="/en/services/{svc['slug']}/" class="side__svc">
        <img src="/assets/services/{svc['cover']}.webp" alt="" loading="lazy" />
        <div><small>Related treatment</small><b>{esc(svc['name'])}</b><span>View treatment <svg><use href="#arrow"/></svg></span></div>
      </a>""" if svc else ""
        more = sorted((q for q in posts if q is not p), key=lambda q: (q["category"] != p["category"], q["date"]))[:3]
        newer = posts[idx - 1] if idx > 0 else None
        older = posts[idx + 1] if idx + 1 < len(posts) else None
        pn = '<nav class="prevnext">'
        pn += f'<a href="/en/blog/{older["slug"]}/" class="prevnext__a"><small>Previous article</small><b>{esc(older["title"])}</b></a>' if older else "<span></span>"
        pn += f'<a href="/en/blog/{newer["slug"]}/" class="prevnext__b"><small>Next article</small><b>{esc(newer["title"])}</b></a>' if newer else "<span></span>"
        pn += "</nav>"
        url = f"{SITE}/en/blog/{p['slug']}/"
        body = f"""<div class="readprog" aria-hidden="true"><i id="readProgress"></i></div>
{crumbs([('Home', '/en/'), ('Journal', '/en/blog/'), (p['title'], None)])}
<header class="posthero wrap">
  <div class="posthero__meta reveal"><span class="chip-cat">{esc(p['category'])}</span><time datetime="{p['date']}">{en_date(p['date'])}</time><span>{p['read']} min read</span></div>
  <h1 class="reveal">{esc(p['title'])}</h1>
  <p class="posthero__lead reveal">{esc(p['excerpt'])}</p>
  <div class="posthero__author reveal"><img src="/assets/doctor.webp" alt="" /><div><b>Dr. Tohideh Jahandideh</b><small>Aesthetic medicine physician · IRIMC No. 157512</small></div></div>
  <div class="reveal">{art(p, big=True)}</div>
</header>
<section class="section postwrap">
  <div class="wrap post__grid">
    <article class="prose post__body">
      {body_html}
      <div class="post__foot">
        <p class="post__note">This article is for general information and does not replace an examination or a consultation with a doctor. Get in touch to find the right approach for you.</p>
        {f'<p class="post__src">Also available <a href="/blog/{p["fa"]}/" hreflang="fa" lang="fa">به فارسی</a></p>' if p.get("fa") else ""}
        <div class="post__share">
          <span>Share:</span>
          <a href="https://wa.me/?text={esc(p['title'])}%20{url}" target="_blank" rel="noopener" aria-label="WhatsApp"><svg><use href="#i-wa"/></svg></a>
          <a href="https://t.me/share/url?url={url}" target="_blank" rel="noopener" aria-label="Telegram"><svg><use href="#i-tg"/></svg></a>
        </div>
      </div>
      {pn}
    </article>
    <aside class="side side--sticky">
      <div class="side__card">
        <h3>In this article</h3>
        <ol class="toc">{toc_html}</ol>
      </div>
      {svc_html}
      <div class="side__card side__card--plum">
        <img src="/assets/logo-mark-light.png" alt="" />
        <h3>Have a question?</h3>
        <p>Message the clinic on WhatsApp. You can write in English.</p>
        <a href="{WA}" target="_blank" rel="noopener" class="btn btn--light"><span>Chat on WhatsApp</span><i class="btn__dot"><svg><use href="#i-wa"/></svg></i></a>
      </div>
    </aside>
  </div>
</section>
<section class="section related">
  <div class="wrap">
    <div class="head"><div>
      <span class="eyebrow reveal"><svg><use href="#spark"/></svg> Keep reading</span>
      <h2 class="h2 reveal">More <em>articles</em></h2>
    </div>{btn('All articles', '/en/blog/', 'plum')}</div>
    <div class="pcards">{"".join(post_card(q) for q in more)}</div>
  </div>
</section>"""
        og = f"/assets/og/service-{svc['slug']}.jpg" if svc else "/assets/og/blog.jpg"
        ld = {"@type": "BlogPosting", "headline": p["title"], "description": p["excerpt"], "datePublished": p["date"],
              "dateModified": p.get("updated", p["date"]), "inLanguage": "en", "author": doctor,
              "publisher": {"@id": SITE + "/#clinic"}, "isPartOf": {"@id": SITE + "/en/#website"},
              "mainEntityOfPage": url, "image": SITE + og}
        if svc:
            ld["about"] = {"@type": "Thing", "name": svc["name"], "url": f"{SITE}/en/services/{svc['slug']}/"}
        write(f"/en/blog/{p['slug']}/",
              page(title=f"{p['title']} | Dr. Tohideh Jahandideh", desc=p["excerpt"], path=f"/en/blog/{p['slug']}/",
                   fa_path=f"/blog/{p['fa']}/" if p.get("fa") else None, body=body, active="/en/blog/", og=og,
                   og_alt=p["title"], preselect=option_value(svc["slug"]) if svc else "", published=p["date"],
                   jsonld=[ld] + b.faq_ld(p), trail=[("Home", "/en/"), ("Journal", "/en/blog/"), (p["title"], None)]))

    return services, posts
