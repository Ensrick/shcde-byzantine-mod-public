# R68 local process findings

The first fitting launch failed before opening a scene: `common` is the reviewed
Cataphract `candidates/rear_trim_r7/common.py`, not `art/tools/common.py`.
The isolated entry now resolves the same scoped helper path as the accepted
R66/R67 builders. No source asset or motion was modified by that failed launch.
Preserve the local `cat_r68_fit` log; a successful import is not motion proof.

The Border Rider native R56 motion and R114 cape review are separate sources:
the former contains the connected horse/rider fall; the latter records author
approval and ground-settled cloth. The Cataphract must keep its own materials,
geometry, original fists and native arm-control constraints. Source approval
does not certify a retarget or heavier-equipment collision.

## Preserved failures and production-path corrections

Acceptance: a complete current-kit ordinary fall plus held corpse, original
fists/binds/materials/native right-arm profile, connected limbs, actual prop
release/grounding and settled garments. Other deaths/equipment/export/install
remain outside this round. No live failure or author acceptance is invented.

1. Full quaternion matching failed late in both preserved arm trials. Donor
   proximal axial targets reach173 degrees, outside the recipient's75-degree
   bound. Trial1/2 recipes and keys are retained. `arm_regression.py` applies the
   same endpoint test: rejected wrist departures644.6/496.3mm; endpoint-driven
   adaptation71.9mm worst over145 half phases, approximately3mm at fitted keys.
   This improves a mapped fall path, not an exact rotation transfer.
2. The first scene had a detached shield. Its empty belongs to the review root,
   not the skeleton. It now follows a calibrated lower-arm delta. A riding-arm
   offset persisted into the corpse; source arm blending removes that offset
   without posing fingers. The shield must join the body floor selection.
3. The first floor audit found368 failing samples. Modifying only the rig world
   matrix did not move the horse mesh: both belong to Horse_Turntable. A nested
   matrix getter also discarded a trial lift. The corrected assembly-root
   setter is followed by actual evaluated geometry assertions before baking.
   `reopened_checks_floor_cloth_rejected.json` preserves the RED baseline.
4. Simulating the unmasked4274/4257-vertex horse copies was wrong: hidden anatomy
   became cloth. Native Mesh extraction keeps the actual MASK+ARMATURE output,
  591/2162 visible sheet vertices and UVs. Original masked sheets are the
   simulation inputs; a nonempty modifier result must match the intended part.
5. Surface Deform binding on the earlier nonmanifold target failed. The failed
   recipe is retained. Explicit triangle/barycentric bindings preserve first
   leather-edge geometry and follow the actual final sheet. This avoids a stale
   driver or hidden-triangle attachment; finish.py rebinds after processing.
6. Raw native cape/plume remained active after landing (first cape hold step
  341mm, later136mm). Raw caches/receipts are retained, not called converged.
   Source-based distributed guidance and24 native quality steps keep roots
   exact; explicit filtering and mean corpse-hold fitting are disclosed in
   display_processing.json. Finished geometry must pass the same floor test;
   filtering alone is not collision proof.
7. A read-only review import initially missed gear_kit. It now resolves the
   established art/tools/border_rider module paths. This was an entry failure,
   not a model correction.
8. Filtered cloth passed neither floor contacts nor interpolation by default.
   `reopened_checks_filtered_rejected.json` retains seven failed samples:
   post-thickness armor at37..39, shield at40.5, and lance at69.5. Free sheet
   vertices and leather edges now receive an explicit bounded floor projection.
   Shield/pole half-phase failures were opposite quaternion covers, not their
   integer poses. Compatible signs preserve integer rotations and repair the
   intermediate path. Original constraints and floor threshold are unchanged.
   The same reopened equipped-scene test now passes all385 sampled poses;
   this does not certify continuous contacts or general self-collision.
9. A prop-center displacement check missed continued Bullet pole rotation:
   final40-frame matrix steps reach0.0341 even though center steps stay below1mm.
   The raw cache and earlier saved scene are retained. Explicitly holding the
   actual pole pose153 through193 makes the final display stationary; this
   does not claim natural convergence. The reopened production check now also
   measures every visible evaluated surface throughout that final hold.
10. Close Cycles views exposed a raised final cape despite the numeric floor
    pass. A distributed0.16 goal supported the free garment against gravity,
    while the first free row also lacked body collisions. Its scene,
    raw/processed caches, recipe and displayed media are
    preserved as rejected. The new solve keeps only the15 sewn roots pinned;
    free cape vertices have zero goal, with collisions enabled outside those
    roots. Original model/materials remain protected. This is a visual failure,
    not author acceptance. Same-camera final close probes now show the cape
    folded against the body. Both changed settings are recorded; their individual
    contributions were not isolated. The source scene has active9.81m/s² gravity,
    confirmed in gravity_audit.json. Full action review remains separate.

Native logs stay in the private log folder; failed assets/caches and the first
scene are kept in the R68 scratch trial archive. No original source or installed
asset was overwritten. Failure review was a single-agent self-audit by Sol,
not an independent reviewer. Source provenance, native construction, saved
scene, reopened geometry and decoded full media are separate stages. Keep the
issue and author verdict pending until the full corrected candidate is reviewed.
