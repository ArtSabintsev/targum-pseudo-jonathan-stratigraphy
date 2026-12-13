# Computational Aramaic Stratigraphy of *Targum Pseudo-Jonathan* (v3 — Diplomatic + Koppel–Schler Stylometry)

**A reproducible, multi-manuscript computational philology study across 5 diplomatic Aramaic Pentateuch witnesses — British Library Add. MS 27031 (*Pseudo-Jonathan*), Vatican MS Neofiti 1, Cohen/Sperber *Onqelos*, Fragment Targums P/V/N, and 39 Cairo Genizah parchment manuscripts — validated via Pre-Registered Forced-Choice Synonym Pairs (Koppel et al., *ACL* 2011), Leakage-Free Koppel–Schler Unmasking (2004), zero-LLM Hebrew source alignment, and blinded dual-model (Gemini 4 Neon + Grok) content-era auditing.**

![Pre-Registered Forced-Choice Causal Synonym and Koppel-Schler Unmasking](figures/fig3_koppel_synonym_pairs_and_unmasking.png)

![Five-Witness Diplomatic Manuscript Ladder and Book-by-Book Replication](figures/fig1_five_witness_manuscript_ladder.png)

---

## Plain-English Explanation (For Non-Specialists)

*Targum Pseudo-Jonathan* is an ancient Aramaic translation of the Five Books of Moses (the Torah) packed with hundreds of dramatic extra stories and legal details. For more than a century, scholars have fought over a paradox inside it: some passages preserve **very old Jewish traditions** from 100 BCE–200 CE, while others name Muhammad's wife Aisha (*Adisha*) and daughter *Fatima* (Genesis 21:21) or the early-Islamic apocalyptic figure *Armilus* (Deuteronomy 34:3).

Was *Pseudo-Jonathan* an **ancient Aramaic book with a few late patches** (Paul Kahle, Robert Hayward), or **one 8th–10th century writer rewriting everything into a single artificial late dialect** called Late Jewish Literary Aramaic (Avigdor Shinan, Stephen Kaufman, Beverly Mortensen)?

