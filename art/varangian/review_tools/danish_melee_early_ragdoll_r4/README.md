# Danish melee fall with an earlier ragdoll handoff

The author’s December 9 review of the held-axe R3 found the whole body
too stiff and asked for the ragdoll to take over sooner.

- [Game angle](C:/CodexArtReviews/byzantine-varangian-danish-melee-early-ragdoll-r4/melee_fall_game.mp4)
- [Side angle](C:/CodexArtReviews/byzantine-varangian-danish-melee-early-ragdoll-r4/melee_fall_side.mp4)

The prior motion inherited 18 frames of authored strike, hold and slump
from the approved October forward fall. The new version uses a brief
recoil based on the locally stored CC0 Quaternius UAL1 `Hit_Chest` sample.
At frame 6 (0.20 seconds), the connected Bullet body takes over. Its
mass, joint profiles, floor and equipped collision hulls derive from the
October physics source. A breakable right-hand constraint carries the axe
into the drop. The left hand starts drifting from the haft before the right
grip gives way at frame 18 (0.60 seconds). The new fit uses the original
finger shapes and limb guards.
Blender Cloth was simulated again for both pinned cloak pieces, and the
blood pool was moved to the new landing with its original appearance.

The prior R3 scene, receipt and author evidence remain preserved. The saved
pose check compares the collapse timing and carried axe to that exact scene.
The pelvis reaches a 10 cm drop at frame 10, compared with frame 23 in R3.
It also checks limb limits and lengths, digit poses, sampled floor and
equipment/garment surfaces, and the final rest. Across 55 sampled contact
poses, the simulations still report cloak-to-armor contact and some axe
overlap with the armor near the landing. See the review receipt and the
corresponding logs in `_work/varangian/danish_melee_early_ragdoll_r4`.
Surface samples use triangle intersections and have finite coverage.
The two clips show every other source image at the original timing.
This is a 3D review candidate with author review pending.
