# Straight-Ahead Thrust R31

2026-10-15, X-ORDERS-03. Author on R30: "That's not right, but it's workable keep
the stab straighter, he's moving his arm out to the side while stabbing, rather
than direction it in front of him". This is a scoped correction request, not
blanket motion approval or permission to alter the existing grip.

## Failure And Contract

Preserved R30 native SHA:
`7800d7a6e3a2237432783759e25be43da9af3db8d963f4a5882e800abfdb15e7`.
Original scene, source action, receipts and media are unchanged. No installed
version changed, so no game/session-log collection or relaunch was needed.

R30's blade-direction test missed lateral hand travel. Its actual saved hand
moves from x=-0.796 at137 to x=-1.432 at153 despite forward blade alignment.
Those are observed native positions, not a hypothesis about a physics fault.
The correction separately measures hand and actual tip travel. Passing contacts
and blade aim alone did not satisfy the requested straight thrust.

| Requirement | Acceptance boundary |
|---|---|
| Straighter forward hand drive | Compare the real R30/R31 saved hand path over141..165; retain forward Y/Z motion |
| Existing grip unchanged | Raw wrist/fingers and original sword-to-hand attachment stay fixed |
| Body movement retained | Only RightArm/RightForeArm rotations change; verify all other saved raw controls |
| No anatomical bypass | Native rest skeleton, lengths, guard, raw forearm constraints and bounds unchanged |
| No clipping shortcut | Actual saved equipment and upper/forearm-torso surfaces checked separately |
| Complete action | Preserve preparation, step, recovery and2.4-second timing; whole native multi-angle review |
| Not a release | Source-ready joins, known ankle gate, cloth/full bank/variants/export/game remain open |

## Method

This corrects the existing source-informed action; it does not replace it with a
new donor. Provenance remains Icon R94/R61, locally adapted from human-authored
Quaternius CC0 Punch_Cross. It is not untouched fencing mocap or proof of natural
motion. Exact source records are in ../icon_thrust_r29/README.md and R30.

The target lateral lane is the original R30 hand X at141. Smooth correction ramps
over133..141, is full over141..165, and releases165..181. Original forward Y,
height Z, blade aim, raw wrist/fingers and all other body controls are preserved.
This world-X lane uses the established front camera/world-negative-Y forward
frame; it is not a universal actor-coordinate convention.

The solver intersects two planes with the unit sphere to find at most two exact
forearm directions. One plane is fixed-length shoulder/hand reach; the other
keeps the unchanged blade/forearm angle. Two measured local axes recover the
forearm orientation; the original calibrated hinge supplies the upper arm.
Each branch must pass the unchanged full native guard. Branch choice minimizes
actual previous-control rotation, not an endpoint-error search or arbitrary FK
blend. An unreachable target or native-limit failure stops the candidate.

Read-only37-phase probes at full/.75/.5/.25 correction all pass their scoped
native checks. Full correction is selected, not a silent fallback. Probe poses
do not establish contacts, continuous motion or author acceptance. Original
upper-arm twist stays below46.02 degrees and forearm twist below65.42 in that
probe, within the existing75/70 bounds; no native profile was widened.

## Evidence

The builder records exact target/actual hand points, anatomy, branch and native
step for every quarter key. audit_path.py independently reopens R30 and R31,
measures both actual hand and blade-tip lateral travel, and checks protected raw
body controls and the retained blade direction. This actual R30 path is the RED
baseline for the new straight-hand criterion, not a synthetic fixture.

Use headless Blender5.2 with `--python-exit-code 1`; build.py --probe is read-only
and `build.py --strength 1` creates a separate candidate. The unchanged R29 equipped audit and R30 actual
axis/upper-arm audit apply too. A successful path/axis report must not suppress
the known ankle-target failure or promote the action without visual review.

Current native/result/media hashes and complete-review coverage are recorded in
checkpoint.json after all saved-scene checks and artifact readbacks. No cloth
bake, remount, sprite, runtime/install/game/desktop or Downloads changes.

## Actual Saved Path

Candidate SHA `0246d8caa566e9d775b00688922d5e774255a2b7c24f49387272d5f5038326e5`:
`D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_c/inspection_precloth.blend`.
Full-strength292 keyed poses, source timing/preparation/step/recovery retained.

The independent audit reopens original R30 and saved R31,145 half-poses each.
In core141..165 (49 poses), hand lateral range falls from0.585780859 to5.96046e-7
scene units. Forward travel141..157 remains1.2198073 (difference below2e-7).
Protected raw body difference is0; only the two intended arm controls differ.
Blade-axis vector difference from R30 is at most1.33846e-6, hand Y/Z difference
at most4.76837e-7. Grip remains unchanged.

**Actual blade tip is NOT perfectly straight:** lateral range drops from
0.999318600 to0.517610133 scene units, roughly48 percent less. The retained blade
aim varies, and the fixed hand-to-tip offset rotates with the forearm. A passing
hand-path contract does not turn this remaining tip arc into a straight blade
path or visual approval. It is explicitly measured and remains for author review.

The unchanged equipped gate still FAILS solely at inherited ankle target
2.087952e-5 versus2e-5. It has0 sampled equipment/forearm-torso contacts and0 asset
deficits; maximum half-frame step6.176134 degrees, mount error3.81470e-6, return
world error1.15857e-6. No threshold change or overall PASS. This remains a
body-only, non-exportable preview; new cloth, common-ready joins and game remain
open.

## Complete Review And Status

All37 chronological phases were opened from front, right, quarter, game, rear
and left, covering preparation, drive and recovery. Arm travel is brought inward;
source anticipation/contact holds remain unchanged. Forearm pronation is greater
to accommodate the original grip, and its visual comfort remains for author
review despite passing the existing local limits. The actual blade-tip arc above
is retained as an open finding. Shield occludes portions of the left arm; real
sampled contacts cover that geometry separately, not every possible deformation.

Reopened145 half-poses: actual upper-arm/torso intersections0 on both sides,
raw hands unchanged, blade-axis vector error1.06376e-6 against Icon source. All
original assets and native limits retained. The body-path check is not proof of
natural motion, continuous clearance, perfectly straight tip travel or approval.
This is a single-agent chronological sheet review, not full-speed playback or
independent review. No live cloth is presented as baked animation.

Native production Cycles/game RGB GIF:
`D:/SHCDE_Art_Review/hospitaller-icon-thrust-r29-20261015/body_c_proof/straight_thrust_bare.gif`.
37 frames,2.47 seconds including70ms duplicate endpoint; source motion2.4s.
All final frame/sheet/GIF hashes and encoded timing read back in checkpoint.py.
Python compilation and receipt validation succeed, not the overall equipped
gate or author approval. NOT EXPORTABLE; common-ready join, known ankle bound,
fresh cloth, remaining fits/bank/runtime/game acceptance still OPEN.

Repeatable lesson: weapon-axis alignment, hand trajectory and actual blade-tip
trajectory are three distinct observations. R30 passed the first but missed the
second; R31 improves the latter two, without converting a partial path result
into proof of complete motion quality.
