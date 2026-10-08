# Lord rear cloth / smoothness R9 — 2026-10-08

Author report: claymation-like motion and bunching at the rear attachment.
This is a continuation of U-LORD-02/03, not a new approved animation.

**Result: no verified cloak correction.** This directory records diagnosis,
rejected native prototypes and complete60fps WIP review transport. None changes
the approved action/source authority, sprite build or installed game.

## Frozen reference and scope

Use H21's editable native setup, SHA256
`cf823136367662c5a65e686d23a2ccc2d91b5392e4e70eab10495b12d6154ac4`.
Preserve approved R6B body/head, proposed R7 outfit, source actions, original
fists, weapon and every non-cape material/mesh. No game/export/install.

Native Cloth runs on the continuous mantle and lower cape. Review replay is
the exact raw solver output, with 2 mm thickness. No post-solve projection,
filtering, noise or interpolation invented to hide errors.

## Diagnosis

`diagnose_rear.py` measures the actual H21 pattern and raw 60 fps samples.
The pattern has no zero-area triangles, inconsistent edge orientation or
nonmanifold edges. This does **not** certify its moving fit or collision set.
During the attack a free cloth vertex moves 144.386 mm in one native frame;
ordinary edges exceed twenty times their rest length. Those are real cloth
problems, not solely GIF quantization. The old GIF transports only every
second native frame, with alternating 30/40 ms delays; use constant 60 fps
video for the next review. Do not claim that video encoding repairs motion.

`inspect_patch_and_body.py` marks six rear-neck bridge faces cyan in five
views. Free vertices 456–458 connect the two shoulder panels at the nape,
where previous full-action surveys found incompatibility with the helmet.
Inspecting protected-mesh timing also finds fast body/weapon travel during
the strike. Displacement alone is not proof of a broken body animation.

## Rejected collision-response comparison

`rerun_cloth.py` and `clamp_profile.json` change only native object/self
impulse thresholds to 0.1 / 0.05. Blender 4.4's implementation discards
oversized impulses; it does not scale them down. Keep contact checks.
Full native comparison completed in `cloth_repair_r9/clamp_only`:
maximum step **188.098 mm**, versus H21 **144.386 mm**; sampled frame170
contacts **949**, versus H21 **738**. Reject; do not adopt these settings.
Source: https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/collision.cc

## Rear-neck opening prototype

`rear_neck_opening.py`, `rerun_cloth_notch.py`, `neck_opening_profile.json`.
Before simulation remove only six highlighted faces 398–403 and their three
orphan free vertices 456–458. All 46 pin goals remain unchanged. Retained
UVs/material indices/smooth flags/team attributes and target shape-key
coordinates are copied by original vertex ID. An explicit ID attribute
records the mapping. The nominal total mass remains 2.006 kg, rather than
changing because there are three fewer vertices. Native collision thresholds
return to the original zero values. Input source body is not edited.

First construction attempt failed because replacing mesh data clears vertex
group definitions. It never saved a candidate. The corrected helper restores
the exact group names before restoring weights. Preserve the failure folder;
the actual simulation uses a fresh `neck_opening_v2` directory.

## Review gates before any adoption

1. Complete native windup, strike and recovery; compare jumps/rest strain.
2. Reopen and verify source geometry/UVs/weights/materials/images/rest rig
   and original action channels, body/weapon trajectory and raw replay.
3. Check actual displayed cloth surfaces, including thickness, against all
   original protected surfaces through the full action, not just pins or
   simplified collision supports.
4. Inspect all five views, neckline/shoulders, sweep/lift, recovery and color.
5. Show the author constant 60 fps complete-action video. Only author review
   can approve visual motion. Source action endpoints need not be a physical
   cloth loop; do not manufacture one by smoothing solver samples.

## Completed rejected comparisons

The rear-neck opening completed, but frame170 still has545 sampled contacts
and the maximum native step is146.115mm. Freeing the four outer shoulders
as well gives495 contacts at170 and118.169mm maximum step. It also increases
late cape lift. Neither is an accepted fit or complete visual correction.
The historical H7 survey already measured only11–19mm shoulder/chest relative
travel; do not describe large anchor travel as an established root cause.

Releasing the37 later-added neckline constraints, keeping the original9
shoulder/clasp/back targets and H21's20 corrected starting vertices, completes
but fails:756 contacts at170 and177.647mm maximum step. This differs from H17
by the corrected starting pattern, but does not justify adopting fewer pins.

The1.5x whole-action duration experiment uses a coherent new source sampling
clock and a fresh simulation. It also regenerates source-based envelopes;
their numerical topology can differ, so it is not strictly an isolated
collision-input comparison. It reached340/390, then the900-second headless
limit stopped the owned Blender process. No complete raw replay or candidate.
Do not call this a failed complete-action visual review or a working retime.

