# Agreement Is Not Validity: Label Collisions and Aggregation Mislead Synthetic Data Evaluation

Can a synthetic test rank metrics like a human benchmark while assigning different labels to identical answers? This repository contains the [ACL paper draft](paper/main.tex), the analyses behind it and separate course materials.

## Start here

- [Team checklist](TODO.md), [paper review](notes/Astra_review_v1_2026-12-16.md) and [numerical follow-up](notes/Astra_review_v2_2026-12-17.md)
- [Team plan and decisions](docs/plan.md), [study protocol](docs/protocol.md) and [research log](docs/RESEARCH-LOG.md)
- [C3 pipeline diagram and current pilot](docs/repair-pipeline.md), [proposed introduction](notes/motivation-draft.tex) and [earlier pilots](notes/repair-pilots.md)

The team is still considering repair for section 7. The [paid experiment](notes/expb_prereg_draft.md) is on hold.

## Analyses

| Question | Where to look |
|---|---|
| Can we reproduce the baseline on MOCHA? | [E1 instructions](results/e1/README.md), [results](results/e1/summary.md) and [Colab setup](notebooks/e1_colab.md) |
| How do repeated answers and aggregation affect rankings? | [Diagnostics](scripts/run_revision_diagnostics.py), [additional checks](scripts/run_revision_extra.py) and [revision tables](results/revision/) |
| How were the judges and calibration tested? | [Colab notebooks](notebooks/), [analysis scripts](scripts/) and [results by experiment](results/revised_x/HANDOFF_SUMMARY_X1_TO_X12.md) |
| Where are the reusable methods? | [Python package](src/mcaudit/) and [pinned environment](envs/eval-torch/) |

## Paper and course materials

Run `latexmk` inside [paper](paper/), [slides](slides/) or [report](report/) to build that document. Each folder has its own build settings. Install a TeX distribution with LuaLaTeX, latexmk and Perl.

The [Vietnamese guide](report/guide-beginner.md) and [presentation script](slides/script.md) cover the course project, including the Vietnamese case study. The ACL draft leaves that study out.

- [Project files](https://drive.google.com/drive/folders/1FZddIohJf_7Rpi1NxTMeIKSRpYa7rL-l) · [Literature spreadsheet](https://docs.google.com/spreadsheets/d/1C4XgxNEajkXkE-u4ZrFQCqycQp5S2q5tLhkkClm9N2Y/edit?usp=drivesdk) · [Course folder](https://drive.google.com/drive/project/1jY6r_O8v9lnLsjXDe9CMtFf3LwcXdjQ)
- [Reference papers](references/) · [Literature notes](notes/lit/) and [partial-order analysis](notes/partial-order-research.md) · [ACL formatting](notes/acl-formatting.md)

## Internal reviews

Use `Reviewer_review_vN_YYYY-MM-DD.md` for reviews and `authorYYYY-short-title.pdf` for reference papers.

| Review | Date |
|---|---|
| [Astra v2 · numerical follow-up](notes/Astra_review_v2_2026-12-17.md) | 2026-12-17 |
| [Astra v1](notes/Astra_review_v1_2026-12-16.md) | 2026-12-16 |
| [Opus v2](notes/Opus_review_v2_2026-12-14.md) | 2026-12-14 |
| [Opus v1](notes/Opus_review_v1_2026-12-13.md) | 2026-12-13 |
| [Fable v1](notes/Fable_review_v1_2026-12-13.md) | 2026-12-13 |

## Conventions

- Follow [`AGENTS.md`](AGENTS.md): log all substantive research/code/decision changes in `docs/RESEARCH-LOG.md`.
- Each paper section file names its owner on line 1. Edit only your own section, or coordinate first.
- Numbers in the paper and slides come strictly from scripts in `scripts/` or `src/`, never typed by hand from memory.
- Agents may assist with engineering, formatting, and prose polishing; human authors verify every claim and number, and AI use is disclosed.
- Commit messages carry **no** AI-tool attribution lines.
