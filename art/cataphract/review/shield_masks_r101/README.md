# R101 native shield team-mask preparation

All sixteen current R100 shield libraries passed isolated native 3D shader
tests. The adapter retains the existing material/socket/texture semantics and
transparency. No sprite is masked by RGB painting or hand selection. There is
no model, texture-pixel, UV, current-actor/action/physics, production renderer,
runtime or game-install change.

## Reproduced gaps

The red eligibility choice used by the R96 pilot recognizes only the exact
`Sprite_Team_Mask_R11` node; other materials fall back to `sprite_team`. It also
replaces the complete output surface, losing a decal's native transparency.
Extended to all current styles, that route fails the fixed-art/background
guard on seven styles. The actual R96 white-flower small-round pilot is not one
of them. `legacy_copy` reproduces this red eligibility decision and opaque
surface behavior on isolated R100 objects; it does not reproduce the whole
R96 renderer or its auxiliary mask channels.

| Affected style | Observed old-route failure |
|---|---|
| `almond_kite/chi_rho_gold` | 5120 fully team field pixels missed; 0 fixed pixels wrongly eligible |
| `almond_kite/crescent_star` | 4610 fully team field pixels missed; 0 fixed pixels wrongly eligible |
| `almond_kite/flower_border` | 4506 fully team field pixels missed; 0 fixed pixels wrongly eligible |
| `sentinel_round/crescent_star` | 0 fully team field pixels missed; 698 fixed pixels wrongly eligible |
| `sentinel_round/tetragrammatic_cross` | 0 fully team field pixels missed; 1013 fixed pixels wrongly eligible |
| `sentinel_round/four_discs_cross` | 0 fully team field pixels missed; 1691 fixed pixels wrongly eligible |
| `sentinel_round/diamond_ring` | 0 fully team field pixels missed; 324 fixed pixels wrongly eligible |

## Corrected isolated adapter

`adapter.mask_copy(source_material)` clones a material and returns the mask
material plus its route label. It uses the single native `Sprite_Team_Mask_R*`
output when present, including R11/R12/R15, rather than assuming one version.
Otherwise it uses the native `team_colour` material flag or existing declared
`team_preview`/`sprite_team` face attribute. Fixed material branches emit black.
Eligibility is emitted in red for the export adapter to consume.

Only the opaque Principled output is replaced with emission. Existing native
transparent shader/mix branches and image alpha continue to determine coverage.
A whole-surface opaque override would hide team-colored background through a
Chi Rho, moon or flower decal. Unknown/unconnected opaque branches or multiple
ambiguous mask outputs stop the adapter instead of becoming a silent mask.

`flat_copy` renders the final native Base Color as unlit emission while changing
only its declared team tint/SHCDE field in the copy. It retains texture variation,
fixed artwork and transparency. This is an independent color-response probe of
the same authored surface, not a lit beauty image or a new team-color design.

The model-derived `sprite_team` face attribute must survive evaluated-mesh
snapshotting. Do not drop the original keyed eligibility UV layer/node or replace
it with a material-wide tag. Do not modify original masks to inflate numerical
coverage. Use this helper through an explicit import path, restrict it to the
verified shields and freeze its SHA with the source libraries in an export recipe.

## Actual checks and visual review

Sixteen fresh isolated appends were rendered at one front view: red/blue/green
native flat color, corrected mask, and legacy red mask. All80 native images
were opened in four original-resolution sheets and read back by `validate.py`.
Every style has nonzero fixed-art and team-field coverage. Native alpha is exact
across all three color probes and the corrected mask. At fully opaque fixed
pixels, color response stays within one8-bit step; fully team-eligible pixels
change by more than64steps (minimum red/blue response87steps). There are zero
team-responsive core pixels missed by the corrected mask. Seven legacy cases
are required negative controls; they were observed, not silently skipped.

These limits exclude silhouette/AA mixed pixels from the binary fixed/team
guard; no claim is made that fractional edge coverage is a universal perfect
mask. Flat/emissive probes deliberately use saturated primary team colors. They
do not change the current .56-depth export proposal or establish in-game tint.

The appended source mesh/UV/shader signatures, original material pointers and
all R100 library hashes remain unchanged. Legacy preparation adds/sets team face
attributes only on temporary appended copies to reproduce the pilot preparation;
no library or actor scene is saved. No new action/motion candidate was produced.

## Reproduce and next gates

Run `run.ps1` with headless Blender4.4; it owns two CPU cores/two threads,
BelowNormal priority, existing OptiX rendering with16samples and a15-minute bound.
Existing logs/images are refused; preserve outputs and choose a fresh owned
trial path before repeating. Then run `py -3 validate.py` from this directory.
The validator reads actual native image hashes/pixels and the frozen libraries.

`receipt.json`, `regression.json`, `self_review.json` and `recipe_manifest.json`
record routes, actual checks, images and frozen inputs. `mask_views_1.png` through
`mask_views_4.png` cover all sixteen styles. `_work` retains logs and raw images;
`backup_manifest.json` records the verified local archive.

Integration is pending: apply the helper in a separate frozen source-native
snapshot export job, verify lit/depth-calibrated front/back/eight-facing team
mask behavior with the current actor and complete actions, then resolve
visibility/death release/contact checks and native bank/variant routing. R97 rest
review and R98 cloth-loop timing remain separate. No new author approval,
production promotion or game acceptance is inferred from this preparation.
