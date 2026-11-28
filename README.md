# Synthetic Metric Validation Audit

Paper and Dec 2 proposal talk for our NLP course project: an empirical meta-evaluation study
of synthetic metric validation, with Vietnamese as a low-resource test case.

- [docs/plan.md](docs/plan.md): decisions, timeline, roles, risks.
- [docs/protocol.md](docs/protocol.md): definitions, hypotheses, procedures, statistics (becomes the pre-registration on Dec 16).

## Layout

| Path | What | Build |
|---|---|---|
| `slides/slides.tex` | Dec 2 proposal talk (Beamer, Metropolis, 16:9) | `cd slides; latexmk` → `slides/build/slides.pdf` |
| `paper/main.tex` | ACL long-paper draft; one file per section in `paper/sections/` | `cd paper; latexmk` → `paper/build/main.pdf` |
| `paper/custom.bib` | References (entries marked `VERIFY` need checking) | |
| `docs/` | Plan, protocol, research log, and guides (Markdown) | |
| `notes/` | ACL formatting guide, Triet's baseline review (`baseline-review.md`), reference papers (`notes/papers/`) | |

Both builds use LuaLaTeX through each folder's `latexmkrc`, so Vietnamese text renders correctly.
Requirements: MiKTeX or TeX Live with `latexmk` and Perl. Clean with `latexmk -C`.

## Conventions

- Each section file names its owner on line 1. Edit only your own section, or coordinate first.
- `\todo{...}` (paper) and `\tbd{...}` (slides) mark missing content. Search for both before any deadline.
- Numbers in the paper come from scripts in the repo, never typed by hand from memory.
- Agents may polish language; the owner checks every claim and number. AI use is disclosed.
- Documents are Markdown in `docs/`; paper content is LaTeX in `paper/`, built locally with `latexmk`.
- Commit messages carry no AI-tool attribution lines.
