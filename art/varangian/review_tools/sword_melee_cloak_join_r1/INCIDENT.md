# Split cloak in melee death, October 9

Author: "Looks like the cloak is cut into two pieces" on the game-angle melee
R1 clip. FAILED 3D appearance review; no installation or live-game test involved.
The approval of R5 body/fall motion and R25 fitted climbing remains scoped and
protected. Melee R1 is not approved by those earlier verdicts.

Failed preview scene SHA-256:
`a1741d2fd682adb82573cee92e033be5b9265d02ae08fea633c1ac1d97d285b1`.
All original native scene, full frames, manifests, logs and media remain in
`review/sword_remaining_overnight_r1/melee`. The new batch's R1
`failed_evidence_inventory.json` records file hashes before correction.

Observed native cause: visible frozen cloth uses two separate objects, a
1491-vertex shoulder wrap and 779-vertex cape. Each was simulated independently
in `sword_disease_r5/cloth.py`; their top/back boundaries have no shared vertices,
faces or sewing constraints. During the fall, the back panel separates visibly
from the wrap. Native diagnostic selection at frames0 and54 makes both panels
readable. Fixed boundary correspondence has a maximum292mm displacement across
the full163-frame bank; correspondence distances alone are not a penetration
or exact visible-gap measurement. Earlier checks preserved assets/actions and
reviewed cloth motion but lacked a garment continuity requirement.

| Requirement | Evidence/acceptance |
|---|---|
| One visibly continuous cloak throughout the fall | Shared boundary edges in new garment; full native game/quarter/side pixel review; author verdict pending |
| Preserve approved fall, sword release, shield and fingers | All original native action curves and source asset/rig/texture snapshots unchanged |
| Preserve red material, helmet, shield, equipment, blood | Original material graphs and source assets unchanged; complete color views |
| Avoid new upper-seam body/gear/floor clipping | Actual reopened displayed shell reports; inherited contacts disclosed separately |
| Preserve failed source and current climb | New owned revision folder; no original scene overwrite |
| No game changes | Preview-only; no runtime/export/install/desktop activity |

Superseded R2 candidate method was an artist-fitted frozen cloth replay. The wrap's original
samples remain exact. A shared boundary replaces the independent cape top;
the adjustment transitions over six upper-cape rows, and the remaining cape is
resampled from the original frozen native simulation. This is **not** a new
physically coupled cloth solve. Lower cape resampling, changed upper shape,
actual contacts and appearance need their own checks, not a claim based on
the source's approval. Maximum changed seam displacement is recorded.

Baseline RED: disconnected garment objects and the visible open join reproduced
at frame54; source geometry and colored selection archived. R1 builder then
failed on a missing source UV layer before producing a candidate; failed helper,
logs and hashes preserved in `r1/failures/build_missing_source_uv`. The repair
honors absent UVs; original sources remain unchanged. Follow-up revisions must
retain each failed native/check/render result before further repair.

Self-audit by Sol, no independent reviewer. No integer-frame triangle test proves
subframe collision, full containment, penetration depth, cloth self-contact or
naturalness. Native clips and the author's verdict remain required. Issue stays
open until the corrected preview is accepted; game acceptance remains separate.

## Coupled-cloth continuation

R2's joined fitted display produced167 upper-cape/torso-BG contact rows, no floor
issues. Twenty-seven diagnosis stills were rendered, but the runner exited1
after a missing Blender `--` delimiter made `proof` look like a blend filename.
Actual render receipt/stills and CLI failure remain separately recorded.
Original full mesh/material/rig/action/decoded-image preservation passed.
R3/R4/R5/R6 local projection trials stopped without saving new scenes:100mm
uniform chest-back bound at frame4;100mm radial bound at5;180mm radial bound
at7;100mm actual triangle-normal bound at0. Increased displacement did not
solve the garment construction. Logs, code and limits are preserved per trial.
The post-bake projection route is abandoned, not promoted.

The causal source contact probe at0,5,54 distinguishes the defect: original
cape/torso and cape/BG contacts are zero at all three samples, while original
wrap/torso has97/104/90 actual shell triangle pairs. Therefore the new cape
contacts were introduced by the fitted join; they cannot be waived as inherited.
This limited probe does not establish complete original wrap contact coverage.

R7 starts a fresh native coupled simulation with loose sewing edges, shared
cloth object, original neckline support, and actual animated body/gear/floor
colliders. Approved body/shield/release/blood actions stay untouched; cloth
motion is intentionally new. A displayed zipper is added to the simulated
boundaries after freezing. Its contact and winding checks are independent of
solver completion. R8 corrects the zipper's winding while retaining all native
solved point arrays bitwise; its helper is prepared but unvalidated until run.
No new full-clip quality or author approval is claimed by this continuation.

## Frozen replay and initialization audit

R8's mesh reconstruction copied all native solved positions and the action but
omitted the Blender KEY action slot. Actual saved-scene evaluation, unlike the
array comparison, showed replay errors of1.103m at24 and1.709m at54; the cloak
stayed above the fallen body. `r8/failures/frozen_action_slot_lost` preserves
the exact failed helper/logs, slot audit and receipt. R7's raw native samples
follow the original rig; attachment probes ruled out the suspected chest-bone
failure. R9 restores the actual KEY slot; all163 native samples and eight
facings at four phases replay within1um. Its only new upper/seam contact row
is the unsewn initial frame:194 torso/seam pairs. Failure receipt and helper
copies are under `r9/failures/initial_seam_not_settled`.

R10 starts the coupled solver twenty standing frames before the action. Source
standing bone matrices are unchanged; negative frames are excluded from the
final0..162 clip. Native actual frame0 has zero upper/seam/floor contact rows;
the maximum sewing-edge gap is about1cm rather than R9's15.1cm. The solver's
negative-frame speed did not prove warm-up was ignored: actual initial geometry
and contacts establish the changed state. Correct KEY binding and winding are
present before save. Original body/shield/release/blood/finger actions remain
unchanged. R11 is a separate initial-shape fitting alternative, not the selected
R10 native physics. Full R10 contact, preservation and visual coverage are
recorded separately in REVIEW.md and hash-pinned local receipts. Author review
remains pending, no unit/game acceptance or deployment is inferred.
