# Shielded Thrust Garments R39

2026-12-08 X-ORDERS-03. Author: "Let's see it", following the recommendation
to add cloak/mantle to the approved one-handed thrust before deaths/victory.
Source authority: deep_thrust_r35/author_verdict_20261016.json, exact body
8cdaa32ca45b73bde9d4396b5f4c804690b83897118c0c78cf6bdb504db3de54.

Preserve the complete body action, original grip/fingers, equipment, materials,
rest rig, native limits and existing approvals. New garment copies, their
attachments, initial fit, steady headwind and native simulation/frozen playback
are the only art scope. No arm-motion changes to hide garment contacts.
The inherited donor-foot precision failure remains open, not waived by cloth.

Own this directory, _work/hospitaller-thrust-cloth-r39 (editable scenes/recipes/
logs/evidence), C:/CodexArtReviews/hospitaller-thrust-cloth-r39 (disposable
media), and exact shared evidence rows. No runtime/install/game/UI/Downloads.
One CPU worker, two Blender threads, bounded memory/time. Review in game and
sword-side views with matched bare and clothed playback. Diagnose clearance
from additional angles as needed. The full six-view production review belongs
to the subsequent approval and export work.

## December 8 Checkpoint

The exact R35 scene is accessible through the approved D: source, and the
read-only Blender5.2 inventory completed. No animation or source was saved.
The proposed run-pattern extraction did not launch: the new CPU launcher
requires18GiB available physical RAM (6GiB child budget plus12GiB reserve),
but the subsequent read-only measurement found9.737GiB free. These are this
job's conservative limits, not a claim that the author specified those RAM
numbers or that the Cataphract-only hold automatically covers this action.

No fresh cloth simulation, frozen candidate, native render or new GIF exists.
The prior accepted run and bare thrust are not substitutes for that missing
review. See pending_checkpoint.json for that refusal.

## December 9 Workflow

The earlier 18 GiB prerequisite used a blanket estimate. The revised launcher
admits one low-priority CPU Job using its own memory cap and a 4 GiB physical
and commit reserve. Both garments settle over 36 frames and simulate across the
72-frame action once. The cape uses the baked mantle as a collider. Only the
review renderer uses 1K texture copies in memory, which avoids loading the
same high-resolution textures into both Blender and Cycles.

The first bake took 45.4 seconds combined for both garments and peaked at
2.60 GiB resident. Its surface audit and side/rear pictures exposed clipping
and a cape snag on the sword side. Trial B raises the mantle hem on that side,
gives the cape more space behind the arm and uses existing closed arm/body
collision volumes. The same approved thrust action drives both trials.

Trial B reduced mantle/body intersections but increased mantle self crossings
from 14 to 182 at the worst sampled frame. Trial C kept the initial mantle
shape and guided the sword-side cape edge during the fresh bake. It reduced
sampled cape/body contacts but worsened cape self crossings and failed the
existing frozen playback tolerance. The paired diagnostic uses the first bake,
which passed its playback check and retains visible shoulder clipping and
occasional cape catching. It is for author review before another fit.
