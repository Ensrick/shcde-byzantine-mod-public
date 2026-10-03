# Fire Siphoner — completed animation art, 2026-10-03

Use `fire_siphoner_final_art_r1.blend` in this directory. `final_receipt.json`
is the authoritative SHA256 and synchronized action registry. Earlier blend
files, original models, materials, UVs, weights, fingers and rig binds remain
unchanged. There is one final model, 37 living banks and two approved deaths.
This is an **offline art checkpoint**, not an installed game atlas.

## Completed in this pass

- Low/middle/high hip-fire holds at -6/0/+6 degrees. The middle is the accepted
  R24 pose. Both palms retain their real sockets; fingers are unchanged.
- Four joins per new angle: relaxed/alert into aim, aim back to relaxed/alert.
  Keep the approved broad lift, then tilt smoothly over its last 35 percent.
  The held pose matches each transition endpoint exactly.
- The accepted R2 arrow/backward and melee/forward deaths on the current model.
  Body falls, compound-physics device drops, embedded arrow and blood pool are
  carried over unchanged. Every owner uses the same source frame 1–90; omit
  the review-only terminal hold at 91–120. Keep final corpse and blood.
- Native Blender cloth for the plume in both deaths, initialized from the
  approved settled alert plume. No wind/noise. Four sewn proxy rows, unchanged
  2 mm root, 20 mm step and 100 mm displacement gates. Raw samples, earlier
  probes and final display samples remain separate under `native/`.
- Existing 27 living plume banks retained; new aiming banks reuse their source
  tracks only because head/helmet/torso motion is identical and actual arm
  geometry remains more than 87 mm away from the plume in checked poses.
- Inactive death visibility tracks disabled during living playback. This
  prevents arrows, blood and dropped devices leaking into unrelated clips.

`final_motion_checks.json` checks held and half-frame arm poses, contacts,
grips, wrist limits and exact seams. `final_bank_checks.json` checks every
saved body/prop/plume bank in a fresh process, plus death visibility and the
original protected baseline. Review media under `review/` are genuine Cycles
renders with the established sprite lighting, not generated illustrations.
`export_pose_checks.json` verifies all eight death facings at three phases
for both deaths, including forced scene re-evaluation (48 samples, no matrix
drift). `sprite_smoke_checks.json` verifies the completed 16-frame subset,
current adapter fingerprint and non-empty model-derived team masks.

## Selecting clips

In the repository checkout, open the final blend and run its text
`FS_Select_Final_Clip_R1.py`, changing `clip` to the registry label. Examples:
`rest`, `ready`, `inspection`, `walk`, `run`, `vertical`, `diagonal`, `cheer`,
`aim`, `aim_low`, `aim_high`, `rest_to_aim_low`, `death_arrow`, `death_forward`.
It selects body, device, plume and death tracks together and sets the FPS.

For headless scripts, call `finish_common.pose(receipt, label, source_frame)`.
Apply facing after that call. Do not select only the body, use an old static
device mount, or render absolute plume shape-key frames as animation frames.

## Remaining game build work — do not confuse with art completion

1. Build the final atlas and separate private banks for eight-facing alert,
   relaxed/fidget, reserve run, second bash, cheer, low/high aim and joins.
2. Connect these banks to Fire Siphoner identity/state routing. Preserve
   `byzantine:fire_siphoner`; never replace all vanilla Arabian grenadiers.
   The current carrier has a front-only idle, one melee bank and one throw
   bank. Simply replacing those images cannot expose every authored action.
3. Verify native hit/projectile timing, cancel/transition behavior and muzzle
   position in-game. Fire stream art, fire mechanics and device sound effects
   are separate outstanding work. Do not claim they were added in this pass.
4. Extend the art-only installer for FireSiphoner, validate the complete atlas,
   back up only its installed art and install with the game closed. Do not
   reinstall older atlases for the other units. No game/desktop launch here.

The new `runtime/preview/tools/unit_fire_siphoner_final.py` is an opt-in native
compatibility adapter, leaving the old prototype adapter untouched. It uses
the current model and synchronized tracks; the existing front-only native
idle remains a carrier limitation. Its death facing rotates loose device and
blood with the body. This is a useful export/check input, **not** the missing
state controller. Do not install the smoke-test subset as a complete atlas.
For loose death objects, sample their actions, copy the world transforms and
disable their animation data in the disposable render scene before rotating
the snapshot. Otherwise Blender can reset the beauty's device orientation
during rendering, after shadow geometry has already been captured.

Eight-direction 64-sample smoke renders for held aim and terminal arrow death,
with real team masks and shadow geometry, are under `sprite_smoke/raw/`.

Native export from the repo root (always pass an absolute output directory):

```powershell
$out = Join-Path (Get-Location).Path 'runtime/preview/out/fire_siphoner_final'
& ./art/fire_siphoner/run_blender.ps1 `
  -Blend art/fire_siphoner/finish_r1/fire_siphoner_final_art_r1.blend `
  -Script runtime/preview/tools/render_identity_sprites.py `
  -Tag fs_final_native_export `
  -ScriptArgs @('--unit','fire_siphoner_final','--out',$out,'--blocks',
    'walk','melee','aim','idle','death_arrow','death_back','death_forward','--resume')
& ./runtime/preview/tools/build_identity.ps1 -Unit fire_siphoner_final `
  -Blocks walk,melee,aim,idle,death_arrow,death_back,death_forward -TeamColour
```

The full native pass renders 1,384 images (including walk in-betweens), each
with a separate team mask, plus shadow data. The smoke subset is 16 frames.
Use `finish_sprites.py` for silhouette shadows and the native `_m` channels.
Keep all helpers/model/config frozen after starting a production render.

## Audio already present

`runtime/units/fire_siphoner_voice_install.json` records the existing 19-clip
Greek voice installation from 2026-10-02. It passed source and installed checks;
live playback was not verified. This pass does not replace that pack or touch
other units' audio. Do not redownload or reconvert those voices.

## Reproduce / review

Use the hidden, two-thread, below-normal `art/fire_siphoner/run_blender.ps1`.
`probe_aim.py` -> `build_finish.py` on the approved R3 source;
`bake_death_plume.py` -> `build_final.py` on the motion assembly;
`audit_motion.py --final`, `audit_final_bank.py`, then
`render_final_review.py -- all` on the final art source.
`assemble_review.py` only lays out actual renders and assembles GIFs.
The final blend and native arrays are binary artifacts outside Git; the
verified ZIP checkpoint and `backup_receipt.json` preserve them together.
