#!/usr/bin/env python3
"""Build spirit corpus JSON files from public-domain sources.

Sources (all public domain):
  - KJV: scrollmapper/bible_databases KJVA.json (King James Version with
    the 1611 Apocrypha, 1769 text)
  - WEB: HelloAO Bible API eng_web (World English Bible Classic incl.
    deuterocanon, via eBible.org)
  - Tao Te Ching: James Legge 1891 (Sacred Books of the East vol. 39),
    local plain-text copy from Wikisource
  - 1 Enoch: R. H. Charles 1917, Wikisource chapter pages (proofread)
  - Book of Jasher: 1840 English translation, Wikisource (proofread;
    ch. 1-10 from scan-page verse templates, ch. 11-91 chapter pages)

Usage: python3 tools/build-corpus.py <raw-dir>
  <raw-dir> contains kjva.json, web-helloao.json,
  tao-teh-king-legge-1891.txt, lost/enoch-wikitext.json,
  lost/jasher-chapters.json, lost/jasher-wikitext.json
Output: corpus/<id>.json in the spirit corpus format (see AGENTS.md).
Books may carry a "section" label (Old Testament / Deuterocanon /
Apocrypha / New Testament); the reader shows it as a TOC header.
"""
import json
import os
import re
import sys

RAW = sys.argv[1] if len(sys.argv) > 1 else "/tmp/spirit-raw"
OUT = os.path.join(os.path.dirname(__file__), "..", "corpus")
os.makedirs(OUT, exist_ok=True)


def write(work):
    path = os.path.join(OUT, work["id"] + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(work, f, ensure_ascii=False, separators=(",", ":"))
    n_units = sum(len(c["units"]) for b in work["books"] for c in b["chapters"])
    print(f"{work['id']}: {len(work['books'])} books, {n_units} units, "
          f"{os.path.getsize(path)} bytes -> {path}")


def build_kjv():
    # KJVA: 39 OT + 14 Apocrypha + 27 NT, in that order.
    d = json.load(open(os.path.join(RAW, "kjva.json"), encoding="utf-8"))
    assert len(d["books"]) == 80, len(d["books"])
    books = []
    for i, b in enumerate(d["books"]):
        section = ("Old Testament" if i < 39 else
                   "Apocrypha" if i < 53 else "New Testament")
        chapters = [
            {"n": c["chapter"],
             "units": [{"n": v["verse"], "text": v["text"].strip()}
                       for v in c["verses"]]}
            for c in b["chapters"]
        ]
        books.append({"name": b["name"], "section": section,
                      "chapters": chapters})
    write({
        "id": "kjv",
        "title": "King James Bible",
        "tradition": "Christianity",
        "translator": "King James Version (1769 text, with Apocrypha)",
        "year": 1611,
        "license": "Public domain (United States)",
        "source": {
            "name": "scrollmapper/bible_databases (KJVA)",
            "url": "https://github.com/scrollmapper/bible_databases",
        },
        "description": "The Authorized Version, first published 1611; "
                       "the standard 1769 text, with the Apocrypha "
                       "between the testaments as originally printed.",
        "unitLabel": "verse",
        "books": books,
    })


def web_verse_text(content):
    parts = []
    for item in content:
        if isinstance(item, str):
            parts.append(item)
        elif isinstance(item, dict) and "text" in item:
            parts.append(item["text"])
        # noteId markers and other annotations are dropped
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def build_web():
    # eng_web order: 1-39 OT, 40-66 NT, 67+ deuterocanon. Reorder to
    # OT / Deuterocanon / NT, labeling each book's section.
    d = json.load(open(os.path.join(RAW, "web-helloao.json"), encoding="utf-8"))

    def section(order):
        return ("Old Testament" if order <= 39 else
                "New Testament" if order <= 66 else "Deuterocanon")

    rank = {"Old Testament": 0, "Deuterocanon": 1, "New Testament": 2}
    raw = sorted(d["books"],
                 key=lambda b: (rank[section(b["order"])], b["order"]))
    books = []
    for b in raw:
        chapters = []
        for ch in b["chapters"]:
            units = [
                {"n": item["number"], "text": web_verse_text(item["content"])}
                for item in ch["chapter"]["content"]
                if item.get("type") == "verse"
            ]
            chapters.append({"n": ch["chapter"]["number"], "units": units})
        books.append({"name": b["name"], "section": section(b["order"]),
                      "chapters": chapters})
    write({
        "id": "web",
        "title": "World English Bible",
        "tradition": "Christianity",
        "translator": "World English Bible Classic (eBible.org)",
        "year": 2000,
        "license": "Public domain",
        "source": {
            "name": "HelloAO Bible API (eng_web), text via eBible.org",
            "url": "https://ebible.org/Scriptures/details.php?id=eng-web",
        },
        "description": "A modern-English revision of the American Standard "
                       "Version, dedicated to the public domain by its "
                       "makers. Complete edition with the deuterocanon "
                       "between the testaments.",
        "unitLabel": "verse",
        "books": books,
    })


def build_tao():
    text = open(os.path.join(RAW, "tao-teh-king-legge-1891.txt"),
                encoding="utf-8").read()
    # Strip the provenance header: everything before "Chapter 1"
    text = text[text.index("\nChapter 1\n") + 1:]
    chapters = []
    for m in re.finditer(r"Chapter (\d+)\n(.*?)(?=\nChapter \d+\n|\Z)",
                         text, re.S):
        n = int(m.group(1))
        paras = [re.sub(r"\s+", " ", p).strip()
                 for p in m.group(2).strip().split("\n\n")]
        paras = [p for p in paras if p]
        chapters.append({
            "n": n,
            "units": [{"n": i + 1, "text": p} for i, p in enumerate(paras)],
        })
    assert len(chapters) == 81, f"expected 81 chapters, got {len(chapters)}"
    write({
        "id": "tao-te-ching-legge",
        "title": "Tao Te Ching",
        "tradition": "Taoism",
        "translator": "James Legge (1891)",
        "year": 1891,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East, vol. 39, via Wikisource",
            "url": "https://en.wikisource.org/wiki/Tao_Teh_King",
        },
        "description": "Laozi's classic of the Way, in James Legge's 1891 "
                       "translation. 81 chapters.",
        "unitLabel": "paragraph",
        "books": [{"name": "Tao Te Ching", "chapters": chapters}],
    })


