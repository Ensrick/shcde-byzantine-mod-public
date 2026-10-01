# Border Rider in the Warrior outfit (review only)

**Texture update, 2026-09-30:** the author supplied the original Warrior texture
archive. Maps are extracted under `_source/textures/Textures/Warrior/`; an opt-in
4K textured mounted review is complete. See the
[R4 recipe and review limits](../border_rider/candidates/shared_mount/TEXTURED_HOLD_R4.md).
The flat-color preparation and earlier missing-texture notes below describe the
previous baseline. Its prepared blend remains unchanged; no game atlas was replaced.

The author (2026-09-27): "I downloaded a Warrior OBJ file I was wondering if we could use (minus the spear and
shield) for the Border Rider, we'll need to adjust some elements, but I think it could be good". With it, the
cavalry recurve bow ("a little shorter and bow a little wider for the cavalry bow on the Border Rider").

The Border Rider is Sol's unit. Nothing in `art/border_rider/`, `runtime/preview/` or his other files is edited:
his builders make the scene, the kit and every pose, imported read only, and the outfit is a render-time
override from this folder. It is a review for the author; his atlas is unchanged, and the credits are held
until the author's OK.

## Source

| | |
|---|---|
| Model | "Warrior medieval knight holding shield and sword" by den4ikk669 (CGTrader item 3724786) |
| Page | https://www.cgtrader.com/free-3d-models/character/fantasy-character/warrior-47fafdce-d6b2-40c2-8349-c961ccb165ce |
| Licence | CGTrader Royalty Free License (No AI), read by the lead from Firefox's cache |
| Downloaded file | `Warrior.obj`, 2,200,998 bytes, SHA-256 `e1c8af813980d03032c7629e0e3e3c3c0676e830bde50cd00b0a6842db8ebc55`; its `Warrior.mtl` was not downloaded, and the textures (`Textures.rar`, 280 MB) are not yet in |
| What it holds | one mesh of 38 loose pieces in decimetres, 1.885 m tall, facing -Y, in an A-pose. The preview's spear and kite shield are not in it. |

The copy is in the git-ignored `_source/`; the author's Downloads folder is only read. Everything built from
the model stays in `_source/prepared/`. No `.blend` holding it may be saved: `warrior.strip()` first.

## The fit: `prepare_warrior.py`

varangian-gear's method (`art/varangian/gear/prepare_armour.py`, only read):
- the model's joints (`JOINTS_L`, the spine by height, `HEIGHTS`) give each bone a target; the rider's body is
  posed into the model's stance; each model vertex takes the weights of the nearest posed body point within its
  own limb; smoothed; small pieces rigid; every vertex back to his rest pose by inverse skinning;
- **the face shows:** the model's own head, beard, moustache and hood ride his Head bone. The head is only moved
  (not turned or scaled) so the model's eyes sit on his; his own head, eyes and brows are hidden;
- **the hands:** the model's open hands are left out; his own hands show below its bracers and keep the grips;
- **the skirt, for riding:** the mail and the tunic are split front and back from the belt down (`SPLIT`, 45 seam
  edges; two faces of the mail's front that crossed the middle are cut on it first), each half on its own thigh,
  the thigh's share falling to 0.45 at the hem (the rest to the pelvis);
- **the parting** (the author, 2026-09-27: "add a parting down the middle of his armor? and a gap in the skirt"): the
  split opens into a riding slit (`SLIT`): below the belt each half's middle is drawn toward its own side, 11 cm each
  way, fully open 6 cm below the belt and fading out 24 cm from the middle; the mail and the tunic under it alike (a
  wider gap in the tunic pushed it through the mail). Seated, each half hangs either side of the saddle, and the
  saddle and his legs show between them front and back. It began at the crotch, and then 6 cm under the belt; the
  saddle's pommel and cantle hid both;
- **the tunic under the mail's torso** (|x| < 0.20, z 1.10 to 1.48; 258 faces) is left out: never seen, and in the
  mounted poses it pushed through the mail's chest and belly;
- colours: flat, sampled from the preview (`COLOURS`); the helmet is steel at 0.9 / 0.3, the mail at 0.6 / 0.45,
  Cycles' base at half its brightness (the night's metal standard); the beard and moustache black, (48, 42, 38),
  roughness 0.55 (the author: "can we make his beard black instead of blonde"). The model has no eyebrow pieces (its
  38 pieces: the two beard pieces are the beard and the moustache); its brows are in its textures, not in yet; the
  tunic neutral and team colour (below).

## At render time: `warrior.py`

- `wear(sc, kit, string)` after `build_mounted.build_kit`: the outfit on his rig; his body, legs, feet and head
  hidden, his arms showing only his hands; the felt cap hidden; the cavalry bow on his bow object
  (`recurve_bow.use_model`, BORDER_RIDER.md), its string braced over the recurves, or drawn per frame through
  `string_path`; the slung spear's ties re-found on the outfit's back.
