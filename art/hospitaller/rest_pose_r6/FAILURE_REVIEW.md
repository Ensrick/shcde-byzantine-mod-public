# Relaxed Rest R6 Review

Owner: Sol (Codex, Hospitaller chat), 2026-10-09. X-ORDERS-03 remains OPEN.
This is a self-review, not independent review or author acceptance.

## Current Contract

Author: "Sword is still about 10% too small, make the shield not touch his
helmet, give him a normal rest position with the sword tip down, hand at his
side, shield slightly raised at chest level without covering his helmet."

| Requirement | Evidence | Scope |
|---|---|---|
| Whole sword another 10% above R5 | Uniform hand-anchor scale of all four parts; saved rigid mounts | Not a blade-only scale or 110% of R4 |
| Upright normal rest | Fixed front, both sides, rear and game-oblique renders | A separate static pose, not a finished idle loop |
| Sword down beside hip | Rendered side and front; actual blade/guard/body contacts | Original physical grasp and finger pose protected |
| Shield below and clear of helmet | Evaluated triangle contact and nearest-surface samples; rendered views | First downloaded heater only |
| Natural connected arms | Native fixed lengths/socket checks, actual forearm/torso selectors and unobstructed renders | Numeric results do not establish universal joint ROM |
| Cape/mantle match new pose | Standing-derived hanging shape in actual new Spine2 frame, frozen meshes | Failed native static settle excluded; not motion bakes |
| Preserve source and other work | Fresh-open mesh/UV/material, native rig-rest, fingers and action preservation | No source overwrite, install, game launch or desktop control |

## Rejected Trials

Private trial labels are relative to the new rest-pose scratch root. They do
not replace the protected R5 source or prior approvals.

- A: an absolute right-wrist target was unreachable after the donor transfer.
  The fixed-length solver refused it instead of stretching the arm. Resolve
  positions from the actual transformed shoulder, and select the newly imported
  donor action rather than a potentially colliding existing action name.
- B: a board-only upright target left the hand approximately perpendicular to
  the forearm. Do not call a connected elbow/socket test a wrist-fit pass.
- C/D: principal board extent was an unreliable authored "up"; strict lowering
  then made the wrist unreachable. Map normalized source +Z through the actual
  unchanged mesh transform. Do not infer up from whichever PCA axis is largest.
- E: actual front/side renders showed helmet coverage and a sword pointing
  behind the figure. Existing numerical equipment checks did not test these
  requirements. Preserve the rejected angle renders and check the complete pose.
- F: a strictly neutral-wrist bounded shield search found no compliant pose.
  Do not silently weaken its clearance requirement or independently rotate the
  shield away from its hand.
- G: a near-downward hand axis made a slerp factor exceed one. Clamp the bounded
  adjustment to its actual angle; preserve the failed command result.
- H: helmet contact/height was clear, but evaluated board/body and sword/body
  triangles failed. Rendered front alone hid the blade/leg contact. The inherited
  donor clavicle orientations also put the right shoulder origin too far back;
  explicitly orient the native clavicles and fit the entire arm chain. Add actual
  board/body filtering and actual forearm/torso gates rather than treating the
  board/helmet result as approval.
- I/J: a wider reachable search still failed actual board/body contact. Its
  best-contact anatomical report isolated remaining forearm/leg contacts.
  Relax the native clavicle naturally and search a small physical board stand-off,
  extending its existing supports while preserving the wood grip/strap mount.
- K: equipment/body and arm/torso tests passed, but the enlarged blade extended
  below the floor. Do not silently shrink the sword or raise the whole character.
  ground_fit.py retains the requested size and side-of-hip hand, reduces wrist
  bend10 degrees and rechecks actual metal/body and ground clearance.
- Cloth L:90-frame native static simulation was not settled (maximum final local
  steps0.13 mantle/0.49 cloak). Rendered cloth was bunched and crossed the shield.
  The misleadingly named cloak pin group has328 strongly weighted vertices,
  including the back below the neckline; moving its whole centroid to the neck
  raised the garment incorrectly. Garments also already have a Spine2 bone parent.
  Preserve this failed simulation/receipt/renders. The final static route keeps
  the standing-derived hanging mesh in its evaluated new Spine2 frame, without
  adding another speculative live solver. Future cloth animation remains open.
- Static M: preserving the hanging seed removed the shoulder bunching, but
  actual renders still showed the left mantle/cape passing through the shield.
  Static N applies only localized feathered copied-vertex fitting behind the
  held board. Its evaluated shield contacts are0 for both garments. Originals,
  UVs and materials are unchanged; this is not a new cloth-motion solution.

## Final Bounded Evidence

Static N fresh-open:87 protected source mesh/UV/material signatures,78 rest
bones,50 original finger poses,101 source actions. All four sword parts have
uniform1.10 scale above R5. Socket gaps0; wrist-axis angles15 right/30 left.
Actual blade/guard/pommel-body and metal/glove contacts0; wood/glove compression
reported separately. Actual board/body and board/helmet contacts0. R5 projected
helmet clearance is RED (-1.235 front/-0.712 oblique), while N is positive
(0.640/0.177). Sword lowest Z0.116 above the floor. Both nonempty forearm/torso
selectors have0 crossings. Native Cycles32 produces five equipped and three
unobstructed views, with exact paired-alpha/framing/readback checks.

Cloth/body and mantle-collar/helmet intersections remain reported and OPEN,
not passed by silence:751 mantle/body,1045 cloak/body,36 mantle/helmet pairs.
No full garment rig, simulation loop, animation transition or installation is
accepted here. The three promotion-guard tests verify rejection behavior only.

No game files were changed, so no installed bytes/log were replaced. R5 remains
the rollback/source checkpoint. Private command logs from H onward and trial
scenes/receipts are retained. Earlier failures are recorded above from tool
outputs; no claim of complete shell-log preservation for A-G.

## Known Boundaries

The Quaternius CC0 Idle_Loop reference is a human-authored body scaffold, not
proof that its transferred shoulders or our edited equipment pose are correct.
Native surface selectors must be nonempty; grip wood may intersect the closed
glove deliberately, but guard, blade and pommel are not allowed through it.
This pass does not accept downloaded-source licensing, all shield variants,
full animation transitions, cloth loops, sprite atlases or live integration.
The author must review the delivered static views before this pose is promoted.
