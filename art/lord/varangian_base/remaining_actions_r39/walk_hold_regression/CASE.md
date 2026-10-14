# Rejected one-handed walk: restore the approved carry

Status: V5 calm-walk style **REJECTED by the author**; approved R38 two-handed
tucked carry remains the canonical walking baseline for both calm and armed
review states. This record changes no scene, model, action, cape or runtime.

Author report forwarded by root: “You messed up the mace hold that we had nearly
perfect while he was walking, the model looks good...” This supersedes the
historical one-handed calm-walk brief. Preserve every rejected V5 file unchanged.

## Cause

This was a deliberately authored alternate arm style, not corruption of the
approved scene or a rendering-only issue. The task inherited “calm walk” as
one-handed from `varangian_base/CHECKLIST.md:27` and
`lord/CODEX_HANDOFF_2026-10-07.md:120`. The delegated task and
`remaining_actions_r39/calm_walk/README.md:6–8` repeated that assumption.
Those documents are evidence of our old brief, not evidence that the author
requested replacement of his accepted two-handed hold. The broader native
requirements at `lord/ANIMATION_REQUIREMENTS_2026-10-02.md:33` require appropriate
loadout/carry and full gait; they do not require one-handed carrying. Latest
user direction and the explicit R38 approval take precedence.

Read-only history trace: the one-hand checklist wording appears in
`79d1efd5136` (2026-10-06; PROPOSED, not started), then the handoff repeats it
in`23de1149986`. Those commit notes do not quote a human request for that style.
R38 approval was recorded in`62313513c58` (2026-10-13) and preserves the shown
carry. An independent reviewer reached the same distinction. Shared Git author
identity alone does not establish that prose as a human instruction.

The precise motion path is:

- `calm_walk/fit_channels_v4.py:86` replaces both approved palm/elbow goals.
  Right palm target is[-.370,-.255,1.030]; left is[.315,-.085,.845].
- Lines89–92 add free-arm donor motion independently (.08right/.35left), and
  lines107–108 bias the right-hand shaft toward near-vertical. This separates
  the left hand from the approved paired carry and moves the right arm outward.
- `calm_walk/build_v5_retry2.py:60–62` applies those12 fitted arm controls.
  Lines93–97 preserve/copy the body gait but create the separate active
  `Lord_R39_Calm_Walk_Arms` action. Retaining the body action does not retain
  the complete equipped pose when its separate arm rig is changed.
- Lines85–86 check the native right-hand mace mount/channel. They do not
  require the original left-hand contact or the approved two-handed silhouette.
  Those geometry/rig-limit tests could pass the wrong requested style.

At the first fitted phase, the right shoulder Euler-control deltas from the
approved static bases are approximately[-32.83,+29.40,-31.69]degrees; the left
shoulder changes[-52.30,-20.62,-15.04]degrees. These are substantial intended
control changes, despite the exact protected mesh/material/fist preservation.
They are control-coordinate differences, not anatomical joint-angle verdicts.

The shown V5 movie was correctly bound to V5 actor e29d804a... and both new
actions; this was the wrong selected variant for the author's desired walk,
not an accidental source-alias or pixel transport failure.

## Minimal restoration

1. Withdraw V5 from current preview selection. Keep its scene, recipes,
   receipts and media as rejected evidence.
2. For both review-state names use the original approved R38 actor e19f0566...
   (cape equipped), or its exact approved ArmFit33d6584d... for a body-only
   comparison. Do not rebuild a walk or fit new arm targets.
3. Retain `Shared_Humanoid_CC0_Rig` action
   `Lord R23 compact paired carry walk`, slot `OBShared_Humanoid_CC0_Rig`,
   source interval240–360@60Hz/two seconds. Preserve the original177 curves
   and all source constraints/static bases unchanged.
4. Retain the source R26/R28 arm-control bases with **no new arm action**;
   retain both original closed hands and the original bone-parented mace mount.
   Do not merely clear the V5 arm action on an already altered trial: that
   leaves its last evaluated/new static values and is not an exact restoration.
5. Reuse the actual approved full three-view arm movie and original two cape
   views. No new Blender, pose, cape solve, image editing or deployment is needed.

`REPLACEMENT_ALIAS.json` pins exact actors, original action-descriptor hash,
original control values, mace parent and approved media. It is a selection
contract for root; it does not mutate shared selectors or claim implemented
native export/runtime mapping. Source hashes and explicit two-hand provenance
are checked read-only. Both review aliases refuse the rejected V5 actor/action.

Process correction: native slot-family names and historical handoff prose may
not silently authorize a new carry style. Preserve an accepted full equipped
pose—including separate arm-rig assignment/static controls and both grips—unless
the author explicitly asks to change it. Mesh preservation, joint limits and
a right-hand mount test alone do not protect an approved two-handed hold.
