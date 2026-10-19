# Noncreating time adapter and constructor-resolution correction

`ArtTimeCapability.cs` implements only the reviewed named time capability.
The five installed DDS helpers from `e612ad4e` include the constructor-resolution
correction and bind SE 2.14.2. The maintained source now qualifies official
SE 2.14.3; it is not installed. Helpers/Templates use the adapter from
ArtEvidence.BindTick at the reviewed original-art contexts. No
event, worker, timer, native game call or broader initialization claim is added.

The capability label is
`existing-constructed-time-provider;initialization-attempt-observed`.
`SubscriberCompletionVerified` is always false. Neither a loaded library flag,
shader, unconditional initialization log nor this adapter establishes complete
SE initialization, successful subscriptions, active simulation, rendered frames
or pixels.

The runtime metadata adapter verifies the actual SE and game corelib full hashes,
assembly signatures, MVIDs, the time type's exact flags, two exact named private
fields and their attributes/tokens, and14 exact method signatures/tokens/flags/raw
IL hashes. The source contract is `tests/art_time_contract.json`. All expected
values now describe official SE2.14.3 and the unchanged game Mono BCL;
historical SE2.14.1/2.14.2 contracts remain in their captures and commits. No guessed
native address or unnamed reverse-engineered member is used.

DDS-REG-02 was reproduced against the actual captured Mono and SE2.14.2 metadata:
the parameterless manager `.ctor` and `.cctor` both match the old combined
Static/Instance constructor lookup. Mono throws AmbiguousMatchException before
the capability can validate. The correction removes Static only for the two
instance-constructor queries. The static initializer retains its own exact
TypeInitializer/body guard; every assembly, field, token, signature, flag and
IL hash requirement is unchanged. The existing success cache can then engage.
No new caching, signature fallback or unknown-tick substitute is introduced.

Only the declared private static readonly `_lazy` and private instance Int32
`_initialized` are read. Static field access may initialize the guarded scalar
Func/Lazy wrapper; its static initializer does not evaluate the manager factory.
The production kernel requires **IsValueCreated before Value**, then a nonnull
exact manager type and flag exactly1. It never calls Instance, a constructor,
InitializeSubscribers, GetFrameProvider, GetElapsedMapTicks, a native API or an
event subscription. Missing/uncreated/faulted/partly constructed values and
identity/metadata/reflection faults return false with a bounded reason and no
tick delegate. There is no initialization or fallback retry loop.

The exact flag is set before R3 subscription finishes. Thus flag1 attests an
attempt, not successful completion. Constructor-in-progress is refused by Lazy;
a later failed/incomplete subscription cannot be distinguished by this flag and
must never be relabelled complete. A valid existing provider can return tick0.

On success the delegate reads the existing manager's public CaptureTimeStamp
and actual CapturedGameTick. Their guarded code reads managed provider fields.
A later capture exception deliberately remains visible to the diagnostic
consumer, which must catch it, count unknown tick and preserve original art.
The proposed actual ArtEvidence consumer tests this boundary with a returned
delegate from an explicit capability double, counts unknown/error reason, keeps
original art completion and fails strict full coverage. That consumer proof is
separate from the actual copied-Mono adapter proof and native/live acceptance.
The adapter does not create a synthetic tick or replace an actual failure with0.

Metadata/hash validation is cached only after complete success. Lazy creation
and the attempt flag are checked on each query. The cached runtime image contract
assumes the project's required closed-game installation policy; it is not a
detector for unsupported live disk swaps or arbitrary native detours.

The isolated runner:

```text
python -B tests/art_time_checks.py --source <exact-loader-source> --stack <original-captured-stack> --se-candidate <official-SE2.14.3.dll> --cecil <pinned-Mono.Cecil.dll> --fast-hash-source <frozen-FastHash.cs> --out <fresh-private-output>
```

