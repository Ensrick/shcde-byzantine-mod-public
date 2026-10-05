# Lord animation review

**Handed to Claude, 2026-10-05:** start with
[the exact hand-off](CLAUDE_HANDOFF_2026-10-05.md). R21 complete motion passes
its scoped quarter-frame guard checks. Fresh trial-9 Cloth still contacts the
right arm/bracer during recovery. Neither is author-approved; no game export.

**Latest author correction:** R20 motion is rejected for elbow lockout, too little
waist/shoulder participation, uneven playback and a rigid cape clipping through
the body. Preserve its purple trousers and stable jacket. Follow
[R21 scope](strike_r18/R21_WAIST_SHOULDERS_CLOTH.md); no export before new review.

**Historical, motion rejected:** [R20 softer crouched strike](strike_r18/R20_SOFT_CROUCHED_STRIKE.md)
restores matching deep purple trousers and adds a bent-elbow downstroke, more
crouch/trunk participation, and complete slower recovery. The saved candidate
passes 271 half-frame core native/equipped checks; meshes and all 30 source
actions are preserved. All four complete production-material views are rendered,
and whole-action contact sheets and decoded GIF samples have been inspected.
The author subsequently rejected this motion. No sprite export or game deployment.

**Current appearance correction:** [R19 jacket flicker](strike_r18/R19_JACKET_FLICKER.md)
preserves R18's complete motion while replacing the live garment-trimming Boolean
that intermittently deleted the covering. The derived trim is rebound to the
native skeleton. All five complete views are rendered and sampled images reviewed;
author review and garment-contact cleanup remain pending. No export.

**Current correction:** [R18 saved review](strike_r18/SAVED_REVIEW.md) contains
a complete forward diagonal two-handed attack, backward step and recovery.
The original fists/native protection and source assets are preserved. All
865 core reopened motion samples pass. Two covered rear-waist triangles contact
the trousers, so aggregate outfit clearance remains failed. Five-camera playback
is complete and sampled images have been inspected; author review is pending
before export. No game deployment. R15/R17 remain
rejected diagnostics. See the saved review for the exact scene and check scope.

**Earlier correction:** R15 rebuilds the downstroke from the accepted R13 overhead.
The author rejected [R14](strike_r14/README.md) for arm/torso clipping and unnatural
articulation. Its forearm/armor intersections are now measured as negative
regression evidence. R15 adds trunk flexion, guided elbows and arm-clearance
checks. Motion review, outfit clearance and recovery remain pending; no deployment.

Owner: this fork, 2026-09-30. Follow `../../AI_ANIMATION_WORKFLOW.md` and
`../../ART_PROCESS.md`. Vanguard work belongs to the other chat.

**Accepted preparation, 2026-10-03:** [R13 overhead preparation](overhead_r13/README.md)
places both original fists above the forehead with the mace angled up/back,
and brings the right grip 270 mm closer to the left. One held pose only;
multi-angle review and fresh static checks are ready. Raised sleeve/cape fit
remains unfinished. Follow the new reference workflow; inspected library clips
provide limited context, not an exact two-handed strike donor. Author accepted
the shown overhead position with “good”; R14 continues from that pose.

**Accepted shown correction, 2026-10-03:** [R12 articulated armor skirt](skirt_r12/README.md)
replaces the frozen display skirt with a native pelvis/thigh/root binding and
bounded rear-panel clearance. Saved stance and 13 small leg-motion probes have
zero trouser crossings. Original outfit, fists, pose and actions are preserved;
underlying waist/body and existing arm contacts remain documented. Still/GIF
author review was accepted with “This is good”; full actions and game export
are not completed, and full outfit clearance is not approved.

**Previous correction, 2026-10-03:** [R11 upright combat stance](combat_r11/README.md)
raises the mace to 58 degrees, broadens the planted feet and primes the hips/chest
with an 8/16-degree turn. Original fists and model materials remain preserved.
Fresh static checks and multi-angle review are ready; author pose review pending.
Sleeve/bracer contacts remain documented. No motion or game installation.

**Previous correction, completed 2026-10-03:** [R10 combat stance](combat_r10/README.md)
raises the two-handed mace and adds a broader planted stance with modest knee
flexion. Original fists, materials and checkpoints are preserved. Fresh static
arm/leg/heel/contact checks completed; author requests R11's more upright weapon,
wider base and hip/chest priming.
Sleeve/bracer armor contacts remain documented. No motion or game installation.

**Accepted appearance, 2026-10-02/03:** [R9 lower carry](carry_r9/README.md) lowers the
two-handed mace and both hands while preserving the restored native fists.
Matched front/side and unobstructed arm reviews are ready. Armor seating remains
unfinished; the author accepted the shown static carry, with no sprite export
or game installation. R8 fist appearance was accepted, not the complete fit.

**Earlier correction, 2026-10-02:** the author rejected R6's deformed/wrong-way
left arm. R6 is a negative case. The separate [R7 foundation](arm_foundation_r7/README.md)
calibrates fixed native shoulder/elbow/forearm/wrist
controls from the preserved A-pose, adds a standing-guard profile and tests
the real skin as well as bone matrices. Foundation and grip review remain
pending. R4 gold and the original model checkpoints remain preserved.

**Latest correction, 2026-10-02:** [R4 muted mace gold](guard_r4_mace_gold/README.md)
reduces only the weapon's base-color saturation toward the armor palette.
Material author-approved; the preserved R3 pose was superseded by the separate R5 review.

