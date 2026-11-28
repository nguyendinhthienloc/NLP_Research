# E1 status and findings

Status on 2026-11-28: **CPU part done (16 of 28 configs), gate G1 passed.** The 12 neural configs (BERTScore, COMET, BLEURT)
run on Colab via [docs/e1_colab.md](../../docs/e1_colab.md); then rerun `scripts/e1_analyze.py` and `scripts/e1_slide_table.py`.

Files: `summary.md` (main table), `mc.csv` (all MC variants and CIs), `rsyn.csv` (per config and set), `rhum.csv`,
`gate_rsyn.csv`, `collision_rates.csv`, `collision_pairs.csv`, `collisions.csv`.

## Findings so far

- **F-E1-0 Reproduction.** Our r_hum equals the released `mocha_validation_hf_corrs.json` to 4 decimals for all 16 CPU
  configs; our unfiltered pooled r_syn matches the paper's Table 6 within 0.0005 (table rounding). Collision rates match
  the verified table exactly.
- **F-E1-1 BERTScore labels.** In the paper's Table 6, the BERTScore rows labelled "Limited (L5)" and "Not Limited" carry
  the r_hum values that the released file stores under the opposite `num_layers` setting. Either the table labels or the
  released keys are swapped. Recorded in `configs/table6_mocha_validation.csv`; check against our own BERTScore run.
- **F-E1-2 Level 0 copies the reference.** In Qwen 3 zero-shot (validation), 22.2% of "level 0 paraphrases" are the
  reference copied verbatim (Scout zero-shot 1.2%, others ≤ 2.8%).
- **F-E1-3 MC is fragile on surface metrics (preliminary).** With the 16 CPU configs, filtering colliding references
  moves individual r_syn by at most ~0.06, yet Qwen 3 zero-shot MC drops from 0.741 to −0.165 (ΔMC −0.906, 90% CI
  [−0.979, −0.703]); the row-drop variant gives 0.091. The 16 configs sit in a narrow r_syn band (≈0.33–0.44 apart from
  ROUGE-2/4), so small shifts reorder them. The paper's own Table 6 restricted to the same 16 configs gives MC between
  −0.19 and 0.74. **H2 is not decided until all 28 configs are in.**
- **F-E1-4 Constant scores.** ROUGE-4 gives the same score to all 6 levels for 70% of Qwen zero-shot references
  (ROUGE-2: 31%), confirming that dropping such references would bias stratified r_syn.
