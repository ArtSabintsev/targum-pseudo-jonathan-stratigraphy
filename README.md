# Aramaic Stratigraphy of *Targum Pseudo-Jonathan*

**Quantitative evidence for a Two-Stratum Source-Language Model across five diplomatic Pentateuch Targum witnesses — British Library Add. MS 27031 (*Pseudo-Jonathan*), Vatican MS Neofiti 1, *Targum Onqelos*, Fragment Targums P/V/N, and 39 Cairo Genizah manuscripts.**

![Forced-Choice Causal Synonym and Iterative Feature Elimination](figures/fig3_synonym_pairs_and_unmasking.png)

---

## Part I: Plain-English Overview

### The Puzzle
*Targum Pseudo-Jonathan* is an ancient Aramaic translation of the Five Books of Moses (the Torah) packed with hundreds of extra stories, legends, and legal details woven directly into the text.

For over a century, scholars have struggled to explain a strange contradiction inside it:
- Many passages preserve **very old Jewish traditions** from the Second Temple and early rabbinic eras (c. 100 BCE–200 CE).
- Other passages contain **unmistakably late post-Islamic details**—most famously Genesis 21:21 naming Ishmael's wives **Adisha** (Aisha) and **Fatima**, and Deuteronomy 34:3 naming the early-Islamic apocalyptic figure **Armilus**.

This produced two competing theories:
1. **Ancient core with late patches:** The text is essentially an ancient pre-rabbinic Aramaic Targum with a few late medieval edits pasted on top.
2. **One late author rewriting everything:** One 8th–10th century writer (or school) assembled the entire work and rewrote all of it into a single artificial late dialect called **Late Jewish Literary Aramaic (LJLA)**.

### What We Found
Instead of using homogenized printed editions, we analyzed **68 expert-lemmatized diplomatic manuscripts** across all five physical Aramaic Pentateuch traditions (39 Cairo Genizah parchment fragments, Fragment Targums P/V/N, Vatican MS Neofiti 1, *Targum Onqelos*, and British Library Add. MS 27031).

We subtracted the literal *Onqelos* base word-by-word from *Pseudo-Jonathan* and split its **1,081 major expansions** into two clean groups:
- **Shared Palestinian (`S1`, 552 verses):** Expansions that also appear in older Palestinian Aramaic manuscripts (*Neofiti 1*, *Fragment Targums*, or *Cairo Genizah*).
- **True Unique (`S2`, 529 verses):** Expansions found *only* in *Pseudo-Jonathan*.

**Result: Both extreme theories are half-wrong.** The 8th–10th century composer worked like a **bilingual collage editor**:
1. **He pasted in older *Aramaic* Targum passages largely intact (`S1`).** Using a strict forced-choice test on two Aramaic words that mean the exact same thing — *"because/for"* (`metul` [late] vs. `arum` [classical Palestinian]) — *Cairo Genizah* and *Fragment Targums* use `metul` **0.0%** of the time, *Neofiti 1* **2.6%**, and *Pseudo-Jonathan* `S1` only **13.2%**. Even when a classifier strips out the top 60 closed-class function words (Unmasking), *Pseudo-Jonathan* `S1` and *Neofiti 1* collapse right down to random chance (**86.8% → 46.8%**)—the mathematical signature of the *same underlying text* masked by minor surface copyist conventions.
2. **Whenever he translated *Hebrew* rabbinic sources into Aramaic himself (`S2`), he wrote in his own late dialect — no matter how old the story was.** In `S2`, `metul` jumps to **40.0%** (odds ratio **4.40**, $p = 2.3 \times 10^{-8}$), and `S2` refuses to collapse under Unmasking (**93.5% → 74.2%** against *Neofiti 1*). Crucially, **2nd–3rd century Tannaitic Hebrew legal passages** (*Mekhilta, Sifrei, Sifra*) inside `S2` use **44.4%** `metul` ($p = 4.9 \times 10^{-5}$ vs. `S1`)—completely indistinguishable from **8th–9th century *Pirkei DeRabbi Eliezer*** passages (**38.7%**, $p = 0.80$).
3. **Why earlier scholars saw uniform language:** On six surface vocabulary pairs (*before, these, like, also, now, see*), `S1` and `S2` are virtually identical—meaning copyists or the final redactor normalized surface spelling across the entire book, while deeper clause-level syntax (`metul` vs. `arum`) preserved the compositional seam.
4. **Leviticus–Numbers stands out sharply:** Inside `S2`, the priestly/ritual expansions in **Leviticus and Numbers** hit **62.7%** `metul` (`32/51`) vs. **19.0%** in Genesis–Exodus (`12/63`) and drop classical Palestinian grammar by **41.5%** ($p = 0.008$)—quantitatively confirming Beverly Mortensen's (2006) thesis that Leviticus–Numbers reflects a distinct priestly manual.

