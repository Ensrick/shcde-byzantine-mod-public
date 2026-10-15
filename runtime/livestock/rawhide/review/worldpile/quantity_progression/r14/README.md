# Whole-hide and canvas Stockpile trial (r14)

**Status: rejected game-scale progression, retained as a reference.** The
author approved the idea and shape of an animal hide laid flat on canvas but
rejected this 1–48 preview: it was too dark, the stacks looked like carbon
copies, they lacked visible shadows, and their placement was too spread out.
The r15 trial addresses that feedback. No r14 art was installed or wired to a
game resource.

The previous r13 tied tan parcels were rejected because they blended with
the pale native platform and lacked convincing native lighting/shadows. This
trial keeps native Stockpile `tile_goods 005`–`008` **byte-for-byte unchanged**
and composites only transparent foreground hides over them. The source image
was generated with the built-in imagegen tool using the approved rawhide art
as a material reference and extracted native stockpile goods for angle and
lighting. It depicts one whole animal-shaped hide on a thin canvas sheet.
The imagegen source is `whole_hide_on_canvas_source.png` (prompt and references
in `IMAGEGEN_PROMPT.md`); the script applies only a reproducible foreground
lighting grade and scales it to 46 pixels.

There are **four stack positions**, one on each native stockpile tile. Each
holds up to **12 hides**, making **48 total**. Every group of four adds one
hide to each stack: quantity 4 is one layer across all four positions,
quantity 8 is two, and quantity 48 is twelve. The source already includes
canvas beneath each hide, leaving pale fabric between brown hide layers.
The upper-left surfaces are brighter and the lower/right edges darker.
Adjacent sheets have a one-pixel left/centre/right stagger so the canvas
edges do not form perfectly straight walls.

Reproduce from the repository root:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r14/preview_layered_stack.py
```

Output goes to ignored `_work/rawhide-stockpile-r14/`. The review image is
`four_stacks_1_to_48.png`. Individual joined examples and the 46-pixel
transparent foreground are alongside it. The script checks that all 48
counts produce a pixel change and that the four assembled tile sprites remain
64 pixels wide. It records hashes for the source and untouched native
platform sprites in `receipt.json`.

Visual limitations: the same hide/canvas source is repeated in all four
positions, so outline variation and natural fabric edge variation remain to
be developed. The exact game quantity-to-visual-stage mapping and import path
remain unverified. Author approval of the full progression is required before
turning this into game assets.