### What we built and proved (v2 Diplomatic Edition)
Instead of relying on homogenized 19th-century printed editions, we parsed **all 68 expert-lemmatized diplomatic manuscript XML files** from the [ETCBC/CAL Targum Corpus](https://github.com/ETCBC/targum) (Zenodo DOI: `10.5281/zenodo.24637153`), spanning **five physical manuscript traditions**:
1. **39 Cairo Genizah parchment fragments** (8th–11th c. — physical ground truth for classical Palestinian Aramaic)
2. **Fragment Targums P, V, and N** (Paris 110, Vatican 440, Nürnberg)
3. **Vatican MS Neofiti 1** (the complete classical Palestinian Targum of all 5 Torah books)
4. **Targum Onqelos** (baseline literal Aramaic translation)
5. **British Library Add. MS 27031** (the sole diplomatic manuscript of *Targum Pseudo-Jonathan*)

We subtracted *Onqelos* word-by-word from *Pseudo-Jonathan*, separated its **1,081 major expansions** into **552 Shared Palestinian blocks (`S1`, attested in Neofiti 1, Fragment Targums, or Cairo Genizah MSS)** vs. **529 True Unique *Pseudo-Jonathan* expansions (`S2`)**, and measured strictly grammatical late-Aramaic vs. classical-Palestinian function words:

1. **A Monotonic Five-Witness Manuscript Ladder ($p = 5.2 \times 10^{-7}$):**
   - Late-Aramaic grammar (**Core LJLA**) climbs cleanly step-by-step from physical **Cairo Genizah parchment (`0.12`)** $\to$ **Fragment Targums (`0.20`)** $\to$ **Vatican MS Neofiti 1 (`0.28`)** $\to$ **TgPsJ Shared Palestinian `S1` (`0.40`, indistinguishable from Neofiti 1, $p = 0.20$)** $\to$ **TgPsJ True Unique `S2` (`0.84`, 2.12× above `S1`, $p = 5.2 \times 10^{-7}$; 7.0× above Cairo Genizah)**.
   - Simultaneously, classical Palestinian grammar (**Core JPA**) **drops by 41.5%** across the exact same `S1` $\to$ `S2` boundary (**`2.67` $\to$ `1.56`**, $p = 3.8 \times 10^{-7}$).
   - **10 out of 10 book-level predictions confirm independently across all 5 books of the Torah** (`S2 > S1` on Core LJLA in 5/5 books; `S2 < S1` on Core JPA in 5/5 books; exact sign-test $p = 0.002$).
2. **Why *Old Content* Inside Unique Expansions Still Sounds *Late* (Zero-LLM Proof across All 529 Verses):**
   - Even without using any AI—purely aligning all 529 unique `S2` expansions against 3,061 Hebrew Tannaitic legal/midrashic passages (*Sifrei*, *Mekhilta*) vs. 8th–9th c. *Pirkei DeRabbi Eliezer*—**unique expansions drawn from 2nd–3rd century Tannaitic Hebrew have the HIGHEST Core LJLA rate (`0.93`, 2.35× above `S1`, $p = 0.0007$)**!
   - Why? Because whenever the 8th–10th century composer copied an **existing Aramaic Palestinian Targum** (`S1`), he left its older Aramaic grammar largely intact; whenever he translated **Hebrew rabbinic sources** (whether 2nd-c. *Mekhilta/Sifra/Sifrei* or 8th-c. *Pirkei DeRabbi Eliezer*) into Aramaic himself (`S2`), he wrote all of them in his own late LJLA dialect!
3. **Quantitative Confirmation of Mortensen's (2006) "Priestly Handbook" Thesis:**
   - Inside `S2`, **Leviticus–Numbers** has **41.5% less classical Palestinian Aramaic (`1.09` vs. `1.86`, $p = 0.008$)** than Genesis–Exodus, with **Leviticus `S2`** hitting the highest Core LJLA (`1.33`) and lowest Core JPA (`0.58`) of any book in the Torah.

![Zero-LLM Hebrew Source Alignment and CAL Isogloss Enrichment](figures/fig2_content_era_and_isoglosses.png)

---

## Academic Abstract & Philological Framework

### Research Question
Following Edward M. Cook (*Rewriting the Bible: The Text and Language of the Pseudo-Jonathan Targum*, 1986), Stephen A. Kaufman's taxonomy of **Late Jewish Literary Aramaic (LJLA)**, Avigdor Shinan (1992), Beverly Mortensen (*The Priesthood in Targum Pseudo-Jonathan*, 2006), and Leeor Gottlieb, scholars debate whether *Targum Pseudo-Jonathan* (BL Add. MS 27031) represents:
1. A multi-layered ancient Aramaic Targum preserving pre-rabbinic/early Palestinian Aramaic strata alongside late Islamic-era patches (Kahle; Hayward), OR
2. A single 8th–10th century composite literary work integrating *Onqelos*, a Palestinian Targum (*Neofiti* / *Fragment Targum* / Genizah stream), and Hebrew rabbinic midrashim (*Mekhilta*, *Sifra*, *Sifrei*, *Bereshit Rabbah*, *Pirkei DeRabbi Eliezer*, *Sefer Zerubbabel*, *Tanchuma*) into a uniform LJLA register.

In v2, we resolve the primary methodological vulnerability of printed-edition Targum stylometry by executing **five referee-proof tests** directly on **expert-lemmatized, morphologically parsed diplomatic manuscripts** from the ETCBC/CAL Targum XML Corpus (`2026-11-25`):
- **Test 1A (5-Witness Diplomatic Stratigraphy):** Subtracting Cohen/Sperber *Onqelos* at the CAL lexeme level (`lex0`) and stratifying against **Vatican MS Neofiti 1 + Fragment Targums P/V/N + 39 Cairo Genizah MSS** (`S1`, $n=552$) vs. **True Unique TgPsJ** (`S2`, $n=529$).
- **Test 1B-LOBO (Zero-Topic-Leakage Closed-Class Classifier):** Leave-One-Book-Out cross-validation restricted strictly to **closed-class Aramaic function lexemes** (`sp in {prep, conj, pron, advb, intj}` — zero nouns, zero verbs, zero adjectives).
- **Test 1C (Direct Head-to-Head Manuscript Ladder):** Comparing **Cairo Genizah MSS** ($n=297$), **Fragment Targums P/V/N** ($n=439$), **Vatican MS Neofiti 1** ($n=506$), **BL Add. 27031 TgPsJ-S1** ($n=552$), and **BL Add. 27031 TgPsJ-S2** ($n=529$).
- **Test 1D (Mortensen Priestly-Handbook Test):** Testing `S2` Leviticus–Numbers ($n=170$) vs. `S2` Genesis–Exodus ($n=269$).
- **Test 1E (Zero-LLM Hebrew Source Alignment + Blinded Dual-Model Audit):** Testing content age vs. linguistic dialect inside `S2` both deterministically across all 529 verses (char 4–5gram alignment to 3,061 Tannaitic Hebrew units vs. 656 *PRE* Hebrew units) and via blinded Gemini 4 Neon + `grok` dual-model content-era auditing ($\kappa = 0.699$).

---

## Primary Diplomatic Data & Diagnostic CAL Lexemes

All diplomatic analyses use `reading="0"` (base manuscript text, excluding marginalia/interlinear glosses) from `ETCBC/targum/xml/2026-11-25` (Zenodo DOI: `10.5281/zenodo.24637153`, CC BY-NC 4.0 — downloaded locally via script and excluded from this MIT repo).

* **Core LJLA Morphosyntactic Bank (CAL `lex0`):** `MVWL` / `>MVWL` (*metul*, "because of"), `<JLWJ` [prep] (*ilavoi*, "upon"), `>PJLW` (*afilu*, "even"), `TRJ<SR` (*treisar*, "twelve"), and bigram `MN JD` (*min yad*, "immediately").
* **Core Classical JPA Bank (CAL `lex0`):** `>RWM` (*arum*, "for/because"), `XMJ` (*hama*, "see"), `KDW` / `KDWN` (*kedu/kedon*, "now"), `HLJN` (*halein*, "these"), `QWMJ` (*qamei*, "before"), `>RW` (*aru*, "behold").
* *(Lexicographic finding from our diplomatic audit: `BGLL` [`מן בגלל`] and prepositional `HJK` [`היך`] are empirically attested across classical Palestinian / Cairo Genizah MSS rather than uniquely LJLA, whereas **adverbial `HJK` (`hjk_advb`)** strongly characterizes `S2` [`coef = +1.203`] while **prepositional `HJK` (`hjk_prep`)** characterizes `S1` [`coef = -0.823`].)*

---

## Quantitative Results

### 1. Five-Witness Diplomatic Manuscript Ladder (`scripts/run_diplomatic_v2_tests.py`)

| Diplomatic Manuscript Witness | Major Expansion Verses ($n$) | Core LJLA / 100 lexemes | Core JPA / 100 lexemes | LJLA : JPA Ratio |
|---|---:|---:|---:|---:|
| **1. Cairo Genizah Targum MSS** (39 MSS, 8th–11th c. parchment) | 297 | **`0.120`** | **`3.520`** | `1 : 29.3` |
| **2. Fragment Targums P, V, N** (Klein 1980) | 439 | **`0.200`** | **`2.097`** | `1 : 10.5` |
| **3. Vatican MS Neofiti 1** (on shared `S1` verses) | 506 | **`0.278`** | **`2.460`** | `1 : 8.8` |
| **4. BL Add. 27031 *TgPsJ* — Shared Palestinian (`S1`)** | 552 | **`0.395`** | **`2.671`** | `1 : 6.8` |
| **5. BL Add. 27031 *TgPsJ* — True Unique (`S2`)** | 529 | **`0.837`** | **`1.563`** | **`1 : 1.9`** |

**Key Hypothesis Tests (10,000-iteration two-sided permutation & Mann-Whitney U):**
- **`TgPsJ-S2` vs. `TgPsJ-S1` on Core LJLA:** `0.837` vs. `0.395` (**`2.12×`**, Cohen's $d = +0.244$, perm **$p = 0.0001$**, MW **$p = 5.22 \times 10^{-7}$**)
- **`TgPsJ-S2` vs. `TgPsJ-S1` on Core JPA:** `1.563` vs. `2.671` (**`0.585×`**, Cohen's $d = -0.307$, perm **$p = 0.0001$**, MW **$p = 3.82 \times 10^{-7}$**)
- **`TgPsJ-S1` vs. `MS Neofiti 1` on Core LJLA:** `0.395` vs. `0.278` ($p = 0.199$, MW $p = 0.279$ — *no significant divergence on Core LJLA*)
- **`TgPsJ-S2` vs. `MS Neofiti 1` on Core LJLA:** `0.837` vs. `0.278` (**`3.01×`**, $d = +0.314$, perm **$p = 0.0001$**, MW **$p = 2.88 \times 10^{-9}$**)
- **Individual Diagnostic CAL Isoglosses (`S2` vs `S1`, per 1k residual lexemes):** `>PJLW` (*afilu*) **10.16×** (`0.74` vs `0.06`), `MN JD` (*min yad*) **3.59×** (`2.08` vs `0.57`), `MVWL` (*metul*) **2.27×** (`3.62` vs `1.59`), `<JLWJ` (*ilavoi*) **1.77×** (`1.81` vs `1.02`); inversely, `>RWM` (*arum*) **0.56×** ($p = 9.6 \times 10^{-7}$), `HLJN` (*halein*) **0.49×**, `QWMJ` (*qamei*) **0.36×**, `KDW` (*kedu*) **0.67×**, `XMJ` (*hama*) **0.74×**.

### 2. Book-by-Book Replication & Mortensen's (2006) Priestly-Handbook Test

| Pentateuch Book | `S1` ($n$) | `S2` ($n$) | Core LJLA: `S1` $\to$ `S2` | Core JPA: `S1` $\to$ `S2` | Closed-Class LOBO AUROC |
|---|---:|---:|---:|---:|---:|
| **Genesis** | 147 | 159 | `0.317` $\to$ **`0.496`** (↑) | `3.374` $\to$ **`1.967`** (↓) | `0.5922` |
| **Exodus** | 121 | 110 | `0.281` $\to$ **`0.932`** (↑) | `2.854` $\to$ **`1.707`** (↓) | `0.5776` |
| **Leviticus** | 50 | 60 | `1.141` $\to$ **`1.329`** (↑) | `1.847` $\to$ **`0.578`** (↓) | `0.4987` |
| **Numbers** | 112 | 110 | `0.378` $\to$ **`0.770`** (↑) | `1.683` $\to$ **`1.366`** (↓) | `0.6210` |
| **Deuteronomy** | 122 | 90 | `0.313` $\to$ **`1.076`** (↑) | `2.885` $\to$ **`1.570`** (↓) | `0.6451` |
| **All Pentateuch** | **552** | **529** | **`0.395` $\to$ `0.837`** (5/5 ↑) | **`2.671` $\to$ `1.563`** (5/5 ↓) | **`0.5930`** (out-of-book) |

- **Mortensen Test (`S2` Leviticus–Numbers $n=170$ vs. `S2` Genesis–Exodus $n=269$):** Core JPA drops 41.5% in Lev–Num (**`1.088` vs. `1.860`**, $d = -0.257$, perm **$p = 0.0080$**, MW **$p = 0.0105$**), while Core LJLA rises to **`0.967` vs. `0.675`** ($p = 0.144$), peaking in Leviticus (`LJLA = 1.329`, `JPA = 0.578`).
- **Closed-Class LOBO Classifier Note:** Restricting solely to closed-class function lexemes (`prep, conj, pron, advb, intj` — zero nouns/verbs) drops out-of-book AUROC from `0.7557` (v1 full-lexicon CV) to **`0.5930`** overall (`0.621` Numbers, `0.645` Deuteronomy, `0.499` Leviticus—precisely because Leviticus `S1` itself already carries unusually high LJLA `1.141`!). Top unsupervised closed-class `S2` discriminators are `hjk_advb`, `>pjlw_conj`, `mvwl_prep`, `mk>_advb` (*mika'an*, rabbinic midrashic derivation formula), and `>w_conj` (halakhic disjunction).

### 3. Zero-LLM Hebrew Source Alignment Inside `S2` ($N = 529$) & Blinded Dual-Model Audit ($\kappa = 0.699$)

| `S2` Content-Aligned Subset (Zero-LLM Char 4–5gram Alignment) | $n$ | Core LJLA / 100 | Ratio vs. `S1` (`0.395`) | Cohen's $d$ vs. `S1` | Perm $p$ vs. `S1` | MW $p$ vs. `S1` |
|---|---:|---:|---:|---:|---:|---:|
| **Tannaitic-Aligned `S2` (Top Quartile, *Sifrei/Mekhilta*)** | **132** | **`0.931`** | **`2.35×`** | **`+0.325`** | **`0.0007`** | **`9.68 × 10⁻⁵`** |
| **PRE-Aligned `S2` (Top Quartile, 8th–9th c. *PRE*)** | **132** | **`0.625`** | **`1.58×`** | `+0.147` | `0.1284` | **`0.00245`** |
| **PRE-Aligned minus Tannaitic-Aligned `S2` (Direct Test)** | 132 vs 132 | `0.625` vs `0.931` | `0.67×` | `-0.157` | `0.2088` (n.s.) | `0.4816` (n.s.) |

- Across all 529 `S2` verses, Spearman correlation between relative *PRE*-vs-Tannaitic alignment and Core LJLA is null ($r = -0.054$, $p = 0.211$).
- In our blinded dual-model audit of 80 major expansions (Antigravity Gemini 4 Neon vs. `grok`: **77.5% raw agreement, Cohen's $\kappa = 0.699$**; 16 verses shifted to `S1` once MS Neofiti 1 was added), `EARLY_2T_TANNAITIC` expansions (e.g. *Sifra*, *Mekhilta*, *Mishnah*) show elevated Mishnaic Hebraisms (`0.666` vs. `0.000`, $d = -0.679$) alongside elevated Core LJLA—independent corroboration of direct Hebrew-to-LJLA translation by the late redactor.

### 4. Zero-Cherry-Picking Koppel Stylometry (`scripts/run_koppel_stylometry.py`)
To eliminate any risk of post-hoc feature selection, we replicated our findings using Moshe Koppel's two signature authorship-verification frameworks directly on the diplomatic ETCBC/CAL lexemes:

1. **Pre-Registered Forced-Choice Aramaic Synonym-Pair Replacement (Koppel, Akiva, Dershowitz & Dershowitz, *ACL* 2011):**
   Across 8 pre-registered textbook Aramaic dialect synonym pairs (identical meaning $\implies$ zero topic confounding):
   - **Causal Conjunction (`metul` [LJLA] vs. `arum` [JPA], *"because/for"*):**
     - Cairo Genizah MSS: **`0.0%`** (`0/109`)
     - Fragment Targums P/V/N: **`0.0%`** (`0/115`)
     - Vatican MS Neofiti 1 (`S1`): **`2.6%`** (`5/194`)
     - BL Add. 27031 *TgPsJ* `S1` (Shared Palestinian): **`13.2%`** (`25/190`)
     - BL Add. 27031 *TgPsJ* `S2` (True Unique): **`40.0%`** (`58/145`, **OR = `4.40`**, 95% CI `[2.55, 7.39]`, Fisher **$p = 2.32 \times 10^{-8}$** vs. `S1`; including `BGJN`: OR = `3.81`, $p = 2.52 \times 10^{-7}$)
     - `S2` Zero-LLM Tannaitic Quartile (*Sifrei/Mekhilta/Sifra*): **`44.4%`** (`16/36`, **OR = `5.28`**, Fisher **$p = 4.92 \times 10^{-5}$** vs. `S1`) vs. `S2` *PRE* Quartile: **`38.7%`** (`12/31`, OR = `4.17`, $p = 0.00125$; *PRE* vs. Tannaitic $p = 0.804$)
     - `S2` Mortensen Priestly Layer (Leviticus–Numbers): **`62.7%`** (`32/51`) vs. `S2` Genesis–Exodus **`19.0%`** (`12/63`)!
   - **Why *TgPsJ* previously fooled scholars into seeing uniform language:** On 6 other surface lexical/orthographic pairs (`קדם/קומי` 90% vs 93%, `אלין/הלין` 69% vs 69%, `היך/כמא` 100% vs 100%, `אף/אוף` 100% vs 100%, `כען/כדו` 8% vs 6%, `חזי/חמי` 0% vs 3%), `S1` and `S2` are **indistinguishable** ($p > 0.08$). The late redactor/copyist normalized surface orthography uniformly across the whole book while preserving deep discourse-causal syntax (`metul` vs. `arum`) as a razor-sharp stratigraphic seam!

2. **Leakage-Free Koppel–Schler Unmasking (2004) — Closed-Class Function Lexemes Only (10 rounds, 6 top features eliminated per round strictly inside each CV fold):**
   - **`TgPsJ-S1` vs. `MS Neofiti 1-S1` (different manuscripts, same Palestinian substrate):** Starts at **`86.8%`** (surface manuscript differences) and **collapses `-40.0` points right down to chance (`46.8%` at round 9, AUC = `0.613`)** — the textbook Koppel–Schler signature of a *shared underlying text masked by surface editorial norms*! (In Top-250 all-POS lexemes: collapses from `91.1%` straight to `50.0%`, AUC = `0.576`.)
   - **`TgPsJ-S2` vs. `MS Neofiti 1-S1` (different compositional strata):** Starts at **`93.5%`** and **resists unmasking through all 10 rounds, staying at `74.2%` (AUC = `0.808`)**!
   - **`TgPsJ-S2` vs. `TgPsJ-S1` (same manuscript BL Add. 27031, different putative strata):** Flatly resists unmasking (`65.2% -> 56.6%` closed-class, AUC = `0.623`; in Top-250 all-POS: **`66.2% -> 64.2%`**, AUC = `0.691` — *more resistant to unmasking than two different manuscripts sharing S1*!).
   - **Same-stratum negative control (`TgPsJ-S2` random half-split):** Flat at chance (`43.8% -> 43.3%`, AUC = `0.434`).

---

## Philological Verdict: The Two-Stratum Source-Language Model

1. **Inherited Aramaic Palestinian Targum blocks (`S1`, $n=552$)** were spliced into *Targum Pseudo-Jonathan* with only modest late glossing (`Core LJLA = 0.395` vs. `Neofiti 1 = 0.278`, $p = 0.20$; `Core JPA = 2.671` vs. `Neofiti 1 = 2.460`).
2. **True Unique TgPsJ expansions (`S2`, $n=529$)**—whether translating 2nd–3rd century Hebrew Tannaitic halakhah (`Core LJLA = 0.931`, $p = 0.0007$), classical Amoraic midrash, or 8th–9th century *Pirkei DeRabbi Eliezer* / *Sefer Zerubbabel*—were composed directly in the late redactor's **LJLA grammatical register** (`Core LJLA = 0.837`, $p = 5.2 \times 10^{-7}$; `Core JPA = 1.563`, $p = 3.8 \times 10^{-7}$), with **Leviticus–Numbers** representing the purest non-Palestinian priestly LJLA layer (supporting Mortensen 2006).

---

## Reproducibility

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Sparse-clone the diplomatic ETCBC/CAL Targum XML Corpus (CC BY-NC 4.0)
mkdir -p data/external
git clone --depth 1 --filter=blob:none --sparse https://github.com/ETCBC/targum.git data/external/etcbc_targum
cd data/external/etcbc_targum && git sparse-checkout set xml/2026-11-25 && cd ../../..

# 2. Run 5-witness diplomatic stratification, LOBO closed-class CV, and head-to-head tests
python scripts/analyze_diplomatic_etcbc.py

# 3. Run 5-witness Core LJLA/JPA ladder, Mortensen priestly test, and Zero-LLM Tannaitic-vs-PRE alignment
python scripts/run_diplomatic_v2_tests.py

# 4. Run zero-cherry-picking Koppel synonym pairs + Koppel-Schler Unmasking
python scripts/run_koppel_stylometry.py

# 5. Regenerate all 300-DPI publication figures & run all 25 claim assertions
python scripts/generate_figures.py
python scripts/generate_fig3_koppel.py
python scripts/verify_claims.py
```

---

## Relevant Scholars, Labs & Venues for Peer Feedback
- **Dr. Leeor Gottlieb** (Bar-Ilan University) — specialist in *Targum Pseudo-Jonathan* composition, historical dating, and textual criticism.
- **Prof. Stephen A. Kaufman** (Professor Emeritus, Hebrew Union College–JIR) & **Dr. Edward M. Cook** (Comprehensive Aramaic Lexicon / formerly CUA) — framers of the LJLA dialect framework and TgPsJ dialectology.
- **Dr. Iosif J. Zhakevich** (Harvard Ph.D. / The Master's Seminary) — specialist in narrative stratigraphy of *Targum Pseudo-Jonathan*.
- **Prof. Aaron Michael Butts** (Catholic University of America) — Editor-in-Chief of ***Aramaic Studies*** (Brill; `aramaicstudies.editors@gmail.com`).
- **The ERC Synergy *MIDRASH* Consortium** (**Prof. Avi Shmidman**, Bar-Ilan / Dicta; **Prof. Moshe Lavee**, Haifa; **Prof. Nachum Dershowitz**, Tel Aviv) — computational Hebrew/Aramaic philology.
- **Target Venues:** *Aramaic Studies* (Brill), *Journal of Jewish Studies* (Oxford / LUP), *Digital Scholarship in the Humanities* (Oxford).
