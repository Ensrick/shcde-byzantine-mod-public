# Existing approved Lord actions on the current outfit: R39

Owner: `lord_existing_actions_r39`. Root coordinates the resource gate and shared
tracking. This folder owns discovery, source sampling and guarded action adapters
only. No live game, install, desktop, shared ledger, Downloads or source overwrite.

Protected appearance is the R38 author-approved arm fit:
`C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend`,
SHA256 `33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.
The R38 equipped walk is separately approved in `../../cape_arms_r38/AUTHOR_APPROVAL.json`.
Its walk-specific cape replay is not transferable to a different action.

## Exact source authority

`art/lord/CODEX_HANDOFF_2026-10-07.md` records approval of the rest stance, overhead,
sweep and death body motions. `art/lord/varangian_base/RIGHT_HEAD_2026-10-08.md`
records approval of the corrected right diagonal. Source scenes remain read-only.

| Action | Scene | SHA256 | Original action/phase range |
|---|---|---|---|
| Rest | `D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Alert_Idle.blend` | `2fd94bb2515b67b03f05ad78de2809ab3c440d466a1c8ee527f8394b4c0fb3c7` | `Varangian_Danish_Alert_Idle_R1`, 0–90 at30fps |
| Overhead | `D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Overhead.blend` | `cf76f8df812a3c56f2146c65620094ba337f223a4bde2b7a72668da5fc47595e` | `Varangian_R9_Danish_Overhead_Step_Chop`, 0–90 at30fps |
| Sweep | `D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Horizontal.blend` | `b17752f73dde18d6cc7cd38fa8c561bdb5cb0b4b03baf61ee5166d585aedd916` | `Varangian_R21_Danish_Horizontal_Primed_Chop`, 0–88 at30fps |
| Right diagonal | `D:/CodexArtBackups/lord-varangian/right_diagonal_r6b/body/Lord_Right_Diagonal_R6B_BODY.blend` | `874651e2999fb2e0939fb0af6f246515e5b300b2023d288110bad9136ab9cb74` | corrected complete 0–90 at30fps |
| Death | `D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend` | `f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9` | `Varangian_Danish_Forward_Fall_R4`, 0–162 at30fps |

The overhead and sweep have independently animated `Lord_Mace.location` for the
sliding grip. The hidden Danish axe carries the old mace transform. The current
model instead has a separate `Lord_R26_Original_Quaternius_Arm_Rig`, attached to
`Shared_Humanoid_CC0_Rig`'s `spine_03`, with the mace parented to that new rig's
`hand_r`. Its closed original fingers and neutral wrists are protected by the
frozen R26 guard. Therefore assigning an old body's action is insufficient: the
current visible arms would remain in their carrying pose.

## Planned complete adaptation, not an implemented success

1. Read-only sample the five exact source scenes. Record full evaluated body,
   hands and mace through complete action and recovery, original active action
   slots, independent prop curves, rest/hierarchy and source hashes.
2. Preserve the original main-body action channels through a native clock copy.
   Fit both current arm chains to the observed source palm/shaft trajectories
   using their current sealed controls. Never animate the old hidden hands to
   imply that the visible donor hands moved.
3. Any reach or orientation conflict is a concrete adaptation issue. Do not
   enlarge the guards, bend the original neutral wrists, stretch limbs or rebuild
   fists. Document required target adaptation and keep the old accepted motion
   available for comparison. Different rigs make exact old hand-matrix identity
   an unproved goal, not a promised outcome.
4. Reopen and check the saved full action, actual equipped arm/chest surfaces,
   original fingers, protected model and full motion. Review multiple camera
   angles. Bake the new current cape independently for each surviving action.

Native sampling/build jobs require the root's resource grant. Original approvals
remain valid; these current-outfit actions require fresh author review. No export
or game-ready claim is made by this discovery.

## Current progress

- Complete read-only source captures: rest181, overhead181, sweep177, corrected
  right diagonal181 and death325 half original frames. All five original scene
  hashes remain unchanged; the source main-rig rest/hierarchy matches current R38.
- Current rest actor is built at `rest_actor_v1` onD with action
  `Lord_R39_Current_Arms_Approved_Rest_Body_60Hz`, native240–420@60Hz.
  Current arm/mace local controls are unchanged and all181 native guards/source
  body checks pass. Independent saved audit is complete: all181 phases, original
  protected asset/action categories and holds at421/450/540 are checked. The
  strict eight-field `REST_ACTOR_V1.json` and `REST_BODY_REVIEW.json` bind the
  actual saved scene and receipts. Fresh quiet cloth and multiview review remain.
- `current_geometry_v1` onD records all41 original visible equipped IDs at actual
  R38 frame240, before action changes. `RESULT.json` maps `objects[].array_prefix`
  to actual `_world` vertices and `_triangles` in `SURFACES.npz`; it is a source
  geometry sidecar, not a full-action or contact acceptance.
- The independent mapping reviewer owns the separate overhead native writer.
  Sweep has a complete bounded source-led curve with actual current relative
  grasp and original independent axial mace slide. All177 phases pass the exact
  rigid helmet/collar noncoplanar check; native skinned surfaces remain pending.
  The first complete right-diagonal curve remains rejected for an actual helmet
  crossing. Source-transform diagnosis isolated the entry-frame path adaptation
  as the cause. The new source-world guide and fitted/refined current-arm curve
  pass all181 exact rigid helmet/collar noncoplanar samples. Native actual
  skinned surfaces and multiview/source comparison remain unverified; head-path
  deviation reaches244mm and is explicitly subject to visual review.
- Death's exact source release chronology is recorded in the hashedD receipt
  `DEATH_RELEASE_SOURCE.json`; root is handing its adaptation to the inspector.
  `NATIVE_PLAN.json` keeps original source-speed and native playback separate.

The saved rest audit caches each actual equipped surface/BVH once per phase,
checks all181 native samples, and immediately persists observations. Decorative
overlap-count changes are compared against the approved source entry and require
localized/visual review. Original source pixels, new current actor pixels, fresh
cape physics, author acceptance and eventual native export remain distinct gates.

`build_attack_diagnostic_v1.py` is independently reviewed and frozen, without
native execution. `ATTACK_DIAGNOSTIC_V1_FREEZE.json` binds36 dependencies and
`dispatch_attack_diagnostic_v1.py` requires a separate exclusive root grant.
It derives sweep177/native240–416 and diagonal181/native240–420
from complete source samples. Human limits, original body/fists/neutral wrists,
critical physical surfaces and the strict native/guide matrix gate remain hard
checks. A source attachment contact can produce only an explicitly unaccepted
diagnostic preview when its exact triangle tuple already overlaps at unchanged
source frame240 on the explicitly eligible original objects. Novel tuples remain
critical refusals. Native face/material/joint-local/plane-offset witnesses are
required; production, cloth and install remain refused until contact review.
