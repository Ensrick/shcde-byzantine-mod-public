using ByzantineOrdnance;
using ByzantineUnits;

try
{
int checks = 0;
void Must(bool condition, string note) { checks++; if (!condition) throw new Exception(note); }
Soldier Unit(uint id = 1, int owner = 2, SupplyKind kind = SupplyKind.Javelins, bool exact = true) => new(id, owner, kind, exact);
Arsenal Depot(uint id = 10, int owner = 2, bool exact = true, bool arrived = true) => new(id, owner, exact, arrived);
int Count(SupplyLedger l, Soldier s) { Must(l.Read(s, out var v), "missing state"); return v.Count; }
var ledger = new SupplyLedger(); var v = Unit(); var f = Unit(2, kind: SupplyKind.Fuel);
Must(ledger.Observe(v) && ledger.Observe(f) && ledger.TagDepot(10), "registration");
Must(Count(ledger, v) == 0 && Count(ledger, f) == 0, "free ammo at spawn");
Must(!ledger.Observe(Unit(3, exact: false)), "ordinary carrier registered");
Must(!ledger.Refill(v, Depot(exact: false), null), "untagged building refilled");
Must(!ledger.Refill(v, Depot(arrived: false), null), "remote refill");
Must(!ledger.Refill(v, Depot(owner: 3), null), "enemy refill");
Must(!ledger.Refill(v, Depot(id: 11), null), "unregistered building refill");
Must(ledger.Refill(v, Depot(), null) && Count(ledger, v) == 3, "three javelins");
Must(ledger.Refill(v, Depot(), null) && Count(ledger, v) == 3, "overfilled repeated refill");
Must(ledger.Hold(v, true) && !ledger.CommitJavelin(v, 1, 100, true), "held projectile accepted");
Must(Count(ledger, v) == 3 && ledger.Hold(v, false), "hold discards ammo");
Must(!ledger.CommitJavelin(v, 99, 100, true), "recycled source accepted");
Must(!ledger.CommitJavelin(v, 1, 0, true) && !ledger.CommitJavelin(v, 1, 100, false), "invalid spawn");
for (uint shot = 100; shot < 103; shot++)
{
 Must(ledger.CommitJavelin(v, 1, shot, true), "confirmed miss must consume");
 int before = Count(ledger, v);
 Must(ledger.CommitJavelin(v, 1, shot, true) && Count(ledger, v) == before, "duplicate spawn charged");
}
Must(Count(ledger, v) == 0 && !ledger.CommitJavelin(v, 1, 103, true), "fourth shot");
Must(!ledger.CommitJavelin(Unit(4), 4, 100, true), "projectile attributed to reused slot");
Must(ledger.Observe(Unit(owner: 3)) && Count(ledger, Unit(owner: 3)) == 0, "capture inherits inventory");
Must(!ledger.Refill(f, Depot(), () => false) && Count(ledger, f) == 0, "failed payment gives fuel");
int payments = 0;
Must(ledger.Refill(f, Depot(), () => { payments++; return true; }) && Count(ledger, f) == 6, "paid fuel tank");
Must(ledger.Refill(f, Depot(), () => { payments++; return true; }) && payments == 1, "full tank charged twice");
Must(ledger.CommitFuel(f, 500) && Count(ledger, f) == 5, "emission not charged");
Must(ledger.CommitFuel(f, 500) && Count(ledger, f) == 5, "duplicate emission charged");
Must(!ledger.CommitFuel(f, 499), "old emission recharged");
ledger.RefundRejectedFuel(f, 500); ledger.RefundRejectedFuel(f, 500);
Must(Count(ledger, f) == 6, "refund duplicates fuel");
for (long seq = 501; seq < 507; seq++) Must(ledger.CommitFuel(f, seq), "fuel release denied");
Must(!ledger.CommitFuel(f, 507) && Count(ledger, f) == 0, "seventh fuel burst");
ledger.Refill(f, Depot(), () => true); ledger.CommitFuel(f, 900);
byte[] saved = ledger.Save(); var loaded = new SupplyLedger(); loaded.Load(saved);
Must(loaded.Reconciling && !loaded.Read(f, out _) && !loaded.IsDepot(10), "unreconciled save active");
loaded.Reconcile(new[] { f, Unit(owner: 3) }, new uint[] { 10 }, new uint[] { 101 });
Must(!loaded.Reconciling && Count(loaded, f) == 5 && loaded.CommitFuel(f, 1), "load refills/replays burst or retains old release clock");
Must(Count(loaded, f) == 4, "first post-load burst not paid");
byte[] good = loaded.Save();
for (int length = 0; length < good.Length; length++)
{
 bool rejected = false; try { loaded.Load(good.Take(length).ToArray()); } catch (InvalidDataException) { rejected = true; }
 Must(rejected && good.SequenceEqual(loaded.Save()), "truncated save corrupts current state");
}
bool trailing = false; try { loaded.Load(good.Concat(new byte[] { 1 }).ToArray()); } catch (InvalidDataException) { trailing = true; }
Must(trailing && good.SequenceEqual(loaded.Save()), "trailing bytes accepted");
loaded.Reconcile(new[] { f }, Array.Empty<uint>(), Array.Empty<uint>());
Must(!loaded.IsDepot(10) && !loaded.Refill(f, Depot(), () => true), "destroyed depot refills");
Must(!loaded.Read(Unit(owner: 3), out _), "dead unit state retained");
var reentrant = new SupplyLedger(); reentrant.TagDepot(10); reentrant.Observe(f);
int nested = 0;
Must(reentrant.Refill(f, Depot(), () => { nested++; Must(!reentrant.Refill(f, Depot(), () => { nested++; return true; }), "reentrant payment"); return true; }) && nested == 1, "recursive refill transaction");
var reset = new SupplyLedger(); reset.TagDepot(10); reset.Observe(f);
Must(!reset.Refill(f, Depot(), () => { reset.Clear(); return true; }), "reset during debit grants fuel");
Must(ByzantineSupplyApi.MayFire(1, 1) && ByzantineSupplyApi.SpendFire(1, 1), "absent optional provider changes native behavior");
using (ByzantineSupplyApi.Register((_, _) => false, (_, _) => false, (_, _) => { }))
{
 Must(!ByzantineSupplyApi.MayFire(1, 1) && !ByzantineSupplyApi.SpendFire(1, 1), "denied provider ignored");
 bool duplicate = false; try { ByzantineSupplyApi.Register((_, _) => true, (_, _) => true, (_, _) => { }); } catch (InvalidOperationException) { duplicate = true; }
 Must(duplicate, "second supply owner replaces first");
}
Must(ByzantineSupplyApi.MayFire(1, 1), "provider disposal did not restore optional behavior");
using (ByzantineSupplyApi.Register((_, _) => throw new Exception(), (_, _) => throw new Exception(), (_, _) => { }))
 Must(!ByzantineSupplyApi.MayFire(1, 1) && !ByzantineSupplyApi.SpendFire(1, 1), "throwing provider enables free fire");
// These tests execute the actual two production lifetime partials. The fixtures
// replace native leaf removals only; full Initialize and native Noesis are absent.
Exception CleanupError(Action dispose)
{
 try { dispose(); return null; } catch (Exception error) { return error; }
}
var tickError = new InvalidOperationException("tick remove failed");
var buildError = new InvalidOperationException("build remove failed");
var subscriptionError = new InvalidOperationException("subscription release failed");
int tickCalls = 0, saveCalls = 0;
bool sawStopped = true;
OrdnanceRuntime lifetime = null;
int buildRemovalCalls = 0;
var buildRemoval = new FixtureRemoval(() => { if (buildRemovalCalls++ == 0) throw buildError; });
var supplyRemoval = new FixtureRemoval();
var panelRelease = new FixtureRelease();
var lifetimeUi = new ArsenalUi(buildRemoval, supplyRemoval, panelRelease);
var subscriptionOrder = new List<string>();
var successfulSubscription = new FixtureRelease(() => { subscriptionOrder.Add("successful"); sawStopped &= lifetime.IsStopped; });
int badSubscriptionCalls = 0;
var failingSubscription = new FixtureRelease(() => {
 subscriptionOrder.Add("failed");
 sawStopped &= lifetime.IsStopped;
 if (badSubscriptionCalls++ == 0) throw subscriptionError;
});
lifetime = new OrdnanceRuntime(() => {
 sawStopped &= lifetime.IsStopped;
 lifetime.Dispose(); // synchronous native teardown reentry must not repeat work
 if (tickCalls++ == 0) throw tickError;
}, lifetimeUi, new[] { successfulSubscription, failingSubscription }, () => saveCalls++);
var firstCleanup = CleanupError(lifetime.Dispose) as AggregateException;
Must(firstCleanup != null && firstCleanup.InnerExceptions.Count == 3, "independent tick/UI/subscription failures not reported");
Must(firstCleanup.InnerExceptions.Contains(tickError) && firstCleanup.InnerExceptions.Contains(subscriptionError), "cleanup error identities lost");
Must(sawStopped && lifetime.IsStopped && lifetimeUi.IsStopped, "teardown did not stop owners before native release");
Must(tickCalls == 1 && buildRemoval.Calls == 1 && supplyRemoval.Calls == 1 && panelRelease.Calls == 1 &&
 successfulSubscription.Calls == 1 && failingSubscription.Calls == 1 && saveCalls == 1 && lifetime.ResetCalls == 1,
 "first failure skipped independent cleanup or reentry repeated it");
Must(!lifetime.CleanupComplete && ReferenceEquals(lifetime.CleanupFailure, firstCleanup) && lifetime.RetainsTick &&
 lifetime.RetainsUi && lifetime.RetainedSubscriptions == 1 && !lifetime.RetainsSave, "failed runtime owners were lost or successful owners retained");
Must(lifetimeUi.RetainsBuild && lifetimeUi.RetainsHud && !lifetimeUi.RetainsSupplies && !lifetimeUi.RetainsPanel,
 "UI child failure discarded failed references or skipped independent release");
Must(subscriptionOrder.SequenceEqual(new[] { "failed", "successful" }), "subscriptions did not release in reverse registration order");
lifetime.Dispose();
Must(lifetime.CleanupComplete && lifetime.CleanupFailure == null && !lifetime.RetainsTick && !lifetime.RetainsUi &&
 lifetime.RetainedSubscriptions == 0 && !lifetime.RetainsSave, "retry did not finish failed runtime owners");
Must(tickCalls == 2 && buildRemoval.Calls == 2 && supplyRemoval.Calls == 1 && panelRelease.Calls == 1 &&
 successfulSubscription.Calls == 1 && failingSubscription.Calls == 2 && saveCalls == 1 && lifetime.ResetCalls == 1,
 "retry repeated successful cleanup");
lifetime.Dispose();
Must(tickCalls == 2 && buildRemoval.Calls == 2 && failingSubscription.Calls == 2 && lifetime.ResetCalls == 1,
 "completed cleanup repeated native work");

int commandFailures = 0, panelFailures = 0;
var nextBuild = new FixtureRemoval();
var nextSupply = new FixtureRemoval(() => { if (commandFailures++ == 0) throw new InvalidOperationException("command remove failed"); });
var nextPanel = new FixtureRelease(() => { if (panelFailures++ == 0) throw new InvalidOperationException("panel registration release failed"); });
var nextUi = new ArsenalUi(nextBuild, nextSupply, nextPanel);
var nextCleanup = CleanupError(nextUi.Dispose) as AggregateException;
Must(nextCleanup != null && nextCleanup.InnerExceptions.Count == 2 && nextBuild.Calls == 1 && nextSupply.Calls == 1 && nextPanel.Calls == 1,
 "command removal failure skipped independent panel registration release");
Must(!nextUi.RetainsBuild && nextUi.RetainsSupplies && nextUi.RetainsHud && nextUi.RetainsPanel,
 "command/panel failures did not retain only failed UI resources");
nextUi.Dispose(); nextUi.Dispose();
Must(nextBuild.Calls == 1 && nextSupply.Calls == 2 && nextPanel.Calls == 2 && !nextUi.RetainsHud && !nextUi.RetainsPanel,
 "UI retry repeated successful child/token removal or lost failed release");

int unregisterCalls = 0;
var unregisterError = new InvalidOperationException("save unregister failed");
var releasedBeforeSave = new FixtureRelease();
int providerFailures = 0;
var retainedProvider = new FixtureRelease(() => { if (providerFailures++ == 0) throw new InvalidOperationException("provider release failed"); });
var saveFailure = new OrdnanceRuntime(null, null, new[] { retainedProvider, releasedBeforeSave }, () => {
 if (unregisterCalls++ == 0) throw unregisterError;
});
var mapAUnit = Unit(401); var mapADepot = Depot(410);
Must(saveFailure.Ledger.TagDepot(mapADepot.Global) && saveFailure.Ledger.Observe(mapAUnit) &&
 saveFailure.Ledger.Refill(mapAUnit, mapADepot, null), "map A persistence fixture did not populate actual ledger");
byte[] mapA = saveFailure.Ledger.Save();
var mapBLedger = new SupplyLedger(); var mapBUnit = Unit(501, owner: 3); var mapBDepot = Depot(510, owner: 3);
Must(mapBLedger.TagDepot(mapBDepot.Global) && mapBLedger.Observe(mapBUnit) && mapBLedger.Refill(mapBUnit, mapBDepot, null) &&
 mapBLedger.Hold(mapBUnit, true), "map B persistence fixture did not populate actual ledger");
byte[] mapB = mapBLedger.Save();
Must(!mapA.SequenceEqual(mapB), "persistence fixture maps must be distinguishable");
var unregisterFailure = CleanupError(saveFailure.Dispose) as AggregateException;
Must(unregisterFailure != null && unregisterFailure.InnerExceptions.Contains(unregisterError) && saveFailure.RetainsSave &&
 !saveFailure.CleanupComplete && saveFailure.RetainedSubscriptions == 1 && retainedProvider.Calls == 1 &&
 releasedBeforeSave.Calls == 1 && saveFailure.ResetCalls == 1 && saveFailure.Ledger.Save().SequenceEqual(mapA),
 "save-unregister failure discarded retry callback or skipped transient reset");
// Invoke the exact production persistence helpers while their native registration
// would still exist. No actual SE archive/lifecycle callback or SyncRoot is run.
saveFailure.LoadCallback(mapB);
Must(saveFailure.IsStopped && saveFailure.RetainsSave && saveFailure.RetainedSubscriptions == 1 &&
 saveFailure.Ledger.Save().SequenceEqual(mapB) && !saveFailure.Ledger.Save().SequenceEqual(mapA) && saveFailure.ResetCalls == 2,
 "stopped retained save callback serialized stale map A or restarted owner after loading B");
saveFailure.ClearCallback();
Must(saveFailure.IsStopped && saveFailure.RetainsSave && saveFailure.RetainedSubscriptions == 1 &&
 saveFailure.Ledger.Save().SequenceEqual(new SupplyLedger().Save()) && saveFailure.ResetCalls == 3,
 "stopped retained clear callback serialized stale map state or restarted owner");
saveFailure.Dispose(); saveFailure.Dispose();
Must(saveFailure.CleanupComplete && !saveFailure.RetainsSave && saveFailure.CleanupFailure == null && unregisterCalls == 2 &&
 saveFailure.RetainedSubscriptions == 0 && retainedProvider.Calls == 2 && releasedBeforeSave.Calls == 1 && saveFailure.ResetCalls == 3 &&
 saveFailure.IsStopped, "save-unregister retry lost provider or repeated successful cleanup after map transitions");

var primary = new InvalidOperationException("initialization failed");
var rollbackError = new InvalidOperationException("rollback failed");
int rollbackCalls = 0, rollbackSaveCalls = 0;
var failedStartup = new OrdnanceRuntime(() => { if (rollbackCalls++ == 0) throw rollbackError; }, null,
 Array.Empty<IDisposable>(), () => rollbackSaveCalls++);
var surfaced = CleanupError(() => failedStartup.FailInitialization(primary));
Must(ReferenceEquals(surfaced, primary) && surfaced.StackTrace.Contains(nameof(OrdnanceRuntime.FailInitialization)),
 "rollback masked the original initialization exception/throw");
Must(failedStartup.IsStopped && !failedStartup.CleanupComplete && failedStartup.RetainsTick && !failedStartup.RetainsSave &&
 failedStartup.CleanupFailure is AggregateException rollback && rollback.InnerExceptions.Contains(rollbackError) && rollbackSaveCalls == 1,
 "initialization rollback did not retain cleanup evidence and failed owner");
failedStartup.Dispose(); failedStartup.Dispose();
Must(failedStartup.CleanupComplete && failedStartup.CleanupFailure == null && rollbackCalls == 2 && rollbackSaveCalls == 1 && failedStartup.ResetCalls == 1,
 "initialization rollback retry repeated successful work");
Console.WriteLine($"PASS {checks} production-core/lifetime checks. Boundaries: linked production lifetime partials with native leaf doubles; no full Initialize, actual SE archive/lifecycle, native engine/Noesis integration or live acceptance.");

}
catch (Exception error)
{
 Console.Error.WriteLine(error);
 return 1;
}
return 0;
