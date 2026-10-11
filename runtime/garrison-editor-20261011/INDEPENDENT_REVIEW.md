# Independent technical review: Garrison SDK mapper diagnostics

Reviewer: Codex `tab_state_audit` subagent, October11,2026. Read-only independent
review of the Garrison agent's candidate; writes only to this ignored audit
directory. No game/desktop operation or installation. The cause of the author's
placement failure remains unresolved; this review concerns safe observability.

## Exact reviewed inputs

| Input | SHA256 |
| --- | --- |
| Actual captured SDK1.0.0 | `fcfdaf11545500048af11db82a815113433ce59beb4edeaf69e8de1661db8471` |
| Candidate SDK1.0.0.1 | `33093fe2cf8e5544123a384778d7bd9d27c93a15143daacdc3cd55f21691e9e2` |
| `runtime/garrison-editor-20261011/Program.cs` | `b6227c7de3f5995c39967e5551bdbf93e292118f6a9f237b764b3e5ed2316cb8` |
| `runtime/garrison-editor-20261011/recipe.json` | `8e44e18ba194a0c194f2ee82054fa9233bbafa83b28cc4e9ebb9aa00ea09d6d6` |
| Actual managed game | `bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789` |
| Actual SE2.14.1 | `b170f163e69f7e8f64bda5874d282f4eb5ae5d9d1852e985ed6bef194c80d780` |

The patcher refuses a changed SDK baseline, managed game, SE hash, mapper or
budget before writing a candidate. It does not overwrite the preserved SDK.
The existing installed SDK's Begin/Start/Place method IL was also inspected
independently here before reading the patcher.

## Findings and verification

1. **Exact forwarding preserved.** BeginPlacement keeps the original availability,
   Unity-instance equality, native dispatch and action==5 decision. New Gate
   returns its exact original Int32 input. StartMapperHook's existing native
   trampoline remains once before event emission; its result is returned
   unchanged. PlaceMapperHook preserves Pre/native/Post order, original arguments,
   SkipOriginal and existing finally/catch structure. Uninstall adds a trace
   before its existing capability/delegate cleanup. No dispatch retry, cursor
   assignment, cost or paused-gate change occurs.
2. **New state reads are benign and pinned.** CurrentSubAction is an additional
   read of the actual named pure managed Int32 field getter. Identity reads the
   loaded EngineInterface and SDK modules' MVID via type metadata. It does not
   use a ViewModel singleton getter, instantiate UI, hash/read files, call Unity
   methods, enumerate disk state or alter native memory.
3. **Diagnostics are bounded.** Emit filters mapper87 before counting/logging;
   Interlocked permits only64 records per loaded SDK instance. Placement logging
   exits before Emit for constructing previews and any mouse state except1.
   No GUI update or other per-frame hook was modified. Emit catches logger/
   formatting failures; Identity catches metadata failures and rejects foreign
   mappers/exhausted budgets before metadata lookup. The scalar Gate
   always returns its input. The whole-process budget may suppress later traces
   after many interactions, so absence after budget exhaustion is unknown.
4. **No native write/new hook/dependency or original-layout changes found.** Only
   four original methods change;255 other methods, all original type/field/member
   metadata, resources and assembly references are retained by exact comparison
   against a freshly reconstructed candidate from the pinned baseline. One
   internal helper type contains five methods and two private count/active fields.
   Existing assembly identity stays1.0.0.0; only BepInPlugin version becomes
   1.0.0.1. All native fingerprints/contracts/hook construction remain unchanged.
5. **Independent exact-scope run passed.** Ran the actual built patcher's `test`
   mode against the preserved installed baseline and exact candidate. It rejected
   the silent baseline, passed96 actual Begin instruction-stream comparisons
   across unavailable/delayed/destroyed/paused/native-failure/native-success
   controlled states, and rejected foreign-method, edited-method, helper,
   field-layout and version corruption. Output: `sdk-independent-scope.json`.
   UI/native callees in this interpreter are explicitly modeled.
