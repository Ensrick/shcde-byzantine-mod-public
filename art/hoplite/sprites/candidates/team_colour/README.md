# Hoplite cloth and shield-colour candidate (uninstalled)

This is an isolated preview of the Hoplite team's colour coverage. It uses the approved model and
current idle action without saving either one. It changes only the renderer's in-memory mesh copy and
sprite-mask configuration. No atlas, plugin, game file, or approved sprite config is replaced.

The base model's `Male_Peasant_Body` uses one `MI_Peasant` material for both tunic layers. The shared
humanoid's added **long underskirt** is exactly 52 quad faces, while its original **short outer skirt**
is 1,577 triangles. The candidate marks the quads for team tint and maps only the triangles to the
existing brown padded-linen material while rendering. Face counts are asserted so a later topology
change cannot silently recolour the wrong garment. The padded shoulder cloth, both arm sleeve meshes,
and shield paint have separate mask coverage. The chest cuirass remains brown. No geometry or rigging
is changed.

The shield was still bright in the first candidate, so the same cloth treatment has two independently
configured shield tones: neutral albedo **0.61** and muted **0.50** (current baseline **0.70**). Cloth
stays at **0.67** in both candidates. `sprite_config.muted_shield.json` differs from the first candidate
only in the shield paint's neutral-albedo value.

Run from PowerShell with Blender 4.4 installed:

```powershell
pwsh -File art\hoplite\sprites\candidates\team_colour\run_candidate.ps1
```

The runner invokes headless Blender for baseline, standard and muted-shield previews, finishes all
eight facings, and checks every mask. `review_native.png` compares the baseline, red/blue candidate and
mask at **one image pixel per game sprite pixel**, across facings 1, 3, 5 and 7.
`review_shield_native.png` compares the baseline shield with the 0.61 and 0.50 options at the same
scale. The `review_3x.png` and `review_shield_3x.png` files are nearest-neighbour enlargements solely
for inspection. Rendered frames/logs live under ignored `out/` and `*.log`.

`make_preview.py` checks all eight facings: identical silhouette alpha to the baseline, mask alpha
equal to the final sprite alpha, no blue mask channel, no team colour on shadow-only pixels, and an
identical mask between shield tones. `mask_coverage.json` records team-colour pixel counts for the
four displayed facings. These checks do not prove that the game's team-colour shader is wired to this
Hoplite; an in-game QA pass remains necessary before any atlas swap.

The helmet-shine request is separate from this mask candidate. It should be judged in a separate
lighting/material pass to avoid confusing colour coverage with metal response.
