# Presentation Script — Dec 2 Proposal Talk (10 min + Q&A)

- **Deck:** [`slides/slides.tex`](slides.tex) (`build/slides.pdf`)
- **Target time:** ~10 minutes (~125–135 words/min, calm speaking pace)
- **Style:** Plain, spoken English (B1 level), short sentences, exact numbers from `slides/generated/e1_numbers.tex`.

---

## Title Slide (~20 sec)
> **Slide:** *How Much Can We Trust Synthetic Metric Validation?*

Hello everyone. We are Loc, Triet, Khoa, and Tuan, and this is our proposal for Natural Language Processing.

Our topic is: **How much can we trust synthetic metric validation?**
We audit a recent method that uses LLMs to test evaluation metrics, and we also test how well it works for Vietnamese.

---

## Slide 1 — The Problem (~50 sec)
> **Slide:** *Validating a metric needs human judgments, and they are scarce*

In NLP, we use automatic metrics like BLEU, chrF, COMET, and BERTScore every day.
But why do we trust them? Only because someone checked that their scores agree with human scores on a benchmark.

The problem is that human scores are slow and expensive to collect.
And most of them are in English.
For Vietnamese, for example, there is no large public English–Vietnamese translation dataset with human ratings. Even WMT25 has no Vietnamese pair.

So this brings us to the main question:
**Can we use LLM-generated synthetic data instead of human judgments to check if a metric is trustworthy?**

---

## Slide 2 — The Baseline (~65 sec)
> **Slide:** *The baseline: damage texts on purpose, then compare rankings*

A recent ACL 2026 workshop paper called *LLM as a Meta-Judge* says yes. Here is how their method works.

First, you take a good reference answer and ask an LLM to damage it at six levels, from 0 to 5:
- Level 0 is a clean paraphrase.
- Level 1 is small surface noise.
- Level 2 drops a detail.
- Level 3 changes a small entity.
- Level 4 swaps or negates the main meaning.
- Level 5 is fluent, but completely wrong.

That damage level becomes the fake quality label — the pseudo-label.

Next, they test 28 metric setups. For each metric:
- $r_{\text{syn}}$ checks if the metric agrees with the synthetic damage levels.
- $r_{\text{hum}}$ checks if the metric agrees with real human scores.
- Finally, **meta-correlation**, or **MC**, checks if the synthetic data ranks the 28 metrics in the same order as humans do.

If MC is high, the synthetic data looks like a good replacement for humans.
The paper reports very high MC on question answering — up to **0.956** on Czech QA, and **0.872** on English MOCHA — while summarization and translation are much less stable.

---

## Slide 3 — The Crack (~60 sec)
> **Slide:** *The crack: many "different" damage levels are the same text*

When we looked closely at the authors' released data for MOCHA, we found a big crack.

Many items have the **exact same text** at two or more different damage levels.
Look at the table on the left:
- For **Qwen 3 30B**, almost **60%** of references have duplicate texts across levels.
- For **Llama 4 Scout**, it is over **40%**.
- Even the cleanest model, **Llama 3.3 70B**, still has about **18% to 20%**.

Look at two real examples on the right from Qwen zero-shot.
In Example 1, the reference says: *"Because the neighbor damaged their property."*
The LLM writes *"caused damage to their car"* for both Level 0 and Level 1, and *"damaged their car"* for both Level 2 and Level 3.
In Example 2, the reference says: *"They left with prescriptions."*
Levels 0, 1, and 2 are all the exact same sentence — *"They left with medicine."* — and Levels 3 and 4 are both *"They left with a diagnosis."*

Notice two things here:
1. Different levels have the exact same sentence. That is **100% certain label noise**.
2. In Example 1, even Level 0 — which should be a clean paraphrase — already changed *"property"* into *"car"*. So these duplicate rates are only a **lower bound** on the real noise. (We also have more verbatim examples in our backup slides, including cases where Level 0 and Level 5 are identical.)

---

## Slide 4 — The Paradox (~50 sec)
> **Slide:** *The paradox: the noisiest generator gets the best MC*

Now, here is the strange part.

