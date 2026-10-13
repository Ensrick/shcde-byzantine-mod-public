# Art-only DDS evidence helper

This source is a proposed art-loader diagnostic addition. It has no provider
integration yet and is not installed. It changes no stat/profile/movement writer,
native hook, frame loop, placement or recruitment path.

`ArtEvidence.BootstrapOwner(owner, provenReadyContext)` binds an explicit public
BaseUnityPlugin owner at an allocated original art callsite, never a static
initializer. Its Info, Config and logger already exist when derived Awake runs,
even when Chainloader has not assigned PluginInfo.Instance. The helper checks the
exact owner assembly, existing registered Info object, metadata GUID/friendly
name and registered DLL location. The no-argument-owner Bootstrap(bool) fallback
treats a missing registry instance as pending and retries later. Pending attempts
are counted; art performed without a bound source remains incomplete evidence.

The true context argument must be justified by the independently reviewed
original caller after SE initialization. The additional captured public
`CrusaderLibrary.IsLibraryLoaded` check proves a load context, not completion of
initialization subscribers. Only then does the helper bind public
`GameTimeManagerAPI.CaptureTimeStamp().CapturedGameTick`. A false context or failed
tick read emits `tick=unknown`, counts incomplete evidence and fails the default
full-coverage log gate.
The future integration review must establish the actual bootstrap call order.
Bootstrap's return value means binding/context readiness, not a session PASS;
earlier missing/faulted evidence remains counted. The captured SE has no public
IsInitialized or non-creating GameTimeManagerAPI lookup; its private flag, mutable
reactive constructor fields, loaded flag and unconditional initialization-done
log must not be used as readiness substitutes.

UTC, simulation tick and ready/preinit phase are captured when each operation
starts, before its measured monotonic interval. Deferred child dispatch cannot
replace them with a later tick/UTC or relabel an earlier preinit operation.
Bootstrap, transition, sample-stop and summary records capture their own current
context. A later successful binding emits one explicit art-tick-ready transition.

Four plugin helpers require the exact public registered owner Info (or one later
registered instance from their executing assembly), its runtime metadata friendly
name and its unique existing own
ManualLogSource. There is no private-field access/reflection and no duplicate
source fallback. The shared Heraldry library instead creates one explicitly
approved source named ByzantineTeamHeraldry and labels `owner_kind=library`.
Any pre-owned name refuses binding. Library identity is never attributed to a
consumer plugin. This needs an explicit Heraldry BepInEx dependency in the future
transform recipe; current provider recipes remain unchanged.

Identity is the actual runtime InformationalVersion attribute and actual
assembly.Location bytes hashed once with the existing FastHash provider. Identity
is cached separately from pending registry completion, so bootstrap retries do
not repeat the DLL hash, successful config binding or library logger creation.
It is not a baked version/hash or proof that bootstrap ran at plugin
startup. The existing frozen FastHash source may emit its older Console notices;
this change adds no Console art notice and does not change that separately owned
crypto provider.

The plugin's public Config binds Diagnostics/StatEvidence as a string with default
PerUnit. It refuses an existing differently typed entry; no competing enum is
introduced. Values Summary, PerUnit and Trace are accepted. Summary suppresses
fast non-realization detail with an explicit sample-stop record and cumulative
counts; all slow operations, faults, realizations and preinit operations are
retained. PerUnit and
Trace retain every art operation, whose volume is bounded by demand transactions.
The library uses PerUnit without creating a plugin config file.

All records use existing BZSTAT schema=1 kind=counter/fault/summary and
plugin/ver/sha256/tick/utc fields, Info/Warning, quoted escapes matching
runtime/selftest/src/Evidence.cs and invariant numbers. Slow classification uses
precise Stopwatch ticks with elapsed>100 ms. UTC is not used to compute elapsed.

The actual DdsTexture source measures these boundaries:

- read: hash-shape validation, open, strict header/dimension validation,
  allocation, exact payload read and stream close;
