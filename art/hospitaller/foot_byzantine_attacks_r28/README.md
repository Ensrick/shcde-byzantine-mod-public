# Byzantine Sword-Action Transfer R28

## Request And Boundary

2026-10-15 author: "No good, if we're using the same rig, maybe we can port
animations other models are using. I can't recall, but between the Byzantine
units with swords, we might have some good animations".

The displayed R27 chop is author-rejected. Preserve its diagnostic scene
`6639c2da86cd2d5ce9cdf8fddb25486d6961004c352e6c0ad1a618f6a73ad102`,
media and failed cloth records unchanged. This is a new source-motion audition,
not another cloth bake or a runtime correction. No game installation was made
for either R27 or R28; no game log evidence is implied.

## Sources

- Current equipped Hospitaller: R23 `alert_m/inspection_frozen.blend`, SHA256
  `1f7692b15fe2bc9f49f6755587a0bfce6f2c3b782eed5555b75da47d1ebd2f7b`.
  Use frame121; preserve R11 grip/equipment and R16 materials. R23 is a fitted
  ready basis, not blanket approval of the alert action.
- Varangian sword/shield overhead R4: SHA256
  `707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045`,
  action `Varangian_R4_Deep_Overhead_Backswing`, frames25..73/30fps.
  Exact source approval: 2026-10-07, "Great! Next?", review commit `f4a9da28`.
  Approved original side and quarter whole-action sheets inspected this turn.
- Varangian sword/shield horizontal R7: SHA256
  `f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520`,
  approved 2026-10-07, "Excellent! Next?", commit `d61722fe`. Complete quarter
  sheet inspected; reserved as a second donor, not transferred in this pass.
