# Vanguard attentive idle without javelins — R121

The game-state checklist has an approved relaxed sword idle (R37) and a separate
combat guard, but no completed current-model attentive sword/shield review.
R121 fills that specific gap: paying attention with a drawn sword at his side,
shield held ready, quiet body motion and slow right/left head glances.
It is a proposed complete loop, not a new attack stance or game installation.

Frozen inputs are the approved R108 full-body attentive idle and R90 frame 1
sword-carry assembly. R108 retains the slow 6.5-second R37 whole-body adaptation
of Quaternius UAL1 `Idle_Loop` (CC0), including directed paused head glances.
The original library, license and R37 source recipe remain in the repository.
The complete right clavicle/upper arm/forearm/wrist/twist-helper local pose comes
from the approved carry checkpoint; it is transferred as a coupled chain,
without solving or rotating a single joint independently. The sword uses its
unchanged source grip and rigid mount. All original 40 finger poses are exact.

Allowed differences from R108: that five-bone right carry chain and active
candidate action, drawn-sword mount/visibility, hide all three javelins and the
sheathed duplicate sword. All other source curves, body/left arm/feet motion,
equipment transforms, anatomy/rest rig, meshes/UVs/weights, materials/images
and appearance are preserved. The physical sheath remains at the belt.

Run build.py headlessly; it refuses an existing candidate. Run verify.py from
a separate Blender process before rendering. It reopens both actual sources,
compares protected curves/assets/object transforms and all 313 half-frame
local poses, checks the exact coupled carry chain, original fists and loop
endpoint, and tests actual visible hands/forearms plus sword/shield against
torso, helmet, legs and feet. It refuses empty region coverage, sampled weapon
crossings, grip/mount drift or an upside-down kite shield. Intentional grasp
is excluded. This is not continuous collision, containment or clinical joint
certification. Preservation checks are distinct from author visual approval.

render.py renders all 78 phases at 12 fps from fixed front-quarter, sword-side
and rear-quarter production-material cameras; it scopes bounds to active-scene
meshes, avoiding the unlinked-datablock trap found in R118. compose.py verifies
every decoded GIF phase and duration (6500 ms), and creates complete contact
sheets. Inspect all phases and both arm/weapon views before record.py.
No scene is saved by the review renderer, and no game/desktop is launched.

R120 celebration facing approval is separately bound in r120_approval.json:
author “Good, next?” on the exact displayed commit 81995c0b. Its source/media
are frozen. This approves the offline camera preview, not masks, atlas packing,
native 66-to-70 migration, idle transitions, Cheer routing or game acceptance.
Corrected digging still depends on the Hoplite's current complete source work.
