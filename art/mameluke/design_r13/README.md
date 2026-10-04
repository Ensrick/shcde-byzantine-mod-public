# Mameluke R13 — complete nasal guard outward bend

Author correction: the guard still pokes into his nose; bend it outward.
Source: frozen R12 scene and hash in `manifest.json`. Preserve helmet size,
seat, crown proportions, skin tint, beard, sword and all other equipment/poses.

R12 checked only two disconnected nasal pieces. Its zero triangle-overlap
result omitted the fork/rim continuous with the crown shell. `probe.py` now
identifies that shell's bounded lower-front region as well as the strip and
hardware. Front and side red identification proofs cover the entire guard.
The whole crown is not selected or moved. Selection indices are tied to this
source hash; a topology change requires reidentification.

Within the declared region, restore the unbent reference coordinates before
applying a single broad, smooth outward bend. This avoids compounding R12's
nose-envelope bulge. The top forehead anchor remains fixed. Lateral blending
joins the integrated rim to the untouched eye-opening edges. The recipe tries
28, 32, then 36 mm maximum bend and uses the smallest meeting the measured
clearance target; actual movement is recorded separately in the manifest.

Use both selected triangle intersections and signed forward clearance from
the nose's actual front surface. The narrow nose band must contain more than
100 ray samples and at least 6 mm forward clearance at all sampled vertices;
negative clearance is recorded as a failure, not hidden by zero overlap.
This complements visual front/true-side review; it does not prove a complete
animation's fit. All original geometry, UVs, weights, transforms, rig poses
and material bindings are checked before/after saving and reopening. Outside
the declared nasal region the copied helmet's coordinates remain unchanged.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r13/probe.py -Tag mameluke_r13_full_fork_selection
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r13/build_review.py -Tag mameluke_r13_outward_nasal_bend
python art/mameluke/design_r13/compose.py
python art/mameluke/design_r13/backup.py
```

Actual review renders use Cycles and the sprite lighting. The true profile
camera follows the anatomical head axis rather than the horse's axis; the
head is slightly turned in this pose. Inspect all before/after and quarter
views. Saved scene/source/recipe/reviews are in the CRC-verified Downloads zip.
Author review pending; no animation, sprite export or game deployment.
