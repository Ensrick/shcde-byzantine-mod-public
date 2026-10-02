# Border Rider R33 - relaxed idle and selected stance

**2026-10-01 correction:** the author requests a straighter seated torso/head.
R33's "already upright" claim below is superseded by the measured separate
[R34 posture correction](UPRIGHT_SELECTED_R34.md). R33 remains unchanged as the
before checkpoint; neither selected candidate is author-approved or installed.

2026-10-01. Author wants separate relaxed and alert/selected stances, observes
that enemies in auto-attack range should trigger shooting, and expects the alert
stance mainly on selection. Use a static selected stance for the first review,
with the approved relaxed fidget as unselected idle. Author review pending;
no runtime/atlas installation in this modeling round.

## Two appearances

Unselected at rest: retain the R28 (`e07c610`) relaxed mounted animation with
R29 team-cloth regions, R31 (`ccec177`) rear saddle connections and the reviewed
R32 (`539c7a8`) thicker reins. Do not replace or retime this accepted idle.

Selected at rest: attentive upright mounted neutral with the bow held higher.
The first candidate changes only the left lower-arm chain: close the calibrated
elbow hinge 26 degrees, carrying the rigid wrist/fist and the original bow socket.
Other body bones, horse pose and all geometry/materials remain untouched. The
existing relaxed neutral is already upright; no torso twist or head fidget is
added. No arrow is nocked or bow drawn merely because the unit is selected.
`selected_stance_r33.py` exposes this bounded control separately from the rest
clip, rather than overwriting the approved neutral or finger channels.

## Checks and review

The original fist core is checked against its independently captured source.
Original wrist/finger local transforms, bone lengths, chain connections, other
bone world matrices and bow-to-hand socket are protected. Elbow flexion and
unchanged wrist/forearm angle are recorded. Actual bow/string checks cover
horse, outfit, saddle, quiver, spear and non-grip hand contacts; forearm/body,
seat and rein/neck geometry checks run in both static poses.

Forty-two original geometry/topology/weight/UV fingerprints are compared after
returning to the same relaxed neutral. The display outfit is procedurally
re-draped with each pose; a posed display-mesh mismatch against another pose is
not proof of source loss. Do not omit the garment: reset the pose and compare
its full fingerprint. No assembled private source scene is saved/distributed.

Actual Cycles review uses the existing sprite lighting: four matched close
angles and all eight static facings for both poses. No new loop is needed for
this static selected candidate. These are static checks, not an approved
selection transition, human joint solver or complete action set. Existing R32
rest-loop evidence remains applicable to the unchanged unselected animation.

Completed static run: palm 99.46 mm higher; elbow internal angle 98.09 degrees,
with unchanged 33.37-degree metacarpal/forearm proxy (not a wrist-flexion measure).
Source fist difference .66 micrometres in the selected pose. Tested bow/string
non-grip and forearm/body contacts remain zero; neck/rein intersections zero.
Matched close views and every turnaround tile were visually inspected. The
raised bow and bent elbow visibly distinguish selection without a new draw pose.

## Runtime evidence and later wiring

The measured [Horse Archer carrier](../../../hoplite/CARRIER_HORSE_ARCHER.md)
has one native idle: state 1, slots 1200-1455, in eight facings. State 0 chooses
idle when no target is found; standing shots use state 4 and separate horse/rider
blocks. The carrier document does not establish a distinct selected idle.
`runtime/preview/src/SpriteSwap.cs` currently exact-tags Border Riders and
chooses their horse coats, but does not switch a selected stance. These are
local code/research findings; no game was launched or live trigger trace run.

After appearance approval and unit export, implement **visual routing**, not a
new AI state. Use the existing selection list pattern in
`runtime/units/src/AuraRing.cs` (`numSelectedChimps`, `selectedChimps`) and validate
the exact live Border Rider tag/global ID, as the current renderer already does.

- Idle + selected: static selected frame matching the current facing.
- Idle + unselected: the approved relaxed loop and its native timing.
- Shooting, melee, moving or death: the existing action, regardless of selection.
- Enemy acquisition remains the carrier's native logic. Selection must not
  change range, damage, firing cadence, auto-targeting or native unit state.
- Both horse and rider layers must switch together; retain coat assignment,
  owner tint, layer sorting, occlusion and exact identity checks. Ordinary Arab
  Horse Archers must keep their own art and behavior.
- Refresh both layers on selection changes even if the native frame number has
  not changed. Do not leave a stale selected pose after deselection/save load.
- Keep editor placement ghosts explicit and separate from selection logic.

A separate eight-facing selected art set alongside the current exact-tag route
can preserve the native idle slots. Slot allocation, mask/layer packing and
runtime tests remain implementation work, not functionality supplied by this
candidate. A selection transition is deferred until requested/reviewed.

## Reproduce

Run `render_selected_stance_r33.py` through the existing headless runner with
the uniform-scale source blend. Then use Pillow script
`compose_selected_stance_r33.py`. Outputs:
`art/border_rider/review/selected_stance_r33/`. Source hashes and actual check
results are in `selected_stance_r33_receipt.json`. No game/desktop automation.
