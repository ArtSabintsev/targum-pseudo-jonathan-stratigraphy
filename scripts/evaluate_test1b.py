#!/usr/bin/env python3
"""
Test 1B: Evaluates blinded dual-model (Antigravity + Grok) source-era classifications
on 80 major Unique TgPsJ (Stratum 2) expansions, runs a Grok adversarial falsification
pass on consensus EARLY_2T_TANNAITIC and LATE_PRE_GEONIC verses, and tests whether
EARLY vs LATE Unique TgPsJ expansions differ statistically in deterministic Aramaic
dialect metrics (Pure Morphosyntactic LJLA, Full LJLA, JPA, Hebraisms, Greek loans).
"""
import concurrent.futures
import json
import math
import os
import re
import subprocess
from collections import Counter

import numpy as np
from scipy import stats
from sklearn.metrics import cohen_kappa_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL_S2_PATH = os.path.join(ROOT, "data", "processed", "unique_expansions_for_audit.json")
AGY_PATH = os.path.join(ROOT, "data", "processed", "test1b_antigravity_blind.json")
GROK_PATH = os.path.join(ROOT, "data", "processed", "test1b_grok_blind.json")
OUT_PATH = os.path.join(ROOT, "data", "processed", "test1b_results.json")

# Strictly pure morphosyntactic / grammatical LJLA function words (zero theological/topical nouns!)
# Based on Cook (1986) & Kaufman LJLA dialectology, plus empirically validated S2 grammatical hallmarks.
PURE_LJLA_GRAMMAR_PATTERNS = {
    "metul_because": re.compile(r"\b[וד]?א?מטו?ל\b"),
    "heikhma_like": re.compile(r"\b[וד]?היכמ[אה]\b|\b[וד]?היכנ[אה]\b|\b[וד]?היך\b"),
    "heidein_which": re.compile(r"\b[וד]?הידין\b"),
    "ilavoi_upon": re.compile(r"\b[וד]?עילו?י\w*\b"),
    "hekdein_thus": re.compile(r"\b[וד]?הכדין\b"),
    "afilu_even": re.compile(r"\b[וד]?אפילו\b"),
    "treisar_twelve": re.compile(r"\b[ודלבמכ]?תריסר\b"),
    "min_yad_immediately": re.compile(r"\b[וד]?מן\s+יד\b"),
}

# Strictly pure classical JPA function words (excluding 'arum' which Cook/Kaufman note
# TgPsJ artificially retains across late passages as a pseudo-Palestinian filler!)
PURE_JPA_NON_ARUM_PATTERNS = {
    "hama_see": re.compile(r"\b[וד]?[איתנמ]?חמ[יאהון]\w*\b"),
    "aru_behold": re.compile(r"\b[ו]?ארו\b"),
    "kedon_now": re.compile(r"\b[ו]?כדון\b"),
    "begin_because": re.compile(r"\b[וד]?בגין\b"),
    "ilin_these": re.compile(r"\b[ודלבמכ]?[אה]י?לין\b"),
    "qamei_before": re.compile(r"\bקמי\w*\b"),
    "lego_inside": re.compile(r"\bלגו\b|\bמן\s+גו\b|\bבגו\b"),
    "talia_youth": re.compile(r"\b[ודלבמכ]?טלי\w*\b"),
    "sagi_much": re.compile(r"\b[ודלב]?סגי\w*\b"),
    "zeir_small": re.compile(r"\b[ודלב]?זעיר\w*\b"),
    "haka_here": re.compile(r"\b[ודלבמ]?הכא\b"),
    "kema_as": re.compile(r"\bכמא\b"),
}


def score_pure_grammar(residual_text: str) -> dict:
    toks = residual_text.split()
    n = max(len(toks), 1)
    ljla_c = sum(len(rx.findall(residual_text)) for rx in PURE_LJLA_GRAMMAR_PATTERNS.values())
    jpa_c = sum(len(rx.findall(residual_text)) for rx in PURE_JPA_NON_ARUM_PATTERNS.values())
    return {
        "pure_ljla_count": ljla_c,
        "pure_ljla_per_100w": round(100.0 * ljla_c / n, 4),
        "pure_jpa_non_arum_count": jpa_c,
        "pure_jpa_non_arum_per_100w": round(100.0 * jpa_c / n, 4),
    }


