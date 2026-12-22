#!/usr/bin/env python3
"""Check that index.html, index.ja.html and llms.txt state the same facts.

Run from anywhere: python3 .github/scripts/check_facts.py
Standard library only. Exits 1 if any two places disagree, or if a place can
no longer be found (for example after a rewording; update its pattern below).
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
EN, JA, LLMS = "index.html", "index.ja.html", "llms.txt"
NUM = r"(\d[\d,]*)"

META = {
    "meta description": r'<meta name="description" content="[^"]*?',
    "og:description": r'<meta property="og:description" content="[^"]*?',
    "twitter:description": r'<meta name="twitter:description" content="[^"]*?',
}


def metric(label):
    return rf'<span class="metric-number">{NUM}\+?</span>\s*<span class="metric-label">{label}</span>'


def in_meta(pattern, names=tuple(META)):
    return [(name, META[name] + pattern) for name in names]


# fact -> file -> [(place, pattern capturing the number)]
STATED = {
    "citations": {
        EN: in_meta(rf"{NUM}\+? citations", ["meta description"])
        + [("Impact section", metric("Citations"))],
        JA: in_meta(rf"被引用数{NUM}", ["meta description"])
        + [("Impact section", metric("被引用数"))],
        LLMS: [("summary", rf"{NUM}\+? citations")],
    },
    "h-index": {
        EN: in_meta(rf"h-index {NUM}") + [("Impact section", metric("h-index"))],
        JA: in_meta(rf"h-index {NUM}") + [("Impact section", metric("h-index"))],
        LLMS: [("summary", rf"h-index of {NUM}")],
    },
    "publications": {
        EN: in_meta(rf"\b{NUM} publications")
        + [
            ("Impact section", metric("Publications")),
            ("publications intro", rf"highlights from {NUM} articles"),
            ("full list heading", rf"<summary>View all {NUM} publications"),
        ],
        JA: in_meta(rf"論文{NUM}本")
        + [
            ("Impact section", metric("論文")),
            ("publications intro", rf"{NUM}本の論文（"),
            ("full list heading", rf"<summary>全{NUM}本の論文"),
        ],
        LLMS: [("summary", rf"\b{NUM} publications")],
    },
    "publications published or accepted": {
        EN: [("publications intro", rf"{NUM} published or accepted")],
        JA: [("publications intro", rf"{NUM}本出版済")],
    },
    "publications under review": {
        EN: [("publications intro", rf"{NUM} under review")],
        JA: [("publications intro", rf"{NUM}本審査中")],
    },
    "publications with a DOI": {
        EN: [("JSON-LD numberOfItems", rf'"numberOfItems": {NUM}')],
        JA: [("JSON-LD numberOfItems", rf'"numberOfItems": {NUM}')],
        LLMS: [("Optional section", rf"{NUM} with DOIs")],
    },
    "patent families": {
        EN: in_meta(rf"\b{NUM} patent(?:s| families)")
        + [
            ("Impact section", metric("Patent(?:s| Families)")),
            ("patents intro", rf"portfolio of {NUM} patent families"),
        ],
        JA: in_meta(rf"特許(?:ファミリー)?{NUM}件")
        + [
            ("Impact section", metric("特許(?:ファミリー)?")),
            ("patents intro", rf"{NUM}件の特許ファミリー"),
        ],
        LLMS: [("summary", rf"\b{NUM} patent families")],
    },
    "granted patents": {
        EN: [("patents intro", rf"{NUM} granted patents")],
        JA: [("patents intro", rf"登録済み{NUM}件")],
    },
}

# fact -> [(place, scope to search or None for the whole page, pattern to count)]
PUB_LIST = r'<ol class="pub-list"[^>]*>(.*?)</ol>'
COUNTED = {
    "publications": [("entries in full list", PUB_LIST, r"<li\b")],
    "publications under review": [
        ("Submitted badges in full list", PUB_LIST, r'class="badge badge-submitted"')
    ],
    "publications with a DOI": [
        ("DOI links in full list", PUB_LIST, r'class="doi-link"'),
        ("JSON-LD articles", None, r'"@type": "ScholarlyArticle"'),
    ],
    "granted patents": [("Granted badges", None, r'class="badge badge-granted"')],
}


def main():
    text = {f: (ROOT / f).read_text(encoding="utf-8") for f in (EN, JA, LLMS)}
    failed = False
    for fact, files in STATED.items():
        found = []  # (value, file, place); value None means not found
        for file, places in files.items():
            for place, pattern in places:
                hits = re.findall(pattern, text[file])
                values = [int(h.replace(",", "")) for h in hits] or [None]
                found += [(v, file, place) for v in values]
        for file in (EN, JA):
            for place, scope, pattern in COUNTED.get(fact, []):
                area = text[file]
                if scope:
                    match = re.search(scope, area, re.S)
                    area = match.group(1) if match else None
                value = None if area is None else len(re.findall(pattern, area))
                found.append((value, file, place))

        values = {v for v, _, _ in found}
        if len(values) == 1 and None not in values:
            print(f"ok    {fact}: {values.pop():,} ({len(found)} places)")
            continue
        failed = True
        print(f"FAIL  {fact}:")
        for value, file, place in found:
            shown = "not found" if value is None else f"{value:,}"
            print(f"        {shown:>9}  {file}, {place}")

    if failed:
        print("\nThe pages disagree. Make the numbers match, or update the patterns in")
        print(".github/scripts/check_facts.py if the wording changed on purpose.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
