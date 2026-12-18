'use strict';

/* spirit renderer — library, reader, bookmarks, search.
   Material 3 chrome (hand-rolled), nightshadeNeon skin.
   State lives in localStorage; texts come from corpus/ via IPC. */

const $ = (sel) => document.querySelector(sel);
const store = {
  get(key, fallback) {
    try { return JSON.parse(localStorage.getItem('spirit:' + key)) ?? fallback; }
    catch { return fallback; }
  },
  set(key, value) { localStorage.setItem('spirit:' + key, JSON.stringify(value)); },
};

let texts = [];        // library metadata
let current = null;    // loaded work
let bookIdx = 0;
let chapterIdx = 0;
let settings = store.get('settings', { fontSize: 19, wide: false });

/* Library filter state (client-side; not persisted). */
let libQuery = '';
let libTradition = 'All';

function applySettings() {
  document.documentElement.style.setProperty('--read-size', settings.fontSize + 'px');
  document.documentElement.style.setProperty('--read-width', settings.wide ? '56rem' : '42rem');
  $('#width-btn').setAttribute('aria-pressed', String(!!settings.wide));
  store.set('settings', settings);
}

/* ---------------- ripple (M3, vanilla) ---------------- */

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
document.addEventListener('pointerdown', (e) => {
  if (reducedMotion.matches) return;
  const host = e.target.closest(
    'button, .card, .chip, .continue-card, .result, .toc-book > button, .picker-book');
  if (!host || host.disabled) return;
  const rect = host.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  const ink = document.createElement('span');
  ink.className = 'ripple-ink';
  ink.style.width = ink.style.height = size + 'px';
  ink.style.left = (e.clientX - rect.left - size / 2) + 'px';
  ink.style.top = (e.clientY - rect.top - size / 2) + 'px';
  host.appendChild(ink);
  ink.addEventListener('animationend', () => ink.remove());
  setTimeout(() => ink.remove(), 600);
});

/* ---------------- library ---------------- */

async function showLibrary() {
  $('#reader').hidden = true;
  $('#library').hidden = false;
  current = null;
  if (!texts.length) texts = await window.spirit.listTexts();

  // Continue reading: most recently opened text with a saved position.
  const positions = store.get('positions', {});
  const recent = Object.entries(positions)
    .filter(([id]) => texts.some((t) => t.id === id))
    .sort((a, b) => b[1].updated - a[1].updated)[0];
  const cont = $('#continue');
  cont.innerHTML = '';
  if (recent) {
    const [id, pos] = recent;
    const meta = texts.find((t) => t.id === id);
    const label = document.createElement('div');
    label.className = 'continue-label';
    label.textContent = 'continue reading';
    const card = document.createElement('div');
    card.className = 'continue-card';
    card.innerHTML =
      '<div class="continue-text"><h3></h3><div class="meta"></div><p></p></div>';
    card.querySelector('h3').textContent = meta.title;
    card.querySelector('.meta').textContent = pos.ref;
    card.querySelector('p').textContent = 'Pick up where you left off.';
    const btn = document.createElement('button');
    btn.className = 'filled-btn continue-btn';
    btn.textContent = '▶ Continue';
    btn.setAttribute('aria-label', `Continue reading ${meta.title}, ${pos.ref}`);
    btn.onclick = () => openText(id, true);
    card.appendChild(btn);
    card.onclick = (e) => { if (e.target !== btn) openText(id, true); };
    cont.append(label, card);
  }

  renderTraditionChips();
  renderShelf();
}

function renderTraditionChips() {
  const row = $('#tradition-chips');
  row.innerHTML = '';
  const traditions = ['All', ...new Set(texts.map((t) => t.tradition))];
  if (!traditions.includes(libTradition)) libTradition = 'All';
  for (const tradition of traditions) {
    const chip = document.createElement('button');
    chip.className = 'chip';
    chip.textContent = tradition;
    chip.setAttribute('aria-pressed', String(tradition === libTradition));
    chip.onclick = () => {
      libTradition = tradition;
      renderTraditionChips();
      renderShelf();
    };
    row.appendChild(chip);
  }
}

