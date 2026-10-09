# Relaxed Rest R6

PROPOSED static sword-and-shield rest pose, X-ORDERS-03 OPEN. Author review
pending. The requested sword size is another 10% of the entire R5 weapon,
not 110% of R4 and not a blade-only edit.

## Source And Changes

The exact R5 source is hash-pinned by build.py and recorded in manifest.json.
All four sword parts scale 1.10 about the original physical right-hand grasp.
Mesh coordinates, UVs, materials, the D octagonal pommel and dark-brown grip
are retained. Original finger poses, native rig rest data and source actions
are protected. No previous approved action, transfer source or downloaded
archive is overwritten.

A separate static action uses Quaternius CC0 UAL1 Idle_Loop frame0 as its
body scaffold, through the existing semantic rest-aware adapter. The transferred
clavicle orientations are not treated as acceptance: native upright torso/head,
relaxed clavicles and fixed-length arm fitting are reviewed independently.
The right hand stays beside the hip. The blade points down, angled clear of the
leg and ground. ground_fit.py reduces wrist bend when the enlarged blade would
otherwise extend below the floor.

The heater remains a single rigid assembly attached to the original closed
left fist. A bounded coupled arm/board search checks helmet silhouette space
and actual board/body triangles. Board plus rivets can move a small additional
distance outward from the wood grip; the four existing support posts extend
to bridge it. Handle and strap mounts remain unchanged. Copied Mirror references
resolve to the new board. The first heater only is covered, not all shields.

Garment seeds are copied from the protected standing-derived hanging garments,
not reused as the old frozen combat silhouette. They already follow Spine2;
their actual new bone-frame transforms are frozen in two separate display meshes.
A trial native static simulation is rejected: reanchoring every high-weight pin
at the neck bunched up a cloak whose pin region also covers the upper back.
The final review uses the preserved hanging shape, not that unstable snapshot.
It has no live cloth on the new displays. This is not an animated idle, a
transition, or approval of future cloth motion.
Only copied garment vertices intersecting the board and their feathered neighbors
are fitted behind it; original garment data/UVs/materials remain protected.

## Reproduction

Use Blender headlessly with --python-exit-code1, explicit private paths and
fresh output folders. All .blend loads disable embedded scripts/UI loading.

1. inventory.py: read-only source bones, geometry and cloth inventory.
2. build.py: --source pinned R5 scene --shield-bank normalized R4 shield bank
   --out new private folder. Produces rest_prepared_r6.blend and fit.json.
3. ground_fit.py: --source prepared scene --out separate private folder.
4. static_cloth.py: --source ground-fitted scene --out new private folder.
   Produces rest_frozen_r6.blend in the actual source Spine2 frame. cloth.py
   preserves the rejected90-frame native experiment; it is not the final route.
5. audit.py: --baseline R5 --candidate frozen scene --out new private folder.
   Fresh-open source preservation, exact all-part scale, actual evaluated
   glove/metal, board/body/helmet and forearm/torso checks. Intentional wood/glove
   compression is reported separately, not asserted to be a metal-clearance pass.
6. render.py: --source frozen scene --out new private folder. Five fixed
   Cycles32 views and paired native team-coverage masks. Run again with
   --diagnostic to hide only the shield/outer garments for arm inspection.
7. compose.py: explicit view/mask directories, native palette, font, output and
   publication folders. Nonblank/framing/alpha/readback gates precede Downloads
   publication. Source/candidate model paths remain private CLI arguments.
8. record.py/test_record.py: candidate/render/audit hash identity and bounded
   promotion rejection for contact, ground, wrong scale and empty regions.
   The three unit tests verify guard behavior only, not human anatomy or live play.

## Coverage And Limits

See FAILURE_REVIEW.md for rejected trials and actual regression boundaries.
All numeric results are bounded evidence, not proof of complete human joint
limits or animation quality. Garment/body intersections are reported, not
silently certified absent by the cloth solver. The delivered views require
the author's visual verdict before pose promotion or subsequent animation.
Current measured residuals: mantle/body751 pairs, cloak/body1045 pairs,
mantle/helmet36 pairs. Those layer/collar contacts remain open; the focused
weapon/arm/board gates are not a claim of a fully collision-clean garment rig.

Downloaded Nordling sword/heater rights remain unresolved for redistribution;
D Arming Sword241012 by leeeck is CC BY4.0, as recorded in equipment_options_r4.
No sprite export, game/menu/runtime, dependency, installation or desktop change
is part of this request.
