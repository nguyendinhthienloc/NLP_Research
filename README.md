# Synthetic Metric Validation Audit

Paper and Dec 2 proposal talk for our NLP course project.
Team plan (decisions, timeline, roles, risks): https://claude.ai/artifact/QERUvtRNEBTsynQfnhQcsM

## Layout

| Path | What | Build |
|---|---|---|
| `slides/slides.tex` | Dec 2 proposal talk (Beamer, Metropolis, 16:9) | `cd slides; latexmk` → `slides/build/slides.pdf` |
| `paper/main.tex` | ACL long-paper draft; one file per section in `paper/sections/` | `cd paper; latexmk` → `paper/build/main.pdf` |
| `paper/custom.bib` | References (entries marked `VERIFY` need checking) | |
| `notes/` | ACL formatting guide and other notes | |
| `Paper-review-and-research-gaps-*.md` | Triet's original review of the baseline | |

Both builds use LuaLaTeX through each folder's `latexmkrc`, so Vietnamese text renders correctly.
Requirements: MiKTeX or TeX Live with `latexmk` and Perl. Clean with `latexmk -C`.

## Conventions

- Each section file names its owner on line 1. Edit only your own section, or coordinate first.
- `\todo{...}` (paper) and `\tbd{...}` (slides) mark missing content. Search for both before any deadline.
- Numbers in the paper come from scripts in the repo, never typed by hand from memory.
- Agents may polish language; the owner checks every claim and number. AI use is disclosed.
