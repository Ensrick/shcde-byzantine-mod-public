using ByzantineOrdnance;
using ByzantineUnits;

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
Console.WriteLine($"PASS {checks} production-core checks. Boundaries: no native engine/UI/lifecycle adapter execution or live acceptance.");
