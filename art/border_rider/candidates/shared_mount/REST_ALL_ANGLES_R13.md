# Border Rider R13: resting loop from eight angles

Request: "Much better. Can you show me him in his resting animation from all angles".
R12 quiver appearance accepted for continuation. This review uses the exact
R12 assembly at `1fa89be`: same rider, fingers/grips, forearms, padded materials,
original Warrior texture maps, shared horse, shaped saddle and fitted quiver.
Only cameras and preview outputs change. The shield remains hidden as it was
in R12; shield fitting is still pending. No game install or sprite export.

`rest_all_angles_r13.py` rebuilds the assembly from frozen R12 inputs, asserts
the same quiver geometry report and rider material signatures, and checks all
protected mesh fingerprints at the end. Additional imported local Python helpers
are snapshotted for this run and verified separately from prior provenance.

Eight camera azimuths: front, front-right, right, back-right, back, back-left,
left, front-left. Fixed 30-degree elevation and 3.9 m orthographic framing retain
the whole rider, horse and carried spear. Cycles, sprite-config lighting and red
team tint, 16 samples, 448-pixel square renders. The distinct 24 phases in the
existing 71-entry resting table are rendered from all eight cameras: 192 images.
GIFs replay that exact table at 150 ms per entry (10.65 s), including its hold
and reversal. Timing is based on the carrier recipe, not a new live-game trace.
Unused source phases 25–32 are not rendered in this playback review.

Each angle has a separate 448-pixel GIF; a smaller synchronized 4 x 2 GIF shows
all eight together. Static sheets of phases 1, 8, 16, 24 support inspection.
The compositor uses a fixed palette and verifies each GIF's total duration.
These are real rendered frames, with no generated art or motion smoothing.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/rest_all_angles_r13.py -Tag border_rest_all_angles_r13
python art/border_rider/candidates/shared_mount/compose_rest_all_angles_r13.py
```

Outputs: `art/border_rider/review/rest_all_angles_r13/`. Review pending.
This presents the current procedural mounted idle; it does not certify its
anatomy. R12 quiver contacts were sampled separately across 32 phases; this
camera-only round adds no new continuous collision or joint-limit audit.
Inherited R11 hidden saddle fit contacts remain for later refinement.

## Completed review package

192/192 frames rendered; preserved source/mesh/material checks passed. All
eight individual clips and the synchronized overview decode to 10,650 ms.
The overview is 1.34 MB at 1024 x 568; individual clips are 0.33–0.54 MB at
448 x 484 including labels. All original transparent renders have at least
40 pixels of alpha-bounds margin, so no carried spear or horse is cropped.
Initial framing and the actual GIF at 5.5/9 seconds were inspected across all
eight directions. No pose correction is inferred from this camera-only request;
the current idle and its entry/recovery are presented for the author's review.
