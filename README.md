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
| King James Bible | Christianity | KJV, 1769 text, with Apocrypha | Public domain (US) | [scrollmapper/bible_databases](https://github.com/scrollmapper/bible_databases) |
| World English Bible | Christianity | WEB Classic, with deuterocanon | Public domain | [eBible.org](https://ebible.org/Scriptures/details.php?id=eng-web) via HelloAO |
| 1 Enoch | Lost Books | R. H. Charles, 1917 | Public domain | [Wikisource](https://en.wikisource.org/wiki/The_Book_of_Enoch_(Charles)) |
| Book of Jasher | Lost Books | 1840 English translation | Public domain | [Wikisource](https://en.wikisource.org/wiki/Sefer_Ha-yashar,_or,_the_Book_of_Jasher_(1840)) |
| Gospel of Thomas | Lost Books | Mark M. Mattison, 2015 | Public domain (dedicated by the translator) | [gospels.net](https://gospels.net/thomas) |
| Tao Te Ching | Taoism | James Legge, 1891 | Public domain | Sacred Books of the East vol. 39, via [Wikisource](https://en.wikisource.org/wiki/Tao_Teh_King) |
| Dhammapada | Buddhism | F. Max Müller, 1881 | Public domain | Sacred Books of the East vol. 10, via [Wikisource](https://en.wikisource.org/wiki/Dhammapada_(Muller)) |
| Bhagavad Gita | Hinduism | Edwin Arnold, *The Song Celestial*, 1885 (poetic translation) | Public domain | [Project Gutenberg #2388](https://www.gutenberg.org/ebooks/2388) |
| Analects | Confucianism | James Legge, 1861 | Public domain | [Project Gutenberg #3330](https://www.gutenberg.org/ebooks/3330) |
| Meditations | Stoicism | George Long, 1862 | Public domain | [Project Gutenberg #15877](https://www.gutenberg.org/ebooks/15877) |

Modern copyrighted translations (ESV, NIV, …) are deliberately absent.
The Berean Standard Bible — dedicated to the public domain in 2023 — is
first in line to join the shelf.

## features (v0.3)

- Library grouped by tradition, with **continue reading** where you left off
- Reading position saved per text, restored on reopen
- Book / chapter navigation, verse & paragraph numbers
- Deuterocanon / Apocrypha between the testaments, labeled in the table of contents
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

Linux packages (deb + AppImage) are on the
[releases page](https://github.com/xvoidsx/spirit/releases). Install the deb:

```sh
sudo apt install ./spirit_0.3.0_amd64.deb
```

Or build packages yourself with electron-builder:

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

Ideas noted 2026-12-09, roughly in build order:

- Berean Standard Bible (public domain since 2023)
- **Parallel columns** — KJV beside WEB beside BSB, same chapter,
  synced scroll. The study view.
- **Daily passage**, rotating traditions (a psalm, a Tao chapter, a
  Dhammapada verse) — plus a navi waybar/conky module showing today's
  passage on the desktop, click to open spirit at that spot
- **Highlights & margin notes** — select a verse, highlight it, attach
  a thought; stored locally in a plain file you own, exportable
- **Listen mode** — Piper TTS reading aloud, chapter by chapter
- **Verse cards** — select a verse, export a nightshadeNeon image card
  for sharing (neighborli/Harbor), no engagement bait
- Book of Jubilees (Charles) — waiting on a clean proofread source
- More texts (list via Luna's handoff), all public-domain translations:
  Zhuangzi (Legge, 1891 — waiting on a clean proofread source;
  Wikisource has the SBE vols. 39–40 scans but no transcribed text yet),
  Sutta Nipāta (Fausbøll, 1881, Sacred Books of the East vol. 10),
  Jātaka Tales (Cowell, ed.), Principal Upanishads (Müller — track the
  individual Upanishads), Avesta (Sacred Books of the East — identify
  translator/work carefully), Qur'an (Rodwell, 1861 — public domain in
  the US; Rodwell arranges suras chronologically, so preserve the
  standard sura numbers/order and label the arrangement)
- Reading plans
- Search across the whole shelf, not just the open text
- TUI sibling on the same corpus
- naviApps listing as an optional navi install

## license

MIT. The texts themselves are public domain, as noted above.
