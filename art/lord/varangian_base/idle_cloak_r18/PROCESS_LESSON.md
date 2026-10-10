# Lord R18 local garment-edge lesson

One connected manifold cloth mesh can still look broken: connected topology
alone says nothing about an anatomically convincing drape. In the R16 source,
the left mantle's front free edge rises from z1.3504 to1.3655 then1.3700,
drops to1.3340 and rises again to1.3484. That spatial reversal reproduces the
small forward/upward flap visible above the left arm. The previous interior-only
Laplacian pass skipped both free boundaries, so it did not target the offending edge.

Bounded correction: fit the16 vertices in rows1-4/columns33-36 between the
unchanged neckline endpoint and row5 shoulder-side edge, blend through neighboring
columns, retain row0 pins/rows5+ and the opposite boundary, then recheck the actual
body/collar surfaces. Recipe asserts the exact1073-vertex29x37 source grid and
source SHA; do not reuse those indices after a topology change. Raw before/after
world points and source hashes remain in edge_fit.json and the protected scene.
A non-increasing edge height is a local fitting sanity check, not a universal
cloth rule or proof of naturalness. Rendering and actual contacts remain required.

Simulation regression: require movement in the REVIEW interval, not merely an
early settling step or successful save. R18V1 moved once and then froze while
its181 review samples were identical. Per-frame geometry/target data mutation
inside that private-scene solve is rejected. V2 pre-keyed targets and actual
animated collision copies produce native movement, but large jitter/wrap gaps
still reject its quality. V3 uses fitted3D rest lengths rather than the flattened
row approximation and higher native quality; it was superseded during warmup
after the actual left-edge reversal was identified. V4 combines the measured
edge correction with that native route. No arbitrary raw smoothing, bone edits,
manual sprite masking or generated video frames are used as a correction.

This is a local investigation/recipe, not proof of a universal cloth pipeline.
Original body/fingers/actions and approved equipment are protected separately.
