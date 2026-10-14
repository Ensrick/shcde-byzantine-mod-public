# R40 inspection arm material

Completed material candidate: `build_r2/Lord_R40_Inspection_Arm_Gold.blend`, SHA
`dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06`.
Local work root: `D:/CodexArtWork/Lord_Inspection_Cape_R40/arm_gold`.
The root reviewed the matched stills and cleared this as the technical source for
fresh cape physics. Author approval remains pending the complete caped clip.

The original four donor maps are present, packed and correctly color-spaced. The
old arm gold was brighter and less warm than the chest finish. One private copy,
`Lord_R40_Arm_Scale_Worn_Gold`, changes only six `Lord_R30_Scale_*` slot0 entries:

- Existing metal-masked albedo multiplier: `(2.8,1.7,.47)` to `(1.8,1.25,.16)`.
- Roughness: `clamp(original_roughness + .14 * original_metallic, 0, 1)`.

Original albedo detail, metal mask, normal and roughness maps/UVs remain. The
source shader is retained for rollback. All geometry, weights, rig, constraints,
fists, paired mace hold, original actions and active inspection clock are exact.
Native saved reopening passed. The original 571-phase motion proof is retained
through this material-only change; those poses were not simulated again here.

Reproduce under an explicitly granted headless Blender4.4 slot:

```text
blender --factory-startup --background <original 38ba9e8d... scene>
  --threads 2 --python-exit-code 1 --python <this directory>/build_gold_v2.py --
  --freeze <work root>/BUILD_FREEZE_R2.json
  --expected-freeze-sha256 1f4ab832a271612da3cfb4cc8d629180c2ced6875baf85744cc568f5a982bb11
```

`build_gold_v2.py` runs frozen `build_gold.py` with the sole Blender stamp API
correction described in `FAILED_STAMP_API_R1.md`. The freeze pins 17 inputs and a
fresh output directory; it must be explicitly re-created for another run rather
than overwriting completed evidence. The original protected source SHA is
`38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef`.

Actual native/caller exits are 0 in `build_r2_dispatch/PROCESS.json`. The saved
delta/reopening and two same-light EEVEE32 frame0 stills are bound by
`build_r2/MATERIAL_PATCH_PROOF.json`, SHA
`a295091fb3585c34644fef52fe247e23749b559d230a7095b865f21adea77940`.
`MATERIAL_REVIEW_R2.json` records the patch author's visual self-review; the root
performed a separate review. No cloak, new motion, Cycles appearance, native game
cadence, sprites, installation or author acceptance is claimed by this record.