def perm_test(a: np.ndarray, b: np.ndarray, n_perm: int = 10000, seed: int = 42) -> dict:
    if len(a) < 2 or len(b) < 2:
        return {"error": "insufficient_n", "n_a": int(len(a)), "n_b": int(len(b))}
    rng = np.random.default_rng(seed)
    obs = float(np.mean(a) - np.mean(b))
    combined = np.concatenate([a, b])
    na = len(a)
    extreme = 0
    for _ in range(n_perm):
        p = rng.permutation(combined)
        if abs(float(np.mean(p[:na]) - np.mean(p[na:]))) >= abs(obs):
            extreme += 1
    p_val = (extreme + 1) / (n_perm + 1)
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
        "cohens_d": round(float(d), 4),
        "perm_p_two_sided": round(float(p_val), 6),
        "mannwhitney_p": float(f"{mw_p:.3e}"),
    }


def run_grok_adversarial_check(args) -> dict[str, dict]:
    """Ask Grok to try to FALSIFY every consensus EARLY_2T_TANNAITIC and LATE_PRE_GEONIC dating."""
    bidx, items = args
    if not items:
        return {}
    cdir = os.path.join(ROOT, "data", "processed", "grok_adv_cache")
    os.makedirs(cdir, exist_ok=True)
    cpath = os.path.join(cdir, f"adv_{bidx:02d}.json")
    if os.path.exists(cpath):
        return {x["ref"]: x for x in json.load(open(cpath, "r", encoding="utf-8"))}

    import tempfile, unicodedata
    def strip_n(s):
        s = re.sub(r"<[^>]+>|&nbsp;", " ", s or "")
        s = "".join(c for c in unicodedata.normalize("NFKD", s) if not (0x0591 <= ord(c) <= 0x05C7))
        return re.sub(r"\s+", " ", s).strip()
    compact = [
        {
            "ref": x["ref"],
            "assigned_label": x["assigned_label"],
            "antigravity_parallel": x["antigravity_parallel"],
            "grok_parallel": x["grok_parallel"],
            "psj_excerpt": strip_n(x["psj_aramaic"])[:260],
        }
        for x in items
    ]
    prompt = """Hostile peer reviewer in Targumic & Rabbinic Philology.
Try to FALSIFY the assigned dating of each Targum Pseudo-Jonathan expansion below:
- If LATE_PRE_GEONIC: try to cite an explicit Classical Amoraic (Bereshit/Vayikra Rabbah, Yerushalmi, Bavli) or Tannaitic/2T parallel.
- If EARLY_2T_TANNAITIC: try to prove it actually originates in late midrash (PRE/Tanchuma) or is merely a generic biblical inference.

Return ONLY a valid JSON array (no markdown fences):
[{"ref": "...", "verdict": "SURVIVES|DOWNGRADE_TO_AMORAIC|DOWNGRADE_TO_UNCERTAIN|FLIP_TO_EARLY|FLIP_TO_LATE", "counter_citation": "citation or none", "note": "1 short sentence"}]

ITEMS:
""" + json.dumps(compact, ensure_ascii=False)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
        tf.write(prompt)
        pf = tf.name
    try:
        res = subprocess.run(
            ["/Users/arthur/.local/bin/grok", "--no-memory", "--disable-web-search", "--tools", "", "--reasoning-effort", "low", "--prompt-file", pf],
            capture_output=True, text=True, timeout=240
        )
        if res.returncode != 0:
            raise RuntimeError(f"Grok adversarial audit failed: {res.stderr[:400]}")
        m = re.search(r"\[\s*\{.*\}\s*\]", res.stdout, re.S)
        if not m:
            raise ValueError(f"No JSON array from adversarial Grok:\n{res.stdout[:500]}")
        parsed = json.loads(m.group(0))
        with open(cpath, "w", encoding="utf-8") as f:
            json.dump(parsed, f, ensure_ascii=False, indent=2)
        print(f"Adversarial batch {bidx:02d} done ({len(parsed)} items)", flush=True)
        return {x["ref"]: x for x in parsed}
    finally:
        if os.path.exists(pf):
            os.unlink(pf)


