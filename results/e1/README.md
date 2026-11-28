# E1 status and findings

Status on 2026-11-28: **complete. All 28 configs, bootstrap B = 1000, gate G1 passed.**
CPU metrics: `scripts/e1_score_cpu.py`. BERTScore and COMET: `scripts/e1_score_gpu.py` (local RTX 5060, CUDA 12.8 PyTorch).
BLEURT: `scripts/e1_score_bleurt_torch.py` (PyTorch port of Google's checkpoints). Analysis: `scripts/e1_analyze.py`;
slide numbers: `scripts/e1_slide_table.py` → `slides/generated/`.

Files: `summary.md` (main table), `mc.csv` (all MC variants and CIs), `rsyn.csv` (per config and set), `rhum.csv`,
`gate_rsyn.csv`, `collision_rates.csv`, `collision_pairs.csv`, `collisions.csv`.

## Findings

- **F-E1-0 Reproduction.** r_hum matches the released `mocha_validation_hf_corrs.json` within 0.0002 and unfiltered
  pooled r_syn matches the paper's Table 6 within 0.0005, for all 28 configs; our unfiltered MC equals the paper's.
  Collision rates match the verified table exactly. The BLEURT PyTorch port reproduces the baseline's TensorFlow BLEURT
  (r_hum within 0.0002).
- **F-E1-1 BERTScore labels in the paper.** Table 6's "Limited (L5)" / "Not Limited" BERTScore labels are swapped:
  our own runs give the released values under the released `num_layers` keys.
- **F-E1-2 Level 0 copies the reference.** 22.2% of Qwen 3 zero-shot "level 0 paraphrases" are the reference copied
  verbatim (687 texts across levels); other sets ≤ 2.8%.
- **F-E1-3 The best result rests partly on noisy items (H2 not supported).** Qwen 3 zero-shot MC 0.872 → 0.541
  [0.433, 0.634] when collided references are removed; ΔMC −0.331, 90% CI [−0.398, −0.233] → *different*.
  Row-drop (same references, duplicated texts removed): 0.632 [0.493, 0.765]. Other sets: Llama 3.3 equivalent (both),
  Scout and Qwen 3 few-shot inconclusive.
- **F-E1-4 Generator ranking flips.** After filtering, Qwen 3 few-shot (0.807) and Llama 3.3 few-shot (0.730) beat
  Qwen 3 zero-shot (0.541), the paper's best set.
- **F-E1-5 Not a copy artefact.** Dropping only verbatim reference copies leaves Qwen 3 zero-shot at 0.853; the drop
  comes from the other (adjacent-level) duplicates. E2 tests the mechanism.
- **F-E1-6 MC is imprecise.** 95% bootstrap CIs on MC are 0.18–0.28 wide across the six sets (none reported in the
  paper). With only the 16 surface-metric configs, MC was far less stable still (e.g. Qwen 3 zero-shot 0.741 → −0.165),
  because those configs sit in a narrow r_syn band.
- **F-E1-7 Constant scores.** ROUGE-4 gives all 6 levels the same score for 70% of Qwen 3 zero-shot references
  (ROUGE-2: 31%), confirming that dropping such references would bias stratified r_syn.
