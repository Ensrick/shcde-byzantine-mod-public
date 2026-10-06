# R90 — Cataphract teardrop shield option for the Border Rider

> **Rejected by the author 2026-10-05: "I changed my mind on that shield, keep him with a round shield. This one clips too much." The Border Rider keeps the round Chi-Rho shield; R90/R91 stay as history only.**

This is an alternate shape, retaining the Border Rider's round shield option.
The source is the Cataphract's accepted pointed teardrop and nine accepted
designs in `art/cataphract/shields/teardrop_review_catalog.json`. No new artwork
or Cataphract body is substituted.

Append only the donor anchor, board and paint objects after verifying the donor
blend hash. Transform its native forearm anchor to the current Border Rider
shield carrier, uniformly scale to a 70 cm face height, and retain the current
forearm straps. Only the round wood and rim are hidden in this audition. The
rider, horse, original fists and approved body motions are protected. Preserve
the source board's UVs, surface texture, team-field depth and fixed motifs.

Reproduce with the headless wrapper from the repository root:

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/teardrop_option_r90.py `
  -Tag border_rider_r90_teardrop -TimeoutSec 1800
```

The initial fitting probe checks 64 representative equipped samples across all
eight standing shot aims. The rear uses its separately approved source, not a
rotation of the forward shot. Body and original material signatures must stay
unchanged. A passing probe is not exhaustive action/cloth clearance or visual
approval. If any guard fails, preserve the diagnostic and do not promote it.

The front, side and quarter native renders show the Chi-Rho option; the nine
pattern images use a common pose, camera and lighting. This art audition does
not change runtime randomization, stats, export or installed assets.

Outcome: all 64 representative equipped samples pass the existing human-motion
guards, with zero shield contacts against bow, string, arrow, torso and horse.
The donor face is 70 cm high and has a 4 cm normal clearance allowance to
accommodate its curvature on the original forearm mount. No extra pitch is
needed. `fitting_parameters.json` records the bounded fitting trials; the
initial 0–1 cm allowance was insufficient and was rejected.

`fitting_views.jpg` shows three native views. `pattern_gallery.jpg` shows the
nine accepted Cataphract designs. `fit_probe.json` and `media_receipt.json`
record the protected source geometry/materials, exact donor/catalog hashes,
contact checks and output hashes. Author appearance review is pending.

This is representative clearance, not a claim that all actions, variants or
cloth are finished. The R89 moving-cape audition adds this option by transporting
its face with the exact original round-shield carrier transforms. The round
shape stays available in the source bank; runtime shape selection is separate.

## R90b: Chi-Rho gallery tile re-rendered (Claude, 2026-10-05)

`chi_rho_gold.png` (and so `pattern_gallery.jpg`) showed only the forearm strap.
Cause: the catalog loop hid the Chi-Rho objects on the first tile, and on the
Chi-Rho turn rendered the previous tile's already-hidden objects. The fitting
itself was unaffected; `chi_rho_front/side/quarter` and `fitting_views.jpg` are
correct. R90 files and receipts are left byte-identical.

`teardrop_chi_tile_r90b.py` (same blend and wrapper as above) renders
`chi_rho_gold_r90b.png` plus a control `chevrons_white_r90b.png`; protected
geometry and material signatures pass. `compose_teardrop_r90b.py` (system
Python) verifies every R90 tile hash, checks the control against R90's tile
(max channel delta 1, no pixel over 8) and writes `pattern_gallery_r90b.jpg`,
which supersedes `pattern_gallery.jpg`. Receipts: `chi_tile_r90b_receipt.json`,
`media_receipt_r90b.json`. Author appearance review pending; not installed.
