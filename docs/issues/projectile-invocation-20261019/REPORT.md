# Projectile invocation contract: controlled qualification, 2026-10-19

Source3 now passes **full-project Csc compilation with 162 warnings**, after a seven-byte unsafe-context correction. Source2 previously passed **14 controlled selected-source groups** using real pinned R3. These are separate qualification boundaries. The proposal has not been shipped, installed, or published; no maintained shipping SDK capability is established. [Naval N-15](../../../../shcde-naval-mod/ISSUES.md) and [Vanguard P-09](../../../ISSUES.md) remain open.

The frozen source2 proposal is preserved in [UPSTREAM_SOURCE_PROPOSAL.diff](UPSTREAM_SOURCE_PROPOSAL.diff), with its [source3 unsafe-context amendment](SOURCE3_UNSAFE_CONTEXT.diff) and [LGPL-3.0.txt](LGPL-3.0.txt). [QUALIFICATION.json](QUALIFICATION.json) records exact source, compiler, receipt, test-program, runtime-artifact and historical-failure identities without machine-specific paths. The patch is based on upstream [4014ca67](https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/tree/4014ca67c96974a5e6d697665baf5351cbfebde6); it remains an unpublished local proposal.

## Problem and ownership

The audited installed SE 2.14.2.0 assembly is SHA256 `577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175`. Its ordinary projectile wrappers raise mutable Pre, may skip Original without Post, and create a distinct Post from original wrapper arguments. They expose no trusted invocation ID or guaranteed terminal attempt. Retained Pre frames and consumer stacks therefore cannot prove an active Original-call lifetime. No claim equates that complete installed assembly with the later upstream source.

Naval needs a trustworthy association before implementing selective ship-arrow protection. Its current projectile-kill callback supplies no such pre-damage proof; its target-acquisition requirement is separate. Vanguard's Runtime has a source-supported same-source nesting defect in its slot-keyed beforeShot capture; the proposed producer ID can support a future correction, but that consumer is not changed or qualified here.

The owned SDK does not own these projectile Original boundaries; Framework's other planned native sites do not supply them. The chosen scope is an additive upstream amendment at the existing producer, with a possible later named SDK facade over an officially supported capability. No competing native hook, generic broker, weakened EventHook constraint, SDK stub, or private SE installation is introduced.

## Proposed managed contract

Eight upstream source files change: six existing files and two new typed-helper files. No native address, pattern, signature, combat value, raw Ex stack read, damage register write, or consumer callback changes.

- Shared positive attempt IDs and entry generations identify damage and spawn attempts. Separate thread-local Current snapshots exist only around each actual Original delegate invocation expression, with try/finally restoring a valid enclosing snapshot.
- Final arguments are frozen after legacy Pre and the skip decision. Starting observes the frozen spawn arguments before its own active window. An outer finally attempts a terminal notification for skipped, failing, and successful spawn attempts.
- Legacy skip, original-input Post fields, mutable Post-adjusted return, and escaping legacy exception identity remain. Terminal NativeResult is the unmodified Original delegate return, valid only when OriginalReturned is true. OriginalEntered means reaching the managed invocation expression, not proving that native instructions ran.
- The Ex event gains an optional readonly ambient CallerInvocation while preserving its old constructor and existing victim/attacker/projectile fields. CallerInvocation.HasValue alone is insufficient; retained copies expire at reset and IsActive must be checked at use.
- Six observed map/load/start entry points and the existing UI-only unload callback invalidate the generation. They prevent old-context restore/rebase, including suppression of legacy unload notification. Complete discovery of every native lifecycle route is not claimed.
- Two new readonly spawn notification values use private standard R3 Subjects and cached read-only observable facades. Existing R3EventHook<T> remains unchanged. Escaping new-notification errors cannot replace a legacy return or exception. A terminal publication attempt is not guaranteed delivery to every observer; one escaping error can stop later observers.

**Ambient caller association is not native victim provenance.** Wrapper argument slots do not prove current global identity, actual inline victim/projectile ownership, or coverage of direct and competing-hook paths. This proposal grants no ship immunity or ammunition debit by itself. Cross-thread invalidation is a subsequent-query check, not an atomic lease. Fatal process termination, stack exhaustion, initialization failure and callbacks that never return are outside managed-finally guarantees.

## Actual controlled result

One fresh NET9 fixture build and one DLL invocation both exited zero. All fourteen named groups passed in the following table; D01-D28 are design identifiers with overlapping groups, not 28 separately executed tests. Native Original delegates, selected interop types and logging are explicit fixture stand-ins. Actual selected producer methods/types, the existing R3 event wrapper and real pinned R3 1.3.1 execute in the fixture. That fixture built no complete SHCDESE.dll and loaded no native hooks; the later full-project compilation is recorded separately below.

