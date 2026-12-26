# Journal

What each run asked, tried and learned. Newest run first. How it works: [`BRIEF.md`](BRIEF.md).

## Notes from the owner

These outrank everything except the brief's rules. Mark each one done, with the run's number.

*(none yet: edit this file on GitHub to add one, starting with the date)*

## Pushes

At most 2 a day. Add a line **before** each push, so it's counted in it. The setup pushes of 2026-12-25 don't count.

| Date | Run | Push of the day | What it holds |
|---|---|---|---|
| 2026-12-25 | 1 | 1 | Run 1's first version: report, script, ledger, landing page, journal |
| 2026-12-25 | 1 | 2 | Run 1 corrected after reading the papers. **No pushes left today** |

## For the owner

Decisions, and things worth your eye.

*(nothing waiting)*

## Open questions

Best first. A run with no task left takes the top one.

1. *(from run 1)* The stretched Cepheid pulses were overlooked until 2019 and are now corrected. What else grows with redshift, and is it corrected too? Start with the Cepheid color effects (0.6% with the pulses).
2. *(from run 1)* What exactly makes the effect of lumps jump from under 0.0001 to 15% in small regions when time is sliced differently, and which slicing matches what a telescope measures? (Feeds task 5.)
3. *(from run 1)* What are the real redshifts of the Hubble-flow supernovae? The Pantheon+ team publishes them. That would turn "25 to 70 times too small" into one number. (Feeds task 6.)

Answered by run 1, for the effects it could size: which small effects always push the same way? See [`LEDGER.md`](LEDGER.md).

## Finds

New ideas from the daily look online, newest first.

| Date | Find and link | Licence | What it could change here | Tried? |
|---|---|---|---|---|
| 2026-12-25 | [DESI's Lyman-alpha results](https://www.desi.lbl.gov/2026/07/30/new-desi-dr2-lyman-alpha-results-shed-light-on-dark-energy/) (30 July 2026) agree with the standard model, so hints of changing dark energy may fade. News page, search summary only | Web page | What dark energy "needs" in the ledger | No |
| 2026-12-25 | [Supernovae Unite, arXiv 2609.05053](https://arxiv.org/abs/2609.05053) (September 2026): one catalog of 2,884 supernovae, which with CMB and galaxy-map data still favors changing dark energy (the other side of the line above). Abstract read | Not checked | Real supernova redshifts for task 6, if the data are public | No |
| 2026-12-25 | [TDCOSMO 2026, arXiv 2610.14881](https://arxiv.org/abs/2610.14881) (October 2026): expansion rate from lensed quasars, without the distance ladder; combined with other methods it still disagrees with Planck. Abstract read | Not checked | A test that doesn't depend on Cepheids, so not on their time dilation | No |

## The map

Ideas tried, and areas nobody has looked at yet.

| Area | Tried | Result |
|---|---|---|
| Gravity and motion shifts on redshift | Run 1 | 25 to 70 times too small for the Hubble gap, all lined up |
| Clocks and colors stretched by the expansion | Run 1 | Up to 0.6%, the wrong way; the clock part is already corrected |
| Lumps changing the expansion | Run 1, published values only | Tiny and slowing in the usual slicing; "timescape" disagrees |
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

### Run 2, 2026-12-26, task 2 (in progress)
**Question:** How wide is a galaxy, really? If you crossed it with a ruler, how much further would you go than its outline suggests, and does the size a telescope gives already include that?
**Possible answers,** written before running any numbers (after sketching the weak-field formulas on paper):
(a) the ruler gains about (v/c)², a few parts in ten million, and the telescope size leaves it out: a true but tiny omission;
(b) the telescope makes an error of its own, because the galaxy bends its own light, and that error is as big as the ruler's extra or bigger;
(c) the galaxy's well matters more through its *redshift*, which sets the distance, than through its extra space;
(d) unlikely: together they pass 0.1% of the width, enough to notice in galaxy sizes.
**Rough guess of the size:** 0.01 to 0.02 parsec in 30,000 for the ruler; one or two in a million for the telescope.
**Expecting:** (b) and (c) both, all far too small. **I'm wrong if:** the ruler's extra from a mass model and from the measured rotation curve differ by more than a
factor of 2; following light rays numerically doesn't reproduce the telescope formula; or anything passes 0.1%.

### Run 1, 2026-12-25, task 1 (finished)
**Question:** Rank the small relativistic effects by size and sign. Which always push the same way, and do they add up to enough for any of the three mysteries?
**Possible answers,** written before calculating:
(a) all are far too small, by 100 times or more, even with every sign lined up;
(b) one or two reach about 1% and matter for precision work, but don't solve a mystery;
(c) unlikely: the same-sign effects together reach the 8% of the expansion-rate disagreement.
**Rough guess of the size:** gravitational shifts 1e-6 to 1e-5; needed for the Hubble constant, a shared redshift error of about 2e-3.
**Expecting:** (b), with the exception being clock-rate effects tied to the cosmological redshift itself. **I'm wrong if:** the same-sign sum,
taken at its largest reasonable values, comes within a factor of 10 of what a mystery needs, or no effect gets above 0.1%.

**What happened:** (b), with a twist. Lined up in our favor, gravity's shifts reach 7.5e-5, against a need of 0.0019 to 0.0053: 25 to 70 times too small. The effect that passes 0.1% is the
stretching of Cepheid pulses (0.27%). It was overlooked until 2019, is now corrected in the 73.50 value we use, and correcting it widened the gap.
Our own well and motion also push the wrong way. Files: [`days/2026-12-25-size-ledger/`](days/2026-12-25-size-ledger/), [`LEDGER.md`](LEDGER.md).
**Checked a second way:** our formula repeats Fig. 2 of Davis et al. 2019 (72.45 against about 72.5, read off the plot by eye); fitting fake supernovae (1.52% against 1.54%, within the noise);
the Milky Way's well from escape speed (1.6e-6 against 1.4e-6); the dark-energy dimming by our own integral (agrees with Astropy); our Cepheid formula with the 2019 paper's inputs (0.28% against 0.27 ± 0.01%).
**Corrected the same day.** The first version was written from search summaries, because the network blocked arXiv. Reading the papers changed it:
- "40 to 120 times too small" became 25 to 70: the local gravity shift can reach 4e-5, not just the typical 1e-5.
- The Cepheid pulse correction is already in Riess 2022 and H0DN. The first version said we couldn't tell.
- The simulation finds that lumps *slow* the expansion, the wrong way for dark energy. The "10% or more" belongs to small regions in a slicing its authors reject, not to a rival model, so it no longer shares a bar with timescape.
- Our check against a published redshift error had guessed the paper's range. It's replaced by a repeat of the paper's own test.
**Mistakes caught before that:** a "sky average" check that could not fail; Cepheids "1,000 times" stronger than our well, which compared unlike things (it's about 80 in H0).
**Not checked:** the real supernova redshifts, so the need is a range. The H0DN paper doesn't say, where we looked, whether Cepheid *color* effects are corrected. We read the abstracts and searched
the texts for the numbers we use, not every paper from start to end. The DESI find is still a search summary.
**Tools:** uv and Chrome were already there; `make_pdf.py` and Astropy worked at once. Two pages are tight: move text to page 1 when page 2 overflows.
**Next question, and why:** task 2, how wide is a galaxy really? The ledger's extra ruler length (5e-7) always has the same sign, so it's worth following into the size formula.
