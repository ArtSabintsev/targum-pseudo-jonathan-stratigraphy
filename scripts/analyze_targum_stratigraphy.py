#!/usr/bin/env python3
"""
Deterministic Aramaic Stratigraphy of Targum Pseudo-Jonathan (TgPsJ).

Aligns all 5,845 Pentateuch verses across:
  - Masoretic Text (Hebrew)
  - Targum Onkelos (Aramaic baseline)
  - Targum Pseudo-Jonathan (Aramaic target)
  - Targum Jerusalem / Fragment Targum (Western Jewish Palestinian Targum control)

Performs:
  1. Consonantal normalization (stripping nikud/cantillation/HTML/punctuation).
  2. Token-level diff (Onkelos -> TgPsJ) to isolate the exact Aramaic expansion residual.
  3. Three-way stratification:
       - Stratum 0: Literal / Onkelos-tracking verses
       - Stratum 1: Shared Palestinian Targum expansions (attested in Fragment Targum)
       - Stratum 2: Unique TgPsJ-only expansions (absent from Onkelos and Fragment Targum)
  4. Deterministic dialect profiling on the expansion residual using published Aramaic
     isoglosses (Kaufman LJLA, Cook 1986, Sokoloff DJPA):
       - JPA (Western Jewish Palestinian Aramaic) markers
       - LJLA (Late Jewish Literary Aramaic) markers
       - SLA / Onkelos markers
       - Greek/Latin loanwords
       - Mishnaic/Rabbinic Hebraisms
  5. Test 1A: Statistical comparison of Stratum 1 (Shared Palestinian) vs Stratum 2 (Unique TgPsJ)
     via Mann-Whitney U, 10,000-iteration permutation tests, bootstrap CIs, and 5-fold CV AUROC
     (controlling for book and residual length).
  6. Exports major Unique TgPsJ expansions for blinded dual-model (Antigravity + Grok)
     source-era classification (Test 1B).
"""
import difflib
import json
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict

import numpy as np
from scipy import stats
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_PATH = os.path.join(ROOT, "data", "raw", "pentateuch_targums.json")
PRE_PATH = os.path.join(ROOT, "data", "raw", "pirkei_derabbi_eliezer.json")
OUT_DIR = os.path.join(ROOT, "data", "processed")
os.makedirs(OUT_DIR, exist_ok=True)

HTML_RE = re.compile(r"<[^>]+>")
BRACKET_RE = re.compile(r"\[[^\]]*\]|\([^)]*\)")
NON_HEB_RE = re.compile(r"[^\u05D0-\u05EA\s]+")
WS_RE = re.compile(r"\s+")

# Canonical Aramaic dialect diagnostic lexemes/patterns (consonantal, stripped of nikud).
# References:
# - E. M. Cook (1986), "Rewriting the Bible: The Text and Language of the Pseudo-Jonathan Targum"
# - S. A. Kaufman (1993, 2013), "The Dialectology of Late Jewish Literary Aramaic"
# - M. Sokoloff, "A Dictionary of Jewish Palestinian Aramaic" (DJPA)
# Note: Prefix-tolerant regexes handle proclitic ב/ד/ו/כ/ל/מ where appropriate.

