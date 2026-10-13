# Actual transformed art evidence fixtures

This is a private offline fixture mode, selected only by
`-p:ArtEvidenceFixtures=true` in `Fixtures.csproj`. The normal fixture entry is
unchanged. `art_evidence_entry_checks.py` builds that mode and replays the five
retained DDS providers without ArtEvidence (required missing-records RED), then
the five current transformed providers (required GREEN). It requires equal
original behavior checks, resource snapshots and DeferredArt counters.

Run with absolute paths to separate retained inputs and a fresh private output:

```powershell
python runtime/troop-dds-20261012/fixtures/art_evidence_entry_checks.py --baseline-root C:/path/old-dds-transform --candidate-root C:/path/art-evidence-transform --stack C:/path/captured-stack --out C:/path/fresh-private-fixtures
```

Both transform roots contain `{provider}/candidate/{provider}.dll`. Source,
provider, executable output and actual .NET9 runtime bytes are hashed before and
after the bounded replay. Individual stdout/stderr, copied modules, method-body
preservation hashes, BZSTAT logs, emission-time publication observations and
section statistics are retained, including failed runs.

For the outer guard correction, add `--guard-baseline-root` pointing to retained
art-evidence providers with the original silent catches. That replay must retain
all earlier art behavior checks and reproduce an actual `StreamBytes` zero
fallback without fault counters/records (required RED). New providers expose
readonly Int64 `GuardFaults` and `GuardUnreported`. A stream with throwing
`Length` or `Position` verifies the actual corrected guard catch, a single direct
`diagnostic-guard-fault` operation, and exact invariant scalar totals appended
to the existing terminal `art-summary` context. Summary creates no additional
operation and remains last. Before bootstrap an unbound helper must count the
fault as unreported, retain that count through Summary and emit no ready claim. The accounted fault must leave the
actual provider art transaction and cleanup unchanged. Only the two listed
private guard scalar fields are reset between isolated cases.

The copied module keeps every original method's semantic IL, variables and
exception handlers. Only named references to Unity art/upload, Heraldry capture,
public BepInEx identity/config/log and SE time/library types are retargeted. One
NONDEPLOYABLE clock type with four methods is appended. The production helper's
test hook must be absent. A listed private scalar-state boundary installs a
controlled clock, tick, mode and sink session; no helper/provider method is
reimplemented or body-replaced by the test.

The real `BootstrapOwner(false)` executes on an unconstructed actual provider
owner with public Info/Config, a unique own log channel and the exact registered
Info object while Instance is null. All actual bootstrap callsites stay false.
Additional real bootstrap cases refuse null/foreign public Info and a missing
own logger with IdentityFailures/unbound counts. A throwing own logger produces
SinkFailures without escaping bootstrap. The library additionally refuses a
duplicate owned channel. Each keeps zero creating time API accesses.
The fixture verifies zero creating GameTimeManagerAPI accesses, explicit preinit
unknown ticks, metadata-only loads, read/hash/Keep/context/capture phases,
completion after publication, cache reuse, original exception/memoized cleanup,
many transactions, Summary sampling, a controlled upload over100ms and faults in
the sink, clock and config. Slow sink dispatch must not inflate the realization
timer. Largest bank cases use the native constructor contracts: Border77 frames
per facing across8 facings and2 layers (1232 sprites), and IconBearerVictory1088
sprites. They require completed scope counts and zero dropped records. An Icon
final bank validation failure must clean up and emit no successful completion.

The fixture's ready tick is explicitly synthetic. It does not verify actual
Awake/native replay, production time-capability success, SE subscriber completion,
Pfim/native GPU upload, pixels/team colours, real destruction timing, complete
original art identity, native hooks/forwarding, game startup/memory or the author's
live acceptance. The actual merged FastHash Windows BCrypt path still executes.
These cases cover the helper's existing counted diagnostic failures and the
actual guard's throwing stream measurement path. They do not inject OOM,
type-load/static-initializer failures or all other outer guard escapes. A stream
property exception does not prove recoverability of OOM or a failed type initializer.
The fixture's zero scalar summary is structural evidence; full log acceptance
still requires real lifecycle/readiness evidence and the separate strict gate.

Historical fixture-input failure is retained: the first1088 Icon case mistakenly
used IconBearerAttacks, and the unchanged native constructor refused it. The
corrected case uses the exact empirical IconBearerVictory contract and matching
manifest. No production input or behavior changed to admit that mistaken input.
