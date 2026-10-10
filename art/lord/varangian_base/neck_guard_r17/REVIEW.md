# R17 neck and upper-chest guard - PROPOSED

Author: "fix the ugly area around the neck where it's clipping by maybe adding some neck armo"; correction: "It's partly the chest too".

Source: approved R16 static cloak/head assembly, frame 660. Protected scene is
`C:/CodexArtBackups/lord-varangian/cloak_drape_r16/v1/Lord_Cloak_Drape_R16.blend`,
SHA256 `02d463f36682b28093e7bd7fbee6f7f5786b5c8e6570574ad57627d066acdd18`.

New single mesh `Lord_R17_Neck_and_Upper_Chest_Guard` wraps the throat and
extends into a short upper-chest bib above the breastplate, beneath the clasp.
96 angular samples, 13 height rings, 1248 vertices/1152 quads, 1.8mm thickness.
Its profile is fitted outside the actual evaluated neck/padding/armor surfaces
with 3.5mm radial clearance where the initial profile would intersect them.
It uses the existing rough helmet gold material without modifying that material.
It attaches to spine_03; source body, helmet, cape, clasp, mace, fingers, rig,
UVs, original weights, material assignments and actions are retained.
This is procedural proposed equipment, not an acquired historical donor or a
claim that this gorget style has been historically authenticated.

## Review and reproduction

Candidate: `C:/CodexArtBackups/lord-varangian/neck_guard_r17/v2/Lord_Neck_Guard_R17.blend`.
The three guard previews use the production Cycles sprite lighting and red team tint,
12 samples, 760x900. The candidate is saved BEFORE preview-only team tint.
Front/side matched source pictures are in the preserved v1 directory.
The v1 guard is retained as a narrower-neck-only trial; v2 extends over upper chest.

From repository root, run headlessly with the existing bounded runner:

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene C:/CodexArtBackups/lord-varangian/cloak_drape_r16/v1/Lord_Cloak_Drape_R16.blend -Script art/lord/varangian_base/neck_guard_r17/build_v2.py -Mode build -Tag Lord_Neck_R17_repeat
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene C:/CodexArtBackups/lord-varangian/neck_guard_r17/v2/Lord_Neck_Guard_R17.blend -Script art/lord/varangian_base/neck_guard_r17/audit.py -Mode audit -Tag Lord_Neck_R17_repeat_audit
```

Use a fresh output/version/tag when revising; do not overwrite reviewed evidence.
`report.json` is the builder receipt; `saved_audit.json` is a separate reopened
comparison and records actual geometry contacts. Geometry finiteness,
nonadjacent self-crossings and original asset/action preservation are checked.
Layered collar/helmet/cloak seam contact counts are disclosed, not converted to
a universal collision pass. The saved scene and all-action fit/cloth need review
before this equipment can be included in sprites. No game installation or export.

## Bounded failure record

The initial read-only probe failed at import because its search path omitted
`art/lord/varangian_base`, which contains `game_team_tint.py`.
No candidate was saved and the source was untouched. Exact first-run logs are
`art/varangian/_scratch/logs/Lord_Neck_R17_probe.log` and `.err`.
The missing module location was found with rg, the path restored, and probe2
completed both matched renders; no desktop/game activity or installed changes.

## Saved audit result and review limits

Reopened comparison preserves 86 original mesh/rig objects, all 182 actions,
29 displayed mesh surfaces at frame660, original UVs/weights/rest rig and material
bindings. New collar has zero nonadjacent self-crossings. Actual static surface
pairs: head16, peasant body698, donor padding52, cuirass231, cloak837, helmet
curtain1054; the three clasp parts have zero collar pairs. These are raw intersecting
triangle-pair counts, not penetration depths or counts of visible artifacts.
Pointwise radial fitting does not prove triangle clearance; broad bottom plate
and helmet/cape layered seams still need fitted trims and moving-action checks.
The proposed static front/side/three-quarter pictures were inspected by Sol.
Author neck-guard verdict is pending. Do not promote this static equipment
proposal as physics-ready, FINAL, rendered sprites, installed or accepted.