function renderShelf() {
  const shelf = $('#shelf');
  shelf.innerHTML = '';
  const q = libQuery.trim().toLowerCase();
  const matches = texts.filter((t) =>
    (libTradition === 'All' || t.tradition === libTradition) &&
    (!q || [t.title, t.translator, t.tradition]
      .some((field) => field.toLowerCase().includes(q))));

  $('#shelf-empty').hidden = matches.length > 0;

  // Shelf grouped by tradition, cards in a responsive grid.
  const traditions = [...new Set(matches.map((t) => t.tradition))];
  for (const tradition of traditions) {
    const inTradition = matches.filter((t) => t.tradition === tradition);
    const head = document.createElement('div');
    head.className = 'tradition';
    const name = document.createElement('span');
    name.textContent = tradition;
    const count = document.createElement('span');
    count.className = 'tradition-count';
    count.textContent = `${inTradition.length} ${inTradition.length === 1 ? 'text' : 'texts'}`;
    head.append(name, count);
    shelf.appendChild(head);
    const grid = document.createElement('div');
    grid.className = 'shelf-grid';
    for (const meta of matches.filter((t) => t.tradition === tradition)) {
      const card = document.createElement('button');
      card.className = 'card';
      card.innerHTML =
        '<div class="eyebrow"></div><h3></h3><div class="meta"></div><p></p>' +
        '<div class="card-count"></div>';
      card.querySelector('.eyebrow').textContent = meta.tradition;
      card.querySelector('h3').textContent = meta.title;
      card.querySelector('.meta').textContent =
        `${meta.translator} · ${meta.license}`;
      card.querySelector('.card-count').textContent =
        meta.bookCount > 1
          ? `${meta.bookCount} books · ${meta.chapterCount} chapters`
          : `${meta.chapterCount} ${meta.chapterCount === 1 ? 'chapter' : 'chapters'}`;
      card.querySelector('p').textContent = meta.description;
      card.onclick = () => openText(meta.id, true);
      grid.appendChild(card);
    }
    shelf.appendChild(grid);
  }
}

/* ---------------- reader ---------------- */

async function openText(id, restore) {
  current = await window.spirit.loadText(id);
  const pos = restore ? store.get('positions', {})[id] : null;
  bookIdx = pos?.book ?? 0;
  chapterIdx = pos?.chapter ?? 0;
  $('#library').hidden = true;
  $('#reader').hidden = false;
  $('#toc-title').textContent = current.title;
  $('#toc-meta').textContent = `${current.translator} · ${current.license}`;
  hidePanels();
  buildToc();
  renderChapter(pos?.scroll ?? 0);
  $('#page').focus();
}

function buildToc() {
  const toc = $('#toc-books');
  toc.innerHTML = '';
  let lastSection = null;
  current.books.forEach((book, bi) => {
    if (book.section && book.section !== lastSection) {
      lastSection = book.section;
      const head = document.createElement('div');
      head.className = 'toc-section';
      head.textContent = book.section;
      toc.appendChild(head);
    }
    const wrap = document.createElement('div');
    // M3 nav drawer: the book holding the current chapter gets the
    // secondary-container active-indicator pill.
    wrap.className = 'toc-book' +
      (bi === bookIdx ? ' open active' : '');
    const btn = document.createElement('button');
    const dot = document.createElement('span');
    dot.className = 'toc-dot';
    dot.setAttribute('aria-hidden', 'true');
    const label = document.createElement('span');
    label.className = 'toc-book-name';
    label.textContent = book.name;
    const count = document.createElement('span');
    count.className = 'toc-count';
    count.textContent = book.chapters.length;
    btn.append(dot, label, count);
    btn.setAttribute('aria-expanded', String(bi === bookIdx));
    if (bi === bookIdx) btn.setAttribute('aria-current', 'true');
    btn.onclick = () => {
      const wasOpen = wrap.classList.contains('open');
      toc.querySelectorAll('.toc-book').forEach((el) => {
        el.classList.remove('open');
        el.querySelector('button')?.setAttribute('aria-expanded', 'false');
        el.querySelector('.toc-chapters')?.remove();
      });
      if (!wasOpen) {
        wrap.classList.add('open');
        btn.setAttribute('aria-expanded', 'true');
        wrap.appendChild(chapterGrid(book, bi));
      }
    };
    wrap.appendChild(btn);
    if (bi === bookIdx) wrap.appendChild(chapterGrid(book, bi));
    toc.appendChild(wrap);
  });
}

