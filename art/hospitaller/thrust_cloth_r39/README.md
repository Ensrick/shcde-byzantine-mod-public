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

## R40 Thrust Handoff

The author liked the motion and identified the abrupt return and gray cloth.
The garment builder had retained the cloth material but rebuilt its UV data
under a generic name. Both materials sample Tabard cloth UV and the mantle
also samples Mantle emblem UV. The corrected scene and future bakes restore
these named maps from the existing garment meshes, checking vertex
correspondence across triangulation.

The cloth eases out of the shared drape on entry and returns to it over the
existing recovery. Its endpoint shape and first/last displacement match
exactly in the baked samples. The original strike samples are retained.
This is an authored cloth blend based on the simulation, not a claim that the
raw cloth settled by itself. The tested blend increased garment crossings, so
geometry fit is open. For the action bank, use one verified combat-ready
drape at the shared handoff and check both position and velocity plus armor
and layer clearances across each transition.

## R41 Left Shoulder Fit

The left three-quarter close-up showed the white cross with the sleeve cutting
through its lower edge. The first outward-only fit increased shield and fold
contacts, so the correction follows the cross UV region and lifts it over the
posed sleeve with a tapered border. Several upward/rearward directions were
checked in the equipped scene. Trial D clears the emblem and board in the
tested half-frame poses. The 123 hard pins, UV and material, cape, and
body/equipment motion are preserved. The first and final mantle samples match.
Arm crossings outside the emblem, and mantle/cloth-layer self and overlap
checks, remain open. The review hides the shield to expose the emblem.

## R42 Left Bicep Clearance

The emblem-only check missed the sleeve cutting through the surrounding
mantle, including in the ready pose. The R42 check uses 389 actual weighted
left shoulder, upper-arm and forearm triangles against the full mantle. It
samples the reopened scene at 145 half-frame poses across the thrust.

The selected fit lifts the affected mantle panel upward and outward in the
moving torso frame. A more rearward trial left sleeve and shield crossings
and formed larger folds. The selected fit clears the sampled sleeve, emblem
and Heater1 board. It keeps the original UVs, hard pins, body and equipment
motion, cape and matching ready endpoint shapes. The contact audit still
reports mantle self-folds and inherited helmet and cape-layer intersections.
See `bicep_checkpoint.json` for the candidate and render evidence.

## R43 Thrust Cloth Snag

The R42 bicep clearance left a compressed fold on the shield-side mantle.
The separate audit of both sleeves and hands also found the mantle and
cape catching the sword-side arm, especially during recovery. The fit
relaxes the existing shoulder folds, guides the free edge of the cape
behind the arm, and gives the cape its original swing through follow-through.
It uses baked cloth samples with the existing collar pins and torso motion.

The saved half-frame audit clears the left arm and shield board. It reduces
mantle self-intersections and sword-arm crossings in both layers. Residual
sword-arm, helmet, cloth-layer, and self-intersections are recorded for
review. See `snag_checkpoint.json` for the two-angle preview and the fit
measurements.

## R44 Cape Drape

The R44 audit uses all eighteen equipped surfaces, including the body,
scabbard, sword parts, shield fittings and mantle. A straight aft offset
introduced scabbard crossings. Blending only the upper cape toward the ready
drape left the lower hems brushing the body on recovery. The selected fit
curves the free panels around the body, dampens the shoulder lift and keeps
some of the original movement at the hem. The mantle, 41 sewn cape points,
body and equipment motion, UVs and matching end poses are retained.

The reopened scene matched the 145-pose audit. Free cape/body pairs fell
from 1,069 to 125, with zero cape intersections against the sword,
scabbard or shield hardware in the sampled poses. Some contact remains at
the sewn overlap, through the mantle and along the free edge. Cape
self-intersections increased from 88 to 97. The rear three-quarter and
sword-side review is linked in `cape_checkpoint.json`.

## R45 Weighted Cape

The author found the R44 cape too reactive and its drape unnatural. R45
adds a lower ready shape and a delayed, damped swing, with partial gravity
alignment as the torso pitches. The sword-side shoulder keeps local
support to clear the moving arm. This is a reversible edit of the baked
cape. The mantle samples, hard-sewn points, UVs, body motion and equipment
are protected.

In the saved 145-pose audit, peak hem excursion falls from .916 to .316
local units and sword-side lift from .513 to .111. The cape clears the sword,
scabbard and shield fittings. Free cape/body crossings fall from 125 to 72,
and cape self crossings from 97 to 23. Cape/mantle crossings increase from
8,217 to 10,701, so the layer fit remains open. See the matched appearance
comparison in `weight_checkpoint.json` and the separate
[cloth review inventory](../CLOTH_REVIEW.md).
