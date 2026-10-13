# Fold002: actual early-stop comparison

The damping-only test produced 481 genuine native samples, clock 0 through 480,
and selected the actual 360–480 cycle. It met the existing endpoint criterion
at that cycle; the planned 600-step upper bound was not reached. The immutable
601-sample reader correctly refused it, exited 1, and created no result. The
separate `compare_early_stop.py` accepts this bounded schema and compares the
parent's **actual 360–480** against the trial's **actual 360–480**. It neither
invents samples 481–600 nor substitutes the parent's later selection 480–600.

Parent mass4 remains visually rejected for its rigid sheet, cupped shoulder /
scarf band and deep waist fold. That rejection and its bounded contact findings
are recorded in the frozen `README.md`; earlier receipts are not rewritten.

## Numerical result is mixed

All distances below use the same genuine 121-sample comparison window. Motion
ranges are region-centroid peak-to-peak values unless explicitly labelled as
mean per-vertex ranges. Relative measurements remove the recorded spine
transform; world measurements retain the actor's movement. Derivatives use
recorded 60 FPS positions and are not native solver substep measurements.

| Descriptor | Mass4 parent, .02 damping | Fold002, .002 damping |
| --- | ---: | ---: |
| Actual endpoint maximum / RMS, mm | 73.604 / 12.203 | 11.140 / 1.706 |
| Absolute edge strain p99 / maximum, % | 0.357 / 5.928 | 0.374 / 4.935 |
| Angular fold motion median / p95, degrees | 8.794 / 40.260 | 9.284 / 40.290 |
| Maximum angular fold motion, degrees | 102.958 | 166.858 |
| Front-flap relative vertical range, mm | 5.050 | 5.569 |
| Shoulder-band relative vertical range, mm | 4.823 | 8.500 |
| Lower-panel relative vertical range, mm | 10.898 | 10.620 |
| Hem relative vertical range, mm | 22.957 | 24.991 |
| Hem relative fore-aft range, mm | 104.790 | 104.335 |
| Hem fore-aft net drift, mm | -18.518 | -1.265 |
| Hem world vertical range, mm | 83.676 | 89.621 |
| Hem world vertical acceleration p95, m/s² | 7.165 | 6.744 |
| Shoulder mean per-vertex relative vertical range, mm | 9.591 | 15.001 |

The test has a smaller sampled endpoint gap and less final-cycle drift. It has
more local shoulder motion and almost unchanged p95 angular motion; its largest
angular excursion increases markedly. Reduced endpoint error does not establish
natural folds, fabric weight, continuous clearance, derivative closure, or a
fully settled limit cycle. A rendered review and the trial's own contact audit
remain necessary. No numerical result here promotes the cape for author review
or game use by itself.

## Protection and force scope

The read-only consumer verified finite contiguous raw positions, actual
selection equal to its raw slice, fixed oriented triangles at all 481 samples,
the same eight pin IDs and targets, and the original source-phase record.
Maximum pin-world error is 3.725290298e-9 m for both cases. Input/source hashes,
raw files and receipts stayed unchanged during the read. Every recorded profile
value except angular bending damping matches, as do wind, rest, colliders,
binding clock, vertex count, static warmup and planned upper bound.

The separately completed frozen recipe review verifies the single .02-to-.002
substitution and restored dependency guards. The unchanged recipe retains
mass×4, air, angular bend stiffness .006, structural stiffness/damping, true
planar rest, headwind2/noise0/flow0, original actor, eight targets, and body/self
collision settings. Its source-preservation and 121 actor-phase assertions
passed before saving. A complete post-save actor/whole-scene audit is a separate
gate; a recipe assertion or exact phase receipt is not a substitute for it.

The original source's read-only scene flag receipt already established enabled
gravity, -9.81 acceleration, 60 FPS/base1, frame mapping 100/100 and unit scale1.
The new recipe inherits that source and leaves the flag/time mapping alone. No
new flag read or force measurement was performed for this comparison. Native
gravity's .001 conversion and wind's FPS conversion remain as documented in the
immutable `pattern_native_force/MECHANICS.md`; neither is labelled a bug. The
solver's per-vertex mass parameter is not a calibrated garment weight.

## Evidence

- Candidate SHA:
  `e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53`
- Raw SHA:
  `7008361136f0c5975f4727f6a64ee9afe861becd0c3fa51b7abbbaf1afdb632a`
- Comparison:
  `D:/CodexArtWork/Lord_Cape_Arms_R38/cape_diagnosis/fold_trial/FOLD002_EARLY_COMPARISON.json`
  SHA `edbb9f7e8a5136a326694531f57a60bdfafe22bff7abb26e0dfdc95d03eb373d`
- Expected old-reader refusal:
  `D:/CodexArtWork/Lord_Cape_Arms_R38/cape_diagnosis/fold_trial/REFUSED601.log`
- Separate recipe review:
  `art/lord/varangian_base/cape_arms_r38/fold_recipe_review/POST_COMPLETION_SUPPLEMENT.json`

No solve, native save, raw copy, desktop action, game action or actor edit was
performed by this diagnosis. Earlier prepared/force/rest freezes remain intact.
