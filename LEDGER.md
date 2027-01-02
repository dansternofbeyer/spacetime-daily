# The size ledger

Small relativistic effects by size and sign, next to what each mystery needs. Started by run 1 (2026-12-25); updated by runs 2 (2026-12-26), 3 (2026-12-27), 4 (2026-12-28), 5 (2026-12-29), 6 (2026-12-30) 7 (2026-12-31, with a summary), 8 (2027-01-01) and 9 (2027-01-02).
Numbers: [`numbers.json`](days/2026-12-25-size-ledger/numbers.json), made by [`calculate.py`](days/2026-12-25-size-ledger/calculate.py).
Published inputs were checked in the papers (links in [`CREDITS.md`](CREDITS.md)).

**What each mystery needs**

| Mystery | Needed |
|---|---|
| Expansion-rate disagreement (73.50 against 67.4 km/s/Mpc) | A shared redshift error of about +0.0053 (supernovae even in redshift, 0.0233 to 0.15), +0.0079 (even in volume), and never below +0.0019 (all at the near edge) |
| Dark energy | Supernovae 0.39 magnitudes fainter at z = 0.5 than with matter alone; or 44% of today's expansion rate |
| Dark matter | 5.4 times the mass of ordinary matter |

**The effects.** "Share of need" is size ÷ size needed; 1 would be enough. For redshift shifts it uses 0.0053; with the harshest 0.0019, multiply by 2.8.

| Effect | Size | Always the same way? | Pushes | Share of need | Status |
|---|---|---|---|---|---|
| **Expansion rate** | | | | | |
| Stretched Cepheid pulses | 0.27% of H0 (0.2 km/s/Mpc) | Yes | Wrong way: correcting raises H0 | 0.03 | Published 2019. **Already corrected** in Riess 2022 and H0DN. With color effects 0.45 km/s/Mpc (0.6%); we did not find those color corrections stated for Cepheids in H0DN. **Run 8 finds the opposite sign for the color part, see below** |
| Lumpy surroundings (matter flows) | ±0.31 km/s/Mpc | No, random | Either | 0.05 | Published |
| Source deep in a cluster | 3.3e-5 (typical depth; measured signal 7.7 ± 3.0 km/s) | Yes (redder) | Toward, but only if all supernovae were there | 0.006 | Published shift, our upper bound |
| Large-scale structure around us | about 1e-5; 95% of places within ±4e-5 | Same for all our light; sign depends on place | Either | 0.002 to 0.008 | Published |
| Milky Way's well (1.4e-6) + our motion (0.8e-6) + Sun's well (1e-8) | 2.1e-6 | Yes (bluer) | Wrong way | 0.0004 | Our estimate; standard frame corrections may already remove the motion part |
| **Dark energy** | | | | | |
| Lensing: average dimming in magnitudes, z = 0.5 | 0.00035 mag | Yes (dimmer) | Toward | 0.0009 | Our estimate from published scatter |
| Gravity shift of 1e-5 to 4e-5 on supernova distance, z = 0.5 | 0.00005 to 0.0002 mag | Depends on place | Either | 0.0001 to 0.0005 | Our estimate. It can still skew supernova-only tests of *changing* dark energy; with CMB data that is negligible (published) |
| Lumps changing the expansion, usual time slicing | Below 1e-6 overall, below 1e-4 in regions of 64 to 256 Mpc/h | Yes, slows it (overall) | Wrong way | under 2e-6 to 2e-4 | Published simulation; energy of motion gives 1.5e-6 |
| The same, slicing that follows the matter | about 15% in 64 Mpc/h regions | - | - | - | Same paper, whose authors call this slicing unsuitable for the late universe |
| "Timescape" | replaces dark energy, say its authors | - | Toward | 1 | **Disputed** |
| **Dark matter** | | | | | |
| Einstein's corrections to galaxy orbits, (v/c)² | 4.4e-7 | Not settled here | Either | 8e-8 | Our estimate; published about 1e-6 |
| **Not matched to a mystery** | | | | | |
| Extra ruler length, Milky Way to Andromeda | 0.37 pc, or 5e-7 | Yes (longer) | - | - | Reference value |

**Added by run 2: what changes the measured width of a galaxy** (Milky Way-like, 30,000 parsecs across). Numbers: [`numbers.json`](days/2026-12-26-galaxy-width/numbers.json).
"Share of need" compares with the 9% Hubble gap, and only applies to a method that uses galaxies as rulers. Supernovae don't.

| Effect | Size (fraction of the width) | Always the same way? | Pushes | Share of need | Status |
|---|---|---|---|---|---|
| Extra ruler length inside | 3.9e-7 to 4.8e-7 (0.012 to 0.014 pc) | Yes, longer than the outline | - | 5e-6 | Our estimate; equals the average (v/c)² across the disc |
| The galaxy bends its own light | 9.5e-7 to 1.2e-6 (0.029 to 0.037 pc) | Yes, looks wider | Toward (seems nearer) | 1e-5 | Our estimate |
| Its own well reddens its light, z = 0.0233 | 5.4e-5 (1.3e-4 at z = 0.01) | Yes below z = 1.6 (calculated too wide), opposite beyond | - | 6e-4 | Our estimate |
| The same, deep in a cluster, z = 0.0233 | 1.4e-3 (3.3e-3 at z = 0.01) | As above | - | 0.016 | Published depth, our conversion. The same shift as "Source deep in a cluster" above: don't count it twice |

