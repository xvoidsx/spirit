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
  - 0.4 shelf (builders appended below, each section documents its
    sources): Gnostic tractates in Mattison / Zinner-ed.-Mattison
    translations dedicated to the public domain (luminescence-llc.net,
    othergospels.com), Book of Jubilees (Charles 1913), principal
    Upanishads (Müller, SBE 1+15), Gita Govinda (Arnold), Harivamsha
    and Vishnu Purana (Dutt), Sutta Nipata (Fausböll), Diamond/Heart
    Sutras (Müller), Lotus Sutra (Kern), Jataka Book I (Chalmers/Cowell),
    Milinda Panha (Rhys Davids), Enchiridion (Long), Corpus Hermeticum
    (Mead), Poetic Edda (Bellows), Japji Sahib (Macauliffe),
    Uttaradhyayana (Jacobi), the Gathas (Mills). Raw layout for these:
    <raw>/gnostic/, <raw>/hindu/, <raw>/buddhist/, <raw>/other/.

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
        "tradition": "Gnostic",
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



# ================= 0.4 shelf: gnostic =================
#!/usr/bin/env python3
"""Builders for spirit's Gnostic shelf (10 texts) + Book of Jubilees.

Raw sources live in <RAW>/gnostic/ (see spirit-raw04/raw/gnostic/):
  - mary/truth/philip/judas-mattison.html, hypostasis/origin-world/
    thunder/dialogue-savior/egyptians-zinner.html:
    luminescence-llc.net pages. Each page carries the dedication
    "The following translation has been committed to the public
    domain..." (asserted in _luminescence_paras). Mattison translated
    Mary/Truth/Philip/Judas; Samuel Zinner translated the rest,
    edited by Mattison, supported by Other Gospels.
  - apocryphon-john-zinner.json: othergospels.com/john/zinner.json,
    Zinner ed. Mattison. Only the first (Codex II) body of each
    chapter is used; the Berlin/Codex III/IV columns and the
    all-rights-reserved Davies harmony on that site are not touched.
    The dedication lives on the host pages, saved alongside as
    apocryphon-john-othergospels.html + othergospels-about.html
    (asserted in build_apocryphon_of_john).
  - jubilees-charles1913-ericlevy.html: R. H. Charles, The Apocrypha
    and Pseudepigrapha of the Old Testament vol. 2 (Oxford, 1913),
    Joshua Williams's transcription (the pseudepigrapha.com text),
    windows-1252. Charles's text is public domain; no CC-BY
    formatting source (Sybil/jaedenschafer) was used.

Editorial choices (uniform, following build_thomas in spirit's
tools/build-corpus.py): the corpus format has no chapter-name field,
so the translators' section headings become chapter breaks and the
heading text itself is dropped, exactly as Thomas's editorial saying
titles are dropped. Units are paragraphs numbered sequentially within
each chapter (the pages give no saying/section numbers for Philip or
the prose tractates; Apocryphon of John keeps its printed chapter/
verse numbers, Jubilees its chapter/verse numbers, Thunder its
printed lines). Codex page numbers (<strong>N</strong> on Mattison
pages, "[ N ]" on Zinner pages, "«N»" in the Apocryphon JSON) and
footnote markers (#_ftn links / bare "[n]") are stripped; lacuna
brackets [] and editorial ( ) / < > insertions are kept. Translator
notes sections and Charles's italic chapter summaries are dropped;
Mary's "Pages N through M are missing" notices are kept as units,
they are part of the text's honesty about its gaps.

Each build_<name>(RAW, write): RAW is the raw-dir path string,
write(work_dict) writes one corpus JSON. The __main__ harness runs
all builders against spirit-raw04/raw/, writing compact JSON to
spirit-raw04/corpus-out/.
"""


def _clean_ws(s):
    return re.sub(r"\s+", " ", s).strip()


def _clean_para(p_html, split_lines=False):
    """One <p> block -> cleaned text (or list of lines for Thunder)."""
    p = re.sub(r'<a[^>]*href="#_ftn[^"]*"[^>]*>.*?</a>', " ", p_html,
               flags=re.S)                       # footnote markers
    p = re.sub(r"<strong>\s*\d+\s*</strong>", " ", p)  # codex page no.
    parts = re.split(r"<br\s*/?>", p) if split_lines else [p]
    out = []
    for part in parts:
        t = _clean_ws(html.unescape(re.sub(r"<[^>]+>", " ", part)))
        t = re.sub(r"\[\s*\d+\s*\]", " ", t)     # "[ 86 ]" page / "[2]" fn
        t = re.sub(r"\[\s*\]", " ", t)           # empty brackets left over
        t = re.sub(r"(?<=[A-Za-z])\s+([,.;:!?])", r"\1", t)
        t = _clean_ws(t)
        if split_lines:  # stray "18 1" page/line ref in Thunder
            t = re.sub(r"^\d+ \d+ (?=[A-Z])", "", t)
        if t:
            out.append(t)
    return out if split_lines else " ".join(out)


def _luminescence_paras(RAW, fname, split_lines=False):
    """Paragraphs of a luminescence-llc.net translation page, from
    after the Symbols legend to before the Notes section, as
    (text, is_heading) pairs. Headings are <strong>-only paragraphs.
    With split_lines, each <br> line is its own unit (Thunder)."""
    raw = open(os.path.join(RAW, "gnostic", fname),
               encoding="utf-8").read()
    assert "committed to the public domain" in raw, \
        f"public-domain dedication not found in {fname}"
    paras = []
    for p in re.findall(r"<p[^>]*>(.*?)</p>", raw, re.S):
        strongs = re.findall(r"<strong[^>]*>(.*?)</strong>", p, re.S)
        text = _clean_para(p, split_lines=split_lines)
        if split_lines:
            text = "\n".join(text)
        if not text:
            continue
        is_heading = (len(strongs) == 1 and "\n" not in text
                      and _clean_para(strongs[0]) == text
                      and len(text) < 90)
        paras.append((text, is_heading))
    start = next(i for i, (t, _) in enumerate(paras)
                 if t.startswith("Symbols"))
    # Mattison: legend is inside the Symbols paragraph itself.
    # Zinner: legend is the following paragraph.
    start += 1 if "Page" in paras[start][0] else 2
    end = next(i for i in range(start, len(paras))
               if paras[i][0] in ("Notes", "Notes on Translation"))
    return paras[start:end]


def _chapters_from_paras(paras, split_lines=False):
    """Section headings -> chapter breaks (heading text dropped, the
    format has no chapter-name field); paragraphs/lines -> units
    numbered sequentially within the chapter. Material before the
    first heading (Mary's missing-pages notice) becomes chapter 0."""
    sections, units = [], []
    seen_heading = False
    pre_heading = False

    def flush():
        if units:
            sections.append(list(units))
            units.clear()

    for text, is_heading in paras:
        if is_heading:
            if units and not seen_heading:
                pre_heading = True
            flush()
            seen_heading = True
            continue
        units.extend(text.split("\n") if split_lines else [text])
    flush()
    assert sections and all(sections)
    # Pre-heading material (Mary's missing-pages notice) is chapter
    # 0; otherwise chapters number from 1 — including a headingless
    # text (Egyptians Codex IV), which is a single chapter 1.
    first = 0 if pre_heading else 1
    return [{"n": first + i,
             "units": [{"n": j + 1, "text": u}
                       for j, u in enumerate(section)]}
            for i, section in enumerate(sections)]


def _work(id_, title, translator, year, source_name, source_url,
          description, books, tradition="Gnostic",
          unit_label="paragraph",
          license_="Public domain (dedicated by the translator)"):
    return {
        "id": id_,
        "title": title,
        "tradition": tradition,
        "translator": translator,
        "year": year,
        "license": license_,
        "source": {"name": source_name, "url": source_url},
        "description": description,
        "unitLabel": unit_label,
        "books": books,
    }


def _luminescence_work(RAW, write, fname, drop_first=(), drop_last=(),
                       split_lines=False, **meta):
    paras = _luminescence_paras(RAW, fname, split_lines=split_lines)
    while paras and paras[0][0] in drop_first:
        paras.pop(0)
    while paras and paras[-1][0] in drop_last:
        paras.pop()
    chapters = _chapters_from_paras(paras, split_lines=split_lines)
    write(_work(books=[{"name": meta.pop("book_name", meta["title"]),
                        "chapters": chapters}],
                unit_label="line" if split_lines else "paragraph",
                **meta))


# --- Mattison translations (luminescence-llc.net/gospels/*) ---

def build_gospel_of_mary(RAW, write):
    # Berlin Codex; pages 1-6 and 11-14 missing (notices kept).
    _luminescence_work(
        RAW, write, "mary-mattison.html",
        drop_last=("The Gospel According to Mary",),
        id_="gospel-of-mary-mattison", title="Gospel of Mary",
        translator="Mark M. Mattison (2013)", year=2013,
        source_name="Mark M. Mattison translation, luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/gospels/mary",
        description="The risen Savior teaches the disciples, Mary "
                    "relates her vision of the soul's ascent past "
                    "the powers, and Peter disputes her authority. "
                    "Survives incomplete in the Berlin Codex; "
                    "Mattison's translation is dedicated to the "
                    "public domain.")


def build_gospel_of_truth(RAW, write):
    _luminescence_work(
        RAW, write, "truth-mattison.html",
        id_="gospel-of-truth-mattison", title="Gospel of Truth",
        translator="Mark M. Mattison (2017)", year=2017,
        source_name="Mark M. Mattison translation, luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/gospels/truth",
        description="A Valentinian meditation on Error, "
                    "forgetfulness, and knowledge of the Father, "
                    "from Nag Hammadi Codex I. Mattison's "
                    "translation is dedicated to the public domain.")


def build_gospel_of_philip(RAW, write):
    # The page numbers no sayings; Mattison's thematic section
    # headings become the chapter breaks.
    _luminescence_work(
        RAW, write, "philip-mattison.html",
        drop_last=("The Gospel According to Philip",),
        id_="gospel-of-philip-mattison", title="Gospel of Philip",
        translator="Mark M. Mattison (2017)", year=2017,
        source_name="Mark M. Mattison translation, luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/gospels/philip",
        description="Sayings and reflections on baptism, chrism, "
                    "eucharist, and the bridal chamber, from Nag "
                    "Hammadi Codex II. Mattison's translation is "
                    "dedicated to the public domain.")


def build_gospel_of_judas(RAW, write):
    _luminescence_work(
        RAW, write, "judas-mattison.html",
        drop_last=("The Gospel of Judas",),
        id_="gospel-of-judas-mattison", title="Gospel of Judas",
        translator="Mark M. Mattison (2014)", year=2014,
        source_name="Mark M. Mattison translation, luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/gospels/judas",
        description="Jesus speaks privately with Judas Iscariot "
                    "about the generation beyond this world, from "
                    "the Tchacos Codex. Mattison's translation is "
                    "dedicated to the public domain.")


# --- Zinner translations, ed. Mattison (luminescence-llc.net) ---
# Released with the complete Nag Hammadi set in 2025.

_ZINNER = "Samuel Zinner, ed. Mark M. Mattison (2025)"