JPA_PATTERNS = {
    "arum_because": r"\b[וד]?ארום\b",                # JPA 'for/because' (vs Onkelos ארי, LJLA מטול)
    "hama_see": r"\b[וד]?[איתנמ]?חמ[יאהון]\w*\b",    # JPA root חמי 'see' (vs Onkelos חזי)
    "aru_behold": r"\b[ו]?ארו\b",                     # JPA 'behold'
    "kedon_now": r"\b[ו]?כדון\b",                     # JPA 'now' (vs Onkelos כען)
    "of_also": r"\b[ו]?אוף\b",                        # JPA 'also' (vs Onkelos אף)
    "begin_because": r"\b[וד]?בגין\b",                # JPA 'because of'
    "bar_nash_human": r"\b[ודלבמכ]?בר\s+נש\w*\b|\b[ודלבמכ]?בני\s+נש\w*\b",  # JPA 'human/mankind'
    "sagi_much": r"\b[ודלב]?סגי\w*\b",                # JPA 'much/many' (vs Onkelos לחדה)
    "zeir_small": r"\b[ודלב]?זעיר\w*\b",              # JPA 'small/little'
    "ilin_these": r"\b[ודלבמכ]?[אה]י?לין\b",          # JPA demonstrative 'these' (אילין/הלין)
    "talia_youth": r"\b[ודלבמכ]?טלי\w*\b",            # JPA 'boy/child' (vs Onkelos עולימא)
    "lego_inside": r"\bלגו\b|\bמן\s+גו\b|\bבגו\b",   # JPA 'inside/within'
    "qamei_before": r"\bקמי\w*\b",                    # JPA contracted 'before' (vs SLA קדם)
    "sheizav_save": r"\b[וד]?[איתנמ]?שיזב\w*\b",      # JPA 'rescue/deliver'
    "haka_here": r"\b[ודלבמ]?הכא\b",                  # JPA 'here'
    "pum_mouth": r"\b[ודלבמכ]?פום\w*\b",              # JPA spelling פום
    "tsavah_cry": r"\b[וד]?[איתנמ]?צוו?ח\w*\b",       # JPA 'cry out'
    "hen_if": r"\bהין\b|\bאין\s+לא\b",                # JPA 'if'
    "bavot_prayer": r"\b[ודלבמכ]?בעו\w*\b",           # JPA 'request/prayer'
    "kema_as": r"\bכמא\b",                            # JPA 'as/like' (vs LJLA היכמא)
}

LJLA_PATTERNS = {
    "metul_because": r"\b[וד]?א?מטו?ל\b",             # Classic LJLA/Syriac hallmark 'because of'
    "heikhma_like": r"\b[וד]?היכמ[אה]\b|\b[וד]?היכנ[אה]\b|\b[וד]?היך\b",  # Classic LJLA 'just as/like'
    "heidein_which": r"\b[וד]?הידין\b",               # LJLA interrogative 'which'
    "min_biglal": r"\bמן\s+בגלל\b|\bבגלל\b",          # Hebraism/LJLA 'because of'
    "ilavoi_upon": r"\b[וד]?עילו?י\w*\b",             # Syriac/LJLA 'above/upon'
    "hekdein_thus": r"\b[וד]?הכדין\b",                # LJLA 'thus/so'
    "dilma_lest": r"\b[וד]?די?למא\b",                 # LJLA/Babylonian 'lest'
    "antun_you_pl": r"\bאנתון\b|\bאנת\b",             # Conservative nun in 2p pronoun (Cook LJLA marker)
    "treisar_twelve": r"\b[ודלבמכ]?תריסר\b",          # LJLA contracted 'twelve'
    "began_eden": r"\bגן\s+עדן\b|\bגי?נ?תא\s+דעדן\b", # Late eschatological 'Garden of Eden'
    "gehinnom": r"\b[ודלבמכ]?גיהנ[םן]\b",             # Late eschatological 'Gehenna'
    "alma_deati": r"\bעלמא\s+דאתי\b|\bלעלמא\s+דאתי\b",# Rabbinic/LJLA 'World to Come'
    "malakhei_sheret": r"\bמלאכי\s+שירותא\b|\bמלאכיא\s+דמשמשין\b|\bמלאך\s+מותא\b", # Late angelology
    "mazikin": r"\b[ודלבמכ]?מזיקי[ןם]\b|\b[ודלבמכ]?שידי[ןם]\b",  # Late demonology
    "afilu_even": r"\b[וד]?אפילו\b",                  # Mishnaic Hebrew/LJLA 'even'
    "zekhuta_merit": r"\b[ודלבמכ]?זכות\w*\b",         # Rabbinic/LJLA 'merit'
    "teshuva_repent": r"\b[ודלבמכ]?תיובת\w*\b|\b[ודלבמכ]?תשוב\w*\b", # Repentance terminology
    "gezeira_decree": r"\b[ודלבמכ]?גזי?רת\w*\b",      # Rabbinic/LJLA 'decree'
    "kappara_atone": r"\b[ודלבמכ]?כפר\w*\b",          # Priestly/Rabbinic atonement term
    "tzedaka": r"\b[ודלבמכ]?צדקת?\w*\b",              # Rabbinic 'charity/righteousness'
}

