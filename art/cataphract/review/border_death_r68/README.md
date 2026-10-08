# R68 — Border Rider ordinary death on the Cataphract

**Historical review update,2026-10-08:** spear REVISE (spins around its grounded
butt). Author says the rest of the animation seems fine. Preserve this native
scene/media as failure evidence; spear-only correction and exact feedback are in
[R69](../lance_drop_r69/README.md). The original proposal and checks below are
historical, not approval of the spear drop.

PROPOSED; author review pending. One current steel/Black/round-floral/lance
assembly, not all equipment variants. No sprite export, runtime changes,
installation, game launch or desktop control.

The full R56 Border Rider horse/rider fall is the motion donor; its R114 cape
death review was approved on 2026-10-06. The horse uses the human-authored
Quaternius Death clip; the rider fall is the existing local Bullet adaptation,
not a human-authored mocap clip. Source approval does not approve this retarget.
`source_inventory.json` records exact native inputs and all 113 donor phases.
`source_death_complete.jpg` shows the inspected complete donor and corpse hold.
Existing model/texture/animation attribution remains in
[CREDITS.md](../../../../CREDITS.md); the copied horse appearance and the
Quaternius animation donor have separate provenance and licences.

Recipient appearance is the exact R43 steel/darker-Black assembly used for the
approved R66/R67 lance reviews. The original 3.3 m lance, 1.375 m palm station,
fists, skeleton binds, native right-arm controls and material nodes are protected.
The ordinary fall ends at frame73; the source hold extends to113, followed by
two more seconds for garment settling/review, ending193 at40fps.

## Action adaptation

The donor's late humeral axial spin cannot fit the existing Cataphract profile.
The adapted native right arm follows elbow/wrist targets with a neutral wrist;
limits are not widened or muted. Same-tool regression measures all half phases
on the two rejected full-rotation fits and the current endpoint fit. This is
an adaptation, not exact source rotations or universal anatomy certification.
The fitted keys are closer than their interpolated intermediate phases;
`arm_regression.json` retains both measurements, including the 71.9 mm largest
intermediate wrist deviation from the donor's rapid fall path.

The left arm blends from the approved mounted offset into the complete donor
fall, rather than carrying a riding offset into a horizontal corpse. Original
finger bases remain fixed. The shield follows the actual falling forearm.
Root floor fitting includes the equipped body and shield. Horse root travel
must move `Horse_Turntable`, which parents the mesh and rig together.

The actual Cataphract lance releases after14 and receives a fresh Bullet drop,
with animated horse/rider and ground colliders. It is not a scaled short donor
pole. Raw Bullet rotation remains active late in the hold, despite small center
travel. The display explicitly freezes its actual frame153 pose through193,
alongside the settled garments. `lance_hold.json` records this; no natural prop
convergence is claimed. A native donor blood pool grows at49..73 beneath the fallen rider.

## Garments and final hold

Heavy armor uses native Blender Cloth on the **visible masked sheets**:
591 front vertices, 2162 hind vertices. UVs/material indices survive extraction;
hidden horse anatomy must not become cloth. The top is fastened, lower parts
have the inherited0.35 distributed goal, nominal7.5kg per panel, bending80,
no wind/no noise, actual horse and floor collisions. Native cape and plume
receive their own one-shot solve with armor, rider, horse, shield, helmet and
floor colliders,90 stationary lead-in frames,193 action/hold samples.

Raw native solves retain jitter during the stationary hold. `settle.py` explicitly
filters in the moving anchor frame (five binomial passes), retains exact sewn
roots and blends to the mean final native pose over113..153.153..193 is a fixed
corpse garment pose. This is a **processed display**, not an unmodified physical
trajectory or a naturally converged solve. Raw caches remain separate.
Largest total processed changes are55.9/55.1mm armor,
282.5mm cape,79.1mm plume. Bounded free-vertex floor projection prevents
the processed sheets from going below the floor: maximum additional corrections
are36.2mm hind armor; the corrected cape needs no floor projection.
Sewn roots remain unchanged. The cape has no distributed free-vertex goal:
only the15 sewn roots are pinned. The earlier0.16 goal held the corpse cape
raised like a flag and was rejected after close review.
`display_processing.json` records total displacement and the floor step separately;
the floor step is included in the total, not an additional summed deviation.
Leather edges are rebound to the final
processed armor, not to an earlier hidden/unsmoothed driver.

Object quaternion keys use compatible signs between successive samples.
This preserves every integer-frame rotation while avoiding long-path or
near-zero quaternion interpolation. `quaternion_compatibility.json` records
the changed covers. Original constraints remain live. The final scene is
checked at all193 integer and192 half phases, including shield and pole.

## Reproduction and review boundaries

Run `reproduce.ps1` headlessly, one owned Blender job at a time. It builds the
body, drops the lance, solves armor, solves cape/plume, processes the corpse
hold and freezes a standalone native scene. `review.py check` opens that scene
fresh; `review.py probe` produces sparse diagnostic views; `render_complete.py`
produces every other actual phase at20fps for the complete review. Use `compose.py`
with installed Python3 and Pillow to make GIFs and decoded timestamp sheets.
`arm_regression.py` replays identical endpoint diagnostics on the preserved fits.

Large private native files/caches live under the configured Cataphract scratch
root on D:, `border_death_r68`. Source scenes are hash-checked and never saved.
Reproduction requires the local native donor/recipient assets named in
`source_inventory.json`; a scripts-only checkout does not contain every ignored
source asset. The individual final stages were executed and checked; the wrapper
was not rerun end-to-end after the final cape correction.
The standalone final file is `Cataphract_Ordinary_Death_R68_Preview.blend`;
`scene_receipt.json` binds its hash, raw and processed caches and scope.
The native final scene, not a script's numeric pass, is the render input.

Fresh checks cover193 integer and192 half phases: visible evaluated geometry
against the ground, original finger bases, native right-arm constraints, all
non-root local joint offsets/scales, rest binds, original non-cloth mesh/UV/
weight signatures/materials, pre-release grip and held body. These do not
certify continuous contacts, whole-skin anatomy/self-collision, every shield,
gilding, coat, mace loadout, carrier timing or in-game acceptance. The complete
multi-angle render must be reviewed before export; U-CAT-02 remains open.

Full review contains97 frames per angle over4.85s at20fps. Identical held
geometry153..193 uses the rendered pose153 between endpoints. The final
zero-goal cape changes the whole action, so all pre-hold phases are rendered
fresh from the corrected saved scene. Wide views use6 Cycles samples, close
views12; original production lighting/materials are unchanged. No motion is synthesized
by image editing. `render_arm_diagnostics.py` renders unobstructed native arm
chains with shield/cloak hidden only in those diagnostic images.

`render_prefix_review.py` and `render_reuse.json` belong to the rejected raised
cape trial, whose reused phases had equal equipped geometry and pixel-identical
phases1/73. They are historical diagnostics, not the final render route.
Use `render_complete.py` for a fresh reproduction; no rejected scene is needed.