def main():
    with open(FULL_S2_PATH, "r", encoding="utf-8") as f:
        s2_map = {x["ref"]: x for x in json.load(f)}
    with open(AGY_PATH, "r", encoding="utf-8") as f:
        agy_map = {x["ref"]: x for x in json.load(f)}
    with open(GROK_PATH, "r", encoding="utf-8") as f:
        grok_map = {x["ref"]: x for x in json.load(f)}

    # Also compute Pure Morphosyntactic LJLA on ALL S1 vs S2 from all_verses_stratified.json!
    with open(os.path.join(ROOT, "data", "processed", "all_verses_stratified.json"), "r", encoding="utf-8") as f:
        all_v = json.load(f)
    s1_pure = [score_pure_grammar(v["residual_text"])["pure_ljla_per_100w"] for v in all_v if v["stratum"] == "S1_shared_palestinian"]
    s2_pure = [score_pure_grammar(v["residual_text"])["pure_ljla_per_100w"] for v in all_v if v["stratum"] == "S2_unique_tgpsj"]
    s1_pure_jpa = [score_pure_grammar(v["residual_text"])["pure_jpa_non_arum_per_100w"] for v in all_v if v["stratum"] == "S1_shared_palestinian"]
    s2_pure_jpa = [score_pure_grammar(v["residual_text"])["pure_jpa_non_arum_per_100w"] for v in all_v if v["stratum"] == "S2_unique_tgpsj"]

    test1a_pure = {
        "pure_ljla_grammar_s2_minus_s1": perm_test(np.array(s2_pure), np.array(s1_pure)),
        "pure_jpa_non_arum_s2_minus_s1": perm_test(np.array(s2_pure_jpa), np.array(s1_pure_jpa)),
    }

    shared_refs = sorted(set(agy_map.keys()) & set(grok_map.keys()) & set(s2_map.keys()))
    y_agy = [agy_map[r]["label"] for r in shared_refs]
    y_grok = [grok_map[r]["label"] for r in shared_refs]

    raw_agree = sum(a == g for a, g in zip(y_agy, y_grok)) / max(len(shared_refs), 1)
    kappa = float(cohen_kappa_score(y_agy, y_grok))

    # Build merged records and select consensus EARLY vs LATE for Grok hostile falsification
    merged = []
    to_challenge = []
    for r in shared_refs:
        s2 = s2_map[r]
        ag = agy_map[r]
        gk = grok_map[r]
        pg = score_pure_grammar(s2["residual_text"])
        consensus = ag["label"] if ag["label"] == gk["label"] else "DISAGREE"
        rec = {
            "ref": r,
            "book": s2["book"],
            "residual_len": s2["residual_len"],
            "antigravity": ag,
            "grok": gk,
            "consensus_pre_challenge": consensus,
            "pure_grammar": pg,
            "features": s2["features"],
            "pre_max_sim": s2.get("pre_max_sim", 0.0),
            "pre_best_ref": s2.get("pre_best_ref", ""),
        }
        merged.append(rec)
        if consensus in ("EARLY_2T_TANNAITIC", "LATE_PRE_GEONIC"):
            to_challenge.append({
                "ref": r,
                "assigned_label": consensus,
                "antigravity_parallel": ag.get("earliest_parallel"),
                "grok_parallel": gk.get("earliest_parallel"),
                "psj_aramaic": s2["psj_raw"],
            })

    print(f"Shared audited verses: {len(shared_refs)} | Raw agreement: {raw_agree:.3f} | Cohen's kappa: {kappa:.3f}")
    print("Consensus counts (pre-challenge):", Counter(x["consensus_pre_challenge"] for x in merged))
    print(f"Sending {len(to_challenge)} consensus EARLY/LATE verses to Grok hostile falsification...", flush=True)

    # Challenge in fast cached batches of 6
    challenge_map = {}
    batches = [(i // 6, to_challenge[i:i + 6]) for i in range(0, len(to_challenge), 6)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        for res_dict in ex.map(run_grok_adversarial_check, batches):
            challenge_map.update(res_dict)

    for rec in merged:
        r = rec["ref"]
        if r in challenge_map:
            ch = challenge_map[r]
            rec["adversarial_audit"] = ch
            if ch.get("verdict") == "SURVIVES":
                rec["final_label"] = rec["consensus_pre_challenge"]
            elif ch.get("verdict") == "DOWNGRADE_TO_AMORAIC":
                rec["final_label"] = "CLASSICAL_AMORAIC"
            elif ch.get("verdict") == "FLIP_TO_EARLY":
                rec["final_label"] = "EARLY_2T_TANNAITIC"
            elif ch.get("verdict") == "FLIP_TO_LATE":
                rec["final_label"] = "LATE_PRE_GEONIC"
            else:
                rec["final_label"] = "UNIQUE_OR_UNCERTAIN"
        else:
            rec["final_label"] = rec["consensus_pre_challenge"]

    final_counts = Counter(x["final_label"] for x in merged)
    print("Final post-challenge counts:", dict(final_counts))

    # Statistical comparisons (Test 1B):
    # Primary: LATE_PRE_GEONIC vs EARLY_2T_TANNAITIC (post-adversarial consensus)
    # Secondary: LATE_PRE_GEONIC vs (EARLY_2T_TANNAITIC + CLASSICAL_AMORAIC)
    # Pre-challenge sensitivity check as well
    def run_group_tests(grp_a, grp_b):
        metrics = {
            "pure_ljla_per_100w": lambda x: x["pure_grammar"]["pure_ljla_per_100w"],
            "pure_jpa_non_arum_per_100w": lambda x: x["pure_grammar"]["pure_jpa_non_arum_per_100w"],
            "full_ljla_per_100w": lambda x: x["features"]["ljla_per_100w"],
            "full_jpa_per_100w": lambda x: x["features"]["jpa_per_100w"],
            "hebraism_per_100w": lambda x: x["features"]["hebraism_per_100w"],
            "greek_per_100w": lambda x: x["features"]["greek_per_100w"],
            "residual_len": lambda x: x["residual_len"],
        }
        return {
            k: perm_test(np.array([fn(x) for x in grp_a], dtype=float), np.array([fn(x) for x in grp_b], dtype=float))
            for k, fn in metrics.items()
        }

    late_final = [x for x in merged if x["final_label"] == "LATE_PRE_GEONIC"]
    early_final = [x for x in merged if x["final_label"] == "EARLY_2T_TANNAITIC"]
    early_plus_amoraic = [x for x in merged if x["final_label"] in ("EARLY_2T_TANNAITIC", "CLASSICAL_AMORAIC")]
    late_pre = [x for x in merged if x["consensus_pre_challenge"] == "LATE_PRE_GEONIC"]
    early_pre = [x for x in merged if x["consensus_pre_challenge"] == "EARLY_2T_TANNAITIC"]

    out = {
        "test_1a_pure_morphosyntactic_s2_minus_s1": test1a_pure,
        "inter_rater_n": len(shared_refs),
        "inter_rater_raw_agreement": round(raw_agree, 4),
        "inter_rater_cohens_kappa": round(kappa, 4),
        "antigravity_counts": dict(Counter(y_agy)),
        "grok_counts": dict(Counter(y_grok)),
        "consensus_pre_challenge_counts": dict(Counter(x["consensus_pre_challenge"] for x in merged)),
        "final_post_challenge_counts": dict(final_counts),
        "test_1b_final_LATE_minus_EARLY": run_group_tests(late_final, early_final),
        "test_1b_final_LATE_minus_EARLY_AND_AMORAIC": run_group_tests(late_final, early_plus_amoraic),
        "test_1b_pre_challenge_LATE_minus_EARLY": run_group_tests(late_pre, early_pre),
        "verses": merged,
    }
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("\n=== TEST 1A PURE MORPHOSYNTACTIC LJLA (S2 Unique minus S1 Shared Palestinian) ===")
    for k, v in test1a_pure.items():
        print(f"  {k}: S2={v['mean_a']}, S1={v['mean_b']}, diff={v['diff_a_minus_b']:+.4f}, d={v['cohens_d']:+.3f}, perm_p={v['perm_p_two_sided']}, MW_p={v['mannwhitney_p']}")

    print("\n=== TEST 1B POST-ADVERSARIAL (LATE_PRE_GEONIC minus EARLY_2T_TANNAITIC) ===")
    for k, v in out["test_1b_final_LATE_minus_EARLY"].items():
        if "error" in v:
            print(f"  {k}: {v}")
        else:
            print(f"  {k:28s}: LATE={v['mean_a']:6.3f}, EARLY={v['mean_b']:6.3f}, diff={v['diff_a_minus_b']:+6.3f}, d={v['cohens_d']:+6.3f}, perm_p={v['perm_p_two_sided']}")

    print("\n=== TEST 1B POST-ADVERSARIAL (LATE_PRE_GEONIC minus EARLY+AMORAIC) ===")
    for k, v in out["test_1b_final_LATE_minus_EARLY_AND_AMORAIC"].items():
        if "error" in v:
            print(f"  {k}: {v}")
        else:
            print(f"  {k:28s}: LATE={v['mean_a']:6.3f}, EARLY+AM={v['mean_b']:6.3f}, diff={v['diff_a_minus_b']:+6.3f}, d={v['cohens_d']:+6.3f}, perm_p={v['perm_p_two_sided']}")


if __name__ == "__main__":
    main()
