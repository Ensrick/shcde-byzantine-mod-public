using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ByzantineArmorerUI;

// Stage B2a (SHARED_STORAGE_DUAL_PATH.md): owner policy and the schema 2 shadow codec. Pure managed
// checks; the shared store itself is modelled by the rack snapshot it would hold (real APIShared
// NativeStorage coverage is stage B2b).
internal static class DualPathChecks
{
    private static int checks;
    private static void Check(bool value, string name) { if (!value) throw new Exception(name); checks++; }

    internal static void Run()
    {
        Policy();
        Codec();
        Console.WriteLine($"Medium dual-path policy and shadow codec checks passed: {checks}. Shared store modelled; no APIShared call.");
    }

    private static void Policy()
    {
        var R = MediumState.RecordKind.Legacy; var S = MediumState.RecordKind.Shared; var N = MediumState.RecordKind.None; var U = MediumState.RecordKind.Unknown;
        void Is(bool flag, bool capable, MediumState.RecordKind kind, MediumStockOwner owner, MediumLoadAction action, string reason, bool warn)
        {
            var d = MediumOwnerPolicy.Decide(flag, capable, kind);
            Check(d.Owner == owner && d.Action == action && d.Reason == reason && d.Warn == warn,
                $"policy flag={flag} capable={capable} record={kind}: got {d.Owner}/{d.Action}/{d.Reason}/{d.Warn}");
        }
        // Flag off: every non-shared world runs the private 0.2.5 economy exactly as today.
        Is(false, false, N, MediumStockOwner.Private, MediumLoadAction.None, "flag-off", false);
        Is(false, false, R, MediumStockOwner.Private, MediumLoadAction.None, "flag-off", false);
        Is(false, true, N, MediumStockOwner.Private, MediumLoadAction.None, "flag-off", false);
        Is(false, true, R, MediumStockOwner.Private, MediumLoadAction.None, "flag-off", false);
        // Flag on without the capability: private, with the reason.
        Is(true, false, N, MediumStockOwner.Private, MediumLoadAction.None, "apishared-incapable", false);
        Is(true, false, R, MediumStockOwner.Private, MediumLoadAction.None, "apishared-incapable", false);
        // Flag on with the capability.
        Is(true, true, N, MediumStockOwner.Shared, MediumLoadAction.None, "new-world", false);
        Is(true, true, R, MediumStockOwner.Shared, MediumLoadAction.ExportThenImport, "legacy-world-switch", false);
        Is(true, true, S, MediumStockOwner.Shared, MediumLoadAction.None, "shared-world", false);
        // A shared world in a private process (lead decision 2026-11-27).
        Is(false, true, S, MediumStockOwner.Passive, MediumLoadAction.None, "shared-world-flag-off", true);
        Is(false, false, S, MediumStockOwner.Private, MediumLoadAction.RestoreShadow, "shared-world-apishared-incapable", true);
        Is(true, false, S, MediumStockOwner.Private, MediumLoadAction.RestoreShadow, "shared-world-apishared-incapable", true);
        foreach (bool f in new[] { false, true }) foreach (bool c in new[] { false, true })
            Is(f, c, U, MediumStockOwner.Passive, MediumLoadAction.None, "unknown-record", true);
        Check(MediumOwnerPolicy.ProcessShared(true, true) && !MediumOwnerPolicy.ProcessShared(true, false) &&
              !MediumOwnerPolicy.ProcessShared(false, true) && !MediumOwnerPolicy.ProcessShared(false, false), "process mode needs flag and capability");
        var bytes = new byte[] { 1, 2, 3 };
        Check(MediumOwnerPolicy.ExportVerified(bytes, new byte[] { 1, 2, 3 }) && !MediumOwnerPolicy.ExportVerified(bytes, new byte[] { 1, 2, 4 }) &&
              !MediumOwnerPolicy.ExportVerified(bytes, new byte[] { 1, 2 }) && !MediumOwnerPolicy.ExportVerified(bytes, null), "export verification");
    }

    private static MediumState RandomState(Random random, int racks, int batches)
    {
        var state = new MediumState();
        for (int i = 0; i < racks; i++)
            state.Set(new RackSpace(random.Next(1, 100001), new ArmorerIdentity((uint)random.Next(1, int.MaxValue), (byte)random.Next(1, 9)), 0), random.Next(1, 51));
        for (int i = 0; i < batches; i++)
        {
            var phase = (BatchPhase)random.Next(1, 4); uint worker = (uint)random.Next(1, int.MaxValue);
            if (state.Batches.ContainsKey(worker)) continue;
            state.Batches.Add(worker, new MediumBatch { WorkerSlot = random.Next(1, 100001), WorkerGlobal = worker, WorkshopSlot = random.Next(1, 100001),
                Workshop = new ArmorerIdentity((uint)random.Next(1, int.MaxValue), (byte)random.Next(1, 9)), Phase = phase,
                Yield = random.Next(1, 11), Carried = phase == BatchPhase.Carrying ? random.Next(0, 101) : 0 });
        }
        return state;
    }

