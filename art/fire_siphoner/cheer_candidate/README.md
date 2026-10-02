# Fire Siphoner victory / cheer

R1 animation accepted: "That'll do" (2026-10-02). Preserve checkpoint 1cb2241.
No sprite export or game installation yet.

## Edit contract

- Request: victory/cheer, with both original mitten grips holding the siphon.
- Immutable model source: `../idle_candidate/r1/fire_siphoner_idles_r1.blend`,
  SHA-256 `725e08da67f562e730ff355bda119400cb63a5645080dee132db68be07b5d6e4`.
- Allowed: one new full-body action and its synchronized siphon mount action.
- Protected: all meshes, materials, packed images, rig bind, bone lengths/scales,
  original fingers, all existing actions and equipment geometry. The approved R2
  death scenes remain separate and unchanged; this candidate does not replace them.
- Human motion reference: Quaternius UAL2 Standard `Yes` (CC0). This is an
  affirmation gesture, **not** a source victory animation. Its body motion and
  gesture timing are adapted to a modest two-handed upward siphon salute.
- Review: front/side/back peak pose, complete multi-angle Cycles playback and a
  fresh saved-scene preservation/contact audit before presenting the candidate.

Plume remains rigid as in the source. Preview speed is provisional; engine
victory slots/timing are a later integration step after author review.

## R1 candidate

`r1/fire_siphoner_cheer_r1.blend` adds `FS_Victory_Cheer_R1` and
`FS_Victory_Cheer_R1_Prop`, frames 1–81. Lift, small second lift and recovery
take 2.8 seconds in this preview. First and last poses/mounts match; no new
voice line is added. The authored siphon targets use the full-body reference
with retimed gesture phases, planted feet and a small pelvis weight-settle.

Fresh saved-scene checks (`r1/fresh_audit.json`):

- 321 quarter-frame samples; maximum measured palm/socket drift 0.178 mm.
- No tested siphon intersections with selected torso, skirts, legs,
  unmasked non-hand forearms or visible head/helmet geometry.
- Minimum sole clearance 1.94 mm; horizontal ankle drift 0.022 mm.
- Largest integer-frame local joint change 4.86 degrees; matching loop seam
  within `3.9e-7` matrix units.
- All 51 original meshes, 347 actions, 75 materials and 40 packed images
  preserved. Original bind, modifiers, parenting, finger poses, scales,
  non-root/pelvis bone locations and world bone lengths preserved.
- Original 3,444 glove faces retained under the covered-arm mask.

These are sampled contact/preservation checks, not a complete garment
self-contact analysis, continuous collision proof or author approval.
Front, side, rear and three-quarter lifted poses plus prop-hidden arm views
were inspected before full playback rendering.

## Reproduce headlessly

Run from the repository root, one Blender job at a time:

```powershell
$base = 'art/fire_siphoner/idle_candidate/r1/fire_siphoner_idles_r1.blend'
$new = 'art/fire_siphoner/cheer_candidate/r1/fire_siphoner_cheer_r1.blend'
$dir = 'art/fire_siphoner/cheer_candidate'
& ./art/fire_siphoner/run_blender.ps1 -Blend $base -Script "$dir/prepare.py" -Tag fs_cheer_prepare
& ./art/fire_siphoner/run_blender.ps1 -Blend $base -Script "$dir/build.py" -Tag fs_cheer_build
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_cheer_proof -ScriptArgs @('--proof')
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/audit.py" -Tag fs_cheer_audit
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_cheer_render
python "$dir/compose.py"
```

The composer needs Pillow. Local packed scenes and rendered review media are
ignored; builders, sampled donor poses, receipts and audits are versioned.
The render applies the existing metallic look, sprite lights and red team
tint without saving those render-only changes back into the model.

Review files: `r1/cheer_three_quarter.gif`, `r1/cheer_side.gif`,
`r1/cheer_sprite.gif`, `r1/proof_comparison.jpg`, `r1/arms_front.png`,
`r1/arms_side.png`. **R1 animation accepted.** No sprites or game installation.
