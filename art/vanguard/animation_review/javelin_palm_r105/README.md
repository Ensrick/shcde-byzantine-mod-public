# R105 — spare javelin palm fit

**Author approved 2026-10-07:** "Ok, good, fixed it then. Next?"
`approval.json` records the exact scene and displayed corrected grip/relaxed
idle scope. R106 carries the spare translations into the original walk/sprint
and independently rechecks them. These are 3D reviews, not native installation.

Author: "Still seems like the point at which he holds the javelns has changed,
one isn't even in his hand. Was it always messed up?"

R104 is rejected. Its original source R85 also shows a spare outside the curled
fingers. Its preserved object-origin transform does not establish actual grip:
each spare mesh has its own lateral shaft offset. This correction measures the
shaft's real centre line at its leather grip section, accounting for that offset,
before rigid fitting. `shaft_inventory.json` identifies the actual material slots
and ring centres; material index 2 is leather, not wood.

Scope: translate only the two spare javelin mounts in their original hand frame.
Preserve the R104 whole-body idle, arm, wrist, fingers, forearm shield mount,
shaft angles, third javelin, geometry, UVs, weights, materials and appearance.
No joint posing, mesh deformation or finger manipulation. Save a separate scene.

Audit R85, approved R101 walk, R102 sprint, and rejected R104 in their real actions.
Numbers relative to a finger-bone average are diagnostic, not grasp certification.
Inspect the real hand from unobstructed close-up angles, then review the complete
idle and saved intermediate poses before showing a correction as review-ready.
No sprite export, deployment, desktop control or game launch.

The frame-one audit finds actual shaft-axis distances of about 42.4 / 42.2 mm
from the unchanged finger-bone average in R85, R101, R102 and R104. Their object
origin distances are 12.7 mm. That proves the inherited measurement mismatch;
it does not establish how far the shaft is from the actual palm surface.

`build.py` places the two actual axes 17 mm either side of that diagnostic centre.
The separation direction is perpendicular to both original shaft axes, keeping
the pair separated below the fist without changing the retained splay. Shaft
mounts translate about 51.9 mm each; arm, wrist, fingers and shield are unchanged.
The author accepted this original-hand fit in the verdict recorded above.

Reproduce with `../victory_dig_r70/run.ps1` headlessly: run `audit.py`, then
`inventory.py` on R104; run `build.py` on R104 to a fresh `BYZANTINE_ART_WORK`
workspace. Run `verify.py` independently, and `grip_review.py` on both R104
(`baseline`) and R105 (`corrected`). Diagnostic unoccluded/top views hide only
the shield at render time; the saved model retains it. Camera, palm focus,
lighting and pose are identical between the two versions.

Use `render.py` on the saved R105 for all four complete views; `compose.py`
checks all 78 decoded GIF phases and the 6.5-second duration. Run
`make_overviews.py`, inspect every phase, then `record_review.py
--all-phase-sheets-inspected`. Native rig migration, eight-facing sprite export
and deployment remain undone.

Process correction: an attachment needs an anatomical channel AND a physical
weapon landmark. Record both in the posed hand frame. Resolve the mesh's real
centre line from a named, nonempty cylindrical region rather than assuming its
object origin is centred. Keep source preservation, grip placement, equipment
clearance and author review as separate checks. Zero collisions with grasping
hands exempt cannot establish that anything is held.

R106 reapplies the corrected spare mounts to equipped walk and sprint as
separate local corrections and rechecks their complete loops. Approved motion
is preserved; the original R101/R102 source scenes still contain the defect.
