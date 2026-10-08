# R61: carry lance underneath the back shield

Author changes the shooting policy: lance variants carry their lance on the back,
under the shield and close to the body. Sabre variants have no visible carried
lance. Minor clipping may be tolerated at game size; do not offset the lance far
away to remove every triangle crossing. Border Rider remains unchanged.

R60 bow-case placement is approved: "Also the bow sheath distance is looking
pretty good". Preserve its 60 mm inward move, angle, shape and suspension refit.
R58 body/hand/motion approval and R51j/R52/R56 horse/barding are unchanged.
R59's blanket shooting hide policy is superseded, not deleted from history.

Candidate builds from the exact R60/R59/R58 whole-pose adapter. Only lance
rigid mount and per-loadout visibility change. Use the actual shield inward
surface for its mounting plane, 9 mm underneath; remove the shaft's outward tilt
so it lies in that plane, almost upright (3.34 degrees from the spine), rather
than projecting out from the shield. Follow spine_03 each frame,
with no accumulation. No extra physics, body edits, sprites or deployment.

`review.py` records actual finite contact counts instead of forcing a no-contact
fit with floating equipment. It checks all eight aims at eight phases in both
modes and renders complete four-second forward standing/riding actions in side
and rear-quarter views. Test both loadout policies at every checked pose and
protect the original source hashes and lance geometry. Final author review pending.

Outputs: `D:/CodexArt/shcde-mameluke-design/design_r61/`.

## Results / review scope

Native candidate ready for author review. 208 finite pose samples pass both
loadout visibility rules and constant spine-relative lance/shield mounts.
160 native frames show the complete four-second forward stationary/riding shots
in side and rear-quarter views. Four proof angles and the sabre/lance comparison
are included. The original lance geometry and 91 frozen source hashes are intact.
Only the lance mount and conditional visibility were changed; no new body motion,
ornament physics or Border Rider changes.

This is deliberately **not contact-free**. Actual equipped diagnostics found
lamellar surface intersections in 128 samples (maximum 132 triangle pairs), and
bow-string intersections in 2 samples (maximum 32 pairs). The saved initial
riding-pose audit found no horse-body surface crossings or negative centerline
samples, but rear barding/edge crossings remain (14 and 61 triangle pairs).
That horse audit covers one saved pose, not all moving horse/cloth states.
Triangle counts do not measure visible severity or certify containment.

Codex self-review: inspected all 40 temporal samples in both views for each mode,
including entry, draw, release and recovery; shield/lance stay together and close
to the torso. Preserve the author's minor-clipping allowance rather than moving
the pole outside the shield again. The author must still judge this new placement;
no in-game acceptance or complete-unit acceptance is claimed.

The saved scene is an initial live review pose, **not a baked action bank**.
For future rendering: set `m['r61_loadout']` to the actual assigned weapon variant
(`lance` or `sabre`), preserve R61's final enforce/carry callbacks, then pose and
apply the approved R60 `shift(.06)` before rendering. Do not reapply R59's blanket
hide callback afterwards. Retain the original independent 50/50 weapon pool;
this art prototype does not alter runtime variant selection.

Reproduce from the shared repository using its hidden Blender wrapper:

```powershell
$r61 = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r61'
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r61/review.py" -Tag mameluke_r61_close_carry -TimeoutSec 1800
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend D:/CodexArt/shcde-mameluke-design/design_r61/Mameluke_R61_Lance_Under_Shield.blend -Script "$r61/horse_audit.py" -Tag mameluke_r61_horse_audit -TimeoutSec 180
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' "$r61/compose.py"
```

Verified review backup: `C:/Users/danjo/Downloads/Mameluke_R61_Lance_Under_Shield.zip`;
see `package_receipt.json`. CRC/SHA checks include native review media, scene,
recipes and pose inputs. External repositories and their documented large source
assets/caches are still needed for reproduction. Previous archives are preserved.
