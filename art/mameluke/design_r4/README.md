# Mameluke R4 — queued equipment corrections and sash fit

Source: frozen R3 scene, SHA256
`bf2cf94c85ae955d2f882a24b18794f50140eb362426293617f8ca3015514f09`.
This is the private `art/mameluke-design` worktree. No runtime, sprites or
Cataphract/Border Rider source files change.

## Current isolated correction: sash

Author: “Tighten the sash around the waist, make it thicker on the hips and
tighter towards the midriff belt area, and keep it tighter on his body.”

`build_sash.py` creates a separate sash-only scene from the frozen baseline.
The 4,752 wrap vertices follow ray intersections with the actual posed chest
and waist surfaces, mapped back through the unchanged pelvis skin transform.
Top edge has 5 mm nominal clearance;
hip edge has 13 mm plus fuller folded relief. Existing vertical extent,
pelvis binding, thickness modifier and team cloth material remain.
This is a bounded radial edit, not a pose or finger change. Cast inward from
outside the body to find the outer armor, not an inner lining. Bridge small
plate gaps with adjacent measured radii (117 of 4,752 rays fell into source
mesh gaps in this pose). The initial rest-space fit looked
close in images but had intersections; it is superseded by the posed fit.
The committed `sash_body_selection.json` records the 1,065 selected original
chest/waist vertices, so rebuilding does not depend on the old R1 scratch map.

Run headless from this checkout:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r4/build_sash.py -Tag mameluke_r4_sash_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r4/audit_sash.py -Tag mameluke_r4_sash_audit
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r4/render_sash.py -Tag mameluke_r4_sash_render
```

Then run `compose_sash.py` with the bundled Pillow Python. The manifest hashes
the saved scene; media receipt hashes the actual review renders. Static
contact diagnostics compare the old and new sash against the equipped armor.
Check front, side, rear and quarter images independently of those numbers.
Animation fit and author approval remain pending.

Saved-scene checks: all 98 baseline mesh geometry/UV/weight fingerprints,
both rigs' rest and pose matrices, and 100 original mesh/rig world transforms
are unchanged. All referenced images remain packed or reachable. Static
chest/waist triangle intersections fell from 1,128 to 33; intersections with
the complete outfit fell from 1,516 to 162. These are diagnostics, not a
zero-contact certificate: the unremoved strap/hardware and small remaining
contacts need further work with the queued outfit corrections. No motion
coverage or game testing is claimed.

The rear review gives the clearest view of the taper; the horse's head and
old shield partly obscure the front and side. The old diagonal strap is
deliberately retained in this isolated comparison. It still crosses the
sash; its already-requested removal is tracked below, not silently approved.

## Other requests preserved, not part of the sash-only candidate

The diagonal belt and its fittings are now removed front/back in the separate
`../design_r5/` candidate. R4 comparison images remain the original sash-only
history, with the strap visible. R5 is the current belt-removal review.

- Slightly soften dark leather sheen; remove diagonal front/back shoulder belt.
- Correct inherited fist/grip and sabre orientation; remove collar patch.
- Fit the downloaded plain round shield; match horse armor's leather finish.
- Fit Nordwar Fantasy scale shoulders, gauntlets and boots, retaining original
  lamellar chest geometry and dark leather look.
- Previously rejected oversized eagle helmet remains unresolved.

`contract.json` records the batch. `selection.json` contains the verified
419-vertex / 534-face shoulder strap selection. `foundation.py` is an unrun
multi-part prototype, not evidence of completed corrections. Donor preparation
scripts and `asset_inventory.json` preserve actual imported meshes and hashes.
The private `_source` and `_work` folders are excluded from Git.

## Donor provenance for the later equipment fit

Fantasy scaled armor by **nordwar**, **CC BY 4.0**:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276
Downloaded `fantasy-scaled-armor.zip`; selected shoulder/limb pieces will be
adapted and rigged. Retain attribution in a distributable asset manifest.

Plain round shield: author's `VikingShield.fbx` with matching PBR archive.
Creator/page/license remain unidentified in the existing ledger; keep it
private until recorded. Do not invent a Seljuk identity or license.
