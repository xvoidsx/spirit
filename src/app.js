'use strict';

/* spirit renderer — library, reader, bookmarks, search.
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

function applySettings() {
  document.documentElement.style.setProperty('--read-size', settings.fontSize + 'px');
  document.documentElement.style.setProperty('--read-width', settings.wide ? '56rem' : '42rem');
  store.set('settings', settings);
}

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
    const card = document.createElement('button');
    card.className = 'card';
    card.innerHTML = `<h3></h3><div class="meta"></div><p></p>`;
    card.querySelector('h3').textContent = meta.title;
    card.querySelector('.meta').textContent = pos.ref;
    card.querySelector('p').textContent = 'Pick up where you left off.';
    card.onclick = () => openText(id, true);
    cont.append(label, card);
  }

  // Shelf grouped by tradition.
  const shelf = $('#shelf');
  shelf.innerHTML = '';
  const traditions = [...new Set(texts.map((t) => t.tradition))];
  for (const tradition of traditions) {
    const head = document.createElement('div');
    head.className = 'tradition';
    head.textContent = tradition;
    shelf.appendChild(head);
    for (const meta of texts.filter((t) => t.tradition === tradition)) {
      const card = document.createElement('button');
      card.className = 'card';
      card.innerHTML = `<h3></h3><div class="meta"></div><p></p>`;
      card.querySelector('h3').textContent = meta.title;
      card.querySelector('.meta').textContent =
        `${meta.translator} · ${meta.license}`;
      card.querySelector('p').textContent = meta.description;
      card.onclick = () => openText(meta.id, true);
      shelf.appendChild(card);
    }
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
    wrap.className = 'toc-book' + (bi === bookIdx ? ' open' : '');
    const btn = document.createElement('button');
    btn.textContent = book.name;
    btn.onclick = () => {
      const wasOpen = wrap.classList.contains('open');
      toc.querySelectorAll('.toc-book').forEach((el) => {
        el.classList.remove('open');
        el.querySelector('.toc-chapters')?.remove();
      });
      if (!wasOpen) {
        wrap.classList.add('open');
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
    if (bi === bookIdx && ci === chapterIdx) b.className = 'current';
    b.onclick = () => gotoChapter(bi, ci, 0);
    grid.appendChild(b);
  });
  return grid;
}

function refLabel(bi = bookIdx, ci = chapterIdx) {
  const book = current.books[bi];
  return current.books.length > 1
    ? `${book.name} ${book.chapters[ci].n}`
    : `Chapter ${book.chapters[ci].n}`;
}

function renderChapter(scrollTop = 0, flashUnit = null) {
  const book = current.books[bookIdx];
  const chapter = book.chapters[chapterIdx];
  $('#crumb').textContent = `${current.title} — ${refLabel()}`;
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

/* ---------------- bookmarks ---------------- */

function hidePanels() {
  $('#search-results').hidden = true;
  $('#bookmarks-panel').hidden = true;
}

function addBookmark() {
  const label = prompt('Bookmark label:', refLabel());
  if (label === null) return;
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
  showBookmarks();
}

function showBookmarks() {
  const panel = $('#bookmarks-panel');
  $('#search-results').hidden = true;
  panel.hidden = false;
  panel.innerHTML = '<div class="panel-head">bookmarks</div>';
  const bookmarks = store.get('bookmarks', []);
  if (!bookmarks.length) {
    panel.innerHTML += '<div class="empty">No bookmarks yet. ⚑ saves your spot.</div>';
    return;
  }
  for (const bm of bookmarks) {
    const row = document.createElement('div');
    row.className = 'bookmark-row';
    const jump = document.createElement('button');
    jump.className = 'label';
    jump.style.cssText = 'background:none;border:none;text-align:left;color:inherit;font:inherit;cursor:pointer;padding:0';
    jump.textContent = `${bm.label} — ${bm.textTitle}, ${bm.ref}`;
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
  const q = query.trim().toLowerCase();
  if (q.length < 2) {
    panel.innerHTML = '<div class="empty">Type at least two characters.</div>';
    return;
  }
  const results = [];
  current.books.forEach((book, bi) => {
    book.chapters.forEach((ch, ci) => {
      for (const unit of ch.units) {
        if (unit.text.toLowerCase().includes(q)) {
          results.push({ bi, ci, unit });
          if (results.length >= 200) return;
        }
      }
    });
  });
  panel.innerHTML =
    `<div class="panel-head">${results.length}${results.length >= 200 ? '+' : ''} ` +
    `matches in ${current.title}</div>`;
  if (!results.length) {
    panel.innerHTML += '<div class="empty">Nothing found.</div>';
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
$('#bookmark-btn').onclick = addBookmark;
$('#bookmarks-btn').onclick = () =>
  $('#bookmarks-panel').hidden ? showBookmarks() : hidePanels();
$('#font-up').onclick = () => { settings.fontSize = Math.min(30, settings.fontSize + 1); applySettings(); };
$('#font-down').onclick = () => { settings.fontSize = Math.max(13, settings.fontSize - 1); applySettings(); };
$('#width-btn').onclick = () => { settings.wide = !settings.wide; applySettings(); };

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
  if ($('#reader').hidden) return;
  const typing = ['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName);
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
  }
});

applySettings();
showLibrary();
