# How SHCDE's native Stockpile sprites form a pile

This is a reconstruction from the **unaltered** local `tile_goods` extraction,
checked against the existing in-game stockpile screenshot. It replaces the
rejected `quantity_progression/r11` and `r12` rawhide mockups as our layout
reference. Those mockups laid rawhide over `tile_goods 005`–`008` and cut a
finished pile into four vertical regions. That slicing does not reproduce the
game's four overlapping tile sprites. The new `quantity_progression/r13`
trial instead builds four independent 64-pixel sprites and uses `005`–`008`
only as their individual floor layers; whether those are the appropriate
long-term floor sprites still needs visual review.

## Verified placement

Every one of the extracted 1,032 `tile_goods` sprites is 64 pixels wide. The
Unity sprite metadata gives every sprite the same pivot: **32 pixels from the
left and 16.5 pixels from the bottom**, regardless of sprite height. A visual
stage uses four consecutive sprite IDs. In each four-ID group:

| Group offset | Role | Tile image left | Tile image bottom |
| ---: | --- | ---: | ---: |
| `+3` | back | 32 | 150 |
| `+1` | left | 0 | 166 |
| `+2` | right | 64 | 166 |
| `+0` | front | 32 | 182 |

The 2×2 isometric grid shifts tile origins 32 pixels sideways and 16 pixels
downward. For each sprite, draw it at `(left, bottom - sprite_height)` on a
transparent 128-pixel-wide canvas, in back → left → right → front depth order.
The left and right images do not overlap each other in the tested groups.
Each sprite brings its **own ground surface, goods, silhouette and occlusion**;
there is no common floor that should be laid behind all four. The side sprites
have complementary transparent cutouts. The front sprite can be small, while
the back sprite can contain most of the tall pile. They are depth layers on
four adjacent world tiles, **not four rectangular crops** of a final picture.

The native groups tested this way form coherent wood, stone, iron and pitch
piles from sparse to full. Wood has 48 extracted groups (`009`–`200`), stone
has 48 (`265`–`456`), iron has 48 (`713`–`904`), and pitch has 15 (`201`–`260`).
Groups appear in full-to-sparse order in the atlas; **the game's precise
quantity-to-visual-stage thresholds have not been verified**. Stage numbers
here label atlas appearances, not inventory counts.

## Game-image cross-check

The existing screenshot at
`runtime/livestock/rawhide/review/worldpile/actual_shcde_stockpile_reference_20260924.png`
contains two wood stacks with the same appearance and a stone stack. Direct
native-size reconstruction matches the visible forms at these screenshot
coordinates:

| Screenshot pile | Four source sprites | Visual stage | Screenshot top left | Masked grayscale correlation |
| --- | --- | ---: | --- | ---: |
| Wood | `tile_goods 137`–`140` | 16 | `(208, 69)` | 0.87350 |
| Stone | `tile_goods 301`–`304` | 39 | `(304, 86)` | 0.76848 |

The script checks these matches automatically. Surrounding buildings, baskets
and barrels obscure or flank parts of the in-game piles, so the correlation
is not expected to be 1.0. The comparison establishes the **spatial assembly
and native 1× scale**, not the inventory-to-stage mapping or a general runtime
render hook. With the tile anchors fixed, the script also tries all **24 ways**
to assign each four-sprite group to back/left/right/front. The role order
above ranks **first** for both screenshot examples. The runner-up correlations
are 0.76093 for wood and 0.70976 for stone, versus 0.87350 and 0.76848 for
the chosen order.

## Applying the method to rawhide

1. Design each rawhide appearance as a coherent 2×2-tile pile, with the
   approved loose hides and tied bundles scaled against the reconstructed
   native piles at **1×**, not only against a zoomed concept illustration.
2. Produce four **64-pixel-wide, transparent tile sprites per appearance**:
   back full/upper mass, complementary left and right portions, and the front
   tile with the nearest ground/contact detail. Keep the pivot at `(32, 16.5)`
   from left/bottom for every variable-height sprite. Model or paint the
   four tile contributions as depth layers from the same scene; do not split
   a flattened pile into four vertical slices.
3. Assemble those four sprites with the exact native offsets above. Reject
   any appearance with floating hides, mismatched edges, contradictory shadows
   or a disconnected silhouette. Check the sparse, middle and full stages at
   native size beside wood, stone, iron and pitch.
4. Only after the **visual quartet** passes review, map quantity thresholds
   and resource sprite IDs in the game. The current source does not establish
   that mapping. Installation and in-game acceptance are separate gates.

## Reproduce the evidence

From the repository root:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/native_four_tile_method/reconstruct_native.py
```

The script checks all native pivots, reconstructs representative stages,
compares wood and stone to the existing screenshot and writes a JSON receipt
plus review images to ignored `_work/rawhide-native-four-tile-method/`. It
does not modify the game, the extracted Firefly sprites or the rawhide source.
The source extraction and screenshot hashes are recorded in that receipt.
