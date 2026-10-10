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

Candidate method is an artist-fitted frozen cloth replay. The wrap's original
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
