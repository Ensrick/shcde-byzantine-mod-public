# Rawhide four-tile stockpile trial (r13)

**Status: rejected by the author.** The tan bundles camouflaged against the
pale platform and did not match native lighting or shadows. This record is
kept only to explain the verified four-sprite composition method. The new
whole-animal-hide/canvas trial is in `../r14/`. Nothing here was installed or
mapped to a game resource ID. The previous r11/r12 flat-image slicing was
also rejected.

The main review image, `assembly_explained.png`, puts unmodified native stone
sprites above a Rawhide trial. Both use the same 2×2 stockpile tile positions.
Each column shows a source sprite and the pile after that sprite is added;
the red outline marks the latest contribution. Native stone IDs are 304
(back), 302 (left), 303 (right), 301 (front). The matching Rawhide sprites
are independently built and all 64 pixels wide. **They are overlapping depth
layers, not rectangular slices of a completed picture.**

The trial uses the approved first hide and the existing two/three-hide and
four-hide parcel art. For quantities 1–3 it shows loose hides. At four it
switches to a tied parcel of four. More parcels spread across the four world
tiles; the tentative 37–48 stage adds loose hides above them. Each Rawhide
tile has its own floor from native `tile_goods 005`–`008`, local contact
shadows and goods. The floors are a *visual trial*; the appropriate game
resource integration has not been established. The exact native
quantity-to-visual-stage thresholds are also unverified.

Run from the repository root:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r13/render_depth_tiles.py
```

The script verifies that all 48 quantity values produce different assembled
pixels and that each individual tile sprite remains 64 pixels wide. It checks
the hash of the approved first hide, never edits source art, and writes the
review images and receipt to ignored `_work/rawhide-stockpile-r13/`:

- `assembly_explained.png`: step-by-step native and Rawhide tile assembly.
- `rawhide_vs_native.png`: Rawhide quantities 1, 4, 12, 24, 36, 48 at native
  1× size, enlarged, and beside unmodified native wood/stone/iron/pitch piles.
- `four_tiles_XX.png`: the four individual Rawhide sprites and joined result
  for a selected quantity.

Visual approval is still required, especially for the 36–48-pile shape and
the use of the native floor pixels. Passing the pixel checks does **not**
prove that every quantity change reads clearly at in-game scale, or that the
sprites have been imported correctly.
