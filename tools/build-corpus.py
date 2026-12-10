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
  - Gospel of Thomas: Mark M. Mattison translation, explicitly
    committed to the public domain by the translator (gospels.net/thomas)
  - Dhammapada: F. Max Müller 1881 (Sacred Books of the East vol. 10),
    Wikisource single-page transcription with verse templates
  - Bhagavad Gita: Edwin Arnold, The Song Celestial 1885 (poetic
    translation), Project Gutenberg #2388
  - Analects: James Legge 1861 (Chinese Classics), Gutenberg #3330
  - Meditations: George Long 1862 (Thoughts of Marcus Aurelius
    Antoninus), Project Gutenberg #15877
  - (Zhuangzi, Legge 1891, deliberately absent: Wikisource has no
    transcribed/proofread text yet — "The Writings of Kwang-dze" is a
    red link and SBE vols. 39-40 are untranscluded scans only.)

Usage: python3 tools/build-corpus.py <raw-dir>
  <raw-dir> contains kjva.json, web-helloao.json,
  tao-teh-king-legge-1891.txt, lost/enoch-wikitext.json,
  lost/jasher-chapters.json, lost/jasher-wikitext.json,
  thomas-mattison.html, dhammapada-muller-wikitext.json,
  bhagavad-gita-arnold-2388.txt, analects-legge-3330.txt,
  meditations-long-15877.txt
