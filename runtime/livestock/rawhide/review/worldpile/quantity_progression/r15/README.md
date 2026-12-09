# Rawhide Stockpile quartet, r15

**Status: rejected offline visual candidate.** The author found the hides
looked as though they floated above the Stockpile. The r16 contact trial
addresses the vertical placement and shadow. Nothing here was installed in
SHCDE. This revises the rejected r14 quantity preview, which was
too dark, repeated one hide, lacked visible ground contact, and left the four
stacks too far apart.

The game uses four independent `tile_goods` sprites for this Stockpile square.
The script reads the original floor art from `tile_goods 005`–`008`, with the
same 64-pixel widths, bottom pivots and back/left/right/front assembly order
as the native reconstruction. It draws transparent hide art and contact
shadows *over* those floors; it does not edit the original files. The four
stack centres now make a tighter group while remaining inside their own tile
sprite boundaries.

The sources `hide_a.png`–`hide_d.png` are four high-resolution, transparent
animal-shaped hides on separate thin canvas sheets. `hide_a.png` is the r14
source; the other three are new imagegen variations with different contours,
frayed edges and hide patterns. They were generated with `hide_a.png` as a
style/angle reference and requests for a distinct asymmetric outline, the
same canvas footprint, upper-left lighting and transparent background. The
saved sources, rather than another generation call, are the reproducible
inputs. The script performs a light grade, subtle hide-only color variation,
44-pixel downscale and mild sharpening. It adds an oval diffuse cast shadow
and a thinner contact core under each stack.

Each tile can hold 12 separate hide/canvas sheets. Stockpile quantity fills
the four tiles round-robin: 1 is one hide, 4 is one on each tile, 8 is two on
each, and 48 is 12 on each. Source contours rotate between layers and among
the four piles; the top of each equal-count pile uses a different source.

Reproduce from repository root:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r15/preview_varied_stacks.py
```

Review `_work/rawhide-stockpile-r15/four_stacks_1_to_48.png` from the repository
root, or open the absolute path reported by the script. Outputs include
the six individual native-scale quantity samples, four game-scale foreground
sources and `receipt.json`. The script checks every count from 1 through 48
changes the assembled pixels and every native tile remains 64 pixels wide.
The receipt records hashes of the original floor files and the four inputs.

The quantity-to-game-stage mapping and game import remain unverified. Await
the author's visual decision before converting this preview into deployable
sprites.
