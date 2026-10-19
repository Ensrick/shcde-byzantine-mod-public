# Roster identity adapter checks

The executable links the actual `RosterIdentity.cs`. A separate controlled owner
assembly exposes internal Preview readers, the structurally unknown Units
variant, and a private nested variant with private string getters. Owner fields,
readiness, records, callback order and exceptions are controlled. A named
`StatProfile` boundary accepts only the four labels needed by these cases; no
native profile values, game pointers, stats or movement callbacks execute.

The adapter keeps current owner-reference/readiness checks and resolves Preview
owners first. Its Units reader is closed once over the separate owner's runtime
reference type. It calls a closed five-parameter delegate and two open getter
delegates using fresh local outputs. It does not cache identities or replace the
existing key/loadout composition and profile lookup. Readiness uses a constructor-bound Boolean delegate which still polls the owner
on every call. Reflection remains for owner-field reference checks and one-time
binding.

The earlier controls remain unchanged. The current suite has 70 .NET cases,
including two allocation requirements, or 68 semantic cases on Mono. New controls
cover seven malformed Units contracts, a private nested output type/private
getters, exact getter gating/order, target/getter exceptions, Units reentrancy
and changed records. All four reader outputs must have exact `out` metadata;
ref-only outputs are deliberately refused before binding. Variants must be
reference types and their string properties must have readable, nonindexed
instance getters. These stricter malformed-ABI refusals are intentional.

The earlier Units-reader pair passed all 61 .NET controls. Its old source failed
the seven new malformed-ABI refusals and the allocation requirement. At 100,000
warmed Units misses, allocation changed from 28,000,832 to 2,400,000 bytes. The
unchanged Preview-hit/readiness residual was also 2,400,000 bytes. Each .NET run's
positive control allocated 155,648 measured bytes for 1,024 arrays with 128-byte
payloads. The requirement compares Units-miss allocation with Preview-hit
allocation plus 16 KiB of noise allowance; it does not subtract a reconstructed
baseline or promise zero total allocation.

The exact same emitted candidate passed 60 binding/semantic controls on the
pinned copied game Mono runtime. Mono returned zero even for the positive
allocation control, so its allocation meter is unavailable and no Mono saving
is claimed. This proves controlled cross-assembly delegate binding and adapter
behavior, including private variants/getters; it does not execute actual native
tags, Unity callbacks or the game's stats path. The actual exported Units
assembly's metadata is separately pinned as production ABI authority. No game
launch, installation, live FPS or author acceptance follows from these checks.

Use existing offline dependencies and fresh private output/obj directories.
Build `Owner/RosterIdentityOwner.csproj`, then
`RosterIdentityChecks.csproj` with `ControlledOwnerAssembly` set to that emitted
owner DLL. The project links the production adapter automatically. Run its
executable with one JSON result path. `Run()` exposes the same managed suite to
the existing contained copied-Mono host; it is not a second test implementation.

Agent qualification reuses the existing bounded identity runner and Mono
embedding helper, with source/compiler/runtime pins, actual command arguments,
raw results, deadlines and real handle closure. The private paired proof used
direct Csc against pinned copied BCL references. The exact `ad5c5cff` committed
SDK owner/checks project port also passed all 61 .NET controls with original
project links, captured Csc inputs and both build binlogs. It repeated neither
the baseline nor Mono. Do not add another process framework or download a
replacement runtime. P-12/PERF-02 remain open for their other requirements and
author in-game acceptance.


The subsequent readiness correction replaces only the reflected Boolean return
with a once-bound `Func<bool>` and exact getter guards. Owner-reference checks,
their order, live polling and catch-to-false behavior remain. Indexed/write-only
readiness properties are deliberately refused at construction. Eight added
semantic controls prove repeated live changes, all three owner replacement and
restoration paths, target failures, a private getter and malformed contracts.
The causal Ready-only allocation requirement is additional to the existing
Units-versus-Preview comparison.

One private old-ad5/new pair passed all 70 candidate .NET controls; old source
failed the two intentional getter refusals and the causal allocation requirement.
At 100,000 direct Ready polls, both versions invoked the actual controlled getter
100,000 times, while allocations changed from 2,400,000 to zero bytes. The three
measured Resolve paths (Hoplite hit, Border hit and Units miss) also changed from
2,400,000 to zero; the positive control remained 155,648. This is a bounded .NET
adapter result, not a promise for every successful loadout/string composition.
The exact same emitted candidate passed 68 Mono semantic controls. Mono's
positive allocation control still returned zero, so its allocation meter remains
unavailable. No new live/game/FPS result is implied. The earlier `ad5c5cff` SDK
port predates this readiness change. The exact `db0cd45c` committed-source SDK
port passed all 70 .NET controls through the original owner/checks projects and
source links, with captured Csc inputs and both build binlogs. Five offline
commands exited zero in 46.635 seconds. Its causal Ready-only loop polled the
getter 100,000 times with zero measured bytes; all three measured Resolve paths
also measured zero and the positive control remained 155,648 bytes. Baseline and
Mono were not replayed. Each proof remains separately identified; production
release, native behavior and author acceptance are still separate gates.
