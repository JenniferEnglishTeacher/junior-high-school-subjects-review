// 取自 GSATlevel456vocabulary/gsat-exam/vocab-hover.js（字卡連回該站），另加 ☆ 標記單字、沒有字卡的單字不顯示連結。
// vocab-hover.js — underline every Level 3–6 word in the quiz text (question, options, wrong-answer list)
// and show a hover/tap card: word · pos · level · 中譯 · 🔊 · 🗂 flashcard link. Data comes from lexicon.js
// (window.GSAT_LEX = { w: base -> [zone, unit, pos, zh, en, level, isHead], f: inflected -> base }).
(function () {
  const LEX = window.GSAT_LEX; if (!LEX) return;
  const ROOT = 'https://jenniferenglishteacher.github.io/GSATlevel456vocabulary/'; // site root
  const TOKEN = /[A-Za-z][A-Za-z'’-]*[A-Za-z]|[A-Za-z]/g;
  const SKIP = new Set(['SCRIPT', 'STYLE', 'INPUT', 'TEXTAREA', 'A']);

  function baseOf(tok) {
    const t = tok.toLowerCase();
    if (LEX.w[t]) return t;
    const b = LEX.f[t];
    return b && LEX.w[b] ? b : null;
  }

  function wrap(node) {
    const text = node.nodeValue;
    if (!text || !/[A-Za-z]{3}/.test(text)) return;
    let last = 0, m, frag = null;
    TOKEN.lastIndex = 0;
    while ((m = TOKEN.exec(text))) {
      const tok = m[0];
      if (tok.length < 3) continue;
      const base = baseOf(tok);
      if (!base) continue;
      if (!frag) frag = document.createDocumentFragment();
      if (m.index > last) frag.append(text.slice(last, m.index));
      const span = document.createElement('span');
      span.className = 'gw gw-l' + LEX.w[base][5];
      span.dataset.base = base;
      span.textContent = tok;
      frag.append(span);
      last = m.index + tok.length;
    }
    if (!frag) return;
    if (last < text.length) frag.append(text.slice(last));
    node.parentNode.replaceChild(frag, node);
  }

  function mark(root) {
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: n => {
        for (let p = n.parentNode; p && p !== root; p = p.parentNode) {
          if (SKIP.has(p.nodeName) || p.classList.contains('gw') || (p.nodeName === 'BUTTON' && !(p.classList.contains('opt') && p.getAttribute('aria-disabled') === 'true')) || p.classList.contains('zh') || p.classList.contains('notes') || p.classList.contains('section-head') || p.classList.contains('ref')) return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(wrap);
  }

  // ---------- card ----------
  const card = document.createElement('div');
  card.className = 'gw-card';
  card.hidden = true;
  card.innerHTML = '<div class="gw-head"><b class="gw-word"></b><span class="gw-pos"></span><span class="gw-lv"></span><button type="button" class="gw-speak" title="發音">🔊</button><button type="button" class="gw-star" title="標記不熟的單字">☆</button></div><p class="gw-zh"></p><p class="gw-en"></p><div class="gw-foot"><a class="gw-link" href="#">🗂 字卡＋例句 →</a><a class="gw-newtab" target="_blank" rel="noopener" title="在新分頁開啟字卡">↗</a><span class="gw-form"></span></div>';
  document.body.append(card);
  let current = null, hideTimer = null, speakTimer = null;

  function paintStar() { const b = card.querySelector('.gw-star'); if (!window.GW_STAR) { b.hidden = true; return; } if (current) b.textContent = GW_STAR.has(current.dataset.base) ? '★' : '☆'; }
  function speak(word) {
    if (!window.speechSynthesis) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(word);
    u.lang = 'en-US'; u.rate = 0.9;
    speechSynthesis.speak(u);
  }

  function pageFor(zone, unit) {
    // l4-unit12.html / t5-unit4.html — same naming for every zone on this site
    return ROOT + zone + '-unit' + unit + '.html';
  }

  function show(span) {
    const base = span.dataset.base, e = LEX.w[base];
    if (!e) return;
    clearTimeout(hideTimer);
    current = span;
    card.querySelector('.gw-word').textContent = base;
    card.querySelector('.gw-pos').textContent = e[2];
    const lv = card.querySelector('.gw-lv');
    const LV = { j: '國中基礎2000字', h: '國中進階800字', x: '補充' };
    lv.textContent = (LV[e[5]] || 'Level ' + e[5]) + (e[6] ? '' : '（詞族）');
    lv.className = 'gw-lv gw-lv' + e[5];
    card.querySelector('.gw-zh').textContent = e[3];
    card.querySelector('.gw-en').textContent = e[4] || '';
    const url = pageFor(e[0], e[1]) + '#w=' + encodeURIComponent(base);
    card.querySelector('.gw-link').dataset.url = url;
    card.querySelector('.gw-newtab').href = url;
    card.querySelector('.gw-link').hidden = card.querySelector('.gw-newtab').hidden = !e[0];
    paintStar();
    const form = span.textContent.toLowerCase();
    card.querySelector('.gw-form').textContent = form !== base ? '文中：' + span.textContent : '';
    card.hidden = false;
    document.querySelectorAll('.gw.gw-active').forEach(el => el.classList.remove('gw-active'));
    span.classList.add('gw-active');
    // position: below the word, kept inside the viewport
    const r = span.getBoundingClientRect(), cw = card.offsetWidth, ch = card.offsetHeight;
    let left = Math.min(Math.max(8, r.left), window.innerWidth - cw - 8);
    let top = r.bottom + 8;
    if (top + ch > window.innerHeight - 8) top = Math.max(8, r.top - ch - 8);
    card.style.left = left + 'px'; card.style.top = top + 'px';
  }

  function hide() {
    card.hidden = true; current = null; clearTimeout(speakTimer);
    document.querySelectorAll('.gw.gw-active').forEach(el => el.classList.remove('gw-active'));
  }
  function hideSoon() { clearTimeout(hideTimer); hideTimer = setTimeout(hide, 220); }

  document.addEventListener('pointerover', ev => {
    const span = ev.target.closest && ev.target.closest('.gw');
    if (!span || ev.pointerType !== 'mouse') return;
    show(span);
    clearTimeout(speakTimer);
    speakTimer = setTimeout(() => (window.GW_SPEAK || speak)(span.dataset.base), 250);
  });
  document.addEventListener('pointerout', ev => {
    const span = ev.target.closest && ev.target.closest('.gw');
    if (!span || ev.pointerType !== 'mouse') return;
    clearTimeout(speakTimer);
    hideSoon();
  });
  card.addEventListener('pointerenter', () => clearTimeout(hideTimer));
  card.addEventListener('pointerleave', hideSoon);
  // touch / pen / keyboard: tap a word to open its card, tap again (or elsewhere) to close
  document.addEventListener('click', ev => {
    const span = ev.target.closest && ev.target.closest('.gw');
    if (span) {
      if (current === span && !card.hidden) { hide(); return; }
      show(span);
      return;
    }
    if (!card.contains(ev.target)) hide();
  });
  // inside window.GW_TAP_ONLY (e.g. clickable subtitle lines), a touch/pen tap on a word opens only its card
  if (window.GW_TAP_ONLY) {
    let lastPtr = 'mouse';
    document.addEventListener('pointerdown', ev => { lastPtr = ev.pointerType; }, true);
    document.addEventListener('click', ev => {
      const span = ev.target.closest && ev.target.closest('.gw');
      if (!span || lastPtr === 'mouse' || !span.closest(window.GW_TAP_ONLY)) return;
      ev.stopPropagation();
      if (current === span && !card.hidden) hide(); else show(span);
    }, true);
  }
  // ---------- flashcard viewer: the unit page opens in a panel over the quiz, so the quiz (and its answers) stays put ----------
  const viewer = document.createElement('div');
  viewer.className = 'gw-viewer';
  viewer.hidden = true;
  viewer.innerHTML = '<div class="gw-viewer-bar"><button type="button" class="gw-back">← 回到測驗</button><span class="gw-viewer-title"></span><a class="gw-viewer-newtab" target="_blank" rel="noopener">在新分頁開啟 ↗</a></div><iframe class="gw-frame" title="單字字卡" loading="eager"></iframe>';
  document.body.append(viewer);
  const frame = viewer.querySelector('.gw-frame');
  function openViewer(url, word) {
    hide();
    viewer.querySelector('.gw-viewer-title').textContent = word;
    viewer.querySelector('.gw-viewer-newtab').href = url;
    frame.src = url;
    viewer.hidden = false;
    document.body.classList.add('gw-viewer-open');
    history.pushState({ gwViewer: true }, '');
  }
  function closeViewer(fromPop) {
    if (viewer.hidden) return;
    viewer.hidden = true;
    frame.src = 'about:blank';
    document.body.classList.remove('gw-viewer-open');
    if (!fromPop && history.state && history.state.gwViewer) history.back();
  }
  viewer.querySelector('.gw-back').addEventListener('click', () => closeViewer(false));
  window.addEventListener('popstate', () => closeViewer(true)); // the browser/iPad back gesture also returns to the quiz
  card.querySelector('.gw-link').addEventListener('click', ev => {
    ev.preventDefault(); ev.stopPropagation();
    openViewer(ev.currentTarget.dataset.url, card.querySelector('.gw-word').textContent);
  });
  card.querySelector('.gw-star').addEventListener('click', ev => { ev.stopPropagation(); if (current && window.GW_STAR) { GW_STAR.toggle(current.dataset.base, LEX.w[current.dataset.base][3]); paintStar(); } });
  card.querySelector('.gw-speak').addEventListener('click', ev => { ev.stopPropagation(); if (current) speak(current.dataset.base); });
  window.addEventListener('scroll', hide, { passive: true });
  window.addEventListener('keydown', ev => { if (ev.key === 'Escape') { hide(); closeViewer(false); } });

  // ---------- watch the quiz areas ----------
  // pages can name their own areas (window.GW_TARGETS), e.g. the 學測英聽 pages mark the whole #app
  const targets = (window.GW_TARGETS || ['#question', '#answerArea', '#wrongList']).map(s => document.querySelector(s)).filter(Boolean);
  const obs = new MutationObserver(muts => {
    const roots = new Set();
    muts.forEach(m => { const t = targets.find(r => r.contains(m.target)); if (t) roots.add(t); });
    roots.forEach(r => { obs.disconnect(); mark(r); observeAll(); });
  });
  function observeAll() { targets.forEach(t => obs.observe(t, { childList: true, characterData: true, subtree: true })); }
  window.GWMark = el => { obs.disconnect(); mark(el); observeAll(); };
  targets.forEach(mark);
  observeAll();
})();
