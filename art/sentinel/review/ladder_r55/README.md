# Sentinel R55 ladder climb: 3D-APPROVED 2026-10-05

Author: "They only go up, and it looks good." Receipt: [approval.json](approval.json). No climb-down review is needed.
Author, later the same day: "Oh crap, I just realized his bow is on his back, and we can just hide it." The bow is hidden in the climb; the slung bow in these previews is not used.

Archer CLIMB block (888-983): 12 phases x 8 facings, 8 updates per phase (200 ms at 40 Hz),
1-12 for each rung going up, 12-1 going down.

## Correction 2026-10-05: the 30 deg lean

Author on the first R55: "This is not correct. The ladder is vertical. In-game this will
render wrong. It has to be tilted at an angle. There also will be no ladder in-game, be
aware it's for reference." The Vanguard's notes did document it (ladder_r93/README.md:
"A 30-degree rigid guide/body lean uses the shared ladder convention; a -20-degree head
counterpitch keeps his gaze up"). R94's rig hangs from `R93_Ladder_Lean`, and the first
export read its bones in the rig's own (leaned) frame, which removed the lean. The export
now uses the upright base frame (`Shared_Humanoid_Height`): lean measured 30.0 deg, transfer
test unchanged (0.07 mm). The ladder guide is review reference only; it is never part of
the sprites.

## Source and transfer

The Vanguard's approved climb `Vanguard_R94_Lower_Free_Left_Shoulder_Climb` ("Excellent!
What else do we need?", commit 0c3627a3; scene SHA-256 45e29d18...). One rung = frames
1-145 of its two-rung 60 fps loop, sampled every 12 frames (`extract_r94.py`).

R94 runs on the 66-bone review rig: the same 65 bones, lengths and parents as the
Sentinel's rig but a different rest pose. So the Sentinel's local channels are solved to
give each bone R94's rig-space matrix. **Tested on geometry**: driving the Sentinel to R94's
matrices reproduces R94's own deformed legs and feet within 0.07 mm at four phases
(`transfer_test.json`; the arms mesh differs in vertex count, so it was not compared).
Fingers come from R94 (its rung grips).

## Sentinel fitting

- **Kit stowed as in the look-2 climb:** the bow flat across the round shield on his back,
  upper tip over his right shoulder, string above and to his left; quiver at the right hip.
  The 75% belt axe is not shown (its position is still open).
- **Right elbow swung out** about the shoulder-wrist line (hand fixed on its rung) to clear
  the bulkier cuirass: 17-40 deg per phase, smoothed over the rung. Plain transfer kept
  as `fitted_transfer.json`.

## Checks (`contacts.json`, all 12 phases)

| | Result |
|---|---|
| Bow, string | 0 at every phase |
| Arm/body checker | 0-2 pairs (plain transfer up to 422) |
| Quiver | its own strap (attachment, 116) at every phase; **touches the shield rim 18-22 pairs at phases 5, 9, 10, 11**. Not moved: the strap is a deforming mesh, so shifting the quiver would pull it off its strap |
| Hands and feet on the ladder | grip and step contact, reported not judged |

All 12 phases inspected in rear, side, left and rear-three-quarter views.
Not done: native scene save, sprite export, install, game test. The rung height step
between loops is the game's job (the unit moves up one rung per cycle).

## Reproduce (headless)

```
blender -b -t 2 <R94 scene> --python-exit-code 1 --python extract_r94.py
blender -b -t 2 --python-exit-code 1 --python r55.py -- test
blender -b -t 2 --python-exit-code 1 --python r55.py -- fit
blender -b -t 2 --python-exit-code 1 --python r55.py -- ease
blender -b -t 2 --python-exit-code 1 --python r55.py -- check
blender -b -t 2 --python-exit-code 1 --python r55.py -- clips
py -3 compose.py
```