Rigid all-motion sleeve envelopes fail attachment clearance. Splitting by
original dominant skinning bone improves that fit, but still fails near the
left clasp. Deforming split hulls fail actual source enclosure/convexity;
the left clavicle part also has nonadjacent contacts. No proxy replacements
from these probes were adopted. The first split-deforming probe failed on a
planar patch; its successor explicitly checks that patch against the existing
torso, rather than inventing a thickness or omitting the coverage requirement.

## Confirmed numerical defect in the rigid collision supports

`audit_actual_proxy_orientation.py` and `inspect_proxy_slivers.py` inspect
actual evaluated triangle order, without absolute-winding or normal flipping.
At120 the torso support has3272 triangles,16 inward centroid-facing triangles,
minimum area8.419e-13m². The faceplate has578 triangles,5 inward-facing triangles,
minimum area2.889e-11m². Signed whole volumes remain positive. This is not a
globally reversed hull. Small or folded faces need separate inspection.

The clearance helper uses absolute solid-angle winding for containment and
reorients individual plane normals for its auxiliary plane test. That is
appropriate for containment, but **does not prove native Collision receives
outward, well-conditioned normals**. Maintain separate tests for topology,
containment, native winding/triangle area, source enclosure and motion.
Correcting this defect is justified; its causal contribution to cape jumps
remains a hypothesis until the fresh full-action simulation and review pass.

### Qhull conditioning candidate

`clean_rigid_collision_hulls_qhull.py` / `qhull_condition.py` rebuild only the
two private rigid hulls on0.5mm torso /0.25mm faceplate coordinate grids. Use
SciPy1.16.3 in `D:/CodexArtBackups/lord-varangian/cloth_repair_r9/math_dependencies`,
installed with `pip --target ... --no-deps`; the existing Python environment
and game are unchanged. Qhull's binary hash and input hash are recorded per
generated hull. No random joggle. See the primary API:
https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.ConvexHull.html

Blender's hull construction attempts were refused by the1mm enclosure guard
or degenerate-triangle guard; retained in separate failed folders. The first
Qhull attempt conditioned the torso successfully but refused unused inherited
helmet groups. The corrected helper preserves those group definitions and
nearest source weights; no Armature or Mask modifier acts on these rigid copies.

New hulls must be closed/outward and have nondegenerate triangles; preserve
all old envelope points within1mm and the exact rigid target motion within
1micrometer. Recompute the full actual-surface/pin/contact and preserved-body
checks. All visible source geometry, original H21 cloak,46 pins, physical
parameters, body/weapon trajectory, textures and original actions are retained.
This is an input collider repair, never a correction to simulated cloth output.

Constant60fps baseline videos are in Downloads:
`Lord_Right_R9_Before_Native60_front.mp4` / `_rear.mp4`. They are complete H21
source motion rendered at every native sample; they are not a new fixed cloak.

## Completed conditioning / elastic-neck review

The conditioned rigid supports pass their scoped checks: torso583 vertices /
1162 triangles and faceplate234 /464; outward winding, nondegenerate triangles,
old-envelope excess at most0.2881mm, rigid motion fit within0.0675micrometers.
All46 attachment goals clear the audited closed supports by12mm through181
poses. These are input checks, not proof of a convincing cape.

The complete fresh native solve **still fails**:497 raw intersection pairs
at170, maximum native cloth step160.429mm. The reopened361-sample check retains
all original meshes/UVs/weights/materials/images/rest rig/action channels,
body and weapon error0, raw replay error0.1265micrometers. Actual2mm displayed
cloth has1189 intersection pairs at170; `all_display_samples_clear` is false.

The elastic-neck comparison keeps9 original hard anchors and makes37 later
neck targets native goal springs at0.95 weight (Blender uses the fourth power,
not a linear goal). It is isolated on original H21, not the conditioned hulls.
It also **fails**:657 raw pairs at170, maximum step188.811mm,98 large single
frame reversals under the declared diagnostic (baseline68). Reopened361-sample
preservation passes but displayed contact check fails. Five diagnostic views
show rear-neck creasing and excessive recovery lift. No adoption.

Source for native goal weights:
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc

The five conditioned-hull views contain every native frame120–300. Both complete
MP4s decode as181 frames at60fps; first/middle/final frames match dimensions and
have mean absolute RGB transport error below6/255. This verifies review transport,
not cloth quality. All five views reviewed at ten phases through recovery: collar
gathering remains visible, especially in rear/right views, with late cape lift.

Downloads: `Lord_Right_R9_ConditionedHull_WIP_front.mp4` and `_rear.mp4`.
These are clearly WIP. No source authority change, sprite export, deployment,
or author approval. Keep U-LORD-02/03 open.

## Regional shoulder fabric experiment

Measured worst20x stretch edges are predominantly in the459-vertex shoulder
mantle. `rerun_reinforced_mantle.py` tests native structural/shear resistance
100 in that region, fading across four lower rows; base15 and bending0.5 remain
elsewhere. Uses the already conditioned setup with a frozen hash and saves its
effective recipe before simulation. Attachment/rest geometry/approved motion,
collisions/self-collisions/wind/colors and exact raw output remain unchanged.
This is a hypothesis test, not a verified physical garment or a promised fix.
Review the complete saved action and actual surfaces before considering adoption.

