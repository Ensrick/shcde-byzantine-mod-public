# Border Rider R131: empty bow case while shooting

**PROPOSED 3D equipment review.** This is the two equipment states, not a
continuous draw/stow animation. No sprites exported or game files installed.
The author asked to see the bow/spear changeover after approving R130 attacks.
We first expose the matching case in the shooting state before animating that
switch. R94 forward standing shot and R130 medium attack motion stay intact.

Only the case shell, rolled lip and two saddle suspension straps are added to
a separate copy of the approved R94 forward standing shooting scene. No duplicate
bow or string is added: the approved flexible bow stays in his left hand. The
comparison uses the exact approved R130 medium scene, with bow already stowed.
The case retains its approved R122 shape, material, placement and orientation.

The frozen scene has captured shape-key displays rather than live visible
rig-driven geometry. Case mounting is fitted to all 2,936 vertices of the
actual BR_Tack saddle/stirrups surface, whose source saddle socket follows
horse Torso2. The maximum rigid-fit residual is 0.00012 mm, with the original
50-micrometre refusal intact. It does not follow the rider or dormant rig.
Every initial visible mesh is byte-exact across 121 reopened whole frames.
The independent saved audit additionally covers half frames and actual changing
visibility events (including the per-phase bowstrings), topology, material slots,
UVs and case-body surface contacts; see saved_audit.json for exact coverage.
Original fists, shield, shooting bow, spear, quiver, horse and cape are preserved.

## Review

- bow_in_hand_and_stowed_r131.mp4: left, complete four-second standing shot with
  empty case; right, four approved one-second attacks with bow stowed. Repeated
  twice, 240 decoded native frames at 30 fps. It does not depict a weapon switch.
- flank_equipment_states.jpg and quarter_equipment_states.jpg: equipment states
  at entry, middle and recovery from fixed cameras.
- game_equipment_states.jpg: original atlas camera direction, full horse.
- whole_cycle_quarter.jpg: six phases of each complete action for agent review.

Native Cycles 8-sample, 512px renders use the existing sprite-config lighting
and materials. Composition only scales and labels original images; no image
generation, retouching or synthetic motion frames. Close-up cameras intentionally
crop the lowest hooves; the game camera contains the full horse. The agent
inspects multi-phase stills; decoding an MP4 is not a claim of real-time playback.

## Reproduce

Run the three Blender scripts through art/varangian/gear/run_blender.ps1:

1. candidates/shared_mount/empty_case_r131.py: frozen source/hash checks, builds
   separate native scene; refuses an existing output. Includes full saved checks.
2. candidates/shared_mount/verify_empty_case_r131.py: source/candidate preservation
   and case surface audit, including half-frame and visibility events.
3. candidates/shared_mount/render_empty_case_r131.py: both complete actions;
   optional --keys is diagnostic only and does not supply the complete video.
4. Bundled Python runs candidates/shared_mount/compose_empty_case_r131.py.

The original scenes and private licensed bow data stay in ignored _work.
Bow provenance/licence: art/shared_gear/recurve_bow/README.md and CREDITS.md.
No new external asset was downloaded. Source hashes and media hashes are in
build_receipt.json, saved_audit.json, native_frames.json and media_receipt.json.

## Open scope

Author approval of this new empty-case state is pending. Continuous weapon
changeover, other firing aims, gait/idle states, all horse facings and variants,
native timing/layers, export, installation and live acceptance remain open.
Existing fitted cape cache remains unchanged, including inherited residuals;
there is no fresh cloth simulation. The case-body triangle audit does not certify
rolled-lip/strap clearance or containment. Numeric checks are not visual approval.
See INCIDENT.md for the rejected empty skin-region mounting hypothesis and
the actual saddle-surface correction. No anatomical limits were changed.


## Later author verdict (2026-10-07)

Author: "That's good I think, next?" Accepted the shown two equipment states.
See approval.json for exact scene/media hashes and source commit. This credits
the new empty case on the shown forward standing shot and the matching stowed
bow in the shown medium thrust; it does not approve a continuous weapon switch.
Original generation-time pending receipts remain immutable. Approval.json and
the current scoped authority record this later verdict. Other actions/facings,
draw/stow, export/runtime routing, installation and game acceptance remain open.
