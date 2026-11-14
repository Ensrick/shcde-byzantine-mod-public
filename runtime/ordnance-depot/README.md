# Imperial Arsenal: dual-supply prototype

**Source candidate only. Not installed. Plugin disabled by default.**

The author requested a functional placeholder based on the boiling-oil/pitch
building that supplies Vanguard javelins and Fire Siphoner fuel. The working
display name is **Imperial Arsenal**. This implements a candidate, not an accepted
building, active game feature or complete logistics system.

## Implemented candidate paths

- A new castle-menu placement button starts the named native Oil Smelter mapper.
  Only the uniquely new building at the committed click is tagged. Normal Oil
  Smelters are not claimed. Native placement validation, cost and worker behavior
  remain; replacing its production/worker semantics is a remaining gate.
- Exact tagged Vanguard and Fire Siphoner identities start empty. Native carrier
  types alone do not qualify. Supply ownership and global IDs are revalidated.
- Manual refill orders use the named movement API and grant supply only after the
  same owned troop reaches the same owned, surviving Arsenal access tile and stops.
  Vanguard capacity is three; refills are unlimited per existing design. Proposed
  fuel capacity is six bursts per one raw pitch. Fuel amount/cost need author review.
- Hold Fire, Fire At Will, Refill and count display are prototype command controls.
  Javelins are counted once on a confirmed native projectile, never on an attempted
  throw. Empty/held units have a readiness gate plus a final release guard.
- The Units-side optional bridge gates actual stream acquisition/readiness/release.
  It spends once per accepted burst and refunds rejected visual capture. With a
  supply provider active it does not replace unpaid streams with native grenades.
- Versioned exact identities/counts/hold state are saved. Loading blocks supply
  until native reconciliation; interrupted refill is cancelled without granting
  ammo. Dead/captured/recycled units and destroyed depots lose stale references.

`SupplyLedger.cs` is compiled into both production and its checks.
`ByzantineSupplyApi.cs` belongs in a separately prepared **Units** candidate;
it is not compiled into the Arsenal assembly. `prepare_units_bridge.py` copies
an explicit frozen Units baseline to a new staging folder, records hashes and
patches only the candidate. It never touches the live game or shared Units source.
Its unchanged .60 version means it is compile/test evidence, **not deployable**.
The current Fire repair .61 has a different owner and is not modified here.

## Actual verification and limits

`evidence/core_checks.log`: 151 production-core assertions, including full-count
payment idempotency, confirmed-projectile counting, capture/recycle, all truncated
save payloads, load/reset during payment, hold state and optional-provider errors.

`evidence/native_fixture_receipt.json`: 28 passing scenarios using the actual
candidate FireCombat/Range constructors and actual registered SE projectile
wrapper against a private mapped native image. Ordinary Firethrower forwarding,
empty/held fuel, six accepted bursts, duplicate release and rejected capture are
checked. Actual private legacy identity contracts are exercised for both custom
units, stock/recycled/wrong-carrier/dead units. The unnamed Skirmisher cooldown
field's installed type (UInt16), offset 0x44C and exact native-body hash are checked;
modified body input is rejected. An earlier UInt32 assumption failed before use
and is retained as RED evidence, then corrected to the installed contract.

This harness substitutes core supply callbacks for native refill/payment/UI and
explicitly stubs native leaf callees. It clears burst completion itself. It does
not prove actual burst cadence, the full OrdnanceRuntime callback lifecycle,
placement payment, building behavior, native resource debit, UI placement,
save/load at engine boundaries or live hook coexistence. Neither plugin has been
installed. The installed .60 stream backend already fails its approach hook;
the Arsenal refuses activation unless a successful stream backend advertises its
capability. Fuel cannot activate safely over that old grenade fallback.

## Proposed cleanup correction (private source only)

The owner is retained before `Initialize` acquires callbacks, save registration
or UI. Initialization failure attempts rollback and rethrows the original error;
cleanup failures remain on the stopped owner as `CleanupFailure`. A normal
`Dispose` attempts tick, UI, reverse-order subscriptions, save registration and
transient reset independently, then throws an aggregate if anything failed.
Only failed resources remain for a later explicit retry. Logical stopping is
immediate and separate from `CleanupComplete`; stopped owners do not process
gameplay events or update UI while a native release is pending. If save
unregistration fails, the original passive archive load/unload callbacks remain
active under the simulation lock. They load the current world's ledger or clear
it on unload, so the retained writer does not serialize a previous world merely
because gameplay stopped. These callbacks never restart gameplay.

