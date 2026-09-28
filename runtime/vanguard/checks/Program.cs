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
        Must(restored.AwaitingReconciliation &&
            restored.ReconcileLoaded(new[] { Unit(28, 1001) }),
            "verified global identity could not rebind to a new unit slot");
        UnitWitness rebound = Unit(28, 1001);
        Must(restored.TryRead(rebound, out AmmoView view) && view.Count == 2 && view.HoldFire,
            "save/load lost count or hold state");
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
        Console.WriteLine("PASS: " + count + " Vanguard ammunition assertions (source only; game untouched)");
    }
}