![Five-Witness Diplomatic Manuscript Ladder and Book-by-Book Replication](figures/fig1_five_witness_manuscript_ladder.png)

---

## Part II: Academic Abstract & Methodology

### Abstract
The compositional unity and dialectal stratigraphy of *Targum Pseudo-Jonathan* (BL Add. MS 27031) remain central open problems in Aramaic philology. Analyzing all **68 morphologically parsed diplomatic XML manuscripts** from the ETCBC/CAL Targum Corpus (Zenodo DOI: `10.5281/zenodo.24637153`, snapshot `2026-11-25`), we subtract *Targum Onqelos* (Cohen/Sperber) at the CAL lexeme level and stratify *Pseudo-Jonathan*'s 1,081 major expansions into **Shared Palestinian (`S1`, $n=552$)**—attested in Vatican MS Neofiti 1, Fragment Targums P/V/N, or 39 Cairo Genizah MSS—and **True Unique TgPsJ (`S2`, $n=529$)**.

To eliminate post-hoc feature selection and topic confounding, we evaluate `S1` vs. `S2` using:
1. **Pre-registered forced-choice Aramaic synonym pairs** (following Koppel, Akiva, Dershowitz & Dershowitz 2011),
2. **Leakage-free iterative feature elimination (Unmasking)** strictly on closed-class function lexemes (`sp in {prep, conj, pron, advb, intj}`) with in-fold elimination and a same-stratum negative control (following Koppel & Schler 2004),
3. **Five-witness diagnostic CAL lexeme profiling** across all five Torah books, and
4. **Zero-LLM Hebrew source alignment** across all 529 `S2` verses against 3,078 Tannaitic Hebrew units (*Sifrei Devarim, Sifrei Bamidbar, Mekhilta d'R. Yishmael, Sifra*) vs. 654 *Pirkei DeRabbi Eliezer* units, cross-checked by a blinded dual-model content-era audit ($n=80$, Cohen's $\kappa = 0.699$).

Results support a **Two-Stratum Source-Language Model**: the linguistic boundary inside *Targum Pseudo-Jonathan* tracks the **language of the source being incorporated** (spliced Aramaic Palestinian Targum `S1` vs. freshly translated Hebrew rabbinic sources `S2`), rather than the historical antiquity of the underlying tradition.

---

### Data Provenance & Stratification

All diplomatic analyses restrict strictly to `reading="0"` (base manuscript text, excluding marginalia and interlinear glosses) from `ETCBC/targum/xml/2026-11-25` (CC BY-NC 4.0; fetched locally via script and not redistributed in this MIT repository):

| Witness | Edition / Manuscript | Aligned Verses | Role |
|---|---|---:|---|
| *Targum Pseudo-Jonathan* | BL Add. MS 27031 (Clarke 1984) | 5,823 | Target text |
| *Targum Onqelos* | Cohen (1992) / Sperber (1959) | 5,852 | Literal baseline subtracted token-by-token |
| *Targum Neofiti* | Vatican MS Neofiti 1 | 5,831 | Complete Palestinian Targum control |
| *Fragment Targums* | MSS P, V, N (Klein 1980) | 1,053 | Palestinian Targum control |
| *Cairo Genizah Targums* | 39 MSS A–Z (Klein 1986) | 984 | Physical 8th–11th c. JPA ground-truth anchor |