**Added by run 3: extra room, by the size of the region.** Numbers: [`numbers.json`](days/2026-12-27-small-becomes-big/numbers.json).
"Bill" is the Schwarzschild radius of everything inside, divided by the radius. It is paid in motion, (v/c)², plus room. A ruler step is longer by about half the room.

| Region | Bill | Room | Always the same way? | Status |
|---|---|---|---|---|
| Sun's surface; 1 parsec out | 4.2e-6; 9.6e-14 | All of it | Yes, extra | Known formula |
| Milky Way, 15,000 pc; halo edge, 261,000 pc | 1.0e-6; 3.7e-7 | All of it | Yes, extra | From published speed and mass model |
| Coma cluster, 2.07 million pc | 4.8e-5 | All of it | Yes, extra | From published mass |
| Typical dense region, 96 million pc | 4.9e-4 | 3.7e-5 | No: extra in dense regions, missing in sparse ones | Our estimate |
| Typical dense region, 1 billion pc | 0.05 | 1.0e-4 | No, as above | Our estimate |
| Hubble radius | 1 | 1.3e-4 for a typical lump; measured average between -0.0045 and +0.0031 | No, as above | Our estimate; Planck 2018 VI, two standard deviations |

Not a new effect to add to the Hubble gap: the big part *is* the expansion, and the room is the same gravity wells already listed above.

**Reworked by run 3:** gravity's shifts, all lined up, are 27 to 72 times too small for the Hubble gap (run 1: 25 to 70). Our surroundings' part came out as ±3.4e-5 (two standard deviations, linear theory) against the published ±4e-5.

**Added by run 4: the changing gravity map.** Numbers: [`numbers.json`](days/2026-12-28-gravity-map/numbers.json).
"Share of need" compares with a shared redshift error of 0.0053, as above.

| Effect | Size | Always the same way? | Pushes | Share of need | Status |
|---|---|---|---|---|---|
| Changing potential along the path (ISW), light of nearby supernovae (to z = 0.15) | 6.5e-6 typical (upper estimate: it includes waves far longer than the path) | No, random, though partly shared by all our light | Either | 0.001 | Our estimate, linear theory |
| The same, on the CMB | 7.0e-6 (19 microkelvin) as a pattern on the sky | No, random by direction | - | - | Our estimate. Already part of standard CMB calculations. Supervoid measurements above it are **disputed** |
| Depth of the large-scale map | 3.6e-5 typical at the CMB, 2.2e-5 now | Always fading, by 26 to 44% | - | - | Our estimate; late fading rate agrees with measurements (Dong et al. 2025) |

**Added by run 5: clocks, over the age of the universe (13.8 billion years).** Numbers: [`numbers.json`](days/2026-12-29-void-clocks/numbers.json).
"Share of need" compares with the 3.3 billion years by which timescape's average clock leads a galaxy's.

