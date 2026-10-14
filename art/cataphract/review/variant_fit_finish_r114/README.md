# Cataphract R114 cuff, shield contact and finish correction

2026-10-14. **Self-reviewed proposal; author verdict pending. No game installation.**
This responds to the five specific faults in the R113 static review. R113 media,
native inputs, original approvals and rejected attempts remain preserved.

| Author correction | Proposed result / review |
|---|---|
| Scale armor does not meet the left wrist | Fit 134 existing inner and 202 existing outer distal cuff vertices to the actual original wrist; original fists, joints and skin weights unchanged |
| Small round shield floats off the arm | Forearm-bone mount, preserved round board/rim, actual palm-channel handle plus leather forearm band and board links; old offset grip retained but hidden |
| Black too bright, other colors good | Dedicated Black native team-material depth0.43 in linear albedo; native game palette unchanged, seven other team settings untouched |
| Gold designs should be white for Yellow | Fourteen explicit gold-art designs get a dedicated fixed-pigment shader branch; non-gold white/blue detail, team field, UV and alpha preserved |
| Fire-gilded lamellar desaturated; helmet differs | Lamellar gold eligibility strengthened2.5x, helmet gold made paler with0.018 luma lift; accepted scale-gold recipe and regular steel preserved |

## Author review images

- [Fitting before/after](fit_before_after.jpg): source above, candidate below,
  front, shield-hidden cuff diagnostic and three-quarter view.
- [Gilded before/after](gilded_before_after.jpg): previous/adjusted lamellar,
  previous scale/adjusted helmet with retained scale finish.
- [Black before/after](black_before_after.jpg).
- [Yellow white exceptions](yellow_white_exception_C.jpg): previous/adjusted
  pairs for every affected shield; source gold on left, white on right.
- [Four complete armor/finish assemblies](armor_variants.jpg).
- [All team colors on the actor](armor_all_team_colors.jpg).
- [Native full rest fitting loop](fitted_rest.gif),3.6 seconds; the original
  complete action sampled at10fps for review. Three decoded pages were inspected:
  [1](rest_decoded_1.jpg), [2](rest_decoded_2.jpg), [3](rest_decoded_3.jpg).

Complete corrected shield palettes:
[teardrop1](almond_kite_corrected_C_1.jpg),
[teardrop2](almond_kite_corrected_C_2.jpg),
[round1](sentinel_round_corrected_C_1.jpg),
[round2](sentinel_round_corrected_C_2.jpg),
[triangle1](long_kite_corrected_C_1.jpg),
[triangle2](long_kite_corrected_C_2.jpg).

## Frozen source and geometry

Approved R111 gentle rest actor, SHA256
`f9f31c051c2bbdcdf8e19958ce241633337d552cbac1a736d2ff62331d66491d`,
is unchanged. The saved fitting candidate is
`_work/Cataphract_Left_Cuff_Round_Shield_R114A.blend`, SHA256
`3f2e72fba4062c57495ca05e4854e14c03881660440cd1b6d76396cafec97772`.
Its geometry authority is fit_receipt.json and native_verification.json.

The left cuff is identified by actual skinned geometry, wrist axis and visible
welded boundary loops, not arbitrary origin or an older right-hand patch. A
diagnostic weld map groups split UV vertices; the real mesh is never welded.
Original rings fit to an actual original-wrist triangle section; harmonic
displacement fades to fixed geometry110mm proximal to the wrist. An independently
checked linear skin inverse maps those world targets back into the existing bind
mesh. No finger, wrist or elbow posing occurs. No left visibility restoration
was needed. UVs, topology, material indices, all vertex weights and the complete
original hand coordinates are verified against a fresh source reopen.

The round mount uses the actual native lowerarm_l frame with bone-tail parenting
compensation. Board/rim size, geometry, pattern and orientation are retained;
their position changes. The original unsuitable rear grip is not deleted. New
leather grip/support curves are parented to the same rigid forearm mount, using
an original leather material. Their contact is intentional and separate from
rigid board/rim clearance. This correction does not replace the separate teardrop
carrier or death-ground drop behavior.

Twenty-five native phases span the entire3.6s gentle rest: outer cuff maximum
distance6.03mm, forearm-mount matrix error1.20e-7, zero reported local hand/board
surface crossings. A second check samples seven equipped phases against all35
visible body/horse/armor/cloth targets: no reported board/rim triangle crossings;
actual grip-bar center lies within3.52mm of the original hand surface. These are
finite surface/proximity checks, not continuous collision or clinical anatomy
proof. New author approval and other-action/loadout propagation remain open.

## Materials and conditional export

materials.py contains the model-authored rules. Original texture files, UVs,
roughness/normal maps and source shader graphs are not overwritten. Temporary
or dedicated material copies are rendered in headless Cycles with the same
Hoplite sprite lighting. Native team masks preserve original transparent branches;
encoded-RGB game remapping uses those 3D masks, not a manually painted sprite mask.

Black has a separately rendered neutral beauty bank with darker team albedo.
The source game's Black RGB entry is not modified. Yellow has a separate native
fixed-art shader: a gold-pigment key in the fixed branch converts only gold to
gray/white. The source texture's red background key and native team eligibility
remain independent. Blue/white/black fixed art remains on its original branch.
The failed B approach (white multiplier on already-gold textures and indiscriminate
desaturation) remains preserved; C is the actual corrected review.

All other shield-team PNGs are the exact retained R113 results. Black uses23
dedicated native B passes; Yellow uses14 corrected native C passes. Other Yellow
white designs remain unchanged. Gold shield art for other teams stays gold.
These owner-color exceptions must select dedicated atlas/material banks during
export/runtime routing; ordinary single-bank palette remapping cannot turn fixed
gold white for just Yellow. Select using the current owner color, including an
ownership change. Do not save Yellow/Black as a permanent cosmetic recruitment
choice or alter other units' native palette. This task prepares the art/recipe;
it does not implement that routing or change the recruitment pools.

The regular helmet retains approved R108 steel. Only gilded copies are adjusted.
The lamellar mask previously blended too much source steel into gold; the new
clamped2.5x eligibility preserves leather while increasing gold saturation.
The helmet has a different source metallic fraction/albedo: its copied gold
ratio is1.55/1.10/.47 and gray luma lift.018. Scale retains the R113 gold recipe;
texture wear, geometry and source roughness remain. Matching horse armor is
included. The proposed gilded mace follows its armor finish in these views;
regular dark-steel mace and weapon geometry are unchanged.

## Tracking and limits

R113 is rejected only for the reported fitting/color details, not every earlier
shield/action approval. R114 is PROPOSED art review, not an accepted unit or an
installed repair. full-action transfer to other natives, rare idle, lance/mace
actions, all shield hardware/drop cases, atlases, conditional bank routing and
in-game acceptance remain separate. Existing variant-selection audit stays
historical; this task makes no runtime or balance change.

INCIDENT.md preserves preparation failures and the actual visual rejection of
the first Yellow approach. self_review.json lists actually inspected media;
backup_manifest.json identifies a verified private candidate/raw-review backup.

## Author verdict, 2026-10-14

**3D-APPROVED shown R114 corrections.** “Excellent! That all looks fantastic. I think we're all set for in-game now”
Exact candidate, material recipe and four shown media are frozen in author_approval.json. This supersedes the pending verdict above. Continue approved-source sprite and variant integration; no updated sprites have yet been installed and game acceptance remains pending.