def clean_wikitext(text):
    text = re.sub(r"\{\{header.*?\n\}\}", "", text, flags=re.S | re.I)
    text = re.sub(r"^=+.*?=+\s*$", "", text, flags=re.M)      # headings
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)  # links
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)                # templates
    text = text.replace("⌈", "").replace("⌉", "")            # Charles brackets
    text = text.replace("'''", "").replace("''", "")
    return text


def split_numbered_verses(text):
    """Split '1. ... 2. ...' verse text, expecting sequential numbers."""
    text = re.sub(r"\s+", " ", text).strip()
    units, expect, pos = [], 1, 0
    # First verse may be unnumbered (chapter opens mid-flow in Charles).
    m = re.search(r"(?:^|\s)1\.\s", text)
    if not m or m.start() > 0:
        head = text[:m.start()].strip() if m else text
        if head:
            units.append({"n": 1, "text": head})
            expect = 2
            pos = m.end() if m else len(text)
    while pos < len(text):
        m = re.search(rf"(?:^|\s){expect}\.\s", text[pos:])
        if not m:
            break
        start = pos + m.end()
        nxt = re.search(rf"\s{expect + 1}\.\s", text[start:])
        end = start + nxt.start() if nxt else len(text)
        units.append({"n": expect, "text": text[start:end].strip()})
        if not nxt:
            break
        pos = start + nxt.start() + 1
        expect += 1
    return [u for u in units if u["text"]]


