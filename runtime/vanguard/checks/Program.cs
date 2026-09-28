using System;
using System.IO;
using ByzantineVanguard;

static class Checks
{
    private static int count;
    private static void Must(bool condition, string message)
    {
        count++;
        if (!condition) throw new Exception("FAIL: " + message);
    }

    private static UnitWitness Unit(int slot, uint global, int owner = 2,
        bool exact = true, bool alive = true) => new UnitWitness(slot, global, owner, exact, alive);
    private static DepotWitness Depot(int owner = 2, bool exact = true, bool arrived = true)
        => new DepotWitness(31, 9001, owner, exact, arrived);
    private static ProjectileWitness Javelin(int slot, uint global, int sourceSlot = 17,
        int owner = 2, bool verified = true, bool spawned = true)
        => new ProjectileWitness(slot, global, sourceSlot, owner, verified, spawned);

    private static void ZeroHoldAndDepot()
    {
        var ammo = new VanguardAmmoLedger();
        UnitWitness v = Unit(17, 1001);
        Must(!ammo.RegisterSpawn(Unit(17, 1001, exact: false)), "stock Skirmisher registered");
        Must(ammo.RegisterSpawn(v), "exact Vanguard did not register");
        Must(!ammo.RegisterSpawn(v), "duplicate spawn reset state");
        Must(ammo.TryRead(v, out AmmoView zero) && zero.Count == 0 && !zero.MayThrow,
            "new Vanguard did not start empty");
        Must(!ammo.TryRefill(v, Depot(owner: 3)), "enemy Depot refilled Vanguard");
        Must(!ammo.TryRefill(v, Depot(exact: false)), "ordinary building refilled Vanguard");
        Must(!ammo.TryRefill(v, Depot(arrived: false)), "remote Depot refilled Vanguard");
        Must(!ammo.TryRefill(Unit(17, 1001, owner: 3), Depot()), "owner-swapped source refilled");
        Must(ammo.TryRefill(v, Depot()) && ammo.TryRead(v, out AmmoView full) &&
            full.Count == 3 && full.MayThrow, "valid Depot did not fill exactly three rounds");
        Must(ammo.TryRefill(v, Depot()) && ammo.TryRead(v, out full) && full.Count == 3,
            "repeat refill exceeded capacity");
        Must(ammo.TrySetHoldFire(v, true) && ammo.TryRead(v, out AmmoView held) &&
            held.Count == 3 && !held.MayThrow, "hold-fire lost ammunition");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001)) == AccountResult.HoldFire,
            "held fire spent a projectile");
        Must(ammo.TrySetHoldFire(v, false), "could not release hold fire");
        Must(ammo.TryRead(v, out full) && full.Count == 3 && full.MayThrow,
            "hold-fire attempted throw changed ammunition");
    }

    private static void UniqueAndValidatedProjectiles()
    {
        var ammo = new VanguardAmmoLedger();
        UnitWitness v = Unit(17, 1001);
        Must(ammo.RegisterSpawn(v) && ammo.TryRefill(v, Depot()), "test setup failed");
        Must(ammo.AccountPostSpawn(v, 999, Javelin(8, 5001)) == AccountResult.SourceMismatch,
            "stale pre-spawn global accepted");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001, sourceSlot: 18)) == AccountResult.SourceMismatch,
            "wrong source slot accepted");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001, owner: 3)) == AccountResult.SourceMismatch,
            "wrong projectile owner accepted");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001, verified: false)) == AccountResult.UntrustedProjectile,
            "unverified projectile type accepted");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001, spawned: false)) == AccountResult.UntrustedProjectile,
            "failed native spawn spent ammunition");
        Must(ammo.AccountPostSpawn(Unit(17, 1001, exact: false), 1001, Javelin(8, 5001)) ==
            AccountResult.UntrustedSource, "stock carrier spent exact ammunition");
        Must(ammo.TryRead(v, out AmmoView view) && view.Count == 3,
            "rejected projectile altered ammunition");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001)) == AccountResult.Accepted,
            "first javelin not counted");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001)) == AccountResult.Duplicate,
            "duplicate Post callback counted twice");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(9, 5002)) == AccountResult.Accepted &&
            ammo.AccountPostSpawn(v, 1001, Javelin(10, 5003)) == AccountResult.Accepted,
            "two subsequent throws not counted");
        Must(ammo.TryRead(v, out view) && view.Count == 0 && !view.MayThrow,
            "three confirmed throws did not empty kit");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(11, 5004)) == AccountResult.Empty,
            "fourth free throw accepted");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(8, 5001)) == AccountResult.Duplicate,
            "duplicate after empty was counted");
        Must(ammo.ReceiptCount == 3, "receipt count differs from spent throws");
        Must(ammo.TryResolveProjectile(Javelin(8, 5001), out ProjectileAttribution attribution) &&
            attribution.SourceGlobal == 1001 && attribution.SourceOwner == 2,
            "projectile attribution lost exact source");
        Must(!ammo.TryResolveProjectile(Javelin(77, 5001), out _) &&
            !ammo.TryResolveProjectile(Javelin(8, 5001, owner: 3), out _),
            "projectile slot/owner reuse passed attribution");

        Must(ammo.Remove(Unit(17, 1001, alive: false)), "dead exact unit could not be removed");
        Must(ammo.RegisterSpawn(Unit(17, 1002)), "recycled unit slot could not register a new Vanguard");
        Must(!ammo.TryRead(v, out _) && ammo.TryRead(Unit(17, 1002), out view) && view.Count == 0,
            "recycled unit slot inherited old ammunition");
        Must(ammo.TryResolveProjectile(Javelin(8, 5001), out attribution) &&
            attribution.SourceGlobal == 1001,
            "in-flight projectile changed owners after source slot reuse");
        Must(ammo.AccountPostSpawn(v, 1001, Javelin(12, 5005)) == AccountResult.MissingUnit,
            "dead old source spent new occupant's ammunition");

        // A missed deletion notification must not let a freshly tagged occupant inherit
        // the dead Vanguard's count when the engine reuses its array slot.
        Must(ammo.TryRefill(Unit(17, 1002), Depot()), "slot-reuse setup refill failed");
        Must(ammo.RegisterSpawn(Unit(17, 1003)), "second recycled unit slot was not accepted");
        Must(!ammo.TryRead(Unit(17, 1002), out _) &&
            ammo.TryRead(Unit(17, 1003), out view) && view.Count == 0,
            "slot reuse without a death callback leaked ammunition");
    }

    private static void SaveLoadAndAtomicFailure()
    {
        var ammo = new VanguardAmmoLedger();
        UnitWitness original = Unit(17, 1001);
        Must(ammo.RegisterSpawn(original) && ammo.TryRefill(original, Depot()), "save setup failed");
        Must(ammo.AccountPostSpawn(original, 1001, Javelin(8, 5001)) == AccountResult.Accepted,
            "save setup shot failed");
        Must(ammo.TrySetHoldFire(original, true), "save setup hold failed");
        byte[] saved = ammo.Save();
        Must(ByteEqual(saved, ammo.Save()), "save bytes are not deterministic");
        var restored = new VanguardAmmoLedger();
        restored.Load(saved);
        Must(restored.AwaitingReconciliation && !restored.TryRead(original, out _) &&
            restored.AccountPostSpawn(original, 1001, Javelin(9, 5002)) == AccountResult.AwaitingReconciliation,
            "loaded state allowed actions before exact-tag reconciliation");
        Must(!restored.ReconcileLoaded(new[] { Unit(28, 1001, owner: 3) }),
            "mismatched owner passed load reconciliation");
        Must(!restored.ReconcileLoaded(new[] { Unit(28, 1001), Unit(28, 2002) }),
            "two exact units claimed one recycled slot during load");
        Must(restored.AwaitingReconciliation &&
            restored.ReconcileLoaded(new[] { Unit(28, 1001), Unit(29, 2002) }),
            "verified global identity could not rebind to a new unit slot");
        UnitWitness rebound = Unit(28, 1001);
        Must(restored.AwaitingReconciliation && !restored.TryRead(rebound, out _) &&
            !restored.TryResolveProjectile(Javelin(8, 5001), out _) &&
            restored.AccountPostSpawn(rebound, 1001, Javelin(9, 5002, sourceSlot: 28)) ==
                AccountResult.AwaitingReconciliation &&
            !restored.RegisterSpawn(Unit(30, 3003)),
            "unit reconciliation prematurely enabled ammo before projectile reconciliation");
        Must(restored.ReconcileLoadedProjectiles(new[] { Javelin(8, 5001) }) &&
            !restored.AwaitingReconciliation,
            "matching live in-flight projectile was not reconciled");
        Must(restored.TryRead(rebound, out AmmoView view) && view.Count == 2 && view.HoldFire,
            "save/load lost count or hold state");
        Must(restored.TryRead(Unit(29, 2002), out AmmoView newborn) &&
            newborn.Count == 0 && !newborn.HoldFire,
            "newly tagged exact Vanguard inherited saved ammunition");
        Must(!restored.TryRead(original, out _), "old pre-load unit slot remained valid");
        Must(restored.TryResolveProjectile(Javelin(8, 5001), out ProjectileAttribution attribution) &&
            attribution.SourceGlobal == 1001,
            "save/load lost in-flight source attribution");
        Must(restored.AccountPostSpawn(rebound, 1001, Javelin(8, 5001)) == AccountResult.SourceMismatch,
            "old-slot duplicate bypassed source validation");
        Must(restored.TrySetHoldFire(rebound, false) &&
            restored.AccountPostSpawn(rebound, 1001, Javelin(8, 5001, sourceSlot: 28)) == AccountResult.Duplicate &&
            restored.AccountPostSpawn(rebound, 1001, Javelin(9, 5002, sourceSlot: 28)) == AccountResult.Accepted,
            "saved projectile ID was counted again or rebound source could not spend");
        Must(restored.TryRead(rebound, out view) && view.Count == 1,
            "post-load throw changed count incorrectly");

        var missingProjectile = new VanguardAmmoLedger();
        missingProjectile.Load(saved);
        Must(missingProjectile.ReconcileLoaded(new[] { original }) &&
            missingProjectile.ReconcileLoadedProjectiles(Array.Empty<ProjectileWitness>()) &&
            missingProjectile.ReceiptCount == 0 &&
            !missingProjectile.TryResolveProjectile(Javelin(8, 5001), out _),
            "projectile absent after load left a stale receipt");
        var deadSource = new VanguardAmmoLedger();
        deadSource.Load(saved);
        Must(deadSource.ReconcileLoaded(Array.Empty<UnitWitness>()) &&
            deadSource.ReconcileLoadedProjectiles(new[] { Javelin(8, 5001) }) &&
            deadSource.UnitCount == 0 &&
            deadSource.TryResolveProjectile(Javelin(8, 5001), out ProjectileAttribution oldSource) &&
            oldSource.SourceGlobal == 1001,
            "in-flight shot lost attribution when source no longer existed at load");
        var reusedProjectileSlot = new VanguardAmmoLedger();
        reusedProjectileSlot.Load(saved);
        Must(reusedProjectileSlot.ReconcileLoaded(new[] { original }) &&
            !reusedProjectileSlot.ReconcileLoadedProjectiles(new[] {
                Javelin(8, 6001), Javelin(8, 6002) }) &&
            reusedProjectileSlot.AwaitingReconciliation,
            "duplicate live projectile slots passed reconciliation");
        Must(reusedProjectileSlot.ReconcileLoadedProjectiles(new[] { Javelin(8, 6001) }) &&
            reusedProjectileSlot.ReceiptCount == 0 &&
            !reusedProjectileSlot.TryResolveProjectile(Javelin(8, 5001), out _),
            "reused projectile slot preserved the old receipt");
        var movedProjectileSlot = new VanguardAmmoLedger();
        movedProjectileSlot.Load(saved);
        Must(movedProjectileSlot.ReconcileLoaded(new[] { original }) &&
            movedProjectileSlot.ReconcileLoadedProjectiles(new[] { Javelin(9, 5001) }) &&
            movedProjectileSlot.ReceiptCount == 0,
            "saved projectile global ID at a new slot preserved a stale receipt");

        byte[] beforeBad = restored.Save();
        byte[] badAmmo = (byte[])saved.Clone();
        badAmmo[24] = 4; // first record's ammo byte, after 12-byte header and 12-byte identity
        Must(Rejects(restored, badAmmo) && ByteEqual(beforeBad, restored.Save()),
            "invalid count partially replaced live state");
        byte[] badHold = (byte[])saved.Clone();
        badHold[25] = 2;
        Must(Rejects(restored, badHold) && ByteEqual(beforeBad, restored.Save()),
            "invalid hold flag partially replaced live state");
        byte[] truncated = new byte[saved.Length - 1];
        Array.Copy(saved, truncated, truncated.Length);
        Must(Rejects(restored, truncated) && ByteEqual(beforeBad, restored.Save()),
            "truncated payload partially replaced live state");
        byte[] trailing = new byte[saved.Length + 1];
        Array.Copy(saved, trailing, saved.Length);
        Must(Rejects(restored, trailing) && ByteEqual(beforeBad, restored.Save()),
            "trailing payload partially replaced live state");
        restored.Clear();
        Must(restored.UnitCount == 0 && restored.ReceiptCount == 0 && !restored.AwaitingReconciliation,
            "map reset left ammo or projectile receipts behind");
    }

    private static void ProjectileDeletionAndLongMatch()
    {
        var ammo = new VanguardAmmoLedger();
        UnitWitness v = Unit(17, 1001);
        Must(ammo.RegisterSpawn(v) && ammo.TryRefill(v, Depot()), "deletion setup failed");
        ProjectileWitness first = Javelin(8, 5001), second = Javelin(9, 5002);
        Must(ammo.AccountPostSpawn(v, 1001, first) == AccountResult.Accepted &&
            ammo.AccountPostSpawn(v, 1001, second) == AccountResult.Accepted,
            "two active projectiles not accounted");
        Must(ammo.AccountPostSpawn(v, 1001, second) == AccountResult.Duplicate,
            "active projectile duplicate spent a round");
        Must(!ammo.RemoveProjectile(first, deletionCompleted: false),
            "cancelled native deletion pruned a live receipt");
        Must(!ammo.RemoveProjectile(Javelin(8, 5002), deletionCompleted: true) &&
            !ammo.RemoveProjectile(Javelin(8, 5001, owner: 3), deletionCompleted: true),
            "reused projectile slot or wrong owner pruned a different receipt");
        Must(ammo.RemoveProjectile(first, deletionCompleted: true) &&
            !ammo.RemoveProjectile(first, deletionCompleted: true),
            "confirmed deletion was not unique");
        Must(ammo.TryResolveProjectile(second, out _) &&
            !ammo.TryResolveProjectile(first, out _),
            "confirmed deletion affected another projectile or left the old one active");
        ProjectileWitness reusedSlot = Javelin(8, 5003);
        Must(ammo.AccountPostSpawn(v, 1001, reusedSlot) == AccountResult.Accepted &&
            !ammo.RemoveProjectile(first, deletionCompleted: true) &&
            ammo.TryResolveProjectile(reusedSlot, out _),
            "old global ID deleted a new projectile in the same array slot");
        Must(ammo.RemoveProjectile(second, deletionCompleted: true) &&
            ammo.RemoveProjectile(reusedSlot, deletionCompleted: true) && ammo.ReceiptCount == 0,
            "active receipts were not fully pruned");

        // This exceeds MaxReceipts by many throws; deletion keeps only live projectiles.
        for (uint i = 0; i < 100100; i++)
        {
            Must(ammo.TryRead(v, out AmmoView view), "long-match source identity was lost");
            if (view.Count == 0) Must(ammo.TryRefill(v, Depot()), "long-match refill failed");
            ProjectileWitness current = Javelin((int)(i % 7), 10000 + i);
            Must(ammo.AccountPostSpawn(v, 1001, current) == AccountResult.Accepted,
                "long-match throw could not be accounted");
            Must(ammo.RemoveProjectile(current, deletionCompleted: true) && ammo.ReceiptCount == 0,
                "long-match deletion leaked a projectile receipt");
        }
    }

    private static bool Rejects(VanguardAmmoLedger ledger, byte[] bytes)
    {
        try { ledger.Load(bytes); return false; }
        catch (InvalidDataException) { return true; }
    }

    private static bool ByteEqual(byte[] a, byte[] b)
    {
        if (a.Length != b.Length) return false;
        for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
        return true;
    }

    private static void Main()
    {
        ZeroHoldAndDepot();
        UniqueAndValidatedProjectiles();
        SaveLoadAndAtomicFailure();
        ProjectileDeletionAndLongMatch();
        Console.WriteLine("PASS: " + count + " Vanguard ammunition assertions (source only; game untouched)");
    }
}