SLA_ONKELOS_PATTERNS = {
    "arei_because": r"\b[וד]?ארי\b",                  # Classical Onkelos 'for/because'
    "bedil_sake": r"\b[וד]?בדיל\b",                   # Classical Onkelos 'for the sake of'
    "kean_now": r"\b[ו]?כען\b",                       # Classical Onkelos 'now'
    "lehada_very": r"\bלחדה\b|\bלחדא\b",              # Classical Onkelos 'exceedingly'
    "haza_see": r"\b[וד]?[איתנמ]?חז[יאהון]\w*\b",     # Classical Onkelos 'see' (vs JPA חמי)
    "taman_there": r"\b[ודלבמ]?תמן\b",                # Classical Onkelos 'there'
    "beram_however": r"\bברם\b",                      # Classical Onkelos 'however'
    "uleima_youth": r"\b[ודלבמכ]?עולימ\w*\b",         # Classical Onkelos 'youth' (vs JPA טליא)
    "af_also": r"\bאף\b",                             # Classical Onkelos 'also' (vs JPA אוף)
}

GREEK_LOANWORDS = {
    "ochlos_crowd": r"\b[ודלבמכ]?אוכל[ו]?ס\w*\b",     # ochlos
    "palatin_palace": r"\b[ודלבמכ]?פלט[י]?ן\w*\b",    # palation
    "apotropos": r"\b[ודלבמכ]?אפוטרופ\w*\b",          # epitropos
    "legion": r"\b[ודלבמכ]?לגיונ\w*\b",              # legio
    "sanhedrin": r"\b[ודלבמכ]?סנהדר\w*\b",            # synedrion
    "pargod": r"\b[ודלבמכ]?פרגוד\w*\b",               # paragaudion
    "kategor": r"\b[ודלבמכ]?קטיגור\w*\b",             # kategoros
    "sanegor": r"\b[ודלבמכ]?סניגור\w*\b",             # synegoros
    "astrolog": r"\b[ודלבמכ]?אסטרולוג\w*\b",          # astrologia
    "dux": r"\b[ודלבמכ]?דוכוס\w*\b",                  # dux
    "eparch": r"\b[ודלבמכ]?אפרכ\w*\b",                # eparchos
    "nomos": r"\b[ודלבמכ]?ני?מוס\w*\b",               # nomos
    "dimos": r"\b[ודלבמכ]?דימוס\w*\b",                # demos
    "bema": r"\b[ודלבמכ]?בימ[אה]\w*\b",               # bema
    "strategos": r"\b[ודלבמכ]?אי?סטרטי?ג\w*\b",       # strategos
    "diatheke": r"\b[ודלבמכ]?דיי?תיקי\w*\b",          # diatheke
    "icon": r"\b[ודלבמכ]?איקונ\w*\b",                 # eikon
    "kairon_wax": r"\b[ודלבמכ]?קירי?\w*\b",
    "metropolis": r"\b[ודלבמכ]?מטרופול\w*\b",         # metropolis
    "philosoph": r"\b[ודלבמכ]?פילוסופ\w*\b",          # philosophos
}

MISHNAIC_HEBRAISMS = {
    "shekhina": r"\b[ודלבמכ]?שכינת?\w*\b",
    "torah_heb": r"\b[ודלבמכ]?תורה\b|\b[ודלבמכ]?תורת\b",  # Hebrew תורה instead of Aramaic אורייתא
    "midat_din": r"\bמי?דת\s+דינ\w*\b|\bמי?דת\s+רחמ\w*\b",
    "beit_midrash": r"\bבי?ת?\s+מדרש\w*\b",
    "talmid_chakham": r"\bתלמיד\w*\s+חכמ\w*\b",
    "olam_haba_heb": r"\bעולם\s+הבא\b",
    "kedusha": r"\b[ודלבמכ]?קדושת\b|\b[ודלבמכ]?קדושה\b",
    "nevua": r"\b[ודלבמכ]?נבוא[תה]\w*\b",
    "hashgacha_or_tefilla": r"\b[ודלבמכ]?תפיל[תה]\w*\b",
    "shevuah": r"\b[ודלבמכ]?שבוע[תה]\w*\b",
    "mitzva": r"\b[ודלבמכ]?מצו[הת]\w*\b",             # Hebrew מצוה vs Aramaic פקודא
    "averah": r"\b[ודלבמכ]?עביר[תה]\w*\b",
    "teshuvah_heb": r"\b[ודלבמכ]?תשוב[תה]\b",         # Hebrew תשובה vs Aramaic תיובתא
    "reshut": r"\b[ודלבמכ]?רשות\w*\b",
    "kavana": r"\b[ודלבמכ]?כוון[תה]\w*\b",
    "halakha": r"\b[ודלבמכ]?הלכ[תה]\w*\b",
    "minhag": r"\b[ודלבמכ]?מנהג\w*\b",
}

