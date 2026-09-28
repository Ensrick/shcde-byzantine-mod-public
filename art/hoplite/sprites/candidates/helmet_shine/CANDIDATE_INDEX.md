# Hoplite steel helmet: four-track review candidate

This is a **staged, uninstalled** Hoplite art set. The steel crown and rim are
visibly shinier while the dark mail aventail, body, shield, spear, team masks,
camera, and approved poses are preserved. The helmet material uses the
Vanguard's metallic/roughness response (0.90/0.30) and a 4.2× in-memory gain
on the Hoplite's dark iron texture. The source Blender model is unchanged.

| Carrier track | Frames | Candidate atlas directory | Approved art compared |
|---|---:|---|---|
| Main | 1,270 | `runtime/preview/out/hoplite_steel42_full/main_darker/units/Hoplite/body_pikeman` | `runtime/preview/out/hoplite_b4_reach_darker_candidate` |
| Alert | 240 | `runtime/preview/out/hoplite_steel42_full/alert_darker/units/Hoplite/body_pikeman_alert` | `runtime/preview/out/hoplite_darker_colour_alert_candidate` |
| Relaxed B5 C | 256 | `runtime/preview/out/hoplite_steel42_full/rest_c_darker/units/Hoplite/body_pikeman_rest` | `runtime/preview/out/hoplite_rest_b5_lateral_candidate` |
| Dig | 120 | `runtime/preview/out/hoplite_steel42_full/dig_darker/units/Hoplite/body_pikeman_dig` | `runtime/preview/out/hoplite_darker_colour_dig_candidate` |

`runtime/preview/out/hoplite_steel42_full/helmet_four_track_native_comparison.png`
shows base and steel art at **one image pixel per rendered sprite pixel**,
front and flank where the action has both. The 8-facing measured lighting
sweep is `helmet_steel_sweep_native_eight_facings.png` alongside this file.

## What was checked

- `audit_full_candidate.py --stage all` passed: 1,886 exact action slots,
  0.9 sprite scale, full team-mask strength, the same steel treatment in
  every raw group, current source-model hash, and all packed page hashes.
- Every finished silhouette and full team mask is pixel-identical to its
  approved counterpart. In all 1,886 frames, the number of changed RGB
  pixels **outside the audited helmet render region is zero**.
- The full main inventory preserves exactly **24** B4 phase-4 longer-reach
  frames and the approved smaller-arrow death. The other 1,246 frames keep
  their B3 content. The approved Archer-style shield RGB correction precedes
  the 0.90 team-paint finish in main, alert and B5 C rest. Dig follows its
  existing full-mask/darker finish. The shield never receives the helmet gain.
- The B5 C rest checker passed all 32 phases × eight facings, source action
  hash, grounding/collision checks, atlas pivots/crops, and team-mask page
  hashes. Its native review is
  `runtime/preview/out/hoplite_steel42_full/rest_c_darker/rest_8f_native_review.png`.
- The exact-source Cycles border compositor audited alpha, shadow geometry,
  team masks and border seams for every frame. Nine alert/full-gold probes,
  three dig and three B5 C probes matched independent 64-sample full-scene
  renders pixel for pixel; the entire 240-frame alert border batch matched
  the independent full render. A few one-sample antialias differences on
  **non-helmet edges, including the spear**, reuse the approved baseline pixel under a
  narrow documented guard.

## Selective install preflight

The four paths above are intended for a **single** art-only transaction, so
the helmet does not revert between animation tracks. From the repository root:

```powershell
pwsh -NoProfile -File runtime/preview/install_hoplite_art.ps1 `
  -AtlasPath runtime/preview/out/hoplite_steel42_full/main_darker/units/Hoplite/body_pikeman `
  -AlertAtlasPath runtime/preview/out/hoplite_steel42_full/alert_darker/units/Hoplite/body_pikeman_alert `
  -RestAtlasPath runtime/preview/out/hoplite_steel42_full/rest_c_darker/units/Hoplite/body_pikeman_rest `
  -DigAtlasPath runtime/preview/out/hoplite_steel42_full/dig_darker/units/Hoplite/body_pikeman_dig `
  -DryRun
```

The preflight was rerun on the committed installer guard (`cfee168`) and
passed: four tracks, 1,886 frames, 18 atlas files, 11 changed/new and 45
retained. It ended with `Dry run only: no backup, install, or receipt was
written.` No art was installed and no game or desktop session was opened.

The author has **not yet judged B5 C rest in-game**. Candidate C keeps the
shield beside the left boot and feet planted/laterally settled; its source
notes record a possible quick left-elbow motion at phases 7–8. Keep the
rejected B4 rest output isolated from this candidate.

See `STEEL_STANDARD.md` for the measured material selection and
`../helmet_fast_path/README.md` for guarded border render reproduction.
