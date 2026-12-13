#!/usr/bin/env python3
"""
Fast Grok headless blind classification on the 80-verse Unique TgPsJ sample.
Strips Hebrew/Aramaic nikud & cantillation marks (cuts tokenizer length ~70%),
uses 5-verse batches across 8 parallel workers, and caches per-ref so completed
results are always preserved.
"""
import concurrent.futures
import glob
import json
import os
import re
import subprocess
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLIND_PATH = os.path.join(ROOT, "data", "processed", "test1b_blinded_80.json")
GROK_OUT = os.path.join(ROOT, "data", "processed", "test1b_grok_blind.json")
CACHE_DIR = os.path.join(ROOT, "data", "processed", "grok_batches")
os.makedirs(CACHE_DIR, exist_ok=True)

HTML_RE = re.compile(r"<[^>]+>|&nbsp;")

SYSTEM_PROMPT = """Specialist in Targumic Aramaic, Second Temple Judaism, and Rabbinic Midrash.
Classify the earliest attested historical source layer of the SPECIFIC EXPANSION CONTENT in each Targum Pseudo-Jonathan (TgPsJ) verse below (ignore Aramaic dialect; classify strictly by content parallel):

- EARLY_2T_TANNAITIC: Attested in Second Temple works (Jubilees, 1 Enoch, Philo, Josephus, Qumran, Ben Sira, Testaments of 12 Patriarchs, LAB) OR Tannaitic works (Mishnah, Tosefta, Mekhilta, Sifra, Sifrei, Seder Olam).
- CLASSICAL_AMORAIC: Attested in Classical Amoraic literature (Bereshit/Vayikra/Eikhah Rabbah, PRK, Yerushalmi, Bavli) with NO Second Temple or Tannaitic parallel.
- LATE_PRE_GEONIC: Specifically parallels Pirkei DeRabbi Eliezer (8th-9th c.), Midrash Tanchuma, post-Islamic/Byzantine details (e.g. Adisha/Fatima, Constantinople), or late Geonic/medieval elaborations absent from classical Amoraic texts.
- UNIQUE_OR_UNCERTAIN: Unique to TgPsJ or cannot be securely anchored to a named primary source.

Conservative & falsifiable: never hallucinate citations; if unsure choose UNIQUE_OR_UNCERTAIN.
Output ONLY a valid JSON array (no markdown fences):
[{"ref": "...", "label": "...", "earliest_parallel": "citation or none", "confidence": "high|moderate|low", "rationale": "1 short sentence"}]
"""


def strip_nikud(s: str) -> str:
    s = HTML_RE.sub(" ", s or "")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not (0x0591 <= ord(ch) <= 0x05C7))
    return re.sub(r"\s+", " ", s).strip()


def load_existing_cache() -> dict[str, dict]:
    done = {}
    for p in glob.glob(os.path.join(CACHE_DIR, "*.json")):
        try:
            arr = json.load(open(p, "r", encoding="utf-8"))
            if isinstance(arr, list):
                for x in arr:
                    if isinstance(x, dict) and "ref" in x and "label" in x:
                        done[x["ref"]] = x
        except Exception:
            pass
    return done


def run_batch(bidx: int, batch: list[dict]) -> list[dict]:
    compact = [{"ref": x["ref"], "psj": strip_nikud(x["psj_aramaic"])[:650]} for x in batch]
    prompt = SYSTEM_PROMPT + "\n\nVERSES:\n" + json.dumps(compact, ensure_ascii=False)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        tf.write(prompt)
        pf = tf.name
    try:
        cmd = [
            "/Users/arthur/.local/bin/grok",
            "--no-memory",
            "--disable-web-search",
            "--tools",
            "",
            "--reasoning-effort",
            "low",
            "--prompt-file",
            pf,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        if res.returncode != 0:
            raise RuntimeError(f"Grok subbatch {bidx} rc={res.returncode}: {res.stderr[:300]}")
        m = re.search(r"\[\s*\{.*\}\s*\]", res.stdout, re.S)
        if not m:
            raise ValueError(f"No JSON array in subbatch {bidx}: {res.stdout[:400]}")
        parsed = json.loads(m.group(0))
        with open(os.path.join(CACHE_DIR, f"fast_{bidx:02d}.json"), "w", encoding="utf-8") as f:
            json.dump(parsed, f, ensure_ascii=False, indent=2)
        print(f"Grok fast batch {bidx:02d} done ({len(parsed)} items)", flush=True)
        return parsed
    finally:
        if os.path.exists(pf):
            os.unlink(pf)


def main():
    blinded = json.load(open(BLIND_PATH, "r", encoding="utf-8"))
    done = load_existing_cache()
    remaining = [x for x in blinded if x["ref"] not in done]
    print(f"Cached: {len(done)} | Remaining: {len(remaining)}", flush=True)

    batches = [remaining[i:i + 4] for i in range(0, len(remaining), 4)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_batch, idx + 100, b) for idx, b in enumerate(batches)]
        for fut in futs:
            for item in fut.result():
                done[item["ref"]] = item

    ordered = [done[x["ref"]] for x in blinded if x["ref"] in done]
    with open(GROK_OUT, "w", encoding="utf-8") as f:
        json.dump(ordered, f, ensure_ascii=False, indent=2)
    print(f"Saved {len(ordered)}/80 Grok blind classifications to {GROK_OUT}", flush=True)


if __name__ == "__main__":
    main()
