# Spacetime Daily: notes for AI agents

One question a day about dark matter, dark energy and the "crisis in cosmology", each answered with a two-page PDF.
A sister project of [Spacetime Visualizations](https://github.com/dansternofbeyer/spacetime-visualizations).
**Scheduled runs: start with [`BRIEF.md`](BRIEF.md).** It holds the goal, the rules and the tasks.

## Current state

Set up on 2026-12-25; the brief's seven tasks were finished on 2026-12-31. See [`JOURNAL.md`](JOURNAL.md) for what has been done since.

## Files that matter

| Path | Purpose |
|---|---|
| `BRIEF.md` | Goal, rules, tasks. Tick tasks off; don't change the rules |
| `JOURNAL.md` | The owner's notes, push count, open questions, finds, and every run |
| `LEDGER.md` | The running table of effects by size and sign (made by task 1) |
| `index.html` | Landing page. Add each new day at the marked spot, newest first |
| `days/<date>-<short-name>/` | One day's `report.html`, `report.pdf`, `calculate.py`, and sometimes an interactive `index.html` |
| `templates/report.html` | Copy this to start a report |
| `tools/make_pdf.py` | Report to PDF; fails unless it's exactly two pages; saves `preview-1.png` and `preview-2.png` to look at |
| `vendor/katex/` | KaTeX 0.16.11 (MIT), kept here so reports can be made offline |
| `physics/reference-values.*` | Astropy-computed reference values; generated, don't edit |
| `.claude/skills/` | Physics, Astropy, units and citation skills, copied from Spacetime Visualizations (origins in `VENDORED.md`) |
| `CREDITS.md` | Every paper, dataset and tool used. Update it when you add one |

## House rules

- Pages open by double-clicking: no build step, no server. Libraries for interactive pages come from a CDN at a pinned version
  (`three@0.160.0`). Pages must work on a phone (about 375 px wide).
- Interactive pages keep their physics between the `PHYSICS CORE START/END` markers, with self-tests. Check with
  `node .claude/skills/spacetime-physics/scripts/check_physics.mjs days/<folder>/index.html`.
- Code is for people: full names, small functions, a comment at the top of each file, comments that say *why*.
- Code is MIT, and every public page says so in its footer. Outside material keeps its own license.
- Commit messages end with the attribution line your own instructions give, if any.

## Viewing

https://dansternofbeyer.github.io/spacetime-daily/ (GitHub Pages from `main`). Every push to `main` updates it.
