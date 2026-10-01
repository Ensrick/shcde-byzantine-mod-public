# Border Rider R14: string toward the inner forearm

**Rejected by the author (2026-10-01): "it's turned the wrong way".**
The title and direction interpretation below record the failed attempt, not a
correct facing. The torso-directed proxy did not identify the author's intended
inner forearm. Do not promote its clearance checks into direction approval.
Use [R15 opposite-direction proofs](BOW_REVERSE_R15.md) for the next review.

Author: "point the bow inward a little bit" so "the bowstring is near his
forearm", clarified as **inner forearm**.

Baseline: R13 (`1457135`), exact R12 body/kit and original hand poses. The
quiver's appearance was accepted for continuation. Resting motion and shield
fitting remain under review. This round permits only the bow's rigid roll around
the existing round grip and the dependent string/rein orientation. Hand, wrist,
elbow, shoulder, fingers, all rider motion, equipment geometry, textures,
materials, saddle and quiver are protected. No game deployment.

Verified bow frame from the prepared Recurve Bow model by formidabelt: grip
centre at local origin, +Z along the handle, string on -Y. `adjust` postmultiplies
the existing bow matrix with a local-Z rotation, preserving grip centre and
long axis. The separate string is parented to the bow and follows automatically.
Reins use their original bit/hand anchors; their two 12 mm grip-side offsets
follow the new bow roll. No joint or finger editing and no mesh changes.

Direction probe: project a forearm point onto the plane normal to the handle.
The proxy is 65% from elbow toward wrist and shifted 35 mm toward the torso,
perpendicular to the forearm. This is a **direction proxy**, not a calibrated
anatomical surface or a clearance guarantee. Also test the actual evaluated
string, bow, outfit, hands, horse and equipment meshes.

The baseline string faces 98.6 degrees away from that inner-forearm direction;
a +65 degree roll reduces it to 33.6 degrees and the string/proxy separation
from about 229 to 88 mm. +70 and larger rolls brought the lower bow into tack
and/or the string through the sleeve. +65 is a measured candidate, not an
approved artistic angle. Probe phases 1, 12 and 24 clear those meshes; the full
32-phase comparison follows before loop review. Preserve the rejected probes
in the review log, and do not force exact alignment by quietly moving the arm.

Hand contact is reported explicitly. Wood/palm intersections are expected for
the enclosed grip, but contacts outside a 60 mm grip-centred region are tested
separately and must be zero. The string is tested against all visible hands
without that exclusion. Triangle overlap counts do not rule out containment
or establish continuous clearance.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/bow_inward_r14.py -Tag border_bow_inward_r14_proof
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/bow_inward_r14.py -ScriptArgs all -Tag border_bow_inward_r14_all
python art/border_rider/candidates/shared_mount/compose_bow_inward_r14.py
```

Outputs: `art/border_rider/review/bow_inward_r14/`. Matched front, true left,
front-left and back-left stills precede new resting playback. Current author
review pending; no sprite export/install. Existing hidden saddle fit issues,
shield fitting and shooting/gait transitions remain separate work.

Process refinement: name and verify a bow's string side separately from its
handle axis and grip centre. A correct palm grip alone does not establish the
requested weapon facing. Attachment-only corrections should roll the rigid
weapon first; never reopen accepted wrist/finger poses just to aim its string.

## Proof result

All 32 existing idle phases checked. Bow and string have zero triangle
intersection pairs with the evaluated outfit, horse, saddle/tack, quiver and
slung spear. The string has zero pairs with visible hands; bow/hand contact
has up to 149 pairs, all within the 60 mm grip-centred region, with zero pairs
outside it. That region labels expected grip contact, not an independently
validated hand-enclosure test. Grip centre and longitudinal handle axis stay
fixed. Every pose is the original pose object; no joint matrix was edited.
Protected mesh fingerprints, material graphs and frozen input hashes match.
Inspected matched front/true-side and four-angle stills before loop rendering.
Author review is pending; these counts do not certify continuous clearance.

The updated resting playback has 192 rendered frames (24 played poses x eight
directions), using the original 71-entry/150 ms table: 10.65 seconds. All nine
GIFs decode to that duration; the overview is 1.32 MB. All 192 transparent
frames retain at least 40 pixels of framing margin. Four-angle close-ups and
eight-direction phase 16/24 sheets were inspected. The R13 clips remain intact
as the before checkpoint. R14's folder now records the rejected bow facing;
it must not be treated as the approved current orientation.
