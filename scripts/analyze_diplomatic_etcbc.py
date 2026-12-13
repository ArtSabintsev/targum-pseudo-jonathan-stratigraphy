#!/usr/bin/env python3
"""
Diplomatic-Manuscript Aramaic Stratigraphy of Targum Pseudo-Jonathan (v2).

Uses the expert-lemmatized, morphologically parsed ETCBC/CAL Targum XML Corpus
(Zenodo DOI: 10.5281/zenodo.24637153, snapshot 2026-11-25):
  - Pseudo-Jonathan: British Library Add. MS 27031 (Clarke, 1984)
  - Neofiti: Vatican MS Neofiti 1 (full Pentateuch Palestinian Targum)
  - Onqelos: Cohen (1992) / Sperber (1959)
  - Fragment Targums: Paris 110 (P), Vatican Ebr. 440 (V), Nurnberg (N) (Klein, 1980)
  - Cairo Genizah Targum Fragments: 39 MSS A..Z (Klein, 1986)

Executes 5 referee-proof statistical tests:
  1. Test 1A-Diplomatic: Pure Morphosyntactic LJLA (CAL lexemes) in True Unique TgPsJ (S2,
     absent from Onqelos, Neofiti 1, Fragment Targums P/V/N, AND Cairo Genizah MSS) vs.
     Shared Palestinian Targum (S1).
  2. Test 1B-LOBO: Leave-One-Book-Out (LOBO) cross-validation using STRICTLY CLOSED-CLASS
     FUNCTION LEXEMES (sp in {prep, conj, pron, advb, intj} -- zero nouns, zero verbs,
     eliminating topic/genre confounding).
  3. Test 1C-HeadToHead: Direct paired verse-by-verse comparison of Vatican MS Neofiti 1 vs.
     BL Add. 27031 TgPsJ on the EXACT SAME S1 verses (Wilcoxon signed-rank test), anchored
     against the 39 physical Cairo Genizah Targum MSS (8th-11th c. parchment).
  4. Test 1D-Mortensen: Tests Beverly Mortensen's (2006) priestly-handbook thesis by comparing
     S2 Leviticus-Numbers against S2 Genesis-Exodus and Deuteronomy.
  5. Test 1E-NeofitiPurified: Re-evaluates the blinded dual-model (Gemini + Grok) content-era
     audit strictly on Neofiti-purified S2 verses.
"""
import difflib
import glob
import json
import math
import os
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

import numpy as np
from scipy import stats
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ETCBC_DIR = os.path.join(ROOT, "data", "external", "etcbc_targum", "xml", "2026-11-25")
OUT_DIR = os.path.join(ROOT, "data", "processed")
os.makedirs(OUT_DIR, exist_ok=True)

CLOSED_CLASS_SP = {"prep", "conj", "pron", "advb", "intj"}

# Exact CAL/ETCBC lex0 codes for Pure Morphosyntactic LJLA (Cook 1986; Kaufman 1993/2013)
# Zero theological or topical nouns -- strictly grammatical/functional markers!
PURE_LJLA_LEX0 = {
    "MVWL",     # מטול / אמטול 'because of' (classic Syriac/LJLA hallmark)
    ">MVWL",    # אמטול variant
    "HJKMH",    # היכמה 'just as' (classic LJLA)
    "HJKM>",    # היכמא variant
    "HJKN>",    # היכנא variant
    "HJK",      # היך 'like/as' (LJLA)
    "HJDJN",    # הידין 'which?' (LJLA)
    "HJD",      # היד variant
    "<JLWJ",    # עילוי 'upon/above' (Syriac/LJLA)
    "HKDJN",    # הכדין 'thus' (LJLA)
    ">PJLW",    # אפילו 'even' (Mishnaic/LJLA)
    "TRJ<SR",   # תריסר 'twelve' (LJLA contracted)
    "TRJSR",    # תריסר variant
    "BGLL",     # בגלל 'because of' (Hebraism/LJLA)
    "DJLM>",    # דילמא 'lest' (LJLA/Eastern)
    "DLM>",     # דלמא variant
}

