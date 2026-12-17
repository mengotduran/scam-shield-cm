// Tab rail: a ruler on the right edge and the tab names stacked beside it.
//
// The open tab's name is big at the top right; tabs before it sit small under
// the nav (the "pile"), tabs after it wait small at the bottom right (the
// "queue"). Switching forward, the new name leaves the queue, rides up the rail
// written vertically, then flips letter by letter into place. A needle on the
// ruler marks the open tab with a rolling-digit readout.
//
// The rail is for desktops (fine pointer, hover, 1024px and wider). Phones and
// other screens get a compact version of the same idea: a needle with ticks
// under the tab bar, and the new tab's name riding up the right edge of the
// screen to flip letter by letter into the big title of its section header.
// No motion at all when the visitor prefers reduced motion. Everything is
// built here, outside Gradio's own DOM, and only reads what Gradio renders.
(() => {
  const NAV = 48;            // nav height
  const RAIL = 60;           // rail width, also reserved on the right of the page
  const PILE_TOP = NAV + 28; // first small name under the nav
  const SLOT = 20;           // spacing of small names
  const GAP = 26;            // gap between the pile and the big name
  const BIG = 34;            // font size of the big name; small names are 16px
  const SMALL = 16 / BIG;
  const RIDE = 20 / BIG;     // names ride the rail at 20px
  const QUEUE_BOTTOM = 36;
  const RIGHT = RAIL + 16;   // big name's right edge, from the viewport's right edge
  const EASE = 'cubic-bezier(0.215, 0.61, 0.355, 1)';

  const wanted = () =>
    matchMedia('(pointer: fine) and (hover: hover) and (min-width: 1024px)').matches &&
    !matchMedia('(prefers-reduced-motion: reduce)').matches;

  const tabButtons = () => [...document.querySelectorAll('div[role="tablist"] button[role="tab"]')];
  const openIndex = () => tabButtons().findIndex((b) => b.getAttribute('aria-selected') === 'true');

  let root = null, layer = null, needle = null, digits = null, ticks = [];
  let words = [], names = '', current = -1, liveTimer = 0;

  // ---------------------------------------------------------------- build
  function build(labels) {
    teardown();
    document.documentElement.classList.add('ss-rail-on');
    root = document.createElement('div');
    root.id = 'ss-rail-root';
    root.setAttribute('aria-hidden', 'true');

    const rail = document.createElement('div');
    rail.className = 'ss-rail';
    let html = '<div class="ss-rail-frost"></div>';
    for (let i = 0; i <= 40; i++) {
      html += `<span class="ss-rt" style="top:${(i / 40) * 100}%;--i:${i}"></span>`;
    }
    labels.forEach((_, k) => {
      const pos = labels.length > 1 ? (k / (labels.length - 1)) * 100 : 0;
      html += `<span class="ss-rt ss-rt-major" style="top:${pos}%;--i:${k * 20}"></span>`;
      html += `<span class="ss-rt-label" data-k="${k}" style="top:${pos}%">${String(k + 1).padStart(2, '0')}</span>`;
    });
    html += '<div class="ss-needle"><span class="ss-needle-line"></span><span class="ss-readout">' +
      '<span class="ss-digits"></span><span class="ss-digits"></span></span></div>';
    rail.innerHTML = html;
    rail.addEventListener('click', (event) => {
      const box = rail.getBoundingClientRect();
      const k = Math.round(((event.clientY - box.top) / box.height) * (labels.length - 1));
      const target = tabButtons()[Math.max(0, Math.min(labels.length - 1, k))];
      if (target) target.click();
    });
    root.appendChild(rail);
    ticks = [...rail.querySelectorAll('.ss-rt:not(.ss-rt-major)')];
    needle = rail.querySelector('.ss-needle');
    digits = [...rail.querySelectorAll('.ss-digits')];
    digits.forEach((col) => {
      col.innerHTML = [...'0123456789'].map((d) => `<span>${d}</span>`).join('');
    });

    layer = document.createElement('div');
    layer.className = 'ss-rw-layer';
    words = labels.map((label, k) => {
      const word = document.createElement('button');
      word.type = 'button';
      word.tabIndex = -1;
      word.className = 'ss-rw';
      word.innerHTML = [...label.toUpperCase()]
        .map((ch) => `<span class="ss-rl">${ch === ' ' ? '&nbsp;' : ch.replace(/[<>&]/g, '')}</span>`)
        .join('');
      word.addEventListener('click', () => {
        const target = tabButtons()[k];
        if (target) target.click();
      });
      layer.appendChild(word);
      return word;
    });
    root.appendChild(layer);
    document.body.appendChild(root);

    current = Math.max(0, openIndex());
    words.forEach((_, k) => place(k, current, false));
    moveNeedle(current, false);
    quiet();
  }

  function teardown() {
    if (root) root.remove();
    root = null;
    words = [];
    document.documentElement.classList.remove('ss-rail-on');
  }

  // ---------------------------------------------------------------- layout
  // Where word k sits when tab `open` is open: [y, scale, opacity].
  function slot(k, open) {
    const n = words.length;
    if (k < open) return [PILE_TOP + k * SLOT, SMALL, 0.35];
    if (k === open) return [PILE_TOP + open * SLOT + GAP, 1, 1];
    const waiting = n - open - 1;            // names in the queue
    const q = k - open - 1;                  // this one's place in it
    const y = innerHeight - QUEUE_BOTTOM - BIG * SMALL - (waiting - 1 - q) * SLOT;
    return [y, SMALL, 0.35];
  }

  function place(k, open, animate) {
    const word = words[k];
    const [y, scale, opacity] = slot(k, open);
    word.classList.toggle('ss-move', animate);
    word.classList.toggle('ss-rw-open', k === open);
    word.style.transform = `translateY(${y}px) scale(${scale})`;
    word.style.opacity = opacity;
  }

  function moveNeedle(open, animate) {
    const pos = words.length > 1 ? (open / (words.length - 1)) * 100 : 0;
    needle.classList.toggle('ss-move', animate);
    needle.style.top = `${pos}%`;
    // The readout shows the open tab's number, so its tick label steps aside.
    root.querySelectorAll('.ss-rt-label').forEach((label) => {
      label.classList.toggle('ss-rt-label-hidden', Number(label.dataset.k) === open);
    });
    String(open + 1).padStart(2, '0').split('').forEach((d, i) => {
      digits[i].style.transform = `translateY(${-Number(d)}em)`;
    });
  }

  // Ticks between the old and new needle positions stretch, then settle.
  function stretchTicks(from, to) {
    const n = words.length - 1 || 1;
    const lo = Math.min(from, to) / n, hi = Math.max(from, to) / n;
    ticks.forEach((tick) => {
      const pos = parseFloat(tick.style.top) / 100;
      if (pos >= lo - 0.06 && pos <= hi + 0.06) {
        tick.classList.add('ss-stretch');
        setTimeout(() => tick.classList.remove('ss-stretch'), 380);
      }
    });
  }

  // ---------------------------------------------------------------- switching
  function switchTo(open) {
    const from = current;
    current = open;
    live();
    words.forEach((word) => word.getAnimations({ subtree: true }).forEach((a) => a.cancel()));
    moveNeedle(open, true);
    stretchTicks(from, open);
    words.forEach((_, k) => {
      if (k !== open || open < from) place(k, open, true);
    });
    if (open > from) flipIn(open);
  }

  // The new name rides up the rail written vertically, then flips letter by
  // letter into its place as the big name.
  function flipIn(k) {
    const word = words[k];
    place(k, current, false);
    void word.offsetWidth; // apply the final position before measuring

    const letters = [...word.querySelectorAll('.ss-rl')];
    const rects = letters.map((l) => l.getBoundingClientRect());
    const first = rects[0].left;
    const length = (rects[rects.length - 1].right - first) * RIDE;
    const column = innerWidth - RAIL - 14;                   // the vertical name's centre line
    const top = Math.max(NAV + 70, innerHeight * 0.14);      // where it stops riding
    const start = innerHeight - QUEUE_BOTTOM - length;       // where it leaves the queue

    const rideMs = 520, flipMs = 620, stagger = 45;
    const total = rideMs + flipMs + stagger * (letters.length - 1);
    letters.forEach((letter, i) => {
      const r = rects[i];
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const along = (r.left - first + r.width / 2) * RIDE;   // distance down the vertical name
      const dx = column - cx;
      const dyTop = top + along - cy;
      const dyStart = start + along - cy;
      const vertical = (dy) => `translate(${dx}px, ${dy}px) rotate(90deg) scale(${RIDE / 1})`;
      const delay = rideMs + stagger * i;
      letter.animate([
        { offset: 0, transform: vertical(dyStart), easing: EASE },
        { offset: rideMs / total, transform: vertical(dyTop) },
        { offset: delay / total, transform: vertical(dyTop), easing: 'ease-in' },
        // bow 28px in toward the page halfway through the flip
        { offset: (delay + flipMs * 0.5) / total,
          transform: `translate(${dx * 0.5 - 28}px, ${dyTop * 0.5}px) rotate(45deg) scale(${(1 + RIDE) / 2})`,
          easing: EASE },
        { offset: (delay + flipMs) / total, transform: 'none' },
        { offset: 1, transform: 'none' },
      ], { duration: total, fill: 'none' });
    });
  }

  // ---------------------------------------------------------------- calm while reading
  // Scrolled down, the names would sit on the content: fade them back, except
  // while a switch is playing.
  function quiet() {
    if (root) root.classList.toggle('ss-rail-quiet', scrollY > 140 && !root.classList.contains('ss-rail-live'));
  }

  function live() {
    root.classList.add('ss-rail-live');
    quiet();
    clearTimeout(liveTimer);
    liveTimer = setTimeout(() => {
      if (root) root.classList.remove('ss-rail-live');
      quiet();
    }, 2200);
  }

  // ---------------------------------------------------------------- phones
  const motionOK = () => !matchMedia('(prefers-reduced-motion: reduce)').matches;
  let compactOpen = -1, compactNames = '';

  function tabNeedle() {
    const wrapper = document.querySelector('.tab-wrapper');
    if (!wrapper) return null;
    if (!wrapper.querySelector('.ss-tabneedle')) {
      const ruler = document.createElement('div');
      ruler.className = 'ss-tabruler';
      const needle = document.createElement('div');
      needle.className = 'ss-tabneedle';
      wrapper.append(ruler, needle);
    }
    return wrapper.querySelector('.ss-tabneedle');
  }

  function placeTabNeedle(open) {
    const needle = tabNeedle(), button = tabButtons()[open];
    if (!needle || !button) return;
    const w = needle.parentElement.getBoundingClientRect(), b = button.getBoundingClientRect();
    needle.style.left = `${b.left - w.left}px`;
    needle.style.width = `${b.width}px`;
  }

  // The section header's big title folds away once the header sticks under the nav.
  function stuck() {
    document.querySelectorAll('.block.ss-hud-host').forEach((host) => {
      if (host.offsetParent === null) return;
      host.classList.toggle('ss-stuck', host.getBoundingClientRect().top <= NAV + 0.5);
    });
  }

  // The open tab's name rides up the right edge, written vertically, then flips
  // letter by letter into the big title of its section header.
  function flipIntoTitle() {
    const title = [...document.querySelectorAll('.ss-hud-title')].find((t) => t.offsetParent !== null);
    if (!title || !motionOK()) return;
    const box = title.getBoundingClientRect();
    if (box.height < 8 || box.bottom < NAV || box.top > innerHeight) return; // folded or off screen
    const style = getComputedStyle(title);
    const overlay = document.createElement('div');
    overlay.className = 'ss-flip';
    overlay.style.fontSize = style.fontSize;
    overlay.style.left = `${box.left + parseFloat(style.paddingLeft)}px`;
    overlay.style.top = `${box.top + parseFloat(style.paddingTop)}px`;
    overlay.innerHTML = [...title.textContent]
      .map((ch) => `<span>${ch === ' ' ? '&nbsp;' : ch.replace(/[<>&]/g, '')}</span>`).join('');
    document.body.appendChild(overlay);
    title.style.visibility = 'hidden';

    const letters = [...overlay.children];
    const rects = letters.map((l) => l.getBoundingClientRect());
    const first = rects[0].left;
    const ride = 0.6;                                         // rides at 60% size
    const length = (rects[rects.length - 1].right - first) * ride;
    const column = innerWidth - 14;
    const top = Math.max(box.top, NAV + 12);                  // where it stops riding
    const start = Math.max(top + 60, innerHeight - 24 - length);
    const rideMs = 460, flipMs = 560, stagger = 38;
    const total = rideMs + flipMs + stagger * (letters.length - 1);
    const anims = letters.map((letter, i) => {
      const r = rects[i];
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const along = (r.left - first + r.width / 2) * ride;
      const dx = column - cx, dyTop = top + along - cy, dyStart = start + along - cy;
      const vertical = (dy) => `translate(${dx}px, ${dy}px) rotate(90deg) scale(${ride})`;
      const delay = rideMs + stagger * i;
      return letter.animate([
        { offset: 0, transform: vertical(dyStart), opacity: 0, easing: EASE },
        { offset: 0.08, opacity: 1 },
        { offset: rideMs / total, transform: vertical(dyTop) },
        { offset: delay / total, transform: vertical(dyTop), easing: 'ease-in' },
        { offset: (delay + flipMs * 0.5) / total,
          transform: `translate(${dx * 0.5 - 22}px, ${dyTop * 0.5}px) rotate(45deg) scale(${(1 + ride) / 2})`,
          easing: EASE },
        { offset: (delay + flipMs) / total, transform: 'none' },
        { offset: 1, transform: 'none', opacity: 1 },
      ], { duration: total, fill: 'none' });
    });
    Promise.all(anims.map((a) => a.finished)).catch(() => {}).finally(() => {
      overlay.remove();
      title.style.visibility = '';
    });
  }

  function syncCompact() {
    const buttons = tabButtons();
    if (!buttons.length) return;
    const open = openIndex();
    const labels = buttons.map((b) => b.textContent.trim()).join('|');
    const relabelled = labels !== compactNames;
    compactNames = labels;
    if (open < 0) return;
    if (open !== compactOpen) {
      const switched = compactOpen !== -1 && !relabelled;
      compactOpen = open;
      // Let Gradio show the new tab before measuring it.
      requestAnimationFrame(() => requestAnimationFrame(() => {
        placeTabNeedle(open);
        stuck();
        if (switched) flipIntoTitle();
      }));
    } else if (relabelled || !document.querySelector('.ss-tabneedle')) {
      requestAnimationFrame(() => placeTabNeedle(open));
    }
  }

  // ---------------------------------------------------------------- wiring
  function sync() {
    if (!wanted()) {
      if (root) teardown();
      syncCompact();
      return;
    }
    const buttons = tabButtons();
    if (!buttons.length) return;
    const labels = buttons.map((b) => b.textContent.trim());
    if (!root || labels.join('|') !== names) {
      names = labels.join('|');
      build(labels);
      return;
    }
    const open = openIndex();
    if (open >= 0 && open !== current) switchTo(open);
  }

  const start = () => {
    new MutationObserver(sync).observe(document.body, {
      subtree: true, childList: true, attributes: true, attributeFilter: ['aria-selected'],
    });
    sync();
  };
  addEventListener('scroll', () => { quiet(); if (!root) stuck(); }, { passive: true });
  addEventListener('resize', () => {
    if (!wanted()) {
      sync();
      if (compactOpen >= 0) placeTabNeedle(compactOpen);
      return;
    }
    if (root) words.forEach((_, k) => place(k, current, false));
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