def build_hypostasis_of_the_archons(RAW, write):
    _luminescence_work(
        RAW, write, "hypostasis-zinner.html",
        drop_last=("The Substance of the Archons",),
        id_="hypostasis-of-the-archons-zinner",
        title="Hypostasis of the Archons",
        translator=_ZINNER, year=2025,
        source_name="Samuel Zinner translation, ed. Mark M. Mattison, "
                    "luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/"
                   "the-substance-of-the-archons",
        description="The Substance of the Archons (Nag Hammadi "
                    "Codex II): the blind archons create Adam, "
                    "assault Eve and Norea, and are answered by "
                    "the angel Eleleth. Zinner's translation is "
                    "dedicated to the public domain.")


def build_on_the_origin_of_the_world(RAW, write):
    _luminescence_work(
        RAW, write, "origin-world-zinner.html",
        id_="on-the-origin-of-the-world-zinner",
        title="On the Origin of the World",
        translator=_ZINNER, year=2025,
        source_name="Samuel Zinner translation, ed. Mark M. Mattison, "
                    "luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/"
                   "on-the-origin-of-the-world",
        description="A reframing of Genesis from Nag Hammadi "
                    "Codex II: Pistis Sophia, Yaldabaoth, Sabaoth, "
                    "and the making of Adam and Eve. Zinner's "
                    "translation is dedicated to the public domain.")


def build_thunder_perfect_mind(RAW, write):
    # A poem: units are the printed lines, not whole stanzas.
    _luminescence_work(
        RAW, write, "thunder-zinner.html", split_lines=True,
        id_="thunder-perfect-mind-zinner",
        title="The Thunder, Perfect Mind",
        translator=_ZINNER, year=2025,
        source_name="Samuel Zinner translation, ed. Mark M. Mattison, "
                    "luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/"
                   "thunder-perfect-mind",
        description="A divine feminine speaker delivers a monologue "
                    "of paradoxes — honored and scorned, wife and "
                    "virgin — from Nag Hammadi Codex VI. Zinner's "
                    "translation is dedicated to the public domain.")


def build_dialogue_of_the_savior(RAW, write):
    _luminescence_work(
        RAW, write, "dialogue-savior-zinner.html",
        drop_first=("The Dialogue of the Savior",),
        drop_last=("[The Dialogue] of the Savior",),
        id_="dialogue-of-the-savior-zinner",
        title="Dialogue of the Savior",
        translator=_ZINNER, year=2025,
        source_name="Samuel Zinner translation, ed. Mark M. Mattison, "
                    "luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/"
                   "dialogue-of-the-savior",
        description="Jesus answers Matthew, Thomas, and Mary on "
                    "rest, the place of life, and the archons, "
                    "from Nag Hammadi Codex III. Zinner's "
                    "translation is dedicated to the public domain.")


def build_gospel_of_the_egyptians(RAW, write):
    # The page gives both witnesses in full: Codex III (headed
    # sections) then Codex IV (fragmentary, unheaded). They become
    # two books rather than being merged or one being dropped.
    paras = _luminescence_paras(RAW, "egyptians-zinner.html")
    split = next(i for i, (t, _) in enumerate(paras)
                 if t.startswith("[The sacred book] of the [Egyptians"))
    books = [
        {"name": "Nag Hammadi Codex III",
         "chapters": _chapters_from_paras(paras[:split])},
        {"name": "Nag Hammadi Codex IV",
         "chapters": _chapters_from_paras(paras[split:])},
    ]
    write(_work(
        id_="gospel-of-the-egyptians-zinner",
        title="Gospel of the Egyptians",
        translator=_ZINNER, year=2025,
        source_name="Samuel Zinner translation, ed. Mark M. Mattison, "
                    "luminescence-llc.net",
        source_url="https://www.luminescence-llc.net/"
                   "the-sacred-book-of-the-great-unseen-spirit",
        description="The Sacred Book of the Great Unseen Spirit: "
                    "the emanations of the three powers and the "
                    "three descents of Seth, in both surviving "
                    "witnesses (Nag Hammadi Codices III and IV). "
                    "Zinner's translation is dedicated to the "
                    "public domain.",
        books=books))


def build_apocryphon_of_john(RAW, write):
    # othergospels.com synoptic JSON: 21 titled chapters, each with
    # aligned bodies per codex. Only the first body (Codex II, in
    # places headed "Codex II & IV") is used — the Berlin Codex,
    # Codex III and Codex IV columns are dropped, and the Davies
    # harmony on the same site (all rights reserved) is not in this
    # file at all. Verse numbers are the site's own ("**N.**");
    # empty aligned slots (ch. 10 vv. 2-3, 16-20, absent in Codex II)
    # are dropped, leaving the numbering gap visible.
    about = open(os.path.join(RAW, "gnostic", "othergospels-about.html"),
                 encoding="utf-8").read()
    assert ("dedicate all versings and alterations we've made to "
            "the public domain" in re.sub(r"\s+", " ", about)
            or "for the public domain" in about), \
        "Other Gospels public-domain dedication not found"
    assert "commissioned Samuel Zinner and Mark Mattison" in about
    d = json.load(open(os.path.join(
        RAW, "gnostic", "apocryphon-john-zinner.json"), encoding="utf-8"))
    assert d["translation"] == "OGV" and len(d["chapters"]) == 21
    chapters = []
    for i, ch in enumerate(d["chapters"], 1):
        body = ch["bodies"][0]
        classes = body.get("classes")
        assert classes == "codex-ii" or "codex-ii" in classes, \
            (i, classes)
        units = []
        for s in body["body"]:
            if not s.strip():
                continue
            m = re.match(r"\*\*(\d+)\.\*\*\s*(.*)", s, re.S)
            assert m, (i, s[:80])
            text = re.sub(r"</?center>", " ", m.group(2))  # colophon
            text = re.sub(r"«\d+»", " ", text)             # codex page
            text = re.sub(r"\{([^}:]+):\d+\}", r"\1", text)  # {word:n}
            units.append({"n": int(m.group(1)),
                          "text": _clean_ws(text)})
        assert units, f"Apocryphon chapter {i} empty"
        chapters.append({"n": i, "units": units})
    write(_work(
        id_="apocryphon-of-john-zinner",
        title="Apocryphon of John",
        translator=_ZINNER, year=2025,
        source_name="Samuel Zinner translation, ed. Mark M. Mattison, "
                    "Other Gospels (Codex II)",
        source_url="https://othergospels.com/john/zinner.json",
        description="The Secret Book of John: the risen Savior "
                    "reveals the Monad, Barbelo, Sophia's error, "
                    "and Yaltabaoth's archons. Codex II text; "
                    "Zinner's translation is dedicated to the "
                    "public domain.",
        unit_label="verse",
        books=[{"name": "Apocryphon of John", "chapters": chapters}]))


def build_book_of_jubilees(RAW, write):
    # Charles 1913 (APOT vol. 2) transcription: verses are <li> in
    # per-chapter <ol>s; Charles's italic chapter summary is the <p>
    # immediately before each "[Chapter N]" marker and is dropped;
    # other <p>s are verse continuations (poetry lines) and are
    # appended to the preceding verse. The unnumbered prologue
    # becomes chapter 0; the closing colophon line is appended to
    # 50:13. Verse counts per chapter match the end of Charles's
    # summary ranges except chs. 1 (28 li vs summary to 29), 2, 4
    # and 21 (one verse past the summary range) — segmentation
    # differences in the transcription, no text missing.
    raw = open(os.path.join(RAW, "gnostic",
                            "jubilees-charles1913-ericlevy.html"),
               encoding="cp1252").read()
    assert "R.H. Charles, Oxford: Clarendon Press, 1913" in raw
    toks = []
    for m in re.finditer(r"<(p|li|h1)[^>]*>(.*?)"
                         r"(?=<(?:p|li|h1)[^>]*>|</body>)",
                         raw, re.S | re.I):
        t = _clean_ws(html.unescape(re.sub(r"<[^>]+>", " ",
                                           m.group(2))))
        if t:
            toks.append((m.group(1).lower(), t))
    prologue = next(t for k, t in toks
                    if t.startswith("T HIS is the history"))
    prologue = prologue.replace("T HIS", "THIS", 1)
    chapters = [{"n": 0, "units": [{"n": 0, "text": prologue}]}]
    current = {"n": 1, "units": []}
    chapters.append(current)
    for i, (kind, t) in enumerate(toks):
        m = re.fullmatch(r"\[Chapter (\d+)\]", t)
        if m:
            current = {"n": int(m.group(1)), "units": []}
            chapters.append(current)
        elif kind == "li":
            current["units"].append(
                {"n": len(current["units"]) + 1, "text": t})
        elif kind == "p" and current["units"]:
            nxt = toks[i + 1][1] if i + 1 < len(toks) else ""
            if not re.fullmatch(r"\[Chapter \d+\]", nxt):
                # verse continuation, or the closing colophon
                current["units"][-1]["text"] += " " + t
            # else: Charles's chapter summary — dropped
    assert [c["n"] for c in chapters] == list(range(0, 51)), \
        [c["n"] for c in chapters]
    assert all(c["units"] for c in chapters)
    # undo a few line-break hyphenations in the transcription
    fixes = {"through- out": "throughout", "know- ledge": "knowledge",
             "men- servants": "menservants", "hand- maid": "handmaid",
             "north- easterly": "north-easterly"}
    for c in chapters:
        for u in c["units"]:
            for a, b in fixes.items():
                u["text"] = u["text"].replace(a, b)
    write(_work(
        id_="book-of-jubilees-charles",
        title="Book of Jubilees",
        tradition="Lost Books",
        translator="R. H. Charles (1913)", year=1913,
        license_="Public domain",
        source_name="The Apocrypha and Pseudepigrapha of the Old "
                    "Testament, vol. 2 (Oxford, 1913), transcription "
                    "by Joshua Williams",
        source_url="http://www.ericlevy.com/Revel/"
                   "Revel_BookOfJubilees.htm",
        description="Genesis and the opening of Exodus retold as "
                    "the angel of the presence dictates it to Moses "
                    "on Sinai, history divided into jubilees of "
                    "forty-nine years. Charles's 1913 translation, "
                    "complete in fifty chapters.",
        unit_label="verse",
        books=[{"name": "Book of Jubilees", "chapters": chapters}]))


BUILDERS = [
    build_gospel_of_mary,
    build_gospel_of_truth,
    build_gospel_of_philip,
    build_gospel_of_judas,
    build_apocryphon_of_john,
    build_hypostasis_of_the_archons,
    build_on_the_origin_of_the_world,
    build_thunder_perfect_mind,
    build_dialogue_of_the_savior,
    build_gospel_of_the_egyptians,
    build_book_of_jubilees,
]


