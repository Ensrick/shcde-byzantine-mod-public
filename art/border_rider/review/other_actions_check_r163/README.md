# Border Rider: other-action equipment review R163

The author asked to see the other actions before leaving equipment/cape review.
This is a review of existing current sources, not new motion or a game install.
Standing/riding shooting approvals R160/R162 and other source approvals remain frozen.

| Preview | Complete actions shown |
|---|---|
| `idles_and_riding.gif` | R137 relaxed idle, R142 upright attentive idle, R143 balanced start/ride/stop |
| `thrusts.gif` | Level, high and low thrusts, each one second, including recovery; two fixed cameras |
| `victory.gif` | Four-second victory, two fixed cameras, plus a short final review hold |
| `deaths.gif` | Ordinary and arrow deaths, two fixed cameras; settled ground endings held one second |
| [Existing lift](../upright_rest_r137/lift_equipped_r137.gif) | Previously approved complete upright-lance lift, unchanged |

The three idle/movement panels use **independent source clocks**; their side-by-side
layout does not demonstrate a transition or a continuous cross-action cloth join.
Each thrust retains its approved timing. Death and victory holds are for review.

## Exact inputs and coverage

`inputs.json` freezes six R136 equipped sources and four existing native review
groups. R136 retains approved attack/victory/death motion and longer lance, adding
the approved R135 saddle case. The current upright idles and steadier riding are
resolved separately from their action-specific R137/R142/R143 records. Older
forward-pointing attentive and unbalanced riding sources are not substituted.

`render.py` opens sources read-only and renders the complete source time range,
including exact endpoints, at two fixed whole-horse cameras. Original Cycles
lighting and materials are used at eight samples. There are no model, motion,
material, mask, equipment or cloth edits and no new physics simulation.
`compose.py` lays out these pixels on neutral grey, verifies hashes, decodes the
complete GIFs, and creates native phase and decoded full-action review sheets.
`review_manifest.json` records actual source/frame coverage and file hashes.

This is one horse/shield combination for action review. It does not certify all
variants, independent runtime horse/rider clocks, sprite layering, arbitrary
cloth/transition joins, gameplay, installation or author game acceptance.
The optional Bitsquid Blender add-on reports its pre-existing missing `uvicorn`
dependency at startup; it is not used by this renderer. The native rendering
process completes independently; the original log is preserved in `_work`.

Reproduce with the bundled Python `prepare.py`, headless Blender `render.py`, then
bundled Python `compose.py`. Rendering accepts optional action IDs after `--`.
Only this review folder is written; original scenes are never saved over.
