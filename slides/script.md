# Seminar Presentation Script

- **Deck:** [`slides/slides.tex`](slides.tex) (`build/slides.pdf`, 20 slides total: Title + 17 main slides + 2 References)
- **Requirements:** Aligned with [`LM-code_requirements.pdf`](../LM-code_requirements.pdf) Section II (all 9 required seminar sections, $\le 20$ slides)
- **Style:** Beginner-friendly, plain spoken English (B1 level), short sentences, exact numbers from `slides/generated/e1_numbers.tex`

---

## Pronunciation Guide (Quick Reference)

- **Authors & Papers:**
  - **Eigler:** *EYE-gler* · **Libovický:** *LEE-bo-vits-kee* · **Hurych:** *HOO-rikh*
  - **DHP:** *D-H-P* · **JuStRank:** *just-rank*
- **Datasets & Benchmarks:**
  - **MOCHA:** *MOH-kuh* · **SEAHORSE:** *SEE-horse* · **RoSE:** *rose* · **CUS-QA:** *cuss-Q-A*
- **NLP Metrics & Models:**
  - **BLEU:** *blue* · **chrF:** *char-F* · **ROUGE:** *roozh* · **METEOR:** *MEE-tee-or*
  - **BERT / BERTScore:** *bert / bert-score* · **PhoBERT:** *fuh-bert* (Vietnamese *Phở* + *BERT*)
  - **BLEURT:** *blert* · **COMET:** *KOM-et* · **XLM-R:** *X-L-M-R*
  - **Qwen:** *chwen* (or *kwen*) · **Llama:** *LAH-mah* · **Gemini:** *JEM-in-eye*