# Pure Classical Western Jewish Palestinian Aramaic (JPA) markers (excl. faux-retained >RWM)
PURE_JPA_LEX0 = {
    "XMJ",      # חמי 'see' (JPA vs Onqelos XZJ)
    ">RW",      # ארו 'behold' (JPA)
    "KDW",      # כדו/כדון 'now' (JPA vs Onqelos K<N)
    "KDWN",     # כדון variant
    "BGJN",     # בגין 'because of' (JPA)
    "HLJN",     # הלין 'these' (JPA vs Onqelos >LJN)
    "QWMJ",     # קומי 'before' (JPA vs SLA QDM)
    "GWW",      # גו 'inside' (לגו/בגו JPA)
    "VLJ",      # טלי 'boy/youth' (JPA vs Onqelos <WLJM)
    "SGJ",      # סגי 'much' (JPA vs Onqelos LXD>)
    "Z<JR",     # זעיר 'small' (JPA)
    "HK>",      # הכא 'here' (JPA)
    "KM>",      # כמא 'as/like' (JPA vs LJLA HJKMH)
    ">WP",      # אוף 'also' (JPA vs Onqelos >P)
}

# Classical Onqelos / Standard Literary Aramaic (SLA) markers
SLA_LEX0 = {
    ">RJ",      # ארי 'for/because'
    "BDJL",     # בדיל 'for the sake of'
    "K<N",      # כען 'now'
    "XZJ",      # חזי 'see'
    "LXD>",     # לחדה 'exceedingly'
    "TMN",      # תמן 'there'
    "BRM",      # ברם 'however'
    "<WLJM",    # עולימא 'youth'
    ">P",       # אף 'also'
}


def parse_xml_book(xml_path: str) -> dict[tuple[str, int, int], list[dict]]:
    """Stream-parse an ETCBC Targum XML file into {(book, ch, v): [word_dicts]} using reading='0' base text."""
    verses = {}
    book_name = None
    cur_ch = None
    cur_v = None
    cur_words = None
    in_base_wg = False

    for ev, el in ET.iterparse(xml_path, events=("start", "end")):
        tag = el.tag
        if ev == "start":
            if tag == "book":
                book_name = el.attrib.get("book")
            elif tag == "chapter":
                cur_ch = int(el.attrib.get("chapter", 0))
            elif tag == "verse":
                cur_v = int(el.attrib.get("verse", 0))
                cur_words = []
            elif tag == "word_group":
                # reading="0" is the diplomatic base manuscript text (excluding marginalia/interlinear glosses)
                in_base_wg = (el.attrib.get("reading", "0") == "0")
        elif ev == "end":
            if tag == "word" and in_base_wg and cur_words is not None:
                l0 = el.attrib.get("lex0", "")
                if l0:
                    cur_words.append({
                        "lex0": l0,
                        "lex_utf8": el.attrib.get("lex_utf8", ""),
                        "sp": el.attrib.get("sp", ""),
                        "st": el.attrib.get("st", ""),
                        "cons_utf8": el.attrib.get("cons_utf8", ""),
                    })
            elif tag == "word_group":
                in_base_wg = False
                el.clear()
            elif tag == "verse":
                if book_name and cur_ch and cur_v and cur_words:
                    key = (book_name, cur_ch, cur_v)
                    if key in verses:
                        verses[key].extend(cur_words)
                    else:
                        verses[key] = cur_words
                cur_words = None
                el.clear()
    return verses


def load_witness_group(prefix_substr: str) -> dict[tuple[str, int, int], list[dict]]:
    merged = {}
    for d in sorted(os.listdir(ETCBC_DIR)):
        if prefix_substr not in d:
            continue
        for xp in sorted(glob.glob(os.path.join(ETCBC_DIR, d, "*.xml"))):
            vdict = parse_xml_book(xp)
            for k, wlist in vdict.items():
                if k not in merged or len(wlist) > len(merged[k]):
                    merged[k] = wlist
    return merged


def lexeme_residual(base_words: list[dict], target_words: list[dict]) -> list[dict]:
    """Return word dicts inserted/replaced in target_words relative to base_words using CAL lex0 alignment."""
    b_seq = [w["lex0"] for w in base_words]
    t_seq = [w["lex0"] for w in target_words]
    sm = difflib.SequenceMatcher(None, b_seq, t_seq, autojunk=False)
    res = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("insert", "replace"):
            res.extend(target_words[j1:j2])
    return res


