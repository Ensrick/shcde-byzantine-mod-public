# R66 process findings

These are scoped measurements and review findings, not a universal motion method.

1. A hand-target search needs joint continuity too. R36's elbow-point cost and
   roll bias allowed 119-degree shoulder changes between consecutive poses.
   Measure shoulder, forearm and fist quaternion steps over the whole cycle;
   compare actual pixels, including retrieval and recovery.
2. Interpolating a bad checkpoint still preserves its bad action. Removing
   frame-to-frame flips left an unnecessary sideways reach at the source's
   arrow-up checkpoint. Keep only meaningful action landmarks for a correction.
3. A nearly straight fist can still spin about its longitudinal axis. Bend-only
   tests missed independent wrist rolls. Use a coherent wrist pose through draw
   and release, then refit the full connected arm to preserve palm targets.
   Local Blender axes are not automatically clinical anatomical axes.
4. A right-arm edit affects arrow and string placement. Transforming the old
   independently rolling arrow by the new hand delta produced a shield crossing
   at phase 8. Rebuild its extraction/nocking direction at the actual palm,
   inspect the join, and rerun native shield contacts across every phase.
5. Preserve accepted equipment by protecting both the recipe and peak target.
   R65 geometry solve is unchanged; the corrected real palm returns to the old
   peak draw target within numerical replay tolerance. Intermediate load is
   allowed to follow the newly smoothed arm instead of a detached old hand.
6. Keep acceptance narrow. R65 bow profile was accepted; R66 right-arm movement
   is pending. Four camera angles of one shot do not certify 64 aiming states,
   moving shooting, full-body continuous collision, or a production sprite atlas.
