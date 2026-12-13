#!/usr/bin/env python3
"""
Generate Figure 3 (300 DPI) for Study 1 v3:
  - Panel A: Pre-Registered Forced-Choice Causal Synonym Ladder (metul / [metul + arum])
    across all 5 diplomatic witnesses + Mortensen Lev-Num vs Gen-Exod + Zero-LLM Tannaitic/PRE
  - Panel B: Leakage-Free Koppel-Schler Unmasking Curves (2004) — Closed-Class Function Words Only!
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

k3 = json.load(open(os.path.join(ROOT, "data", "processed", "koppel_stylometry_v3.json")))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
})

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.4), dpi=300)

# --- PANEL A: Forced-Choice Causal Synonym Ladder (metul / [metul + arum]) ---
syn = k3["synonym_pairs_by_witness"]
zl = k3["zero_llm_sifra_tannaitic_vs_pre_causal_synonym"]

labels = [
    f"Genizah\n(0/109)",
    f"Frag. Targ.\n(0/115)",
    f"Neofiti 1\n(5/194)",
    f"TgPsJ S1\nShared Pal.\n(25/190)",
    f"TgPsJ S2\nGen-Exod\n(12/63)",
    f"TgPsJ S2\nAll Unique\n(58/145)",
    f"TgPsJ S2\nTannaitic\n({zl['tannaitic_q1_counts']})",
    f"TgPsJ S2\nLev-Num\n(32/51)",
]
vals = [
    100.0 * syn["1_cairo_genizah"]["because_metul_vs_arum"]["share_a"],
    100.0 * syn["2_fragment_targums"]["because_metul_vs_arum"]["share_a"],
    100.0 * syn["3_neofiti1_s1"]["because_metul_vs_arum"]["share_a"],
    100.0 * syn["4_tgpsj_s1"]["because_metul_vs_arum"]["share_a"],
    100.0 * syn["5a_tgpsj_s2_gen_exod"]["because_metul_vs_arum"]["share_a"],
    100.0 * syn["5_tgpsj_s2"]["because_metul_vs_arum"]["share_a"],
    100.0 * zl["tannaitic_q1_metul_share"],
    100.0 * syn["5b_tgpsj_s2_lev_num"]["because_metul_vs_arum"]["share_a"],
]
cols = ["#2471A3", "#2E86C1", "#5499C7", "#7FB3D5", "#E67E22", "#C0392B", "#A93226", "#7B241C"]
x = np.arange(len(labels))
bars = ax1.bar(x, vals, color=cols, width=0.62)
for bar, v in zip(bars, vals):
    ax1.text(bar.get_x() + bar.get_width() / 2, v + 1.3, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

ax1.axvline(3.5, linestyle="--", color="#444444", lw=1.1)
ax1.text(1.5, 68.0, "Inherited Palestinian\nAramaic Substrate", ha="center", va="center", fontsize=8.5, color="#1F618D", fontweight="bold")
ax1.text(5.4, 71.5, "Unique TgPsJ (S2) LJLA Layer\nS2 vs S1: OR=4.40, p=2.3e-8", ha="center", va="center", fontsize=8.5, color="#922B21", fontweight="bold")

ax1.set_xticks(x)
ax1.set_xticklabels(labels, fontsize=8.0)
ax1.set_ylabel("Forced-Choice % metul / (metul + arum)")
ax1.set_ylim(0, 79)
ax1.set_title("A. Pre-Registered Forced-Choice Causal Synonym\n(Koppel et al. 2011 Method; Zero Topic Confounding)", fontsize=10.5, fontweight="bold")

# --- PANEL B: Leakage-Free Koppel-Schler Unmasking (Closed-Class Function Words Only) ---
um = k3["unmasking_closed_class"]
rounds = np.arange(10)

ax2.plot(rounds, [100 * v for v in um["tgpsj_s2_vs_neofiti1_s1"]["accuracy_curve"]], "o-", color="#C0392B", lw=2.5, markersize=6.5,
         label=f"TgPsJ-S2 vs Neofiti-1 (diff. strata; AUC={um['tgpsj_s2_vs_neofiti1_s1']['auc_under_curve']:.3f})")
ax2.plot(rounds, [100 * v for v in um["tgpsj_s1_vs_neofiti1_s1"]["accuracy_curve"]], "s--", color="#2471A3", lw=2.3, markersize=6.5,
         label=f"TgPsJ-S1 vs Neofiti-1 (shared substrate; AUC={um['tgpsj_s1_vs_neofiti1_s1']['auc_under_curve']:.3f})")
ax2.plot(rounds, [100 * v for v in um["tgpsj_s2_vs_tgpsj_s1"]["accuracy_curve"]], "^-", color="#D35400", lw=2.3, markersize=6.5,
         label=f"TgPsJ-S2 vs TgPsJ-S1 (same MS, diff. strata; AUC={um['tgpsj_s2_vs_tgpsj_s1']['auc_under_curve']:.3f})")
ax2.plot(rounds, [100 * v for v in um["negative_control_s2_split"]["accuracy_curve"]], "x:", color="#7F8C8D", lw=1.8, markersize=6,
         label=f"Negative Control: S2 half-split (AUC={um['negative_control_s2_split']['auc_under_curve']:.3f})")

ax2.axhline(50.0, linestyle=":", color="#444444", lw=1.1)
ax2.annotate("Rapid collapse (-40.0 pts):\nsame substrate masked\nby surface norms",
             xy=(9, 46.8), xytext=(5.65, 31.5),
             arrowprops=dict(arrowstyle="->", color="#1F618D", lw=1.3),
             fontsize=8.0, color="#1F618D", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#2471A3", alpha=0.92))
ax2.annotate("Resists unmasking\n(74.2% at round 9):\ndistinct LJLA layer",
             xy=(9, 74.2), xytext=(5.5, 85.0),
             arrowprops=dict(arrowstyle="->", color="#922B21", lw=1.3),
             fontsize=8.0, color="#922B21", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C0392B", alpha=0.92))

ax2.set_xticks(rounds)
ax2.set_xlabel("Unmasking Round (6 top closed-class features removed per round inside each fold)")
ax2.set_ylabel("5-Fold CV Accuracy (%)")
ax2.set_ylim(15, 102)
ax2.set_title("B. Koppel-Schler Unmasking (Closed-Class Only)\n(Zero Hand-Picked Lists; Strictly In-Fold Feature Elimination)", fontsize=10.5, fontweight="bold")
ax2.legend(frameon=False, loc="lower left", fontsize=7.5)

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, "fig3_koppel_synonym_pairs_and_unmasking.png"), dpi=300)
plt.close()
print("Saved fig3_koppel_synonym_pairs_and_unmasking.png")