| Actual PASS group | Controlled scope |
|---|---|
| D01-D02 outside and skipped attempts | Outside-call absence; skipped spawn/damage forwards no Original and creates no active association; skipped spawn has terminal only. |
| D03 escaping Pre and terminal | Escaping legacy Pre preserves exception identity, publishes PreFailed, and leaves no own active window. |
| D04-D06 Original/Post/raw return | Delegate lookup failure, Original failure, success with mutable Post return, and escaping Post preserve outcomes and raw Original result. |
| D07-D08 final arguments and retained mutable Pre | All final mutable Pre fields are frozen; retained mutable Pre cannot retarget the call; Ex caller association remains distinct from native victim fields. |
| D09-D14 nesting and boundary visibility | Same-kind nesting restores outer state; skipped nesting never becomes current; cross-kind slots remain independent; own notification windows inactive. |
| D10-D12 nested exceptions | Nested damage and escaping spawn Pre restore the outer state; finite fixture-only source99 guard prevents recursive stand-in failure. |
| D15-D17 reset invalidates before restore/rebase | Resets invalidate retained/outer snapshots, prevent old-generation restore/rebase, and allow a later new-generation attempt. |
| D18 thread isolation and subsequent-query invalidation | Separate-thread Current absence and cross-thread reset invalidation on subsequent query; worker released and joined. |
| D19 shared IDs, exact pairs and skipped/failed attempts | Shared positive IDs, exact Starting/terminal pairs, skipped/failed attempt IDs, readonly value notification types, and cached hidden Subject facade. |
| D21-D25 actual R3 escapes and delivery limit | Actual R3 captured default handler remains isolated; explicit error callbacks exercise escaping notifications, counters, logger failure, terminal delivery limits, and exception/result preservation. |
| D26 Ex copied association expires at reset | Copied nullable Ex association retains HasValue after reset while IsActive becomes false. |
| D27 actual unload producer including suppressed notification | Actual selected unload producer resets even when legacy unload notifications are suppressed. |
| D28 direct new payload allocation interval | After warmup, 1,000 new Starting/completion notification pairs allocate zero measured thread bytes with no observers and with observers; observed callback count 2,000. |
| D20 actual counter exhaustion algorithm | Actual counter exhaustion algorithm gives the last positive ID, then disables observation while keeping forwarding and Original exception identity. |

The actual compiler record binds 14 manual and two generated source files, 166 references, ten ancillary inputs and seven runtime artifacts. Its ancillary domain is exactly the union of the nine-row pre-Csc sidecar and nine initially held SDK files, with eight hash-equal overlaps. The static SDK globalconfig was initially held; it is not fabricated as a sidecar entry. Generated source/editorconfig had pre-Csc hashes and post-build bookends, not physical locks while being created/compiled. No full SDK-import freeze is claimed.

The closed outer receipt is SHA256 `32f5e1316c2f134260aa220abf85c3fb464ab347a494eb822eb19701f9340aef`; actual Csc is `84eff31a1ce19b95283bfec828725508d2264ab5f762c593f7e9837ad7b4cd8e`; stdout is `eb3a55f9d56bc3d1952e1b1df0e52fd383cb4e8a88ce90e686278eb6b260822c`. The outer session closed in 6.7475 seconds with stable input bookends, Job0, and all 244 outer and 201 inner handles closed with typed integer-one results. Both child processes exited zero; stderr is empty. Full scalar identities are in QUALIFICATION.json; private raw records remain preserved.

The direct new Starting/completion notification loop measured zero thread allocation bytes both without observers and with observers after warmup. This is 1,000 paired notification calls with 2,000 observed callbacks, not a whole-hit or live-game performance result. Legacy Pre/Post allocations, callbacks, initialization and subscriptions are excluded. The existing Ex event-argument class also grows by its embedded nullable snapshot; its precise CLR size and whole-damage-call cost remain unmeasured. The value notifications trade object allocation for snapshot copying through observer hops.

## Full-project compilation: preserved failure and source3 correction

The original upstream net481 project uses `/langversion:latest`. Compiler 4.14 could not parse its unchanged C#14 extension block. The corrected toolchain uses installed Roslyn 5.6.0-2.26230.102 from SDK 10.0.300 and runtime 10.0.8. Inputs remain the actual SDK 9-evaluated project recipe; no fresh SDK 10 project evaluation or restore replay is claimed.

