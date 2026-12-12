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
  - **RW-MC / Family-MC:** *R-W-M-C* (*reliability-weighted M-C*) · *family M-C*
  - **PPI:** *P-P-I* (*Prediction-Powered Inference*)
  - **$\rho$:** *roh* (Spearman's rho) · **$\ell$:** *level L* · **$w_i$:** *weight W-I*
- **Vietnamese Tone Example (Slide 15):**
  - *ma / má / mà / mả / mã / mạ*: level (*ma*), rising (*máh*), falling (*màh*), dipping (*mảh*), creaky rising (*mãh*), heavy/glottalized (*mạ*)

---

## Slide 1 — Title (~15 sec)
> **Slide:** *Noise-Aware & Debiased Meta-Evaluation for Synthetic Metric Validation*

Hello everyone. We are Loc, Triet, Khoa, and Tuan.
Today we present our method paper: **Noise-Aware and Debiased Meta-Evaluation for Synthetic Metric Validation** — auditing label collisions, reliability weighting, and few-shot debiasing across English and Vietnamese.

---

## Slide 2 — 1. Introduction & Motivation (~40 sec)
> **Slide:** *1. Introduction & motivation: why metric validation matters*

In NLP, we trust automatic metrics only because their scores agree with human judgments on a benchmark.
The bottleneck is that human ratings are slow, costly, and mostly in English — for example, WMT25 has no English–Vietnamese pair.
When metrics are faulty, they pick the wrong models and fail silently in low-resource languages like Vietnamese.

So our core question is:
**Can LLM-generated synthetic mistakes reliably validate NLG metrics — and how can we debias them when label noise strikes?**

---

## Slide 3 — 2. Problem Description (~50 sec)
> **Slide:** *2. Problem description: scope, inputs, outputs, and example*

Here is the problem in plain terms:
- **Goal:** Check whether synthetic damage levels $\ell \in \{0 \ldots 5\}$ rank metrics the same way human scores $h(x)$ do.
- **Scope:** We audit and debias synthetic metric validation across English and Vietnamese for both automatic metrics and LLM judges. We do not train new NLG metrics or build a leaderboard.
- **Inputs & Outputs:** We take a reference $r$, LLM-damaged texts $x_\ell$, 28 metric setups, and human scores $h(x)$, and output continuous reliability weights $w_i$, noise-aware $\text{RW-MC}$ and $\text{Family-MC}$ with 95% confidence intervals, and few-shot debiased rankings via $\text{PPI}$.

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
> **Slide:** *3c. Background: math metrics ($r_{\text{syn}}$, $r_{\text{hum}}$, MC, and PPI)*

Here are the math metrics we use:
- **Spearman $\rho$** (*roh*) measures whether two rankings go in the same order, from $-1$ to $+1$.
- **$r_{\text{syn}}^{(k)}$** (*R-sin*) checks if metric $k$ gives lower scores to higher damage levels.
- **$r_{\text{hum}}^{(k)}$** (*R-hum*) checks if metric $k$ agrees with real human scores.
- **MC** (*meta-correlation*) is the correlation between $r_{\text{syn}}$ and $r_{\text{hum}}$ across all 28 setups — telling us if synthetic labels rank metrics in the same order as humans.
- **$\Delta\text{MC}$** (*delta M-C*) measures how much $\text{MC}$ shifts after accounting for noisy items, with 1,000-resample 95% confidence intervals.
- **PPI Estimator** ($\hat{\theta}_{\text{PPI}} = \hat{\theta}_{\text{proxy}} + \hat{\Delta}_{\text{hum}}(n)$) uses a small human budget of $n$ labeled items to debias proxy scores while keeping statistically valid 95% confidence intervals. *(Important note when speaking: emphasize that $\hat{\Delta}_{\text{hum}}(n)$ is the bias correction computed on the **exact same $n$ system outputs** that carry both proxy scores $f(x)$ and gold human labels $h(x)$ — avoiding any distribution mismatch.)*

---

## Slide 7 — 4a. Baseline Framework: Eigler et al. (ACL 2026 SRW) (~50 sec)
> **Slide:** *4a. Baseline framework: Eigler et al. (ACL 2026 SRW)*

Let's walk through the framework used in the reference paper, *LLM as a Meta-Judge* by Eigler (*EYE-gler*), Libovický (*LEE-bo-vits-kee*), and Hurych (*HOO-rikh*).
First, they take a reference and ask an LLM to damage it at six levels from 0 to 5:
- Level 0 is a clean paraphrase, Level 1 is surface noise, Level 2 is omission, Level 3 is a minor entity error, Level 4 is a major swap or negation, and Level 5 is fluent but wrong.
That damage level $\ell$ is used as the pseudo-label.
Then, across 28 metric setups, they score both synthetic and human-rated outputs, apply the $r_{\text{syn}}$, $r_{\text{hum}}$, and $\text{MC}$ definitions from the previous slide, and treat high $\text{MC}$ as proof that synthetic data ranks metrics like humans do.
They report high $\text{MC}$ on question answering — up to **0.956** on Czech CUS-QA and **0.872** on English MOCHA — while summarization and translation are much less stable.

---

## Slide 8 — 4b. Shared Methodological Gaps Across Baseline & Related Work (~50 sec)
> **Slide:** *4b. Shared methodological gaps across baseline & related work*

Across Eigler et al. (2026) and two closely related perturbation benchmarks — **DHP Benchmark** (Findings of NAACL 2025) and **Dual-Perspective** (ACL 2025) — we identified four shared methodological gaps:
1. **Unverified perturbation noise:** LLM-prompted short-text QA has 17.8% to 76.1% colliding references across MOCHA and CUS-QA (including 27 cases where Level 0 equals Level 5), while rule-based and long-text benchmarks still lack systematic label-fidelity checks.
2. **Pooling confound & selection bias:** pooled $r_{\text{syn}}$ mixes reference difficulty with damage sensitivity; 28 correlated setups act like roughly 7 families with zero confidence intervals; and naive hard filtering drops up to 60% of items unevenly across generators.
3. **Anchor dependence & circularity:** prior work relies on synthetic perturbations without checking generator–judge self-bias or debiasing against real system outputs.
4. **English-only assumptions:** breaks on low-resource Vietnamese due to tone/diacritic flips, kinship swaps, and ROUGE's `[a-z0-9]` accent-stripping tokenizer.

We will show how severe this noise problem is on the baseline data before presenting our noise-aware and debiased method.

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

## Slide 12 — 6. Proposed Method (~55 sec)
> **Slide:** *6. Proposed method: noise-aware & debiased meta-evaluation*

To fix all four gaps, we propose a 3-component **Noise-Aware and Debiased Meta-Evaluation** framework:
- **Inputs:** synthetic perturbations $\{x_\ell\}$ across MOCHA, RoSE, CUS-QA, DHP, and SEAHORSE VI, alongside real system outputs with gold human scores $h(x)$ and proxy scores $f(x)$.
- **Component A (Diagnostics & VI Patch):** our Collision & Drift Detector assigns exponential reliability weights $w_i = e^{-\alpha n_{\text{dup}}}$ instead of dropping items harshly, while our Accent-Aware VI Patch fixes ROUGE's `[a-z0-9]` tokenizer and pairs it with PhoBERT.
- **Component B (Tier 1 — Zero Extra Human Labels):** computes **Stratified RW-MC** (eliminating both label collisions and cross-reference pooling confounds) and 7-family $\text{Family-MC}$ with 1,000-bootstrap confidence intervals, alongside DHP Discernment and Dual-Perspective Local Accuracy.
- **Component C (Tier 2 — Few-Shot Debiasing):** applies a Prediction-Powered Inference ($\text{PPI++}$) control-variate estimator on real system outputs using proxy scores $f(x)$ plus a small human budget ($n = 20$ to $200$) to produce debiased metric rankings with valid 95% confidence intervals.
- **Output:** we compare $\text{MC}_{\text{all}}$, $\text{MC}_{\text{filt}}$, and $\text{RW-MC}$, compute $\Delta\text{MC}$ with 95% CIs, and check rank flips and PPI gains. Next, let's see our preliminary audit evidence proving why open-loop $\text{MC}$ fails.

---

## Slide 13 — 7. Preliminary Evidence (~40 sec)
> **Slide:** *7. Preliminary evidence: MC with vs. without noisy items*

Here is our **preliminary audit table** across all six generators *(emphasize that this is our initial hard-filtering audit motivating the method — while our `RW-MC` and `PPI` numbers belong to the next evaluation stage)*:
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

**Takeaway:** A high $\text{MC}$ can come from label noise — proving why open-loop synthetic validation fails and motivating our noise-aware (`RW-MC`) and few-shot debiased (`PPI`) method.

---

## Slide 15 — 8. Experimental & Evaluation Plan (~45 sec)
> **Slide:** *8. Experimental & evaluation plan: baselines, ablations & PPI*

Here is our experimental plan, designed to avoid selection bias and author-rating bias:
- **Baselines & ablations:** We evaluate all 6 generators on their **Common Clean Intersection** and run **0–60% Controlled Noise Injection** to prove causality without selection bias. We compare Tier 1 `RW-MC` and `Family-MC` ($N=7$) against naive hard filtering, and benchmark against DHP Discernment and Dual-Perspective Local Accuracy — plus a public audit of a Rank A/A* perturbation benchmark.
- **Human validation without author bias:** Instead of author-run blind rating, we run **Tier 2 PPI few-shot budget curves** ($n \in \{20, 50, 100, 200\}$) directly on gold human benchmarks (MOCHA, RoSE, SEAHORSE) with zero distribution mismatch, test generator $\times$ judge circularity, and publish a transparent verbatim qualitative error log.

---

## Slide 16 — 8b. Vietnamese Low-Resource Test Case (~45 sec)
> **Slide:** *8b. Vietnamese low-resource test case & unified error taxonomy*

Our analysis reveals a **unified length- and language-aware error taxonomy**: short-text QA (MOCHA) fails via exact label collisions, whereas long-text summarization (RoSE and SEAHORSE VI) has almost no exact duplicates, but fails via semantic drift, tone-mark flips (*ma / má / mà / mả / mã / mạ*), kinship swaps, broken compounds, and ROUGE's `[a-z0-9]` accent-stripping bug.

On SEAHORSE VI ($\sim$2,000 multi-system articles), we apply two constructive fixes: our **Accent-Aware VI ROUGE Patch** plus PhoBERT, and **Tier 2 PPI Few-Shot Debiasing**, stress-tested across 18,000 synthetic summaries from Qwen3-30B, a Vietnamese 7B model, and Gemini.

---

## Slide 17 — 9. Result Analysis Plan (~40 sec)
> **Slide:** *9. Result analysis plan: quantitative & qualitative*

Our analysis plan has two parts:
- **Quantitative:** Common Intersection and 0–60% noise curves to isolate causal noise impact; `RW-MC` and `Family-MC` vs. hard-filtered $\text{MC}$, DHP Discernment, and Dual-Perspective Local Accuracy; **PPI budget curves** comparing RMSE and 95% CI coverage against a small-human-only baseline; and a generator $\times$ judge circularity matrix.
- **Qualitative:** our length- and language-aware error taxonomy (collisions vs. semantic drift), Vietnamese tone/kinship/tokenizer error analysis before and after our patch, and a transparent verbatim audit log of raw failure cases.

---

## Slide 18 — 10. Future Work & Project Plan (~35 sec)
> **Slide:** *10. Future work, project plan, and team roles*

Because noise-aware weighting, PPI debiasing, and the Vietnamese ROUGE patch are now core parts of our proposed method, our future work looks further ahead:
- **Adaptive active sampling for PPI** to focus the $n$-item human budget on high-uncertainty items.
- **Beyond text NLG**, extending `RW-MC` and `PPI` to multimodal VLM and code-generation metrics.
- **A standardized multilingual meta-evaluation suite** across more low-resource languages.

Our English audit is complete; next we implement the Tier 1/2 estimators and noise baselines, followed by the Vietnamese patch and PPI curves, and finally the public Rank-A audit and verbatim error analysis.

---

## Slides 19–20 — 11. References & Literature Context (~15 sec)
> **Slides:** *11. References: core papers & benchmarks used* & *11b. References: broader literature context (CORE A\*/A)*

*(Show the 5 core papers/benchmarks with CORE ranks — Meta-Judge [ACL 2026 SRW], DHP [Findings of NAACL 2025, CORE A], Dual-Perspective [ACL 2025, CORE A\*], MOCHA [EMNLP 2020, CORE A\*], SEAHORSE [EMNLP 2023, CORE A\*] — and the CORE A\*/A context from our 33-paper review.)*

Thank you — we welcome your questions.
