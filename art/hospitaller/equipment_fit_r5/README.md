# Equipment Fit R5

PROPOSED, private ready-idle equipment review. X-ORDERS-03 remains OPEN.
The author's latest direction supersedes the initially suggested non-pommel
pass: enlarge the **entire** sword, and correct the apparently backward heater.

## Bounded Changes

Protected input is the exact R4 fitted scene, hash in manifest.json. A fresh
copy of all four sword parts scales uniformly 1.25 around the original physical
grasp in right-hand space. D's pommel and dark-brown leather are retained.
Original meshes, UVs, fingers, rig action, sheath, garments and other variants
are not edited. This is not a historical-date claim or a new source approval.

The first heater turns 180 degrees around its actual 846-vertex wooden grip's
principal axis, keeping that grip centered in the same hand. The board and its
rivets move outward 0.085 scene units; short metal attachment supports bridge
this stand-off. Copied Mirror modifiers reference the copied board, not R4's
hidden board. Shield outline, paint UVs and materials are preserved. These are
ready-idle fitting changes, not an approval of other shield shapes or attacks.

## Reproduction

All scripts accept explicit private paths and refuse existing output folders.
Run Blender headlessly with --python-exit-code 1; source loads disable scripts.

- orientation.py resolves the painted surface, hardware and front/back direction.
- diagnose.py identifies actual affected body surfaces and modifier dependencies.
- scan.py tests a bounded board stand-off around the unchanged wood grip.
- build.py starts only from the pinned R4 source; default whole-sword factor1.25,
  grip-axis rotation and stand-off0.085. --shield-axis board --stand-off0 reproduces
  the rejected A geometry; outputs are separate and never overwrite A or R4.
- audit.py freshly opens source/candidate, checks original and copied meshes,
 151 pose/mount samples, 16 actual glove-metal and board-body surface phases.
- render.py makes five fixed Cycles body views with paired native coverage masks.
- render_sword.py uses one baseline world-to-review transform for both swords.
  It does not normalize each enlarged blade back to the same apparent size.
- compose.py validates masks, framing and readback hashes before new Downloads
  PNG publication. Review closeups intentionally crop adjacent anatomy.

## Coverage

Numeric gates are bounded fitting evidence, not author acceptance. Original
animation and inherited frozen cloth are unchanged; full sword/shield attacks,
fresh cloth, remaining shield fits and new-source rights remain OPEN. No sprites,
runtime menus, dependency changes, installation or game/desktop control.

## Provenance

Same sources and credits as equipment_options_r4: D Arming Sword241012 by leeeck,
CC BY4.0; new Nordling sword and downloaded heaters are private evaluation with
unresolved licensing. No source archive, downloaded scene or material map changed.
