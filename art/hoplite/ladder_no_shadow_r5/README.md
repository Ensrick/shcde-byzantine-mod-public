# Shadow-free Hoplite climb

Author: "The ladder animation is good, the problem is the shadow, they don't
need a shadow while climbing". Preserve the approved R3 motion and R4 alignment;
omit the separate ground-shadow finishing layer for climbing only. This changes
no model, material, pose, local finger transform or animation timing.

The R3 export retains the original Cycles body RGBA and raw team mask before
ground-shadow composition. `prepare.py` first proves that each old finished crop
and mask matches the currently installed atlas pixels. It then uses the original
body RGBA without compositing the projected ground shadow, and reconstructs the
same native cutaway ramp and body-only team mask. No painting, alpha thresholding
or guessed removal region is used. Opaque body pixels are identical; partially
transparent body edges return to the original body render without a black layer
underneath. All existing frame rectangles, pivots, scale and movement stay intact.

All 1,344 unique climb frames across fourteen shield/beard appearances are checked;
the default plain copy is synchronized, yielding 1,440 delivered climb frames.
The shadow-only alpha is zero wherever the source body is absent. Color/mask
page serialization is checked pixel-for-pixel. Frame tables compare byte-identical.
The complete 29,540-frame / 84-track package and runtime PreviewChecks pass.
Only fifteen climb page pairs, their manifests and the asset inventory change
(46 files); 347 other Hoplite files remain byte-identical.

Sources and checks are recorded in `receipt.json`; full per-frame checks and the
5,404-file source hash ledger are under ignored `out/`, bound by SHA-256. Source
scenes and raw/finished R3 outputs stay untouched. These are preservation checks,
not a new anatomical assessment. The author's current approval covers the
existing animation; this correction implements the requested finishing change.

Run from the repository root with Python/Pillow/numpy and PowerShell:

```powershell
python art/hoplite/ladder_no_shadow_r5/prepare.py
python art/hoplite/ladder_no_shadow_r5/review.py
pwsh -NoProfile -File art/hoplite/ladder_no_shadow_r5/check_runtime.ps1
python art/hoplite/ladder_no_shadow_r5/make_installer.py
pwsh -NoProfile -File art/hoplite/ladder_no_shadow_r5/install.ps1 -DryRun
pwsh -NoProfile -File art/hoplite/ladder_no_shadow_r5/install.ps1
```

The build requires the original R3 render cache and the R4 baseline. Generated
staging is intentionally not overwritten; preserve earlier candidates. A future
climb rebuild must continue to omit the ground-shadow layer before installation.
Matched actual-pixel proofs are in `../review/ladder_no_shadow_r5_2026-10-02/`.
Installation is art-only with the game closed and a rollback receipt. No game
launch, runtime rebuild, audio change or configuration change is required.