function chapterGrid(book, bi) {
  const grid = document.createElement('div');
  grid.className = 'toc-chapters';
  book.chapters.forEach((ch, ci) => {
    const b = document.createElement('button');
    b.textContent = ch.n;
    b.setAttribute('aria-label', `${book.name}, chapter ${ch.n}`);
    if (bi === bookIdx && ci === chapterIdx) {
      b.className = 'current';
      b.setAttribute('aria-current', 'true');
    }
    b.onclick = () => gotoChapter(bi, ci, 0);
    grid.appendChild(b);
  });
  return grid;
}

function refLabel(bi = bookIdx, ci = chapterIdx) {
  const book = current.books[bi];
  if (current.books.length > 1) return `${book.name} ${book.chapters[ci].n}`;
  const n = book.chapters[ci].n;
  if (current.unitLabel === 'saying') return n === 0 ? 'Prologue' : `Saying ${n}`;
  return `Chapter ${n}`;
}

function renderChapter(scrollTop = 0, flashUnit = null) {
  const book = current.books[bookIdx];
  const chapter = book.chapters[chapterIdx];
  $('#crumb').textContent = `${current.title} — ${refLabel()}`;
  $('#crumb').title = `${current.title} — ${refLabel()}`;
  const page = $('#page');
  page.innerHTML = '';
  const inner = document.createElement('div');
  inner.className = 'inner';
  const title = document.createElement('h2');
  title.className = 'chapter-title';
  title.textContent = refLabel();
  inner.appendChild(title);
  for (const unit of chapter.units) {
    const p = document.createElement('p');
    p.className = 'unit';
    p.dataset.n = unit.n;
    const n = document.createElement('span');
    n.className = 'n';
    n.textContent = unit.n;
    p.append(n, document.createTextNode(unit.text));
    inner.appendChild(p);
  }
  page.appendChild(inner);
  page.scrollTop = scrollTop;
  if (flashUnit != null) {
    const el = inner.querySelector(`.unit[data-n="${flashUnit}"]`);
    if (el) {
      el.classList.add('flash');
      el.scrollIntoView({ block: 'center' });
      setTimeout(() => el.classList.remove('flash'), 2400);
    }
  }
  savePosition();
}

function gotoChapter(bi, ci, scrollTop = 0, flashUnit = null) {
  bookIdx = bi;
  chapterIdx = ci;
  buildToc();
  renderChapter(scrollTop, flashUnit);
  $('#page').focus();
}

function stepChapter(delta) {
  let bi = bookIdx;
  let ci = chapterIdx + delta;
  if (ci < 0) {
    if (bi === 0) return;
    bi -= 1;
    ci = current.books[bi].chapters.length - 1;
  } else if (ci >= current.books[bi].chapters.length) {
    if (bi === current.books.length - 1) return;
    bi += 1;
    ci = 0;
  }
  gotoChapter(bi, ci, 0);
}

let saveTimer = null;
function savePosition() {
  if (!current) return;
  const positions = store.get('positions', {});
  positions[current.id] = {
    book: bookIdx,
    chapter: chapterIdx,
    scroll: $('#page').scrollTop,
    ref: refLabel(),
    updated: Date.now(),
  };
  store.set('positions', positions);
}

/* ---------------- book picker sheet ----------------
   The calm grouped list: sections as shelves, chapter counts
   right-aligned, a dot on the book you're in, two columns when
   the window is wide. Keyboard-first: g opens, arrows move. */

let pickerReturnFocus = null;

