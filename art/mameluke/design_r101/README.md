# R101 real wrist and fitted cuff — native review

R100 was rejected for a gaping wrist opening. Its source, receipts and gallery remain
immutable. This round starts from the exact R99 attentive saber idle. The current
candidate will be bound by `scene_receipt.json`, not by a highest-numbered trial.

The original hand's visibility mask removes part of the wrist surface. A whole-mask
diagnostic demonstrated that the original mesh supplies a continuous wrist. The
candidate restores those original local faces through the existing visibility group,
without moving any hand vertex, finger, wrist joint or weapon. Both existing scale
cuff layers are fitted to this actual original wrist; no tube or extra glove is added.

The cuff opening is measured from the complete original native hand, not from a
nominal bone radius or a partial anatomical selection. The outer opening's 32 real
boundary points are fitted, and displacement is blended to a fixed proximal bracer.
The source inner padding is aligned beneath it. All topology, UVs, material nodes,
skin weights, original actions and attachments are protected. The one allowed group
change is visibility, separate from all deform weights.

Reproduction, headless Blender 4.4:

1. Run `run.ps1 -Script inventory_capture.py -Tag FRESH_TAG` against the immutable R99.
2. Run `plot_inventory.py` with Python/NumPy/Pillow, then `full_edges.py` in Blender.
3. Run `select_clearance.py` in Blender. Each trial resets to R99; 3 mm still crossed
   the hand in five tested phases, while 4 mm cleared those phases.
4. Run `build.py`. It compares complete source/candidate motion and actual original
   hand surfaces at 289 half-frame phases, saves the scene and repeats on reopen.
5. Run `render.py`, then `compose.py`. Fixed original cameras, original Cycles
   lighting/materials, dark presentation backdrop only. Inspect every actual image.

Each runner refuses existing output/log names. Reproduction must use a fresh round
and review directory rather than overwriting original evidence. Recipes depend on the
private/shared source trees and immutable native inputs; the packed final native is
the portable inspection artifact.

Rejected tests are retained: flat partial section; filtered anatomical edge (13 of
52 edges were artificial cuts); global irregular edge fit (scoop/intersections).
The unmasked probe is diagnostic only and is not the final full-body visibility.

Author review is pending. This is the attentive saber idle only. No appearance
registry promotion, other-action adoption, sprite render, runtime or game install.
