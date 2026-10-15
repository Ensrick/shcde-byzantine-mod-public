# Rawhide four-tile Stockpile pile, quantities 1–48

> **Rejected after review.** The proposed four-piece composition was not
> verified against an actual in-game pile and does not line up as a coherent
> resource stack. Do not use it as a native layout reference.

This replaces the rejected `r10` one-square tower. Native Stockpile resources
are **one complete pile made from four adjoining 64-pixel tile sprites**. The
local `tile_goods` extraction demonstrates the same four-part pattern for an
empty platform and for sparse/full stone and iron piles. The tile order is:

| Position | Native empty-base sprite | Relative bottom pivot |
| --- | ---: | ---: |
| Back | `tile_goods 008` | `(64, 150)` |
| Left | `tile_goods 006` | `(32, 166)` |
| Right | `tile_goods 007` | `(96, 166)` |
| Front | `tile_goods 005` | `(64, 182)` |

`preview_four_tile_stack.py` first composes the entire proposed rawhide pile on
this 128-pixel-wide platform, then cuts its image into seam-matching 64-pixel
parts. Edge parcels are intentionally cropped in the left and right sprites;
the four exported parts are then reassembled for review. This mirrors the
structure of the native art, although the **game's exact frame index and
quantity mapping remain unverified**.

The approved `r8` first hide is SHA-256 checked and used with the two other
distinct loose-hide forms. The approved `r4` parcel is used for every complete
group of four hides. Hides and parcels are 29 and 31 pixels wide at game scale,
respectively; post-reduction contrast/sharpening makes the folds more legible
without hardening the frayed alpha silhouette. One location holds the 1–3
loose-hide stack, becomes a parcel at four, and the next location begins.
Nine locations fill the four-square platform at 36; 37–48 add loose hides
above them.

The script reads Firefly's base sprites from the local extraction and writes
only to ignored `_work/rawhide-stockpile-r11/`. No native pixel art is copied
into the tracked repository and nothing is installed in the game. Run from
the repository root:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r11/preview_four_tile_stack.py
```

Review the animated `rawhide_1_to_48_four_tile.gif`, the two numbered contact
sheets, and `cut_and_join_01/04/36/48.png`. The latter show each of the four
cropped tile sprites beside its complete reassembly. Their relative art
placement follows the native sparse Stone filling pattern, but this is still
an offline art preview. In-game stockpile QA and atlas export are later gates.
