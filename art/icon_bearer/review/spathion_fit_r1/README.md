# Icon Bearer: shared spathion fit — current R3

**State: 3D-APPROVED equipped fit, 2026-10-09.** Author: “Good good!, approved”,
after the eight on-model angles and two attachment closeups. The frozen R3
geometry and fit are accepted; see `APPROVAL.json`. No sprites or game files
changed. The accepted shared R11 shape is fitted to the Icon Bearer first.
This is separate from approval of the current installed attacks and cloth.
R1's hand fit was sound, but its opening measurement selected the belt strap;
see `OPENING_REVIEW.md`. R2 remains the fit checkpoint in `r2/`. R3 responds to
the author's oversized-grip report with a unit-local hilt 20% shorter/narrower
and 12% shallower. Blade, guard, sheath, hand pose and mounts are unchanged.
Current previews include the supplied sheath from four angles and detail views:
see `r3/REVIEW.md`, `r3/receipt.json` and `CURRENT.json`.

## Inputs and protected work

- Shared asset: `art/shared_gear/spathion_r1/byzantine_spathion_r1.blend`, source
  integration documentation commit `230f064c`. Author accepted its R11 shape
  as “Good enough”; that shared source remains unchanged. R3 adjusts only the
  fitted unit's hilt, not the shared file.
- Approved relaxed/alert idle: `D:/CodexArtReviews/icon_bearer_idle_r89/icon_bearer_idle_r89_LOCAL.blend`,
  SHA-256 `c4e97791e17ac8c180884ab502967636128a77d6d4204d802ab6d459f943c218`.
- Static preview frame 265, existing approved pose. Model, hands/fingers,
  original mesh/UV/shape-key data, rig rest, action channels and outfit retained.
  The saved source is never overwritten.

## Fitting method

`fit_adapter_r2.py` appends both shared roots. The actual calibrated right-palm
point is resolved on this scene, expressed in the old sword's local frame, and
used as the new grip anchor. The source has its broad blade/guard direction
along X; the old Magpie has it along Y. A rigid 90-degree axial conversion
preserves the current blade direction and roll in the hand without turning the
wrist, changing fingers, stretching or rescaling the sword.

The scabbard is independent. Its mouth is aligned with the measured complete
opening ring of the old left-hip leather tube, with the short strap explicitly
excluded; the shared mouth is at local Z=.096m, not at the root. A unit-local
leather bridge joins the original belt endpoint to the new suspension hanger.
Existing sword/scabbard objects remain intact as transform
parents and are hidden in this proposal. This retains their established hand
and hip motion rather than inventing attachments at bone tips.

The new shared geometry is used at scale 1. The old gear remains recoverable.
No production object names, action selectors, cloth caches, exporters or
render handlers are changed. Existing approved source cloth remains the source
of this review; this is not a new cloth bake around the new scabbard.

## Reproduce

From the repository root, run headless Blender 4.4:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python 'art/icon_bearer/review/spathion_fit_r1/build_review_r2.py'
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python 'art/icon_bearer/review/spathion_fit_r1/team_preview_r2.py'
py -3.13 -X utf8 -B art/icon_bearer/review/spathion_fit_r1/compose_review_r2.py
```

The builder refuses to overwrite its saved candidate. Choose a new owned round
for another fit, or use the adapter in an independently loaded approved source.
It renders matched before/after and five equipment views plus palm/hip closeups.
`r2/receipt.json` records input/output hashes and exact check coverage. The native
proposal is on D: under `icon_bearer_spathion_fit_r2`; the compact images and
recipe are in this tracked folder. Original approved scenes and their physics
inputs remain the authoritative regeneration sources.

Neutral and red-team comparisons use matched cameras/poses in Cycles with the
saved scene lighting. The temporary red palette preview applies established
.94 mask strength and current .374 cloth scale in the 3D materials; it never
saves those presentation changes into the candidate. This approximates the
palette appearance for review; it is not a screenshot or in-game color verdict.

## Promotion still required

The static equipped fit is approved. Next apply this mapping to each approved action
and check the complete idle, walk/run, both attacks, cheer and both deaths.
The longer/wider blade and changed suspension fittings need fresh body, ground
and cloak clearance checks. Adapt and verify draw/sheath/drop visibility and
native render handlers before sprite export. Do not run a production exporter
on this review scene: existing exporters still target the old gear names and
may change their visibility independently of the new child objects.

This approval covers the equipped R3 look. Complete-action integration,
exported-bank and installed-game states are not inferred from it. `U-ICO-01`
remains in QA. Original build/review receipts retain their pre-verdict states;
`APPROVAL.json` and `CURRENT.json` record the later author verdict.