The regional solve completed: candidate SHA256
`343813144a300df3a92e88d9d3a76aca027de2ac567eb9fabdbe947d87ee1c87`.
Raw intersections at170 fall from497 to154, but this is **not a correction**:
shoulder maximum strain20.951x (conditioned baseline17.729x), maximum native
step147.192mm,115 large-frame reversal observations (baseline49). Lower cloth
settings are unchanged; its physically coupled response changes naturally.
These derivatives are diagnostic, not an independent universal rejection
criterion; actual cape/armor intersections already prevent adoption.

Reopened361-sample review completes: all original assets/action channels/rest
rig preserved, body/weapon error0; actual displayed cloth still intersects
armor,308 pairs at170 and645 at160. The first two rendered views show lifted
collar ridges and excessive recovery cape lift. **Self-review rejected**; there
is no independent review or author approval.

Final evidence: all five views rendered at every native frame120–300 and
visually inspected at ten phases. Front/quarter/right and left/rear complete
videos are `C:/Users/danjo/Downloads/Lord_Right_R9_ShoulderFabric_WIP_front.mp4`
and `_rear.mp4`. Both decode as181 frames /60fps; first/middle/final frames
match input dimensions with mean absolute RGB transport error below6/255.
Replay/source preservation is exact within0.1265micrometers; displayed contacts
still fail. No motion filtering, output projection or invented frames.

Status: rejected WIP evidence complete; **the requested cloak correction is
unfinished**. No approved fix, sprites or deployment. Do not report selective
frame170 improvement as a
resolved rear attachment or smooth complete action. This round has not fixed
the author's complaint. The collar/shoulder construction and moving contact
problem remain unresolved; repeating these coefficient/pin trials is not a
demonstrated solution. Preserve every failed artifact rather than replacing
the approved source or smoothing the raw solver samples to hide the failures.

## Why the hem climbs — causal investigation

Author asks why the cloak races up the back and appears caught. A read-only
rigid fit of all46 native hard attachment samples separates body movement from
free fabric movement. `trace_hem_rise.py` verifies the attachment remains rigid
within1micrometer at every181 review sample. In the rejected regional candidate,
the hem rises a mean0.503m relative to that attachment; one edge point rises0.831m.
Thus this is not a rear anchor being animated upward. Intersections and severe
upper-fabric stretching occur earlier in the lift. That is a measured sequence,
not a direct force/energy attribution or proof of which contact traps the fabric.

`rerun_windoff_cause.py` / `windoff_cause_profile.json` control just native field
strength2→0 on the identical frozen regional-fabric setup. Includes settling
without wind; pins/rest geometry/body/action/contacts/coefficients/clock remain
unchanged. No correction or source promotion. Complete raw solve, rise trace,
strain/contact comparison and phase views are required before attributing the
late lift to wind or collision recovery. Do not state the current hypothesis
(collision/stretch recoil amplified by wind, gathering at the fixed collar)
as a proven force-level explanation.

### Completed zero-wind control

The control completes all300 native steps; protected body/weapon error0 at181
review frames. Source input SHA256
`6dfd41467f1175c4d15d7e3b5a5396925f55eb8e860646bdb1c82e88ae86086b`;
candidate SHA256
`ef37ed331b8b8eeab52a75313eded6cbc801e1995f8dcf9886abe6230afc28ad`.
Only field strength2→0 changes, including the settling phase. All original
collision/self-collision settings and body trajectory remain active.

| Diagnostic | Wind2 | Wind0 |
|---|---:|---:|
| Peak mean hem rise relative to hard attachment |0.5030m|0.3042m|
| Peak individual hem rise |0.8311m|0.6937m|
| Peak shoulder edge strain, rest edges over5mm |20.951x|18.739x|
| Raw surface intersection pairs at170 |154|254|
| Largest per-frame cloth displacement |0.1472m|0.1845m|

The no-wind candidate is also faulty. Wind is **not required** for the climb or
large cloth steps; in this comparison it increases peak mean lift. Do not call
the difference a linear share of force/energy: the coupled solve is nonlinear
and its wind-free settling shape differs. Hard attachment points follow the
same rigid torso motion within1micrometer throughout both actions.

Five diagnostic views rendered at120/160/170/180/300; rear300 and quarter170
inspected. Rear collar folds persist with no wind. Raw contacts are absent at
300, so a literal final-frame snag on an armor surface is **not demonstrated**.
The pinned neckline and folded free fabric can produce the caught appearance.
Collision recovery/elastic recoil remains the leading mechanism hypothesis,
supported by penetration/stretch preceding lift. The initiating collider or
constraint has not yet been isolated; no direct solver force/energy trace.
This answers the wind/anchor questions but does not solve the garment.

`windoff_cause/hem_rise_audit.json`, `native_fabric_audit.json`, `report.json`
and diagnostic views retain the measurement coverage. No complete5view movie
or reopened361-sample audit for this causal control; no promotion/export/install.