def build_enoch():
    raw = json.load(open(os.path.join(RAW, "lost/enoch-wikitext.json"),
                         encoding="utf-8"))
    chapters = []
    for n in range(1, 109):
        text = raw[f"The Book of Enoch (Charles)/Chapter {n:02d}"]
        text = clean_wikitext(text)
        text = re.sub(r"^\s*CHAPTER\s+[IVXLC]+\.?\s*", "", text)
        units = split_numbered_verses(text)
        assert units, f"Enoch chapter {n} produced no verses"
        chapters.append({"n": n, "units": units})
    write({
        "id": "1-enoch-charles",
        "title": "1 Enoch",
        "tradition": "Lost Books",
        "translator": "R. H. Charles (1917)",
        "year": 1917,
        "license": "Public domain",
        "source": {
            "name": "The Book of Enoch, trans. R. H. Charles, via Wikisource",
            "url": "https://en.wikisource.org/wiki/The_Book_of_Enoch_(Charles)",
        },
        "description": "The Book of Enoch entire — the Watchers, the "
                       "Parables, the journeys, the luminaries — quoted "
                       "in Jude, kept in the Ethiopian canon, lost to "
                       "the West until the 18th century. 108 chapters.",
        "unitLabel": "verse",
        "books": [{"name": "1 Enoch", "chapters": chapters}],
    })


VERSE_RE = re.compile(
    r"\{\{verse\|(?:chapter=(\d+)\|)?verse=(\d+)\}\}|\{\{verse\|\|(\d+)\}\}")


def jasher_verses(text):
    """Yield (chapter_or_None, verse, text) from {{verse}} templates."""
    matches = list(VERSE_RE.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.end():end]
        body = re.sub(r"<section[^>]*/>", "", body)
        body = re.sub(r"\{\{[^{}]*\}\}", "", body)
        body = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", body)
        body = body.replace("'''", "").replace("''", "")
        body = re.sub(r"\s+", " ", body).strip()
        body = re.sub(r"\s*THE END\s*$", "", body)
        ch = int(m.group(1)) if m.group(1) else None
        verse = int(m.group(2) or m.group(3))
        if body:
            yield ch, verse, body


def build_jasher():
    chapters = {}
    # Ch. 1-10: scan pages carry {{verse|chapter=C|verse=V}} templates.
    pages = json.load(open(os.path.join(RAW, "lost/jasher-wikitext.json"),
                           encoding="utf-8"))
    for title in sorted(pages, key=lambda t: int(t.rsplit("/", 1)[1])):
        for ch, verse, body in jasher_verses(pages[title]):
            if ch is not None and ch <= 10:
                chapters.setdefault(ch, {})[verse] = body
    # Ch. 11-91: chapter pages carry {{verse||V}} templates.
    raw = json.load(open(os.path.join(RAW, "lost/jasher-chapters.json"),
                         encoding="utf-8"))
    for n in range(11, 92):
        text = raw[f"Sefer Ha-yashar, or, the Book of Jasher (1840)/Chapter {n}"]
        chapters[n] = {v: body for _, v, body in jasher_verses(text)}
    assert sorted(chapters) == list(range(1, 92)), sorted(chapters)
    out = []
    for n in range(1, 92):
        units = [{"n": v, "text": chapters[n][v]}
                 for v in sorted(chapters[n])]
        assert units, f"Jasher chapter {n} empty"
        out.append({"n": n, "units": units})
    write({
        "id": "book-of-jasher-1840",
        "title": "Book of Jasher",
        "tradition": "Lost Books",
        "translator": "1840 English translation (Sefer ha-Yashar)",
        "year": 1840,
        "license": "Public domain",
        "source": {
            "name": "Sefer Ha-yashar, or, the Book of Jasher (1840), "
                    "via Wikisource",
            "url": "https://en.wikisource.org/wiki/Sefer_Ha-yashar,_or,_the_Book_of_Jasher_(1840)",
        },
        "description": "The Book of Jasher referred to in Joshua and "
                       "2 Samuel — a retelling of Genesis to Judges, "
                       "in the 1840 English translation. 91 chapters.",
        "unitLabel": "verse",
        "books": [{"name": "Book of Jasher", "chapters": out}],
    })


if __name__ == "__main__":
    build_kjv()
    build_web()
    build_tao()
    build_enoch()
    build_jasher()
