# R52 tail-opening trim correction - 2026-10-07

**Current selection after R55 review:** the author accepts the horse's natural
haunch rise and restores this R51j + R52 trim version as the working baseline.
Keep the original horse and gait. See `../CURRENT_BARDING.json`; the historical
request below to suppress rump lift is closed. The raw rear seam remains open.

First correction after Claude's hand-off: remove R51j's loose gold fragment and
R12 trim inside the horse. The approved Mameluke appearance, rider/horse action,
R51j cloth bake and original hidden R12 source are preserved. Rump lift and
hind loop closure remain open. Author review pending; no game deployment.

## Evidence and bounded change

The old R12 trim was fitted to the already changed R7 surface, with signed
normal offsets from -120.6 to +72.5 mm. Merely changing reference did not
establish a correct fit. `attachment_probe.json` records the inventory.

R52 derives visible trim from 44 native R7 tail-opening boundary edges selected
once by posterior location, central position and vertical edge direction.
Those same topology identities follow every sample of the actual cloth bake.
The edges form two welded chains (92 vertices, 44 quads). Width is at most
18 mm and limited by available adjoining face width. Normals average only the
adjoining boundary faces, oriented away from the horse at phase zero; their
face-centre directions define the joined inset. Whole-surface vertex normals
were rejected because neighbouring folds could turn the offset inward.

Trim sits 9 mm above the simulated inner surface (armor shell is 4 mm outward),
with fixed 3 mm outward thickness. Material is the original effective
`Mameluke_Horse_Armor_Gold_Edging_R15`. Remove 35 duplicate tail segments from
the generated hem and preserve its other 135 segments. No texture repaint,
new physics bake, rig/body edits or material changes.

The original R13 treatment is reproduced unchanged and cached in
`unchanged_r13_positions.npz`. Its five existing closure points inside the
horse are not fixed or certified here. The unclosed hind loop follows sample
32 at the final half-frame instead of wrapping early. The 89.9 mm seam remains.

## Thickness failure and correction

The independent per-edge ribbon trial passed contacts but was visually
rejected for jagged/disconnected joins. The first welded trial failed contacts
around phases 6-8 because averaged whole-surface normals pointed inward.
A boundary-face frame fixed those contacts, but Solidify with
`use_even_offset=True` expanded one sharp fold to 65.2 mm at phase 30 despite
its nominal 3 mm thickness. One point penetrated a hind leg by 14.6 mm, with
14 triangle crossing pairs. `phase30_diagnostic.json` identifies the affected
evaluated vertices and native node 1747.

The final recipe uses `use_even_offset=False`. A lightweight cached check
limits displacement to 3.001 mm across 64 samples with no triangle crossings.
That preliminary check interpolates cached horse samples; the authoritative
`contact_audit.json` instead checks the actually posed horse and evaluated
solidified trim. The renderer stops before publishing media on any contact.

Rejected recipes/measurements are retained as `initial_unjoined_*`,
`initial_joined_*` and `initial_edgeframe_*`. Do not promote those recipes.
The R51 prefix disables its old checks: its printed empty PASS is not evidence.

## Final result and review

Full-scene run `codex_mameluke_r52_fixed_thickness` exited successfully. All
64 integer/half-frame checks report zero trim points inside the horse and
zero trim/horse triangle crossing pairs. Nearest-normal plus three-axis ray
parity tests containment. This is sampled trim/horse coverage, not certification
of unsampled times, all equipment or source skinning.

Reviewed phase-25 before/after, all 16 side and rear-quarter stride frames, and
phase-30 full-horse view. Detached fragment removed; continuous trim follows
the opening. Native curtain folds remain; the thigh/rump rise is still visible
around phases 6-16. The GIF retains the existing cycle seam rather than hiding
it. Author approval pending. Seven protected source hashes remain unchanged
(`source_preservation.json`). Cataphract port remains paused.

## Reproduce

From `C:/Users/danjo/source/repos/shcde-byzantine-mod`, one headless job at a time:

```powershell
$r52 = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r52'
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r52/probe.py" -Tag codex_mameluke_r52_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r52/render.py" -Tag codex_mameluke_r52_trim
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' "$r52/compose.py"
```

Outputs: `D:/CodexArt/shcde-mameluke-design/design_r52/`. R51 setup is reused in
memory and its receipts redirected here; no R51 source writes. `case.json`
freezes source hashes and allowed scope. No source model saved over.

Review media: `tail_trim_before_after_p25.jpg`, `tail_trim_gallop_review.gif`,
`rump_complete_stride.jpg`, `side_complete_stride.jpg`. GIF: 16 phases across
the full 0.8-second cycle, side and rear-quarter views.

`backup.py` packs recipes, measurements, caches and media; verifies ZIP CRC
and every entry SHA-256, and records `backup_receipt.json`. External unchanged
source scenes are referenced by hashes in `case.json`, not duplicated.
