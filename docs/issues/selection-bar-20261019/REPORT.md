# Selected-unit bar — GitHub #64

**OPEN.** [GitHub #64](https://github.com/Ensrick/shcde-byzantine-mod-builds/issues/64) reports custom units grouped with their stock donor. E-04/S-EDITOR-05 mirror this existing defect. S-EDITOR-04 still covers catalog/images/hover/stock tabs. [Earlier triage](../unit-runtime-20261013/TRIAGE.md#selected-unit-identity-github-64) is preserved. The 2026-10-19 live open-issue query includes #64; no author acceptance is supplied.

## Installed baseline, private feature and source isolation

Installed Units baseline: `ee793d47f01f9df9ae3bbc2a388e86181fb126e4d34f01aa01b0561697375bc7` (406016 bytes). Private, uninstalled N4: `44090e73aa9d144d0cb9795d3b0f5d96ac731d6dffc56a30735276d4463ce682` (428032 bytes), from source `6d5a8112d3073f52403c314c9606891836e7ff8c`.

The baseline inventory has no SelectionBar family. N4 adds active grouping/UI behavior: its constructor installs managed hooks for HUD_Troops.SetupSelectedTroops and MainViewModel.TroopsLeftClickCommand/TroopsRightClickCommand. Source6d uses LibraryLoaded→UnitsPlugin.Start (lines95/99), constructing SelectionBar at line326. These facts use the authenticated original source under `_work/bc7-dds-20261012/owning5-b9-1/source`, not the mutable checkout's later TryNativeStart shape.

Original source6d SHA256 identities:

- `runtime/units/src/UnitsPlugin.cs`: `1b41ca1c939dc041ca9671ea22be7cbd072841cf0e97387d520431d0952c8df2`.
- `runtime/units/src/SelectionBar.cs`: `a5bd495bd087ae3d816038de1d9678f2e2ca1d1d527bee0e19781e521c427908`.
- `runtime/units/src/SelectionBarPolicy.cs`: `74dd26e6630cafa5a88074ae0cdb2df9732cbd1c7e03f3fcdf2cfb865fa423eb`.

Commit `f98b53eb0fa862dcfaeca90ea9ebfec1b37283ba` admits **source isolation only**: EnableExperimentalSelectionBar defaults to false; accepted true/false build values control the experimental symbol, inclusion of SelectionBar.cs/SelectionBarPolicy.cs and startup references. Feature sources remain intact. This does not fix #64, install a runtime toggle or qualify the active feature. Historical N4 bytes stay unchanged; a fresh cohort must bind the new source/compiler inputs. No new compile, native/UI result or installation is claimed.

## Three private-feature source concerns

The source review establishes these static paths, not observed live failures. Lines below refer to source6d SelectionBar.cs.

| Finding | Condition and result | Required focused control |
|---|---|---|
| S64-EXCEPTION-AFTER-ACTION (435/458) | Exact-ID SelectWhere action completes, then logging or HUD.SelectedTroops throws. CarrierClick catches and calls the native type-wide original without an action-complete guard. | Fault after command completion; prove no duplicate or broader action. |
| S64-FAULT-RESTORE-ESCAPE (481/381) | HideButtons/logging throws inside Fault before its restoration try. The exception escapes and native layout restoration is not attempted. | Fault UI hiding; attempt fallback/cleanup and preserve the first exception. |
| S64-DISPOSE-RESTORE-AND-QUIESCENCE (552/234) | Dispose omits native page/rollover/layout restoration and cleanup can stop early. HUD replacement loses old-parent button ownership; no callback quiescence protocol is recorded. | HUD replacement, repeated Dispose, each cleanup failure and callback quiescence; real Noesis lifetime/thread behavior remains separate. |

No matching actual closed SelectionBarChecks execution receipt was consumed. Source/policy/signature checks do not establish constructor/hook/event execution. Retained slot IDs across lock intervals, multiplayer transitions, lock ordering, Noesis/Unity lifetime, input and pixels remain unexecuted boundaries.

## Scope and completion

Root's accepted DDS policy protects active selection/identity behavior. Existing Units Start review explicitly identifies a new non-DDS feature and requires separate qualification. Its body explanation and the O-to-N4 identity bridge do not authorize feature admission; raw PG2 FAIL stays preserved.

Verify correct icons/counts and exact selected command subsets for stock Swordsmen, all three Varangian loadouts and Knight Champions, alone and mixed; preserve stock behavior after save/load, recruitment and editor placement. Correct and qualify the three source concerns, then establish actual hook/UI/lifecycle behavior and the author's current in-game verdict. Knight Champion is a reported test participant, not a new required unit in the eight-unit Byzantine roster. No parent/unit acceptance follows from this report.

## Evidence identity

Checkout-local receipts below are under `_work/bc7-dds-20261012/`; they supplement the committed facts above and are not release approvals.

- `owning5-fullyheld-6d-4/scope-data-independent-review-1/SELECTIONBAR_ACTIVATION_READBACK.json`: `dec959128eaa8d49255856cfb8e8060e533aff9e2928c9a16cd457be4854b875`.
- `owning5-fullyheld-6d-4/pending-body-behavior-review-1/selectionbar/REVIEW.json`: `bc229e9ea0086378b62db517e1930afede3a8b5efa00741828942207017f1bba`.
- `owning5-fullyheld-6d-4/scope-policy-proposal-1/ROOT_DECISION.json`: `47a0819e26490b04dffc873428dcc7ea55d28bffe86f651cfe1dba73e705fb6b`; Units policy protects active selection. Prior Start authority: `8f227c9c630c61241a0ba3e9006bc5b32016efbe47efdbf4355bfa69070405c6`, methods[19], EXPLICIT_NEW_SELECTIONBAR_CONSTRUCTOR_BEHAVIOR_NOT_DDS.
- Default-off source diff: `613a7f1e7ae2d455c8df92e1d55d207396fdd076d73242eb647fb7eaa39a3e72`; subsequently admitted by f98b53eb above.
- Live GitHub snapshot: `dds-followups-20261018-1/backlog-20261019-1/github-open-issues-live-20261019-1/READBACK.json`, `0411c79b8a6fe4a1749d4b89c7baa8201552bcb47f765dbbcad475ea85daa9d4`, issues[62]. Scope comes from its exact #64 body; open-query membership supplies the recorded open state.
## 2026-10-20 Command and fault recovery source corrections

Two source concerns are corrected and qualified offline; #64 remains OPEN and
the feature remains default-off and uninstalled. Carrier clicks now latch the
first native dispatch attempt. A partial native effect, logging failure or HUD
refresh exception cannot fall through to a second, broader type-wide action.
Before dispatch, native fallback remains available. Paused behavior is preserved.

Fault handling attempts owned-button hiding, page/current-page reset and native
setup independently, before protected diagnostics. It retains the primary
exception and does not declare failed paging restoration complete. Diagnostics
distinguish native restoration from incomplete overlay cleanup; even exception
formatting occurs within the protected logging action.

The existing UnitsChecks family now compiles the actual SelectionBar and Policy
with explicitly doubled Noesis, hooks, logging, native calls and placement.
Original source reproduces 13 expected failing fault cases and passes the pause
control; these characterize two corrections, not 13 independent bugs. Review
caught inaccurate recovery status, then an introduced unprotected formatter.
The intermediate candidate fails the added formatter case; the final candidate
passes all 15 cases. Actual compiler/test exits, stable selected inputs and
zero-process job closure are retained. Original and intermediate evidence is
unchanged; no broad unrelated suite was replayed.

Full HUD replacement/button ownership, failed-restoration retry, reentrant
teardown, actual dispatcher/thread ownership and native hook lifetime remain
OPEN. This is not a production-plugin build, active UI or author acceptance.
Selection policy and the exact pending SE rollout package remain unchanged.
Evidence: local ignored `selection-bar-source-audit-1/private-correction-4`,
closed readback 0dbc7ed3 (10,968 bytes), full patch 0b018bb5 (51,345 bytes).

