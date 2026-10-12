# Mounted melee-priority hybrid prototype

Version 0.1.2 candidate. Owner: Sol, 2026-10-09.

**0.1.3 (2026-10-11, FWP-D2-01/02), never installed on its own:** 0.1.2
refuses to start on SE 2.14.x ("live controller conflict at RVA 16E62C").
0.1.3 verifies only its own patch spans and accepts foreign entry detours on
the two functions it only calls. [Changes](CHANGELOG.md),
[evidence](review_20261011/README.md). It reached the game inside 0.1.4.

**0.1.4 INSTALLED 2026-10-11 22:43, author verdict pending (FWP-U-36):**
0.1.3 plus the info.json key "GUID" (was "Guid", which SE does not read, so
SE refused to register the folder). It replaced the installed 0.1.2; receipt
[20261011-224322](../abi/receipts/20261011-224322.json), backup
BepInEx/plugins_archive/abi-migration-20261011-224322. INSTALLED.md below
has the 0.1.4 install, its log checks and rollback, and keeps the 0.1.2
record and its author test matrix.

State: **INSTALLED for a guarded author trial; author acceptance pending**.
Source, exact artifact, independent review, installation and rollback:
[current installation](INSTALLED.md).
Contract: [shared cavalry design](../../docs/design/MOUNTED_HYBRID_COMBAT.md).

The author's October9 attack-order failure is confirmed: the installed R138
art package omitted this controller. The old 0.1.0 prototype additionally refused
the shared query entry already owned by Fire Siphoner. The new candidate routes
only eight CALL instructions inside Horse Archer's controller, preserving shared
query/shoot entry hooks and their forwarding. It uses the named SE planner with
mutable Pre/Post validation, actual path evidence and post-callback identity/order
checks. [Correction, regressions and remaining release gates](review_20261009/README.md).

Independent review caught a queued-callback shutdown fault in0.1.1 before any
installation. The0.1.2 correction serializes publication/detachment, preserves
query/shot forwarders and routes a late update to the restored native entry.
It refuses to restore an entry or interior body another owner changed. Retired
callback targets remain rooted for process lifetime; no freed trampoline is
reused. The exact old production fails the new test. The native contact victim,
pending boundary and completion edge execute in the sparse console fixture;
actual path traversal, full gameplay and author acceptance remain pending.
Existing `General.Enabled=false` configurations are respected; the installer
must check that the enabled route will actually activate before requesting QA.

This is executable gameplay code, not another animation or design proposal.
It wraps the native Horse Archer simulation controller for exact tagged units.
Ordinary Horse Archers retain their original update and ranged-query output.

## Implemented

- Reachable explicit unit attacks commit to native mounted movement toward a
  legal contact tile, suppressing bow acquisition and unfinished bow sequences.
- Explicit buildings use the existing command's contact tile. Mounted
  obstruction, height, path-component and building-global checks apply.
- Inaccessible targets fall through to native ranged behavior.
- Defensive/aggressive units acquire nearby enemies from the native visible
  enemy list. Hold-ground units do not pursue automatically.
- Automatic engagements keep the previous destination/post and resume it after
  target loss. A replacement command cancels obsolete restoration.
- Engagement commitment suppresses rapid bow/lance oscillation. Contact combat
  and damage remain native; the controller never dispatches an extra strike.
- Replanning/access checks are spaced by 12 simulation updates. New automatic
  acquisition is staggered by unit ID. Provisional radii: engage 5 tiles,
  defensive leash 8, aggressive leash 16; independently configurable per owner.
- Engagement bookkeeping has a versioned save payload. Exact identities remain
  owned and saved by their original plugins. Stock units, multiplayer, dead
  riders, recycled global IDs and ambiguous identity claims are excluded.
- Canonical DLL SHA-256, complete controller and call-boundary pins, live caller-conflict refusal,
  bounded diagnostics and callback lifetime protection guard initialization.

No unit stats, attack rates, visuals, sounds, recruitment or carrier-wide tables
are changed by this module. The existing approved artwork stays intact.

## Identity integration

Border Rider reads `ByzantinePreview.BorderRiderPlacement.Active.ReadIdentity`
through a read-only adapter after the existing owner becomes ready.

Mameluk uses the same controller, but its runtime identity owner still needs to
exist. That owner must register its saved global IDs with this API:

```csharp
// Return 0 when untagged/not ready; otherwise return the exact saved global ID.
IDisposable registration = HybridUnits.RegisterIdentityProvider(
    "arabian:mameluk", ReadExactMamelukGlobalId, new HybridSettings());
// Dispose when that identity owner unloads.
```

Reference `ByzantineMountedHybrid.dll`, namespace `ByzantineMountedHybrid`.
This prototype supports carrier 74 only. A shared carrier number alone never
qualifies a unit. The test's Mameluk provider proves shared routing, not an
installed Mameluk identity or recruitment feature.

## Reproduce headless checks

Set `SHCDE_GAME` to the installed game directory, then from the repository root:

```powershell
dotnet build runtime/mounted-hybrid/MountedHybrid.csproj -v:q
dotnet run --project runtime/mounted-hybrid/checks/HybridChecks.csproj -- $env:SHCDE_GAME
```

The harness loads only CrusaderDE.dll in a separate console process. It never
starts Steam, the game, a window, or desktop automation. Production controller,
identity adapter, plugin startup and save callbacks are linked unchanged.
Native Horse Archer updates, ranged queries, enemy eligibility and PCL graph
queries execute. Hosting APIs/Unity, tribe stance, movement path building,
idle collision and bookkeeping are named test boundaries. Passing these tests
does not prove real map movement, native order processing or live combat.

## Author QA and remaining integration

1. Test complete native movement and contact entry on real navigation data,
   including gates, closed routes, crowded positions and inaccessible walls.
2. Verify identical repeated commands, map/save lifecycle and interrupted
   automatic engagements through the actual native order processor.
3. Verify lance-out pursuit presentation with the existing equipment banks.
   Author correction, 2026-10-08: switch equipment instantly; no ranged/melee
   swap animation. Preserve the approved bow/case and lance states. The current
   controller does not certify sprite presentation. The failed R138 art bank
   remains installed, and its duplicate layer, back-spear clearance and full
   coat/shield variants are separate open corrections.
4. Add Mameluk's saved exact identity adapter/recruitment owner; reuse this
   controller with its separate balance settings.
5. Collect the author's distinct navigation, cancellation, stock-carrier and
   save/load verdicts. The independent native review cleared this exact source
   for a bounded trial, not complete gameplay acceptance.

The committed-source build, independent review and guarded installation passed
on October9. See [audit notes](ENGINEERING_NOTES.md) for historical failures,
corrected tests and remaining limits. U-BOR-05 and X-MAMELUKE-02 remain open;
no in-game acceptance is claimed.
