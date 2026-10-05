# R52 cloth correction review

Request: slow/smooth cape and helmet plume motion while keeping flexible cloth.
R51 reduced cape excursion and strongly guided the plume; those approaches are
not treated as the requested result.

Changes are confined to secondary cape/plume motion. The original guarded
rider/horse walk, equipment, barding coordinates, meshes, UVs, material overrides,
white shield artwork and deep team tints are retained. No finger or joint edits.

The candidate uses a longer physical wind response over four native strides;
wind has no noise. Plume bending/support stays low while drag and inertia are
increased independently. Actual native raw captures are kept separate from the
explicit seam closure and temporal filter. There is no separate amplitude gain
reduction. Filtering removes rapid variation and does reduce high-frequency
excursion; it is not claimed to leave all raw extrema intact.

Production timelines: 64 cape and 64 profile frames over the complete 3.2-second
loop. Initial local inspection covers all those sampled frames: the cape's lower
edge lifts and settles in broad changing folds, while the plume's free end bends
and turns rather than remaining fixed. The profiles show no obvious disappearing
cloth or hard silhouette pop in these samples. All 64 close rear-quarter plume frames are also inspected. The free end
changes from a foreshortened curved silhouette to an extended sideways ribbon
and back across the longer wind loop; this camera exposes motion hidden in
profile. No obvious cloth disappearance or hard return is observed in these
sampled views. This does not establish unsampled contact clearance. This is not an author
verdict or proof of all loadouts/actions. New cloth-body contact audits beyond
native collision evaluation are not claimed.

Saved animation: all 129 native samples reopened; cloth positions match the
selected cache within 1e-6 m, original native arm guard remains valid, and cloth
UV/topology/material signatures match the protected source. Other mesh preservation
and render pose checks are in the receipts. Numerical continuity checks alone do
not establish natural cloth movement.

No sprites were exported and no game/runtime changes were made. The new longer
secondary-motion clock requires separate export/carrier work before installation.
