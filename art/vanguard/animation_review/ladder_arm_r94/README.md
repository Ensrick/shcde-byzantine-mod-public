# R94: lower the left shoulder during the climb

The author reported the R93 left arm was too high and appeared locked at the
shoulder. This correction keeps the entire climb and changes only the left
upper arm, forearm and wrist rotations. Original fists, outfit, equipment,
head, right arm, legs and timing remain protected. Author review is pending.

## Coupled correction

`build.py` opens the exact reviewed R93 scene, samples the complete movement
every 0.75 frames and solves a fixed-length two-link left arm. Its hand target
follows the original rail-side travel 8cm lower. The elbow rotates around the
reachable endpoint circle toward a lower, outward bend plane, bounded to a
60-degree swivel. This lowers the elbow approximately 11–17cm through the cycle.
Shoulder and forearm rotations are reconstructed together using the source
hinge plane and roll; original hand orientation is retained. Original fingers,
bone lengths, skin weights and mesh data are never edited.

These are local correction parameters, not clinical human-motion limits. Keeping
the original high grip while forcing a low elbow would restrict the reachable
solution; lowering the grip is explicit, not concealed limb stretching. The
author still judges how natural the complete motion looks from multiple angles.

The source action is copied and only its twelve quaternion component curves for those three
bones are replaced. All other source curves, including timing, leg/torso/right-arm
motion, original finger poses and locations/scales, are preserved exactly.
The source action is retained with a fake user for an independent saved-scene
comparison. Without that, Blender prunes an unused source action during saving;
the first audit caught this missing coverage and refused to pass.

The first three-frame fit also drifted 3.26mm and 0.99 degrees between keys.
Denser fitting corrects that approximation instead of increasing tolerances.
`fit_regressions.json` retains actual rejected results and log provenance.

## Reproduce

Use the hidden background runner from the repository root (its historical R70
name does not mean R70 motion is used):

```powershell
& ./art/vanguard/animation_review/victory_dig_r70/run.ps1 -Script ../ladder_arm_r94/build.py -Blend 'D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-r93/stow_fit_visible/vanguard_ladder_r93.blend' -Tag r94_build -TimeoutSec 600
& ./art/vanguard/animation_review/victory_dig_r70/run.ps1 -Script ../ladder_arm_r94/finish_all.py -Blend 'D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-arm-r94/dense_curve_preserved/vanguard_ladder_arm_r94.blend' -Tag r94_checks -TimeoutSec 900
& ./art/vanguard/animation_review/victory_dig_r70/run.ps1 -Script ../ladder_arm_r94/render.py -Blend 'D:/Codex-art-work/shcde-byzantine-mod/vanguard-ladder-arm-r94/dense_curve_preserved/vanguard_ladder_arm_r94.blend' -Tag r94_render -TimeoutSec 1800
```

Run `compose.py` with bundled Python/Pillow, inspect every full-action sheet in
all four views, then record media and finalize the case. Heavy scenes/pixels stay
on D:. No native migration, unit sprites or game installation in this review.

## Evidence and limits

`motion_checks.py` reopens the saved action: exact unchanged source curves,
769 source-relative samples at 6.25ms, retained original hand orientation, lower
elbow and lower grip. `verify.py` checks 97 visible equipped samples, source body
keys outside the edited left chain, original finger locals, mesh signatures and
rotational seam. `preservation.py` compares all saved authored meshes, images,
materials, original native rest rig and object hierarchy, including R93's guide
and derived back shield, against R93.

The independent human-authored body reference remains the full native Archer
climb inspected in the R93 case; it has a different loadout. Original R93 is a
preservation checkpoint, not a human quality certificate. No automated rung-grip,
upper-shoulder seam, continuous collision or universal anatomical certificate is
claimed. Preview advances two rungs and resets height on looping. Runtime ladder
alignment and native export remain unvalidated until the later game-ready batch.
