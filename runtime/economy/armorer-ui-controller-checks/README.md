# Medium storage controller checks

Audience: contributors to the shared-storage migration branch. This executable
links the real MediumSharedStore, MediumState, ArmorerSelection and production
MediumEconomy.Custody partial directly. It uses a qualified APIShared.dll and
APIShared.Content.dll pair; pass ApiSharedDir explicitly. No method parser,
framework implementation source, installed game or native hooks are included.

The first two cases exercise import waiting, delayed actor loss, discard refusal,
retry and checkpoint blocking using the real shared state and cargo engine. The
third calls the production custody/checkpoint predicate through the real store's
PrepareSave/Capture/Release sequence: exact paused carrier output is saveable;
identity, role, player, death, carry and cargo-sequence mismatches, unknown reads,
current callbacks and unfinished imports refuse or reconcile as appropriate.
Only racks are spendable. Ready BASE yield and final Carrying quantities retain
their separate ownership and once-only meanings.

NativeActorBoundary supplies bounded unmanaged record arenas, manager lookups and
explicit aliases. Its empty SHCDESE namespaces support imports only. The storage,
world/service admission and fixture constructor are explicit doubles; startup,
SDK ABI, real archive persistence, native mutation authority and installed behavior
remain unqualified. The older two cases still use their original actor delegates.
This fixture cannot make production, delivery or recruitment available.

Run with an existing .NET 9 SDK/runtime and a source-compatible friend-test
framework pair. Restore/build with isolated output/intermediate paths and an
explicit empty feed; execute the resulting APISharedTests.dll. Keep all temporary
settings in child environments and follow the repository resource safeguards.
The production plugin is a separate net481 build using real game/extender
references, never these boundary types. See
[the migration guide](../armorer-ui/SHARED_STORAGE_MIGRATION.md) for those gates.

The tracked-tree split requires fresh qualification. Earlier checks of selected
method fragments are historical evidence, not a result for this project.
