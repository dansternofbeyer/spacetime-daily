# Journal

What each run asked, tried and learned. Newest run first. How it works: [`BRIEF.md`](BRIEF.md).

## Notes from the owner

These outrank everything except the brief's rules. Mark each one done, with the run's number.

*(none yet: edit this file on GitHub to add one, starting with the date)*

## Pushes

At most 2 a day. Add a line **before** each push, so it's counted in it. The setup pushes of 2026-12-25 don't count.

| Date | Run | Push of the day | What it holds |
|---|---|---|---|
| 2026-12-25 | 1 | 1 | Everything from run 1: report, script, ledger, landing page, journal. Refused on `main`; tried on `claude/run-1-size-ledger` |

## For the owner

Decisions, and things worth your eye.

- **Run 1: the push to `main` was refused** (GitHub 403: Claude has no write access to this repository). The run tried the branch `claude/run-1-size-ledger` instead.
  To publish it, give the Claude GitHub App access to the repository, then merge that branch into `main`.
- **Run 1: the cloud computer can't open arXiv, Crossref or OpenAlex.** Only web search works, so no paper has been read, only search summaries, and the
  `citation-verification` tool can't run. To fix it, edit the cloud environment's network access and allow `arxiv.org`, `export.arxiv.org`, `api.crossref.org` and `api.openalex.org`.

## Open questions

Best first. A run with no task left takes the top one.

1. *(from run 1)* Do today's Hubble constant values already include the Cepheid time-dilation and color corrections? If not, what else grows with redshift and was left out?
2. *(from run 1)* What exactly makes the effect of lumps jump from about 0.0001 to 10% when time is sliced differently, and which slicing matches what a telescope measures? (Feeds task 5.)
3. *(from run 1)* What are the real redshifts of the Hubble-flow supernovae? That would turn "40 to 120 times too small" into one number. (Feeds task 6.)

Answered by run 1, for the effects it could size: which small effects always push the same way? See [`LEDGER.md`](LEDGER.md).

## Finds

New ideas from the daily look online, newest first.

| Date | Find and link | Licence | What it could change here | Tried? |
|---|---|---|---|---|
| 2026-12-25 | [DESI's Lyman-alpha results](https://www.desi.lbl.gov/2026/07/30/new-desi-dr2-lyman-alpha-results-shed-light-on-dark-energy/) (30 July 2026) agree with the standard model, so hints of changing dark energy may fade. Search summary only | Web page | What dark energy "needs" in the ledger | No |
| 2026-12-25 | [Supernovae Unite, arXiv 2609.05053](https://arxiv.org/abs/2609.05053) (September 2026): one catalog of 2,884 supernovae, which still hints at changing dark energy (the other side of the line above). Search summary only | Not checked | Real supernova redshifts for task 6, if the data are public | No |
| 2026-12-25 | [TDCOSMO 2026, arXiv 2610.14881](https://arxiv.org/abs/2610.14881) (October 2026): expansion rate from lensed quasars, without the distance ladder; not yet precise enough to settle it alone. Search summary only | Not checked | A test that doesn't depend on Cepheids, so not on their time dilation | No |

## The map

Ideas tried, and areas nobody has looked at yet.

| Area | Tried | Result |
|---|---|---|
| Gravity and motion shifts on redshift | Run 1 | 40 to 120 times too small for the Hubble gap, all lined up |
| Clocks and colors stretched by the expansion | Run 1 | Up to 0.6%, the wrong way |
| Lumps changing the expansion | Run 1, published values only | Tiny or large, depending on how time is sliced: disputed |
| Changing potentials along the path (ISW), binding energy | Not yet | |

## Runs

Copy this for each run:

> ### Run N, date, task
> **Question:**
> **Possible answers** (one unlikely), with a rough guess of the size:
> **Expecting:** ... **I'm wrong if:** ...
> **What happened:**
> **Checked a second way:**
> **Not checked:**
> **Next question, and why:**

### Run 1, 2026-12-25, task 1 (finished)
**Question:** Rank the small relativistic effects by size and sign. Which always push the same way, and do they add up to enough for any of the three mysteries?
**Possible answers,** written before calculating:
(a) all are far too small, by 100 times or more, even with every sign lined up;
(b) one or two reach about 1% and matter for precision work, but don't solve a mystery;
(c) unlikely: the same-sign effects together reach the 8% of the expansion-rate disagreement.
**Rough guess of the size:** gravitational shifts 1e-6 to 1e-5; needed for the Hubble constant, a shared redshift error of about 2e-3.
**Expecting:** (b), with the exception being clock-rate effects tied to the cosmological redshift itself. **I'm wrong if:** the same-sign sum,
taken at its largest reasonable values, comes within a factor of 10 of what a mystery needs, or no effect gets above 0.1%.

**What happened:** (b), with a twist. Lined up in our favor, gravity's shifts reach 4.5e-5, against a need of 0.0019 to 0.0053: 40 to 120 times too small. For evenly spread
supernovae the need is larger than the rough guess of 2e-3. The effect that passes 0.1% is the stretching of Cepheid pulses (0.27%, or 0.6% with color corrections), and it widens the gap.
Our own well and motion also push the wrong way. Files: [`days/2026-12-25-size-ledger/`](days/2026-12-25-size-ledger/), [`LEDGER.md`](LEDGER.md).
**Checked a second way:** the Milky Way's well from escape speed (1.6e-6 against 1.4e-6); the redshift response by fitting fake supernovae (1.52% against 1.54%, within the noise);
the dark-energy dimming by our own integral (agrees with Astropy); our Cepheid formula at 20 Mpc (0.31%) against the published 0.27%; lump size from energy of motion (1.5e-6, inside the published range).
**Mistakes caught:** a "sky average" check that could not fail, removed; a claim that Cepheids beat our well by 1,000 times, which compared unlike things (it's about 80 in H0);
motion in galaxies labelled as adding gravity, when the sign isn't settled.
**Not checked:** no paper was opened (network). The comparison with the published 5e-4 redshift error guesses that paper's redshift range. Another search summary quoted 2.6e-4 for a sample out to z = 0.1,
which would make the need smaller if very nearby galaxies were used. The Cepheid slope (-3.3) and host distance (20 Mpc) are typical values, not the real list.
**Tools:** uv and Chrome were already there; `make_pdf.py` and Astropy worked at once. Two pages are tight: move text to page 1 when page 2 overflows.
**Next question, and why:** task 2, how wide is a galaxy really? The ledger's extra ruler length (5e-7) always has the same sign, so it's worth following into the size formula.