Major TgPsJ expansions ($\ge 12$ residual lexemes over *Onqelos* and $\ge +8$ net added lexemes; $N = 1,081$) are assigned to **`S1_shared_palestinian` ($n=552$)** if their non-boilerplate residual content lexemes share $\ge 22\%$ overlap with a non-literal expansion ($\ge 8$ residual lexemes) in MS Neofiti 1 ($n=456$), Fragment Targums P/V/N ($n=73$), or Cairo Genizah MSS ($n=23$); all remaining major expansions form **`S2_true_unique_tgpsj` ($n=529$)**.

---

### Key Quantitative Findings

#### 1. Pre-Registered Forced-Choice Synonym-Pair Analysis (`scripts/run_synonym_and_unmasking.py`)
Eight textbook Aramaic dialect synonym pairs (Cook 1986; Kaufman 1993/2013; Sokoloff DJPA) were evaluated without post-hoc filtering. Because both lexemes carry identical meaning, topic confounding is ruled out structurally.

**Causal Conjunction Ladder (`metul` [LJLA] vs. `arum` [JPA], *"because/for"*):**

| Manuscript Witness / Stratum | `metul` Share | Counts (`metul` / total) | Fisher Exact vs. `S1` |
|---|---:|---:|---|
| 1. Cairo Genizah MSS (39 MSS) | **`0.0%`** | `0 / 109` | — |
| 2. Fragment Targums P/V/N | **`0.0%`** | `0 / 115` | — |
| 3. Vatican MS Neofiti 1 (`S1`) | **`2.6%`** | `5 / 194` | — |
| 4. BL Add. 27031 *TgPsJ* — `S1` Shared Palestinian | **`13.2%`** | `25 / 190` | baseline |
| 5. BL Add. 27031 *TgPsJ* — `S2` True Unique | **`40.0%`** | `58 / 145` | **OR = `4.40`** (95% CI `[2.55, 7.39]`), **$p = 2.32 \times 10^{-8}$** |
| — `S2` Genesis–Exodus (narrative) | **`19.0%`** | `12 / 63` | — |
| — `S2` Leviticus–Numbers (priestly) | **`62.7%`** | `32 / 51` | **OR = `11.1`** vs. `S1`; **OR = `7.16`** vs. `S2` Gen–Exod |
| — `S2` Tannaitic-Aligned Q1 (*Sifrei/Mekhilta/Sifra*, $n=132$) | **`44.4%`** | `16 / 36` | **OR = `5.28`** (`[2.42, 11.29]`), **$p = 4.92 \times 10^{-5}$** |
| — `S2` *PRE*-Aligned Q4 (8th–9th c. *PRE*, $n=132$) | **`38.7%`** | `12 / 31` | **OR = `4.17`** (`[1.83, 9.48]`), **$p = 0.00125$** (*vs. Tan Q1: $p = 0.804$*) |

* **Including `BGJN` (*begin*) in the JPA denominator (`metul` vs. `arum + begin`):** `S1 = 10.8%` (`25/232`) $\to$ `S2 = 31.5%` (`58/184`), **OR = `3.81`**, $p = 2.52 \times 10^{-7}$.
* **Surface-normalized pairs (`S1` vs. `S2`, all $p > 0.08$):** `קדם/קומי` (89.6% vs 92.9%), `אלין/הלין` (68.6% vs 68.8%), `היך/כמא` (100% vs 100%), `אף/אוף` (100% vs 100%), `כען/כדו` (7.8% vs 6.2%), `חזי/חמי` (0.0% vs 3.4%). Copyist/redactional normalization flattened surface vocabulary while sparing deep discourse-causal syntax.