On this chart, the x-axis is how noisy each generator is, and the y-axis is the MC score reported in the paper.
`[Point to the top-right dot]`
Look at **Qwen zero-shot** in the top right. It is one of the **noisiest** generators — nearly **59%** of its items have duplicate levels — yet it gets the **highest** MC in the paper: **0.872**.

Meanwhile, Llama 3.3 is the cleanest, and Llama 4 Scout sits in the middle for noise but gets the lowest MC.

So we asked a very direct question:
**Does this label noise actually change MC — and would anyone notice?**

---

## Slide 5 — How We Tested It: E1 Pipeline (~60 sec)
> **Slide:** *How we tested it: the E1 audit pipeline*

To test this before today's talk, we ran our first experiment, **E1**.

Here is the pipeline from left to right:
1. **Data:** We took the MOCHA validation set — 1,436 references with human scores — and the authors' 6 released synthetic sets.
2. **Reproduce:** Because the authors did not release per-item metric scores, we re-scored every item across all **28 metric setups** — both surface and neural metrics. Then we ran **Sanity Gate G1**: our human correlations match theirs within **0.0002**, and our unfiltered synthetic correlations match their Table 6 within **0.0005**. So our scoring matches theirs exactly.
3. **Audit split:** On the exact same scores, we computed MC two ways — first on all 1,436 references, and second after dropping every reference that has a duplicate level — with 1,000-bootstrap confidence intervals.
4. **Result:** Qwen zero-shot MC drops from **0.872** down to **0.541**, and it is no longer the best generator.

We also ran two extra checks on the same scores: keeping all references and dropping only the duplicate rows (**0.632**), and dropping only exact copies of the reference (**0.853**).

---

## Slide 6 — The Evidence (~65 sec)
> **Slide:** *Evidence: MC with vs. without the noisy items*

Here is the full table for all six generators.

First, compare columns 2 and 3 — *MC paper* and *MC ours, all*.
They match across the board: **0.872** vs **0.872**, **0.678** vs **0.678**, **0.486** vs **0.486**, **0.302** vs **0.302**, **0.211** vs **0.211**, and **0.726** vs **0.731**.

Now look at column 4 — *MC filtered*, where we remove references with duplicate levels.
- **Qwen 3 zero-shot** drops sharply from **0.872** to **0.541** — a drop of **0.331**.
- **Qwen 3 few-shot** goes up slightly from **0.731** to **0.807**.
- **Llama 3.3** stays almost unchanged.
- And look at the 95% confidence intervals in column 5: they are very wide — **0.18 to 0.28** wide.

---

## Slide 7 — What This Means (~65 sec)
> **Slide:** *What this means for synthetic validation*

We take three clear lessons from E1:

1. **The paper's best MOCHA result rests partly on noisy items.**
   Qwen zero-shot falls from **0.872** to **0.541** on clean references, and to **0.632** if we only drop the duplicate rows. After cleaning, the best generator is **Qwen few-shot (0.807)**, not Qwen zero-shot.
2. **This is not just a copy bug.**
   Qwen zero-shot copies the reference word-for-word 687 times. If we drop only those copies, MC stays at **0.853**. So the big drop comes from the other duplicate levels.
3. **MC is statistically fragile.**
   Those 28 setups are really just **7 metric families** with 4 variations each. With 7 points, you need a very high correlation just to be significant. Our 95% confidence intervals are **0.18 to 0.28** wide, and the paper reports none.

**Bottom line:** A high MC can come from label noise. MC alone cannot prove a synthetic test set is trustworthy.

---

## Slide 8 — Four Gaps, Four Contributions (~55 sec)
> **Slide:** *Four gaps, four contributions*

This gives us four clear gaps and four matching experiments:

1. **Label noise is invisible** → We run a **fidelity audit**: automatic duplicate checks plus a blind human audit on 100 references with 2 raters (**E1, E5**).
2. **We do not know why noise moves MC** → We run a **controlled noise-injection experiment** from 0% to 60% noise to see which noise moves MC and by how much (**E2**).
3. **The statistics are weak** → We add bootstrap confidence intervals, family-level MC, and stratified $r_{\text{syn}}$ (**E3**).
4. **The method was only tested on English and Czech** → We test transfer to **Vietnamese summarization** (**E4**).

