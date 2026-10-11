# Original skin and shared-field alternatives

Read-only continuation requested by root. `alternatives.py` evaluates native
bone matrices at25 walk phases (240–360 every5), without editing a Blender object
or saving a model. The independently frozen R27 original skirt skin is loaded
from the R29 authority snapshot. Actual R29 skirt reproduction error is
2.21e-7 m; all alternatives preserve protected lower motion to that tolerance.
Current scene has linear skirt/torso skin. Belt/padding multi-bone alternatives
are evaluated with that same linear mode (a proposed actual-native change).

## Comparisons of the moving skirt seam

These statistics concern edges whose mean raw height is0.80–0.87 m. The maximum
is not a universal quality score; the original extreme occurs on a2.72 mm detail
edge. `Long-edge maximum` excludes raw edges shorter than5 mm. RMS deformation
is a change in edge length, not physics strain energy. Outward excursion below
is for mounting vertices0.87–0.945 m in the lumbar-relative frame; it does not
automatically mean a visible seam escape when the neighboring waist also moves.

| Analytic alternative | Max edge ratio | Long-edge max | Worst phase RMS length change | Mount outward excursion |
|---|---:|---:|---:|---:|
| Current R29 rigid mounting | 2.246 | 2.246 | 31.19 mm | 0 mm |
| Exact complete original R27 skirt skin | 4.570 | 2.433 | 19.75 mm | 22.56 mm |
| Source-bin field, blend to full field at.87 m | 2.592 | 2.592 | 21.81 mm | 20.45 mm |
| Source-bin field, full at.90 m | 2.508 | 2.508 | 21.05 mm | 20.89 mm |
| Constant85% pelvis/15% lumbar, full at.87 m | 2.533 | 2.533 | 20.82 mm | 22.47 mm |
| Constant95% pelvis/5% lumbar, full at.87 m | 2.700 | 2.700 | 23.57 mm | 25.12 mm |
| Pure pelvis, full at.87 m | 2.784 | 2.784 | 25.12 mm | 26.45 mm |

Current R29 improved local upper-mount rigidity but has more mean distortion at
the lower join than the exact original. The exact original is not rejected by
these metrics alone. It remains a useful native visual comparator, especially
with a shared field on neighboring waist surfaces. It also retains angular
source skin variation; a height-average field cannot match it at every point.

The maximum radial excursion of vertices within0.80–0.87 m remains about69.9 mm
for these alternatives because points nearest the protected0.80 m boundary keep
almost all original motion. Weight-only fitting above that boundary cannot
promise to remove every source-driven flare. Do not alter the protected lower
skin merely to make that number zero.

## Source-derived field, not handpicked anatomy

Source original upper-skirt skin is averaged in four height bins, retaining only
pelvis/spine_01/spine_02 and normalizing their mean sum. The function interpolates
with smoothstep between actual mean vertex heights:

| Actual mean height | Pelvis | Spine 1 | Spine 2 |
|---|---:|---:|---:|
| .833744 m | .927490 | .072502 | .000007 |
| .880112 m | .754002 | .241455 | .004543 |
| .930382 m | .471837 | .493789 | .034375 |
| .970142 m | .355853 | .563123 | .081025 |

If capped at its last measured height, that field adds up to42 mm lumbar-relative
movement to torso/padding1.025–1.08 m (original torso about6 mm). The skirt has no
source data there. Do not present this extrapolation as donor anatomy.
`alternatives_v3` therefore also tests an upper extension derived from actual,
unchanged torso weights in bins.99–1.025,1.025–1.05,1.05–1.08,1.08–1.12 m. The
entire shared field uses the same three owners; the torso itself fades back to
all its original owner weights over1.08–1.12 m. This avoids an unsupported flat
pelvis-heavy extension while protecting the upper chest above1.12 m.

## Actual integration still required