#### 2. Leakage-Free Iterative Feature Elimination / Unmasking (`scripts/run_synonym_and_unmasking.py`)
Balanced contiguous chunks evaluated over 10 rounds of 5-fold LinearSVC CV, eliminating the top 3 positive and top 3 negative closed-class features per round **strictly inside each training fold** (zero hand-picked features):

| Comparison | Feature Space | Round 0 Acc | Round 9 Acc | Total Drop | Mean AUC | Interpretation |
|---|---|---:|---:|---:|---:|---|
| `TgPsJ-S1` vs. `MS Neofiti 1` | Closed-class only | `86.8%` | **`46.8%`** | **`-40.0 pts`** | `0.613` | Rapid collapse to chance: shared Palestinian substrate |
| `TgPsJ-S2` vs. `MS Neofiti 1` | Closed-class only | `93.5%` | **`74.2%`** | `-19.3 pts` | **`0.808`** | Resists unmasking: distinct compositional stratum |
| `TgPsJ-S2` vs. `TgPsJ-S1` | Closed-class only | `65.2%` | **`56.6%`** | `-8.6 pts` | `0.623` | Shallow decline within the same manuscript |
| `TgPsJ-S2` vs. `TgPsJ-S1` | Top-250 all-POS | `66.2%` | **`64.2%`** | **`-2.0 pts`** | **`0.691`** | More resistant than `TgPsJ-S1` vs. `Neofiti 1` (`0.576`, `91.1% -> 50.0%`) |
| Negative Control (`S2` half-split) | Closed-class only | `43.8%` | `43.3%` | `-0.5 pts` | `0.434` | Flat at chance (confirms zero fold leakage) |

#### 3. Five-Witness Core LJLA / Core JPA Ladder & Book-by-Book Replication (`scripts/run_diplomatic_v2_tests.py`)
Measuring Core LJLA (`MVWL`, `<JLWJ` [prep], `>PJLW`, `TRJ<SR`, `MN JD`) vs. Core JPA (`>RWM`, `XMJ`, `KDW`, `HLJN`, `QWMJ`, `>RW`) per 100 residual lexemes:

| Witness / Stratum | $n$ | Core LJLA / 100 | Core JPA / 100 | LJLA : JPA Ratio |
|---|---:|---:|---:|---:|
| 1. Cairo Genizah MSS | 297 | `0.120` | `3.520` | `1 : 29.3` |
| 2. Fragment Targums P/V/N | 439 | `0.200` | `2.097` | `1 : 10.5` |
| 3. Vatican MS Neofiti 1 (`S1`) | 506 | `0.278` | `2.460` | `1 : 8.8` |
| 4. BL Add. 27031 *TgPsJ* — `S1` | 552 | `0.395` | `2.671` | `1 : 6.8` |
| 5. BL Add. 27031 *TgPsJ* — `S2` | 529 | **`0.837`** | **`1.563`** | **`1 : 1.9`** |

* **`S2` vs. `S1`:** Core LJLA **2.12×** ($d = +0.244$, 10k-perm $p = 0.0001$, MW $p = 5.22 \times 10^{-7}$); Core JPA **0.585×** ($d = -0.307$, 10k-perm $p = 0.0001$, MW $p = 3.82 \times 10^{-7}$).
* **`TgPsJ-S1` vs. `MS Neofiti 1`:** No significant Core LJLA divergence ($p = 0.199$, MW $p = 0.279$).
* **Book-by-book replication (10/10 directional predictions, exact sign-test $p = 0.002$):** Core LJLA rises `S1 -> S2` in all 5 Torah books (Gen `0.32->0.50`, Exod `0.28->0.93`, Lev `1.14->1.33`, Num `0.38->0.77`, Deut `0.31->1.08`), while Core JPA drops `S1 -> S2` in all 5 books (Gen `3.37->1.97`, Exod `2.85->1.71`, Lev `1.85->0.58`, Num `1.68->1.37`, Deut `2.89->1.57`).
* **Mortensen (2006) Priestly Test (`S2` Lev–Num $n=170$ vs. `S2` Gen–Exod $n=269$):** Core JPA drops 41.5% (`1.088` vs. `1.860`, $d = -0.257$, perm $p = 0.0080$, MW $p = 0.0105$).
* **Lexicographic finding:** In Leave-One-Book-Out closed-class classification (overall out-of-book AUROC = `0.593`, Numbers `0.621`, Deuteronomy `0.645`), **adverbial `היך` (`hjk_advb`)** strongly characterizes `S2` (`+1.203`) whereas **prepositional `היך` (`hjk_prep`)** characterizes `S1` (`-0.823`).

