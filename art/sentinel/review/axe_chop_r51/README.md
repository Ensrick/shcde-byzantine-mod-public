# R51 Sentinel axe chop: 3D-APPROVED 2026-10-05

Author: "axe chop is good, what's next?" Receipt: [approval.json](approval.json).

Resumes the Sentinel from Codex's [hand-off](../../HANDOFF_TO_CLAUDE_2026-10-05.md)
(6f547b51). The author's last direction: "Axes don't stab. Let's see your attempt at
an axe swing." R50 (UAL2 `Sword_Regular_B` deep lunge) failed its fit and is kept as
evidence in [../axe_swing_r50/](../axe_swing_r50/); R51 replaces its approach.

## What R51 is

The author already approved a one-handed overhead cut with a shield on the Vanguard:
`Vanguard_Mild_Elbow_Extension_Cut_R53`, "That'll do" (2026-10-02, R53 README).
Body from Quaternius UAL2 `OverhandThrow`, arm from UAL2 `TreeChopping_Loop` (CC0).
An overhead chop is the natural axe stroke and matches the combat guide's
"one-handed axe + shield: compact chop" row, so R51 puts that approved motion on the
Sentinel instead of adapting a new donor.

- **Transfer.** Vanguard R53 and the Sentinel use `Shared_Humanoid_CC0_Rig` with identical
  rest bones (all 65 bones, max difference 0.0 m) and uniform height parents (scale 1.0
  in both scenes). R53's local pose matrices are therefore applied 1:1, resampled at 65
  even times over its 49 frames (1.6 s, unchanged). `extract_r53.py` -> `r53_motion.json`.
- **Fists.** The scene's stored original fists (`a.MOUNT['basis']`), never R53's.
- **Axe.** R53's sword line in the hand equals the Sentinel's axe grip socket exactly
  (same shared grip), so the haft follows the approved wrist path. Only the bit's roll
  about the haft was chosen: -86 deg, the roll whose bit best leads the downstroke
  (keys 24-40, peak bit speed 5.3 m/s). The bit cannot follow the part of the motion
  that runs along the haft line itself; `fit_report.json` records both angles.
- **Shield.** The round team-colour shield on the left forearm, facing where R53's kite
  faces (measured in forearm space), centred 17 cm from the elbow, its back 1 cm off the
  largest padded-sleeve reach over the cut (11.1 cm from the forearm axis).
- **Floor.** One constant 4.5 mm body lift; the lowest boot sole stays 1.0-2.2 mm above
  the floor at every key.
- **Right arm eased off the cuirass.** The Sentinel's quilted cuirass is bulkier than
  the Vanguard's scale armour. The plain transfer put the right forearm and elbow into
  it at guard and follow-through (746-1,299 checker pairs per key; approved Sentinel
  idle and walk score 0). Fix: abduct the arm 1-14 deg about the chest's forward axis
  and swing the elbow 32 deg out about the shoulder-wrist line, as a smooth looped
  profile; the hand keeps its world orientation so the axe stays parallel to the
  approved path (hand moved at most about 8 cm). Plain transfer kept as
  `fitted_transfer.json`; search evidence in `swivel_grid.json`, `grid2.json`.

Calibration: the approved Vanguard R53 itself has 520-1,072 raw arm/torso triangle
crossings per frame under the same raw method (`r53_calibration.json`), so the
checker here is stricter than what the author accepted on the Vanguard.

## Checks run (actual coverage)

| Check | Result |
|---|---|
| Native build | `Sentinel_Axe_Chop_R51` added to the R48 checkpoint; all 192 earlier actions, meshes, materials, rest rig and mounts preserved (`preservation.json`) |
| Fresh reopen, 65 keys | pose error 8e-7, original fingers 1e-6, scale/length exact, loop 1e-6, largest key step 9.9 deg (`saved_scene_audit.json`) |
| Saved action, 129 samples | see `audit.json` |
| Axe vs body/shield/quiver | 0 at every fitted key |
| Shield vs body/quiver (no exemption) | 0 at every fitted key |
| Right wrist bend | up to 32 deg (plain transfer already reaches 30) |

Known residual contacts (fitted keys, `corr_contacts.json`): 10-85 checker pairs per
key. Raised arm at the armpit/shoulder seam (cuirass 35-40 pairs, keys 12-14 and
26-29), upper arm brushing the mail helmet skirt at the top of the raise (39, key 20),
underarm skin on the hidden body mesh at guard (15-33). Not continuous collision,
cloth, every leg/skirt contact or game acceptance.

Not done: sprite mapping, export, install, game test. No workbench `case.json` was
created (the motion source is an approved scene, not a registry clip).

## Media (D:/CodexArtReviews/sentinel_axe_chop_r51/)

`sentinel_axe_chop_r51.gif` (front + right), one GIF per view (front, right, left,
rear, quarter, game), `sentinel_vs_vanguard_r51.gif`, decoded sheets in `out/`.

## Reproduce (headless, from this folder)

```
blender -b -t 2 <R53 scene> --python-exit-code 1 --python extract_r53.py
blender -b -t 2 --python-exit-code 1 --python r51.py -- fit
blender -b -t 2 --python-exit-code 1 --python r51.py -- check
blender -b -t 2 --python-exit-code 1 --python r51.py -- grid2
blender -b -t 2 --python-exit-code 1 --python r51.py -- correct
blender -b -t 2 --python-exit-code 1 --python r51.py -- check_corr
blender -b -t 2 --python-exit-code 1 --python r51.py -- build
blender -b -t 2 --python-exit-code 1 --python r51.py -- fresh
blender -b -t 2 --python-exit-code 1 --python r51.py -- audit
blender -b -t 2 --python-exit-code 1 --python r51.py -- clips
py -3 compose.py
```

`correct` reads `fitted_transfer.json` when present, so it is safe to rerun.
`locate.py`, `depth.py` and `calibrate_r53.py` are diagnostics; `depth.py`'s
nearest-surface sign test misfires on open shells (depths cluster at its 8 cm search
radius), so its output is not evidence.