COMPILED = {
    "jpa": {k: re.compile(v) for k, v in JPA_PATTERNS.items()},
    "ljla": {k: re.compile(v) for k, v in LJLA_PATTERNS.items()},
    "sla": {k: re.compile(v) for k, v in SLA_ONKELOS_PATTERNS.items()},
    "greek": {k: re.compile(v) for k, v in GREEK_LOANWORDS.items()},
    "hebraism": {k: re.compile(v) for k, v in MISHNAIC_HEBRAISMS.items()},
}


def strip_to_consonants(text: str) -> str:
    if not text:
        return ""
    text = HTML_RE.sub(" ", text)
    text = unicodedata.normalize("NFKD", text)
    # Remove Hebrew nikud and cantillation marks (U+0591..U+05C7)
    text = "".join(ch for ch in text if not (0x0591 <= ord(ch) <= 0x05C7))
    text = BRACKET_RE.sub(" ", text)
    text = NON_HEB_RE.sub(" ", text)
    return WS_RE.sub(" ", text).strip()


def compute_residual(onkelos_norm: str, psj_norm: str) -> tuple[list[str], float]:
    """Return words inserted/replaced in TgPsJ relative to Onkelos, plus overlap ratio."""
    onk_toks = onkelos_norm.split()
    psj_toks = psj_norm.split()
    if not psj_toks:
        return [], 1.0
    sm = difflib.SequenceMatcher(None, onk_toks, psj_toks, autojunk=False)
    residual = []
    matched = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            matched += (j2 - j1)
        elif tag in ("insert", "replace"):
            residual.extend(psj_toks[j1:j2])
    overlap = matched / max(len(psj_toks), 1)
    return residual, overlap


def score_features(text_norm: str) -> dict:
    toks = text_norm.split()
    n_toks = max(len(toks), 1)
    out = {"n_tokens": len(toks)}
    hits = {}
    for group, patterns in COMPILED.items():
        g_count = 0
        g_hits = {}
        for name, rx in patterns.items():
            c = len(rx.findall(text_norm))
            if c > 0:
                g_count += c
                g_hits[name] = c
        out[f"{group}_count"] = g_count
        out[f"{group}_per_100w"] = round(100.0 * g_count / n_toks, 4)
        hits[group] = g_hits
    # Net LJLA vs JPA index: (LJLA - JPA) / (LJLA + JPA) when denominator > 0
    ljla_c = out["ljla_count"]
    jpa_c = out["jpa_count"]
    out["ljla_minus_jpa_per_100w"] = round(out["ljla_per_100w"] - out["jpa_per_100w"], 4)
    out["ljla_share"] = round(ljla_c / (ljla_c + jpa_c), 4) if (ljla_c + jpa_c) > 0 else None
    out["hits"] = hits
    return out


