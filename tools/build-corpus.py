#!/usr/bin/env python3
"""Build spirit corpus JSON files from public-domain sources.

Sources (all public domain):
  - KJV: scrollmapper/bible_databases KJV.json (King James Version, 1769 text)
  - WEB: HelloAO Bible API eng_web (World English Bible Classic, via eBible.org)
  - Tao Te Ching: James Legge 1891 (Sacred Books of the East vol. 39),
    local plain-text copy from Wikisource

Usage: python3 tools/build-corpus.py <raw-dir>
  <raw-dir> contains kjv.json, web-helloao.json, tao-teh-king-legge-1891.txt
Output: corpus/<id>.json in the spirit corpus format (see AGENTS.md).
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
    d = json.load(open(os.path.join(RAW, "kjv.json"), encoding="utf-8"))
    books = []
    for b in d["books"]:
        chapters = [
            {"n": c["chapter"],
             "units": [{"n": v["verse"], "text": v["text"].strip()}
                       for v in c["verses"]]}
            for c in b["chapters"]
        ]
        books.append({"name": b["name"], "chapters": chapters})
    write({
        "id": "kjv",
        "title": "King James Bible",
        "tradition": "Christianity",
        "translator": "King James Version (1769 text)",
        "year": 1611,
        "license": "Public domain (United States)",
        "source": {
            "name": "scrollmapper/bible_databases",
            "url": "https://github.com/scrollmapper/bible_databases",
        },
        "description": "The Authorized Version, first published 1611; "
                       "this is the standard 1769 text.",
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
    d = json.load(open(os.path.join(RAW, "web-helloao.json"), encoding="utf-8"))
    books = []
    for b in sorted(d["books"], key=lambda x: x["order"]):
        if b["order"] > 66:  # canonical 66 only for v0.1
            continue
        chapters = []
        for ch in b["chapters"]:
            units = [
                {"n": item["number"], "text": web_verse_text(item["content"])}
                for item in ch["chapter"]["content"]
                if item.get("type") == "verse"
            ]
            chapters.append({"n": ch["chapter"]["number"], "units": units})
        books.append({"name": b["name"], "chapters": chapters})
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
                       "Version, dedicated to the public domain by its makers.",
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


if __name__ == "__main__":
    build_kjv()
    build_web()
    build_tao()
