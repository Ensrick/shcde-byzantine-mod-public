# Lord native-fist restoration — R8, 2026-10-02

The author requested the original default fists, without finger deformation.
The original Quaternius curled hands were still intact. R12's open Nordwar
glove shells covered them and the original hands were hidden. This was a glove
replacement error, not a need to invent new finger rotations.

Current static review: `aligned/Lord_R8_Closed_Fist_Grip.blend`, SHA256
`7c53d430828521041c81312f7d297670f856e8a294773bf0a8eead2360ad7951`.
Original R43 model and R4 muted mace-gold checkpoints are preserved. No desktop,
game, sprite export or animation deployment occurred. Author accepted the
restored-fist appearance ("Oh finally, ok"), then requested a lower carry.
The source scene/recipes remain frozen; see `../carry_r9/README.md` for that
separate correction. Equipment seating and complete motion remain unapproved.

## Correction

- Expose the untouched native fists and mask only the open distal donor glove
  shells. Retain their textured leather cuffs/straps.
- Keep all finger local poses, original bind frames, mesh coordinates, UVs and
  materials unchanged. Each side's 1018 fully hand/digit-weighted vertices
  preserves its source shape under the rigid hand transform. The mixed wrist
  transition is inspected separately; it is not claimed as a rigid fist.
- Fit both arms through source-calibrated shoulder/elbow/forearm/wrist controls.
  The positive elbow hinge, no stretch, locked axial wrist and actual body
  guard profile remain enforced. Forearm pronation is separate from wrist bend.
- Seat the original fists by moving the unmodified mace 40mm toward the body
  and sliding the upper hand 100mm down its shaft, retaining 500mm hand spacing.
  The head, haft geometry, scale, tilt and muted gold material remain unchanged.

The right controller's local shoulder box differs from the left because its
source frame differs. Both have the same actual body-relative restrictions;
local Euler components are not anatomical angles. See `CONTRACT.md`.

## Checked evidence and limits

`aligned/verification.json` comes from a fresh Blender process. It checks native
fist geometry (less than 0.001mm error), unchanged original finger transforms,
83 raw mesh/UV/weight fingerprints against the prepared neutral scene, all
original material graphs/action keys, guarded native limb drivers, actual shaft
contacts and wrist clearance. Preparation verifies conserved forearm weights
and neutral skin identity. Both arms pass the unchanged actual body profile:
left/right wrist deflection 7.04/4.54 degrees, positive elbow flexion
81.39/95.58 degrees, elbows 175/153mm below shoulders.

Every digit now has a nearby shaft surface; the shaft is 92/98mm away from the
wrist axis. The report retains signed surface-distance diagnostics, including
finger/haft overlap. They are not an intersection-free or medical certificate.
Actual Cycles front, side, quarter and both-hand views in `aligned/frames/`
must be reviewed. The grip, cuff/armor fit and static pose remain unapproved.
No full motion, animation transition, cloth or game-facing check is claimed.

The contact audit is deliberately limited: a nearby shaft surface does not
prove zero penetration. The actual shaft sections are up to 48–62mm across;
closed source fingertips overlap it. The recorded signed-distance values must
not be described as a clipping-free fit. Finger edits are explicitly forbidden
by this request; any later shaft-size/grip polish needs a separate review.

## Failed cases and lessons

1. `Lord_R8_Restored_Native_Fists.blend` restores visibility only. Its old R5/R7
   shaft is about 87 degrees across the native knuckle row, missing ring/pinky.
   It is a negative grip case, not the current candidate.
2. `aligned/Lord_R8_Fist_Alignment_Probe.blend` preserved the fist shape but
   seated the shaft against the fingers' backs. A ray search found the SOLID
   palm and mislabeled it as a hollow channel. Thumb contacts and close-up
   renders rejected it. Never infer empty grip space from radial hits alone:
   test signed occupancy against the actual native mesh.
3. Native MCP heads are staggered. Their diagonal is a landmark, not the shaft
   axis. Separate the actual across-palm channel from that diagonal, record both
   and verify all digits. Do not mislabel a shell PCA axis as native anatomy.
4. Old open-glove targets failed the restored-hand body's guard profile. Move
   the prop/grip target instead of loosening the actual anatomical restrictions.
5. A >90%-hand selection includes wrist-transition skin. Rigid fist checks use
   >99.99%-hand/digit vertices, with the original raw geometry and ALL finger
   transforms independently frozen. An old mixed-wrist check failed at 0.326mm;
   it was not evidence of fingers changing shape.

The root visibility-only verification made with diagnostic bypasses is labeled
as such. Neither it nor the intermediate aligned probe is a passing grip proof.

## Reproduce the current candidate headlessly

Use the pinned neutral scene plus `aligned/channel_calibration.json`,
`aligned/fit.json` and the two isolated controller modules. Files in
`aligned/manifest.json` identify the exact scripts. Commands run from repo root:

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/fists_r8/aligned/Lord_R8_Native_Fist_Neutral.blend -Script art/lord/animation_review/fists_r8/build_aligned.py -Mode build -Tag lord-r8-build
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/fists_r8/aligned/Lord_R8_Closed_Fist_Grip.blend -Script art/lord/animation_review/fists_r8/verify_aligned.py -Mode verify -Tag lord-r8-verify
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/fists_r8/aligned/Lord_R8_Closed_Fist_Grip.blend -Script art/lord/animation_review/fists_r8/render_aligned.py -Mode all -Tag lord-r8-render
```

Rendering uses fixed Hoplite lights, Cycles 16 samples, Standard/None and red
team tint on actual 3D materials. Images are unpainted Blender output. Candidate
regeneration produces a new file hash: refresh the receipt and review images.

For a full reconstruction from immutable R7, run root `build.py` on the R7 scene
to restore visibility, `prepare_alignment.py` on that output to prepare neutral
controls/weight transfer, `calibrate_channel.py` on the prepared neutral, then
`fit_alignment.py` with the bundled NumPy Python. Inspect its exit code before
building; a failed fit writes diagnostics but must not trigger a stale-fit build.
`build_aligned.py`, verification and rendering follow only after fitting passes.
Controller generation now retains the isolated right controller bounds.
