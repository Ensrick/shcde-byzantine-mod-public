# Garrison availability lifetime evidence

INSTALLED diagnostic SDK1.0.0.2 from `fc4d082529`, not a placement correction.
[Installation and rollback](INSTALL.json); [independent review](INDEPENDENT_REVIEW.md). Icon work is STOPPED
at the author's direction. This source owns only the SDK availability investigation.

The exact SDK1.0.0.1 author session records startup mapper-ready, then five editor
attempts with `sdk-available=0` and no native dispatch. Availability is a stored
Boolean; it does not freshly compute hook health. The only discovered normal
managed clearing path is SDK `OnDestroy -> Uninstall`, but its execution and
origin in this session are unproven. The old trace was inactive before the first
click. [Incident, audit and acceptance limits](INCIDENT.md).

Four original methods receive bounded managed diagnostics: the private setter
AFTER its original store, Awake AFTER its existing logger assignment, OnDestroy
entry, and mapper87 Begin entry. No early availability/event read occurs; the
existing static initializer has the same instructions/targets, with normal
Cecil token renumbering possible. All other methods, original fields/layouts,
assembly references/resources and public API identity remain preserved. Existing
mapper traces and their independent64 budget remain unchanged. BepInPlugin
version becomes1.0.0.2; assembly identity stays1.0.0.0 and historical ready text
still prints1.0.0.

`GARRISON_LIFETIME schema=1` has its own64-record startup-to-click budget and an
explicit final budget marker. A flag-write record names the incoming value and
up to four managed caller methods. Awake/destroy/begin records correlate thread,
SDK Assembly object identity, MVID and managed component identity against the
registered BepInEx SDK component. The actual pinned registry/Instance getters
are plain managed field reads. Metadata uses RuntimeHelpers.GetHashCode and
ReferenceEquals; no Unity APIs, game/native reads, filesystem census or new hook
runs. Registry/metadata/logger errors are contained. An Awake record may say
instance-pending because BepInEx assigns Instance after AddComponent returns.
Matching MVID alone cannot distinguish separate loaded Assembly objects.

Interpretation requires the preserved full session: value0 writer with OnDestroy
origin proves SDK cleanup executed; an earlier value1 then value0 provides its
ordering. Different registered/caller Assembly identity demonstrates separate
initialized copies. Registry-error/missing and budget exhaustion are unknown
coverage, never successful placement. No writer despite a false click remains
an unresolved runtime/identity gap; do not force availability or cursor state.

The wrapper exports only committed explicit source inputs, builds production
regressions, checks fresh official SE currency/current consumer bytes and full
native ABI, then prepares a one-file generic upgrade manifest. Root owns the
game-closed shared-lock install, receipt/protected inventory and rollback:

```text
python runtime/garrison-availability-20261011/release.py build --game <game> --source-ref <commit> --baseline <captured SDK1.0.0.1> --out <fresh stage>
python runtime/garrison-availability-20261011/release.py install --game <game> --plan <stage/plan.json> --dry-run
python runtime/garrison-availability-20261011/release.py install --game <game> --plan <stage/plan.json>
```

Rollback uses tools/abi/rollback_abi_migration.py with the generated receipt and
dry-run first. No game launch or desktop control. Only the author can establish
the actual Mono lifecycle origin and later corrected placement. G-01 remains OPEN.