Root must inspect native original-skin/shared-waist and narrow mounting-field
prototypes from consistent views. Weight matching does not prove visual fit,
natural belt bending, rigid buckle preservation, correct skirt openings or
absence of garment/body gaps. Compare layers and silhouette, not only triangle
intersection counts. If the seam still escapes, a narrow local correction or
articulated attachment can address that problem while preserving the raw Basis
and lower leg skin. Neither is implemented by this read-only review.

Receipts: `C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_waist/alternatives_v1/alternatives.json`,
`alternatives_v2/alternatives.json` (adds long-edge/detail separation), and
`alternatives_v3/alternatives.json` (adds measured torso upper extension).
All prior probes are preserved. No model save, game launch, export, install or
author acceptance is claimed.

## Selected B proposal for the root's next native prototype

The independent actual-native `waist_v1` comparator is SHA
`08a62ea7e0556faf000d8fa1d13697985acb49eb8840e9d75efdb46b83ef1cd0`.
`native_v1_inspection` and `native_v1_topology` reopen it and corroborate the
changed waist skin, source-original full skirt and actual moving dimensions.
These do not validate the proposed B model, which is root-owned.

Root reported the padding's front flares during a stride in its actual8 native
views. Holding the whole lower padded band near the common belt field, rather
than making its bottom pelvis-heavy, analytically reduces this symptom. The
field is derived from the original underlying torso at actual belt height,
with500 selected source loop triangles and0.0934122 m² raw area. Triangle-owner
means are area-weighted, then their pelvis/spine_01/spine_02 sum is normalized:
`.245217/.622829/.131954`. This differs from a vertex-count mean because the
torso's small detail faces contain disproportionately many vertices.

Use the same field value from actual padding bottom.834408 m through belt
top1.024844 m; ease into the measured torso source values at1.066633 m and
1.099898 m. The torso still fades fully back to original skin at1.12 m. The
recommended B comparison retains **every original skirt weight exactly**.

| Analytic check | Actual v1 field | B constant lower padded band |
|---|---:|---:|
| Lower pad (.80–.87) radial excursion |37.16 mm|9.74 mm|
| Middle pad (.87–.945) radial excursion |15.34 mm|4.15 mm|
| Middle pad worst RMS raw-edge length change |8.26 mm|1.27 mm|
| Belt worst RMS raw-edge length change |2.88 mm|.84 mm|
| Upper pad (1.025–1.08) RMS raw-edge length change |2.13 mm|2.74 mm|
| Upper torso (1.025–1.08) RMS raw-edge length change |4.29 mm|4.61 mm|

This improves the targeted lower-pad flare but trades slightly higher upper
distortion. Root must inspect the upper join as well, not ignore it. All protected
lower skirt motion remains within2.21e-7 m analytic roundoff, without changing
the original upper source skin. Upper skirt/waist alignment is not guaranteed by
an average field and can still need a local seam correction.

Exact executable proposal/provenance is [B_FIELD_PROPOSAL.json](B_FIELD_PROPOSAL.json).
Latest analytical receipt is `pad_constant_v1/alternatives.json`, variant
`constant_padding_area_original_skirt`; prior area/vertex band trials are in
`alternatives_v5`. The root's temporal belt-edge range and these raw-rest edge
distortion metrics answer different questions. Neither a nonzero-motion minimum
nor a low distortion count certifies natural fit; do not optimize for more
stretching to satisfy an activity gate. Numerical regressions protect shape,
bindings and source behavior; native complete motion and author review decide fit.

## Later native visual decision supersedes the skirt proposal

Root's Bv2 native views exposed a dark horizontal front skirt fold that the
scalar analyses did not catch. The padding fit improved, but complete original
R27 upper skin is not the final assembled model's authority. Root now retains
the entire improved R29 skirt skin exactly, applies the B field only to belt,
padding and lower torso, and preserves the original lower leg-following panels.
The frozen B proposal above remains rejected experimental evidence. See
[code_review.md](code_review.md) for actual saved failures, current corrected
scope and the independent final saved-field check. Numerical field conformity
does not authorize an assembled model's visible fit.
