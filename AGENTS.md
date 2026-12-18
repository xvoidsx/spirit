# spirit — AGENTS.md

Electron reader for public-domain spiritual texts. xvoidsx, nightshadeNeon.
Electron first for approachability; a TUI sibling comes later on the same
corpus, so **the corpus format is the product** — treat it as a stable API.

## Layout

- `main.js` — Electron main; IPC `corpus:list` (metadata) + `corpus:load` (full work)
- `preload.js` — contextBridge: `window.spirit.listTexts/loadText`
- `src/` — renderer (`index.html`, `styles.css`, `app.js`), no framework
- `corpus/<id>.json` — one file per work (see format below)
- `tools/build-corpus.py` — rebuilds the shelf from raw public-domain sources
- `build/icon.png` — app icon (electron-builder picks it up automatically)

State (positions, bookmarks, settings) lives in renderer `localStorage`
under `spirit:` keys. No accounts, no network, no telemetry — ever.

## Corpus format

```jsonc
{
  "id": "kjv",                    // filename stem, kebab-case
  "title": "King James Bible",
  "tradition": "Christianity",    // library grouping
  "translator": "King James Version (1769 text)",
  "year": 1611,
  "license": "Public domain (United States)",
  "source": { "name": "...", "url": "https://..." },
  "description": "One or two sentences for the library card.",
  "unitLabel": "verse",           // or "paragraph"
  "books": [
    { "name": "Genesis",
      "section": "Old Testament",  // optional TOC header label
      "chapters": [
        { "n": 1, "units": [ { "n": 1, "text": "In the beginning…" } ] }
      ] }
  ]
}
```

Single-book works (Tao Te Ching) use one entry in `books`. The optional
per-book `section` (Old Testament / Deuterocanon / Apocrypha / New
Testament) renders as a TOC header when it changes. Chapter and
unit numbers are the text's own numbering, not array indexes.

## Rules

- **Public domain only.** Every text must be PD (or CC0) in translation
  *and* source. No ESV/NIV or other copyrighted translations, no API
  dependencies. Record license + source in the corpus metadata and README.
- Spot-check any new text before shipping (first/last chapter, known
  passages, unit counts) — datasets lie.
- nightshadeNeon: bg `#000000`, pink `#ff10f0`, green `#39ff14`,
  cyan `#00ffff`, red `#ff3131`. OpenMono/Noto Sans stacks with system
  fallbacks; don't bundle fonts.
- electron-builder: never set `GH_TOKEN` on the build step (it makes
  electron-builder attempt a publish and fail); `files` entries need a
  directory `from`; commit `package-lock.json`; verify asar contents
  after a local pack.
- Workflow files (`.github/workflows/`) go through the Contents API —
  the Git Data API rejects them.
- Packaging permissions: build scripts force `umask 022` (a 0007-umask
  sandbox once shipped `/opt/spirit` as 0770 root-only), and
  `build/after-install.sh` (linux.afterInstall) heals modes on every
  install — dpkg upgrades don't reset modes on pre-existing dirs, so
  a bad install otherwise stays broken through correct upgrades. A
  custom afterInstall replaces electron-builder's default template;
  keep its symlink + chrome-sandbox logic in ours.

## Verify

```sh
node --check main.js && node --check preload.js && node --check src/app.js
python3 -c "import json,glob; [json.load(open(f)) for f in glob.glob('corpus/*.json')]"
npm install && npm start
```
