#!/usr/bin/env python3
"""
Generate publication-grade 300-DPI figures for Study 1:
  - figures/fig1_five_witness_manuscript_ladder.png
  - figures/fig2_content_era_and_isoglosses.png
"""
import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

v2 = json.load(open(os.path.join(ROOT, "data", "processed", "diplomatic_v2_final_tests.json")))
et = json.load(open(os.path.join(ROOT, "data", "processed", "diplomatic_etcbc_stratigraphy.json")))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
})

# --- FIGURE 1: 5-Witness Diplomatic Manuscript Ladder + Book-by-Book Replication ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)

ladder = v2["five_witness_ladder"]
labels = [
    f"Cairo Genizah\n(39 MSS, n={ladder['1_cairo_genizah_mss']['n']})",
    f"Fragment Targums\n(P/V/N, n={ladder['2_fragment_targums_pvn']['n']})",
    f"MS Neofiti 1\n(S1, n={ladder['3_vatican_neofiti1_s1']['n']})",
    f"BL 27031 TgPsJ\nShared S1 (n={ladder['4_tgpsj_bl27031_s1_shared']['n']})",
    f"BL 27031 TgPsJ\nUnique S2 (n={ladder['5_tgpsj_bl27031_s2_unique']['n']})",
]
ljla_vals = [ladder[k]["core_ljla"] for k in sorted(ladder.keys())]
jpa_vals = [ladder[k]["core_jpa"] for k in sorted(ladder.keys())]

x = np.arange(len(labels))
w = 0.36
b1 = ax1.bar(x - w / 2, ljla_vals, width=w, color="#C0392B", label="Core LJLA (late grammar)")
b2 = ax1.bar(x + w / 2, jpa_vals, width=w, color="#2471A3", label="Core JPA (classical Palestinian)")

for bar in b1:
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.06, f"{h:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#922B21")
for bar in b2:
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.06, f"{h:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1B4F72")

ax1.set_xticks(x)
ax1.set_xticklabels(labels, fontsize=8.5)
ax1.set_ylabel("Diagnostic CAL Lexemes per 100 Residual Words")
ax1.set_ylim(0, 4.15)
ax1.set_title("A. Five-Witness Diplomatic Manuscript Ladder\n(S2 vs S1: LJLA 2.12x, p=5.2e-7; JPA 0.59x, p=3.8e-7)", fontsize=10.5, fontweight="bold")
ax1.legend(frameon=False, loc="upper right")

# Right panel: Book-by-book S1 -> S2 shift across all 5 Torah books
books = ["Genesis", "Exodus", "Leviticus", "Numbers", "Deuteronomy"]
bbc = v2["by_book_core"]
xb = np.arange(len(books))
s1_lj = [bbc[b]["s1_core_ljla"] for b in books]
s2_lj = [bbc[b]["s2_core_ljla"] for b in books]
s1_jp = [bbc[b]["s1_core_jpa"] for b in books]
s2_jp = [bbc[b]["s2_core_jpa"] for b in books]

ax2.plot(xb, s1_lj, "o--", color="#E67E22", linewidth=2, markersize=7, label="S1 Shared Palestinian — Core LJLA")
ax2.plot(xb, s2_lj, "s-", color="#C0392B", linewidth=2.5, markersize=8, label="S2 True Unique TgPsJ — Core LJLA (5/5 higher)")
ax2.plot(xb, s1_jp, "o--", color="#5DADE2", linewidth=2, markersize=7, label="S1 Shared Palestinian — Core JPA")
ax2.plot(xb, s2_jp, "s-", color="#1F618D", linewidth=2.5, markersize=8, label="S2 True Unique TgPsJ — Core JPA (5/5 lower)")

ax2.annotate("Mortensen priestly\npeak (LJLA=1.33,\nJPA=0.58)", xy=(2, 0.578), xytext=(1.42, 0.06),
             arrowprops=dict(arrowstyle="->", color="#1F618D", lw=1.2), fontsize=8, color="#1F618D", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))

ax2.set_xticks(xb)
ax2.set_xticklabels(books, fontsize=9.5)
ax2.set_ylabel("Diagnostic CAL Lexemes per 100 Residual Words")
ax2.set_ylim(0, 3.85)
ax2.set_title("B. Replication Across All Five Torah Books\n(10/10 Directional Predictions Confirmed; Sign-Test p=0.002)", fontsize=10.5, fontweight="bold")
ax2.legend(frameon=False, loc="upper right", fontsize=8)

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "fig1_five_witness_manuscript_ladder.png"), dpi=300)
plt.close()

