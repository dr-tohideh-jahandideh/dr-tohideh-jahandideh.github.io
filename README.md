<p align="center">
  <img src="assets/icon-512.png" width="140" alt="Dr. Tohideh Jahandideh — Skin & Beauty" />
</p>

<h1 align="center">کلینیک زیبایی دکتر توحیده جهاندیده</h1>
<p align="center"><em>Dr. Tohideh Jahandideh · Skin &amp; Beauty Clinic · Tehran</em></p>

<p align="center">
  <a href="https://jahandideh.beauty/"><b>🌸 jahandideh.beauty</b></a>
  &nbsp;·&nbsp;
  <a href="https://www.instagram.com/dr.tohideh.jahandideh/">Instagram</a>
  &nbsp;·&nbsp;
  <a href="https://wa.me/989304990600">WhatsApp</a>
</p>

---

## About

The official website of **Dr. Tohideh Jahandideh's Skin & Beauty Clinic**, led by Dr. Tohideh Jahandideh, a physician (MD, general practitioner) working in aesthetic medicine, on Andarzgoo Blvd, Tehran.

The clinic offers gel injection, lip gel (natural and Russian styles), fillers, Botox, mesotherapy (skin and hair), mesogel, smile-line correction and thread lifting. It uses original materials only.

| | |
|---|---|
| 📍 Address | تهران، بلوار اندرزگو، کوچه حبیب‌الله چیذری، پلاک ۱۶، زنگ ۳ |
| 📞 Phone and WhatsApp | [0930 499 0600](tel:+989304990600) |
| 📸 Instagram | [@dr.tohideh.jahandideh](https://www.instagram.com/dr.tohideh.jahandideh/) |

## The site

A handcrafted static site, in Persian and right-to-left, with no framework: plain HTML, CSS and JS, plus a tiny dependency-free Python script that generates the services and blog pages.

- **Art direction:** plum, cream, gold and cocoa colors taken from the clinic's logo. Hand-drawn line-art lilies draw themselves as you scroll. The type pairs Vazirmatn with Cormorant Garamond.
- **Opening curtain:** a plum curtain lifts away from the logo, then the headline rises in line by line.
- **Hero:** the doctor's portrait sits in an arch, next to a rotating *Skin & Beauty* stamp.
- **Before / after:** a drag slider showing real results for lips, smile lines, Botox and under-eye filler.
- **Lip gallery:** an endlessly scrolling strip of the doctor's signature work.
- **Services:** a page for each of the 8 treatments, with real results, a before/after slider and related articles.
- **Beauty journal (blog):** articles adapted from the doctor's own Instagram posts, with Persian (Jalali) dates, a table of contents and a reading-progress bar.
- **English version (`/en/`):** a left-to-right English home page, the 8 treatments and an English journal, built by `build_en.py` from `content/en/`. Pages that exist in both languages link to each other with hreflang and a language switch in the header (EN / فا). An English post names its Persian counterpart with `fa: <slug>`.
- **Booking:** the form opens a WhatsApp chat with the visitor's details already filled in.
- **Responsive and accessible:** works from phones to wide screens and respects reduced-motion settings.

```
index.html      home page
styles.css      design system and all styling
main.js         interactions (curtain, reveals, slider, gallery, blog filter, form)
assets/         logo, portraits, results, gallery and service images
services/ blog/ generated pages (do not edit by hand — edit content/ and run build.py)
```

### Pages & content

```
content/services/*.html   one file per service  → /services/<slug>/
content/blog/*.html       one file per article  → /blog/<slug>/
build.py                  generates those pages, the home "latest articles" block and sitemap.xml
```

Each content file starts with a small header between `---` lines (title, slug, date, category, …) followed by the HTML body.
The header, footer and booking form are taken from `index.html`, so edit them there.

**Add an article:** copy any file in `content/blog/`, change the header and text, then run:

```bash
python3 build.py
```

### Run locally

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

### Deploy

Each push to `main` is published automatically by GitHub Pages.

### Add a before/after result

1. Save the two photos as a 2:1 pair, for example 1200×600: `assets/results/<name>-before.webp` and `assets/results/<name>-after.webp`.
2. In `index.html`, add a tab button inside `.ba__tabs`:

```html
<button role="tab" data-label="عنوان" data-before="assets/results/<name>-before.webp" data-after="assets/results/<name>-after.webp">عنوان</button>
```

---

<p align="center"><sub>© Dr. Tohideh Jahandideh — Skin &amp; Beauty. All photos belong to the clinic.</sub></p>