UI child removal and building-panel registration release are independent. A
successful removal/release clears only its own reference, so a retry cannot
repeat completed work. Failed child/host references survive until removal
succeeds. The plugin retains incomplete owners and can retry at a later library
lifecycle notification or driver application-quit callback. It does not retry
cleanup every frame, and cannot promise eventual release if native calls keep
failing or no later lifecycle trigger occurs.

The existing core check project now links the exact runtime/UI lifetime partials
and substitutes small field fixtures for their publishers, Noesis child removal
and transient reset. Those fixtures target cleanup ordering, independent
failures, retained ownership and successful-release idempotency. They do not run
`Initialize`, the plugin callback, native Noesis or engine/Unity lifecycle. The
stopped-owner archive fixture uses the actual `SupplyLedger` and the exact
production load/clear helpers, testing world A to B to empty plus cleanup retry.
The inspected SE source skips missing archives/entries without a load callback,
so missing-data clearing still depends on actual unload notification delivery;
neither that delivery nor equivalence with the installed SE binary is proved.
Root offline qualification on 2026-11-14 is complete: the exact old Dispose
excerpt reproduced the skipped-resource/early-return regression; the corrected
existing checks passed 174 assertions (23 added lifetime/archive assertions).
The normal net481 product build passed. Genuine Csc captures join 6/9/10 sources
and 164/164/123 references for baseline/checks/product, with stable input maps
and matching DLL/PDB pairs. The eight-stage run took 16.172s and peaked at
164,773,888 committed Job bytes. The indexed member check reports one exact
target and zero broken members/errors/warnings; its 245-DLL resolver inventory
stayed exact. This verifies source and controlled boundaries, not full Initialize,
real Noesis or SE archive/lifecycle execution. The feature remains disabled and
uninstalled, with acceptance pending.

## Remaining acceptance gates

| Area | Remaining work |
| --- | --- |
| Building | Verify paid native mapper, cancellation/footprint/castle-area rules, selection/editor/save, worker semantics and acceptable placeholder cost. |
| Lifecycle | Execute full production adapter tests: startup/rollback, nested callbacks, errors, capture/destruction, resource debit, load/map reset and teardown. Exceptions must never re-enable unlimited firing. |
| Javelins | Verify primary readiness/cooldown against actual native update ordering and wire approved 0/1/2/3 visible kits. |
| Fire | Adopt the separately reviewed Fire incident release and verify whole-stack initialization, stream/contact/cadence before fuel promotion. |
| Orders | Automatic empty refill plus return to saved wall/tower post; AI construction/arming. Manual refill alone does not satisfy these requirements. |
| UI | Native-style command positions and reviewable count/hold/refill controls in the author's game. |
| Release | Independent technical review, final version/baseline/commit, complete ABI gate, closed-game locked install and rollback, then author acceptance. |

These remain open in S-DEPOT and U-VAN; no issue is closed by these checks.

## Offline reproduction

```powershell
dotnet run --project runtime/ordnance-depot/checks/Checks.csproj -c Release
dotnet build runtime/ordnance-depot/ByzantineOrdnance.csproj -c Release -p:GameDir="$gameDir"
python runtime/ordnance-depot/prepare_units_bridge.py --baseline $frozenSource --out $newStage --game $gameDir --with-fire-repair
dotnet build "$newStage/runtime/units/ByzantineUnits.csproj" -c Release -p:GameDir="$gameDir"
dotnet build runtime/ordnance-depot/fire-checks/Checks.csproj -c Release -p:GameDir="$gameDir"
dotnet runtime/ordnance-depot/fire-checks/bin/Release/net9.0/Checks.dll $candidateUnitsDll $gameDir $receiptPath
```

Pass explicit source/game/output paths. Check the Units project filename in the
frozen source before building; the preparation receipt records its copied inputs.
The fixture never launches the game, changes the install or operates the desktop.