To be clear about positioning: this is an **empirical meta-evaluation paper**. We are not training a new model or chasing a leaderboard. We are testing whether synthetic metric validation actually works.

---

## Slide 9 — Vietnamese Test Case (~60 sec)
> **Slide:** *Vietnamese as the low-resource test case*

Why Vietnamese summarization?
On the human side, we have **SEAHORSE** — a public dataset with **2,497 Vietnamese XL-Sum articles** and real human ratings for attribution and main ideas.

On the synthetic side, we will generate **18,000 damaged summaries**: 500 references × 6 levels × 3 generators (Qwen3-30B, a Vietnamese 7B model, and Gemini) × zero-shot and few-shot.
We will test the baseline's 7 metric families, plus **PhoBERT BERTScore** and **2 LLM judges**, crossed with the generators to check for self-bias.

We also add **Vietnamese-specific damage types**:
- Changing a single tone mark that flips the meaning — like *ma, má, mà, mả, mã, mạ*.
- Swapping Vietnamese pronouns or kinship terms.
- Breaking a multi-syllable word.

One pitfall we already caught: the standard ROUGE tokenizer keeps only ASCII `[a-z0-9]`, so it **deletes Vietnamese diacritics**. We will fix tokenization before running Vietnamese ROUGE.

---

## Slide 10 — Plan, Team, and Question (~50 sec)
> **Slide:** *Plan, team, and our question for you*

Here is our 8-week schedule:
- **Done today:** E1 recompute on all 28 metric setups.
- **Dec 3–16:** E2 noise curve, E3 English statistics, Vietnamese pilot, and we freeze our pre-registration protocol on Dec 16.
- **Dec 17–Jan 6:** Vietnamese generation, metric scoring, and human audits.
- **Jan 7–31:** Analysis and writing, so the **full 8-page paper is finished by Jan 31**, targeting the next ACL Rolling Review cycle.

Our team splits the work into four tracks: Loc leads pipeline and compute, Triet leads English statistics, and Khoa and Tuan lead the Vietnamese pipeline, human annotation, and writing.

Before we finish, we would love your feedback on two questions:
1. **Does ACL Findings count as a ranked venue for our program?**
2. **Does this scope feel right for 8 weeks?**

Thank you — we are happy to take your questions.

---

## Q&A Cheat Sheet (Simple, Precise Answers)

- **"Did you really reproduce the baseline paper?"**
  > Yes, for the MOCHA scoring and MC pipeline. We used the authors' released damaged texts — we did not regenerate them — and we re-scored all 28 metric setups from scratch. Our `r_hum` matches their released file within `0.0002`, all 168 `r_syn` cells in Table 6 match within `0.0005`, and 5 of 6 MOCHA MCs match to all 3 decimal places (the 6th, Qwen few-shot, is `0.731` vs `0.726` due to a single rank swap between near-tied metrics).

- **"Why not just deduplicate the data and move on?"**
  > Deduplication only catches identical strings. In our example, Level 0 was supposed to be a clean paraphrase of *"property"*, but the LLM wrote *"car"*. That is not a duplicate — it is a silent meaning error. That is why we are running the blind human audit (E5).

- **"Isn't the baseline just a Student Research Workshop paper?"**
  > Our claim is not just about one workshop paper — it is about degradation-based synthetic validation in general. If time allows, we will also audit one more perturbation dataset (such as BabelJudge or DHP) to show the issue is broader.

- **"Why did MC drop when you removed noisy items? Doesn't filtering change which references are in the set?"**
  > Good catch — dropping 59% of references could cause a population shift. That is why we also ran the **row-drop** check (keeping all 1,436 references and dropping only the duplicated texts), and Qwen zero-shot still dropped from `0.872` to `0.632`. Experiment **E2** will test this cleanly by injecting controlled noise into a fixed set of clean references.

- **"Why didn't the other generators drop like Qwen zero-shot?"**
  > That is exactly what **E2** will explain. Different noise types shift surface metrics and neural metrics unevenly, and when metric scores sit close together, small uneven shifts can reorder them a lot — or barely at all. We report all six generators honestly, including the equivalent and inconclusive ones.