# ================= 0.4 shelf: hindu =================
#!/usr/bin/env python3
"""Builders for spirit's Hinduism expansion (group raw04).

All translations are public domain in the US (published pre-1930):

  - Principal Upanishads: F. Max Müller, Sacred Books of the East
    vols. 1 (1879) and 15 (1884) -- the twelve Upanishads Müller
    translated there, one book each. No complete Gutenberg edition
    exists and Wikisource's SBE 1/15 transcription is partial
    (vol. 15 has only Katha/Mundaka/Prasna), so the raw text is the
    Internet Sacred Text Archive transcription as mirrored page by
    page at chiragmirani.github.io/upanishads/read/ (each page cites
    its sacred-texts.com source file; sacred-texts.com itself
    refuses automated downloads). Müller's footnotes are dropped;
    his italic-letter transliteration (_S_ vetaketu, prâ _n_ a) is
    rejoined into plain spelling (Svetaketu, prâna). The Aitareya
    book is the Upanishad proper (Aitareya-Aranyaka II.4-6); the
    surrounding Aranyaka ritual books Müller also printed are left
    out. The Mandukya is not in SBE 1/15 and so not included.
    Chapters are the text's own sections (khanda/valli/brahmana/
    anuvaka...) numbered sequentially within each book, since the
    corpus chapter number is a single integer; units are verses
    numbered by position within the section (Müller sometimes
    prints two verses as one numbered paragraph, and the mirror
    glues footnote digits onto some printed numbers).
  - Gita Govinda: Edwin Arnold, The Indian Song of Songs (1875),
    as reprinted in Indian Poetry (1904 eighth impression),
    Project Gutenberg #25965. Arnold omits part of the eleventh
    sarga and the whole twelfth; his Introduction/Hymn to Vishnu
    is chapter 0, the eleven sargas follow.
  - Harivamsha: Manmatha Nath Dutt (1897), Project Gutenberg
    #61937 (proofread transcription). Prelude = chapter 0, then
    the 186 chapters of the Harivamsha proper and the 49 of the
    Bhavishya Parva as two books. Dutt's printed chapter numbers
    contain errors and a jump (CXXVII -> CCXVIII), so chapters are
    numbered by position. Footnote paragraphs are dropped;
    parenthetical sloka numbers are Dutt's and stay.
  - Vishnu Purana: Manmatha Nath Dutt (1896, based on H. H.
    Wilson's 1840 translation), Project Gutenberg #66208. Six
    parts, 126 sections; Part V is the Krishna book. The collected
    endnotes are dropped. (The Bhagavata Purana was considered and
    dropped: the PD translations -- Sanyal, Dutt -- exist online
    only as raw archive.org OCR, below the cleanliness bar.)

Builder signature: build_<name>(RAW, write), RAW = the raw/hindu
directory, write(work) writes one corpus JSON. The __main__
harness writes to ~/workspace/spirit-raw04/corpus-out/.
"""






def gutenberg_body(RAW, filename):
    text = open(os.path.join(RAW, filename), encoding="utf-8").read()
    start = text.index("*** START OF")
    start = text.index("\n", start) + 1
    end = text.index("*** END OF")
    return text[start:end]


def paragraphs(segment):
    return [p for p in segment.strip().split("\n\n") if p.strip()]


# ---------------------------------------------------------------- Upanishads

ENGLISH_NEXT = {
    "the", "with", "is", "priest", "priests", "world", "verse",
    "verses", "from", "approached", "begins", "may", "of", "for",
    "s", "weaves", "mounts", "in", "at", "and", "or", "nor", "are",
    "was", "he", "she", "it", "they", "not", "but", "by", "to",
    "as", "if", "then", "than", "that", "this", "there",
    "here", "when", "who", "will", "shall", "can", "do", "does",
    "has", "have", "had", "be", "been", "am", "were", "into", "on",
    "upon", "over", "under", "after", "before", "between",
    "through", "against", "without", "within", "about", "like",
    "so", "too", "very", "also", "only", "even", "still", "now",
    "thus", "indeed",
}
ENGLISH_PREV = {
    "the", "their", "whole", "into", "of", "and", "or",
    "to", "by", "from", "with", "that", "this", "these", "those",
    "he", "she", "it", "they", "we", "you", "my", "his", "her",
    "its", "our", "your", "all", "any", "some", "no", "not",
    "only", "very", "more", "most", "other", "another", "same",
    "called", "said", "says", "replied", "once", "when", "while",
    "then", "thus", "now", "here", "there", "where", "who",
    "whom", "what", "which", "how", "if", "as", "at", "on", "in",
}


def _join_italic(m):
    """One 'prev _frag_ next' triple from Müller's italic-letter
    transliteration. Uppercase fragments begin a word (_S_
    vetaketu); lowercase fragments are word-internal (prâ _n_ a)
    unless the neighbouring word is English (the _s_ astra,
    Hot _ri_ priest)."""
    prev, frag, nxt = m.group(1), m.group(2), m.group(3)
    if prev in ("letter", "letters"):
        return f"{prev} {frag} {nxt}"           # the letter n is
    if frag[0].isupper():
        if len(frag) >= 3:
            return f"{prev} {frag} {nxt}"       # the Rik verses
        return f"{prev} {frag}{nxt}"            # the Rishi, O Svetaketu
    if prev.lower() in ENGLISH_PREV:
        return f"{prev} {frag}{nxt}"            # the sastra
    if nxt in ENGLISH_NEXT and frag in ("ri", "h", "k"):
        return f"{prev}{frag} {nxt}"            # Hotri priest
    return f"{prev}{frag}{nxt}"                 # prâna, Vaisvânara


def clean_muller(text):
    """Sacred-texts Müller: rejoin italic-letter transliteration,
    drop glued footnote digits and transcription artifacts."""
    text = text.replace("[paragraph continues]", " ")
    text = re.split(r"_{4,}", text)[0]          # footnote rule
    # Kaushitaki 4.1 carries a merged variant-readings footnote table
    text = re.split(r"\s*\d\.\d BRIHAD", text)[0]
    text = re.sub(r"\bp\. \d+[a-z]?\s*", "", text)   # page markers
    text = re.sub(r"_\d+", "_", text)  # footnote digit on italic
    # _K_ ITRA -> Kitra (small-caps opening word)
    text = re.sub(r"_([A-Z])_ ([A-Z]{2,})\b",
                  lambda m: m.group(1) + m.group(2).lower(), text)
    # _Ri_ _k_ -> _Rik_, _n_ _d_ -> _nd_
    text = re.sub(r"_([^_ ]+)_ _([^_ ]+)_", r"_\1\2_", text)
    # Twice: chained fragments (A _g_ âta _s_ atru -> Agâtasatru)
    for _ in range(2):
        text = re.sub(r"([A-Za-zÀ-ÿ]+) _([^_ ]+)_ ([a-zà-ÿ]+)",
                      _join_italic, text)
    # Savit _ri_, / Savit _ri_ (the sun) -> Savitri (fragment
    # before punctuation or a parenthetical gloss)
    text = re.sub(r"([A-Za-zÀ-ÿ]+) _([a-zà-ÿ]+)_([.,;:!?)])",
                  r"\1\2\3", text)
    text = re.sub(r"([A-Za-zÀ-ÿ]+) _([a-zà-ÿ]+)_ (?=[(\-])",
                  r"\1\2 ", text)
    # HARI _H_, -> HARIH, (caps fragment before punctuation)
    text = re.sub(r"([A-ZÂÎÛ]+) _([A-Z])_([.,;:!?])", r"\1\2\3", text)
    # _S_ vetaketu at a sentence opening, short fragments only
    text = re.sub(r"_([^_ ]{1,2})_ (?=[a-zà-ÿ])", r"\1", text)
    # remaining italics are whole words: _tad_ -> tad
    text = re.sub(r"_([^_]+)_", r"\1", text)
    # glued footnote digits: Asuras1 covered, vessel5, born2.
    text = re.sub(r"([A-Za-zÀ-ÿ\)\]])\d{1,2}(?=[\s\.,;:!?'\")\]\-]|$)",
                  r"\1", text)
    # spaced small caps: VÂ G A S RAVASA -> VÂGASRAVASA
    text = re.sub(r"\b[A-ZÂÎÛ]{1,2}(?: [A-ZÂÎÛ]){2,} [A-ZÂÎÛ]{2,}\b",
                  lambda m: m.group(0).replace(" ", ""), text)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    text = re.sub(r"\(\s+", "(", text)
    text = re.sub(r"\s+\)", ")", text)
    return clean_ws(text)


# (file, book name, sections to keep or None for all)
UPANISHADS = [
    ("chandogya", "Chandogya Upanishad", None),
    ("kena", "Kena Upanishad (Talavakara)", None),
    ("aitareya", "Aitareya Upanishad",
     ["Aitareya 2.4.1", "Aitareya 2.4.2", "Aitareya 2.4.3",
      "Aitareya 2.5.1", "Aitareya 2.6.1"]),
    ("kaushitaki", "Kaushitaki Upanishad", None),
    ("isha", "Isa Upanishad (Vajasaneyi-samhita)", None),
    ("katha", "Katha Upanishad", None),
    ("mundaka", "Mundaka Upanishad", None),
    ("taittiriya", "Taittiriya Upanishad", None),
    ("brihadaranyaka", "Brihadaranyaka Upanishad", None),
    ("svetasvatara", "Svetasvatara Upanishad", None),
    ("prashna", "Prasna Upanishad", None),
    ("maitri", "Maitrayana Upanishad (Maitri)", None),
]

# Source-line remainders that are Müller's editorial notes, not text.
EDITORIAL_REST = {("aitareya", "Aitareya 2.4.1")}


def upanishad_sections(RAW, slug):
    """Yield (heading, [unit texts]) per section of one mirror page."""
    path = os.path.join(RAW, "upanishads-muller-mirror", slug + ".html")
    page = open(path, encoding="utf-8").read()
    for sec in re.findall(r"<section[^>]*>(.*?)</section>", page, re.S):
        head = clean_ws(re.sub(r"<[^>]+>", "",
                               re.search(r"<h2[^>]*>(.*?)</h2>",
                                         sec, re.S).group(1)))
        rest, body = None, []
        for p in re.findall(r"<p>(.*?)</p>", sec, re.S):
            p = clean_ws(html.unescape(re.sub(r"<[^>]+>", "", p)))
            if "sacred-texts.com" in p:
                # The source line sometimes carries the section's
                # unnumbered first verse after the page references.
                r = p.split("sacred-texts.com", 1)[1]
                r = re.sub(r"^(\s*p\.\s*\d+)+", "", r).strip()
                rest = r if len(r) >= 3 else None
            elif p.startswith("Translation source") or \
                    p == "Original-language source":
                continue
            else:
                body.append(p)
        if (slug, head) in EDITORIAL_REST:
            rest = None
        units = []
        if rest and not body:
            units.append(re.sub(r"^\d+(?:, \d+)?\.\s*", "", rest))
        elif rest and re.match(r"2\.", body[0]):
            units.append(rest)                  # unnumbered verse 1
        elif rest:
            body[0] = rest + " " + re.sub(r"^\d+\.\s*", "", body[0])
        after_rule = False
        for p in body:
            m = re.match(r"(\d+)\.\s*(.*)", p, re.S)
            printed = int(m.group(1)) if m else None
            text = m.group(2) if m else p
            if after_rule and printed is not None and \
                    printed > len(units) + 3:
                break                           # footnote block
            if "____" in p:
                after_rule = True
            if units and re.match(r"from [A-ZÀ-Þ]", text):
                units[-1] += " " + text         # list continuation
            else:
                units.append(text)
        units = [clean_muller(u) for u in units]
        units = [u for u in units if u]
        assert units, f"{slug} {head} produced no units"
        yield head, units