- `drape(sc, kit)` each frame: the tunic and then the mail below the belt pushed out of the horse, the tack,
  his trousers and the ground; the horse and tack win over his trousers (under the seat the skirt goes up into
  his hidden seat); an edge through thin tack (the cantle) lifts both its ends over it; the pushes are smoothed
  along the skirt, so it moves as one semi-rigid piece. No swing yet.
- `tint(team)`: the team-colour materials (the tunic) in a team's colour for the reviews, or neutral for the atlas.

## Team colour: the tunic and the shield

The author (2026-09-27): "Yes to the tunic and sleeves having team color". The tunic (its skirt under the mail, its
hem below it, its sleeves and collar) is one piece of the model: its material `Warrior_Tunic` carries
`team_colour = 1`, neutral albedo 0.67 (sRGB 214) for the atlas's colour pass. With the shield's face these are the
team colour; everything else keeps its colours (the harness, the mail, the trousers, the boots, the helmet). Our flat
colours have no hem pattern: the pattern is in the model's textures (Textures.rar, not in yet); when they come, the
tunic's texture turns neutral keeping its light and shade.

- **The layer:** his writer (`render_private_frames.FrameWriter.frame`) puts every mesh but the horse, `BR_Tack`,
  `BR_Reins` and his own legs and feet (`LOWER`) in the rider layer, `body_horse_archer_top`, and his packer
  (`pack_private_atlas.py`) keeps the horse layer's mask empty. The outfit is one object, so the whole tunic lands in
  the rider layer's mask; so does the saddle shield (not in his horse kit). Note for the layer split (held for the
  author): in the rider layer the far half of the skirt, his legs in the outfit and, at facing 1, the back of the
  saddle shield draw over the horse, which the game draws first. The reviews draw both layers together.
- **The mask pass** (`render_review.py ... layer` and `... mask`): the gallop's and the shot's picks in the rider
  layer only, as his atlas renders them (team colour neutral) and as the team-mask ID pass (the `team_colour`
  materials white, all else black, flat, as his `team_mask.py`; "now" is his own pass). `test_atlas.py` packs the 16
  frames of each into a test atlas with his `team_mask_pixels.from_id` (red at 0.76 where the ID is white) and a
  manifest; `teammask/` compiles `runtime/units/checks/TeamMaskChecks.cs` unchanged and runs it on both.
- **TeamMaskChecks:** now 9,303 red pixels, new 6,881; both PASS (the mask pages agree with their manifests). New is
  lower: most of the tunic is under the mail; its sleeves, collar and hem show, with the shield's face.

## The Chi-Rho shield: `chi_rho_shield.py`

The author (2026-09-27, DESIGN.md): a small round shield with the Chi-Rho in gold on a team-coloured field, on the
Border Riders only. Our own procedural model (the Chi-Rho is a public-domain symbol; nothing downloaded, so no new
credit). Opt-in: only the review's variant `shield` builds it.

- 0.56 m across, 14 mm board, the face domed 15 mm. The face is team colour: its material and object carry
  `team_colour = 1`, albedo 0.67 for the atlas's colour pass (the mask pass would mark it red); the reviews tint it
  as the game's shader does, (1 - m) + m x team with m = 0.76, in palette 1 (red) or 2 (blue).
- The Chi-Rho in gold paint 2 mm proud, strokes 60 mm (3.4 px at 57.37 px/m); metallic 0.5, roughness 0.4, Cycles'
  base at 0.55 of its colour (at 0.8 the gold blew out where the shield faces the key light).
- Iron rim and boss at the metal standard (0.9 / 0.3, Cycles' base at half). On the back two forearm loops and a
  carrying strap.

Where he carries it (the author decides from the sheet):
- **Riding, shooting and falling: at the saddle**, hung from its back on the horse's left haunch (Torso2 frame
  centre (-0.33, -0.58, 0.05)), behind his leg and the bow case, hiding neither from his left. His back is taken by
  the slung spear, and the flank behind his thigh by the bow case (left) and the quiver (right). Searched over 16
  gallop and walk samples; checked at every rendered pose.
- **Melee: on his left forearm**, 60 % along it from the elbow, the forearm 8 cm behind the board, the face out to
  his left. In Sol's melee the rein fist (`build_actions.REINS_HAND`) sits in front of his belly with the forearm
  across it; a shield there cuts through him (about 1,300 triangle pairs). So with the shield the left arm holds the
  reins out at his left side (`HOLD`: the wrist at (0.25, -0.31, 0.34) in the saddle frame, the elbow out, back and
  down, the hand straight on the forearm), a render-time wrap of `Actions.melee_pose` for that arm only; his reins
  then run to that fist. His own checks on it: arms reach, left wrist 0 deg, spear/rider 0.

