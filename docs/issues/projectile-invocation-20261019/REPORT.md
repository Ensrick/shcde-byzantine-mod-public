# Projectile invocation contract: controlled qualification, 2026-10-19

The unchanged upstream source proposal now passes **14 controlled selected-source groups** using real pinned R3. This establishes the managed contract at the declared fixture boundary. The complete Script Extender project has not been built, shipped, installed, or published. [Naval N-15](../../../../shcde-naval-mod/ISSUES.md) and [Vanguard P-09](../../../ISSUES.md) remain open.

The proposal is preserved in [UPSTREAM_SOURCE_PROPOSAL.diff](UPSTREAM_SOURCE_PROPOSAL.diff), with [LGPL-3.0.txt](LGPL-3.0.txt). [QUALIFICATION.json](QUALIFICATION.json) records exact source, compiler, receipt, test-program, runtime-artifact and historical-failure identities without machine-specific paths. The patch is based on upstream [4014ca67](https://gitlab.com/rawra-stronghold-crusader/shcde-script-extender/-/tree/4014ca67c96974a5e6d697665baf5351cbfebde6); it remains an unpublished local proposal.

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

One fresh NET9 fixture build and one DLL invocation both exited zero. All fourteen named groups passed in the following table; D01-D28 are design identifiers with overlapping groups, not 28 separately executed tests. Native Original delegates, selected interop types and logging are explicit fixture stand-ins. Actual selected producer methods/types, the existing R3 event wrapper and real pinned R3 1.3.1 execute in the fixture. No complete SHCDESE.dll or native hooks are loaded or built.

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

## Historical failures retained

The earlier packet's raw traversal spelling failed before any SDK/test process. A later build succeeded but its collector incorrectly required all ancillary files to appear in a sidecar that excludes the already-held SDK globalconfig. Both failures remain preserved.

The first actual fixture invocation then reported three passing groups and two failed exception expectations before stack overflow. R3's [Subscribe(Action<T>)](https://github.com/Cysharp/R3/blob/f6eed2dd4208dc4ae171c601e799e85f82aca25e/src/R3/ObservableSubscribeExtensions.cs) captures the current error handler at subscription construction. The fixture subscribed under a no-op and replaced the global handler later, so intended Pre/Post exceptions stayed absorbed. Its nested source99 Original stand-in then unconditionally called itself. This was a fixture defect, not evidence of a source2 production failure.

The successful successor changes only Program among the eighteen small compiler exports: six intended escape observers use explicit onErrorResume throws, a separate D21 check preserves captured-default-handler isolation, and a source99 guard makes a failed nested expectation finite. The other seventeen exports and all eight source2 proposal files remain unchanged. The original failed receipts, binaries and logs were not overwritten or relabeled.

## Remaining work

1. Review and carry the proposal through an official upstream route or separately prove a maintained owned capability. The complete upstream project/API/native/ABI/coexistence build remains unqualified; no private third-party binary is installed.
2. Audit bounded existing native dataflow to bind caller and actual victim/projectile identities, including inline/direct paths and competing hooks. Wrapper association alone is insufficient.
3. Implement and qualify the actual Naval protection and Vanguard Runtime consumers, covering nested calls, skips, throws, resets and subscription lifetimes. Current consumers remain unchanged and have no new GREEN result.
4. Resolve Naval target filtering, projectile-category scope and the possible kill-phase mismatch separately. The proposal neither filters targets nor changes damage.
5. Complete a committed guarded install/rollback and author in-game verdict. Live performance, gameplay, sound behavior and author acceptance remain open. No sound reinstatement is part of this work.