def build_upanishads(RAW, write):
    books = []
    for slug, name, keep in UPANISHADS:
        chapters = []
        for head, units in upanishad_sections(RAW, slug):
            if keep and head not in keep:
                continue
            if head == "Brihadaranyaka 1.2":
                # The mirror merges brahmanas 1.2 and 1.3 into one
                # section; verse numbering restarts at 1.3.1, which
                # is the 8th paragraph (1.2 has 7 verses).
                chapters.append(units[:7])
                chapters.append(units[7:])
            else:
                chapters.append(units)
        assert chapters, f"{name} produced no chapters"
        books.append({
            "name": name,
            "chapters": [
                {"n": i + 1,
                 "units": [{"n": j + 1, "text": u}
                           for j, u in enumerate(units)]}
                for i, units in enumerate(chapters)
            ],
        })
    assert len(books) == 12
    write({
        "id": "upanishads-muller",
        "title": "The Principal Upanishads",
        "tradition": "Hinduism",
        "translator": "F. Max Müller (1879–1884)",
        "year": 1879,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East, vols. 1 and 15, "
                    "via the Internet Sacred Text Archive",
            "url": "https://sacred-texts.com/hin/sbe01/index.htm",
        },
        "description": "Twelve principal Upanishads — Chandogya, "
                       "Kena, Aitareya, Kaushitaki, Isa, Katha, "
                       "Mundaka, Taittiriya, Brihadaranyaka, "
                       "Svetasvatara, Prasna, and Maitrayana — in "
                       "Max Müller's Sacred Books of the East "
                       "translation (1879–1884), one book each. "
                       "Chapters are each text's own sections, "
                       "numbered in sequence.",
        "unitLabel": "verse",
        "books": books,
    })


# ---------------------------------------------------------------- Gita Govinda

SARGA_WORDS = ["FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH",
               "SEVENTH", "EIGHTH", "NINTH", "TENTH", "ELEVENTH"]


def arnold_stanzas(segment):
    segment = re.sub(r"\[Footnote \d+:.*?\]", "", segment, flags=re.S)
    segment = re.sub(r"\[\d+\]", "", segment)   # footnote markers
    stanzas = []
    for p in paragraphs(segment):
        p = clean_ws(p.replace("_", ""))
        if not p or set(p) <= {"*", " "}:
            continue
        if p.startswith("(Here ends that Sarga"):
            continue
        stanzas.append(p)
    return stanzas


def build_gita_govinda(RAW, write):
    text = gutenberg_body(RAW, "indian-poetry-arnold-25965.txt")
    text = text[text.index("THE INDIAN SONG OF SONGS.\n\n_INTRODUCTION._"):
                text.index("THE END OF THE INDIAN SONG OF SONGS")]
    heads = list(re.finditer(r"(?m)^_SARGA THE (\w+)\._\s*$", text))
    assert [h.group(1) for h in heads] == SARGA_WORDS, \
        [h.group(1) for h in heads]
    intro = text[:heads[0].start()]
    intro = intro[intro.index("_INTRODUCTION._") + len("_INTRODUCTION._"):]
    intro = intro.replace("END OF INTRODUCTION.", "")
    intro_stanzas = arnold_stanzas(intro)
    if intro_stanzas[:2] == ["OM!", "REVERENCE TO GANESHA!"]:
        intro_stanzas = ["OM! REVERENCE TO GANESHA!"] + intro_stanzas[2:]
    chapters = [{"n": 0, "units": [
        {"n": i + 1, "text": s}
        for i, s in enumerate(intro_stanzas)]}]
    for i, head in enumerate(heads):
        seg = text[head.end():heads[i + 1].start()
                   if i + 1 < len(heads) else len(text)]
        # Drop the sarga's Sanskrit title and English subtitle lines.
        lines = [l for l in seg.strip().split("\n") if l.strip()]
        assert lines[0].isupper() and lines[1].isupper(), lines[:2]
        seg = seg[seg.index(lines[1]) + len(lines[1]):]
        stanzas = arnold_stanzas(seg)
        assert stanzas, f"Gita Govinda sarga {i + 1} empty"
        chapters.append({"n": i + 1, "units": [
            {"n": j + 1, "text": s} for j, s in enumerate(stanzas)]})
    write({
        "id": "gita-govinda-arnold",
        "title": "Gita Govinda",
        "tradition": "Hinduism",
        "translator": "Edwin Arnold, The Indian Song of Songs (1875)",
        "year": 1875,
        "license": "Public domain",
        "source": {
            "name": "Indian Poetry, Project Gutenberg #25965",
            "url": "https://www.gutenberg.org/ebooks/25965",
        },
        "description": "Jayadeva's 12th-century song of Krishna and "
                       "Radha's love in spring, in Edwin Arnold's "
                       "rhymed verse version, The Indian Song of "
                       "Songs (1875). Arnold omits part of the "
                       "eleventh sarga and the whole twelfth; the "
                       "introduction and Hymn to Vishnu are "
                       "chapter 0.",
        "unitLabel": "stanza",
        "books": [{"name": "Gita Govinda", "chapters": chapters}],
    })


# ---------------------------------------------------------------- Harivamsha

SUPERSCRIPTS = "¹²³⁴⁵⁶⁷⁸⁹⁰"


def dutt_paragraphs(segment):
    units = []
    for p in paragraphs(segment):
        if re.match(r"\s+[" + SUPERSCRIPTS + r"]", p):
            continue                            # footnote paragraph
        p = re.sub(r"\[\d+\]", "", p)           # stray endnote marker
        p = clean_ws(p.replace("_", ""))
        p = re.sub("[" + SUPERSCRIPTS + r"]+", "", p)
        if p and p != "THE END.":
            units.append(p)
    return units


def harivamsha_chapters(segment, first_n):
    # Headings include misprints: CHAPTER. XII., CHAPTER L.V. (LV),
    # CHAPTER XXXIX with no stop after the numeral.
    heads = list(re.finditer(
        r"(?m)^CHAPTER\.? ([IVXLC.]+)\.?[" + SUPERSCRIPTS + r"]*\s+.*$",
        segment))
    chapters = []
    for i, head in enumerate(heads):
        seg = segment[head.end():heads[i + 1].start()
                      if i + 1 < len(heads) else len(segment)]
        # A wrapped chapter title continues on the next line, in
        # capitals, immediately after the heading line.
        seg = re.sub(r"\A\n[^\na-z]{4,}\n", "\n", seg)
        units = dutt_paragraphs(seg)
        assert units, f"Harivamsha chapter {first_n + i} empty"
        chapters.append({"n": first_n + i, "units": [
            {"n": j + 1, "text": u} for j, u in enumerate(units)]})
    return chapters


def build_harivamsha(RAW, write):
    text = gutenberg_body(RAW, "harivamsha-dutt-61937.txt")
    text = text[text.index("\nHARIVAMSHA\n"):text.index("\nTHE END.")]
    prelude, rest = text.split("CHAPTER I.", 1)
    prelude = prelude[prelude.index("THE PRELUDE.") + len("THE PRELUDE."):]
    main, bhavishya = rest.split("BHAVISHYA PARVA OR THE BOOK OF FUTURE.", 1)
    main_chapters = harivamsha_chapters("CHAPTER I." + main, 1)
    bhavishya_chapters = harivamsha_chapters(bhavishya, 1)
    assert len(main_chapters) == 186, len(main_chapters)
    assert len(bhavishya_chapters) == 49, len(bhavishya_chapters)
    prelude_units = dutt_paragraphs(prelude)
    assert prelude_units
    write({
        "id": "harivamsha-dutt",
        "title": "Harivamsha",
        "tradition": "Hinduism",
        "translator": "Manmatha Nath Dutt (1897)",
        "year": 1897,
        "license": "Public domain",
        "source": {
            "name": "A Prose English Translation of Harivamsha, "
                    "Project Gutenberg #61937",
            "url": "https://www.gutenberg.org/ebooks/61937",
        },
        "description": "The Harivamsha, the Mahabharata's appendix "
                       "on the family of Hari — Krishna's birth, "
                       "boyhood, and wars, and the Bhavishya Parva "
                       "on the age to come — in Manmatha Nath "
                       "Dutt's literal prose translation (1897). "
                       "186 chapters plus the Bhavishya Parva's 49; "
                       "Dutt's printed chapter numbers err and "
                       "jump, so chapters are numbered in sequence.",
        "unitLabel": "paragraph",
        "books": [
            {"name": "Harivamsha",
             "chapters": [{"n": 0, "units": [
                 {"n": j + 1, "text": u}
                 for j, u in enumerate(prelude_units)]}]
             + main_chapters},
            {"name": "Bhavishya Parva", "chapters": bhavishya_chapters},
        ],
    })


# ---------------------------------------------------------------- Vishnu Purana

