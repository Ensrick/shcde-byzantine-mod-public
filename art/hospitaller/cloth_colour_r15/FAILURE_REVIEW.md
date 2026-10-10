# Material Colour R15

X-ORDERS-03 remains OPEN. Self-audit2026-10-10; no installation/live test.

Author: "I've noticed the Red colors look a bit dark on the model, and the
cloak/mantle still are slightly darker than his coat".

## Scope And Evidence

1. Modestly lift the current red dye; balance cloak/mantle toward the coat.
2. Preserve the game's RGB palette, deep-black coat dye, white print, metal,
   texture/UV maps, rig, motion, equipment and frozen cloth samples.
3. Matched fixed-frame/camera/lighting native Cycles red before/after, cloak ON
   and OFF, blue/black preservation and all eight native RGB proofs.
4. Colour verdict remains pending; numbers cannot define the author's preferred
   shade. No image generator, atlas export, runtime or install changes.

Baseline: R14 commitcf1a7b24cc, quiet scene
1a2ac8715e3498ebe965d05e1f24c1715ebe91cd234169180c1892fb261b97ad;
inspection fa080920760e3565fa2a988d6ec9135a111d28408798edff1a7a98c46bff0916.
Original scenes/publications remain unchanged. Read-only visible-material and
packed-image inventory: source_materials.json in the private R15 output root.
All three cloth sections retain the same nominal coloured-team0.32 dye and
common masked specular0.16/normal strength1. Different UV sample regions,
normals, occlusion and lighting can affect their visible values. No factorial
shader/UV diagnosis establishes one root cause, and no evidence establishes HDR
as the cause. This is a bounded visual balance proposal, not an HDR repair.

## Saved Rollback Material Failure

First quiet A save failed its actual fresh-open original-material check with
KeyError for the source coat material. Exact failed scene/log and build recipe
are retained in quiet_a, quiet_a.log and build_a_original_material_loss.py.
The replaced originals lost their last user and were omitted during save; no
author preview was published from that file. Source R14 bytes remain unchanged.

Correction explicitly keeps the four original materials with fake users before
assigning private copies. New protection also compares original node/texture
routing and packed-image hashes across the actual save/reopen, separately from
mesh/key/UV/weights, action curves, objects and cloth drivers. Fake-user metadata
is the intended preservation edit, not a changed source shader. Candidate B uses
a fresh folder and the same bounded colour recipe; no geometry/motion correction.

## Material Layer

Four current visible team-masked material slots only: coat, frozen mantle,
frozen cloak and selected Heater1 paint. In linear shading, native red gain1.25;
cloak/mantle additionally1.12 for balance. Original team-mask signal selects the
layer, protecting white crosses and noncloth. Gain follows the actual extracted
native RGB, not a hardcoded player ID. Non-red coat/shield gain1; deep-black dye
remains0.13 rather than0.32, using the same selector on both review sides.
Removing the layer/reassigning recorded original slots restores the source.

The source does not currently implement these choices in a game exporter.
All-action/facing export, alternate material-bank combinations, exact cloth loop,
body/cloth debt and author/game acceptance stay OPEN. A static material comparison
does not approve the complete idle or repair the existing cloth-contact debt.