    private static void Codec()
    {
        var random = new Random(271120262);
        for (int round = 0; round < 300; round++)
        {
            var original = RandomState(random, round == 0 ? 0 : random.Next(0, 60), random.Next(0, 25));
            byte[] legacy = original.Save();
            Check(MediumState.Peek(legacy) == MediumState.RecordKind.Legacy, "schema 1 is legacy");

            // Legacy world switches: racks move into the shared store, the record keeps batches and a shadow.
            var privateWorld = new MediumState(); privateWorld.Load(legacy);
            var sharedStore = privateWorld.Racks.Values.Select(r => new MediumRack { Slot = r.Slot, Identity = r.Identity, Count = r.Count }).ToList();
            var sharedWorld = new MediumState();
            foreach (var p in privateWorld.Batches) sharedWorld.Batches.Add(p.Key, p.Value);
            byte[] shared = sharedWorld.SaveShared(sharedStore);
            Check(MediumState.Peek(shared) == MediumState.RecordKind.Shared, "schema 2 is shared");

            // A shared-mode reload sees the batches and the shadow, never private racks.
            var reloaded = new MediumState(); reloaded.LoadAny(shared, out var shadow, out var kind);
            Check(kind == MediumState.RecordKind.Shared && reloaded.Racks.Count == 0 && reloaded.Batches.Count == privateWorld.Batches.Count &&
                  shadow.Count == sharedStore.Count, "shared reload keeps racks out of the private store");
            Check(reloaded.SaveShared(shadow).SequenceEqual(shared), "schema 2 re-saves byte-equal");

            // Downgrade / flag off without APIShared: the exact legacy record comes back.
            byte[] back = MediumState.LegacyFromShared(shared);
            Check(back.SequenceEqual(legacy), "legacy -> shared -> legacy is byte-equal (round " + round + ")");
            var restored = new MediumState(); restored.Load(back);
            for (byte owner = 1; owner <= 8; owner++) Check(restored.Total(owner) == original.Total(owner), "per-owner stock preserved");

            // The private loader never takes a shared record silently.
            bool refused = false; var guard = new MediumState(); guard.Load(legacy); byte[] before = guard.Save();
            try { guard.Load(shared); } catch (InvalidDataException) { refused = true; }
            Check(refused && guard.Save().SequenceEqual(before), "private Load refuses schema 2 without changing state");

            // Market state follows the store: the same trades on the private racks and on the modelled
            // shared store give the same legacy record after the shadow round trip.
            if (privateWorld.Racks.Count > 0)
            {
                var racks = privateWorld.Racks.Values.Select(r => new RackSpace(r.Slot, r.Identity, 0)).ToList();
                byte owner = racks[0].Identity.Owner;
                int goldPrivate = 100000, goldShared = 100000;
                var model = new MediumState(); model.Load(legacy);
                bool a = privateWorld.Trade(owner, round % 2 == 0, 1 + round % 5, 30, ref goldPrivate, racks, out _);
                bool b = model.Trade(owner, round % 2 == 0, 1 + round % 5, 30, ref goldShared, racks, out _);
                var modelShared = new MediumState(); foreach (var p in model.Batches) modelShared.Batches.Add(p.Key, p.Value);
                byte[] viaShadow = MediumState.LegacyFromShared(modelShared.SaveShared(model.Racks.Values));
                Check(a == b && goldPrivate == goldShared && viaShadow.SequenceEqual(privateWorld.Save()), "market state survives the shadow round trip");
            }
        }
        foreach (var bad in new[] { new byte[] { 1, 2, 3 }, BitConverter.GetBytes(0x3244454D).Concat(BitConverter.GetBytes(9)).ToArray() })
        {
            Check(MediumState.Peek(bad) == MediumState.RecordKind.Unknown, "unknown record kind");
            bool threw = false; try { new MediumState().LoadAny(bad, out _, out _); } catch (InvalidDataException) { threw = true; }
            Check(threw, "unknown record refused");
        }
        var one = new MediumState(); one.Set(new RackSpace(5, new ArmorerIdentity(77, 2), 0), 3);
        byte[] marked = one.SaveShared(one.Racks.Values); marked[8] = 7;
        bool markerRefused = false; try { MediumState.LegacyFromShared(marked); } catch (InvalidDataException) { markerRefused = true; }
        Check(markerRefused, "unknown storage owner marker refused");
        Check(MediumState.Peek(null) == MediumState.RecordKind.None && MediumState.Peek(new byte[0]) == MediumState.RecordKind.None, "no record is a new world");
    }
}