def build_vishnu_purana(RAW, write):
    text = gutenberg_body(RAW, "vishnupuranam-dutt-66208.txt")
    # Body starts at the second PART I. (the first is the contents);
    # the collected endnotes follow FINIS.
    body = text[text.rindex("\nPART I.\n"):]
    body = body[:body.index("\nFINIS.")]
    parts = re.split(r"(?m)^PART ([IV]+)[:.]\s*$", body)
    assert [parts[i] for i in range(1, len(parts), 2)] == \
        ["I", "II", "III", "IV", "V", "VI"]
    expected = [22, 16, 18, 24, 38, 8]
    books = []
    for i in range(1, len(parts), 2):
        secs = re.split(r"(?m)^SECTION ([IVXLC]+)\.\s*$", parts[i + 1])
        chapters = []
        for j in range(1, len(secs), 2):
            units = []
            for p in paragraphs(secs[j + 1]):
                p = re.sub(r"\[\d+\]", "", p)   # endnote markers
                p = clean_ws(p.replace("_", ""))
                if p and not re.match(r"THE END OF PART [IV]+\.$", p):
                    units.append(p)
            assert units, f"Vishnu Purana part {parts[i]} section empty"
            chapters.append({"n": len(chapters) + 1, "units": [
                {"n": k + 1, "text": u} for k, u in enumerate(units)]})
        assert len(chapters) == expected[i // 2], \
            (parts[i], len(chapters))
        name = f"Part {parts[i]}" + \
            (" (the Krishna book)" if parts[i] == "V" else "")
        books.append({"name": name, "chapters": chapters})
    write({
        "id": "vishnu-purana-dutt",
        "title": "Vishnu Purana",
        "tradition": "Hinduism",
        "translator": "Manmatha Nath Dutt (1896), after H. H. Wilson",
        "year": 1896,
        "license": "Public domain",
        "source": {
            "name": "A Prose English Translation of Vishnupuranam, "
                    "Project Gutenberg #66208",
            "url": "https://www.gutenberg.org/ebooks/66208",
        },
        "description": "The Vishnu Purana entire in six parts — "
                       "creation, the worlds, the dynasties, and "
                       "in Part V the life of Krishna — in "
                       "Manmatha Nath Dutt's prose translation "
                       "(1896), based on H. H. Wilson's. 126 "
                       "sections.",
        "unitLabel": "paragraph",
        "books": books,
    })


BUILDERS = [build_upanishads, build_gita_govinda,
            build_harivamsha, build_vishnu_purana]


# ================= 0.4 shelf: buddhist =================
#!/usr/bin/env python3
"""Builders for the Buddhism expansion group (spirit-raw04).

Each build_<name>(RAW, write) reads raw sources from RAW (the
raw/buddhist directory) and calls write(work) with one corpus dict in
spirit format. All translations are public domain in the US
(pre-1930 publication):

  - Sutta Nipata: V. Fausboll, Sacred Books of the East vol. 10
    (1881), obo.genaud.net reformatting of the sacred-texts.com
    transcription (diacritics modernised there: Mahi for Mahi^).
  - Diamond + Heart Sutras: F. Max Muller, SBE vol. 49 (1894).
    SBE 49 contains the Vagrakkhedika (Diamond) and both the Larger
    and Smaller Pragna-paramita-hridaya (Heart) sutras. Raw text is
    the ishwar.com conversion of the sacred-texts.com HTML, kept as
    PDF + pdftotext extract; the builder parses the .txt extracts.
  - Lotus Sutra: H. Kern, SBE vol. 21 (1884), godisfree library
    JSONL transcription of the Internet Archive scans, with chapter
    titles from the Wikisource chapter pages (its Page-namespace
    text is half unproofread OCR, so only the titles are taken).
  - Jataka, Book I: Robert Chalmers under E. B. Cowell (1895),
    sacred-texts.com transcription via the sirimangalo.org mirror.
    Complete Book I (Ekanipata, tales 1-150), not a selection.
  - Questions of King Milinda: T. W. Rhys Davids, SBE vols. 35-36
    (1890-1894), buddhadust.net reformatting of sacred-texts.com.

Editorial matter is dropped throughout: introductions, contents,
headnotes, footnotes, indexes, page markers, site navigation.
Named divisions become books (with a "section" group label where
the work has one); numbered-only divisions become chapters.
"""





def strip_html(fragment):
    """HTML fragment -> plain text, dropping footnote refs and
    page-number anchors (buddhadust/obo and sacred-texts markup)."""
    fragment = re.sub(r'<span class="f1"><sup>.*?</sup></span>', "",
                      fragment, flags=re.S)
    fragment = re.sub(r'<a id="pg[^"]*">.*?</a>', "", fragment, flags=re.S)
    fragment = re.sub(r'<a name="page_[^"]*">.*?</a>', "", fragment,
                      flags=re.S | re.I)
    fragment = re.sub(r'<a name="fr_[^"]*"></a><a href="#fn_[^"]*">'
                      r'<font[^>]*>\d+</font></a>', "", fragment,
                      flags=re.S | re.I)
    fragment = re.sub(r"<br\s*/?>", " ", fragment, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    return clean_ws(text)


def read(RAW, *parts):
    with open(os.path.join(RAW, *parts), encoding="utf-8",
              errors="replace") as f:
        return f.read()


# ---------------------------------------------------------------- Sutta Nipata

def build_sutta_nipata(RAW, write):
    # obo.genaud.net single file: <h1> vagga, <h4> sutta,
    # <p class="f4"> verse (local n. + [global n] anchor) or prose
    # frame. Headnotes are <p class="ctr">, footnotes <p class="lgqt">
    # plus Pali quotations <p class="fp3 in4">; five editorial float
    # boxes (<div class="floatrpp">, e.g. a Luke parable) are site
    # additions. All dropped. Prose frames merge into the adjacent
    # verse unit (preceding prose prefixes the next verse, trailing
    # prose appends to the last) so unit numbers stay Fausboll's
    # global verse numbers 1-1148, each exactly once.
    text = read(RAW, "sutta-nipata-fausboll-obo.htm")
    text = text[text.index("<h1>I. URAGAVAGGA"):]
    text = re.sub(r'<div class="float[lr]pp[^"]*">.*?</div>', "",
                  text, flags=re.S)
    vaggas = ["I. Uragavagga", "II. Kūlavagga", "III. Mahāvagga",
              "IV. Aṭṭhakavagga", "V. Pārāyanavagga"]
    counts = [12, 14, 12, 16, 17]
    books, covered = [], []
    vagga = sutta_n = None
    units, pending = None, []

    def flush():
        if units is not None:
            if pending:
                assert units, "Sutta Nipata prose with no verse"
                units[-1]["text"] += " " + " ".join(pending)
                pending.clear()
            assert units, "Sutta Nipata sutta with no verses"
            books.append({
                "name": f"{vagga}.{sutta_n} {sutta_name}",
                "section": vaggas[vagga - 1],
                "chapters": [{"n": 1, "units": units}],
            })

    token = re.compile(
        r"<h1>([IVX]+)\. [^<]+</h1>"
        r'|<h4 class="ctr c">(.*?)</h4>'
        r'|<p class="f4">(.*?)</p>', re.S)
    for m in token.finditer(text):
        if m.group(1):
            flush()
            units = None
            vagga = roman(m.group(1))
            assert 1 <= vagga <= 5
        elif m.group(2) is not None:
            head = strip_html(m.group(2))
            if head.startswith("Sutta "):
                continue  # 1.8 label; the Metta heading follows
            flush()
            hm = re.match(r"(?:(\d+)\.\s*)?(.*?)\.?$", head)
            sutta_n = int(hm.group(1)) if hm.group(1) else 8
            sutta_name = hm.group(2)
            units, pending = [], []
        else:
            body = m.group(3)
            # A few paragraphs translate two or three verses as one
            # (745-746, 1006-1008, 1123-1124): one unit, n = first.
            vns = [int(x) for x in re.findall(r'id="v(\d+)"', body)]
            plain = strip_html(body)
            if vns:
                plain = re.sub(r"^(\d+\.,?\s*\[\d+\]\s*)+", "", plain)
                assert plain, f"Sutta Nipata verse {vns[0]} empty"
                if pending:
                    plain = " ".join(pending) + " " + plain
                    pending = []
                units.append({"n": vns[0], "text": plain})
                covered.extend(vns)
            elif plain:
                pending.append(plain)
    flush()
    assert covered == list(range(1, 1149)), \
        f"Sutta Nipata verse coverage broken: {len(covered)}"
    assert len(books) == 71, len(books)
    for v, count in enumerate(counts, 1):
        got = [b for b in books if b["section"] == vaggas[v - 1]]
        assert len(got) == count, (v, len(got))
    write({
        "id": "sutta-nipata-fausboll",
        "title": "Sutta Nipata",
        "tradition": "Buddhism",
        "translator": "V. Fausböll (1881)",
        "year": 1881,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East, vol. 10, via "
                    "obo.genaud.net (sacred-texts.com transcription, "
                    "reformatted)",
            "url": "https://obo.genaud.net/dhamma-vinaya/sbe/kd/snp/"
                   "kd.snp.faus.sbe.htm",
        },
        "description": "71 early Buddhist discourses in five vaggas, "
                       "among the oldest texts in the Pali canon, "
                       "including the Metta Sutta and the Atthaka "
                       "and Parayana vaggas. 1,148 verses with their "
                       "prose frames, in V. Fausböll's 1881 "
                       "translation.",
        "unitLabel": "verse",
        "books": books,
    })


# ------------------------------------------------------- Diamond + Heart Sutras

def _ishwar_text(RAW, name):
    # pdftotext extract of the ishwar.com PDF: credits page, running
    # "Section N" headers/footers and page numbers to strip; the
    # minus sign is U+2212 throughout.
    text = read(RAW, name).replace("−", "-")
    lines = []
    for line in text.splitlines():
        s = line.strip().strip("\f").strip()
        if (not s or re.fullmatch(r"\d+", s)
                or re.fullmatch(r"-+ Section \d+ -+", s)
                or re.fullmatch(r"Section \d+", s)):
            continue
        lines.append(s)
    return lines


def build_diamond_heart_sutras(RAW, write):
    # Diamond: sections I-XXXII are the text's own divisions; each
    # section is one unit (trailing "(n)" marker dropped, it is the
    # section number). The opening adoration prefixes section I.
    lines = _ishwar_text(RAW, "diamond-sutra-ishwar.txt")
    start = next(i for i, l in enumerate(lines)
                 if l.startswith("ADORATION"))
    lines = lines[start:]
    end = next(i for i, l in enumerate(lines)
               if l.startswith("Thus is finished the Diamond"))
    adoration = lines[0]
    sections, current = [], None
    for line in lines[1:end + 1]:
        if re.fullmatch(r"[IVX]+\.", line):
            current = []
            sections.append((roman(line[:-1]), current))
        else:
            assert current is not None, line
            current.append(line)
    assert [n for n, _ in sections] == list(range(1, 33)), \
        [n for n, _ in sections]
    diamond_units = []
    for n, parts in sections:
        body = clean_ws(" ".join(parts))
        body = re.sub(r"\s*\(\d+\)$", "", body)
        if n == 1:
            body = adoration + " " + body
        assert body, f"Diamond section {n} empty"
        diamond_units.append({"n": n, "text": body})

    def heart(name, heading):
        # The extract wraps paragraphs at ~90 cols with no blank
        # lines between them; a paragraph-final line is short and
        # ends in terminal punctuation. Page headers/numbers and
        # the closing "-- title --" footer are dropped.
        raw = read(RAW, name).replace("\u2212", "-")
        raw = raw[raw.index(heading):]
        paras, current = [], []
        for line in raw.splitlines():
            s = line.strip().strip("\f").strip()
            if (not s or re.fullmatch(r"\d+", s)
                    or re.fullmatch(r"-+ .* -+", s)
                    or re.fullmatch(r"Section \d+", s)
                    or s.startswith("The Larger Prag")
                    or s.startswith("The Smaller Prag")):
                continue
            current.append(s)
            if len(s) < 82 and s[-1] in ".!?:'\")":
                paras.append(clean_ws(" ".join(current)))
                current = []
        if current:
            paras.append(clean_ws(" ".join(current)))
        assert paras and paras[0].startswith("ADORATION"), paras[:1]
        return [{"n": i + 1, "text": p} for i, p in enumerate(paras)]

    larger = heart("heart-sutra-larger-ishwar.txt",
                   "ADORATION TO THE OMNISCIENT!")
    smaller = heart("heart-sutra-smaller-ishwar.txt",
                    "ADORATION TO THE OMNISCIENT!")
    write({
        "id": "diamond-heart-sutras-muller",
        "title": "Diamond and Heart Sutras",
        "tradition": "Buddhism",
        "translator": "F. Max Müller (1894)",
        "year": 1894,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East, vol. 49, via "
                    "sacred-texts.com (ishwar.com conversion)",
            "url": "https://sacred-texts.com/book/"
                   "buddhist-mahayana-texts/the-vagrakkhedika",
        },
        "description": "The Diamond-Cutter (Vajracchedika) in its 32 "
                       "sections, with the Larger and Smaller Heart "
                       "Sutras (Pragna-paramita-hridaya), the "
                       "Perfection of Wisdom in its most distilled "
                       "forms, in Max Müller's 1894 translations "
                       "from the Sanskrit.",
        "unitLabel": "section",
        "books": [
            {"name": "Diamond Sutra (Vagrakkhedika)",
             "chapters": [{"n": 1, "units": diamond_units}]},
            {"name": "Larger Heart Sutra",
             "chapters": [{"n": 1, "units": larger}]},
            {"name": "Smaller Heart Sutra",
             "chapters": [{"n": 1, "units": smaller}]},
        ],
    })


# ----------------------------------------------------------------- Lotus Sutra

