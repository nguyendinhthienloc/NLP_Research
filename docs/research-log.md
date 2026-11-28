# Research & AI Usage Log

Append-only chronological log of research decisions, experiments, findings, pivots, and AI-assisted work. Maintained per [`AGENTS.md`](../AGENTS.md) to ensure reproducibility and transparent AI disclosure under ACL/ARR research conventions.

## Entry Template

```markdown
### YYYY-MM-DD — [Category]: Short title
- **What / Artifacts:** ...
- **Rationale / Alternatives:** ...
- **AI Usage:** None | [Role: coding / debugging / polishing / diagramming / lit-search] — details
- **Verification:** [Gate / build / script check]; [Human-verified by <name> | Pending human review]
```

---

## Log

### 2026-11-28 — Decision: Project scope, protocol, and roles established
- **What / Artifacts:** Initialized repo layout (`paper/`, `slides/`, `docs/plan.md`, `docs/protocol.md`, `notes/baseline-review.md`). Commits `d31e797`–`e1a221b`.
- **Rationale / Alternatives:** Positioned as an empirical meta-evaluation paper (EN/CS audit + VI summarization transfer) rather than a new method paper or full VI QA+MT sweep, to fit the 8-week course timeline and Jan 31 completion target.
- **AI Usage:** Assisted with repository scaffolding, LaTeX template setup, and structuring plan/protocol documents from team decisions.
- **Verification:** Team planning session (Nov 28); human-verified.

### 2026-11-28 — Audit: External review audit of plan and protocol
- **What / Artifacts:** Updated `docs/plan.md` and `docs/protocol.md` (commit `745729f`). Adjusted EN human audit split to 40 Qwen + 10 Llama (power simulation), defined 3-outcome H2 rule, pinned Qwen3-30B-A3B-Instruct-2507 and Gemini 3.5 Flash-Lite, and split conflicting Python dependencies into three locked environments.
- **Rationale / Alternatives:** Addressed statistical power, sparse-metric inflation in stratified `r_syn`, and Gemini 2.5 rerouting risk.
- **AI Usage:** Assisted with power simulations, technical verification of model/environment constraints, and protocol revisions.
- **Verification:** Each audit item independently checked before adoption; human-verified.

### 2026-11-28 — Experiment & Finding: E1 complete (all 28 configs) & headline pivot
- **What / Artifacts:** Recomputed all 28 metric configurations (7 families × 4) on MOCHA validation (`scripts/e1_*.py`, `src/mcaudit/`, `results/e1/summary.md`, `slides/generated/e1_numbers.tex`, `slides/generated/e1_table.tex`). Commit `a4292fd`.
- **Rationale / Alternatives:** Gate G1 passed (`r_hum` within 0.0002 of released values; unfiltered `r_syn` within 0.0005 of paper Table 6). Removing collided references drops Qwen 3 30B zero-shot MC from `0.872` to `0.541` (`ΔMC = -0.331`, 90% CI `[-0.398, -0.233]`), flipping the best generator to Qwen 3 few-shot (`0.807`). Pivoted headline from *"MC can't see label noise"* to *"Label noise can drive MC; MC alone cannot certify a synthetic test set."*
- **AI Usage:** Assisted with E1 scoring/analysis pipeline implementation and LaTeX table generation scripts.
- **Verification:** Gate G1 exact reproduction passed; row-drop (`0.632`) and no-copy (`0.853`) sensitivity checks run; human-verified.

### 2026-11-28 — AI-Assisted: Dec 2 slide updates (names, course, E1 pipeline diagram) and governance rule
- **What / Artifacts:** Updated `slides/slides.tex` with team names (`Loc`, `Triet`, `Khoa`, `Tuan`), course (`Natural Language Processing`), and a TikZ vector diagram of the E1 audit pipeline (`How we tested it: the E1 audit pipeline`) linked directly to `slides/generated/e1_numbers.tex`. Added `AGENTS.md` and initialized `docs/research-log.md`.
- **Rationale / Alternatives:** Used native TikZ + auto-generated LaTeX macros instead of a static raster image so all displayed numbers remain script-backed and match Metropolis typography. Placed governance rule in root `AGENTS.md` for automatic cross-agent discovery.
- **AI Usage:** AI agent edited `slides/slides.tex`, authored the TikZ pipeline figure, compiled the Beamer PDF, and drafted `AGENTS.md` and this log per user request.
- **Verification:** `latexmk` LuaLaTeX build check and visual slide inspection; Pending human review.

### 2026-11-28 — AI-Assisted: Presentation script drafted for Dec 2 talk
- **What / Artifacts:** Created `slides/script.md` — a ~10-minute spoken presentation script (B1-level plain English, exact numbers from `slides/generated/e1_numbers.tex` and `results/e1/`) plus a Q&A cheat sheet aligned with `slides/slides.tex`.
- **Rationale / Alternatives:** Kept wording conversational and accessible for oral delivery while preserving exact methodological precision (e.g., clarifying that E1 reused the baseline's released damaged texts and recomputed the 28-config scoring/MC pipeline).
- **AI Usage:** AI agent drafted `slides/script.md` from verified repo artifacts per user request.
- **Verification:** Cross-checked all numbers against `slides/generated/e1_numbers.tex`, `results/e1/mc.csv`, `results/e1/gate_rsyn.csv`, and `notes/papers/eigler2026-llm-as-a-meta-judge.pdf`; Pending human review.

### 2026-11-28 — AI-Assisted: Verbatim E1 label-noise examples dumped and added to slides
- **What / Artifacts:** Created `scripts/e1_dump_examples.py` to extract verbatim MOCHA validation examples and extreme failure counts (e.g., in Qwen 3 30B zero-shot: 140/1,436 refs with <=3 unique texts/6, 319 L0=Ref verbatim copies, 27 L0=L5 identical pairs) into `results/e1/examples.md`. Added Example 2 (`source_index=531`) to Slide 3 and a dedicated 4-example backup slide (`Backup: verbatim examples of synthetic label noise`) in `slides/slides.tex`; updated `slides/script.md` accordingly.
- **Rationale / Alternatives:** Script-extracted verbatim examples provide concrete, auditable qualitative evidence alongside E1's aggregate MC table without exceeding the 10-minute main slide budget.
- **AI Usage:** AI agent wrote `scripts/e1_dump_examples.py`, updated `slides/slides.tex` and `slides/script.md`, and compiled `slides/build/slides.pdf` per user request.
- **Verification:** Script ran cleanly on `data/interim/e1/synthetic.parquet`; `latexmk` LuaLaTeX build and visual PDF check; Pending human review.
