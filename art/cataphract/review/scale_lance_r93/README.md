# Full scale medium lance R93

Author: “Ok, let's see it”, following R92 steel/gold scale walk/canter approval.
One complete action, not a new attack. Approved R66 medium lance action keeps
100 native frames at40fps (2.5seconds), including windup, drive and recovery.
Underlying source: Quaternius UAL1 Punch_Cross CC0, documented Border Rider R127
mounted adaptation. This is not mounted motion capture. Current appearance is
R91 full original Nordwar scale body/boots, original Cataphract helmet at85%
with lowered seat, matching five horse scale surfaces and approved R90 cloak.
R92 accepted metal-only gilding recipe is retained without changing original
texture pixels, normal/roughness maps, leather, team cloth or geometry.

Protect original R66/R91/R92 source scenes and previous approvals. Only the two
left upper/forearm controls use R81's coupled corrected hinge. Original wrist,
fingers, palm socket, lance mount (41.67% from butt), other pose channels and horse
motion remain unchanged. R91's measured forearm-relative shield follows the
corrected chain with explicit bone-tail compensation. Existing grip/handle offset
remains documented; this is not a positive-contact correction.

Approved R66 PBD cape movement is transferred onto current cape topology/UVs/
material. Only15 sewn shoulder roots receive the static fit, with half-weight
next15;255 free vertices retain exact source dynamics. Approved R66 plume cache
follows the new helmet via measured2206vertex similarity, not object scale alone.
No fresh cloth solve or stiffness/amplitude change. A single primary native scene
per process captures current shoulder reference before importing appearance.

Reproduce headlessly from repo root, one owned hidden process at a time:

```powershell
& art/cataphract/review/scale_lance_r93/run.ps1 -Stage reference
& art/cataphract/review/scale_lance_r93/run.ps1 -Stage inventory
& art/cataphract/review/scale_lance_r93/run.ps1 -Stage build
& art/cataphract/review/scale_lance_r93/run.ps1 -Stage bind_guarded_sleeve
& art/cataphract/review/scale_lance_r93/run.ps1 -Stage check_render
& art/cataphract/review/scale_lance_r93/run.ps1 -Stage check_fractional
& art/cataphract/review/scale_lance_r93/run.ps1 -Stage close
py -3 art/cataphract/review/scale_lance_r93/compose.py
```

Existing candidate/log files refuse overwrite; preserve before a new revision.
Runner isolated preferences, Normal priority on one logical CPU, two renderer
threads, Cycles OptiX24samples and original Hoplite production light preset.
Native rig/control checks and original right-palm mount cover101integer phases;
cape/lance surface observations cover51two-frame phases. Finite samples and
triangle pairs do not prove continuous clearance/containment or universal anatomy.
Inheritance of approved source limitations remains explicit.

Status: **PROPOSED**, completed agent self-review, awaiting author verdict. Shown
scope: steel/gold, full scale outfit, medium lance, darkerBlack horse, white floral
small round shield. Other actions/loadouts, variant pool, sprites and game remain
separate. No game/desktop actions or install. Failure evidence in `INCIDENT.md`.

The original lance butt crossed the fuller scale sleeve atready/late recovery.
Root cause: the scale torso was imported after the native guarded forearm rig was
installed. It had `lowerarm_r` weights but none for the existing deforming
`CAT_R1_ARM_R_Twist`; the glove/lance rolled while the armor sleeve did not.
`bind_guarded_sleeve` applies the exact existing `controls.install` forearm-length
blend onthe imported sleeve:289selected vertices,84redistributed, original total
weight error2.98e-8. No coordinates/topology/UVs/materials/rig/pose/motion change.
Original fist/wrist/socket/lance-in-palm mount retained. Source model remains
untouched. The earlier forearm-roll pose probes were rejected and not saved;
do not rerun them as the correction.201integer/half phases must clear the listed
lance surfaces. This is a clothing bind correction, not new choreography.
The cape/tail contacts at84/86 are inherited unchanged from R66 and explicitly
measured against that original equipped cape; no tail-clearance claim.

Complete steel front-quarter, side/rear and gold front-quarter movies show the
full2.5second action. Every one of200native frames is retained in the decoded
video timelines. Twelve extra native shoulder/hand closeups cover ready, original
half-frame contact phase29.5 and delivery40, with front/true-side/quarter and
explicit unsaved shield/cape cutaways. No hand/finger geometry edits.