def build_lotus_sutra(RAW, write):
    # godisfree JSONL: one passage per line, id lotus-kern/<ch>/p<n>,
    # translator's notes as .../p<n>/note/<k> (dropped). Verse
    # numbers printed in the text stay in the text. Chapter titles
    # from the Wikisource chapter pages (full titles; the JSONL
    # headings truncate several), numeral fixed by position
    # (Wikisource heads chapter 14 "XVI").
    rows = [json.loads(l) for l in
            read(RAW, "lotus-kern-godisfree.jsonl").splitlines() if l]
    chapters_meta = json.loads(
        read(RAW, "lotus-kern-wikisource-chapters.json"))
    titles = {}
    for i in range(1, 28):
        wt = chapters_meta[
            f"Sacred Books of the East/Volume 21/Chapter {i}"]
        sec = re.search(r"section\s*=\s*(.+)", wt).group(1)
        sec = re.sub(r"\{\{(?:sp|sc|italic)\|", "", sec)
        sec = sec.replace("}}", "").replace("'''", "")
        sec = clean_ws(sec)
        sec = re.sub(r"^Chapter [IVX]+\.?\s*", "", sec)
        titles[i] = sec.rstrip(".")
    books = []
    for i in range(1, 28):
        units = []
        for r in rows:
            m = re.fullmatch(rf"lotus-kern/{i}/p(\d+)", r["id"])
            if m:
                text = clean_ws(r["text"])
                assert text, r["id"]
                units.append((int(m.group(1)), text))
        units.sort()
        assert [n for n, _ in units] == list(range(1, len(units) + 1)), \
            f"Lotus chapter {i} passage numbering broken"
        # Five chapters open with a truncated all-caps heading
        # fragment as passage 1; the book name already carries it.
        first = units[0][1]
        letters = [c for c in first if c.isalpha()]
        if letters and sum(c.isupper() for c in letters) > \
                0.8 * len(letters):
            units = units[1:]
        books.append({
            "name": f"Chapter {i}. {titles[i]}",
            "chapters": [{"n": 1, "units": [
                {"n": j + 1, "text": t}
                for j, (_, t) in enumerate(units)]}],
        })
    write({
        "id": "lotus-sutra-kern",
        "title": "Lotus Sutra",
        "tradition": "Buddhism",
        "translator": "H. Kern (1884)",
        "year": 1884,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East, vol. 21, via the "
                    "godisfree library transcription of the "
                    "Internet Archive scans; chapter titles via "
                    "Wikisource",
            "url": "https://www.godisfree.com/library/lotus-kern/",
        },
        "description": "The Saddharma-Pundarika, the Lotus of the "
                       "True Law: the central Mahayana scripture of "
                       "the one vehicle and the Buddha's eternal "
                       "life, complete in 27 chapters in H. Kern's "
                       "1884 translation from the Sanskrit.",
        "unitLabel": "paragraph",
        "books": books,
    })


# ----------------------------------------------------------------- Jataka Book I

def build_jataka_book1(RAW, write):
    # sirimangalo mirror concatenates the sacred-texts.com tale
    # pages: <H2>... No. N. Name-Jataka</H2> per tale, body <p>s,
    # verse in margin-left divs with <br> lines, then an <h3>
    # Footnotes block (dropped). Page anchors, footnote refs, the
    # green sacred-texts banner, underscore separators and leading
    # Pali-edition page refs like [95.] are stripped. Each tale is
    # a book; paragraphs (verse stanzas included) are units.
    text = read(RAW, "jataka-vol1-chalmers-sirimangalo.htm")
    heads = list(re.finditer(
        r"<H2>The Jataka, Volume I: Book I\.--Ekanip[^<]*?: "
        r"No\. (\d+)\. ([^<]+)</H2>", text))
    assert [int(m.group(1)) for m in heads] == list(range(1, 151)), \
        len(heads)
    books = []
    for i, head in enumerate(heads):
        seg = text[head.end():heads[i + 1].start()
                   if i + 1 < len(heads) else len(text)]
        seg = re.split(r"<h3[^>]*>\s*Footnotes\s*</h3>", seg,
                       flags=re.I)[0]
        seg = re.sub(r"<h[13][^>]*>.*?</h[13]>", "", seg,
                     flags=re.S | re.I)
        units = []
        for pm in re.finditer(r"<p[^>]*>(.*?)</p>", seg, re.S | re.I):
            plain = strip_html(pm.group(1))
            plain = re.sub(r"^\[\d+\.?\]\s*", "", plain)
            if (not plain or set(plain) <= {"_"}
                    or "at sacred-texts.com" in plain
                    or plain.startswith("Praised be the Blessed One")
                    or plain == "END OF THE FIRST BOOK."):
                continue
            units.append({"n": len(units) + 1, "text": plain})
        assert units, f"Jataka tale {i + 1} empty"
        name = strip_html(head.group(2))
        books.append({
            "name": f"{i + 1}. {name}",
            "section": "Book I. Ekanipāta",
            "chapters": [{"n": 1, "units": units}],
        })
    write({
        "id": "jataka-book-1-chalmers",
        "title": "Jataka Tales, Book I",
        "tradition": "Buddhism",
        "translator": "Robert Chalmers, ed. E. B. Cowell (1895)",
        "year": 1895,
        "license": "Public domain",
        "source": {
            "name": "The Jataka, vol. I, via sacred-texts.com "
                    "(sirimangalo.org mirror)",
            "url": "https://static.sirimangalo.org/old/jataka/1.htm",
        },
        "description": "The first 150 birth-stories of the Buddha's "
                       "former lives, the complete Ekanipata (Book "
                       "of Ones) from the Cowell edition, translated "
                       "by Robert Chalmers in 1895. Frame story, "
                       "tale, stanza and identification in each.",
        "unitLabel": "paragraph",
        "books": books,
    })


# ------------------------------------------------------------ Questions of Milinda

# (file, book, chapter) for the translation proper. Files 00-02,
# 18-20 are title/contents/introductions; 16 is the Devadatta
# appendix table, 17 and 34 additions and corrections: all dropped.
_MILINDA_FILES = [
    ("miln.03.htm", 1, 1),
    ("miln.04.htm", 2, 1), ("miln.05.htm", 2, 2),
    ("miln.06.htm", 2, 3), ("miln.07.htm", 2, 4),   # ch. 3a
    ("miln.08.htm", 3, 4), ("miln.09.htm", 3, 5),
    ("miln.10.htm", 3, 6), ("miln.11.htm", 3, 7),
    ("miln.12.htm", 4, 1), ("miln.13.htm", 4, 2),
    ("miln.14.htm", 4, 3), ("miln.15.htm", 4, 4),
    ("miln.21.htm", 4, 5), ("miln.22.htm", 4, 6),
    ("miln.23.htm", 4, 7), ("miln.24.htm", 4, 8),
    ("miln.25.htm", 5, 1),
    ("miln.26.htm", 6, 1),
    ("miln.27.htm", 7, 1), ("miln.28.htm", 7, 2),
    ("miln.29.htm", 7, 3), ("miln.30.htm", 7, 4),
    ("miln.31.htm", 7, 5), ("miln.32.htm", 7, 6),
    ("miln.33.htm", 7, 7),
]

_MILINDA_BOOKS = {
    1: "Book I. The Secular Narrative",
    2: "Book II. The Distinguishing Characteristics of Ethical Qualities",
    3: "Book III. The Removal of Difficulties",
    4: "Book IV. The Solving of Dilemmas",
    5: "Book V. The Problem of Inference",
    6: "Book VI. The Dhutangas",
    7: "Book VII. The Similes",
}


def build_milinda_panha(RAW, write):
    # buddhadust files, one chapter each (Book II ch. 3a counted as
    # chapter 4 there; Book III keeps the printed chapter numbers
    # 4-7). Body is plain <p>; footnotes <p class="lgqt">, section
    # marks <p class="f4 ctr c">§</p> and navigation dropped.
    # Dilemma/simile headings (<p class="f4 ctr c">) prefix the
    # following paragraph so they stay findable. Printed section
    # numbers stay in the text.
    chapters = {b: [] for b in _MILINDA_BOOKS}
    for fname, book, chap in _MILINDA_FILES:
        text = read(RAW, "milinda-buddhadust", fname)
        text = text[text.index('<div class="main">'):]
        units, pending_head = [], None
        token = re.compile(
            r'<p class="f4 ctr c">(.*?)</p>|<p>(.*?)</p>', re.S)
        for m in token.finditer(text):
            if m.group(1) is not None:
                head = strip_html(m.group(1))
                head = re.sub(r"\s*\[\s*\d+\s*\]\s*$", "", head)
                if head and head != "§":
                    pending_head = head
                continue
            plain = strip_html(m.group(2))
            plain = re.sub(r"^\[\d+\]\s*", "", plain)
            if (not plain or plain.startswith("Next:")
                    or plain.startswith("Previous:")):
                continue
            if pending_head:
                plain = pending_head + " — " + plain
                pending_head = None
            if units and len(plain) <= 3 and plain.isalpha():
                # verse-line fragment split by the source layout
                units[-1]["text"] += " " + plain
                continue
            units.append({"n": len(units) + 1, "text": plain})
        assert units, f"Milinda {fname} empty"
        chapters[book].append({"n": chap, "units": units})
    books = [{"name": _MILINDA_BOOKS[b], "chapters": chapters[b]}
             for b in sorted(_MILINDA_BOOKS)]
    write({
        "id": "milinda-panha-rhys-davids",
        "title": "The Questions of King Milinda",
        "tradition": "Buddhism",
        "translator": "T. W. Rhys Davids (1890–1894)",
        "year": 1890,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East, vols. 35–36, via "
                    "buddhadust.net (sacred-texts.com transcription, "
                    "reformatted)",
            "url": "https://buddhadust.net/dhamma-vinaya/pts/miln/"
                   "miln.00.rhyt.pts.htm",
        },
        "description": "King Milinda's dialogues with the monk "
                       "Nagasena on the soul, rebirth, karma and "
                       "Nirvana, complete in seven books including "
                       "the 82 dilemmas and the similes, in T. W. "
                       "Rhys Davids's translation.",
        "unitLabel": "paragraph",
        "books": books,
    })


BUILDERS = [build_sutta_nipata, build_diamond_heart_sutras,
            build_lotus_sutra, build_jataka_book1,
            build_milinda_panha]


# ================= 0.4 shelf: other =================
#!/usr/bin/env python3
"""Builders for spirit corpus: traditions round-out group (raw04/other).

All translations public domain (pre-1930 publication):
  - Enchiridion: George Long 1877 (Discourses with the Encheiridion),
    Project Gutenberg #10661 (A Selection ... with the Encheiridion).
    Long numbers the handbook in 52 sections.
  - Corpus Hermeticum I-XIII: G. R. S. Mead, Thrice-Greatest Hermes
    vol. II (1906), text-only pages via the Gnostic Society Library
    (gnosis.org). Tractates XIV-XVIII / Asclepius not included.
  - Poetic Edda: Henry Adams Bellows (1923), Project Gutenberg #73533.
    All 35 lays; Bellows' introductory notes and endnotes excluded,
    Codex prose interludes kept with the stanza they follow/precede.
  - Japji Sahib: Max Arthur Macauliffe, The Sikh Religion vol. I
    (1909), Wikisource proofread scan pages (transcluded Japji).
  - Uttaradhyayana Sutra: Hermann Jacobi, Sacred Books of the East
    vol. 45 (1895), transcription via theosophylib.com (diacritics
    modernised there; wording is Jacobi's). 36 lectures.
  - The Gathas: L. H. Mills, The Zend-Avesta Part III, Sacred Books
    of the East vol. 31 (1887), transcription of the sacred-texts.com
    edition. Only the 17 Gathic hymns (Yasna 28-34, 43-51, 53);
    Mills' summaries and footnotes excluded. NOTE: avesta.org's
    Gatha text is Bartholomae via Taraporewala (1951) -- NOT public
    domain and NOT Mills; deliberately not used.
  - Qur'an (Rodwell 1861) deliberately left for a later round:
    chronological sura arrangement needs careful standard-number
    labelling and the text is large.

Each build_<name>(RAW, write): RAW is the raw/other dir path,
write(work) writes one corpus JSON. __main__ harness writes to
~/workspace/spirit-raw04/corpus-out/.
"""





