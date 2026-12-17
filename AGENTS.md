# Research & AI Usage Rules (`AGENTS.md`)

This repository holds an empirical NLP meta-evaluation study targeting ACL Rolling Review (ARR). All AI agents and contributors operating in this workspace must follow these rules to maintain scientific rigor, reproducibility, and compliance with ACL/ARR policies on AI assistance in research.

## ACL review skills

The [project skills](.agents/skills/) are reusable review checklists. For paper reviews, read the relevant `SKILL.md` files and apply their checks to the current manuscript, evidence and code. Start with experiments and reproducibility for numerical claims. Cite the actual files behind each finding and separate confirmed errors, differences in definitions and unresolved questions. Verify time-sensitive requirements with the current venue before relying on them.

| Task | Skills |
| --- | --- |
| Choose a contribution and plan the work | [Topic selection](.agents/skills/acl-topic-selection/SKILL.md), [Workflow](.agents/skills/acl-workflow/SKILL.md) |
| Check claims and evidence | [Experiments](.agents/skills/acl-experiments/SKILL.md), [Reproducibility](.agents/skills/acl-reproducibility/SKILL.md) |
| Review citations and prose | [Related work](.agents/skills/acl-related-work/SKILL.md), [Writing style](.agents/skills/acl-writing-style/SKILL.md) |
| Package code and supporting material | [Artifact evaluation](.agents/skills/acl-artifact-evaluation/SKILL.md), [Supplementary material](.agents/skills/acl-supplementary/SKILL.md) |
| Prepare for submission and review | [Submission](.agents/skills/acl-submission/SKILL.md), [Review process](.agents/skills/acl-review-process/SKILL.md) |
| Respond and revise | [Author response](.agents/skills/acl-author-response/SKILL.md), [Camera-ready](.agents/skills/acl-camera-ready/SKILL.md) |

## 1. Mandatory Research & Decision Logging

Every substantive research movement must be logged in [`docs/research-log.md`](docs/research-log.md).

- **Append-only:** Never silently delete or rewrite prior entries. If a decision, hypothesis, or claim changes, append a new entry explaining what changed and why.
- **When to log:** Append an entry whenever you:
  1. Make or revise a methodological, scope, data, or framing decision (`Decision`, `Pivot`).
  2. Run an experiment, recompute metrics, or check a sanity gate (`Experiment`, `Audit`).
  3. Discover an empirical finding, data artefact, or bug (`Finding`).
  4. Use an AI agent for substantive coding, analysis, literature lookup, figure/diagram creation, or prose polishing (`AI-Assisted`).
- **Required fields per entry:**
  - **Date** (`YYYY-MM-DD`) and **Category** (`Decision` | `Experiment` | `Finding` | `Pivot` | `Audit` | `AI-Assisted`)
  - **What happened / Artifacts:** Concrete changes, scripts run, data splits, or files modified (include commit hash when relevant).
  - **Rationale & Alternatives:** Why this choice was made and what was rejected (for decisions/pivots).
  - **AI Usage Disclosure:** Whether AI assisted, what role it played (e.g., *code generation*, *debugging*, *diagram creation*, *language polishing*, *literature search*), and what was human-directed.
  - **Verification:** How the output was verified (e.g., Gate G1 pass, build check, script output) and whether human review is complete or `Pending human review`.
- **Sync major decisions:** Any major scope, experimental, or protocol decision must also be recorded in the Decision Log table in [`docs/plan.md`](docs/plan.md).

## 2. ACL / ARR Responsible AI Usage Conventions

- **Human authorship & accountability:** Each paper section (`paper/sections/*.tex`) has one human owner named on line 1. Edit only your assigned section or coordinate first. AI agents may assist with code, refactoring, diagramming, and language polishing, but **human authors remain solely responsible for all scientific claims, interpretations, and final text**.
- **No fabrication:** Never invent numbers, statistics, experiment outputs, quotes, or citations. If a fact or citation is not verified against primary sources or repo outputs, mark it `\todo{...}` / `\tbd{...}` or `VERIFY` in `paper/custom.bib`.
- **Disclosure readiness:** Keep `docs/research-log.md` current so the team has an auditable record for the ACL/ARR Responsible NLP Checklist and AI assistance disclosure statement.
- **Git commit convention:** Commit messages carry **no** AI-tool attribution lines (per `README.md`).

## 3. Reproducibility & Scientific Integrity

- **No hand-typed numbers:** Numbers in `paper/` and `slides/` must come from scripts in `scripts/` or `src/` (e.g., `slides/generated/e1_numbers.tex`), never typed by hand from memory.
- **Pre-registration integrity:** [`docs/protocol.md`](docs/protocol.md) becomes the pre-registration at the Dec 16 freeze. Never silently alter hypotheses, equivalence margins, or filtering rules after freeze; log any post-freeze change as an explicit **Protocol Deviation** in `docs/research-log.md`.
- **Pin and verify:** Record seeds, data splits, model IDs/revisions, and sanity-gate outcomes (e.g., Gate G1) for every experiment run. Do not report claims from runs that fail sanity gates.
- **No silent cherry-picking:** Report all generators, conditions, and inconclusive outcomes as pre-specified in `docs/protocol.md`, not only striking subsets.
