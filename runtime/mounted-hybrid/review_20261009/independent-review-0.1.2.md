# Independent native review: MountedHybrid 0.1.2

Reviewer: Codex read-only agent `mounted_native_review`, explicitly authorized
by the author: “Yes, run the review.” No shared edits, game/config writes,
desktop input or game launch by the reviewer.

Exact reviewed source: `1dda34a43fc9f5353eb47f3d81c4c194d59290c3`.

Verdict: **Recommend bounded author-QA installation of MountedHybrid0.1.2.
No remaining concrete native-code blocker found for this scope.** This is not
whole-unit, navigation, visual or gameplay acceptance.

Independent export/rebuild passed100 committed harness checks and a net481
release build with zero warnings/errors. The retained queued callback,
interior-owner and native-contact probes passed86/91/90 checks respectively.
Production files in those probes matched committed source byte for byte.
Both reproduced0.1.1 failures are corrected.

The reviewer verified lock-scoped dispatch and suppression cleanup; queued
callbacks forward through the restored native entry after successful detach
instead of a freed trampoline. Callback roots remain alive, entry ownership is
checked before restoration, and shared query/shot forwarders remain callable.
Unknown patches anywhere in the complete controller refuse installation before
the eight five-byte CALL routes are written.

Native RVA195170 selects victim/global identity and publishes pending melee,
then enters state106 at the movement boundary. Native RVA188340 distinguishes
incomplete and terminal paths. The companion preserves that native contact
without manufacturing state106 or dispatching additional damage.

ABI, relay stack behavior, partial rollback, installed SE metadata, exact
identity isolation, stock output comparison and forwarding through an existing
RedBird query owner passed review.

Limits: fixtures reposition units and substitute the path builder, SE event
host, Unity/save host and shot/audio dispatch. They do not prove real route
traversal, crowded gates, moving targets, complete Fire Siphoner behavior or
visual acceptance. Those remain the author's in-game checks after installation.

Promoted artifact is the receipt-bound build
`C0E415C6A0F79CDD3AE6F9E24F6559BAC8FDD2CFAE8A26BBB7D35066D7603C2E`.
The reviewer's independently built DLL has a different hash due to the isolated
build path/PDB identity and is not installed. Fresh dependency, whole ABI,
closed-game, protected-hash and rollback gates passed for the selected artifact;
see [current installation](../INSTALLED.md).