def html_paras(fragment):
    paras = []
    for p in re.findall(r"<(?:p|li)[^>]*>(.*?)</(?:p|li)>",
                        fragment, re.S | re.I):
        p = re.sub(r"<br\s*/?>", " ", p)
        p = clean_ws(html.unescape(re.sub(r"<[^>]+>", " ", p)))
        if p:
            paras.append(p)
    return paras


# ---------------------------------------------------------------- Enchiridion
def build_enchiridion(RAW, write):
    text = open(os.path.join(RAW, "enchiridion-long-10661.txt"),
                encoding="utf-8").read()
    start = text.index("THE ENCHEIRIDION, OR MANUAL.", 1000)
    text = text[start:text.index("*** END OF", start)]
    heads = list(re.finditer(r"(?m)^([IVXL]+)\.\s*$", text))
    assert [roman(m.group(1)) for m in heads] == list(range(1, 53)), \
        [m.group(1) for m in heads]
    units = []
    for i, head in enumerate(heads):
        seg = text[head.end():heads[i + 1].start()
                   if i + 1 < len(heads) else len(text)]
        seg = re.sub(r"\[Greek:\s*([^\]]+)\]", r"\1", seg)
        seg = seg.replace("_", "")
        body = clean_ws(seg)
        assert body, f"Enchiridion {i + 1} empty"
        units.append({"n": i + 1, "text": body})
    write({
        "id": "enchiridion-long",
        "title": "Enchiridion",
        "tradition": "Stoicism",
        "translator": "George Long (1877)",
        "year": 1877,
        "license": "Public domain",
        "source": {
            "name": "A Selection from the Discourses of Epictetus with "
                    "the Encheiridion, Project Gutenberg #10661",
            "url": "https://www.gutenberg.org/ebooks/10661",
        },
        "description": "Arrian's handbook of Epictetus' Stoic teaching, "
                       "compiled c. AD 125, in George Long's 1877 "
                       "translation. 52 sections in Long's numbering.",
        "unitLabel": "section",
        "books": [{"name": "Enchiridion",
                   "chapters": [{"n": 1, "units": units}]}],
    })


# ---------------------------------------------------------------- Hermetica
def build_hermetica(RAW, write):
    books = []
    for n in range(1, 14):
        raw = open(os.path.join(RAW, "hermetica-gnosis",
                                f"hermes{n}.html"),
                   encoding="cp1252", errors="ignore").read()
        title = clean_ws(html.unescape(
            re.search(r"<title>(.*?)</title>", raw, re.S | re.I).group(1)))
        title = title.replace("The Corpus Hermeticum: ", "").strip()
        paras = html_paras(raw)
        units = []
        for p in paras:
            if p.startswith("Return to Corpus Hermeticum"):
                break
            m = re.match(r"(\d+)\.\s+(.*)", p)
            if m:
                units.append({"n": int(m.group(1)),
                              "text": m.group(2).strip()})
            elif units:
                units[-1]["text"] += " " + p
            # paras before section 1 are gnosis.org editorial notes
        # tractate XII is one paragraph with inline section numbers
        split_units = []
        for u in units:
            text, expect = u["text"], u["n"] + 1
            while True:
                m = re.search(rf"(?<=[.!?\"'])\s{expect}\.\s+(?=[A-Z\"'])",
                              text)
                if not m:
                    break
                split_units.append({"n": expect - 1,
                                    "text": text[:m.start()].strip()})
                text = text[m.end():]
                expect += 1
            split_units.append({"n": expect - 1, "text": text.strip()})
        units = split_units
        assert [u["n"] for u in units] == list(range(1, len(units) + 1)), \
            f"Hermetica tractate {n} section sequence: " \
            f"{[u['n'] for u in units]}"
        books.append({"name": title,
                      "chapters": [{"n": 1, "units": units}]})
    write({
        "id": "corpus-hermeticum-mead",
        "title": "Corpus Hermeticum",
        "tradition": "Hermeticism",
        "translator": "G. R. S. Mead, Thrice-Greatest Hermes (1906)",
        "year": 1906,
        "license": "Public domain",
        "source": {
            "name": "Thrice-Greatest Hermes vol. II, text via the "
                    "Gnostic Society Library",
            "url": "http://www.gnosis.org/library/hermet.htm",
        },
        "description": "Thirteen Hermetic sermons (tractates I-XIII) "
                       "attributed to Hermes Trismegistus, in G. R. S. "
                       "Mead's 1906 translation. The later tractates "
                       "and the Asclepius are not included.",
        "unitLabel": "section",
        "books": books,
    })


# ---------------------------------------------------------------- Poetic Edda
def build_poetic_edda(RAW, write):
    text = open(os.path.join(RAW, "poetic-edda-bellows-73533.txt"),
                encoding="utf-8", errors="ignore").read()
    lines = text.splitlines()
    starts = []
    for i, line in enumerate(lines):
        if line.strip() == "INTRODUCTORY NOTE":
            heads = [lines[j].strip() for j in range(i - 6, i)
                     if lines[j].strip()]
            starts.append((heads[0], heads[1], i))
    assert len(starts) == 35, len(starts)
    books = []
    for k, (title, subtitle, i) in enumerate(starts):
        end = starts[k + 1][2] - 6 if k + 1 < len(starts) else len(lines)
        seg = "\n".join(lines[i:end])
        seg = re.split(r"(?m)^NOTES?\s*$", seg)[0]
        seg = seg.split("*** END OF")[0]
        # Bellows' introductory note ends at the first run of 5+ blank
        # lines; everything after it is the lay (verse + Codex prose).
        parts = re.split(r"\n(?:[ \t]*\n){5,}", seg)
        assert len(parts) >= 2, title
        poem = "\n\n".join(parts[1:])
        paras = [p.strip() for p in re.split(r"\n\s*\n", poem.strip())
                 if p.strip()]
        units, pending = [], ""
        for p in paras:
            m = re.match(r"(\d+)\.\s+(.*)", p, re.S)
            body = clean_ws((m.group(2) if m else p)
                            .replace("   |   ", " / "))
            body = re.sub(r"\s*/\s*$", "", body)
            if m:
                if pending:
                    body = pending + " " + body
                    pending = ""
                units.append({"n": int(m.group(1)), "text": body})
            elif len(body) < 70 and (body.endswith(":")
                                     or body.isupper()
                                     or re.match(r"^\(?[IVX]+\)?$", body)):
                # speaker heading / sub-poem heading: belongs with the
                # stanza that follows
                pending = (pending + " " + body).strip()
            elif units:
                units[-1]["text"] += " " + body
            else:
                units.append({"n": 0, "text": body})  # prose preface
        if pending:
            assert units, title
            units[-1]["text"] += " " + pending
        nums = [u["n"] for u in units if u["n"] > 0]
        assert nums == list(range(1, len(nums) + 1)), (title, nums[:20])
        assert units and all(u["text"] for u in units), title
        def smart(t):
            t = t.title().replace("’S", "’s")
            return re.sub(r"\b(Of|The|And|A|An)\b",
                          lambda m: m.group(1).lower(), t)
        name = smart(title)
        sub = smart(subtitle)
        sub = sub[0].upper() + sub[1:]
        books.append({
            "name": f"{name} ({sub})",
            "section": "Lays of the Gods" if k < 14 else "Lays of the Heroes",
            "chapters": [{"n": 1, "units": units}],
        })
    write({
        "id": "poetic-edda-bellows",
        "title": "Poetic Edda",
        "tradition": "Norse",
        "translator": "Henry Adams Bellows (1923)",
        "year": 1923,
        "license": "Public domain",
        "source": {
            "name": "The Poetic Edda, Project Gutenberg #73533",
            "url": "https://www.gutenberg.org/ebooks/73533",
        },
        "description": "The Old Norse lays of gods and heroes from the "
                       "Codex Regius, complete in Henry Adams Bellows' "
                       "1923 verse translation: 14 lays of the gods and "
                       "21 of the heroes, prose interludes included. "
                       "Bellows spells Hávamál 'Hovamol' and Völuspá "
                       "'Voluspo'.",
        "unitLabel": "stanza",
        "books": books,
    })


# ---------------------------------------------------------------- Japji Sahib
def _clean_wikitext(text):
    text = re.sub(r"<noinclude>.*?</noinclude>", "", text, flags=re.S)
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)
    # templates: keep last argument of center/c/sc/larger block etc.
    for _ in range(6):
        new = re.sub(r"\{\{[^{}|]*(?:\|([^{}]*))?\}\}",
                     lambda m: (m.group(1).split("|")[-1]
                                if m.group(1) else ""), text)
        if new == text:
            break
        text = new
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)
    text = text.replace("'''", "").replace("''", "")
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    return html.unescape(text)


def build_japji(RAW, write):
    raw = json.load(open(os.path.join(RAW, "japji-wikisource-pages.json"),
                         encoding="utf-8"))
    pages = {}
    for p in raw["query"]["pages"]:
        n = int(p["title"].rsplit("/", 1)[1])
        pages[n] = p["revisions"][0]["slots"]["main"]["content"]
    assert sorted(pages) == list(range(291, 314)), sorted(pages)
    text = _clean_wikitext("\n".join(pages[n] for n in sorted(pages)))
    # stanza markers: roman numeral alone on a line, then SLOK
    marker = re.compile(r"(?m)^\s*(XXXVIII|XXXVII|XXXVI|XXXV|XXXIV|"
                        r"XXXIII|XXXII|XXXI|XXX|XXIX|XXVIII|XXVII|XXVI|"
                        r"XXV|XXIV|XXIII|XXII|XXI|XX|XIX|XVIII|XVII|XVI|"
                        r"XV|XIV|XIII|XII|XI|X|IX|VIII|VII|VI|V|IV|III|"
                        r"II|I|SLOK)\s*$")
    marks = list(marker.finditer(text))
    labels = [m.group(1) for m in marks]
    assert labels[-1] == "SLOK" and \
        [roman(x) for x in labels[:-1]] == list(range(1, 39)), labels
    chapters = []
    # Mul Mantar + opening slok precede pauri I
    pre = text[:marks[0].start()]
    pre = pre[pre.index("There is but one God"):]
    pre = clean_ws(pre).replace("Repeat His Name The",
                                "Repeat His Name. The")
    assert pre.startswith("There is but one God"), pre[:80]
    chapters.append({"n": 0, "units": [{"n": 0, "text": pre}]})
    for i, mark in enumerate(marks):
        seg = text[mark.end():marks[i + 1].start()
                   if i + 1 < len(marks) else len(text)]
        body = clean_ws(seg)
        body = re.sub(r"\s+\d+\s*$", "", body)  # stray footnote no.
        assert body, f"Japji {labels[i]} empty"
        n = 39 if labels[i] == "SLOK" else roman(labels[i])
        chapters.append({"n": n, "units": [{"n": n, "text": body}]})
    write({
        "id": "japji-sahib-macauliffe",
        "title": "Japji Sahib",
        "tradition": "Sikhism",
        "translator": "Max Arthur Macauliffe, The Sikh Religion (1909)",
        "year": 1909,
        "license": "Public domain",
        "source": {
            "name": "The Sikh Religion vol. I, via Wikisource",
            "url": "https://en.wikisource.org/wiki/"
                   "The_Sikh_Religion/Volume_1/Japji",
        },
        "description": "Guru Nanak's morning prayer opening the Guru "
                       "Granth Sahib: the Mul Mantar (chapter 0), 38 "
                       "pauris, and the closing slok (chapter 39), in "
                       "Macauliffe's 1909 translation.",
        "unitLabel": "pauri",
        "books": [{"name": "Japji Sahib", "chapters": chapters}],
    })