function openPicker() {
  if (!current) return;
  pickerReturnFocus = document.activeElement;
  $('#picker-title').textContent = current.title;
  $('#picker-count').textContent =
    `${current.books.length} ${current.books.length === 1 ? 'book' : 'books'}`;
  const list = $('#picker-books');
  list.innerHTML = '';
  list.classList.toggle('two-col', current.books.length > 12);
  let lastSection = null;
  current.books.forEach((book, bi) => {
    if (book.section && book.section !== lastSection) {
      lastSection = book.section;
      const inSection = current.books.filter((b) => b.section === book.section);
      const head = document.createElement('div');
      head.className = 'picker-section';
      const name = document.createElement('span');
      name.textContent = book.section;
      const count = document.createElement('span');
      count.className = 'picker-count';
      count.textContent = `${inSection.length} books`;
      head.append(name, count);
      list.appendChild(head);
    }
    const row = document.createElement('button');
    row.className = 'picker-book' + (bi === bookIdx ? ' current' : '');
    const dot = document.createElement('span');
    dot.className = 'toc-dot';
    dot.setAttribute('aria-hidden', 'true');
    const label = document.createElement('span');
    label.className = 'toc-book-name';
    label.textContent = book.name;
    const count = document.createElement('span');
    count.className = 'toc-count';
    count.textContent = book.chapters.length;
    row.append(dot, label, count);
    row.setAttribute('aria-label',
      `${book.name}, ${book.chapters.length} chapters`);
    if (bi === bookIdx) row.setAttribute('aria-current', 'true');
    row.onclick = () => { closePicker(); gotoChapter(bi, 0, 0); };
    list.appendChild(row);
  });
  $('#picker').hidden = false;
  const currentRow = list.querySelector('.picker-book.current')
    || list.querySelector('.picker-book');
  currentRow?.focus();
  currentRow?.scrollIntoView({ block: 'center' });
}

function closePicker() {
  $('#picker').hidden = true;
  (pickerReturnFocus || $('#page')).focus?.();
  pickerReturnFocus = null;
}

function pickerMove(delta) {
  const rows = [...document.querySelectorAll('.picker-book')];
  const i = rows.indexOf(document.activeElement);
  const next = rows[Math.min(rows.length - 1, Math.max(0, (i < 0 ? 0 : i + delta)))];
  next?.focus();
  next?.scrollIntoView({ block: 'nearest' });
}

/* ---------------- panels (M3 sheets) ---------------- */

function hidePanels() {
  $('#search-results').hidden = true;
  $('#bookmarks-panel').hidden = true;
}

function panelHead(text) {
  const head = document.createElement('div');
  head.className = 'panel-head';
  const span = document.createElement('span');
  span.textContent = text;
  const close = document.createElement('button');
  close.className = 'icon-btn panel-close';
  close.textContent = '✕';
  close.title = 'Close panel';
  close.setAttribute('aria-label', 'Close panel');
  close.onclick = hidePanels;
  head.append(span, close);
  return head;
}

/* ---------------- bookmarks ---------------- */

let dialogReturnFocus = null;

function addBookmark() {
  if (!current) return;
  dialogReturnFocus = document.activeElement;
  const input = $('#bookmark-label');
  input.value = refLabel();
  $('#bookmark-dialog').hidden = false;
  input.focus();
  input.select();
}

function closeBookmarkDialog() {
  $('#bookmark-dialog').hidden = true;
  (dialogReturnFocus || $('#page')).focus?.();
  dialogReturnFocus = null;
}

function saveBookmark() {
  const label = $('#bookmark-label').value.trim();
  const bookmarks = store.get('bookmarks', []);
  bookmarks.unshift({
    id: Date.now(),
    textId: current.id,
    textTitle: current.title,
    label: label || refLabel(),
    ref: refLabel(),
    book: bookIdx,
    chapter: chapterIdx,
    scroll: $('#page').scrollTop,
  });
  store.set('bookmarks', bookmarks);
  closeBookmarkDialog();
  showBookmarks();
}