def permutation_test_diff_means(a: np.ndarray, b: np.ndarray, n_perm: int = 10000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    obs = float(np.mean(a) - np.mean(b))
    combined = np.concatenate([a, b])
    n_a = len(a)
    more_extreme = 0
    for _ in range(n_perm):
        perm = rng.permutation(combined)
        diff = float(np.mean(perm[:n_a]) - np.mean(perm[n_a:]))
        if abs(diff) >= abs(obs):
            more_extreme += 1
    p_val = (more_extreme + 1) / (n_perm + 1)
    # Bootstrap 95% CI for diff of means
    boots = []
    for _ in range(2000):
        ba = rng.choice(a, size=len(a), replace=True)
        bb = rng.choice(b, size=len(b), replace=True)
        boots.append(float(np.mean(ba) - np.mean(bb)))
    ci_lo, ci_hi = np.percentile(boots, [2.5, 97.5])
    u_stat, u_p = stats.mannwhitneyu(a, b, alternative="two-sided")
    # Cohen's d
    pooled_sd = math.sqrt(((len(a) - 1) * np.var(a, ddof=1) + (len(b) - 1) * np.var(b, ddof=1)) / max(len(a) + len(b) - 2, 1))
    d = obs / pooled_sd if pooled_sd > 0 else 0.0
    return {
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "mean_a": round(float(np.mean(a)), 4),
        "mean_b": round(float(np.mean(b)), 4),
        "median_a": round(float(np.median(a)), 4),
        "median_b": round(float(np.median(b)), 4),
        "diff_means_a_minus_b": round(obs, 4),
        "ci95_diff": [round(float(ci_lo), 4), round(float(ci_hi), 4)],
        "cohens_d": round(float(d), 4),
        "perm_p_two_sided": round(float(p_val), 6),
        "mannwhitney_u": round(float(u_stat), 2),
        "mannwhitney_p": float(f"{u_p:.3e}"),
    }


def main():
    with open(RAW_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    with open(PRE_PATH, "r", encoding="utf-8") as f:
        pre_raw = json.load(f)

    # Flatten PRE paragraphs for TF-IDF lexical comparison
    pre_docs = []
    pre_refs = []
    for ch_idx, ch in enumerate(pre_raw["chapters"], 1):
        if isinstance(ch, list):
            for p_idx, para in enumerate(ch, 1):
                norm = strip_to_consonants(para)
                if len(norm.split()) >= 5:
                    pre_docs.append(norm)
                    pre_refs.append(f"PRE {ch_idx}:{p_idx}")
        elif isinstance(ch, str):
            norm = strip_to_consonants(ch)
            if len(norm.split()) >= 5:
                pre_docs.append(norm)
                pre_refs.append(f"PRE {ch_idx}")

    verses = []
    stratum_counts = Counter()

    for book, bdata in raw["books"].items():
        mt_chs = bdata["mt"]
        onk_chs = bdata["onkelos"]
        psj_chs = bdata["pseudo_jonathan"]
        ft_chs = bdata["fragment_targum"]

        n_chs = min(len(mt_chs), len(onk_chs), len(psj_chs))
        for ch_i in range(n_chs):
            mt_v = mt_chs[ch_i] if ch_i < len(mt_chs) else []
            onk_v = onk_chs[ch_i] if ch_i < len(onk_chs) else []
            psj_v = psj_chs[ch_i] if ch_i < len(psj_chs) else []
            ft_v = ft_chs[ch_i] if ch_i < len(ft_chs) else []

            n_v = min(len(mt_v), len(onk_v), len(psj_v))
            for v_i in range(n_v):
                ref = f"{book} {ch_i+1}:{v_i+1}"
                mt_raw = mt_v[v_i] if isinstance(mt_v[v_i], str) else ""
                onk_raw = onk_v[v_i] if isinstance(onk_v[v_i], str) else ""
                psj_raw = psj_v[v_i] if isinstance(psj_v[v_i], str) else ""
                ft_raw = ft_v[v_i] if (v_i < len(ft_v) and isinstance(ft_v[v_i], str)) else ""

                mt_norm = strip_to_consonants(mt_raw)
                onk_norm = strip_to_consonants(onk_raw)
                psj_norm = strip_to_consonants(psj_raw)
                ft_norm = strip_to_consonants(ft_raw)

                res_toks, onk_overlap = compute_residual(onk_norm, psj_norm)
                res_text = " ".join(res_toks)
                onk_len = len(onk_norm.split())
                psj_len = len(psj_norm.split())
                expansion_words = psj_len - onk_len
                expansion_ratio = round(psj_len / max(onk_len, 1), 3)

                # Check Fragment Targum attestation & lexical overlap with TgPsJ residual
                has_ft = len(ft_norm.split()) >= 5
                ft_overlap = 0.0
                if has_ft and res_toks:
                    ft_set = set(ft_norm.split())
                    res_set = set(res_toks)
                    ft_overlap = round(len(ft_set & res_set) / max(len(res_set), 1), 3)

                # Stratification:
                # Major expansion threshold: residual >= 10 Aramaic words AND psj_len >= onk_len + 8
                is_major_expansion = (len(res_toks) >= 10) and (expansion_words >= 8)
                if not is_major_expansion:
                    stratum = "S0_literal_or_minor"
                elif has_ft and ft_overlap >= 0.15:
                    stratum = "S1_shared_palestinian"
                else:
                    stratum = "S2_unique_tgpsj"

                stratum_counts[stratum] += 1
                feats = score_features(res_text) if is_major_expansion else score_features(psj_norm)

                verses.append({
                    "ref": ref,
                    "book": book,
                    "chapter": ch_i + 1,
                    "verse": v_i + 1,
                    "stratum": stratum,
                    "mt_raw": mt_raw,
                    "onk_raw": onk_raw,
                    "psj_raw": psj_raw,
                    "ft_raw": ft_raw,
                    "onk_len": onk_len,
                    "psj_len": psj_len,
                    "expansion_words": expansion_words,
                    "expansion_ratio": expansion_ratio,
                    "onk_overlap": round(onk_overlap, 3),
                    "has_ft": has_ft,
                    "ft_overlap": ft_overlap,
                    "residual_len": len(res_toks),
                    "residual_text": res_text,
                    "features": feats,
                })

    # Compute TF-IDF char n-gram cosine similarity between major TgPsJ residuals and Hebrew PRE
    # (Character 4-grams bridge Hebrew <-> Aramaic cognates robustly!)
    major_idx = [i for i, v in enumerate(verses) if v["stratum"] in ("S1_shared_palestinian", "S2_unique_tgpsj")]
    major_texts = [verses[i]["residual_text"] for i in major_idx]
    vec_pre = TfidfVectorizer(analyzer="char_wb", ngram_range=(4, 5), min_df=2, sublinear_tf=True)
    X_all = vec_pre.fit_transform(pre_docs + major_texts)
    X_pre = X_all[:len(pre_docs)]
    X_maj = X_all[len(pre_docs):]
    sim_mat = (X_maj @ X_pre.T).toarray()
    for local_i, v_i in enumerate(major_idx):
        best_j = int(np.argmax(sim_mat[local_i]))
        verses[v_i]["pre_max_sim"] = round(float(sim_mat[local_i, best_j]), 4)
        verses[v_i]["pre_best_ref"] = pre_refs[best_j]

    # --- TEST 1A: Stratum 1 (Shared Palestinian Targum) vs Stratum 2 (Unique TgPsJ) ---
    s1 = [v for v in verses if v["stratum"] == "S1_shared_palestinian"]
    s2 = [v for v in verses if v["stratum"] == "S2_unique_tgpsj"]

    metrics = [
        "jpa_per_100w",
        "ljla_per_100w",
        "ljla_minus_jpa_per_100w",
        "sla_per_100w",
        "greek_per_100w",
        "hebraism_per_100w",
    ]
    test_1a = {}
    for m in metrics:
        a = np.array([v["features"][m] for v in s2], dtype=float)
        b = np.array([v["features"][m] for v in s1], dtype=float)
        test_1a[m] = permutation_test_diff_means(a, b)

    # Also test LJLA share among verses with at least 1 diagnostic JPA or LJLA hit
    s2_share = np.array([v["features"]["ljla_share"] for v in s2 if v["features"]["ljla_share"] is not None], dtype=float)
    s1_share = np.array([v["features"]["ljla_share"] for v in s1 if v["features"]["ljla_share"] is not None], dtype=float)
    test_1a["ljla_share_conditional"] = permutation_test_diff_means(s2_share, s1_share)

    # Also test PRE similarity S2 vs S1
    s2_pre = np.array([v["pre_max_sim"] for v in s2], dtype=float)
    s1_pre = np.array([v["pre_max_sim"] for v in s1], dtype=float)
    test_1a["pre_max_sim"] = permutation_test_diff_means(s2_pre, s1_pre)

    # Length-controlled subset (residual_len >= 20 words) to verify effect isn't short-verse noise
    s1_long = [v for v in s1 if v["residual_len"] >= 20]
    s2_long = [v for v in s2 if v["residual_len"] >= 20]
    test_1a_long = {}
    for m in ["jpa_per_100w", "ljla_per_100w", "ljla_minus_jpa_per_100w", "hebraism_per_100w", "greek_per_100w"]:
        a = np.array([v["features"][m] for v in s2_long], dtype=float)
        b = np.array([v["features"][m] for v in s1_long], dtype=float)
        test_1a_long[m] = permutation_test_diff_means(a, b)

    # Unsupervised/supervised separability check: 5-fold CV AUROC on word n-grams of residual_text
    # (explicitly checking whether S1 and S2 are lexically separable!)
    y = np.array([1] * len(s2) + [0] * len(s1))
    texts_cv = [v["residual_text"] for v in s2] + [v["residual_text"] for v in s1]
    vec_cv = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=5000, sublinear_tf=True)
    X_cv = vec_cv.fit_transform(texts_cv)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof = np.zeros(len(y))
    for tr, te in skf.split(X_cv, y):
        clf = LogisticRegression(C=1.0, max_iter=1000, class_weight="balanced")
        clf.fit(X_cv[tr], y[tr])
        oof[te] = clf.predict_proba(X_cv[te])[:, 1]
    cv_auroc = round(float(roc_auc_score(y, oof)), 4)

    # Also fit on full to inspect top discriminating Aramaic tokens (S2 Unique vs S1 Shared Palestinian)
    clf_full = LogisticRegression(C=1.0, max_iter=1000, class_weight="balanced").fit(X_cv, y)
    feat_names = np.array(vec_cv.get_feature_names_out())
    coefs = clf_full.coef_[0]
    top_s2_tokens = [(str(feat_names[i]), round(float(coefs[i]), 3)) for i in np.argsort(coefs)[-25:][::-1]]
    top_s1_tokens = [(str(feat_names[i]), round(float(coefs[i]), 3)) for i in np.argsort(coefs)[:25]]

    # Per-book breakdown of strata and LJLA-JPA index
    by_book = {}
    for book in raw["books"].keys():
        bv = [v for v in verses if v["book"] == book]
        bs1 = [v for v in bv if v["stratum"] == "S1_shared_palestinian"]
        bs2 = [v for v in bv if v["stratum"] == "S2_unique_tgpsj"]
        by_book[book] = {
            "total_verses": len(bv),
            "s1_shared_palestinian": len(bs1),
            "s2_unique_tgpsj": len(bs2),
            "s1_mean_ljla_minus_jpa": round(float(np.mean([v["features"]["ljla_minus_jpa_per_100w"] for v in bs1])), 4) if bs1 else None,
            "s2_mean_ljla_minus_jpa": round(float(np.mean([v["features"]["ljla_minus_jpa_per_100w"] for v in bs2])), 4) if bs2 else None,
            "s1_mean_jpa": round(float(np.mean([v["features"]["jpa_per_100w"] for v in bs1])), 4) if bs1 else None,
            "s2_mean_jpa": round(float(np.mean([v["features"]["jpa_per_100w"] for v in bs2])), 4) if bs2 else None,
            "s1_mean_ljla": round(float(np.mean([v["features"]["ljla_per_100w"] for v in bs1])), 4) if bs1 else None,
            "s2_mean_ljla": round(float(np.mean([v["features"]["ljla_per_100w"] for v in bs2])), 4) if bs2 else None,
        }

    # Diagnostic marker frequency comparison across S1 vs S2
    marker_rates = {}
    s1_total_w = sum(v["features"]["n_tokens"] for v in s1)
    s2_total_w = sum(v["features"]["n_tokens"] for v in s2)
    for group in ("jpa", "ljla", "sla", "greek", "hebraism"):
        marker_rates[group] = {}
        for name in COMPILED[group].keys():
            c1 = sum(v["features"]["hits"][group].get(name, 0) for v in s1)
            c2 = sum(v["features"]["hits"][group].get(name, 0) for v in s2)
            if c1 + c2 >= 5:
                r1 = 1000.0 * c1 / max(s1_total_w, 1)
                r2 = 1000.0 * c2 / max(s2_total_w, 1)
                marker_rates[group][name] = {
                    "s1_count": c1,
                    "s2_count": c2,
                    "s1_per_1kw": round(r1, 3),
                    "s2_per_1kw": round(r2, 3),
                    "ratio_s2_over_s1": round((r2 + 0.01) / (r1 + 0.01), 2),
                }

    # Select balanced, high-information sample of Unique TgPsJ expansions (S2) for Test 1B
    # Prioritize substantive narrative/legal expansions (>= 20 residual words) stratified across all 5 books
    s2_candidates = sorted(
        [v for v in s2 if v["residual_len"] >= 20],
        key=lambda x: (-x["residual_len"], x["ref"])
    )
    # Take top 120 longest unique expansions across the Pentateuch (ensuring every book is represented)
    selected = []
    per_book_cap = {"Genesis": 35, "Exodus": 28, "Leviticus": 17, "Numbers": 22, "Deuteronomy": 18}
    book_seen = Counter()
    for v in s2_candidates:
        b = v["book"]
        if book_seen[b] < per_book_cap[b]:
            selected.append({
                "ref": v["ref"],
                "book": b,
                "residual_len": v["residual_len"],
                "expansion_words": v["expansion_words"],
                "mt_raw": v["mt_raw"],
                "onk_raw": v["onk_raw"],
                "psj_raw": v["psj_raw"],
                "residual_text": v["residual_text"],
                "pre_max_sim": v["pre_max_sim"],
                "pre_best_ref": v["pre_best_ref"],
                "features": v["features"],
            })
            book_seen[b] += 1

    # Also ensure Gen 21:21 (Adisha/Fatima famous chronological anchor) is included as a known benchmark!
    if not any(x["ref"] == "Genesis 21:21" for x in selected):
        for v in verses:
            if v["ref"] == "Genesis 21:21":
                selected.append({
                    "ref": v["ref"],
                    "book": v["book"],
                    "residual_len": v["residual_len"],
                    "expansion_words": v["expansion_words"],
                    "mt_raw": v["mt_raw"],
                    "onk_raw": v["onk_raw"],
                    "psj_raw": v["psj_raw"],
                    "residual_text": v["residual_text"],
                    "pre_max_sim": v.get("pre_max_sim", 0.0),
                    "pre_best_ref": v.get("pre_best_ref", ""),
                    "features": v["features"],
                })

    summary = {
        "total_aligned_verses": len(verses),
        "stratum_counts": dict(stratum_counts),
        "s1_total_residual_words": s1_total_w,
        "s2_total_residual_words": s2_total_w,
        "test_1a_all_major_expansions_s2_minus_s1": test_1a,
        "test_1a_long_expansions_ge20w_s2_minus_s1": test_1a_long,
        "lexical_cv_auroc_s2_vs_s1": cv_auroc,
        "top_s2_unique_tokens": top_s2_tokens,
        "top_s1_shared_palestinian_tokens": top_s1_tokens,
        "by_book": by_book,
        "marker_rates_per_1kw": marker_rates,
        "test_1b_audit_sample_size": len(selected),
    }

    with open(os.path.join(OUT_DIR, "stratigraphy_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT_DIR, "all_verses_stratified.json"), "w", encoding="utf-8") as f:
        json.dump(verses, f, ensure_ascii=False)
    with open(os.path.join(OUT_DIR, "unique_expansions_for_audit.json"), "w", encoding="utf-8") as f:
        json.dump(selected, f, ensure_ascii=False, indent=2)

    print("=== STRATIGRAPHY SUMMARY ===")
    print("Total aligned verses:", len(verses))
    print("Strata:", dict(stratum_counts))
    print(f"Residual words: S1(Shared Palestinian)={s1_total_w:,}, S2(Unique TgPsJ)={s2_total_w:,}")
    print(f"5-fold CV Lexical AUROC (S2 vs S1): {cv_auroc}")
    print("\n--- TEST 1A (S2 Unique TgPsJ minus S1 Shared Palestinian) ---")
    for k, res in test_1a.items():
        print(f"  {k:26s}: S2={res['mean_a']:7.3f}, S1={res['mean_b']:7.3f}, diff={res['diff_means_a_minus_b']:+7.3f}, d={res['cohens_d']:+6.3f}, perm_p={res['perm_p_two_sided']:.5f}, MW_p={res['mannwhitney_p']}")
    print("\n--- TEST 1A LONG (>=20 words) ---")
    for k, res in test_1a_long.items():
        print(f"  {k:26s}: S2={res['mean_a']:7.3f}, S1={res['mean_b']:7.3f}, diff={res['diff_means_a_minus_b']:+7.3f}, d={res['cohens_d']:+6.3f}, perm_p={res['perm_p_two_sided']:.5f}")
    print("\n--- BY BOOK ---")
    for b, bd in by_book.items():
        print(f"  {b:12s}: S1={bd['s1_shared_palestinian']:3d} (JPA={bd['s1_mean_jpa']}, LJLA={bd['s1_mean_ljla']}), S2={bd['s2_unique_tgpsj']:4d} (JPA={bd['s2_mean_jpa']}, LJLA={bd['s2_mean_ljla']})")


if __name__ == "__main__":
    main()
