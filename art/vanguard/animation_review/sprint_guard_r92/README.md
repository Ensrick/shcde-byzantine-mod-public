# Vanguard sprint R92: torso lift and steadier guarded shield

Author correction: "He's leaning down too much. Arm swing is good, but the shield arm should be more still/guarded."

Source is the frozen complete R91 sprint, not a fresh donor replacement. Its human-authored underlying reference is Quaternius UAL1 `Sprint_Loop` (CC0); the original full clip audition remains in the R91 case. The donor is unarmed, so it does not certify shield placement.

The new action counterpitches the upper-body chain 16 degrees at `spine_01`, leaving pelvis/leg motion unchanged. The left upper arm, elbow, forearm and original hand are fitted together. Shield carry retains only 20% of chest-yaw variation around its prior mean orientation. The wrist and original closed fingers remain aligned with the preserved grip. Every right/sword-arm local transform is preserved from the author-liked R91 swing. Timing stays one complete 40/60-second sprint loop.

Reproduction, from repository root (all Blender jobs headless):

1. Run `build.py` with the exact R91 source scene recorded in the manifest, using the existing `victory_dig_r70/run.ps1` runner. The runner name is historical; R70 animation is not a source.
2. On the saved R92 scene, run `finish_all.py`: prop/floor clearance, scoped motion preservation, equipped weighted contact and loop checks, pants contact, exact authored-data/native-rig preservation.
3. Run `render.py` on the same saved scene, then `compose.py` with the bundled Python/Pillow runtime. Four complete 20-frame views are rendered at 30 fps.
4. Inspect all 12 phase sheets before running `record_media.py` and `finalize.py`. Decode GIF frames and durations as part of composition. These checks do not claim real-time playback or native game timing.

`setup_review.py` was the one-time helper initializer; it refuses to overwrite existing helpers. Do not rerun it. `source_capture.json` captures the exact R91 source action for independent scoped checks. Keep source scenes immutable.

Actual measurements and reviewed previews are in the manifest and adjacent reports. Surface sampling does not certify continuous collision or universal anatomical validity. The author approved this complete sprint preview: "That's good. Next animation"; exact scene/commit evidence is in `approval.json`. R90 walking and all earlier actions remain unchanged; no native-rig migration, sprite export or game installation in this round.

Saved-scene measurements: trunk forward pitch changed from 40.09–47.02° to 24.09–31.02°. Shield/forearm rotational excursion changed from 47.31° to 9.46°. Across 129 samples, protected local-transform error is under 1.8e-7 and pelvis/leg world-matrix error under 7.8e-7. The independent 81-pose equipped checks found no tested surface crossings; sword/shield minimum floor clearances are 0.272/0.158 model world units. Authored geometry (84 meshes), materials (87), images (44) and original native rig (70 bones) match exactly.

Repeatable lesson: preserve the saved full action before changing carry. Separate torso counterpitch from local sword swing, and damp shield yaw around its prior mean rather than letting full chest rotation swing the equipment. Fit the upper arm, elbow and hand together; never slide the weapon or modify the fist to compensate. Recheck sampled contacts after lifting the torso because a preserved local arm motion still changes its world path. These are measured choices for this sprint, not universal run or joint-limit parameters.