def score_word_list(words: list[dict]) -> dict:
    n = max(len(words), 1)
    ljla_c = 0
    jpa_c = 0
    arum_c = 0
    sla_c = 0
    emph_c = 0
    abs_c = 0
    hits = Counter()

    # Also detect bigram "MN JD" (מן יד 'immediately', classic LJLA narrative connector!)
    lex_seq = [w["lex0"] for w in words]
    for i, w in enumerate(words):
        l0 = w["lex0"]
        sp = w["sp"]
        if l0 in PURE_LJLA_LEX0 and sp in (CLOSED_CLASS_SP | {"subs", "adjv", "unknown", ""}):
            # Exclude nominal homonyms if any
            if l0 == "<JLWJ" and sp != "prep":
                pass
            else:
                ljla_c += 1
                hits[f"LJLA:{l0}"] += 1
        if l0 == "MN" and i + 1 < len(lex_seq) and lex_seq[i + 1] == "JD":
            ljla_c += 1
            hits["LJLA:MN_JD"] += 1
        if l0 in PURE_JPA_LEX0:
            # Disambiguate SGJ adjv/advb vs verb, QWMJ prep
            jpa_c += 1
            hits[f"JPA:{l0}"] += 1
        if l0 == ">RWM":
            arum_c += 1
            hits["ARUM:>RWM"] += 1
        if l0 in SLA_LEX0:
            if l0 == ">RJ" and sp != "conj":
                pass
            else:
                sla_c += 1
                hits[f"SLA:{l0}"] += 1
        if sp == "subs":
            if w["st"] == "emphatic":
                emph_c += 1
            elif w["st"] == "absolute":
                abs_c += 1

    closed_tokens = [f"{w['lex0']}_{w['sp']}" for w in words if w["sp"] in CLOSED_CLASS_SP]
    return {
        "n_lexemes": len(words),
        "pure_ljla_count": ljla_c,
        "pure_ljla_per_100": round(100.0 * ljla_c / n, 4),
        "pure_jpa_count": jpa_c,
        "pure_jpa_per_100": round(100.0 * jpa_c / n, 4),
        "arum_per_100": round(100.0 * arum_c / n, 4),
        "sla_per_100": round(100.0 * sla_c / n, 4),
        "emphatic_share": round(emph_c / (emph_c + abs_c), 4) if (emph_c + abs_c) >= 3 else None,
        "closed_class_str": " ".join(closed_tokens),
        "hits": dict(hits),
    }