![Zero-LLM Hebrew Source Alignment and CAL Isogloss Enrichment](figures/fig2_content_era_and_isoglosses.png)

---

### Limitations & Open Next Steps
1. **Neofiti marginalia (`reading != "0"`):** Current diplomatic parsing evaluates base manuscript text (`reading="0"`); incorporating Vatican MS Neofiti 1's interlinear and marginal glosses is a natural extension.
2. **Unsupervised blind decomposition:** Applying unsupervised clustering directly to BL Add. MS 27031 *blind* to MS Neofiti 1 and measuring recovery of the `S1`/`S2` boundary is the clearest next test.
3. **Leviticus `S1` anomaly:** Even `S1` Leviticus exhibits elevated Core LJLA (`1.141` vs. `0.281–0.378` in the other four books), warranting focused manuscript-critical inspection of Leviticus's Palestinian Targum transmission.

---

### Reproducibility

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Sparse-clone the diplomatic ETCBC/CAL Targum XML Corpus (CC BY-NC 4.0)
mkdir -p data/external
git clone --depth 1 --filter=blob:none --sparse https://github.com/ETCBC/targum.git data/external/etcbc_targum
cd data/external/etcbc_targum && git sparse-checkout set xml/2026-11-25 && cd ../../..

# 2. Run 5-witness diplomatic stratification & closed-class LOBO cross-validation
python scripts/analyze_diplomatic_etcbc.py

# 3. Run 5-witness Core LJLA/JPA ladder, Mortensen test & zero-LLM Hebrew alignment
python scripts/run_diplomatic_v2_tests.py

# 4. Run forced-choice synonym pairs & leakage-free Unmasking
python scripts/run_synonym_and_unmasking.py

# 5. Regenerate all figures & run the 25-assertion verification suite
python scripts/generate_figures.py
python scripts/generate_fig3_unmasking.py
python scripts/verify_claims.py
```

---

### References
- Clarke, E. G. (1984). *Targum Pseudo-Jonathan of the Pentateuch: Text and Concordance*. Ktav.
- Cook, E. M. (1986). *Rewriting the Bible: The Text and Language of the Pseudo-Jonathan Targum*. Ph.D. diss., UCLA.
- ETCBC / Comprehensive Aramaic Lexicon (2026). *The ETCBC Targum Corpus* (`xml/2026-11-25`). Zenodo DOI: `10.5281/zenodo.24637153`.
- Flesher, P. V. M., & Chilton, B. (2011). *The Targums: A Critical Introduction*. Baylor University Press.
- Kaufman, S. A. (1993, 2013). "The Dialectology of Late Jewish Literary Aramaic." *Aramaic Studies*.
- Klein, M. L. (1980). *The Fragment-Targums of the Pentateuch*. Biblical Institute Press; (1986) *Genizah Manuscripts of Palestinian Targum to the Pentateuch*. HUC Press.
- Koppel, M., & Schler, J. (2004). "Authorship Verification as a One-Class Classification Problem." *ICML 2004*.
- Koppel, M., Akiva, N., Dershowitz, I., & Dershowitz, N. (2011). "Unsupervised Decomposition of a Document into Authorial Components." *ACL 2011*.
- Mortensen, B. P. (2006). *The Priesthood in Targum Pseudo-Jonathan: Renewing the Profession*. Brill.
- Shinan, A. (1992). *The Embroidered Targum: The Aggadah in Targum Pseudo-Jonathan of the Pentateuch*. Magnes Press.