| Clock | Lead over the smooth universe | Always the same way? | Share of need | Status |
|---|---|---|---|---|
| Centre of a deep void, radius 30 Mpc (Boötes-sized, 50 Mpc), same time on the gravity map | 53,000 (147,000) years | Yes, ahead | 2e-5 (4e-5) | Our estimate, checked with an exact solution. A void empty to its edge is 2.5 times higher today |
| The same void, 30 Mpc, at equal CMB temperature | 11,000 years | No: behind, without dark energy | 3e-6 | Our estimate |
| The same, for clocks falling freely since the start | 0 | - | 0 | By definition of that "now" |
| The same, at equal *expansion rate* (timescape's rule) | 5.2 billion years | Yes, ahead | 1.6 | Our estimate. In this void that moment is in its future, so it isn't a "now" |
| Largest hills and wells | ±360,000 years | No, random | 1e-4 | Our estimate from day 4's map |
| Centre of a Coma-like cluster | at most 1.6 million years behind | Yes, behind | 5e-4 | Upper bound |
| Here (Milky Way's depth and our motion) | at most 29,000 years behind | Yes, behind | 9e-6 | Upper bound |
| Timescape: average clock; void centre, against a galaxy | 3.3; 7.1 billion years | Yes, ahead | 1 | **Disputed** |

**Added by run 6: the need with real redshifts, and a large local void.** Numbers: [`numbers.json`](days/2026-12-30-redshift-errors/numbers.json).
The need for the Hubble gap is now **0.0038** (0.0036 to 0.0038), from 777 real supernova redshifts read off a published figure. It replaces the guessed 0.0053 above: multiply the older "share of need" values for redshift shifts by 1.4.
One km/s/Mpc takes 0.0006. The shares below use 0.0038.

| Effect | Size | Always the same way? | Pushes | Share of need | Status |
|---|---|---|---|---|---|
| Gravity of the claimed 300 Mpc void (30% empty), seen from its centre | at most 3.5e-4 (0.56 km/s/Mpc) | Yes (redder) | Toward | 0.09 | The void is **disputed**; upper estimate, ours |
| Outflow in the same void | 5.6% faster expansion inside; 0.0039 at its edge | Yes | Toward, inside the void only | 0.6 of the 9% gap | As above. The whole gap needs 44% empty (published, and ours) |
| Our surroundings, 95% of places | ±4e-5 (0.06 km/s/Mpc) | Depends on place | Either | 0.011 | Published size, our conversion |
| All earlier gravity shifts lined up | 7.5e-5 | - | Toward | 0.02 (50 times too small) | Reworked from run 1 |
| Any shift shared by supernovae out to z = 0.59 | not much above 4e-4 | - | - | 0.1 | Our estimate, from a published plot read by eye |
| Extra gravitational redshift from the dense, *even* early universe | 0 beyond the expansion | - | - | 0 | Already counted in the expansion redshift |
| Clumps at the CMB | 1.2e-5 | No, random | - | - | Our estimate; they are the CMB's warm and cool spots |

**Checked by run 6:** day 5's 53,000 years, reworked with Newton's gravity: 52,900.

**Added by run 7: a giant void around us instead of dark energy.** Numbers: [`numbers.json`](days/2026-12-31-observers-universe/numbers.json).
"Share of need" compares with what dark energy does to distances at z = 0.5.

| Effect | Size | Always the same way? | Pushes | Share of need | Status |
|---|---|---|---|---|---|
| Void made to copy all standard distances | 19% of the far density at our place, half-way back 9 billion light-years out | Yes | Toward | 1 | Exact solution, ours; such solutions are published. **Ruled out** (Planck intermediate XIII): clusters at z = 0.18 would see a CMB lopsided by 10,000 km/s; measured 72 ± 60 |
| The same shape, weak enough to pass that test | clusters at 192 km/s | Yes | Toward | at most 0.04 | Our estimate, at z = 0.18 only and in a universe without dark energy |

**Added by run 8: color filters and redshift (the K-correction of Cepheids).** Numbers: [`numbers.json`](days/2027-01-01-star-colors/numbers.json).
"Share of need" compares with the 6.1 km/s/Mpc gap. Sizes are for hosts at z = 0.0043 to 0.0056.

| Effect | Size | Always the same way? | Pushes | Share of need | Status |
|---|---|---|---|---|---|
| Filters catch a different part of a Cepheid's spectrum, in the color mix used | −2.3 z magnitudes (−0.010 to −0.013); H0 −0.34 to −0.44 km/s/Mpc (−0.29 to −0.52 with other spectra, temperatures and dust) | Yes, grows with redshift | Toward | 0.06 to 0.07, for Cepheids alone | Our estimate. **Disputed: Anderson 2022 has the opposite sign**, +0.18. No such correction stated for Cepheids in Riess 2022 or H0DN |
| The same for red giants in the deep-red filter | +0.24 z magnitudes; H0 +0.03 to +0.04 | Yes | Wrong way | 0.007 | Our estimate, from the spectrum drawn in the same paper; its table gives −1.4 z without dust |

**Checked by run 9, from the measured brightness of real Cepheids instead of model stars.** Numbers: [`numbers.json`](days/2027-01-02-cepheid-colors/numbers.json).

| Effect | Size | Always the same way? | Pushes | Share of need | Status |
|---|---|---|---|---|---|
| The Cepheid color effect above, without dust | −2.3 to −2.4 z magnitudes in the color mix; H0 −0.33 to −0.43 km/s/Mpc (−0.28 to −0.46 with other choices) | Yes | Toward | 0.05 to 0.07, for Cepheids alone | Our estimate; same sign as run 8, up to 10% smaller than its no-dust −2.5 z. **Still disputed**, but the published corrections would need Cepheids about 2 magnitudes redder between 1.5 and 2.8 µm than measured |

## Where seven runs leave it

| Mystery | Largest effect that pushes the right way | Share of need | What it is |
|---|---|---|---|
| Hubble gap | Outflow of a claimed local void | 0.6, **disputed** | Motion |
| Hubble gap | Gravity of that void | 0.09 at most, **disputed** | Gravity's redshift |
| Hubble gap | All known gravity shifts, lined up | 0.02 | Gravity's redshift |
| Dark energy | Giant void around us, if weak enough | 0.04 at most | Uneven expansion |
| Dark energy | Lensing | 0.0009 | Bent light |
| Dark energy | Void clocks, against timescape's need | 2e-5 | Proper time |
| Dark matter | Einstein's corrections to orbits (direction not settled) | 8e-8 | Curved spacetime |

The small effects we could size don't add up to any of the three mysteries. Extra room, slow clocks and gravity's shifts are real but far too small; the larger entries are about motion.
One small effect did matter for precision: the stretched Cepheid pulses (0.27%), overlooked until 2019. Run 8 adds a second, the color of Cepheids (about 0.5%). Its published direction is the opposite of ours; the colors of real Cepheids support ours (run 9). Timescape stays outside this table: it changes the rule for "now", not the size of an effect.

**Not in the table yet:** the binding energy of stars, light bending into detours, radiation.
