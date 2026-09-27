# Cataphract B3 gear: sheffrator's face-mask helmet

The author (2026-09-27): "I downloaded a thing called medieval mace, helmet and shield, I think these will be
good for the Cataphract." The Cataphract takes its helmet, which replaces Sol's helmet and the procedural point
and mail veil. The set's mace and shield are not used here.

## Source

| | |
|---|---|
| Model | "Medieval mace, shield and helmet." by sheffrator (https://sketchfab.com/sheffrator) |
| Page | https://sketchfab.com/3d-models/medieval-mace-shield-and-helmet-c7edeed324fa46c6b9997bbec36e2b03 |
| Licence | CC BY 4.0 (credited in `CREDITS.md`) |
| Downloaded file | `medieval-mace-shield-and-helmet(1).zip`, 4,475,557 bytes, SHA-256 `af633931ecca954655af34610c2f88be82acfdf851d6cc9b1e01c93b8bfafd9e` |
| What it holds | `source/Homework15_01.fbx` (binary FBX, centimetres, Y up: the mace, the shield and the helmet, one object per piece) and `textures/` with an ambient-occlusion and a normal map per item (1024 px). No colour map. |

The helmet's pieces: `MainCone_Low` (the bowl), `Mask_Low` (the face mask, and a sculpted horse-tail that curves
from the finial down the back to the aventail's hem), `Aventail_Low` (the scale aventail), `Details_Low` (the
finial and the brow's ornament), `Rivets_Low`, `Axis_Low` (the mask's hinge pin).

### Licence handling

- The zip's contents are copied into the git-ignored `gear/_source/sheffrator/`; the author's Downloads folder is
  only read. Everything built from the model stays in `gear/_source/prepared/`.
- The repository keeps only renders of downloaded models (`CREDITS.md`), so no `.blend` holding the helmet may be
  committed: `cat_common.strip_models()` removes it (and the ornate mace) before any save. The builders here save
  none.

## Preparing it: `prepare_helmet.py`

Run once after a fresh download; it writes `gear/_source/prepared/helmet.blend` and `helmet.json`.

- Keeps the six helmet pieces as one mesh; each face remembers its piece (the `piece` face attribute).
- Drops the horse-tail island of `Mask_Low` (182 vertices, the island reaching above 0.34 m): the Cataphract's
  own team-colour plume hangs from the finial in its place, with physics (`cat_common.Plume`).
- Frame: the model's, in metres, Z up, the mask toward -Y. The plume's socket is the finial's top,
  (-0.0053, -0.0119, 0.3855) m.
- Material: the steel of Sol's helmet (`Sol_Cataphract_Helmet`: base (0.35, 0.40, 0.45)) times the occlusion
  map, baked into a colour texture, with the normal map. Polished steel (the author: "All the troops helmets
  should look metallic"): metallic 0.9, roughness 0.3, on the node and in the viewport values; the aventail's
  scales on a copy of the material (`Cataphract_Helmet_Scales`), roughness 0.5, as at 0.3 their rows mirrored
  the key light as a streak. Cycles takes the texture times 0.5 (`STEEL_TONE`), so the key light's reflection
  stays a glint at 57.37 px/m (39 of the helmet's 4,751 pixels at 250 or more, both families at walk 0 and
  gallop 8, facings 1, 3, 5, 7, glints of 4 pixels at most); Workbench shows the colour texture itself (the
  active image).

## Fitting it: `cat_common.HELMET` and `build_helmet`

In the rider's rest pose. The fit was searched over scale, tilt and offset for no crossing of the head (skin,
eyes, brows, inflated by 3 mm) and no crossing of the aventail with the coat, the plates, the body, the arms or
the gorget:

- the model's point between the mask's eyes (-0.005, -0.132, 0.152) goes to the rider's eyes (the skull's centre
  line, the eyes' front, their height: (-0.0034, -0.1064, 1.5333) m), plus (0, -0.05, 0.03) m;
- the helmet is turned to the Head bone's axis, tipped 12 deg forward, and scaled 1.05 times;
- the aventail is lengthened round the back by half (fading to none at the front) and flared toward its hem
  (radius x 1.2 there), so it reaches the coat's collar over the nape;
- measured: the mask 9 mm clear of the face at its closest; the head 3 mm or more inside everywhere.

Sol's helmet is hidden (`br.HIDE`), never edited. The head under the helmet wears a dark padded coif (an
object-level material in our scene), so the mask's eye slits read dark.

## Commands

From the repository root, one Blender process at a time:

```powershell
pwsh -File art/horse/blender.ps1 art/outfits/outfit_cataphract.blend art/cataphract/b3/gear/prepare_helmet.py prepare_helmet
```
