# Vanguard R93: ladder climb on the current model

Next review after the author approved the complete R92 sprint. A separate scene
uses the existing whole-body `Shared_Ladder_Climb` action, with the sword sheathed
at its original belt mount and a derived shield copy stowed on the back. The
original arm shield, hands, armor, materials and guarded native rig are preserved.
Author approval and all game export/installation remain pending.

## Motion and references

Source appearance: `../sprint_guard_r92/manifest.json`, approved R92 frozen scene.
Motion: `art/shared_motions/data/ladder.json`, all twelve whole-body phases, two
rungs over 4.8 seconds. This existing AI-authored action is a preservation
checkpoint, **not** a human-motion quality benchmark. Original closed finger
locals and bone scales are retained. A 30-degree rigid guide/body lean uses the
shared ladder convention; a -20-degree head counterpitch keeps his gaze up.

Human-authored reference: thirty-six native Archer climbing sprites extracted
read-only from the author's installed SHCDE, twelve phases in three facings.
All three complete reference sheets were inspected locally. They show alternating
reaches, bent knee support, the torso near the ladder and an upward gaze. Archer
equipment differs: this reference does not certify our back shield or sword fit.
`native_reference_receipt.json` records individual pixel hashes; licensed pixels
stay on D: and are not committed or distributed. UAL2 `ClimbUp_1m` was found by
name but not auditioned or used; no suitability claim is made for that clip.

## Equipment fit and regression lesson

The arm shield is unchanged and hidden for this action. A separate mesh copy
removes only 844 protruding arm-strap faces and mounts to `spine_03`, point down.
It retains the original board, rim, paint and materials. Sword/scabbard meshes
and belt mounts are unchanged. No javelins are carried in this default kit.

The initial original-shield stow crossed armor and the sheathed sword; the first
derived-copy fit still crossed the sword in three early samples. Preserve both
failed reports. The successful builder sets the intended sword visibility before
caching evaluated fitting surfaces. A fitter's cached zero contacts alone was
insufficient: reopening the saved scene with actual equipped visibility exposed
the failure. Always fit with the final visibility and independently reopen/recheck.

## Reproduce headlessly

From the repository root, use the existing hidden background Blender runner:

```powershell
& ./art/vanguard/animation_review/victory_dig_r70/run.ps1 -Script ../ladder_r93/build.py -Blend 'D:/Codex-art-work/shcde-byzantine-mod/vanguard-sprint-guard-r92/vanguard_sprint_guard_r92.blend' -Tag r93_build -TimeoutSec 900
& ./art/vanguard/animation_review/victory_dig_r70/run.ps1 -Script ../ladder_r93/finish_all.py -Blend 'D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-r93/stow_fit_visible/vanguard_ladder_r93.blend' -Tag r93_checks -TimeoutSec 900
& ./art/vanguard/animation_review/victory_dig_r70/run.ps1 -Script ../ladder_r93/render.py -Blend 'D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-r93/stow_fit_visible/vanguard_ladder_r93.blend' -Tag r93_render -TimeoutSec 1800
```

The R70 runner name is historical; no R70 motion is used. Run `compose.py` with
the bundled Python/Pillow. Inspect complete current-material sheets for all four
views before recording `media_review.json` and running `finalize.py`. `setup.py`
is one-time case/reference acquisition; do not rerun it over an evolved contract.
The guide is a review object, never part of the unit sprite export.

## Check coverage and limits

Saved-scene verification compares all original mesh signatures and current
finger locals, source body keys, loop rotations and 97 equipped samples at 50 ms.
It covers actual visible hands/forearms and back shield against named armor,
helmet, leg and foot meshes, and sword/scabbard against the back shield. Weighted
coverage is required; empty selections do not pass. Exact preservation separately
compares 84 original meshes, 87 materials, 44 authored images and the original
70-bone native rest rig. Explicit derived additions are excluded and individually
recorded, not treated as protected originals.

This is not a continuous collision or universal human-range certificate. Rung
grips, shoulder seams, apparent support and equipment silhouette require visual
review. The preview ascends two rungs and resets height when it loops; runtime
ladder progression/alignment, native control migration, sprite timing, export
and installation are still unverified.