# --- FIGURE 2: Zero-LLM Content Alignment + CAL Lexeme Enrichment Ratios ---
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=300)

zl = v2["zero_llm_tannaitic_vs_pre_content_test"]
cats = [
    "MS Neofiti 1\n(S1, n=506)",
    "TgPsJ S1\nShared Pal.\n(n=552)",
    "TgPsJ S2\nPRE-Aligned Q4\n(n=132)",
    "TgPsJ S2\nAll Unique\n(n=529)",
    "TgPsJ S2\nTannaitic Q1\n(n=132)",
]
vals = [
    ladder["3_vatican_neofiti1_s1"]["core_ljla"],
    ladder["4_tgpsj_bl27031_s1_shared"]["core_ljla"],
    zl["pre_quartile_vs_s1_core_ljla"]["mean_a"],
    ladder["5_tgpsj_bl27031_s2_unique"]["core_ljla"],
    zl["tannaitic_quartile_vs_s1_core_ljla"]["mean_a"],
]
colors = ["#2E86C1", "#5499C7", "#D35400", "#C0392B", "#922B21"]
bars = ax1.bar(np.arange(len(cats)), vals, color=colors, width=0.58)
for bar in bars:
    h = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.03, f"{h:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

ax1.axhline(ladder["4_tgpsj_bl27031_s1_shared"]["core_ljla"], linestyle=":", color="#555555", lw=1.2)
ax1.set_xticks(np.arange(len(cats)))
ax1.set_xticklabels(cats, fontsize=8.5)
ax1.set_ylabel("Core LJLA Lexemes per 100 Residual Words")
ax1.set_ylim(0, 1.15)
ax1.set_title("A. Zero-LLM Hebrew Source Alignment Inside S2 (N=529)\n(Tannaitic-Aligned S2 is 2.35x above S1, p=0.0007)", fontsize=10.5, fontweight="bold")

# Right panel: Log2 enrichment ratios of individual CAL lexemes (S2 / S1)
lr = et["lexeme_rates_per_1k"]
chosen = [
    ("LJLA:>PJLW", "afilu ('even')  [>PJLW · LJLA]"),
    ("LJLA:MN_JD", "min yad ('immediately')  [MN JD · LJLA]"),
    ("LJLA:MVWL", "metul ('because')  [MVWL · LJLA]"),
    ("LJLA:<JLWJ", "ilavoi ('upon')  [<JLWJ · LJLA]"),
    ("LJLA:HJKMH", "heikhma ('just as')  [HJKMH · LJLA]"),
    ("JPA:XMJ", "hama ('see')  [XMJ · JPA]"),
    ("JPA:KDW", "kedu ('now')  [KDW · JPA]"),
    ("ARUM:>RWM", "arum ('for/because')  [>RWM · JPA]"),
    ("JPA:HLJN", "halein ('these')  [HLJN · JPA]"),
    ("JPA:QWMJ", "qamei ('before')  [QWMJ · JPA]"),
]
c_labels = [lbl for _, lbl in chosen][::-1]
log2_ratios = [np.log2(lr[k]["ratio_s2_over_s1"]) for k, _ in chosen][::-1]
raw_ratios = [lr[k]["ratio_s2_over_s1"] for k, _ in chosen][::-1]
bar_cols = ["#C0392B" if v > 0 else "#2471A3" for v in log2_ratios]

y_pos = np.arange(len(c_labels))
ax2.barh(y_pos, log2_ratios, color=bar_cols, height=0.62)
ax2.axvline(0, color="#222222", lw=1.0)
for i, (lv, rv) in enumerate(zip(log2_ratios, raw_ratios)):
    offset = 0.08 if lv >= 0 else -0.08
    ha = "left" if lv >= 0 else "right"
    ax2.text(lv + offset, i, f"{rv:.2f}x", va="center", ha=ha, fontsize=8.5, fontweight="bold")

ax2.set_yticks(y_pos)
ax2.set_yticklabels(c_labels, fontsize=8.5)
ax2.set_xlabel("log2( Rate in Unique TgPsJ S2 / Rate in Shared Palestinian S1 )")
ax2.set_xlim(-2.1, 4.1)
ax2.set_title("B. Diagnostic CAL Isogloss Enrichment (BL Add. 27031)\n(Red = Enriched in Unique S2; Blue = Enriched in Shared S1)", fontsize=10.5, fontweight="bold")

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "fig2_content_era_and_isoglosses.png"), dpi=300)
plt.close()
print("Saved both figures to", FIG_DIR)
