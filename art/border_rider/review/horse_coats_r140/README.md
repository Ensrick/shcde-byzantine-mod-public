# Border Rider: current six-coat preview R140

Author, October9: “Make sure we track all of that. The horse variants should be
an easy fix, show me them with all the horse variants they should have.”

State: **PROPOSED current-model appearance review; not exported or installed**.
The six existing recipes are Bay, Black, Iron Grey, Chestnut, Palomino and White.
No new texture generation, sprite painting, geometry, poses or animations.

The source is the exact equipped R137 upright relaxed idle frozen by
`art/border_rider/game_ready_r138/inputs.json`. Its SHA256 remains
`ed2dd6841af89bd61cb87a744b489a04164df290748f57feddfeb3e79d7e10c3`.
The current rider, round shield, lance, cape, tack and team tint are retained.
This static preview does not certify the known bow-action/back-lance defect.

Two native Cycles views show all six coats under identical lighting, projection,
pose and scale. The sheets use a shared crop/scale across all coats and preserve
the rendered pixels. Individual full-body transparent PNGs are in `frames/`.
The manifest records source/recipe/texture/render hashes and preservation checks.

## Repeatable material adapter

Use the existing `art/horse/kenchoo_coats/six_coats_r49/material_coats.py` selector.
The frozen display horse retains the native rest horse and identical topology,
UV order and weights. Compute semantic mane/tail/muzzle/hoof attributes on the
native **rest** mesh, then copy those verified vertex attributes to the display
mesh. Do not infer hair from its deformed world pose.

Start every coat from a fresh copy of the source material. The four-coat helper
mutates an already named coat material; reusing that seed would accumulate tint
or carry another coat's albedo into Palomino/White. Source texture files and
normal/roughness/metallic links remain intact. The established Black recipe
intentionally reduces broad specular wash; no new Black shader change is made.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/border_rider/review/horse_coats_r140/render_preview.py -Tag br_r140_six_coats
python art/border_rider/review/horse_coats_r140/compose_preview.py
```

These scripts never save over a source scene, change game files or invoke an
action builder. Checks establish static preservation, not continuous animation,
runtime selection, recruitment or save/load behavior.

## Tracked outstanding delivery

| Item | Current state |
|---|---|
| U-BOR-01/06: doubled/flickering shooting | Lower-layer duplication reproduced; exporter correction proven on two opposite facings. Full corrected bank and author game verdict pending. |
| U-BOR-03/06: stowed lance through horse | Confirmed. Axial-only slide rejected as too high; mount correction and whole bow/gait clearance remain pending. |
| U-BOR-04: six coats and seven round shield patterns | Existing material sources; this six-coat current-model preview. Full banks, independent random-first remaining-pool selection, exact persistence and deployment pending. |
| U-BOR-05: explicit attack order uses bow | MountedHybrid0.1.2 installed for a reviewed bounded trial; live pursuit/contact/cancellation/wall and stock/save verdicts pending. |

The seven round shield patterns are Chi-Rho, Flower Border, Crescent/Star,
Tetragrammatic Cross, Four Discs Cross, Scalloped Star and Diamond Ring. Their
independent selection must not silently change Cataphract's existing four-coat,
two-weapon, seven-armor distribution. The rejected teardrop is not current scope.
U-BOR remains open until every required part and the current installation have
the author's distinct acceptance. [Controller install and rollback](../../../../runtime/mounted-hybrid/INSTALLED.md).