- hash: FastHash creation, SHA computation and comparison, separate from read;
- upload_call: installed public SE LoadDds CPU call, stopped immediately after
  return; this is not GPU hardware completion time;
- upload: original upload validation, CPU call and texture configuration;
- texture-load: ReadVerified plus Upload when the existing Load entry is used.

Existing successful payload and read/hash/upload attempt counters retain their
meanings. DdsStatistics.Failures still counts the original upload catch only;
ArtEvidence counters describe phases, not unique failed pages. Native/process
residency and driver allocations are not measured.

`Begin("realization", identity)`/Complete must be wired around the original full
transaction and after original publication. Until then texture upload records
do not prove materials, sprites or renderer readiness. Integration must also
time actual caller Keep/capture/material/sprite stages and eager reads/hashes
outside DdsTexture. Nested scalar records wait for the enclosing scope to finish,
so log writes do not inflate that enclosing elapsed. Scopes use try/finally,
restore nesting and retain no buffer, Texture, Page or Frame. A scope buffers at
most 4096 scalar records; overflow, truncation, out-of-order disposal, clock/tick/
sink/config faults and recursive emission are counted and invalidate evidence.
Sink failures never escape a completed operation or undo a published texture.

Run new checks from these exact source bytes into a fresh private output:

```powershell
py -3 runtime/troop-dds-20261012/loader/tests/art_evidence_checks.py --source runtime/troop-dds-20261012/loader --stack _work/bc7-dds-20261012/baseline/stack --cecil _work/bc7-dds-20261012/transform/tool/Mono.Cecil.dll --out _work/bc7-dds-20261012/review/loader/art-evidence-checks-<fresh-id>
```

The runner snapshots sources/dependencies before compilation, freezes exact source
bytes for compilation/gate execution and verifies original and snapshot sources
unchanged afterwards, binds executed module hashes, builds against captured public
API DLLs without invoking them, and runs tiny managed doubles for clock/sink/
nesting/identity/config/library/phase/error controls. The same DelayedRegistryChecks.cs
and managed public-input setup execute the preserved fe9638 helper (RED: no
recovery) and corrected helper (GREEN: recovery), with both source/module
identities bound. `--old-art` may specify that exact archived helper; the default
is the preserved checks-5 source snapshot. The original freeze and independent
Core replay remain historical evidence for a complete late owner context.
Metadata checks reject
native/static bootstrap, event subscriptions, private reflection, Console fallback,
atlas/native-art fields and unexpected managed dependencies. Test-only reset
seams are compiled out of the linked helper.

`tests/art_log_gate.py --log <preserved_log> --identity <expected_json>` validates
only art evidence. The expected contract schema is troop_art_log_expected/1 with
providers listing plugin, ver, sha256, source_name, owner_kind, required_stages
and realizations. Derive identities from the exact installed release and the
required author's exercise. The gate fails unknown identity/tick/UTC, wrong channel,
duplicate fields/operations, dropped records, diagnostic faults, missing measured
stages/completions and incomplete accounting. Preserve log/identity hashes.

The default `--policy full` refuses every preinit/unknown tick. An explicitly
selected `--policy partial-preinit` may retain actual DLL identity, measured UTC
and elapsed with phase=preinit/tick=unknown, while reporting
full_art_tick_coverage=false. There is no automatic fallback between policies.
Each provider contract must supply preinit_stages drawn only from metadata,
read, hash and frame-parse. Exact preinit counts and one later ready transition
must reconcile; the terminal summary requires a known ready tick. Preinit phases
cannot satisfy required ready stages or upload/realization acceptance. Unknown
identity, sink/config/clock faults and unknown ticks in ready context still fail.
This optional policy is a partial observation verdict, never a full coverage PASS.

These tests and the art gate cannot establish installed provider wiring, native
pixels/team colors, actual startup registry/profile evidence, placement/recruit
correlation, every frame over100 ms, memory or loading improvements. Those remain
Claude's owned diagnostics and the author's preserved-session acceptance.
