#!/usr/bin/env python3
"""
Fetch primary-language Pentateuch texts from Sefaria API:
- Masoretic Text (Hebrew): Genesis..Deuteronomy
- Targum Onkelos (Aramaic): Genesis..Deuteronomy
- Targum Pseudo-Jonathan (Sefaria title: "Targum Jonathan on <Book>", Aramaic): Genesis..Deuteronomy
- Targum Jerusalem / Fragment Targum (Aramaic): Genesis..Deuteronomy
- Pirkei DeRabbi Eliezer (Hebrew): Chapters 1..54

Saves raw JSON files under data/raw/ with version provenance metadata.
"""
import json
import os
import time
import urllib.parse
import requests

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
os.makedirs(OUT_DIR, exist_ok=True)

BOOKS = ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]
SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "ancient-jewish-philology-research/1.0"})


def fetch_sefaria_v3(ref: str, retries: int = 3) -> dict:
    encoded = urllib.parse.quote(ref, safe="")
    url = f"https://www.sefaria.org/api/v3/texts/{encoded}?version=source"
    for attempt in range(retries):
        try:
            r = SESSION.get(url, timeout=30)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {ref}")


def extract_book_verses(data: dict) -> tuple[list[list[str]], dict]:
    versions = data.get("versions", [])
    if not versions:
        return [], {}
    v = versions[0]
    meta = {
        "versionTitle": v.get("versionTitle"),
        "versionSource": v.get("versionSource"),
        "license": v.get("license"),
        "language": v.get("language"),
        "actualLanguage": v.get("actualLanguage"),
    }
    text = v.get("text", [])
    return text, meta


def main():
    corpus = {
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sources": {},
        "books": {},
    }

    for book in BOOKS:
        print(f"Fetching {book}...", flush=True)
        mt_raw = fetch_sefaria_v3(book)
        onk_raw = fetch_sefaria_v3(f"Onkelos {book}")
        psj_raw = fetch_sefaria_v3(f"Targum Jonathan on {book}")
        ft_raw = fetch_sefaria_v3(f"Targum Jerusalem, {book}")

        mt_text, mt_meta = extract_book_verses(mt_raw)
        onk_text, onk_meta = extract_book_verses(onk_raw)
        psj_text, psj_meta = extract_book_verses(psj_raw)
        ft_text, ft_meta = extract_book_verses(ft_raw)

        corpus["sources"][book] = {
            "mt": mt_meta,
            "onkelos": onk_meta,
            "pseudo_jonathan": psj_meta,
            "fragment_targum": ft_meta,
        }
        corpus["books"][book] = {
            "mt": mt_text,
            "onkelos": onk_text,
            "pseudo_jonathan": psj_text,
            "fragment_targum": ft_text,
        }
        print(
            f"  chapters: MT={len(mt_text)}, Onkelos={len(onk_text)}, "
            f"TgPsJ={len(psj_text)}, FragTarg={len(ft_text)}",
            flush=True,
        )
        time.sleep(0.3)

    out_path = os.path.join(OUT_DIR, "pentateuch_targums.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)
    print(f"Saved {out_path}")

    # Also fetch Pirkei DeRabbi Eliezer (Hebrew) for direct lexical/source alignment
    print("Fetching Pirkei DeRabbi Eliezer...", flush=True)
    pre_raw = fetch_sefaria_v3("Pirkei DeRabbi Eliezer")
    pre_text, pre_meta = extract_book_verses(pre_raw)
    pre_path = os.path.join(OUT_DIR, "pirkei_derabbi_eliezer.json")
    with open(pre_path, "w", encoding="utf-8") as f:
        json.dump({"meta": pre_meta, "chapters": pre_text}, f, ensure_ascii=False, indent=2)
    print(f"Saved {pre_path} (chapters={len(pre_text)})")


if __name__ == "__main__":
    main()
