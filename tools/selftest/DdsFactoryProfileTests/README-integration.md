# Source-only DDS coordinator integration fixtures

SOURCE ONLY: these sources are not compiled or executed, and provide no PASS or native-coverage claim. The 32 unique named cases link the actual candidate `S1DdsFactoryProfile.cs`, `DdsProfileSession.cs`, `DdsFactoryPhaseState.cs` and `SelfTestGuard.cs` with the explicitly named fake boundaries in `IntegrationFixtureBoundary.cs`. A later authorized operator must select `DdsProfileIntegrationCases.Main` and independently freeze/build/run the exact source set. No project or build operator is added by this task.

The boundary stubs replace the loaded-body gate/capability, counter access, phase probe installer/flush, sidecar files, `SelfTestRun`, evidence and log-window state. Exclude the real sources for those types when linking this fixture: the substitutes must never enter the plugin. The fake receipt uses only the fixture assembly and a guard-reference identity check. It does not admit a real owner/module/body. No real hooks, owner getters, DDS factories, Unity/Pfim or Mono native APIs are called. Placeholder output rows and in-memory status persistence cannot establish checked-file durability. Tests of the guard use the actual guard source rather than a stub.

Cases cover default-off/metadata-only absence of profile and external-boundary construction, invalid run/mode, actual-guard mutual exclusion, qualification before counter construction/file creation/reads/install, null/wrong-run capability, constructor/read/installer/setup faults, partial setup containment, both-owner samples, final counter-before-flush ordering, false probe terminal, close/status faults, open window, Finish identity mismatch, null-profile required failure and cached Finish results. The late-status case deliberately retains an in-memory `passed:true` status and then throws; the actual session/coordinator must still emit required evidence FAIL with zero evidence PASS. This tests the authoritative result pair, not physical persistence. The default-off case measures boundary construction/calls, not general CLR heap allocation.

Records use the actual owner/factory/Create/Raw/Apply state transitions with plain object identity tokens. The fake installer enables real state, and the fake stop requires that capture is already disabled with clear context before reserving real line budgets and emitting `4 * Count + 4` placeholder rows. Its partial-install sentinel is an ordinary managed Boolean, not a retained Hook or proof of real partial-install safety. The fixture never reruns or inherits a PASS from the earlier 20-, 33- or 44-case suites.

`StartAtFixtureCensus` is a minimal simulated caller contract. Full `SelfTestRun` routing is not linked and remains a source-inspection obligation. At the reviewed source pin below, the actual file has required `Ev.Expect(S1DdsFactoryProfile.CheckName)` at line 130; Census calls `TryStart` and executes `Finish(); return;` on refusal at line 245, before the EditorMap advance at line 253; Finish calls `FinishRequested` at line 783 immediately before `Ev.End()` at line 784. Its `_done` guard prevents replay. The coordinator itself passes `LogCapture.Window == -1` to the real session; an open window refuses and disables capture. These source facts do not establish native execution, complete scenario cleanup, GUI/input/audio behavior or a real map transition.

Reviewed production-source pins relative to `overlay/` (later edits invalidate this readback):

| Source | Bytes | SHA-256 |
| --- | ---: | --- |
| `runtime/selftest/src/S1DdsFactoryProfile.cs` | 5309 | `490f79d2f7d8f66f7c1067f8494cf86db716fc4899e661e5402c4a8f3b07ae32` |
| `runtime/selftest/src/DdsProfileSession.cs` | 9215 | `f2a14aa111b25e10143436b2a603846a6b857303b91067e7822ade8df5399695` |
| `runtime/selftest/src/DdsFactoryPhaseState.cs` | 10906 | `ea1553af021c063a032d19fed4fc77584e36b4ecd05275c2418edda9c52a356c` |
| `runtime/selftest/src/SelfTestGuard.cs` | 16387 | `e4d52d78af6069801dcbb7221c2309179343d435c3dc6178e211ac38cd7d3cdb` |
| `runtime/selftest/src/SelfTestRun.cs` (source inspection only) | 54328 | `ab9fc407311ba05e27fed44fc6272d578d9de0bae97656ee3f89e98ef99fbfc6` |

The candidate remains unpromoted. The separately reported actual Mono 0.1.2 result does not turn these unexecuted integration sources into runtime qualification, nor qualify the new profiler's hooks or native behavior.
