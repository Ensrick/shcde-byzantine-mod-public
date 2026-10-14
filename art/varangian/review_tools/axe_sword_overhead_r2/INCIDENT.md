# Rejected axe overhead and direct source replay

Author: "It looks terrible, let's see him use the same swing he does with the sword".
R1 S is rejected; its scene, full media, checks, helpers and receipt remain frozen.
The defect is reproduced from the old build: plane_cut_r.py invents a 64-frame
arc and blend_s.py combines it with other fitted motion. The approved sword R4
is a 49-frame action at frames25..73. A new native saved-motion equivalence check
will compare the actual R4 pose matrices at identical frame times, not arc metrics.
No game state was involved. No approval inferred. Self-audit only.

First read-only probe failed on Scene.frame_range before emitting its inventory.
Blender scenes use frame_start/frame_end. Its unchanged script is preserved under
the output failures/probe directory; original probe.log/.err/worker remain. No
candidate existed or source changed. probe2 fixes only those two field accesses.

Acceptance: retain the source action's whole-body preparation, strike, recovery
and timing; retain current original fist geometry, fitted shield and current outfit;
mount the existing axe rigidly without twisting the wrist. Inspect complete native
game/quarter/side banks. Record contact/cloth limits and pending author review.
No new invented swing, sprite export, installation, runtime or desktop interaction.

First equipped audit selected the hidden legacy Male_Peasant_Feet object; its
evaluated visibility mask has zero vertices, so the audit correctly stopped on
an empty minimum rather than reporting a pass. Failed check.py/log/err/worker
are preserved. check2 uses the actual displayed Varangian_Armour_BG boot sole
regions already calibrated in danish_straight_legs_r5/sole_regions.json. The
candidate is unchanged. No new geometry or motion correction was needed.

The old-baseline fidelity audit first failed before observations because its
generator reused the build-receipt variable b as a scalar loop variable. Its
script/log/err/worker are preserved. fidelity_red2 changes that scalar name only;
it does not modify either old or new candidate.