function showBookmarks() {
  const panel = $('#bookmarks-panel');
  $('#search-results').hidden = true;
  panel.hidden = false;
  panel.innerHTML = '';
  panel.appendChild(panelHead('bookmarks'));
  const bookmarks = store.get('bookmarks', []);
  if (!bookmarks.length) {
    const empty = document.createElement('div');
    empty.className = 'empty';
    empty.textContent = 'No bookmarks yet. ⚑ saves your spot.';
    panel.appendChild(empty);
    return;
  }
  for (const bm of bookmarks) {
    const row = document.createElement('div');
    row.className = 'bookmark-row';
    const jump = document.createElement('button');
    jump.className = 'label';
    jump.textContent = `${bm.label} — ${bm.textTitle}, ${bm.ref}`;
    jump.title = jump.textContent;
    jump.onclick = async () => {
      hidePanels();
      if (!current || current.id !== bm.textId) {
        current = await window.spirit.loadText(bm.textId);
        $('#toc-title').textContent = current.title;
        $('#toc-meta').textContent = `${current.translator} · ${current.license}`;
      }
      gotoChapter(bm.book, bm.chapter, bm.scroll);
    };
    const del = document.createElement('button');
    del.className = 'del';
    del.textContent = '✕';
    del.title = 'Delete bookmark';
    del.setAttribute('aria-label', `Delete bookmark ${bm.label}`);
    del.onclick = () => {
      store.set('bookmarks', store.get('bookmarks', []).filter((b) => b.id !== bm.id));
      showBookmarks();
    };
    row.append(jump, del);
    panel.appendChild(row);
  }
}

/* ---------------- search ---------------- */

function runSearch(query) {
  const panel = $('#search-results');
  $('#bookmarks-panel').hidden = true;
  panel.hidden = false;
  panel.innerHTML = '';
  const q = query.trim().toLowerCase();
  if (q.length < 2) {
    panel.appendChild(panelHead('search'));
    const empty = document.createElement('div');
    empty.className = 'empty';
    empty.textContent = 'Type at least two characters.';
    panel.appendChild(empty);
    return;
  }
  const results = [];
  outer:
  for (let bi = 0; bi < current.books.length; bi++) {
    const book = current.books[bi];
    for (let ci = 0; ci < book.chapters.length; ci++) {
      for (const unit of book.chapters[ci].units) {
        if (unit.text.toLowerCase().includes(q)) {
          results.push({ bi, ci, unit });
          if (results.length >= 200) break outer;
        }
      }
    }
  }
  panel.appendChild(panelHead(
    `${results.length}${results.length >= 200 ? '+' : ''} matches in ${current.title}`));
  if (!results.length) {
    const empty = document.createElement('div');
    empty.className = 'empty';
    empty.textContent = 'Nothing found.';
    panel.appendChild(empty);
    return;
  }
  for (const r of results) {
    const row = document.createElement('button');
    row.className = 'result';
    const ref = document.createElement('span');
    ref.className = 'ref';
    ref.textContent = `${refLabel(r.bi, r.ci)}:${r.unit.n}`;
    const snip = document.createElement('span');
    snip.className = 'snippet';
    snip.textContent = r.unit.text;
    row.append(ref, snip);
    row.onclick = () => {
      hidePanels();
      gotoChapter(r.bi, r.ci, 0, r.unit.n);
    };
    panel.appendChild(row);
  }
}

/* ---------------- wiring ---------------- */

$('#back-btn').onclick = () => { savePosition(); showLibrary(); };
$('#prev-ch').onclick = () => stepChapter(-1);
$('#next-ch').onclick = () => stepChapter(1);
$('#picker-btn').onclick = openPicker;
$('#picker').addEventListener('pointerdown', (e) => {
  if (e.target === e.currentTarget) closePicker(); // scrim click
});
$('#bookmark-btn').onclick = addBookmark;
$('#bookmarks-btn').onclick = () =>
  $('#bookmarks-panel').hidden ? showBookmarks() : hidePanels();
