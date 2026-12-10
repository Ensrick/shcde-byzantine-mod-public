# Lamellar ledger prototype

`LamellarLedger.cs` is a **pure, source-only state machine**. It is not
compiled into, installed in, or called by the current game plugins. It does
not add a native `eGoods` member, change Heavy Armour production, add an
Armory slot, or move gold. The prototype exists so the future native adapter
has a tested contract before it touches the game.

## State and identity

The ledger owns a separate Lamellar count for each player 1–8. Each registered
Armorer stores the exact building global ID, owner player, exact worker global
ID, Heavy/Lamellar mode, and a fresh mode token. A mode switch, worker
replacement, or building removal invalidates an in-flight cycle token. A new
building that reuses a global ID gets a different token. The caller must
register only verified live Armorer buildings and revalidate/remove stale
registrations after loading a game or changing maps.

One future, cancellable native transaction hook must establish that a
specific worker, linked to that exact building, finished a one-iron Heavy
Armour cycle and can deposit to the exact destination. **Do not suppress
native Heavy Armour before calling the ledger.** Pass the cycle-start mode
token and a stable deposit ID to `TryReplaceDeposit` with a native
`trySuppressNative` callback. Under the ledger lock, it:

1. Rejects invalid worker/building/mode, incomplete work, full destination,
   duplicate or conflicting ID, and virtual stock overflow **before** calling
   native suppression.
2. Claims that deposit ID and stock headroom, then calls native suppression
   exactly once. The callback returns `true` only if the native Heavy Armour
   addition is suppressed. A `false` result (or exception before native
   mutation) leaves the normal native deposit path intact and permanently
   marks that ID declined.
3. On `true`, credits exactly two virtual Lamellar. This final step has no
   further rejection path. A retry returns `Duplicate` and cannot credit
   again. Its receipt says `NativeDepositMustRemainSuppressed=true`; the
   adapter must skip the replayed native addition too. A `Rejected` result
   returns no such receipt and keeps the ordinary native deposit path.

The game adapter must hold the engine lock across the whole call, and the
callback must be fail-before-mutate, report its result truthfully, and never
re-enter the ledger. If native suppression can fail ambiguously or throw
*after* mutating native stock, no pure ledger can guarantee atomicity; that
native hook must be fixed before integration. The current Script Extender
Armorer callbacks only observe
pre-instruction context, so they cannot truthfully produce this proof yet.
The callback's unit ID plus the unit's linked-production-building global ID
are promising identity inputs, but a cancellable deposit result is still
required.

## Trading and recruitment

`TryTrade` applies one virtual stock change and one `IGoldWallet` debit or
credit for a unique trade ID. The wallet implementation must be atomic,
fail-before-mutate, and exception-safe; the future adapter must hold the
engine lock across the whole call. A repeated identical trade ID is a no-op;
a changed payload with that ID is rejected. Buy requires sufficient gold and
stock headroom; sell requires unreserved stock and wallet credit capacity.
The provisional per-piece Lamellar price helper takes **live** Heavy Armour
buy/sell quotes, dividing by two with buy rounded up and sell rounded down.
The native table's 290/150 quotes are for five Heavy Armour. Normalize them
to **58/30 per piece** before calling this helper, yielding **29/15 per
Lamellar** under literal half pricing. These are not fixed prices imposed
on players with different Tweaker configs; the
[2026-10-02 balance proposal](../BYZANTINE_BALANCE_PROPOSAL_2026-10-02.md)
instead recommends rounded 30/15 per piece. The helper
rejects custom quotes whose rounded Lamellar buy price would be less than or
equal to its sell price, preventing a buy/sell arbitrage loop.

`TryReserve` holds Lamellar before the Garrison attempts a native recruit.
`CommitVerifiedRecruit` deducts it only after a verified paid recruit with
the same player and new unit global ID. `ReleaseReservation` makes it
available again if the native purchase fails. Active reservations reduce
`Available`, including for trade sells. The Garrison adapter must hold the
engine lock from reservation through native purchase and commit/release, and
must not call `Clear` or `Load` between those steps. The ledger cannot prove
the native payment or unit identity by itself. The current Garrison receipt
only accounts for native `eGoods`; it needs a virtual Lamellar extension.

## Persistence and check

`Save` writes version 2 with all per-player stock, exact building sessions,
converted **and declined** deposit IDs, trade IDs, and
active/committed/released reservations. `Load` accepts version 1 completed
conversion records and re-saves them as version 2. It bounds and validates
every record, refuses unknown versions and
trailing/truncated data, and swaps state only after complete validation.
Persisted receipt IDs prevent credit/debit duplication after save/load.
There is intentionally no half-cycle credit state: one iron yields two
Lamellar at completed deposit only. The one-at-each-half-cycle idea in
`LAMELLAR_ROUTE.md` needs a separate saved pair/iron state later.

Run the pure checks from the repository root:

```powershell
dotnet run --project runtime/economy/checks/LamellarLedgerChecks.csproj -c Release
```

The checks exercise mixed Armorer modes, player and worker isolation,
interruption, a full destination, missing iron, preflight before suppression,
failed and concurrent duplicate native callbacks, mode flip, worker rebind,
recycled building ID, trade debit/credit and overflow, custom-price
arbitrage rejection, reservation commit/release, and versioned save/load. A passing offline check
is **not** evidence that a native deposit hook or live trade UI works.