| Preserved attempt | Actual result | Meaning |
|---|---|---|
| Source2, compiler 4.14 | Exit 1, C#14 parse errors | Incorrect compiler selection; upstream syntax retained. |
| Source2, compiler 5.6 | Exit 1, four CS0214 errors | Two new `IntPtr(pProjectileManager)` expressions lacked an unsafe context. |
| Source3, compiler 5.6 | Exit 0, zero errors, 162 warnings | Same full project with one method-scoped correction. |

Source3 adds only `unsafe` to `c_game_projectile_spawn_hook_impl`: seven bytes, unchanged method body and seven other proposal files. The real pinned RedBird.Core 1.5.0 reference stays identical. Its package-linked NativePointer source exposes a T* conversion, requiring the unsafe caller context. The earlier selected-method fixture already had an unsafe enclosing class and a void* pointer double, masking this production context error. Its fourteen groups were not replayed or relabeled.

One direct compiler invocation compiled 534 manual plus two SDK-generated sources, 88 references, eight unchanged analyzer/generator operands, one analyzer configuration and one embedded kill-switch resource. Only fresh DLL/XML outputs and the explicit one-file source3 input projection change the recorded argument sequence. All 765 relevant inputs were held with stable bookends. The compiler exited in 3.0103 seconds; all recorded handles closed with typed integer-one results, the owned Job ended empty, and final output accounting passed. Individual analyzer callbacks and the full loaded-module set were not traced.

All 154 warning identities from the failed source2/compiler 5.6 run remain. Six CS1573 and two CS1574 XML-documentation warnings additionally appear in four unchanged upstream files. No unchanged-upstream control build was performed, and the warnings-as-errors deployment gate has not passed.

The resulting SHCDESE.dll is SHA256 `3392f6957f32e5b7881e1de3a538728a210087468fd15f7f9bbff9a9cd5b0d43` (1,585,152 bytes). PDB/XML and receipt identities are in QUALIFICATION.json. The project retains its ordinary 1.0.0.0 identity; the output is a private compile artifact, not an official SE release, maintained SDK, or install candidate.

This resolves the compile-context fault only. API/ABI integration, actual consumer delivery, native victim provenance, hook coexistence, shipping/install/rollback and author acceptance remain open.

A later complete Ordnance candidate compiled against this exact producer; [its separate qualification](../vanguard-depot-callback-20261019/REPORT.md) records the real dependency inputs and unchanged compiler warning profile. That result qualifies typed API compilation; event delivery and native behavior remain unqualified.

## Historical failures retained

The earlier packet's raw traversal spelling failed before any SDK/test process. A later build succeeded but its collector incorrectly required all ancillary files to appear in a sidecar that excludes the already-held SDK globalconfig. Both failures remain preserved.

The first actual fixture invocation then reported three passing groups and two failed exception expectations before stack overflow. R3's [Subscribe(Action<T>)](https://github.com/Cysharp/R3/blob/f6eed2dd4208dc4ae171c601e799e85f82aca25e/src/R3/ObservableSubscribeExtensions.cs) captures the current error handler at subscription construction. The fixture subscribed under a no-op and replaced the global handler later, so intended Pre/Post exceptions stayed absorbed. Its nested source99 Original stand-in then unconditionally called itself. This was a fixture defect, not evidence of a source2 production failure.

The successful successor changes only Program among the eighteen small compiler exports: six intended escape observers use explicit onErrorResume throws, a separate D21 check preserves captured-default-handler isolation, and a source99 guard makes a failed nested expectation finite. The other seventeen exports and all eight source2 proposal files remain unchanged. The original failed receipts, binaries and logs were not overwritten or relabeled.

## Remaining work

1. Review and carry the proposal through an official upstream route or separately prove a maintained owned capability. Source3 full-project Csc compilation is qualified with warnings. Maintained project production, public API/ABI, native ownership/coexistence and release qualification remain open; no private third-party binary is installed.
2. Audit bounded existing native dataflow to bind caller and actual victim/projectile identities, including inline/direct paths and competing hooks. Wrapper association alone is insufficient.
3. Implement and qualify the actual Naval protection and Vanguard Runtime consumers, covering nested calls, skips, throws, resets and subscription lifetimes. Installed consumers remain unchanged. The separate private Ordnance candidate passes typed compilation; actual delivery and native consumer behavior remain unqualified.
4. Resolve Naval target filtering, projectile-category scope and the possible kill-phase mismatch separately. The proposal neither filters targets nor changes damage.
5. Complete a committed guarded install/rollback and author in-game verdict. Live performance, gameplay, sound behavior and author acceptance remain open. No sound reinstatement is part of this work.
