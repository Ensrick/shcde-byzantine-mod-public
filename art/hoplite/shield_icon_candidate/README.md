# Hoplite Chi-Rho shield variant — 2026-10-01

Author requests Chi-Rho iconography and will gather additional random shield patterns.
Current look and animations are accepted, including the R2 three-limb spear climb
(review commit `73e0111`). The game ladder is described as about 30 degrees; the reference
axis and exact sprite alignment remain unmeasured. Leave the accepted motion frozen
until the later game/sprite fit test. No ladder adjustment was requested this round.

Paint-only source: buckle_metal_candidate/hoplite_buckle_metal.blend, SHA
f17d6e84b4ca11e3836cd70d8b1ed469cd8e38ccb559bc8d7493b867cc3be132.
Candidate: hoplite_chi_rho.blend; manifest records its SHA. Source plain shield retained.
The actual target is Byzantine_Left_Forearm_Shield slot 0: 384 paint faces, 432 vertices.
Source selection/UV fit resolves original UVMap: X=1.23u-.3075, Z=1.107v-.5535,
max affine residual0.000000035m. No new UVs or geometry. Original boss/rim/wood/straps
remain unchanged. Nonempty source selection proof was inspected before editing.

Existing mod vector drawing: art/shared_gear/shield_icons/chi_rho.svg and PNG.
It combines chi(X) and rho(P). Historical form reference: The Met Byzantine Censer,
https://www.metmuseum.org/art/collection/search/472757. This is our painted design,
not a claim to reproduce a particular surviving Byzantine military shield.
The symbol is pale ivory, centered around the boss, with a 0.5 by 0.95 m motif canvas.
It is mapped onto the actual front paint UV island. A packed1024 pixel mask makes
future icon swaps independent of shield geometry. patterns.json lists plain and
Chi-Rho; user-supplied additional patterns and per-unit random assignment remain open.
Random choice must stay stable per exact Hoplite across actions and save/load.
No new runtime randomizer is implemented or enabled here.

Fresh source/candidate scene reopen: shield geometry/UVs/weights/modifiers/mount
exact; all other objects/rig/finger channels and protected material graphs exact.
Only shield paint material slot 0 is replaced. The old now-unused paint material
is omitted by Blender when saving; its immutable source is retained. Existing run,
walk and rest action hashes exact. New image is packed. No collision retest is
needed for a texture-only variant; no geometry or motion changes.

Local atlas renderer wrapper preserves default sleeve/helmet/team lighting and
neutralizes only the shield field, then restores the ivory symbol. Mask R excludes
the symbol via the same UV mapping, gated by shield object property; G shield and
B spear are retained. This hook must be used/promoted by eventual production
rendering; it has not changed shared renderers or installed sprites. Without the
mask hook the ordinary face-level team mask would tint the pale symbol.

Checks: 69,142 interior nonteam shield pixels (emblem/boss/rim) differ by at most
1 RGB level between red and blue teams;126,594 field pixels change with team colour.
This does not isolate the emblem from the boss/rim mathematically; actual symbol
and its mask were inspected. Matched close before/after, full figure front/side/
back/quarter, red/blue and all 8 native facings inspected. Native symbol remains
readable around the existing metal boss. Review uses actual Cycles atlas recipes.
No full atlas, runtime, installation or game launch. Pattern awaits author verdict.

Reproduce: source probe.py, render.ps1 -Mode selection/before, Blender build.py
with source model, fresh audit.py, render.ps1 -Mode detail/turn/native, package.py
with bundled Python/Pillow. Blender 4.4 Hidden/BelowNormal/two threads. Receipt
records exact base/config/action/helper/source-icon/frame/output hashes.

## Current candidate: downloaded gold sign, round 2

The author supplies `Red_Chi_Rho_sign.png`, requests no stretching and gold paint
with the shield field retaining team color. [Round 2](round2/README.md) uses the
original PNG packed unchanged, keyed over the existing field at uniform physical
scale. [Review](../review/shield_chi_rho_round2_2026-10-01/changes.md) includes
red/blue and native-size proof. `patterns.json` now points to this candidate;
the ivory scene and its recipes above remain historical round 1. Appearance
awaits author verdict; existing look/motion approvals remain in force.

Gold Chi-Rho round 2 subsequently approved: author "Good work, this will do",
2026-10-01, `a67a16e`. [Two additional reference patterns](patterns_round1/README.md)
recreate the supplied flower/border and crescent/eight-point-star designs without
the obscuring sword/straps. Their appearances are pending review; Chi-Rho retained.

Flower/border and crescent/star approved with "excellent", 2026-10-01 (`e173da6`).
[Two additional cross variants](patterns_round2/README.md) use images4.jpg and the
Icon Bearer four-disc cross; new appearances pending. Earlier three retained.


### Upright team-colored star shield - 2026-10-01

Author supplies `Screenshot 2026-10-01 174839.png` and asks for a team-colored
version of the tilted design. Additional material-only variant:
`art/hoplite/shield_icon_candidate/star_pattern_round1/`, review at
`art/hoplite/review/shield_star_team_2026-10-01/`.
Upright symmetric dark eight-point star with gold scallops/outer stripe;
field and darker border band both follow team color. This color split is the
candidate interpretation and awaits appearance verdict. Original screenshot,
shield geometry/UV/rig, all other materials and motion files unchanged.
Red/blue close comparison, four full-body angles and all eight native facings
inspected; fixed-color pixels differ by at most one RGB level across teams.
Prior three motif approvals and look/motion approvals retained; both preceding
cross variants remain pending until the author's ambiguous approval is clarified.
Stable random selection and production sprite/runtime work remain separate.


### Star readability correction - 2026-10-01

Author: "Excellent, can you make the star pattern a bit lighter and clearer
against the team color?" Round-one star pattern (`1e261e3`) accepted subject
to this requested color correction. Current material review:
`art/hoplite/shield_icon_candidate/star_pattern_round2/`,
`art/hoplite/review/shield_star_lighter_r2_2026-10-01/`.
Only two star tones become lighter blue-gray; physical shape, facets, gold,
artwork alpha, band shade, team mask, all shader graphs, geometry and motions
remain exact. Frozen round-one scene retained. Matched before/after red and
blue, four body angles and all eight native facings inspected. New tone verdict
pending; preceding motion/look and other emblem verdicts remain in force.


### Final art acceptance / game-ready export - 2026-10-01

Author: "excellent, I think that's all the patterned variants and that covers
every animation, the next step is to get it all game-ready". All six patterned
shields are APPROVED, including both crosses and lighter star round 2 (203a225).
Current walk, run, alert/rest, dig/fill, melee heights, celebrate/deaths and ladder
climb are accepted; preserve their existing source motions and completed look.
Author now authorizes final export and game integration. Both beard choices and
stable per-soldier shield variety are included. Plain shield remains an option.
Export work is isolated in shcde-byzantine-mod-hoplite-game-ready, under
art/hoplite/game_ready_r1/. Native ladder fit/descent/destruction behavior still
needs game validation; a missing dedicated fall action is not claimed to exist.
Existing spear audio remains. The earlier shovel/dirt brightness correction is
included as a bounded material export change, with dig/fill motion untouched.
