# Fire Siphoner weapon-inspection fidget

2026-10-02. Author: "Maybe have an animation where he examines his weapon a bit."
Separate occasional idle; it does not replace the downward relaxed idle.

**Fidget preview accepted:** "Good" (2026-10-02). Preserve animation checkpoint
`d171d8f`. This accepts the displayed motion; no sprite export or installation.

## Source and allowed change

Immutable source: `../downward_r2/fire_siphoner_relaxed_downward_r2.blend`,
SHA256 `34fad2b22dc257acbe1726eed88f9584fb25b3d104198cad0ee1a4e168b5e48d`.
Preserve all 51 meshes, materials/team assignments, original fingers, both
grips, cleanup and all 351 existing actions. Separate approved death scenes
remain untouched. Add only one body/prop pair, `FS_Weapon_Inspection_Idle_R1`
and `_Prop`. New scene: `fire_siphoner_weapon_inspection_r1.blend`.
Fidget motion accepted; no sprites, runtime edits or installation.

## Motion

Six-second preview, frames 1-121 at 20 FPS; 121 repeats 1. The source is the
complete Quaternius UAL2 `Idle_Lantern_Loop` (CC0) body motion inherited through
downward R2. `prepare.py` resamples that existing body action; no imported rig
or speculative new library clip is saved. The source's quiet breathing and
planted-foot movement remain, with the following bounded target edits:

- Look down first (frames 13-41), remain looking through 75, look forward by 105.
- Lift/turn the chamber (25-49), inspect briefly through 69, lower it by 97.
- Raise the weapon 2.5 cm; change pitch and barrel roll by four degrees each.
  Both hands stay on their actual sockets throughout.
- A small 1.2-degree chest inclination supports the glance; distribute a
  maximum 35-degree gaze turn over neck/head. Gaze targets the chamber itself,
  not an arbitrary head-bone Euler angle. Original finger shape is protected.

`motion.py` uses smooth quintic phase envelopes. It calibrates from the
downward carry helper, never the firing stance. Fit both complete arm chains
within the same eight-degree wrist, 65-degree twist and 15-145-degree elbow
limits. Left palm roll stays -32 degrees; its cant moves continuously from
-16 to -32 and back as the weapon rises. Right palm roll/cant stay zero.
This is a continuous grip-orientation edit, not finger deformation or a
per-frame discrete palette search. Returning endpoints match the original
downward idle's first pose.

## Probes and limits

The original fixed palm orientation failed the lift trials: moving a held
weapon requires its arm and grip orientation to follow together. An endpoint
search found the small 2.5-cm/four-degree gesture within all existing limits.
Larger 4-cm/six-degree and 5.5-cm/eight-degree trials failed the right-arm gates.
They are diagnostics in `probe.json`, not accepted alternatives. Do not widen
joint bounds or detach a hand to make a larger lift pass.

`proof.py` shows matched baseline/inspection and weapon-hidden whole-arm
views before the complete loop. `audit.py` freshly compares the immutable
source and candidate, then samples 481 quarter frames for original fingers,
two-palm contact, wrist deflection, body/head/true forearm intersections,
ground contact, foot drift, bone lengths/scales, loop seam and joint steps.
It checks that gaze actually approaches the chamber and that the chamber
lifts independently of the chest. The real quiet idle is a negative fixture
for this inspection predicate; the old upward idle still fails the muzzle gate.

`fresh_audit.json` records actual coverage/results. These are sampled checks,
not continuous collision proof, full garment self-contact or anatomy
certification. Plume remains rigid; its cloth work is separate. Preview timing
is not verified engine cadence. Numeric passes do not approve appearance.

Fresh saved-file results: 51 meshes, 351 prior actions, 75 materials and 40
packed images preserved. Across 481 quarter frames, maximum palm error is
0.00252 mm, wrist deflection 7.996 degrees, and tested weapon/body/head contacts
are zero. The muzzle remains downward (-11.979 to -7.741 degrees), soles stay
at least 2.995 mm above the review ground, and ankle drift is 0.000722 mm.
Gaze alignment toward the chamber rises from 0.678 to 0.989; the chamber origin
rises 36.36 mm relative to the chest (the 25-mm lift plus pitch about the grip).
The largest adjacent-frame joint rotation is 1.742 degrees at the head.
Entry/exit match the prior downward idle within 0.000000686 matrix error.
The actual quiet idle fails the same inspection test; the old upward pose fails
the downward muzzle gate. These are local measurements, not author approval.

Real Cycles sprite lights, current metallic look and R22 red team tint are used
for `inspection_three_quarter.gif`, `inspection_side.gif` and
`inspection_sprite.gif`. `compose.py` only arranges actual rendered pixels.

## Reproduce

From the repository root, headless Blender, sequential jobs:

```powershell
$dir = 'art/fire_siphoner/idle_candidate/inspection_r1'
$src = 'art/fire_siphoner/idle_candidate/downward_r2/fire_siphoner_relaxed_downward_r2.blend'
$new = "$dir/fire_siphoner_weapon_inspection_r1.blend"
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/prepare.py" -Tag fs_inspect_prepare
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/probe.py" -Tag fs_inspect_probe
& ./art/fire_siphoner/run_blender.ps1 -Blend "$dir/probe_gentle.blend" -Script "$dir/proof.py" -Tag fs_inspect_fit_proof
# Inspect the matched fitting stills, then build and freshly audit the full action.
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/build.py" -Tag fs_inspect_build
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/audit.py" -Tag fs_inspect_audit
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_inspect_proof -ScriptArgs @('--proof')
# Inspect the saved first/peak poses before full animation review renders.
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_inspect_loop
python "$dir/compose.py"
```

Local ignored scenes, the existing carry/aim helpers, shared animation tools,
and source art are dependencies; this scoped checkpoint is not a standalone
asset bundle. Pillow is needed for composition.
