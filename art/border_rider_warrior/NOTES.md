# Border Rider in the Warrior outfit (review only)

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
- **the skirt, for riding:** the mail and the tunic are split front and back below the crotch (29 seam edges),
  each half on its own thigh, the thigh's share falling to 0.45 at the hem (the rest to the pelvis).
- colours: flat, sampled from the preview (`COLOURS`); the helmet is steel at 0.9 / 0.3, the mail at 0.6 / 0.45,
  Cycles' base at half its brightness (the night's metal standard).

## At render time: `warrior.py`

- `wear(sc, kit, string)` after `build_mounted.build_kit`: the outfit on his rig; his body, legs, feet and head
  hidden, his arms showing only his hands; the felt cap hidden; the cavalry bow on his bow object
  (`recurve_bow.use_model`, BORDER_RIDER.md), its string braced over the recurves, or drawn per frame through
  `string_path`; the slung spear's ties re-found on the outfit's back.
- `drape(sc, kit)` each frame: the tunic and then the mail below the belt pushed out of the horse, the tack,
  his trousers and the ground; the horse and tack win over his trousers (under the seat the skirt goes up into
  his hidden seat); an edge through thin tack (the cantle) lifts both its ends over it; the pushes are smoothed
  along the skirt, so it moves as one semi-rigid piece. No swing yet.

## The review: `render_review.py`, `compose_review.py`

His private atlas's camera, pivot and 57.37 px/m; his atlas renders in Workbench (`render_private_frames.py`,
"a rough Workbench art pass"), so each frame is shown as now (Workbench), new (Workbench) and new (Cycles, where
the metal reads). The atlas's "ride" block is the gallop; the walk is his mounted builder's review gait.

Crossings of the draped skirt (triangle pairs), at the rendered poses:

| Pose | Skirt / horse | Skirt / tack |
|---|---|---|
| Gallop, phases 1 and 5 | 0 | 39, 47 |
| Walk, phases 1 and 5 | 0 | 34, 24 |
| Standing shot, phases 20 and 22 (chest turned) | 0 | 83, 107 |
| Death: 6 (rearing), 12, 24 | 0 | 85, 0, 0 |

Before the drape the skirt crossed the horse by about 140 pairs and the tack by about 540.

Open for the author's OK: textures (Textures.rar), team colour (the red tunic and sleeves are the natural
region), the skirt's swing, the atlas's layer split (the draped skirt lies on the horse), the credits.

## Commands

From the repository root, one Blender process at a time:

```powershell
$base = "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"
pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/prepare_warrior.py prepare_warrior
foreach ($m in "ride", "walk", "shot", "death") { foreach ($v in "new", "now") {
    pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/render_review.py "review_${m}_$v" $m $v } }
py -3 art/border_rider_warrior/compose_review.py
```
