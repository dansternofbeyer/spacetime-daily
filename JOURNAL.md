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
| 2026-12-26 | 2 | 1 | Run 2: galaxy width report, script, ledger, landing page, journal |

## For the owner

Decisions, and things worth your eye.

*(nothing waiting)*

## Open questions

Best first. A run with no task left takes the top one.

1. *(from run 1)* The stretched Cepheid pulses were overlooked until 2019 and are now corrected. What else grows with redshift, and is it corrected too? Start with the Cepheid color effects (0.6% with the pulses).
2. *(from run 1)* What exactly makes the effect of lumps jump from under 0.0001 to 15% in small regions when time is sliced differently, and which slicing matches what a telescope measures? (Feeds task 5.)
3. *(from run 1)* What are the real redshifts of the Hubble-flow supernovae? The Pantheon+ team publishes them. That would turn "25 to 70 times too small" into one number. (Feeds task 6.)
4. *(from run 2)* Dark matter surveys use the apparent *sizes* of galaxies too. Does the redshift effect of a galaxy's own surroundings bias them, given that it always has the same sign inside clusters? (Published lead: Doppler lensing, arXiv 1401.3694.)
5. *(from run 2)* The ruler and the telescope test two different parts of gravity (space and time). Could comparing rotation with light bending in one galaxy show whether they are equal, and has it been done?

Answered by run 1, for the effects it could size: which small effects always push the same way? See [`LEDGER.md`](LEDGER.md).

## Finds

New ideas from the daily look online, newest first.

| Date | Find and link | Licence | What it could change here | Tried? |
|---|---|---|---|---|
| 2026-12-26 | [Backreaction Effects on the Observed Celestial Sphere, arXiv 2612.37548](https://arxiv.org/abs/2612.37548) (22 December 2026): how lumps change the sphere we see at a fixed redshift, and the H0 read from it. Abstract read; it gives no size | Not checked | The owner's guiding question, asked on the light we receive; tasks 5 and 7 | No |
| 2026-12-26 | [Can Relativistic Averaging Mimic Dark Energy?, arXiv 2612.05125](https://arxiv.org/abs/2612.05125) (3 December 2026): lumpy-universe models fit about as well as the standard one, but the answer depends on how averages are turned into what we observe. Abstract read | Not checked | Task 5, and open question 2: both sides in one paper | No |
| 2026-12-26 | [A Handful of Supernovae Cannot Close the Hubble Tension, arXiv 2612.25044](https://arxiv.org/abs/2612.25044) (15 December 2026): removing up to four calibrators closes at most 21% of the gap. Abstract read | Not checked | Task 6: a few bad data points aren't the cause; errors shared by all are still possible | No |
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
| Extra space inside a galaxy, and how it bends its own light | Run 2 | About a part in a million; the galaxy's redshift matters more |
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

### Run 3, 2026-12-27, task 3 (in progress)
**First, try to break an earlier result:** rework "gravity's shifts are 25 to 70 times too small for the Hubble gap" with a new script, without opening run 1's script. (The ledger's end numbers were already seen, so
this is a fresh method, not a blind one.) **It breaks if** the shortfall changes by more than a factor of 1.5, or if gravity's shift worked out from linear theory differs from the published ±4e-5 by more than a factor of 2.
**Question:** Where small numbers become big. Around a star most of the extra room is far away. Following it outward to a galaxy, a cluster and the whole observable universe, where does it stop being small, and what is it called by then?
**Possible answers,** written before running any numbers (after sketching the formulas on paper):
(a) the ratio r_s/r (Schwarzschild radius of the mass inside r, divided by r) reaches 1 at the Hubble radius, and space there has a lot of extra room;
(b) the ratio does reach 1, but by then it is the expansion speed squared, not extra room: the room itself stays near 1 in 100,000 everywhere;
(c) the ratio stays small everywhere, because the universe is so empty;
(d) unlikely: clumps' extra room keeps adding up outward and reaches 1% before the expansion takes over.
**Rough guess of the size:** star 4e-6, galaxy 1e-6, cluster 1e-5 to 1e-4, universe 1. Handover from room to motion somewhere around 10 million parsecs.
**Expecting:** (b). **I'm wrong if:** the room part of a typical lump passes 0.1% at any size; the measured flatness of space allows more than 1% of extra room at the Hubble radius; or following an expanding ball step by step
doesn't reproduce the share given by the formula.

### Run 2, 2026-12-26, task 2 (finished)
**Question:** How wide is a galaxy, really? If you crossed it with a ruler, how much further would you go than its outline suggests, and does the size a telescope gives already include that?
**Possible answers,** written before running any numbers (after sketching the weak-field formulas on paper):
(a) the ruler gains about (v/c)², a few parts in ten million, and the telescope size leaves it out: a true but tiny omission;
(b) the telescope makes an error of its own, because the galaxy bends its own light, and that error is as big as the ruler's extra or bigger;
(c) the galaxy's well matters more through its *redshift*, which sets the distance, than through its extra space;
(d) unlikely: together they pass 0.1% of the width, enough to notice in galaxy sizes.
**Rough guess of the size:** 0.01 to 0.02 parsec in 30,000 for the ruler; one or two in a million for the telescope.
**Expecting:** (b) and (c) both, all far too small. **I'm wrong if:** the ruler's extra from a mass model and from the measured rotation curve differ by more than a
factor of 2; following light rays numerically doesn't reproduce the telescope formula; or anything passes 0.1%.

**What happened:** (b) and (c), with one surprise. The ruler gains 0.012 to 0.014 pc in 30,000 (up to 4.8e-7), and each step gains the local (v/c)², so the rotation curve alone gives it. The telescope overshoots by
9.5e-7 to 1.2e-6, about 2.5 times more, because the galaxy bends its own light. At z = 0.0233 the galaxy's own well changes the calculated width by 5.4e-5 through its redshift, about 110 times the ruler's extra.
**A prediction that failed:** I said nothing would pass 0.1%. A galaxy deep in a cluster does, through its redshift: 0.14% at z = 0.0233, 0.33% at z = 0.01. It is the ledger's cluster effect again, not a new one.
Files: [`days/2026-12-26-galaxy-width/`](days/2026-12-26-galaxy-width/), [`LEDGER.md`](LEDGER.md).
**Checked a second way:** ruler from measured rotation (4.8e-7) against a mass model (3.9e-7), a 22% gap that fits the model's slower spin; a light ray followed numerically, in gravity 200 times too strong, against the telescope formula (0.2%);
the disc method on the round halo alone gives the well's depth (0.01%); depth at the edge from the escape speed (1.2e-6 against 1.0e-6); a stored reference value (0.0705 against 0.0698 pc; a flat disc should give slightly more).
**Not checked:** the inner 5.27 kpc, where the rotation table has no data, use the mass model. The disc is treated as still, alone and seen face-on. Both widths assume gravity acts equally on clocks and rulers.
We read the parts of the papers we use, not every page. No paper was found that states the "ruler gains (v/c)²" or "galaxy looks wider by its own depth" results for galaxies; both are short steps from the standard metric, not discoveries.
**Tools:** nothing to install. arXiv pages, its search interface (`export.arxiv.org/api/query`) and PDFs open now; `pdftotext` is there. Web search summaries missed December's papers, the arXiv interface didn't.
Fitting two pages took most of the time: aim for three small figures and about 750 words at most.
**Next question, and why:** task 3, where small numbers become big. Today the gain per step stayed level across the galaxy instead of fading as it does around a star. Following that outward is exactly task 3.
**Run 3 is a third run,** so it starts by trying to break an earlier result: rework "25 to 70 times too small" without looking at how it was done.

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
