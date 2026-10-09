# Pre-install spear-lift clock regression, October9

Scope: U-BOR-03/U-BOR-06. Source art, lifts, body, equipment and cape approvals
remain valid. No game installation or live failure occurred. The regression was
caught while reviewing the proposed0.1.0 companion before deployment.

Observed/reproduced: After the2.533s lift, Runtime passed elapsed time since idle
entry to ActionRouter. That selected relaxed phase15 rather than phase0. The
approved lift ending joins relaxed phase0, so this discarded the verified join.
The original lifecycle harness only tested lift entry, not its ending. It also
did not cover entering relaxed stance by deselecting an attentive idle later.

Preserved exact failing production Plugin source/hash, test log and named fake
boundaries: `evidence/lift-join-baseline/` and `evidence/lift-join-baseline.txt`.
The new production-source LifecycleChecks assertion failed on that source before
the correction. Installed Preview0.1.8.1/SE2.14.1 and other game files were not
changed; no personal game session log was overwritten or needed for this test.

| Requirement | Correction and verification |
|---|---|
| Complete approved lift | Use the existing77-frame bank and one named source duration constant. No new pose/rig/cloth edit. Native combat and orders are unaffected. |
| Join relaxed frame0 | Subtract the lift duration from the private relaxed clock. Actual Runtime Tick/ArtBank test observes both final layer assignments at phase0 immediately after lift. |
| Selected stance | Selection changes restart the private attentive clock; selection does not force upright rest. Source frame0 assignment is tested. |
| Relax after deselection | Restart the private lift when an attentive idle is deselected, including after more than the original lift duration. Actual tracked final action is checked; this is still managed presentation only. |
| Protected behavior | Delayed readiness, exact saved identities, paired ghosts, owner changes, reset/recycled ID, original forwarding, other-mod art, cache and both corpse endings remain in the production lifecycle harness. No native write/audio/DPS change. |
| Release | Commit, isolated build/full-assets/whole-install gates and install receipt are separate from this fixture. No author acceptance inferred. |

Severity: visible transition defect; root cause reproduced with high confidence
at Runtime's clock handoff. Remedy is confined to its private presentation clock.
The driver's readiness, reflection/identity, selector, material assignment,
cleanup and deployment were reviewed in `REVIEW.md`; no new native-state or
detour-site risk is introduced by this correction. Self-audit by owning agent,
not an independent review. Real seam appearance and selection/stop behavior
remain for the author's in-game verdict on the eventual installed version.
