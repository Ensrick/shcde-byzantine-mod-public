# Saved Cataphract sprite comparison

The original C# comparator evaluated all eight facings of the saved second
`lance_walk` frame against the matching frame in the frozen reference. Of
13,248 appearance compositions, 11,706 are byte identical. The other
compositions differ by at most one RGB byte per channel. Final team masks,
alpha, shadows and sprite bounds are exact throughout. Two raw TEAM values
each differ by one half-float step, so the existing strict gate still fails.

| Facing | Component | Source sample at 2× | Original TEAM word | Retained TEAM word |
| --- | --- | --- | ---: | ---: |
| 4 | `shield_10_black` | (382, 321) | 14271 | 14272 |
| 5 | `shield_15_black` | (332, 316) | 15095 | 15096 |

The stored RGB, alpha and depth words match at both sites. Frame 1 has 7,390
covered depth changes, each exactly 1 mm. None changes the tested pairwise
ordering of overlapping compatible parts.

## Frame 0 depth control

In facing 2, the retained `core_scale_steel` depth at source sample
(437, 316) is 29,105 mm. The corresponding reference rider depth and all
three affected shield depths are 29,106 mm. Restoring just that single
stored depth word on a disposable copy eliminated all 24 final mask
differences in this facing. The maximum RGB difference fell from 16 to 1.
The two comparisons each ran the production compositor on 1,656
compositions with identical reference and all other fields. Final RGB
differences fell from 80 bytes to eight.

This isolates the mechanism behind the visible comparison failure. The
averaged depth moves across a millimeter boundary and changes which part
is drawn in front. The upstream reason for the depth and raw TEAM
variation remains unverified. Copying a known historical depth into
new packets would work only for the observed case and grants no export
or installation credit.

The already closed same-layout original/current diagnostic on source
`057c0c73` captured this exact facing 2 site. Both renderers measured
29.105491638183594 m in their first pass and 29.10549545288086 m on the
repeat. All four encoded 29,105 mm with identical stored color, alpha
and TEAM words. The frozen reference has 29,106 mm. The inputs at that
historical capture are unavailable before quantization. This establishes
that the observed mismatch can also occur when replaying the original
renderer, so another current-only render would not isolate it.

## Execution and follow-through

The retained two-frame checkpoint and source cohort were authenticated
before packet extraction. The original comparator DLL and its linked
production sources were verified. The comparison used the installed
.NET 9.0.13 runtime and the current 10.0.14 host, with an exact DLL and
host check in the preceding fixture run. The full CLI timed out twice
under the bounded CPU Job. Two serial four-facing groups using the same
comparator's `CompareFace` completed in 54 seconds with 306,765,824 bytes
peak Job commit. The one-facing causal control took 15.141 seconds and
103,612,416 bytes peak Job commit. Both Jobs closed and their file/PATH
bookends passed. These are saved-packet measurements.

The next discriminating native check should record TEAM and weight before
encoding at the two frame 1 sites above. Same-layout original and current
repeats should keep the original camera, sampling and scene geometry.
For the depth defect, a distinct candidate would need stable depth
ordering at overlaps, validated against the preserved failing frame,
original replay and unaffected compositions. The desktop resource hold
still requires a reviewed, exact staged run before additional native
captures. Bank completion and full-variant installation remain open.

The [machine-readable summary](PHASE1_COMPARISON_20261209.json) pins
the closed receipts. The reproducible local scripts and Job recipes
are under `_work/cataphract-file-quality-20261209/`. Raw reports are in
the sibling framework repository under
`.local/autonomous-20261130/cpu-runs/`, with run names recorded in the
summary. The active hold, approved animation sources and installed
plugin were preserved.