- Vanguard thrust R49: SHA256
  `93d809bbd42bdb12c41681e17e035a3742ddc550b3cf03110cb7eeff855c6de5`.
  Approved source thrust shape; shorter pauses remain a separate integration
  requirement. Source approval does not reverse failed R138 game integration.
  Human-authored body reference: Quaternius CC0 UAL1 `Punch_Cross`, original
  source `69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
  Both complete side and quarter source phase sheets inspected this turn.

The overhead is an existing locally adapted action, not untouched human capture
or anatomical ground truth. Its documented chain is Varangian R4 -> Vanguard
R53 (`59b5ea6f...`) -> Quaternius CC0 UAL2 `TreeChopping_Loop` arm reference and
`OverhandThrow` body coordination. UAL2 file SHA256
`8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8`.
The author's request selects local Byzantine motions for evaluation; their old
approvals do not approve this new port. No donor geometry, sword or materials
are copied; the Varangian sword's existing release/licence issue remains there.

## Measured Compatibility

Read-only saved inventories show donor `Shared_Humanoid_CC0_Rig`:65 bones,
target `Templar`:78 bones. Names, rest matrices, joint angles and proportions
differ. Both face -Y in the recorded world frame. Native arm length ratio is
measured separately from leg ratio; no direct action assignment or pelvis-height
scale is used. Original wrists/fingers and rigid weapon/shield sockets stay fixed.

## Retained Failures

Derived evidence root:
`D:/SHCDE_Art_Review/hospitaller-foot-byzantine-r28-20261015`.

- A, relative arm-plane transfer: rejects frame133/source33, upper axial twist
  76.392 degrees against unchanged75-degree limit. Saved failed pose/scene.
- Read-only absolute-plane comparison also exceeds the existing limit (157.384
  degrees maximum). It is not promoted as an alternative.
- B, full rigid hand-orientation fit: saved `4b88a58f...`, no sampled equipped
  contacts and preserved art, but half-frame speed fails33.833 degrees; hand-path
  projection reaches0.96662 scene units. Candidate and15 diagnostic poses from
  three production-material views retained. Root-relative hand anchoring does
  not adequately account for the different initial guard; not accepted.
- C preflight failed before motion: a wildcard-imported helper path shadowed the
  local script directory. Repaired the local path after imports; no scene saved
  or cloth bake ran. C2 tests shoulder-relative source reach and analytic blade-axis/shaft-roll
  candidates within the same native bounds. Original wrist and physical mounts
  remain fixed. C2 rejects frame142.75/source39.5: no candidate satisfies the
  original native bounds and step limit. No completed action or cloth bake.
  Stop this overhead donor's fitting rather than weakening the guard. D tests
  the approved Vanguard R49 compact thrust as a separate donor/action.
- D also rejects at160.25 (source27.1667; its retained rejection JSON labels the
  internal25-based coordinate51.1667). The analytic blade-axis candidate set
  is too restrictive for this equipped native arm; not promoted. E uses the
  existing native full-hand-frame fitter with shoulder-relative source reach,
  positional priority and a stricter6-degree quarter-key continuity bound.
  Its new local wrapper changes no R27 source file or native anatomy limit.
  A separate24-frame native guard connector is explicit, not claimed as donor
  source motion. Final source coordinates in E's samples are correctly offset.

## Acceptance Matrix

| Requirement | Gate |
|---|---|
| Complete donor preparation, cut and recovery | Actual sampled source frames25..73; no isolated peak pose |
| Protected appearance/rig | Saved mesh/UV/weights/material/image/rest signatures and native limits |
| Coupled native arms/grip | Original hand/fingers, fixed lengths, native signed hinge/axial guards, saved sockets |
| Source body and support | Source body deltas, native leg solve to scaled donor foot paths; actual soles checked separately |
| No arm snap/contact shortcut | Reopened fractional motion, actual forearm/torso and equipped triangle surfaces |
| Reviewable port | Complete fixed-camera Cycles/native RGB motion and recovery, not a first GIF frame |
| Cloth and game | Not part of the body audition; fresh cloth and author verdict required before promotion |

All action-bank joins, other shields, physical cloth, export, native timing and
game acceptance remain open. R26 accepted-for-now run and other actions untouched.

## Current Body Audition E

Saved scene `5dd53a91bc68e08d7ecf181fcb9a259a43126adec21d7dca045e6f144f68122e`.
Reopened193 half-poses: original visible body/gear mesh positions, topology, UVs,
weights, material graphs, images, rest skeleton and joint limits unchanged;
zero scoped equipped/forearm-torso triangle crossings; largest half-frame joint
step11.909925 degrees, mount matrix error3.8147e-6, moving ankle-target
error1.06651e-5 and exact shared-ready return. This does not certify universal
anatomy, full containment, all cloth or continuous-time contact.

Actual sole minima: right0.0113333, left-0.0013043 scene units, within a stated
0.005 below-ground review tolerance. The left sole does not have a zero-ground
error. Source hand path is NOT reproduced closely: maximum projection1.19194,
mean0.49204 scene units. This is a substantially shortened/adapted arm path,
not an exact transferred performance or a completed fidelity correction.

Inspected all49 native RGB phases in six chronological sheets, plus five
three-angle arm diagnostics with shield and cloth hidden. Body preparation,
step, turn, thrust and complete return read in the views. The equipped shield
occludes some left-arm phases; diagnostics expose them. Core source windup
holds and shorter reach remain review concerns. Image-sheet inspection is not
full-speed playback or independent review. `checkpoint.json` binds all evidence.

The15fps native RGB GIF has49 samples, including the complete return connector;
no frozen/static cloth is passed off as new simulation. Author verdict pending.
Source cut transfers and the complete action bank remain OPEN. No fresh cloth,
sprite export, game writes or desktop interaction took place.

Reproduce the body candidate with `port_overhead.py --reference <donor_thrust.json>
--method shoulder --out <new-owned-folder>` using headless Blender5.2 and
`--python-exit-code 1`. `run_review.ps1` performs the reopened audit and initial
25-phase media. The dense render uses the same renderer with frames121..217
every2 frames, followed by `media.py --grid --bare-motion --animate` and the
existing `whole_action_sheets.py`. Use `render_body.py --unobstructed` for the
separate diagnostic. These are owned D-drive derived outputs, not Downloads.

The shared `test_motion_gate.py` standalone runner passes its real retained R27
bad-receipt case and finite/boundary/asset/contact negative fixtures. An initial
`unittest discover` invocation collected zero tests and was NOT a test pass;
the file is an argparse standalone runner. New R28 proof is the reopened actual
scene audit/checkpoint, not a claim that those old fixtures certify this port.

The Blender calls preceding D did not set `--python-exit-code`; Blender returned
process0 even for Python failures. Actual exception output/missing completion
receipt determines failure. Subsequent entry points must set that flag and bind
the saved candidate SHA to the successful completion receipt, not trust exit0.