# ---------------------------------------------------------------- Uttaradhyayana
def build_uttaradhyayana(RAW, write):
    raw = open(os.path.join(RAW, "uttaradhyayana-theosophylib.html"),
               encoding="utf-8", errors="ignore").read()
    heads = list(re.finditer(r"<h4[^>]*>(.*?)</h4>", raw, re.S | re.I))
    # heads[0]=Contents, [1]=Introduction, [2:38]=lectures, [38]=Notes
    assert len(heads) >= 39, len(heads)
    books = []
    for k in range(36):
        title = clean_ws(html.unescape(
            re.sub(r"<[^>]+>", " ", heads[k + 2].group(1))))
        title = re.sub(r"\s+1$", "", title)          # footnote marker
        title = re.sub(r": 1 ", ": ", title)
        seg = raw[heads[k + 2].end():heads[k + 3].start()]
        seg = re.sub(r"<sup>.*?</sup>", "", seg, flags=re.S)
        seg = re.sub(r"<a[^>]*>.*?</a>", "", seg, flags=re.S)
        text = clean_ws(html.unescape(re.sub(r"<[^>]+>", " ", seg)))
        # verses end with a parenthesised number (sometimes a pair);
        # accept only increasing markers (internal lists reuse small
        # numbers and stay in the text). Unit n = first verse covered.
        units, pos, prev_end = [], 0, 0
        for m in re.finditer(r"\((\d+)(?:\s*,\s*(\d+))?\)", text):
            end_n = int(m.group(2) or m.group(1))
            if end_n <= prev_end or end_n > prev_end + 20:
                continue
            body = text[pos:m.start()].strip()
            if body:
                units.append({"n": prev_end + 1, "text": body})
            prev_end, pos = end_n, m.end()
        tail = text[pos:].strip()
        if tail:
            assert units, f"Uttaradhyayana lecture {k + 1} no verses"
            units[-1]["text"] += " " + tail
        assert units and all(u["text"] for u in units), k + 1
        books.append({"name": title,
                      "chapters": [{"n": 1, "units": units}]})
    write({
        "id": "uttaradhyayana-jacobi",
        "title": "Uttaradhyayana Sutra",
        "tradition": "Jainism",
        "translator": "Hermann Jacobi (1895)",
        "year": 1895,
        "license": "Public domain",
        "source": {
            "name": "Sacred Books of the East vol. 45, transcription "
                    "via theosophylib.com",
            "url": "https://theosophylib.com/hgj/uttaradhyayana-sutra/",
        },
        "description": "Thirty-six lectures of Jain monastic teaching "
                       "from the Svetambara canon, in Hermann Jacobi's "
                       "1895 translation. Where Jacobi groups verses, "
                       "one unit covers the group, numbered by its "
                       "first verse.",
        "unitLabel": "verse",
        "books": books,
    })


# ---------------------------------------------------------------- Gathas (Mills)
# (Yasna chapter, heading label in source order, Gatha book)
_GATHAS = [
    (29, "YASNA XXIX.", "Ahunavaiti Gatha (Yasna 28-34)"),
    (28, "YASNA XXVIII.", "Ahunavaiti Gatha (Yasna 28-34)"),
    (30, "YASNA XXX.", "Ahunavaiti Gatha (Yasna 28-34)"),
    (31, "YASNA XXXI.", "Ahunavaiti Gatha (Yasna 28-34)"),
    (32, "YASNA XXXII.", "Ahunavaiti Gatha (Yasna 28-34)"),
    (33, "YASNA XXXIII.", "Ahunavaiti Gatha (Yasna 28-34)"),
    (34, "YASNA XXXIV.", "Ahunavaiti Gatha (Yasna 28-34)"),
    (43, "YASNA XLIII.", "Ushtavaiti Gatha (Yasna 43-46)"),
    (44, "YASNA XLIV.", "Ushtavaiti Gatha (Yasna 43-46)"),
    (45, "YASNA XLV.", "Ushtavaiti Gatha (Yasna 43-46)"),
    (46, "YASNA XLVI.", "Ushtavaiti Gatha (Yasna 43-46)"),
    (47, "YASNA XLVII.", "Spentamainyu Gatha (Yasna 47-50)"),
    (48, "YASNA XLVIII.", "Spentamainyu Gatha (Yasna 47-50)"),
    (49, "YASNA XLIX.", "Spentamainyu Gatha (Yasna 47-50)"),
    (50, "YASNA XLIX, 12-L.", "Spentamainyu Gatha (Yasna 47-50)"),
    (51, "YASNA LI.", "Vohu Khshathra Gatha (Yasna 51)"),
    (53, "THE GÂTHA(Â) VAHI", "Vahishtoishti Gatha (Yasna 53)"),
]


def build_gathas(RAW, write):
    raw = open(os.path.join(RAW, "gathas-mills-sbe31.html"),
               encoding="utf-8", errors="ignore").read()
    heads = [(m.start(), clean_ws(html.unescape(
        re.sub(r"<[^>]+>", " ", m.group(2)))))
        for m in re.finditer(r"<(h[234])[^>]*>(.*?)</\1>", raw, re.S | re.I)]
    chapters_by_book = {}
    for chapter_n, label, book_name in _GATHAS:
        pos = next(p for p, t in heads if t.startswith(label))
        ends = [p for p, t in heads if p > pos and
                (t.startswith("YASNA") or t.startswith("THE GÂTHA")
                 or t.startswith("THE YASNA"))]
        seg = raw[pos:min(ends) if ends else len(raw)]
        m = re.search(r"Translation\.</p>", seg)
        assert m, label
        paras = html_paras(seg[m.end():])
        units, pending = [], ""
        for p in paras:
            if re.match(r"^\d+:\d+\s", p):
                break  # footnotes
            p = (p.replace("Zarathu s tra", "Zarathustra")
                   .replace("Frashao s tra", "Frashaostra")
                   .replace("Vî s tâspa", "Vîstâspa")
                   .replace("Haê k a t", "Haêkat"))
            if len(p) < 45 and (p.endswith(".") or p.endswith(".)")) \
                    and not re.search(r"[,;:!?]", p[:-1]):
                pending = (pending + " " + p).strip()  # speaker label
                continue
            if pending:
                p = pending + " " + p
                pending = ""
            units.append({"n": len(units) + 1, "text": p})
        assert units, label
        chapters_by_book.setdefault(book_name, []).append(
            {"n": chapter_n, "units": units})
    books = []
    for book_name, chapters in chapters_by_book.items():
        chapters.sort(key=lambda c: c["n"])  # standard Yasna order
        books.append({"name": book_name, "chapters": chapters})
    assert sum(len(b["chapters"]) for b in books) == 17
    write({
        "id": "gathas-mills",
        "title": "The Gathas",
        "tradition": "Zoroastrianism",
        "translator": "L. H. Mills (1887)",
        "year": 1887,
        "license": "Public domain",
        "source": {
            "name": "The Zend-Avesta Part III, Sacred Books of the "
                    "East vol. 31 (sacred-texts.com transcription)",
            "url": "https://archive.sacred-texts.com/zor/sbe31/index.htm",
        },
        "description": "The seventeen Gathic hymns of Zarathustra "
                       "(Yasna 28-34, 43-51, 53) in L. H. Mills' 1887 "
                       "translation, in standard Yasna order (Mills "
                       "prints Yasna 29 first). Units are Mills' "
                       "paragraphs, which sometimes cover two verses.",
        "unitLabel": "paragraph",
        "books": books,
    })


BUILDERS = [build_enchiridion, build_hermetica, build_poetic_edda,
            build_japji, build_uttaradhyayana, build_gathas]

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
    # 0.4 shelf: (builder, raw files) with RAW-root-relative paths;
    # gnostic builders take the raw root, the rest their group dir.
    (lambda: build_gospel_of_mary(RAW, write), ["gnostic/mary-mattison.html"]),
    (lambda: build_gospel_of_truth(RAW, write), ["gnostic/truth-mattison.html"]),
    (lambda: build_gospel_of_philip(RAW, write), ["gnostic/philip-mattison.html"]),
    (lambda: build_gospel_of_judas(RAW, write), ["gnostic/judas-mattison.html"]),
    (lambda: build_hypostasis_of_the_archons(RAW, write), ["gnostic/hypostasis-zinner.html"]),
    (lambda: build_on_the_origin_of_the_world(RAW, write), ["gnostic/origin-world-zinner.html"]),
    (lambda: build_thunder_perfect_mind(RAW, write), ["gnostic/thunder-zinner.html"]),
    (lambda: build_dialogue_of_the_savior(RAW, write), ["gnostic/dialogue-savior-zinner.html"]),
    (lambda: build_gospel_of_the_egyptians(RAW, write), ["gnostic/egyptians-zinner.html"]),
    (lambda: build_apocryphon_of_john(RAW, write), ["gnostic/apocryphon-john-zinner.json"]),
    (lambda: build_book_of_jubilees(RAW, write), ["gnostic/jubilees-charles1913-ericlevy.html"]),
    (lambda: build_upanishads(os.path.join(RAW, "hindu"), write), ["hindu/upanishads-muller-mirror"]),
    (lambda: build_gita_govinda(os.path.join(RAW, "hindu"), write), ["hindu/indian-poetry-arnold-25965.txt"]),
    (lambda: build_harivamsha(os.path.join(RAW, "hindu"), write), ["hindu/harivamsha-dutt-61937.txt"]),
    (lambda: build_vishnu_purana(os.path.join(RAW, "hindu"), write), ["hindu/vishnupuranam-dutt-66208.txt"]),
    (lambda: build_sutta_nipata(os.path.join(RAW, "buddhist"), write), ["buddhist/sutta-nipata-fausboll-obo.htm"]),
    (lambda: build_diamond_heart_sutras(os.path.join(RAW, "buddhist"), write), ["buddhist/diamond-sutra-ishwar.txt"]),
    (lambda: build_lotus_sutra(os.path.join(RAW, "buddhist"), write), ["buddhist/lotus-kern-godisfree.jsonl"]),
    (lambda: build_jataka_book1(os.path.join(RAW, "buddhist"), write), ["buddhist/jataka-vol1-chalmers-sirimangalo.htm"]),
    (lambda: build_milinda_panha(os.path.join(RAW, "buddhist"), write), ["buddhist/milinda-buddhadust"]),
    (lambda: build_enchiridion(os.path.join(RAW, "other"), write), ["other/enchiridion-long-10661.txt"]),
    (lambda: build_hermetica(os.path.join(RAW, "other"), write), ["other/hermetica-gnosis"]),
    (lambda: build_poetic_edda(os.path.join(RAW, "other"), write), ["other/poetic-edda-bellows-73533.txt"]),
    (lambda: build_japji(os.path.join(RAW, "other"), write), ["other/japji-wikisource-pages.json"]),
    (lambda: build_uttaradhyayana(os.path.join(RAW, "other"), write), ["other/uttaradhyayana-theosophylib.html"]),
    (lambda: build_gathas(os.path.join(RAW, "other"), write), ["other/gathas-mills-sbe31.html"]),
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