$('#font-up').onclick = () => { settings.fontSize = Math.min(30, settings.fontSize + 1); applySettings(); };
$('#font-down').onclick = () => { settings.fontSize = Math.max(13, settings.fontSize - 1); applySettings(); };
$('#width-btn').onclick = () => { settings.wide = !settings.wide; applySettings(); };

$('#bookmark-save').onclick = saveBookmark;
$('#bookmark-cancel').onclick = closeBookmarkDialog;
$('#bookmark-dialog').addEventListener('pointerdown', (e) => {
  if (e.target === e.currentTarget) closeBookmarkDialog(); // scrim click
});
$('#bookmark-label').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') { e.preventDefault(); saveBookmark(); }
  if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); closeBookmarkDialog(); }
});

$('#lib-search').addEventListener('input', (e) => {
  libQuery = e.target.value;
  renderShelf();
});

let searchTimer = null;
$('#search').addEventListener('input', (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => runSearch(e.target.value), 200);
});

$('#page').addEventListener('scroll', () => {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(savePosition, 300);
});

document.addEventListener('keydown', (e) => {
  // The bookmark dialog owns the keyboard while open.
  if (!$('#bookmark-dialog').hidden) {
    if (e.key === 'Escape') { e.preventDefault(); closeBookmarkDialog(); }
    return;
  }
  // Book picker sheet owns the keyboard while open.
  if (!$('#picker').hidden) {
    const twoCol = $('#picker-books').classList.contains('two-col');
    switch (e.key) {
      case 'Escape': e.preventDefault(); closePicker(); break;
      case 'ArrowDown': case 'j': e.preventDefault(); pickerMove(1); break;
      case 'ArrowUp': case 'k': e.preventDefault(); pickerMove(-1); break;
      case 'ArrowRight': case 'l':
        e.preventDefault(); pickerMove(twoCol ? Math.ceil(
          document.querySelectorAll('.picker-book').length / 2) : 1); break;
      case 'ArrowLeft': case 'h':
        e.preventDefault(); pickerMove(twoCol ? -Math.ceil(
          document.querySelectorAll('.picker-book').length / 2) : -1); break;
      case 'Enter': document.activeElement?.click(); break;
    }
    return;
  }
  const typing = ['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName);

  if ($('#reader').hidden) {
    // Library: / focuses the shelf search, Esc clears it,
    // j/k (or arrows) walk the shelf cards.
    if (['j', 'k', 'ArrowDown', 'ArrowUp'].includes(e.key) && !typing) {
      const cards = [...document.querySelectorAll('.card')];
      const i = cards.indexOf(document.activeElement);
      const delta = (e.key === 'j' || e.key === 'ArrowDown') ? 1 : -1;
      const next = cards[Math.min(cards.length - 1,
        Math.max(0, i < 0 ? 0 : i + delta))];
      next?.focus();
      next?.scrollIntoView({ block: 'nearest' });
      e.preventDefault();
    }
    else if (e.key === '/' && !typing) { $('#lib-search').focus(); e.preventDefault(); }
    else if (e.key === 'Escape' && typing) {
      const input = $('#lib-search');
      input.value = '';
      libQuery = '';
      renderShelf();
      input.blur();
    }
    return;
  }

  if (e.key === 'Escape') {
    if (typing) { document.activeElement.blur(); hidePanels(); }
    else { savePosition(); showLibrary(); }
    return;
  }
  if (typing) return;
  const page = $('#page');
  switch (e.key) {
    case 'j': case 'ArrowDown': page.scrollBy({ top: 90 }); e.preventDefault(); break;
    case 'k': case 'ArrowUp': page.scrollBy({ top: -90 }); e.preventDefault(); break;
    case ' ': case 'PageDown': page.scrollBy({ top: page.clientHeight * 0.9 }); e.preventDefault(); break;
    case 'PageUp': page.scrollBy({ top: -page.clientHeight * 0.9 }); e.preventDefault(); break;
    case '[': stepChapter(-1); break;
    case ']': stepChapter(1); break;
    case '/': $('#search').focus(); e.preventDefault(); break;
    case 'b': addBookmark(); break;
    case 'g': openPicker(); break;
  }
});

applySettings();
showLibrary();