The original immutable stack continues to bind Mono/BCL and historical SE ancestry.
An explicit full-hash-pinned SE2.14.3 overlay supplies only the compile/metadata
reference. The runner compiles the actual adapter against those references without
invoking them and checks the resulting IL with Cecil. It separately compiles the same
production kernel with owned SHCDESE-namespace doubles into a tiny fixture.
That fixture executes in the exact copied native Mono and corelib, through the
already approved standalone Mono embedding pattern, in a separate Python console
child. No actual SE/game/Unity/BepInEx assembly is loaded for execution.
The fixture hash factory uses standard SHA256; production FastHash is compiled
and metadata-inspected only. Existing crypto/CNG proofs remain separate.

The bounded baseline control deliberately calls the old unsafe Instance pattern
on a cold **double**, showing its constructor executes (RED). The new production
kernel refuses the cold manager (GREEN). Other controls cover real copied-Mono
Lazy factory-in-progress and fault publication, repeated refusals, missing lazy,
contract drift, flags0/2/1, null published values, reflection/tick errors, actual
field/signature/token/IL refusal helpers, and narrower partial-subscriber semantics.
A test-only blocked-factory worker is explicitly released and joined. No worker
exists in production. The actual copied corelib runtime body guard must pass;
a .NET9 manufactured Lazy alone is not accepted as the game's implementation.
Three additional controls reproduce the old mixed constructor ambiguity on the
copied Mono, verify that the production instance-only resolver selects `.ctor`
without invoking it, and refuse a type missing a parameterless instance constructor.
The current isolated suite passes61 runtime,63 metadata and30 raw-contract checks.

A separate bounded metadata-only replay of actual RuntimeArtTimeMetadata.Validate
uses the real captured SE2.14.2, copied Mono/BCL and a test-only BCL SHA256 factory.
It invokes none of the SE methods or constructors and never calls TryBind,
ReadLazy, GetValue or Instance. The old production source is RED with the exact
GetConstructor exception stack; the corrected source is GREEN with
time-contract-verified. Local raw source, input bookends, loaded-assembly inventory,
Job limits/peaks and results are preserved under
`_work/bc7-dds-20261012/dds-followups-20261018-1/time/actual-{baseline,candidate}-1/`.
This closes the reflection-contract gap missed by the earlier fake-SE fixture;
it still does not prove live provider creation, tick availability or startup savings.

Receipts bind all executed/consumed source, compiler, metadata tool and captured
native/BCL bytes before and after, the fixture/API module hashes, raw contract
checks and exact controlled boundaries. Failed outputs and logs are retained.
This proves the isolated adapter and declared managed boundaries; it cannot prove
actual provider bootstrap, live tick availability, art publication, GPU pixels,
other plugin coexistence or the author's startup/loading acceptance.

## 2026-10-19 exact 2.14.3 contract refresh

Official SE 2.14.3 has the same time-manager and frame-provider source bytes and
resolved instruction streams as 2.14.2. Interop field removal relocates the two
private field tokens by ten; eight guarded raw IL hashes change solely because
of field-token relocation. The new assembly hash, MVID, full name, field tokens
and those eight hashes are refreshed. Signatures, flags, method tokens, corelib
guards, instance-only constructor lookup and the noncreating kernel are unchanged.

The existing maintained suite passes 61 Mono lifecycle/kernel, 63 metadata and
30 raw-contract checks. The old runner refuses the new SE hash, and the new
runner refuses the old hash. Separate metadata-only replay of actual production
Validate against real SE 2.14.3 changes from `time-se-identity` refusal to
`time-contract-verified`. It invokes no SE methods or constructors and never
calls TryBind or ReadLazy. Evidence is under
`_work/bc7-dds-20261012/dds-followups-20261018-1/se-2.14.3-review/time-contract-candidate1/`.

This qualifies the shared adapter source, not five rebuilt production helpers.
Owning projects still default to a historical `DdsArtTimeCapability2142.cs`
copy; their source-build recipe and parity closure must be refreshed explicitly.
Do not relabel the old cache, change its captured hashes or install SE first.
Live numeric ticks, coordinated bundle readiness and author acceptance remain
pending.
