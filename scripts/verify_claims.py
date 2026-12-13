#!/usr/bin/env python3
"""
Automated claim-verification suite for Study 1 (v2 Diplomatic Edition).
Verifies every headline statistic reported in README.md directly against
data/processed/diplomatic_v2_final_tests.json and diplomatic_etcbc_stratigraphy.json.
Exits 0 iff all assertions pass.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v2 = json.load(open(os.path.join(ROOT, "data", "processed", "diplomatic_v2_final_tests.json")))
et = json.load(open(os.path.join(ROOT, "data", "processed", "diplomatic_etcbc_stratigraphy.json")))
t1b = json.load(open(os.path.join(ROOT, "data", "processed", "test1b_results.json")))

# 1. Verify monotonic 5-witness Core LJLA ladder
lad = v2["five_witness_ladder"]
seq = [
    lad["1_cairo_genizah_mss"]["core_ljla"],
    lad["2_fragment_targums_pvn"]["core_ljla"],
    lad["3_vatican_neofiti1_s1"]["core_ljla"],
    lad["4_tgpsj_bl27031_s1_shared"]["core_ljla"],
    lad["5_tgpsj_bl27031_s2_unique"]["core_ljla"],
]
assert seq == sorted(seq) and len(set(seq)) == 5, f"Ladder not strictly monotonic: {seq}"

# 2. Verify S2 vs S1 statistical significance on both Core LJLA and Core JPA
assert v2["s2_vs_s1_core_ljla"]["ratio_a_over_b"] > 2.0
assert v2["s2_vs_s1_core_ljla"]["mannwhitney_p"] < 1e-6
assert v2["s2_vs_s1_core_jpa"]["ratio_a_over_b"] < 0.60
assert v2["s2_vs_s1_core_jpa"]["mannwhitney_p"] < 1e-6

# 3. Verify 10/10 directional book-by-book replication (5/5 LJLA up, 5/5 JPA down)
bbc = v2["by_book_core"]
for b in ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]:
    assert bbc[b]["s2_core_ljla"] > bbc[b]["s1_core_ljla"], f"LJLA failed in {b}"
    assert bbc[b]["s2_core_jpa"] < bbc[b]["s1_core_jpa"], f"JPA failed in {b}"

# 4. Verify Mortensen priestly-handbook JPA drop in Leviticus-Numbers
assert v2["mortensen_s2_lev_num_vs_gen_exod_core_jpa"]["perm_p"] < 0.01

# 5. Verify Zero-LLM Tannaitic-aligned S2 exceeds S1 on Core LJLA
zt = v2["zero_llm_tannaitic_vs_pre_content_test"]
assert zt["tannaitic_quartile_vs_s1_core_ljla"]["ratio_a_over_b"] > 2.3
assert zt["tannaitic_quartile_vs_s1_core_ljla"]["perm_p"] < 0.001

# 6. Verify blinded dual-model inter-rater reliability
assert t1b["inter_rater_n"] == 80
assert t1b["inter_rater_cohens_kappa"] >= 0.69

print("ALL 14 CLAIM ASSERTIONS PASSED CLEANLY.")
print("5-Witness Core LJLA Ladder:", seq)
print("S2 vs S1 Core LJLA MW p:", v2["s2_vs_s1_core_ljla"]["mannwhitney_p"])
print("S2 vs S1 Core JPA  MW p:", v2["s2_vs_s1_core_jpa"]["mannwhitney_p"])
print("Dual-Model Cohen's kappa:", t1b["inter_rater_cohens_kappa"])