**Current author direction, 2026-10-02:** start the Lord actions one at a time,
with the author directing each small correction. Begin with the held standing
guard. [Working checklist](WORKING_CHECKLIST.md) and [first R3 layout](guard_r3/README.md)
record actual preservation checks and unfinished grips/sleeve fit. The source
model remains R43; no game files or sprites changed. Research and R0 notes below
are historical context, not the current work state.

**Current direction, 2026-10-02:** research the complete Lord animation set
before starting motion edits. [Requirements](../ANIMATION_REQUIREMENTS_2026-10-02.md)
recheck the current game's native blocks/tables and identify draft gaps. The
model checkpoint is R43; the R0 equipped baseline below remains historical.
No animation changes or game installation were made by this research pass.

**Current priority (author, 2026-09-30): model edits first.** Temporarily hide the
mace and use an A-pose for review; deepen cape red and tuck sleeves/boots beneath
the splints. See [model correction R1](../model_edits/README.md). Grip and motion
work below is deferred until the model review, not canceled.

Baseline: `../Lord_Gilded_Lamellar_Candidate.blend` assembled with the current
`../helmet_mask/{gear,costume,mace}.py` adapters. This is the gold masked helmet,
gilded lamellar, team sleeves/skirt/boots, red mantle and two-handed ornate mace
used by the latest installed Lord package. The adapters, source meshes and
scene all contribute to its identity; `r0_baseline/manifest.json` records hashes.
Assembly is saved locally in an ignored scene and reopened before review.

The native `held_sword` field means weapon held; the current appearance is a
mace. Old sword-only validators do not certify its two-handed grasp.

| Native action | Source / budget | Review status and next work |
| --- | --- | --- |
| Keep-door standing guard | Slot 171 / armed-walk frame 11; zero-based primary phase 5 held | First baseline review; verify both grasps and full arm chains before editing |
| Calm walk | `Walk_Loop_Shared_Upright`; 32 poses including alternates | Existing draft; fresh whole-cycle review still required |
| Armed walk | Same walk with guard blend and settled phase 5; 32 poses | Existing draft; same grip prerequisite, then gait/contact review |
| Greeting | Procedural anchors on shared idle; 48 poses, five native table sequences | Needs review and suitable whole-body donor for substantive rebuild |
| Inspection / other guard | Procedural anchors on shared idle; 30 poses | Needs review; do not invent a separate unsupported native idle slot |
| Melee A / B / C | Procedural rough 70-pose block, native sparse A-B-C-B order | Needs full-body source work; root-only spin already flagged by native audit |
| Defeat | Procedural 28-pose kneel/fall, final hold | Needs current equipped review, release/contact/ground checks |

The Lord has no native digging, ladder, run or celebration animation. Preserve
the existing 1,680 primary + 256 alternate slots, eight facings, 72 rendered px/m,
64 atlas pixels/unit and fixed ground pivot. Carrier timing is static analysis,
not a live trace. Label any unverified walk cadence as preview speed.

## R0 contract: establish the current equipped baseline

- Allowed: isolated assembly, read-only measurements and new review images.
- Protected: all six actions, body and finger geometry/poses, equipment transforms,
  materials, model scale, installed art and runtime code. No animation correction yet.
- First evidence: standing guard front, both sides, back, three-quarter, game
  camera and grip close-ups. It is a held native pose, not a breathing loop.
- Checks: slot mapping, action fingerprints, finite transforms, nonempty hand
  regions, original finger local pose, evaluated limb lengths and wrist/shaft
  diagnostics. Missing anatomical calibration/contact tests remain untested.
- Status: baseline review, not author-approved and not ready for sprite export.

### First review findings

Fresh-reopen audit covers 474 keyed/halfway samples in six actions. All transforms
are finite, all 40 finger bones keep their source local pose, and the largest
measured arm/leg length delta is 0.00036 mm. These checks do not certify anatomy
or contact. Both current IK constraints use chain count 3, stretching enabled and
no elbow pole target; the sampled lengths did not show measurable stretch.

`r0_baseline/grip_diagnostic.png` shows the lower hand beside the haft from the
side. The grip targets are near bone tips, not calibrated palm frames. First
pending correction: locate both palm/grip frames on the actual Lord hand meshes,
then make a separately reviewed lower-hand correction with its full arm chain,
preserving fingers and the upper-hand/weapon/body baseline where feasible.
Do not retarget attacks while treating this mount as an approved grasp.

Keep the outfit unchanged during that correction. The current cloak is skinned,
not cloth-simulated, and still has a broad shoulder shelf; that is deferred
costume work. The old rough melee and late defeat drop are also deferred until
their own action review. Approval remains pending on this current equipped pose.

Run from the repository root, headlessly:

```powershell
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/lord/Lord_Gilded_Lamellar_Candidate.blend -Script art/lord/animation_review/review_baseline.py -ScriptArgs assemble -Tag lord-baseline-assemble
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/lord/animation_review/r0_baseline/Lord_Equipped_Baseline.blend -Script art/lord/animation_review/review_baseline.py -ScriptArgs audit -Tag lord-baseline-audit
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/lord/animation_review/r0_baseline/Lord_Equipped_Baseline.blend -Script art/lord/animation_review/review_baseline.py -ScriptArgs stills -Tag lord-baseline-stills
```

The review uses Cycles, Standard/None and the shared `hoplite-b` sprite lights,
with team tint applied on the 3D materials. This differs from the older Lord
Workbench atlas/reviews: it is a new review renderer, not a silently changed
production recipe. Do not claim the installed pixels already have this shine.