Shield crossings (triangle pairs, worst over every pose of each state; the walk and the death from 5d3325d, before
the parting):

| State | Poses | Horse | Tack and reins | Rider | Quiver, case, bow, spear |
|---|---|---|---|---|---|
| Gallop (saddle) | 32 | 0 | 0 | 0 | 0 |
| Walk (saddle) | 32 | 0 | 0 | 0 | 0 |
| Standing shot (saddle) | 32 | 0 | 0 | 0 | 0 |
| Melee (arm) | 18 | 0 | 0 | 0 (18 where the loops wrap his forearm) | 0 |
| Death (saddle) | 24 | 14 to 42 from phase 16 | 0 | 0 | 0 |

In the death the horse falls on its left side, onto the shield: from phase 16 it lies under the horse's flank, its
lower edge 5 to 7 cm below the ground line, hidden by the horse in the game's views.

## The review: `render_review.py`, `compose_review.py`

His private atlas's camera, pivot and 57.37 px/m; his atlas renders in Workbench (`render_private_frames.py`,
"a rough Workbench art pass"), so each frame is shown as now (Workbench), new (Workbench) and new (Cycles, where
the metal reads). New is the variant `shield`: the outfit, the cavalry bow and the shield, the team colour in red.
The atlas's "ride" block is the gallop. The sheet: the rider close up from the front, the back and three-quarters
(from above, as the game's camera, so the parting shows over the saddle); the team colour in red and in blue
(gallop phase 1 and shot phase 20, facings 3 and 5) with the TeamMaskChecks counts; the shield alone and where he
carries it; the gallop, the shot and the melee at game scale. The walk and the death are left out of this sheet.
For the author, `review/border_rider_warrior_compact.png` (2404 x 2366) has only the new look: the close-ups from
the front, the back and three-quarters (Cycles); the gallop (phase 1) and the melee (phase 8) in red and in blue from
the front and his left; the standing shot (phase 20) and the death (phase 12, the fall) in red at game scale.

Crossings of the draped skirt with the parting (triangle pairs; variant `shield`, every pose draped in turn):

| State | At the sheet's phases: horse; tack | Every pose: horse; tack |
|---|---|---|
| Gallop (32 poses) | phases 1 and 5: 0, 0; 49, 48 | 3 in one pose, else 0; 23 to 114 |
| Standing shot (32) | phases 20 and 22: 0, 0; 79, 85 | 3 and 4 in two poses, else 0; 61 to 103 |
| Melee (18) | phases 4 and 8: 0, 0; 79, 36 | 0; 31 to 86 |

Before the parting (5d3325d), at the same phases: horse 0; tack 39 and 47, 83 and 77, 62 and 71. Before the drape
the skirt crossed the horse by about 140 pairs and the tack by about 540. The skirt/tack counts move by tens between
runs of the same pose (the push follows the nearest face, and near-ties flip with the scene's turn), so read them as
a range.

Open for the author's OK: textures (Textures.rar), the skirt's swing, the credits. The layer split: below.

## The two layers: `layer_split.py`, `layer_choose.py`, `layer_proof.py`

The game draws the horse layer (`body_horse_archer`), then the rider layer (`body_horse_archer_top`) over it. Sol's
writer (`render_private_frames.FrameWriter.frame`) puts the horse, `BR_Tack`, `BR_Reins` and his own legs and feet
(`LOWER`) in the horse layer and every other mesh in the rider layer, so the outfit's far leg and skirt, the saddle
shield and his quiver and bow case on the horse's far side were drawn over the horse. The lead (2026-09-27): solve it
with a per-facing split, his writer and packer unchanged.

**Per facing, whole parts.** The rider's shot frames (272-527) are drawn over two horse blocks, the standing loop
(944-1199, on its own clock) and the gallop (272-399) (`art/hoplite/CARRIER_HORSE_ARCHER.md`), so rider frames cut where
one horse pose covers them would be wrong over the other. A part moved to the horse layer is drawn in every horse
frame of that facing, posed as that horse block's scene poses it, as his legs are. `warrior.build_parts` splits the
draped outfit into objects (the upper body; each side's skirt below the belt; each leg), synced after every drape.
The movable parts: the legs, the skirts, the saddle shield, the arm shield, his quiver and bow case; fixed in the
rider layer: the upper body, his hands, the bow, the spear, an arrow.

**Method.** `layer_split.py ... measure`: the gallop (16 phases), the shot (every other phase, 16) and the melee (18)
at the 8 facings (400 frames), without antialiasing: the object-ID render of the whole scene (which object is in
front at each pixel), its team-colour pass, and each movable part's silhouette alone and the fixed parts' together.
The rider layer covers the union of its parts' silhouettes; a pixel is drawn wrongly when the rider layer covers it
and the object in front is in the horse layer. `layer_choose.py` counts that exactly for all 256 splits at each
facing, and the team-coloured pixels a split moves into the horse layer, whose mask his packer keeps empty. The split
used: the fewest wrongly drawn pixels among those that lose no team colour (`layer_split.json`):

| Facing | Horse layer adds | Wrongly drawn (400 frames): his rule | The split used | Fewest errors (team colour lost) |
|---|---|---|---|---|
| 0 right-back | both legs, saddle shield, bow case | 24,229 | 4,118 | 2,394 (3,722), also both skirts |
| 1 right | left leg, saddle shield, arm shield, bow case | 28,222 | 2,541 | 1,295 (3,976), also the right leg, both skirts |
| 2 right-front | both legs, saddle shield, arm shield, bow case | 19,629 | 4,293 | 1,259 (2,987), also both skirts |
| 3 front | both legs | 9,536 | 2,243 | 1,363 (974), also the left skirt |
| 4 left-front | both legs, quiver | 15,207 | 4,139 | 1,781 (2,631), also both skirts |
| 5 left | right leg, quiver | 11,278 | 2,351 | 1,804 (3,346), also the left leg, both skirts |
| 6 left-back | both legs, quiver | 16,760 | 3,959 | 2,195 (3,148), also both skirts |
| 7 back | both legs | 9,895 | 608 | 608 (0) |
| All | | 134,756 | 24,252 (-82 %), no team colour lost | 12,699 (-91 %), 20,784 px of team colour lost |

**Proof.** `layer_split.py ... proof` renders the review's phases (gallop 1 and 5, shot 20 and 22, melee 4 and 8) at
the 8 facings, each layer as his atlas renders it, for his rule and both splits; `layer_proof.py` packs each into test
atlases (his layout; the rider mask by his `team_mask_pixels.from_id`; the horse mask empty), reads the frames back,
draws them as the game does (horse layer, then the rider layer tinted by the game's shader in palette 1) beside the
plain render, and flags every pixel where the rider layer is drawn over a horse-layer object that the object-ID
render shows in front (`review/border_rider_layers_proof.png`, `_work/layers/proof.json`). Over the 48 frames:

| | Flagged pixels | Of them inside (not the one-pixel fringe where antialiased layers meet) | Team colour lost |
|---|---|---|---|
| His rule | 15,487 | 9,494 | 0 |
| The split used | 2,530 | 627 | 0 |
| Fewest errors | 1,183 | 272 | 653 |

What is left with the split used, by the object in front: the tack 894, the legs 1,171 (skirt edges drawn over a leg
that is in front), the horse 207, the reins 145, the bow case 66, the quiver 45. His rule's were the horse (8,746) and
the tack (6,505).

Limits: the proof draws each rider frame over the horse frame of the same moment; in the game the shot's rider frames
also run over the standing loop on its own clock and over the gallop, where the moved parts come from each horse
block's own frames (so they stay right) but the rider layer does not bounce with the gallop (as now). The idle and
the deaths take the same split but are not proven here. Nothing is in his atlas yet: his writer would draw each
facing's frames with this membership (a render-time override of `FrameWriter.frame`'s layer sets). Moving the
team-coloured skirts as well (fewest errors) would need his packer to keep a team mask for the horse layer; it zeroes
it now.

## Commands

From the repository root, one Blender process at a time:

```powershell
$base = "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"
pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/prepare_warrior.py prepare_warrior
foreach ($m in "ride", "shot") { foreach ($v in "shield", "now") { foreach ($k in "beauty", "layer", "mask") {
    pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/render_review.py "review_${m}_${v}_$k" $m $v $k } } }
pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/render_review.py review_lone_shield lone shield
py -3 art/border_rider_warrior/test_atlas.py
$w = "art/border_rider_warrior/_work/review"
dotnet run -c Release --project art/border_rider_warrior/teammask -- "$w/now/test_atlas/body_horse_archer_top" `
    "$w/shield/test_atlas/body_horse_archer_top" | Tee-Object "$w/teammask.txt"
py -3 art/border_rider_warrior/compose_review.py
```

The walk and the death still render (`walk`, `death`); the variant `new` (the outfit and the bow without the shield)
too; the sheet uses `shield`.

The two layers:

```powershell
foreach ($m in "ride", "shot") {
    pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/layer_split.py "layers_${m}_measure" $m measure }
py -3 art/border_rider_warrior/layer_choose.py
foreach ($m in "ride", "shot") {
    pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/layer_split.py "layers_${m}_proof" $m proof }
py -3 art/border_rider_warrior/layer_proof.py
```