Builders whose raw file is missing are skipped with a note, so a
partial raw dir rebuilds only what it has.
Output: corpus/<id>.json in the spirit corpus format (see AGENTS.md).
Books may carry a "section" label (Old Testament / Deuterocanon /
Apocrypha / New Testament); the reader shows it as a TOC header.
"""
import html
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


ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman(s):
    v = 0
    for i, ch in enumerate(s):
        v += (-ROMAN_VALUES[ch]
              if i + 1 < len(s) and ROMAN_VALUES[ch] < ROMAN_VALUES[s[i + 1]]
              else ROMAN_VALUES[ch])
    return v


def clean_ws(text):
    return re.sub(r"\s+", " ", text).strip()


def build_thomas():
    # Mattison's page: <p> blocks — "Prologue", its text, then
    # "Saying N: <editorial title>" headings each followed by the
    # saying's paragraph(s), then translation notes. Editorial titles
    # are dropped; saying numbers are the text's own. One chapter per
    # saying (prologue = chapter 0) so TOC/search/bookmarks land on a
    # saying, each chapter holding its single unit n = saying number.
    raw = open(os.path.join(RAW, "thomas-mattison.html"),
               encoding="utf-8").read()
    assert "committed to the public domain" in raw, \
        "Mattison public-domain dedication not found in source"
    paras = []
    for p in re.findall(r"<p[^>]*>(.*?)</p>", raw, re.S):
        p = re.sub(r"<br\s*/?>", " ", p)
        p = clean_ws(html.unescape(re.sub(r"<[^>]+>", " ", p)))
        if p:
            paras.append(p)
    start = paras.index("Prologue")
    assert re.match(r"Saying 1:", paras[start + 2]), paras[start:start + 3]
    chapters = [{"n": 0, "units": [{"n": 0, "text": paras[start + 1]}]}]
    i = start + 2
    while i < len(paras):
        m = re.match(r"Saying (\d+):", paras[i])
        if not m:
            break
        n = int(m.group(1))
        body = []
        i += 1
        while i < len(paras) and not re.match(r"Saying \d+:", paras[i]) \
                and paras[i] != "The Gospel According to Thomas":
            body.append(paras[i])
            i += 1
        assert body, f"Thomas saying {n} empty"
        chapters.append({"n": n,
                         "units": [{"n": n, "text": " ".join(body)}]})
    assert [c["n"] for c in chapters] == list(range(0, 115)), \
        [c["n"] for c in chapters]
    write({
        "id": "gospel-of-thomas-mattison",
        "title": "Gospel of Thomas",
        "tradition": "Lost Books",
        "translator": "Mark M. Mattison (2015)",
        "year": 2015,
        "license": "Public domain (dedicated by the translator)",
        "source": {
            "name": "Mark M. Mattison translation, gospels.net",
            "url": "https://gospels.net/thomas",
        },
        "description": "114 sayings of Jesus, no narrative — composed "
                       "probably in the 2nd century, preserved in Coptic "
                       "at Nag Hammadi. Mattison's translation is "
                       "dedicated to the public domain.",
        "unitLabel": "saying",
        "books": [{"name": "Gospel of Thomas", "chapters": chapters}],
    })


def build_dhammapada():
    # Wikisource single page: ==Chapter N: Title== headings and
    # {{verse|chapter=R|verse=V}} templates with global verse numbers.
    # Müller sometimes translates a verse pair as one paragraph,
    # numbered inline "58, 59." — those stay one unit (n = first of
    # the pair) covering both verses: 414 units, 423 verses. Chapter
    # assignment comes from the headings, not the templates (the last
    # chapter's templates wrongly say chapter=XXV for XXVI).
    raw = json.load(open(os.path.join(RAW, "dhammapada-muller-wikitext.json"),
                         encoding="utf-8"))
    text = raw["Dhammapada (Muller)"]
    text = text[text.index("==Chapter I:"):]
    text = text[:text.index("{{translation license")]
    heads = list(re.finditer(r"(?m)^==Chapter ([IVX]+)[ :].*==$", text))
    assert [roman(m.group(1)) for m in heads] == list(range(1, 27))
    token = re.compile(
        r"\{\{verse\|chapter=[IVX]+\|verse=(\d+)\}\}|(?<=\s)(\d+), (\d+)\.\s")
    chapters, covered = [], []
    for i, head in enumerate(heads):
        seg = text[head.end():heads[i + 1].start()
                   if i + 1 < len(heads) else len(text)]
        marks = list(token.finditer(seg))
        units = []
        for j, mark in enumerate(marks):
            end = marks[j + 1].start() if j + 1 < len(marks) else len(seg)
            body = seg[mark.end():end]
            body = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", body)
            body = re.sub(r"\{\{[^{}]*\}\}", "", body)
            body = clean_ws(body.replace("'''", "").replace("''", ""))
            first = int(mark.group(1) or mark.group(2))
            covered.append(first)
            if mark.group(3):
                covered.append(int(mark.group(3)))
            assert body, f"Dhammapada verse {first} empty"
            units.append({"n": first, "text": body})
        assert units, f"Dhammapada chapter {i + 1} empty"
        chapters.append({"n": i + 1, "units": units})
    assert covered == list(range(1, 424)), \
        f"verse coverage broken: {len(covered)} verses covered"
    write({
        "id": "dhammapada-muller",
        "title": "Dhammapada",
        "tradition": "Buddhism",
        "translator": "F. Max Müller (1881)",
        "year": 1881,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East, vol. 10, via Wikisource",
            "url": "https://en.wikisource.org/wiki/Dhammapada_(Muller)",
        },
        "description": "423 early Buddhist verses in 26 chapters, "
                       "traditionally ascribed to the Buddha himself, "
                       "in Max Müller's 1881 translation.",
        "unitLabel": "verse",
        "books": [{"name": "Dhammapada", "chapters": chapters}],
    })


def build_gita():
    # Arnold's blank-verse Song Celestial: CHAPTER <roman> headings,
    # stanzas as blank-line-separated paragraphs, each chapter closed
    # by a "HERE ENDETH CHAPTER ..." colophon. Footnote markers
    # [FN#n] and the dots-only omission line in ch. XVI are dropped;
    # preface/dedication/footnotes are not part of the poem.
    text = open(os.path.join(RAW, "bhagavad-gita-arnold-2388.txt"),
                encoding="utf-8").read()
    heads = list(re.finditer(r"(?m)^\s*CHAPTER ([IVX]+)\s*$", text))
    assert [roman(m.group(1)) for m in heads] == list(range(1, 19))
    chapters = []
    for i, head in enumerate(heads):
        seg = text[head.end():heads[i + 1].start()
                   if i + 1 < len(heads) else len(text)]
        seg = re.split(r"(?m)^\s*HERE END", seg)[0]
        seg = re.sub(r"\[FN#[^\]]*\]", "", seg)
        paras = [clean_ws(p) for p in seg.strip().split("\n\n")]
        paras = [p for p in paras if p and set(p) - {".", " "}]
        assert paras, f"Gita chapter {i + 1} empty"
        chapters.append({
            "n": i + 1,
            "units": [{"n": j + 1, "text": p} for j, p in enumerate(paras)],
        })
    write({
        "id": "bhagavad-gita-arnold",
        "title": "Bhagavad Gita",
        "tradition": "Hinduism",
        "translator": "Edwin Arnold, The Song Celestial (1885)",
        "year": 1885,
        "license": "Public domain",
        "source": {
            "name": "The Song Celestial, Project Gutenberg #2388",
            "url": "https://www.gutenberg.org/ebooks/2388",
        },
        "description": "Krishna's counsel to Arjuna on the battlefield "
                       "of Kurukshetra, composed c. 2nd century BCE–2nd "
                       "century CE, in Edwin Arnold's poetic blank-verse "
                       "translation, The Song Celestial. 18 chapters.",
        "unitLabel": "stanza",
        "books": [{"name": "Bhagavad Gita", "chapters": chapters}],
    })


def build_analects():
    # Legge: BOOK <roman>. <title> headings, CHAP. <roman>. chapters
    # (499 in all), numbered paragraphs indented 8 spaces; a chapter
    # with no numbered paragraphs is a single unit. A handful of
    # chapter headings are misprinted in the Gutenberg text (e.g.
    # book III ch. 23 headed XXXII) and one paragraph number too
    # (13.20 prints 1, 3, 3, 4), so chapters and units are numbered
    # by position, which is the text's own sequence.
    text = open(os.path.join(RAW, "analects-legge-3330.txt"),
                encoding="utf-8").read()
    text = text[text.index("BOOK I."):text.index("*** END OF")]
    book_heads = list(re.finditer(r"(?m)^BOOK ([IVX]+)\.\s+(.+?)\.?\s*$", text))
    assert [roman(m.group(1)) for m in book_heads] == list(range(1, 21))
    books = []
    for i, head in enumerate(book_heads):
        seg = text[head.end():book_heads[i + 1].start()
                   if i + 1 < len(book_heads) else len(text)]
        chap_heads = list(re.finditer(
            r"(?m)^\s*(?:CHAP\.?|CHAPTER) ([IVXL]+)\.?\s+", seg))
        assert chap_heads, f"Analects book {i + 1} has no chapters"
        chapters = []
        for j, chap in enumerate(chap_heads):
            cseg = seg[chap.end():chap_heads[j + 1].start()
                       if j + 1 < len(chap_heads) else len(seg)]
            # Line/page-broken compounds ("Tsze-\nchang", "Po-\n\nkwo");
            # the one split word, "adminis-\n\ntrative", rejoins whole.
            cseg = cseg.replace("adminis-\n\ntrative", "administrative")
            cseg = re.sub(r"(?<!-)-\n+", "-", cseg)  # not "--" dashes
            # Split on numbered-paragraph markers: "1. " opening the
            # chapter, then 8-space-indented "N. " lines.
            parts = re.split(r"(?m)^ {8}\d+\.\s+", cseg)
            parts[0] = re.sub(r"^\d+\.\s+", "", parts[0])
            units = [clean_ws(p) for p in parts]
            units = [u for u in units if u]
            assert units, f"Analects {i + 1}.{j + 1} empty"
            chapters.append({
                "n": j + 1,
                "units": [{"n": k + 1, "text": u}
                          for k, u in enumerate(units)],
            })
        title = re.sub(r"'([A-Z])", lambda m: "'" + m.group(1).lower(),
                       head.group(2).title())
        books.append({"name": f"Book {i + 1} ({title})",
                      "chapters": chapters})
    write({
        "id": "analects-legge",
        "title": "Analects",
        "tradition": "Confucianism",
        "translator": "James Legge (1861)",
        "year": 1861,
        "license": "Public domain",
        "source": {
            "name": "The Analects of Confucius, Project Gutenberg #3330",
            "url": "https://www.gutenberg.org/ebooks/3330",
        },
        "description": "Sayings of Confucius and his disciples, "
                       "compiled in the Warring States period, in James "
                       "Legge's 1861 translation. 20 books.",
        "unitLabel": "paragraph",
        "books": books,
    })


def build_meditations():
    # Long's Thoughts: books headed by a bare roman numeral, sections
    # numbered at paragraph starts (section 1 of each book unnumbered),
    # editorial footnotes as paragraphs indented exactly 4 spaces
    # (quoted verse is indented deeper and kept). Footnote markers
    # [A]-[D], corrupt-text "+" marks, and _italic_ underscores are
    # stripped; bracketed editorial insertions stay. The biographical
    # sketch, philosophy essay, and indexes are not part of the work.
    # One chapter per book, units = the book's own sections.
    text = open(os.path.join(RAW, "meditations-long-15877.txt"),
                encoding="utf-8").read()
    text = text[text.index("\nTHE THOUGHTS\n\nOF\n\nMARCUS"):
                text.index("\nINDEXES.")]
    heads = list(re.finditer(r"(?m)^([IVX]+)\.\s*$", text))
    assert [roman(m.group(1)) for m in heads] == list(range(1, 13))
    books = []
    for i, head in enumerate(heads):
        seg = text[head.end():heads[i + 1].start()
                   if i + 1 < len(heads) else len(text)]
        paras = [p for p in seg.strip().split("\n\n") if p.strip()]
        paras = [p for p in paras if not re.match(r" {4}\S", p)]
        units = []
        for p in paras:
            m = re.match(r"(\d+)\.\s+", p)
            if m:
                units.append([int(m.group(1)), p[m.end():]])
            elif units:
                units[-1][1] += "\n\n" + p
            else:
                units.append([1, p])
        assert [n for n, _ in units] == list(range(1, len(units) + 1)), \
            f"Meditations book {i + 1} section sequence broken"
        cleaned = []
        for n, body in units:
            body = re.sub(r"\[[A-D]\]", "", body)
            body = re.sub(r"\[\[?Greek: ([^\]]+)\]\]?", r"\1", body)
            body = body.replace("+", "").replace("_", "")
            cleaned.append({"n": n, "text": clean_ws(body)})
        books.append({"name": f"Book {i + 1}",
                      "chapters": [{"n": 1, "units": cleaned}]})
    write({
        "id": "meditations-long",
        "title": "Meditations",
        "tradition": "Stoicism",
        "translator": "George Long (1862)",
        "year": 1862,
        "license": "Public domain",
        "source": {
            "name": "Thoughts of Marcus Aurelius Antoninus, "
                    "Project Gutenberg #15877",
            "url": "https://www.gutenberg.org/ebooks/15877",
        },
        "description": "Marcus Aurelius' private notebook, written "
                       "AD 161–180, in George Long's 1862 translation "
                       "(published as Thoughts of Marcus Aurelius "
                       "Antoninus). 12 books.",
        "unitLabel": "section",
        "books": books,
    })


BUILDERS = [
    (build_kjv, ["kjva.json"]),
    (build_web, ["web-helloao.json"]),
    (build_tao, ["tao-teh-king-legge-1891.txt"]),
    (build_enoch, ["lost/enoch-wikitext.json"]),
    (build_jasher, ["lost/jasher-chapters.json", "lost/jasher-wikitext.json"]),
    (build_thomas, ["thomas-mattison.html"]),
    (build_dhammapada, ["dhammapada-muller-wikitext.json"]),
    (build_gita, ["bhagavad-gita-arnold-2388.txt"]),
    (build_analects, ["analects-legge-3330.txt"]),
    (build_meditations, ["meditations-long-15877.txt"]),
]

if __name__ == "__main__":
    for builder, raw_files in BUILDERS:
        missing = [f for f in raw_files
                   if not os.path.exists(os.path.join(RAW, f))]
        if missing:
            print(f"skip {builder.__name__}: missing "
                  + ", ".join(missing))
            continue
        builder()
