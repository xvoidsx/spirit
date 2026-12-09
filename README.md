# ∅ spirit

a beautiful reader for various spiritual texts.

spirit is a quiet, offline-first desktop reader for public-domain spiritual
texts across traditions. No accounts, no tracking, no ads, no network —
just the texts, in nightshadeNeon, remembering where you left off.

Built by [xvoidsx](https://xvoidsx.org) as an optional companion to
[navi](https://github.com/xvoidsx/navi), and for anyone else who reads.

## the shelf

Every text on the shelf is public domain. That is the whole licensing
strategy: if it isn't free for everyone, forever, it doesn't ship.

| Text | Tradition | Translation | License | Source |
|---|---|---|---|---|
| King James Bible | Christianity | KJV, 1769 text | Public domain (US) | [scrollmapper/bible_databases](https://github.com/scrollmapper/bible_databases) |
| World English Bible | Christianity | WEB Classic | Public domain | [eBible.org](https://ebible.org/Scriptures/details.php?id=eng-web) via HelloAO |
| Tao Te Ching | Taoism | James Legge, 1891 | Public domain | Sacred Books of the East vol. 39, via [Wikisource](https://en.wikisource.org/wiki/Tao_Teh_King) |

Modern copyrighted translations (ESV, NIV, …) are deliberately absent.
The Berean Standard Bible — dedicated to the public domain in 2023 — is
first in line to join the shelf.

## features (v0.1)

- Library grouped by tradition, with **continue reading** where you left off
- Reading position saved per text, restored on reopen
- Book / chapter navigation, verse & paragraph numbers
- Bookmarks with labels, across all texts
- Full-text search within the open text
- Font size and line-width settings
- Keyboard: `j`/`k` or arrows scroll, `[` / `]` previous/next chapter,
  `/` search, `b` bookmark, `Esc` back to the library

## run it

```sh
npm install
npm start
```

Package installers (AppImage/deb, dmg, nsis) with electron-builder:

```sh
npm run dist
```

## the corpus is the product

Each work is one JSON file in `corpus/` — metadata (title, tradition,
translator, year, license, source) plus structured content
(books → chapters → numbered units). The reader renders whatever is on
the shelf; no text is hardcoded in the app. A future TUI sibling will
read the same corpus. See `AGENTS.md` for the format spec and
`tools/build-corpus.py` for how the shelf was built.

## roadmap

- Berean Standard Bible (public domain since 2023)
- More traditions: Upanishads & Dhammapada (Müller), Bhagavad Gita,
  Meditations — all public-domain translations
- Parallel columns (KJV beside WEB beside BSB)
- Daily passage, rotating traditions
- Reading plans, notes
- TUI sibling on the same corpus
- naviApps listing as an optional navi install

## license

MIT. The texts themselves are public domain, as noted above.
