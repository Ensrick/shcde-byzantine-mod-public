# Hoplite longer thrust: isolated packed candidate

This candidate replaces only the 24 phase-4 melee frames (three spear pitches,
eight facings) with the reviewed B4 reach poses. Phase 4 drives the
hand and spear about 54 mm farther than B3. All 1,246 other main-atlas frames
come byte-for-byte from the approved darker Hoplite finish. The B4 melee
sprites use the same team-colour and short padded-skirt render config as the
current Hoplite, followed by the same Archer-matched shield and darker team
paint formulas. The 0.90 world scale and full-strength team mask stay intact.

The source model, approved B3 actions, alert animation, audio and stock
Pikeman are untouched. **This improves reach, not attack duration.** The
native carrier still selects eight poses per pitch and does not expose the
additional B5 in-between poses. Slower/smoother attack timing remains a
separate exact-Hoplite runtime task with damage and sound QA. Do not claim this
candidate completes that request.

Rebuild from the repository root with Blender 4.4 headless at BelowNormal
priority (do not start the game). The `--base-config` is the previously built
team-colour config; it includes the longer underskirt/sleeve masks and the
brown short skirt. Do not use the generic `sprite_config.json` here.

```powershell
$out = 'runtime/preview/out/hoplite_b4_melee_v3'
$cfg = 'runtime/preview/out/hoplite_team_colour/sprite_config_b3.json'
$keys = @('melee_level','melee_up','melee_down' | ForEach-Object {
  $block = $_; 0..7 | ForEach-Object { "${block}_p04_f$_" }
})
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 `
  --python runtime/preview/tools/render_hoplite_b4_melee.py -- `
  --out $out --base-config $cfg --blocks melee_level melee_up melee_down --keys $keys
py -3.13 -B art/hoplite/sprites/finish_sprites.py `
  --raw "$out/raw" --out "$out/frames" --groups melee_level melee_up melee_down
py -3.13 -B art/hoplite/sprites/candidates/b4_melee_reach/pack_candidate.py `
  --baseline runtime/preview/out/hoplite_darker_colour_candidate `
  --render $out --out runtime/preview/out/hoplite_b4_reach_darker_candidate
py -3.13 -B runtime/preview/tools/build_preview_assets.py --unit Hoplite `
  --replace runtime/preview/out/hoplite_b4_reach_darker_candidate/frames `
  --max-slot 1177 --preserve-team-colour --team-mask-strength 1.0 `
  --sprite-scale 0.9 --out runtime/preview/out/hoplite_b4_reach_darker_candidate/units
py -3.13 -B runtime/preview/tools/check_hoplite_team_colour_atlas.py `
  --root runtime/preview/out/hoplite_b4_reach_darker_candidate `
  --reference runtime/preview/out/hoplite_darker_colour_candidate/units/Hoplite/body_pikeman/frames.tsv `
  --expect-strength 1.0
py -3.13 -B art/hoplite/sprites/candidates/b4_melee_reach/verify_candidate.py `
  --baseline runtime/preview/out/hoplite_darker_colour_candidate `
  --candidate runtime/preview/out/hoplite_b4_reach_darker_candidate
```

This is an isolated art candidate until installed through the targeted
Hoplite-art installer and accepted in-game. Review the underarm reach from
front and side, and check that the overhead attack, shield clearance, attack
beat and color still match.

The packed validator passed all 1,270 carrier slots and the independent
comparison proved exactly 24 revised phase-4 crops, with 1,246 other crops
byte-identical to the darker baseline. The B4 pose source verifier also passed
all three spear pitches and all eight facings. No game launch was performed.