6. **Actual CLR helper/forwarding evidence independently rerun.** Executed the
   actual RuntimeProbe separately against both exact baseline/candidate, writing
   `sdk-independent-runtime-baseline.log` and `sdk-independent-runtime-candidate.log`
   here. Both passed six native-result/
   R3-event cases,48 placement argument/claim/preview/mouse cases, actual loaded
   MVID reads,64/200 log budget, and missing/throwing logger containment. Both also
   passed injected native-trampoline exceptions (Start propagates without event;
   Place emits exactly one finally/Post before propagation), and actual R3
   observer-error injection retaining native forwarding/original error catches.
   Native
   trampolines are fake delegates; installed R3 event delivery is executed.
   Native-game initialization, live detour ordering and GUI placement are not
   established by these tests.
7. **Consumer contracts retained.** The actual80-module consumer audit finds
   Naval/Garrison references to SDK1.0.0.0 and dependency attributes unchanged,
   with zero SDK baseline-hash literal pins. Computed/external unindexed hash
   checks are explicitly outside that scan. Whole-install/native ABI checks are
   still mandatory for the committed-export candidate before promotion.

## Budget observability finding after root review

Root correctly identified that mapper87 also represents ordinary native
Barracks. Candidate `252ab4...` filters only the mapper, not the custom SDK
request. Ordinary native Barracks calls can therefore consume the64-record
global budget before any Garrison SDKBegin. One native mapper87 start produces
three records, and one committed placement produces four: nine ordinary Barracks
start/placement cycles can use63. The first Identity record then uses64 and
silences the availability/dispatch diagnostics that this probe is intended to
collect. Constructing-preview calls are excluded, but committed native calls are
not. This is a high-confidence diagnostic coverage defect, not a native gameplay
regression. Prior tests protected the64 ceiling without testing stock calls
before the first custom request.

Recommended bounded correction: keep diagnostics inactive until the first
mapper87 SDKBegin/Identity activates a private helper flag, so earlier stock
mapper hooks do not log/count. Emit an explicit last-allowed budget marker or
provide another bounded attempt quota so later silence cannot be mistaken for a
missing callback. Preserve all original native dispatch/event semantics. Sent
this finding directly to root and the Garrison owner for correction and a new
actual-hook stock-before-custom regression.

### Budget correction independently verified

Final candidate `33093fe...` adds only private managed diagnostic activation:
Identity activates tracing at relevant SDKBegin; Emit drops ordinary native87
calls before activation without logging or incrementing count. Its64th allowed
output is now explicit `stage=budget-exhausted mapper=87 value=64`. Gate still
returns its original scalar because Emit changes only its own by-value arguments.
No game state/native pointer is written by this activation flag or marker.
Independently reran exact-scope/96BeginIL/five-corruption tests and both actual
CLR baseline/candidate probes after this correction. The candidate's200 actual
ordinary Barracks Start+committed-Place cycles left count0 and no logs; explicit
Identity then Gate recorded the first availability. All previous native-result,
placement, native-error/finally, R3 observer-error and helper-budget/logger cases
also passed on this exact final hash. The coverage finding is resolved for the
first SDK request; later traces beyond the marker remain explicitly unknown.

## Final technical verdict and limits

**PASS for the behavior-preserving diagnostic probe.** The root's budget concern
is resolved by the independently verified correction above. Independently reran
exact-scope and actual CLR
boundary/exception/helper checks on the final candidate hash above. The native
trampolines/UI boundaries remain simulated where explicitly described. This is
a behavior-preserving **probe**, not a
causal placement correction or evidence of successful in-game recruitment.
Fresh official currency, committed-export checks, assembled-stack ABI gates,
baseline/protected-input rechecks, game-closed lock, receipts and rollback remain
the parent's release responsibilities. A build or successful trace emission must
not close the placement issue without the author's actual corrected result.
