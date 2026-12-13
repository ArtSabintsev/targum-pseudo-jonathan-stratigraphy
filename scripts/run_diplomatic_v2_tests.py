#!/usr/bin/env python3
"""
Step 3 (Study 1): Deterministic 5-Witness Diplomatic Ladder + Zero-LLM Tannaitic-vs-PRE
Content Alignment across all 529 True Unique TgPsJ (S2) verses.

1. Saves the full 5-Witness Diplomatic Manuscript Ladder (Cairo Genizah MSS, Fragment
   Targums P/V/N, Vatican MS Neofiti 1, BL Add. 27031 TgPsJ-S1, BL Add. 27031 TgPsJ-S2)
   with exact Core LJLA and Core JPA statistics + permutation & Mann-Whitney p-values.
2. Fetches full primary Hebrew Tannaitic Midrashim from Sefaria API (Mekhilta DeRabbi
   Yishmael, Sifrei Bamidbar, Sifrei Devarim) and compares against Hebrew Pirkei DeRabbi
   Eliezer (already cached).
3. Aligns all 529 diplomatic S2_true_unique_tgpsj verses via character 4-5gram TF-IDF
   cosine similarity against Tannaitic Hebrew vs PRE Hebrew (100% zero-LLM!) and tests
   Core LJLA & Core JPA across Tannaitic-aligned S2 vs PRE-aligned S2 vs Neofiti/S1.
4. Re-evaluates the blinded dual-model (Gemini + Grok) Test 1B on diplomatic Core LJLA
   and Core JPA metrics strictly inside Neofiti-purified S2_true_unique_tgpsj.
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
from collections import defaultdict

import numpy as np
import requests
from scipy import stats
from sklearn.feature_extraction.text import TfidfVectorizer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_diplomatic_etcbc import load_witness_group, lexeme_residual, perm_test

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, "data", "raw")
OUT_DIR = os.path.join(ROOT, "data", "processed")

# Strictly validated Core LJLA vs Core JPA CAL lexeme sets (zero Palestinian-shared false positives!)
CORE_LJLA = {"MVWL", ">MVWL", "<JLWJ", ">PJLW", "TRJ<SR", "TRJSR"}  # + bigram MN JD (מן יד)
CORE_JPA = {">RWM", "XMJ", "KDW", "KDWN", "HLJN", "QWMJ", ">RW"}

HTML_RE = re.compile(r"<[^>]+>")
NON_HEB_RE = re.compile(r"[^\u05D0-\u05EA\s]+")
WS_RE = re.compile(r"\s+")


def strip_heb(s: str) -> str:
    s = HTML_RE.sub(" ", s or "")
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not (0x0591 <= ord(c) <= 0x05C7))
    s = NON_HEB_RE.sub(" ", s)
    return WS_RE.sub(" ", s).strip()


def core_rates(words: list[dict]) -> tuple[float, float, int, int]:
    n = max(len(words), 1)
    lseq = [w["lex0"] for w in words]
    lj = sum(1 for w in words if w["lex0"] in CORE_LJLA and not (w["lex0"] == "<JLWJ" and w["sp"] != "prep"))
    lj += sum(1 for i in range(len(lseq) - 1) if lseq[i] == "MN" and lseq[i + 1] == "JD")
    jp = sum(1 for w in words if w["lex0"] in CORE_JPA)
    return 100.0 * lj / n, 100.0 * jp / n, lj, jp


def fetch_tannaitic_hebrew() -> list[tuple[str, str]]:
    cache_path = os.path.join(RAW_DIR, "tannaitic_hebrew_sefaria.json")
    if os.path.exists(cache_path):
        return json.load(open(cache_path, "r", encoding="utf-8"))

    sess = requests.Session()
    sess.headers.update({"User-Agent": "ancient-jewish-philology-research/2.0"})
    refs = ["Sifrei Devarim", "Sifrei Bamidbar", "Mekhilta DeRabbi Yishmael, Tractate Pischa", "Mekhilta DeRabbi Yishmael, Tractate Beshallah", "Mekhilta DeRabbi Yishmael, Tractate Bachodesh"]
    docs = []
    for ref in refs:
        print(f"Fetching Tannaitic Hebrew: {ref}...", flush=True)
        url = f"https://www.sefaria.org/api/v3/texts/{urllib.parse.quote(ref)}?version=source"
        try:
            r = sess.get(url, timeout=30)
            r.raise_for_status()
            d = r.json()
            if not d.get("versions"):
                continue
            txt = d["versions"][0].get("text", [])
            def walk(node, path=""):
                if isinstance(node, str):
                    cl = strip_heb(node)
                    if len(cl.split()) >= 8:
                        docs.append([f"{ref} {path}", cl])
                elif isinstance(node, list):
                    for idx, x in enumerate(node, 1):
                        walk(x, f"{path}:{idx}" if path else str(idx))
            walk(txt)
            time.sleep(0.25)
        except Exception as e:
            print(f"  WARN {ref}: {e}", flush=True)

    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False)
    print(f"Cached {len(docs)} Tannaitic Hebrew units to {cache_path}")
    return docs


def main():
    psj = load_witness_group("pseudo_jonathan")
    neo = load_witness_group("neofiti_full")
    onk = load_witness_group("onqelos")
    cg = load_witness_group("cairo_genizah")
    ft = load_witness_group("fragment_targum")

    maj = json.load(open(os.path.join(OUT_DIR, "diplomatic_major_expansions.json"), "r", encoding="utf-8"))
    s1_recs = [r for r in maj if r["stratum"] == "S1_shared_palestinian"]
    s2_recs = [r for r in maj if r["stratum"] == "S2_true_unique_tgpsj"]

    # 1. 5-Witness Diplomatic Manuscript Ladder
    def batch_core(witness_dict, keys=None):
        ljs, jps = [], []
        for k in (keys if keys is not None else sorted(witness_dict.keys())):
            if k not in witness_dict or k not in onk:
                continue
            res = lexeme_residual(onk[k], witness_dict[k])
            if len(res) >= 10:
                a, b, _, _ = core_rates(res)
                ljs.append(a)
                jps.append(b)
        return np.array(ljs, dtype=float), np.array(jps, dtype=float)

    cg_lj, cg_jp = batch_core(cg)
    ft_lj, ft_jp = batch_core(ft)
    s1_keys = [(r["book"], r["chapter"], r["verse"]) for r in s1_recs]
    s2_keys = [(r["book"], r["chapter"], r["verse"]) for r in s2_recs]
    neo_s1_lj, neo_s1_jp = batch_core(neo, s1_keys)

    # Exact per-record core rates for S1 and S2
    s1_core_map, s2_core_map = {}, {}
    for r in s1_recs:
        k = (r["book"], r["chapter"], r["verse"])
        a, b, lc, jc = core_rates(lexeme_residual(onk[k], psj[k]))
        s1_core_map[r["ref"]] = {"core_ljla": round(a, 4), "core_jpa": round(b, 4), "ljla_c": lc, "jpa_c": jc}
    for r in s2_recs:
        k = (r["book"], r["chapter"], r["verse"])
        a, b, lc, jc = core_rates(lexeme_residual(onk[k], psj[k]))
        s2_core_map[r["ref"]] = {"core_ljla": round(a, 4), "core_jpa": round(b, 4), "ljla_c": lc, "jpa_c": jc}

    psj_s1_lj = np.array([s1_core_map[r["ref"]]["core_ljla"] for r in s1_recs])
    psj_s1_jp = np.array([s1_core_map[r["ref"]]["core_jpa"] for r in s1_recs])
    psj_s2_lj = np.array([s2_core_map[r["ref"]]["core_ljla"] for r in s2_recs])
    psj_s2_jp = np.array([s2_core_map[r["ref"]]["core_jpa"] for r in s2_recs])

    # Book-by-book Core LJLA & Core JPA on S2 vs S1
    by_book_core = {}
    for b in ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]:
        b1 = [s1_core_map[r["ref"]] for r in s1_recs if r["book"] == b]
        b2 = [s2_core_map[r["ref"]] for r in s2_recs if r["book"] == b]
        by_book_core[b] = {
            "n_s1": len(b1),
            "n_s2": len(b2),
            "s1_core_ljla": round(float(np.mean([x["core_ljla"] for x in b1])), 4),
            "s2_core_ljla": round(float(np.mean([x["core_ljla"] for x in b2])), 4),
            "s1_core_jpa": round(float(np.mean([x["core_jpa"] for x in b1])), 4),
            "s2_core_jpa": round(float(np.mean([x["core_jpa"] for x in b2])), 4),
        }

    # Mortensen test on Core LJLA & Core JPA (S2 Lev-Num vs S2 Gen-Exod)
    s2_ln_lj = np.array([s2_core_map[r["ref"]]["core_ljla"] for r in s2_recs if r["book"] in ("Leviticus", "Numbers")])
    s2_ge_lj = np.array([s2_core_map[r["ref"]]["core_ljla"] for r in s2_recs if r["book"] in ("Genesis", "Exodus")])
    s2_ln_jp = np.array([s2_core_map[r["ref"]]["core_jpa"] for r in s2_recs if r["book"] in ("Leviticus", "Numbers")])
    s2_ge_jp = np.array([s2_core_map[r["ref"]]["core_jpa"] for r in s2_recs if r["book"] in ("Genesis", "Exodus")])

    # 2. Zero-LLM Tannaitic Hebrew vs PRE Hebrew alignment across ALL 529 S2 verses!
    tannaitic_docs = fetch_tannaitic_hebrew()
    pre_raw = json.load(open(os.path.join(RAW_DIR, "pirkei_derabbi_eliezer.json"), "r", encoding="utf-8"))
    pre_docs = []
    for ci, ch in enumerate(pre_raw["chapters"], 1):
        if isinstance(ch, list):
            for pi, p in enumerate(ch, 1):
                cl = strip_heb(p)
                if len(cl.split()) >= 8:
                    pre_docs.append([f"PRE {ci}:{pi}", cl])

    s2_texts = [strip_heb(r["residual_utf8"]) for r in s2_recs]
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(4, 5), min_df=2, sublinear_tf=True, max_features=60000)
    all_texts = [d[1] for d in tannaitic_docs] + [d[1] for d in pre_docs] + s2_texts
    X = vec.fit_transform(all_texts)
    nt = len(tannaitic_docs)
    np_ = len(pre_docs)
    X_tan = X[:nt]
    X_pre = X[nt:nt + np_]
    X_s2 = X[nt + np_:]

    sim_tan = (X_s2 @ X_tan.T).toarray().max(axis=1)
    sim_pre = (X_s2 @ X_pre.T).toarray().max(axis=1)
    # Z-score each similarity distribution so corpus size doesn't bias PRE vs Tannaitic!
    z_tan = (sim_tan - sim_tan.mean()) / max(sim_tan.std(), 1e-9)
    z_pre = (sim_pre - sim_pre.mean()) / max(sim_pre.std(), 1e-9)
    diff_z = z_pre - z_tan  # positive = relatively PRE-aligned; negative = relatively Tannaitic-aligned

    # Compare top quartile PRE-aligned (n=132) vs top quartile Tannaitic-aligned (n=132) inside S2!
    order = np.argsort(diff_z)
    q = len(s2_recs) // 4
    tan_q_idx = order[:q]
    pre_q_idx = order[-q:]

    zero_llm_content_test = {
        "n_tannaitic_hebrew_units": nt,
        "n_pre_hebrew_units": np_,
        "quartile_n": int(q),
        "tannaitic_quartile_vs_s1_core_ljla": perm_test(psj_s2_lj[tan_q_idx], psj_s1_lj),
        "pre_quartile_vs_s1_core_ljla": perm_test(psj_s2_lj[pre_q_idx], psj_s1_lj),
        "pre_quartile_minus_tannaitic_quartile_core_ljla": perm_test(psj_s2_lj[pre_q_idx], psj_s2_lj[tan_q_idx]),
        "pre_quartile_minus_tannaitic_quartile_core_jpa": perm_test(psj_s2_jp[pre_q_idx], psj_s2_jp[tan_q_idx]),
        "spearman_r_pre_minus_tan_vs_core_ljla": {
            "r": round(float(stats.spearmanr(diff_z, psj_s2_lj).statistic), 4),
            "p": round(float(stats.spearmanr(diff_z, psj_s2_lj).pvalue), 5),
        },
    }

    # 3. Re-evaluate Blinded Dual-Model Audit on Core LJLA & Core JPA inside Neofiti-purified S2
    t1b = json.load(open(os.path.join(OUT_DIR, "test1b_results.json"), "r", encoding="utf-8"))
    by_lbl_lj = defaultdict(list)
    by_lbl_jp = defaultdict(list)
    for v in t1b["verses"]:
        if v["ref"] in s2_core_map:
            by_lbl_lj[v["final_label"]].append(s2_core_map[v["ref"]]["core_ljla"])
            by_lbl_jp[v["final_label"]].append(s2_core_map[v["ref"]]["core_jpa"])

    dual_core = {}
    for lbl in ("EARLY_2T_TANNAITIC", "CLASSICAL_AMORAIC", "LATE_PRE_GEONIC", "UNIQUE_OR_UNCERTAIN"):
        if len(by_lbl_lj[lbl]) >= 2:
            dual_core[lbl] = {
                "n": len(by_lbl_lj[lbl]),
                "vs_s1_core_ljla": perm_test(np.array(by_lbl_lj[lbl]), psj_s1_lj),
                "vs_s1_core_jpa": perm_test(np.array(by_lbl_jp[lbl]), psj_s1_jp),
            }
    dual_core["LATE_minus_EARLY_core_ljla"] = perm_test(np.array(by_lbl_lj["LATE_PRE_GEONIC"]), np.array(by_lbl_lj["EARLY_2T_TANNAITIC"]))
    dual_core["LATE_minus_EARLY_core_jpa"] = perm_test(np.array(by_lbl_jp["LATE_PRE_GEONIC"]), np.array(by_lbl_jp["EARLY_2T_TANNAITIC"]))

    out = {
        "five_witness_ladder": {
            "1_cairo_genizah_mss": {"n": int(len(cg_lj)), "core_ljla": round(float(cg_lj.mean()), 4), "core_jpa": round(float(cg_jp.mean()), 4)},
            "2_fragment_targums_pvn": {"n": int(len(ft_lj)), "core_ljla": round(float(ft_lj.mean()), 4), "core_jpa": round(float(ft_jp.mean()), 4)},
            "3_vatican_neofiti1_s1": {"n": int(len(neo_s1_lj)), "core_ljla": round(float(neo_s1_lj.mean()), 4), "core_jpa": round(float(neo_s1_jp.mean()), 4)},
            "4_tgpsj_bl27031_s1_shared": {"n": int(len(psj_s1_lj)), "core_ljla": round(float(psj_s1_lj.mean()), 4), "core_jpa": round(float(psj_s1_jp.mean()), 4)},
            "5_tgpsj_bl27031_s2_unique": {"n": int(len(psj_s2_lj)), "core_ljla": round(float(psj_s2_lj.mean()), 4), "core_jpa": round(float(psj_s2_jp.mean()), 4)},
        },
        "s2_vs_s1_core_ljla": perm_test(psj_s2_lj, psj_s1_lj),
        "s2_vs_s1_core_jpa": perm_test(psj_s2_jp, psj_s1_jp),
        "tgpsj_s1_vs_neofiti1_core_ljla": perm_test(psj_s1_lj, neo_s1_lj),
        "tgpsj_s2_vs_neofiti1_core_ljla": perm_test(psj_s2_lj, neo_s1_lj),
        "tgpsj_s2_vs_cairo_genizah_core_ljla": perm_test(psj_s2_lj, cg_lj),
        "by_book_core": by_book_core,
        "mortensen_s2_lev_num_vs_gen_exod_core_ljla": perm_test(s2_ln_lj, s2_ge_lj),
        "mortensen_s2_lev_num_vs_gen_exod_core_jpa": perm_test(s2_ln_jp, s2_ge_jp),
        "zero_llm_tannaitic_vs_pre_content_test": zero_llm_content_test,
        "dual_model_purified_s2_core": dual_core,
    }
    out_path = os.path.join(OUT_DIR, "diplomatic_v2_final_tests.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("\n=== ZERO-LLM TANNAITIC vs PRE CONTENT ALIGNMENT INSIDE S2 (n=529, Q=132 vs 132) ===")
    print("  Tannaitic-aligned S2 (n=132) vs S1 (n=552) Core LJLA:", zero_llm_content_test["tannaitic_quartile_vs_s1_core_ljla"])
    print("  PRE-aligned S2       (n=132) vs S1 (n=552) Core LJLA:", zero_llm_content_test["pre_quartile_vs_s1_core_ljla"])
    print("  PRE-aligned minus Tannaitic-aligned S2 Core LJLA    :", zero_llm_content_test["pre_quartile_minus_tannaitic_quartile_core_ljla"])
    print("  PRE-aligned minus Tannaitic-aligned S2 Core JPA     :", zero_llm_content_test["pre_quartile_minus_tannaitic_quartile_core_jpa"])
    print("  Spearman r(PRE-Tan score, Core LJLA):", zero_llm_content_test["spearman_r_pre_minus_tan_vs_core_ljla"])
    print("\n=== MORTENSEN PRIESTLY TEST (CORE LJLA & CORE JPA) ===")
    print("  Lev-Num vs Gen-Exod Core LJLA:", out["mortensen_s2_lev_num_vs_gen_exod_core_ljla"])
    print("  Lev-Num vs Gen-Exod Core JPA :", out["mortensen_s2_lev_num_vs_gen_exod_core_jpa"])
    print("\n=== BY BOOK CORE LJLA & JPA ===")
    for b, d in by_book_core.items():
        print(f"  {b:12s}: LJLA S1={d['s1_core_ljla']:.3f} -> S2={d['s2_core_ljla']:.3f} | JPA S1={d['s1_core_jpa']:.3f} -> S2={d['s2_core_jpa']:.3f}")


if __name__ == "__main__":
    main()
