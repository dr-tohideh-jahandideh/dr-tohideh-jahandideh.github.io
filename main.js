(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const EN = document.documentElement.lang === 'en';
  const fa = n => EN ? String(n) : String(n).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Time-limited offers (e.g. Yalda) carry data-until; remove them once that moment has passed
  $$('[data-until]').forEach(el => { if (Date.now() > Date.parse(el.dataset.until)) el.remove(); });

  // Intro: curtain lifts, then the hero title rises
  const loader = $('#loader');
  if (!loader) document.body.classList.add('is-loaded');
  const lift = () => {
    loader.classList.add('is-done');
    setTimeout(() => document.body.classList.add('is-loaded'), 450);
    setTimeout(() => loader.classList.add('is-gone'), 1400);
  };
  if (loader) {
    if (reduced) { loader.classList.add('is-gone'); document.body.classList.add('is-loaded'); }
    else {
      // Lift as soon as what the curtain reveals is ready (hero photo + fonts), not when every
      // image, video poster and analytics script has loaded. Capped so it never holds the page.
      const hero = $('.arch__photo');
      const ready = Promise.all([
        document.fonts ? document.fonts.ready : null,
        hero && hero.decode ? hero.decode().catch(() => {}) : null,
      ]);
      const cap = new Promise(r => setTimeout(r, 1800));
      let lifted = false;
      const go = () => { if (!lifted) { lifted = true; setTimeout(lift, 350); } };
      Promise.race([ready, cap]).then(go);
    }
  }

  // Cursor halo
  const cur = $('#cursor');
  if (cur && !reduced && matchMedia('(pointer:fine)').matches) {
    let x = 0, y = 0, cx = 0, cy = 0;
    addEventListener('pointermove', e => { x = e.clientX; y = e.clientY; cur.classList.add('is-on'); cur.classList.toggle('is-link', !!e.target.closest('a,button,summary,.ba__stage')); }, { passive: true });
    document.addEventListener('pointerleave', () => cur.classList.remove('is-on'));
    (function loop() { cx += (x - cx) * .18; cy += (y - cy) * .18; cur.style.transform = `translate(${cx}px, ${cy}px)`; requestAnimationFrame(loop); })();
  }
  $('#year').textContent = fa(new Date().getFullYear());

  // Sticky nav shadow + floating WhatsApp
  const nav = $('#nav'), fab = $('.fab');
  const onScroll = () => {
    const y = scrollY;
    nav.classList.toggle('is-scrolled', y > 10);
    fab.classList.toggle('is-on', y > 600);
  };
  addEventListener('scroll', onScroll, { passive: true }); requestAnimationFrame(onScroll); // rAF: don't force a layout during startup

  // Mobile menu
  const burger = $('#burger'), links = $('#navLinks');
  burger.addEventListener('click', () => {
    const open = burger.getAttribute('aria-expanded') !== 'true';
    burger.setAttribute('aria-expanded', open);
    links.classList.toggle('is-open', open);
  });
  $$('a', links).forEach(a => a.addEventListener('click', () => {
    burger.setAttribute('aria-expanded', 'false'); links.classList.remove('is-open');
  }));

  // Active link on scroll
  const hashLinks = $$('a[href^="#"]', links);
  const sections = hashLinks.map(a => $(a.getAttribute('href'))).filter(Boolean);
  const spy = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    hashLinks.forEach(a => a.classList.toggle('is-active', $(a.getAttribute('href')) === e.target));
  }), { rootMargin: '-45% 0px -50% 0px' });
  sections.forEach(s => spy.observe(s));

  // Reveal on scroll + line-art drawing
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.add(e.target.matches('svg') ? 'is-drawn' : 'is-in');
    io.unobserve(e.target);
  }), { threshold: .15, rootMargin: '0px 0px -40px 0px' });
  $$('.reveal').forEach(el => io.observe(el));
  $$('svg').filter(s => s.querySelector('use[href="#lily"], use[href="#sprig"]')).forEach(s => io.observe(s));
  $$('.about__media').forEach(el => io.observe(el));

  // Testimonial strips: the HTML lists each quote once (clean for search engines and AI);
  // clone the set here so the loop scrolls seamlessly. Clones are hidden from screen readers.
  $$('.testi__track').forEach(track => {
    [...track.children].forEach(fig => {
      const c = fig.cloneNode(true);
      c.setAttribute('aria-hidden', 'true');
      track.appendChild(c);
    });
  });

  // Pause looping animations (marquees, spinning rings, floating chips) while off-screen,
  // so phones aren't repainting things nobody can see.
  const offscreen = new IntersectionObserver(es => es.forEach(e => e.target.classList.toggle('is-off', !e.isIntersecting)), { rootMargin: '100px' });
  $$('main > section, main > div.marquee, .fab').forEach(el => offscreen.observe(el));

  // Count-up stats
  const counter = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    const el = e.target, to = +el.dataset.count, t0 = performance.now(), dur = reduced ? 0 : 1600;
    const tick = t => {
      const p = dur ? Math.min(1, (t - t0) / dur) : 1;
      el.textContent = fa(Math.round(to * (1 - Math.pow(1 - p, 3))));
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    counter.unobserve(el);
  }), { threshold: .6 });
  $$('[data-count]').forEach(el => counter.observe(el));

  // Hero parallax (pointer)
  const art = $('#heroArt'), card = $('.hero__card');
  if (art && !reduced && matchMedia('(pointer:fine)').matches) {
    card.addEventListener('pointermove', e => {
      const r = card.getBoundingClientRect();
      art.style.setProperty('--mx', ((e.clientX - r.left) / r.width - .5).toFixed(3));
      art.style.setProperty('--my', ((e.clientY - r.top) / r.height - .5).toFixed(3));
    });
    card.addEventListener('pointerleave', () => { art.style.setProperty('--mx', 0); art.style.setProperty('--my', 0); });
  }

  // Banner parallax (scroll)
  const bannerBg = $('.banner__bg');
  if (bannerBg && !reduced) {
    const para = () => {
      const r = bannerBg.parentElement.getBoundingClientRect();
      if (r.bottom < 0 || r.top > innerHeight) return;
      bannerBg.style.setProperty('--py', `${(r.top + r.height / 2 - innerHeight / 2) * -0.12}px`);
    };
    addEventListener('scroll', () => requestAnimationFrame(para), { passive: true }); para();
  }

  // Gallery filmstrip: duplicate items for a seamless loop
  const film = $('.film__track');
  if (film) [...film.children].forEach(n => { const c = n.cloneNode(true); c.setAttribute('aria-hidden', 'true'); c.tabIndex = -1; film.appendChild(c); });

  // Before / After slider
  const stage = $('#baStage'), range = $('#baRange');
  if (stage) {
  range.addEventListener('input', () => stage.style.setProperty('--pos', range.value + '%'));
  const captions = { 'ژل لب': 'فرم‌دهی طبیعی', 'رفع خط خنده': 'چهره‌ای جوان‌تر', 'بوتاکس': 'پیشانی صاف و آرام', 'فیلر زیر چشم': 'نگاهی شاداب' };
  const setLayer = (el, src, label) => {
    el.innerHTML = src
      ? `<img src="${src}" alt="${label}" loading="lazy">`
      : el.dataset.ph || (el.dataset.ph = el.innerHTML);
  };
  $('#baBefore').dataset.ph = $('#baBefore').innerHTML;
  $('#baAfter').dataset.ph = $('#baAfter').innerHTML;
  $$('.ba__tabs button').forEach(b => b.addEventListener('click', () => {
    $$('.ba__tabs button').forEach(x => x.classList.toggle('is-on', x === b));
    const l = b.dataset.label;
    setLayer($('#baBefore'), b.dataset.before, `${l} — قبل`);
    setLayer($('#baAfter'), b.dataset.after, `${l} — بعد`);
    $('#baCaption').textContent = `${l} — ${captions[l] || ''}`;
    // little sweep to show it's interactive
    let v = 20; range.value = v; stage.style.setProperty('--pos', '20%');
    if (!reduced) {
      const t0 = performance.now();
      const sweep = t => { const p = Math.min(1, (t - t0) / 900); v = 20 + 30 * (1 - Math.pow(1 - p, 3)); range.value = v; stage.style.setProperty('--pos', v + '%'); if (p < 1) requestAnimationFrame(sweep); };
      requestAnimationFrame(sweep);
    } else { range.value = 50; stage.style.setProperty('--pos', '50%'); }
  }));
  // Load first tab's photos if provided
  $('.ba__tabs button.is-on')?.dataset.before && $('.ba__tabs button.is-on').click();
  }

  // Service "book" links preselect the service in the form
  $$('[data-service]').forEach(a => a.addEventListener('click', () => { const s = $('#fService'); if (s) s.value = a.dataset.service; }));
  // Preselect from page (service pages set data-preselect on <body>)
  if (document.body.dataset.preselect && $('#fService')) $('#fService').value = document.body.dataset.preselect;

  // Article reading progress
  const prog = $('#readProgress'), article = $('.post__body');
  if (prog && article) addEventListener('scroll', () => {
    const r = article.getBoundingClientRect();
    prog.style.transform = `scaleX(${Math.min(1, Math.max(0, -r.top / (r.height - innerHeight)))})`;
  }, { passive: true });

  // Reels: tap to play with sound; only one plays at a time
  const reels = $$('.reel');
  reels.forEach(r => {
    const v = $('video', r), b = $('.reel__play', r);
    const play = () => {
      reels.forEach(o => { if (o !== r) { $('video', o).pause(); } });
      v.controls = true; r.classList.add('is-playing');
      v.play().catch(() => { v.muted = true; v.play().catch(() => { r.classList.remove('is-playing'); v.controls = false; }); });
      typeof gtag === 'function' && gtag('event', 'video_play', { video: v.getAttribute('src') });
    };
    b.addEventListener('click', play);
    v.addEventListener('pause', () => { if (!v.seeking) r.classList.remove('is-playing'); });
    v.addEventListener('play', () => r.classList.add('is-playing'));
    v.addEventListener('ended', () => { r.classList.remove('is-playing'); v.controls = false; });
  });

  // Blog category filter
  const fbtns = $$('.filters button');
  fbtns.forEach(b => b.addEventListener('click', () => {
    fbtns.forEach(x => x.classList.toggle('is-on', x === b));
    const f = b.dataset.filter;
    $$('#postGrid .pcard').forEach(c => c.classList.toggle('is-hidden', f !== '*' && c.dataset.cat !== f));
  }));

  // Analytics: count contact intents (WhatsApp, phone, Instagram)
  const track = (name, params) => typeof gtag === 'function' && gtag('event', name, params);
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href]'); if (!a) return;
    const h = a.getAttribute('href');
    if (h.includes('wa.me')) track('contact_whatsapp', { link_url: h });
    else if (h.startsWith('tel:')) track('contact_phone', { link_url: h });
    else if (h.includes('instagram.com')) track('visit_instagram', { link_url: h });
  });

  // Booking form → WhatsApp
  const form = $('#bookForm'), note = $('#formNote');
  if (form) form.addEventListener('submit', e => {
    e.preventDefault();
    const name = form.name.value.trim(), phone = form.phone.value.trim();
    $$('.field', form).forEach(f => f.classList.remove('is-error'));
    if (!name) form.name.parentElement.classList.add('is-error');
    if (!/^[0-9۰-۹+\s-]{8,}$/.test(phone)) form.phone.parentElement.classList.add('is-error');
    if ($('.is-error', form)) { note.textContent = EN ? 'Please enter your name and a valid phone number.' : 'لطفاً نام و شمارهٔ تماس معتبر وارد کنید.'; return; }
    const text = (EN ? [
      'Hello 🌸 (sent from the English website)',
      `Name: ${name}`,
      `Phone: ${phone}`,
      `Service: ${form.service.value}`,
      form.message.value.trim() && `Message: ${form.message.value.trim()}`
    ] : [
      'سلام، وقت بخیر 🌸',
      `نام: ${name}`,
      `شماره تماس: ${phone}`,
      `خدمت مورد نظر: ${form.service.value}`,
      form.message.value.trim() && `پیام: ${form.message.value.trim()}`
    ]).filter(Boolean).join('\n');
    track('generate_lead', { service: form.service.value });
    window.open(`https://wa.me/989304990600?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
    note.textContent = EN ? 'Opening WhatsApp… thank you for your trust 💜' : 'در حال انتقال به واتساپ… ممنون از اعتماد شما 💜';
    form.reset();
  });
})();