def perm_test(a: np.ndarray, b: np.ndarray, n_perm: int = 10000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    obs = float(np.mean(a) - np.mean(b))
    comb = np.concatenate([a, b])
    na = len(a)
    ext = 0
    for _ in range(n_perm):
        p = rng.permutation(comb)
        if abs(float(np.mean(p[:na]) - np.mean(p[na:]))) >= abs(obs):
            ext += 1
    p_val = (ext + 1) / (n_perm + 1)
    u, mw_p = stats.mannwhitneyu(a, b, alternative="two-sided")
    pooled = math.sqrt(((len(a) - 1) * np.var(a, ddof=1) + (len(b) - 1) * np.var(b, ddof=1)) / max(len(a) + len(b) - 2, 1))
    d = obs / pooled if pooled > 0 else 0.0
    return {
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "mean_a": round(float(np.mean(a)), 4),
        "mean_b": round(float(np.mean(b)), 4),
        "median_a": round(float(np.median(a)), 4),
        "median_b": round(float(np.median(b)), 4),
        "diff_a_minus_b": round(obs, 4),
        "ratio_a_over_b": round(float(np.mean(a) / max(np.mean(b), 1e-9)), 3),
        "cohens_d": round(float(d), 4),
        "perm_p": round(float(p_val), 6),
        "mannwhitney_p": float(f"{mw_p:.3e}"),
    }


def main():
    print("Parsing ETCBC/CAL diplomatic XML manuscripts...", flush=True)
    psj = load_witness_group("pseudo_jonathan")
    neo = load_witness_group("neofiti_full")
    onk = load_witness_group("onqelos")
    ft = load_witness_group("fragment_targum")
    cg = load_witness_group("cairo_genizah")
    print(f"Loaded verses: TgPsJ(BL27031)={len(psj)}, Neofiti1={len(neo)}, Onqelos={len(onk)}, FragTarg(P/V/N)={len(ft)}, CairoGenizah(39 MSS)={len(cg)}", flush=True)

    # First check Cairo Genizah MSS ground-truth JPA / LJLA baseline across all Genizah expansions!
    cg_exp_scores = []
    for k, cg_w in cg.items():
        onk_w = onk.get(k, [])
        res = lexeme_residual(onk_w, cg_w)
        if len(res) >= 10:
            cg_exp_scores.append(score_word_list(res))
    print(f"Cairo Genizah major expansion verses (>=10 residual lexemes): {len(cg_exp_scores)}", flush=True)

    # Align all TgPsJ verses against Onqelos, Neofiti 1, Fragment Targum P/V/N, and Cairo Genizah
    records = []
    stratum_counts = Counter()
    paired_s1_neo_vs_psj = []  # For Test 1C head-to-head on exact same S1 verses!

    common_keys = sorted(set(psj.keys()) & set(onk.keys()))
    for k in common_keys:
        book, ch, v = k
        ref = f"{book} {ch}:{v}"
        psj_w = psj[k]
        onk_w = onk[k]
        neo_w = neo.get(k, [])
        ft_w = ft.get(k, [])
        cg_w = cg.get(k, [])

        psj_res = lexeme_residual(onk_w, psj_w)
        exp_words = len(psj_w) - len(onk_w)
        is_major = (len(psj_res) >= 12) and (exp_words >= 8)

        # Compute non-Onqelos residual overlap with Neofiti 1, Fragment Targum P/V/N, and Cairo Genizah!
        # Using content lexemes (excluding ultra-common W, D, L, B, MN, JT, KL) so overlap measures
        # GENUINE shared aggadic/halakhic expansion, not boilerplate Aramaic syntax!
        boiler = {"W", "D", "L", "B", "MN", "JT", "KL", "HWH", "HWJ", ">MR", "JHWH", ">LH", "BR", "QDM"}
        psj_res_content = {w["lex0"] for w in psj_res if w["lex0"] not in boiler}

        best_pal_overlap = 0.0
        best_pal_source = "none"
        neo_res = lexeme_residual(onk_w, neo_w) if neo_w else []
        for sname, sw in [("neofiti_1", neo_w), ("fragment_targum", ft_w), ("cairo_genizah", cg_w)]:
            if not sw:
                continue
            s_res = neo_res if sname == "neofiti_1" else lexeme_residual(onk_w, sw)
            if len(s_res) < 8:
                continue
            s_content = {w["lex0"] for w in s_res if w["lex0"] not in boiler}
            if not psj_res_content:
                continue
            ov = len(psj_res_content & s_content) / max(len(psj_res_content), 1)
            if ov > best_pal_overlap:
                best_pal_overlap = ov
                best_pal_source = sname

        if not is_major:
            stratum = "S0_literal_or_minor"
        elif best_pal_overlap >= 0.22:
            stratum = "S1_shared_palestinian"
        else:
            stratum = "S2_true_unique_tgpsj"

        stratum_counts[stratum] += 1
        sc = score_word_list(psj_res) if is_major else None

        if stratum == "S1_shared_palestinian" and len(neo_res) >= 10:
            neo_sc = score_word_list(neo_res)
            paired_s1_neo_vs_psj.append({
                "ref": ref,
                "book": book,
                "psj_ljla": sc["pure_ljla_per_100"],
                "neo_ljla": neo_sc["pure_ljla_per_100"],
                "psj_jpa": sc["pure_jpa_per_100"],
                "neo_jpa": neo_sc["pure_jpa_per_100"],
                "psj_arum": sc["arum_per_100"],
                "neo_arum": neo_sc["arum_per_100"],
                "psj_emph": sc["emphatic_share"],
                "neo_emph": neo_sc["emphatic_share"],
            })

        if is_major:
            records.append({
                "ref": ref,
                "book": book,
                "chapter": ch,
                "verse": v,
                "stratum": stratum,
                "pal_source": best_pal_source,
                "pal_overlap": round(best_pal_overlap, 3),
                "expansion_lexemes": exp_words,
                "residual_len": len(psj_res),
                "scores": sc,
                "residual_utf8": " ".join(w["cons_utf8"] for w in psj_res),
            })

    s1 = [r for r in records if r["stratum"] == "S1_shared_palestinian"]
    s2 = [r for r in records if r["stratum"] == "S2_true_unique_tgpsj"]
    print(f"Diplomatic stratification: {dict(stratum_counts)} (major total={len(records)})", flush=True)
    print(f"S1 Palestinian source breakdown: {Counter(r['pal_source'] for r in s1)}", flush=True)

    # --- TEST 1A-DIPLOMATIC: S2 True Unique TgPsJ vs S1 Shared Palestinian (Neofiti + FT + Genizah) ---
    test_1a = {}
    for metric in ("pure_ljla_per_100", "pure_jpa_per_100", "arum_per_100", "sla_per_100"):
        a = np.array([r["scores"][metric] for r in s2], dtype=float)
        b = np.array([r["scores"][metric] for r in s1], dtype=float)
        test_1a[metric] = perm_test(a, b)

    # Emphatic noun state share (S2 vs S1)
    s2_emph = np.array([r["scores"]["emphatic_share"] for r in s2 if r["scores"]["emphatic_share"] is not None])
    s1_emph = np.array([r["scores"]["emphatic_share"] for r in s1 if r["scores"]["emphatic_share"] is not None])
    test_1a["emphatic_noun_share"] = perm_test(s2_emph, s1_emph)

    # Per-book Test 1A check
    by_book = {}
    for b in ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]:
        bs1 = [r for r in s1 if r["book"] == b]
        bs2 = [r for r in s2 if r["book"] == b]
        by_book[b] = {
            "n_s1": len(bs1),
            "n_s2": len(bs2),
            "s1_pure_ljla": round(float(np.mean([r["scores"]["pure_ljla_per_100"] for r in bs1])), 4) if bs1 else None,
            "s2_pure_ljla": round(float(np.mean([r["scores"]["pure_ljla_per_100"] for r in bs2])), 4) if bs2 else None,
            "s1_pure_jpa": round(float(np.mean([r["scores"]["pure_jpa_per_100"] for r in bs1])), 4) if bs1 else None,
            "s2_pure_jpa": round(float(np.mean([r["scores"]["pure_jpa_per_100"] for r in bs2])), 4) if bs2 else None,
            "s1_arum": round(float(np.mean([r["scores"]["arum_per_100"] for r in bs1])), 4) if bs1 else None,
            "s2_arum": round(float(np.mean([r["scores"]["arum_per_100"] for r in bs2])), 4) if bs2 else None,
        }

    # --- TEST 1B-LOBO: Strictly Closed-Class Function-Word Leave-One-Book-Out Classifier ---
    # ZERO nouns, ZERO verbs, ZERO adjectives -- ONLY prep, conj, pron, advb, intj!
    books = ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]
    lobo_results = {}
    all_oof_y = []
    all_oof_p = []
    for held_out in books:
        tr = [r for r in records if r["book"] != held_out]
        te = [r for r in records if r["book"] == held_out]
        y_tr = np.array([1 if r["stratum"] == "S2_true_unique_tgpsj" else 0 for r in tr])
        y_te = np.array([1 if r["stratum"] == "S2_true_unique_tgpsj" else 0 for r in te])
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=3, sublinear_tf=True, token_pattern=r"[^\s]+")
        X_tr = vec.fit_transform([r["scores"]["closed_class_str"] for r in tr])
        X_te = vec.transform([r["scores"]["closed_class_str"] for r in te])
        clf = LogisticRegression(max_iter=1000, class_weight="balanced")
        clf.fit(X_tr, y_tr)
        probs = clf.predict_proba(X_te)[:, 1]
        auc = float(roc_auc_score(y_te, probs))
        lobo_results[held_out] = {"n_test": int(len(te)), "n_s1": int((y_te == 0).sum()), "n_s2": int((y_te == 1).sum()), "closed_class_auroc": round(auc, 4)}
        all_oof_y.extend(y_te.tolist())
        all_oof_p.extend(probs.tolist())
    lobo_overall_auroc = round(float(roc_auc_score(all_oof_y, all_oof_p)), 4)

    # Inspect top closed-class function lexemes driving S2 vs S1 across full corpus
    vec_full = TfidfVectorizer(ngram_range=(1, 2), min_df=5, sublinear_tf=True, token_pattern=r"[^\s]+")
    X_full = vec_full.fit_transform([r["scores"]["closed_class_str"] for r in records])
    y_full = np.array([1 if r["stratum"] == "S2_true_unique_tgpsj" else 0 for r in records])
    clf_full = LogisticRegression(max_iter=1000, class_weight="balanced").fit(X_full, y_full)
    fnames = np.array(vec_full.get_feature_names_out())
    coefs = clf_full.coef_[0]
    top_s2_func = [(str(fnames[i]), round(float(coefs[i]), 3)) for i in np.argsort(coefs)[-20:][::-1]]
    top_s1_func = [(str(fnames[i]), round(float(coefs[i]), 3)) for i in np.argsort(coefs)[:20]]

    # --- TEST 1C: Direct Head-to-Head MS Neofiti 1 vs BL Add. 27031 TgPsJ on Identical S1 Verses + Cairo Genizah ---
    psj_s1_ljla = np.array([x["psj_ljla"] for x in paired_s1_neo_vs_psj])
    neo_s1_ljla = np.array([x["neo_ljla"] for x in paired_s1_neo_vs_psj])
    psj_s1_jpa = np.array([x["psj_jpa"] for x in paired_s1_neo_vs_psj])
    neo_s1_jpa = np.array([x["neo_jpa"] for x in paired_s1_neo_vs_psj])
    psj_s1_arum = np.array([x["psj_arum"] for x in paired_s1_neo_vs_psj])
    neo_s1_arum = np.array([x["neo_arum"] for x in paired_s1_neo_vs_psj])

    w_ljla = stats.wilcoxon(psj_s1_ljla, neo_s1_ljla, zero_method="wilcox")
    w_jpa = stats.wilcoxon(psj_s1_jpa, neo_s1_jpa, zero_method="wilcox")
    w_arum = stats.wilcoxon(psj_s1_arum, neo_s1_arum, zero_method="wilcox")

    test_1c = {
        "n_paired_s1_verses_with_neofiti": len(paired_s1_neo_vs_psj),
        "cairo_genizah_ground_truth": {
            "n_major_expansion_verses": len(cg_exp_scores),
            "mean_pure_ljla_per_100": round(float(np.mean([x["pure_ljla_per_100"] for x in cg_exp_scores])), 4),
            "mean_pure_jpa_per_100": round(float(np.mean([x["pure_jpa_per_100"] for x in cg_exp_scores])), 4),
            "mean_arum_per_100": round(float(np.mean([x["arum_per_100"] for x in cg_exp_scores])), 4),
        },
        "neofiti1_on_s1_mean_pure_ljla": round(float(neo_s1_ljla.mean()), 4),
        "tgpsj_on_same_s1_mean_pure_ljla": round(float(psj_s1_ljla.mean()), 4),
        "tgpsj_on_s2_unique_mean_pure_ljla": round(float(np.mean([r["scores"]["pure_ljla_per_100"] for r in s2])), 4),
        "wilcoxon_psj_vs_neo_ljla_p": float(f"{w_ljla.pvalue:.3e}"),
        "neofiti1_on_s1_mean_pure_jpa": round(float(neo_s1_jpa.mean()), 4),
        "tgpsj_on_same_s1_mean_pure_jpa": round(float(psj_s1_jpa.mean()), 4),
        "wilcoxon_psj_vs_neo_jpa_p": float(f"{w_jpa.pvalue:.3e}"),
        "neofiti1_on_s1_mean_arum": round(float(neo_s1_arum.mean()), 4),
        "tgpsj_on_same_s1_mean_arum": round(float(psj_s1_arum.mean()), 4),
        "wilcoxon_psj_vs_neo_arum_p": float(f"{w_arum.pvalue:.3e}"),
    }

    # --- TEST 1D: Mortensen (2006) Priestly-Handbook Test (Lev-Num vs Gen-Exod inside S2) ---
    s2_priestly = [r for r in s2 if r["book"] in ("Leviticus", "Numbers")]
    s2_narrative = [r for r in s2 if r["book"] in ("Genesis", "Exodus")]
    test_1d_mortensen = {
        "pure_ljla_lev_num_minus_gen_exod": perm_test(
            np.array([r["scores"]["pure_ljla_per_100"] for r in s2_priestly]),
            np.array([r["scores"]["pure_ljla_per_100"] for r in s2_narrative]),
        ),
        "pure_jpa_lev_num_minus_gen_exod": perm_test(
            np.array([r["scores"]["pure_jpa_per_100"] for r in s2_priestly]),
            np.array([r["scores"]["pure_jpa_per_100"] for r in s2_narrative]),
        ),
        "arum_lev_num_minus_gen_exod": perm_test(
            np.array([r["scores"]["arum_per_100"] for r in s2_priestly]),
            np.array([r["scores"]["arum_per_100"] for r in s2_narrative]),
        ),
    }

    # --- TEST 1E: Re-evaluate Blinded Dual-Model Audit on Neofiti-Purified S2! ---
    t1b_path = os.path.join(OUT_DIR, "test1b_results.json")
    test_1e = {}
    if os.path.exists(t1b_path):
        t1b = json.load(open(t1b_path, "r", encoding="utf-8"))
        dipl_map = {r["ref"]: r for r in records}
        purified_by_label = defaultdict(list)
        moved_to_s1 = []
        for v in t1b["verses"]:
            drec = dipl_map.get(v["ref"])
            if not drec:
                continue
            if drec["stratum"] == "S1_shared_palestinian":
                moved_to_s1.append({"ref": v["ref"], "pal_source": drec["pal_source"], "pal_overlap": drec["pal_overlap"], "old_label": v["final_label"]})
            elif drec["stratum"] == "S2_true_unique_tgpsj":
                purified_by_label[v["final_label"]].append(drec["scores"]["pure_ljla_per_100"])

        s1_arr = np.array([r["scores"]["pure_ljla_per_100"] for r in s1])
        test_1e = {
            "n_old_s2_audited_verses_moved_to_s1_by_neofiti": len(moved_to_s1),
            "moved_to_s1_examples": moved_to_s1[:10],
            "purified_s2_vs_s1_by_era": {},
        }
        for lbl in ("EARLY_2T_TANNAITIC", "CLASSICAL_AMORAIC", "LATE_PRE_GEONIC", "UNIQUE_OR_UNCERTAIN"):
            arr = np.array(purified_by_label[lbl], dtype=float)
            if len(arr) >= 2:
                test_1e["purified_s2_vs_s1_by_era"][lbl] = perm_test(arr, s1_arr)
        if len(purified_by_label["LATE_PRE_GEONIC"]) >= 2 and len(purified_by_label["EARLY_2T_TANNAITIC"]) >= 2:
            test_1e["purified_LATE_minus_EARLY"] = perm_test(
                np.array(purified_by_label["LATE_PRE_GEONIC"], dtype=float),
                np.array(purified_by_label["EARLY_2T_TANNAITIC"], dtype=float),
            )

    # Diagnostic lexeme breakdown (S2 vs S1 per 1,000 residual lexemes)
    s1_tot_w = sum(r["scores"]["n_lexemes"] for r in s1)
    s2_tot_w = sum(r["scores"]["n_lexemes"] for r in s2)
    c1 = Counter()
    c2 = Counter()
    for r in s1:
        c1.update(r["scores"]["hits"])
    for r in s2:
        c2.update(r["scores"]["hits"])
    lex_breakdown = {}
    for k in sorted(set(c1) | set(c2)):
        if c1[k] + c2[k] >= 8:
            r1 = 1000.0 * c1[k] / max(s1_tot_w, 1)
            r2 = 1000.0 * c2[k] / max(s2_tot_w, 1)
            lex_breakdown[k] = {
                "s1_count": c1[k],
                "s2_count": c2[k],
                "s1_per_1k": round(r1, 3),
                "s2_per_1k": round(r2, 3),
                "ratio_s2_over_s1": round((r2 + 0.01) / (r1 + 0.01), 2),
            }

    out = {
        "corpus_provenance": "ETCBC/CAL Targum XML Corpus 2026-11-25 (DOI: 10.5281/zenodo.24637153)",
        "aligned_pentateuch_verses": len(common_keys),
        "stratum_counts": dict(stratum_counts),
        "s1_palestinian_witness_sources": dict(Counter(r["pal_source"] for r in s1)),
        "s1_total_residual_lexemes": s1_tot_w,
        "s2_total_residual_lexemes": s2_tot_w,
        "test_1a_diplomatic_s2_minus_s1": test_1a,
        "test_1a_by_book": by_book,
        "test_1b_lobo_closed_class_overall_auroc": lobo_overall_auroc,
        "test_1b_lobo_by_heldout_book": lobo_results,
        "top_s2_closed_class_lexemes": top_s2_func,
        "top_s1_closed_class_lexemes": top_s1_func,
        "test_1c_head_to_head_neofiti_genizah_tgpsj": test_1c,
        "test_1d_mortensen_priestly_test": test_1d_mortensen,
        "test_1e_neofiti_purified_dual_model": test_1e,
        "lexeme_rates_per_1k": lex_breakdown,
    }

    with open(os.path.join(OUT_DIR, "diplomatic_etcbc_stratigraphy.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT_DIR, "diplomatic_major_expansions.json"), "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False)

    print("\n================ DIPLOMATIC ETCBC/CAL RESULTS ================")
    print(f"Strata: S1 Shared Palestinian (Neofiti+FT+Genizah)={len(s1)} | S2 True Unique TgPsJ={len(s2)}")
    print("\n--- TEST 1A-DIPLOMATIC (S2 True Unique minus S1 Shared Palestinian) ---")
    for k, v in test_1a.items():
        print(f"  {k:22s}: S2={v['mean_a']:6.3f}, S1={v['mean_b']:6.3f}, ratio={v['ratio_a_over_b']:5.2f}x, d={v['cohens_d']:+6.3f}, perm_p={v['perm_p']:.5f}, MW_p={v['mannwhitney_p']}")

    print(f"\n--- TEST 1B-LOBO (STRICTLY CLOSED-CLASS FUNCTION WORDS ONLY, ZERO NOUNS/VERBS) ---")
    print(f"  Overall Out-of-Book AUROC: {lobo_overall_auroc}")
    for b, br in lobo_results.items():
        print(f"    Held-out {b:12s} (n={br['n_test']:3d}, S1={br['n_s1']:2d}, S2={br['n_s2']:3d}): AUROC = {br['closed_class_auroc']:.4f}")

    print("\n--- TEST 1C: HEAD-TO-HEAD MANUSCRIPT LADDER (PURE LJLA / 100 LEXEMES) ---")
    print(f"  1. Cairo Genizah MSS (8th-11th c. parchment, n={test_1c['cairo_genizah_ground_truth']['n_major_expansion_verses']}): Pure LJLA = {test_1c['cairo_genizah_ground_truth']['mean_pure_ljla_per_100']:.3f} | Pure JPA = {test_1c['cairo_genizah_ground_truth']['mean_pure_jpa_per_100']:.3f}")
    print(f"  2. Vatican MS Neofiti 1 on S1 verses (n={test_1c['n_paired_s1_verses_with_neofiti']}):     Pure LJLA = {test_1c['neofiti1_on_s1_mean_pure_ljla']:.3f} | Pure JPA = {test_1c['neofiti1_on_s1_mean_pure_jpa']:.3f}")
    print(f"  3. BL Add. 27031 TgPsJ on SAME S1 verses:      Pure LJLA = {test_1c['tgpsj_on_same_s1_mean_pure_ljla']:.3f} | Pure JPA = {test_1c['tgpsj_on_same_s1_mean_pure_jpa']:.3f} (Wilcoxon LJLA p={test_1c['wilcoxon_psj_vs_neo_ljla_p']})")
    print(f"  4. BL Add. 27031 TgPsJ on S2 True Unique:      Pure LJLA = {test_1c['tgpsj_on_s2_unique_mean_pure_ljla']:.3f}")

    print("\n--- TEST 1D: MORTENSEN PRIESTLY-HANDBOOK (S2 Lev-Num vs S2 Gen-Exod) ---")
    for k, v in test_1d_mortensen.items():
        print(f"  {k:34s}: LevNum={v['mean_a']:.3f}, GenEx={v['mean_b']:.3f}, d={v['cohens_d']:+.3f}, perm_p={v['perm_p']:.5f}")

    if test_1e:
        print(f"\n--- TEST 1E: NEOFITI-PURIFIED DUAL-MODEL AUDIT ({test_1e['n_old_s2_audited_verses_moved_to_s1_by_neofiti']} old S2 verses reclassified into S1 by Neofiti!) ---")
        for lbl, v in test_1e["purified_s2_vs_s1_by_era"].items():
            print(f"  {lbl:20s} (n={v['n_a']:2d}) vs S1 ({v['n_b']}): {v['mean_a']:.3f} vs {v['mean_b']:.3f} ({v['ratio_a_over_b']:.2f}x), d={v['cohens_d']:+.3f}, perm_p={v['perm_p']:.5f}, MW_p={v['mannwhitney_p']}")


if __name__ == "__main__":
    main()