- **Math & Statistical Terms:**
  - **$r_{\text{syn}}$:** *R-sin* (or *R synthetic*) · **$r_{\text{hum}}$:** *R-hum* (or *R human*)
  - **MC:** *M-C* (*meta-correlation*) · **$\Delta\text{MC}$:** *delta M-C*
  - **$\rho$:** *roh* (Spearman's rho) · **$\alpha$:** *AL-fuh* · **$\ell$:** *level L*
  - **Krippendorff's $\alpha$:** *KRIP-en-dorf's AL-fuh*
- **Vietnamese Tone Example (Slide 15):**
  - *ma / má / mà / mả / mã / mạ*: level (*ma*), rising (*máh*), falling (*màh*), dipping (*mảh*), creaky rising (*mãh*), heavy/glottalized (*mạ*)

---

## Slide 1 — Title (~15 sec)
> **Slide:** *How Much Can We Trust Synthetic Metric Validation?*

Hello everyone. We are Loc, Triet, Khoa, and Tuan.
Today we present: **How much can we trust synthetic metric validation?**
We audit LLM-generated quality degradation for metric validation, with Vietnamese as our low-resource test case.

---

## Slide 2 — 1. Introduction & Motivation (~40 sec)
> **Slide:** *1. Introduction & motivation: why metric validation matters*

In NLP, we trust automatic metrics only because their scores agree with human judgments on a benchmark.
The bottleneck is that human ratings are slow, costly, and mostly in English — for example, WMT25 has no English–Vietnamese pair.
When metrics are faulty, they pick the wrong models and fail silently in low-resource languages like Vietnamese.

So our core question is:
**Can LLM-generated synthetic mistakes replace human ratings when testing NLG metrics?**

---

## Slide 3 — 2. Problem Description (~50 sec)
> **Slide:** *2. Problem description: scope, inputs, outputs, and example*

Here is the problem in plain terms:
- **Goal:** Check whether synthetic damage levels $\ell \in \{0 \ldots 5\}$ rank metrics the same way human scores $h(x)$ do.
- **Scope:** We audit existing metrics and LLM judges on English and Vietnamese. We do not train new metrics or build a leaderboard.
- **Inputs & Outputs:** We take a reference $r$, LLM-damaged texts $x_\ell$, 28 metric setups, and human scores $h(x)$, and output metric rankings, meta-correlation ($\text{MC}$) with confidence intervals, and label-quality checks.

In the example on the right, the reference is *"They left with prescriptions."*
The LLM writes *"They left with medicine"* for Level 0, and outputs the **exact same sentence** for Levels 1 and 2 — injecting label noise directly into the evaluation.

---

## Slide 4 — 3a. Background: Lexical & Surface Metrics (~40 sec)
> **Slide:** *3a. Background: lexical & surface NLP metrics*

Before looking at results, let's briefly explain the four surface metric families we test:
- **BLEU** (*blue*) checks exact 1-to-4-word overlap. It is fast, but misses synonyms like *car* vs. *auto*.
- **chrF** (*char-F*) checks character and word $n$-gram overlap. It handles typos well, but has no meaning check.
- **ROUGE** (*roozh*) checks word recall and longest common subsequence (**ROUGE-L**). Its default tokenizer strips Vietnamese accents.
- **METEOR** (*MEE-tee-or*) aligns words using stems and synonyms.

Each family has 4 small parameter variants, so the 28 setups act like roughly 7 independent metrics.

---

## Slide 5 — 3b. Background: BERT, Neural Metrics & LLM Judges (~40 sec)
> **Slide:** *3b. Background: BERT, neural metrics & LLM judges*

On the neural side:
- **BERTScore** uses contextual word vectors from **BERT** (Bidirectional Encoder Representations from Transformers) and cosine similarity, so it matches meaning rather than just exact words. We add **PhoBERT** (*fuh-bert*) for Vietnamese.
- **BLEURT** (*blert*) fine-tunes BERT to predict human Direct Assessment scores.
- **COMET** (*KOM-et*) uses a cross-lingual **XLM-R** encoder trained on translation ratings, including a reference-free **QE** (Quality Estimation) mode.
- **LLM-as-a-Judge** prompts Qwen3-30B and Gemini to score outputs 1–5 using a rubric, letting us test whether a judge favors its own synthetic text.

---

## Slide 6 — 3c. Background: Math Metrics (~40 sec)
> **Slide:** *3c. Background: math metrics ($r_{\text{syn}}$, $r_{\text{hum}}$, MC, and $\alpha$)*

Here are the math metrics we use:
- **Spearman $\rho$** (*roh*) measures whether two rankings go in the same order, from $-1$ to $+1$.
- **$r_{\text{syn}}^{(k)}$** (*R-sin*) checks if metric $k$ gives lower scores to higher damage levels.
- **$r_{\text{hum}}^{(k)}$** (*R-hum*) checks if metric $k$ agrees with real human scores.
- **MC** (*meta-correlation*) is the correlation between $r_{\text{syn}}$ and $r_{\text{hum}}$ across all 28 setups — telling us if synthetic labels rank metrics in the same order as humans.
- **$\Delta\text{MC}$** (*delta M-C*) measures how much $\text{MC}$ drops after removing noisy items, with 1,000-resample 95% confidence intervals.
- **Krippendorff's $\alpha$** (*AL-fuh*) measures how often our two human raters agree on the 0–5 damage labels.

---

## Slide 7 — 4a. Baseline Framework: Eigler et al. (ACL 2026 SRW) (~50 sec)
> **Slide:** *4a. Baseline framework: Eigler et al. (ACL 2026 SRW)*

Let's walk through the framework used in the reference paper, *LLM as a Meta-Judge* by Eigler (*EYE-gler*), Libovický (*LEE-bo-vits-kee*), and Hurych (*HOO-rikh*).
First, they take a reference and ask an LLM to damage it at six levels from 0 to 5:
- Level 0 is a clean paraphrase, Level 1 is surface noise, Level 2 is omission, Level 3 is a minor entity error, Level 4 is a major swap or negation, and Level 5 is fluent but wrong.
That damage level $\ell$ is used as the pseudo-label.
Then, across 28 metric setups, they compute $r_{\text{syn}}$, $r_{\text{hum}}$, and the meta-correlation $\text{MC}$.
They report high $\text{MC}$ on question answering — up to **0.956** on Czech CUS-QA and **0.872** on English MOCHA — while summarization and translation are much less stable.

---

## Slide 8 — 4b. Flaws of the Baseline Paper & Related Work (~50 sec)
> **Slide:** *4b. Flaws of the baseline paper & related work*

However, our audit uncovered four clear flaws in Eigler et al. (2026):
1. **No label-quality check:** 17.8% to 59.7% of MOCHA references have identical text at two or more levels, including 27 cases where Level 0 equals Level 5.
2. **The noisiest generator wins:** Qwen3 zero-shot gets their best reported $\text{MC}$ (**0.872**), which collapses to **0.541** once cleaned.
3. **Statistical fragility:** they test 28 correlated setups that act like roughly 7 families, yet report zero confidence intervals.
4. **Narrow coverage:** English and Czech only — missing Vietnamese and LLM-judge self-bias.

Two related works — **DHP Benchmark** (Findings of NAACL 2025) and **Dual-Perspective** (ACL 2025) — are similar in that they **also degrade reference texts across levels** (using hierarchical perturbations and global/local controlled errors) to test evaluators. However, both are English-only, test only LLM judges, and assume their degraded labels are 100% accurate.

What our study does differently is: we audit the synthetic labels themselves (automatic duplicate checks plus a blind human audit), run 0–60% noise simulation with bootstrap confidence intervals, and test Vietnamese summarization with generator–judge circularity checks.

---

## Slide 9 — 5. Data (~40 sec)
> **Slide:** *5. Data: English benchmarks & Vietnamese transfer*

We use three datasets:
- **MOCHA** (*MOH-kuh*, Chen et al. 2020): an English reading-comprehension QA dataset with human ratings (1,436 validation references $\times$ 6 levels $\times$ 6 LLMs). Here we found **17.8% to 59.7%** of references have identical text at 2+ levels.
- **RoSE & CUS-QA**: English news summarization and Czech QA subsets from the baseline. RoSE has only 0–1% duplicates, giving us a short-text vs. long-text contrast.
- **SEAHORSE** (*SEE-horse*, Clark et al. 2023): Google's multilingual summarization dataset (2,497 Vietnamese XL-Sum articles with human scores averaging attribution and main-idea coverage).

---

## Slide 10 — 5b. Early Data Audit (~45 sec)
> **Slide:** *5b. Early data audit: "different" damage levels are identical*

Looking closely at MOCHA validation:
- **Qwen 3 30B** has duplicate texts across levels in nearly **60%** of references, including **27 cases** in zero-shot where Level 0 ("clean paraphrase") is byte-identical to Level 5 ("total hallucination").
- **Llama 4 Scout** has over **40%**, and even **Llama 3.3 70B** has **17.8% to 20.1%**.

In Example 1, *"Because the neighbor damaged their property"*, even Level 0 already flips *"property"* to *"car"*.

---

## Slide 11 — 5c. The Paradox (~35 sec)
> **Slide:** *5c. The paradox: the noisiest generator gets the best MC*

Here is the paradox:
On this scatter plot, **Qwen zero-shot** is in the top right — nearly **59%** of its items have duplicate levels, yet it gets the **highest** reported $\text{MC}$ (**0.872**).
Meanwhile, Llama 3.3 is the cleanest, and Llama 4 Scout gets the lowest $\text{MC}$.

So we asked: **Does this noise change MC, and would anyone notice?**

---

## Slide 12 — 6. Proposed Method & 5-Step Study (~50 sec)
> **Slide:** *6. Proposed method: audit pipeline & 5-step study*

Here is our audit pipeline on MOCHA:
We re-scored all 28 metric setups on the baseline's 6 synthetic sets, passed our exact-reproduction sanity gate ($|\Delta r_{\text{hum}}| \le 0.0002$, $|\Delta r_{\text{syn}}| \le 0.0005$), and compared $\text{MC}$ on all 1,436 references vs. after dropping references with duplicate levels.
Qwen zero-shot $\text{MC}$ drops from **0.872** to **0.541** ($\Delta\text{MC} = -0.331$), and the best generator flips to **Qwen few-shot (0.807)**.

Overall, our project has five plain-English steps:
(1) English data audit, (2) 0–60% noise simulation, (3) statistical checks, (4) Vietnamese transfer, and (5) blind human check.

---

## Slide 13 — 7. Preliminary Evidence (~40 sec)
> **Slide:** *7. Preliminary evidence: MC with vs. without noisy items*

Here is the full table across all six generators:
- Columns 2 and 3 confirm our exact reproduction of the paper's numbers.
- In Column 4, **Qwen zero-shot** drops sharply from **0.872** to **0.541**, while **Qwen few-shot** rises to **0.807**.
- Column 5 shows the 95% confidence intervals are **0.18 to 0.28** wide.

---

## Slide 14 — 7b. What This Audit Means (~40 sec)
> **Slide:** *7b. What this audit means for synthetic validation*

Three clear takeaways:
1. **The best reported result rests partly on noisy items:** Qwen zero-shot drops to **0.541** on clean references (and **0.632** if we drop only duplicate rows).
2. **Not a copy artefact:** dropping the 687 exact reference copies leaves $\text{MC}$ at **0.853** — the other duplicates drive the drop.
3. **MC is statistically fragile:** 28 configs act like $\sim$7 families, and the paper reports no confidence intervals.

**Takeaway:** A high $\text{MC}$ can come from label noise. $\text{MC}$ alone cannot certify a synthetic test set.

---

## Slide 15 — 8. Experimental & Evaluation Plan (~40 sec)
> **Slide:** *8. Experimental & evaluation plan: metrics, methods, and human check*

For our evaluation plan:
- **Methods & metrics:** We compare unfiltered vs. cleaned audits across 3 generators on MOCHA, RoSE, and CUS-QA, explore error-level and global/local evaluation beyond simple $\text{MC}$, and test all 7 metric families plus PhoBERT BERTScore and 2 LLM judges.
- **Blind human check:** Two raters will blindly label 50 English (MOCHA) and 50 Vietnamese (SEAHORSE) references across all 6 levels in random order, giving us a requested-vs.-perceived confusion matrix and Krippendorff's $\alpha$.

---

## Slide 16 — 8b. Vietnamese Low-Resource Test Case (~40 sec)
> **Slide:** *8b. Vietnamese low-resource test case*

On the Vietnamese side, we use SEAHORSE summaries and generate 18,000 synthetic texts across Qwen3-30B, a Vietnamese 7B model, and Gemini, testing generator–judge self-bias.
We also add Vietnamese-specific damage: tone-mark flips (*ma / má / mà / mả / mã / mạ*), pronoun/kinship swaps, and broken multi-syllable words — after fixing ROUGE's accent-stripping tokenizer.

---

## Slide 17 — 9. Result Analysis Plan (~40 sec)
> **Slide:** *9. Result analysis plan: quantitative & qualitative*

Our analysis combines:
- **Quantitative:** 0–60% noise simulation to see which noise moves $\text{MC}$; 1,000-bootstrap confidence intervals and family-level $\text{MC}$; cross-dataset checks on CUS-QA and RoSE; and a generator $\times$ judge circularity matrix.
- **Qualitative:** a collision taxonomy ($L0=\text{Ref}$, $L1=L2$, $L0=L5$), meaning-drift cases (*property* $\to$ *car*), human confusion matrices, and Vietnamese tone/kinship/tokenizer error analysis.

---

## Slide 18 — 10. Future Work & Project Plan (~35 sec)
> **Slide:** *10. Future work, project plan, and team roles*

Moving beyond this baseline, our future directions include designing noise-aware, per-error-type validation instead of relying on a single $\text{MC}$ number, building accent-aware Vietnamese metrics, and adding lightweight NLI or human filtering before trusting synthetic labels.
Our English audit is complete; next we run the 0–60% noise simulation and statistical CIs, followed by Vietnamese generation and the blind human check.

---

## Slides 19–20 — 11. References & Literature Context (~15 sec)
> **Slides:** *11. References: core papers & benchmarks used* & *11b. References: broader literature context (CORE A\*/A)*

*(Show the 5 core papers/benchmarks with CORE ranks — Meta-Judge [ACL 2026 SRW], DHP [Findings of NAACL 2025, CORE A], Dual-Perspective [ACL 2025, CORE A\*], MOCHA [EMNLP 2020, CORE A\*], SEAHORSE [EMNLP 2023, CORE A\*] — and the CORE A\*/A context from our 33-paper review.)*

Thank you — we welcome your questions.
