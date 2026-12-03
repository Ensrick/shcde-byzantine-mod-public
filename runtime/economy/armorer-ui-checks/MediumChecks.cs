using System;
using System.IO;
using System.Collections.Generic;
using System.Reflection;
using System.Linq;
using ByzantineArmorerUI;

internal static class MediumChecks
{
    private static int checks;
    private static void Check(bool value, string name) { if (!value) throw new Exception(name); checks++; }
    internal static void Run()
    {
        ReadyAdoptionFailureChecks();
        WorldLoadReplacementChecks();
        IncumbentProductionDrainChecks();
        var fresh = new MediumState();
        var emptyArmory = new RackSpace(1, new ArmorerIdentity(1, 1), 0);
        int startingGold = 30;
        Check(fresh.Trade(1, true, 1, 30, ref startingGold, new[]{emptyArmory}, out _) &&
              startingGold==0 && fresh.Total(1)==1 && fresh.Batches.Count==0,
              "A new game can buy Medium from zero stock without an Armorer or prior production.");
        var state = new MediumState();
        var a = new RackSpace(7, new ArmorerIdentity(101, 1), 47);
        var b = new RackSpace(8, new ArmorerIdentity(102, 1), 48);
        var enemy = new RackSpace(9, new ArmorerIdentity(103, 2), 0);
        var workshop = new ArmorerIdentity(501, 1);
        var batch = new MediumBatch { WorkerSlot=10, WorkerGlobal=1000, WorkshopSlot=17, Workshop=workshop, Phase=BatchPhase.Carrying, Carried=2, Yield=2 };
        state.Batches.Add(batch.WorkerGlobal,batch);
        Check(!state.Deposit(batch,enemy) && batch.Carried==2,"Enemy rack rejects delivery.");
        Check(state.Deposit(batch,a) && batch.Carried==1 && state.Count(a)==1,"One native delivery consumes one carried suit.");
        Check(state.Deposit(batch,a) && batch.Carried==0 && state.Count(a)==2,"Batch yield is not repeated per delivery.");
        Check(!state.Deposit(batch,a) && state.Count(a)==2,"Exhausted batch cannot duplicate output.");
        Check(state.Free(a)==1,"Medium occupies shared capacity with 47 native goods.");
        batch.Carried=2;
        Check(state.Deposit(batch,a) && !state.Deposit(batch,a) && batch.Carried==1,"Full rack keeps the undelivered suit.");
        Check(state.Deposit(batch,b) && state.Count(b)==1,"Delivery retries a different valid rack.");
        var recycled = new RackSpace(7,new ArmorerIdentity(201,1),0);
        Check(state.Count(recycled)==0 && state.Free(recycled)==50,"Reused building slot cannot inherit Medium stock.");
        var captured = new RackSpace(7,new ArmorerIdentity(101,2),0);
        Check(state.Count(captured)==0,"Ownership change invalidates allocation.");
        var racks=new[]{a,b,enemy};
        int gold=100;
        var saved=state.Save();
        Check(!state.Trade(1,true,5,30,ref gold,racks,out _) && gold==100 && saved.SequenceEqual(state.Save()),"Insufficient gold is atomic.");
        gold=1000;
        Check(!state.Trade(1,true,2,30,ref gold,racks,out _) && gold==1000 && saved.SequenceEqual(state.Save()),"Insufficient shared capacity is atomic.");
        Check(state.Trade(1,true,1,30,ref gold,racks,out _) && gold==970 && state.Count(b)==2,"Market purchase fills the remaining native rack space.");
        Check(!state.Trade(1,true,1,30,ref gold,racks,out _) && gold==970,"Full Armory purchase spends no gold.");
        Check(state.Trade(1,false,5,15,ref gold,racks,out _) && gold==1045 && state.Total(1)==0,"Sale removes stock across racks and credits exact gold.");
        Check(!state.Trade(1,false,1,15,ref gold,racks,out _) && gold==1045,"Empty stock sale awards no gold.");
        Check(state.Trade(1,true,5,30,ref gold,racks,out _) && gold==895 && state.Total(1)==5,"Buy five allocates only owned shared capacity.");
        Check(state.Total(2)==0,"Enemy rack and player never receive the trade.");
        gold=int.MaxValue;
        Check(!state.Trade(1,false,1,15,ref gold,racks,out _) && gold==int.MaxValue && state.Total(1)==5,"Gold overflow rejects entire sale.");
        foreach(int n in new[]{-1,0,101,int.MaxValue}) Check(!state.Trade(1,true,n,30,ref gold,racks,out _),"Invalid quantity rejected.");
        // Batches persist at every production boundary, independently of requested mode.
        foreach(var phase in new[]{BatchPhase.Forging,BatchPhase.Ready,BatchPhase.Carrying})
        {
            batch.Phase=phase;batch.Carried=phase==BatchPhase.Carrying?3:0;
            saved=state.Save();var loaded=new MediumState();loaded.Load(saved);
            Check(loaded.Batches[1000].Phase==phase && loaded.Batches[1000].Carried==batch.Carried && loaded.Batches[1000].Yield==2,"Save/load preserves phase, carried quantity and batch yield.");
            Check(saved.SequenceEqual(loaded.Save()) && loaded.Total(1)==5,"Save ordering and physical allocations round trip.");
            var choices=new ArmorerSelection(); choices.Select(workshop,workshop,1,true,ArmorChoice.Heavy);
            Check(loaded.Batches[1000].Phase==phase,"Changing requested output cannot relabel an existing Medium batch.");
        }
        saved=state.Save();
        for(int length=0;length<saved.Length;length++)
        {
            if(length==0)continue;
            bool rejected=false;try { state.Load(saved.Take(length).ToArray()); } catch(Exception ex) when (ex is IOException || ex is InvalidDataException) { rejected=true; }
            Check(rejected && saved.SequenceEqual(state.Save()),"Truncated save is rejected atomically.");
        }
        var extra=saved.Concat(new byte[]{1}).ToArray();bool bad=false;try{state.Load(extra);}catch(InvalidDataException){bad=true;}
        Check(bad && saved.SequenceEqual(state.Save()),"Trailing data rejected atomically.");
        state.Load(null);Check(state.Racks.Count==0 && state.Batches.Count==0,"Legacy save without Medium data starts empty.");
        batch.Phase=BatchPhase.Ready;batch.Carried=0;state.Batches.Add(batch.WorkerGlobal,batch);
        state.RemoveWorker(batch.WorkerSlot);Check(state.Batches.Count==1,"Finished workshop stock survives worker death.");
        Check(state.AdoptReady(new ArmorerIdentity(workshop.Global,2),20,2000)==null,"Enemy replacement cannot claim the workshop's finished stock.");
        Check(state.AdoptReady(workshop,20,2000)==batch && batch.WorkerSlot==20 && !state.Batches.ContainsKey(1000),"Replacement worker claims exactly the existing finished batch.");
        Check(state.AdoptReady(workshop,21,2000)==null,"A live batch cannot be replaced by a duplicate worker identity.");
        batch.Phase=BatchPhase.Carrying;batch.Carried=2;state.RemoveWorker(20);Check(state.Batches.Count==0,"Dead carrier's load is removed rather than duplicated as workshop stock.");
        // Boundary matrix: native and Medium must never jointly exceed 50, and a failed
        // transaction cannot change either the wallet or any unrelated rack.
        for(int native=0;native<=50;native++)for(int medium=0;medium<=50-native;medium++)
        {
            var r=new RackSpace(1,new ArmorerIdentity(1,1),native);state.Clear();state.Set(r,medium);gold=999;
            int expected=50-native-medium;Check(state.Free(r)==expected,"Capacity boundary matrix.");
            bool result=state.Trade(1,true,1,30,ref gold,new[]{r,r,enemy},out _);
            Check(result==(expected>0) && state.Count(r)==medium+(result?1:0) && gold==(result?969:999),"Buy capacity matrix and duplicate rack identity handling.");
        }
        LegacyCodecRoundTrip();
        Console.WriteLine($"Medium economy checks passed: {checks}. Native hooks and rendered UI still require in-game validation.");
    }

    private static void IncumbentProductionDrainChecks()
    {
        var workshop = new ArmorerIdentity(501, 1);
        var requested = new ArmorerSelection();
        Check(requested.Select(workshop, workshop, 1, true, ArmorChoice.Medium) &&
              requested.Get(workshop) == ArmorChoice.Medium,
              "Default next production retains the requested Medium choice.");
        byte[] savedChoice = requested.Save();
        var drain = new ArmorerSelection(finishExistingBatchesOnly: true);
        drain.Load(savedChoice);
        Check(drain.Get(workshop) == ArmorChoice.Heavy,
              "The effective next choice used by the native new-batch path is Heavy during the drain.");
        Check(!drain.Select(workshop, workshop, 1, true, ArmorChoice.Medium) &&
              !drain.Select(workshop, workshop, 1, true, ArmorChoice.Heavy) &&
              savedChoice.SequenceEqual(drain.Save()),
              "The drain rejects stale controls and preserves the original requested selection bytes.");
        requested.Load(drain.Save());
        Check(requested.Get(workshop) == ArmorChoice.Medium,
              "A restart outside the drain restores the original Medium selection.");
    }

    // Stage B1 (SHARED_STORAGE_DUAL_PATH.md): the MED2 schema 1 record is the legacy export and the
    // shadow layout, so it must re-save byte-equal through the rack-store seam for every shape.
    private static void LegacyCodecRoundTrip()
    {
        var empty = new MediumState().Save();
        var reloaded = new MediumState(); reloaded.Load(empty);
        Check(reloaded.Save().SequenceEqual(empty) && reloaded.Racks.Count == 0 && reloaded.Batches.Count == 0, "Empty MED2 round trip.");
        var random = new Random(20261127);
        for (int round = 0; round < 200; round++)
        {
            var state = new MediumState();
            int racks = round == 0 ? 10000 : random.Next(0, 40);
            for (int i = 0; i < racks; i++)
            {
                int slot = round == 0 ? i + 1 : random.Next(1, 100001);
                var rack = new RackSpace(slot, new ArmorerIdentity((uint)random.Next(1, int.MaxValue), (byte)random.Next(1, 9)), 0);
                state.Set(rack, round == 0 ? 50 : random.Next(1, 51));
            }
            int batches = random.Next(0, 30);
            for (int i = 0; i < batches; i++)
            {
                var phase = (BatchPhase)random.Next(1, 4);
                uint worker = (uint)random.Next(1, int.MaxValue);
                if (state.Batches.ContainsKey(worker)) continue;
                state.Batches.Add(worker, new MediumBatch { WorkerSlot = random.Next(1, 100001), WorkerGlobal = worker,
                    WorkshopSlot = random.Next(1, 100001), Workshop = new ArmorerIdentity((uint)random.Next(1, int.MaxValue), (byte)random.Next(1, 9)),
                    Phase = phase, Yield = random.Next(1, 11), Carried = phase == BatchPhase.Carrying ? random.Next(0, 101) : 0 });
            }
            byte[] legacy = state.Save();
            var copy = new MediumState(); copy.Load(legacy);
            Check(copy.Save().SequenceEqual(legacy), "MED2 schema 1 re-saves byte-equal (round " + round + ").");
            for (byte owner = 1; owner <= 8; owner++) Check(copy.Total(owner) == state.Total(owner), "Stock per owner survives the round trip.");
            Check(copy.Store.Total(1) == copy.Total(1) && ReferenceEquals(copy.Store, copy.PrivateStore), "Private path reads through the seam.");
            if (legacy.Length > 16)
            {
                var before = copy.Save(); var truncated = legacy.Take(legacy.Length - 1).ToArray();
                bool refused = false; try { copy.Load(truncated); } catch (Exception) { refused = true; }
                Check(refused && copy.Save().SequenceEqual(before), "A truncated record refuses without changing the loaded state.");
            }
        }
    }
    private static MediumState WorldState(int firstSlot, uint firstGlobal, byte owner)
    {
        var state = new MediumState();
        state.Set(new RackSpace(firstSlot, new ArmorerIdentity(firstGlobal, owner), 0), 4);
        state.Set(new RackSpace(firstSlot + 1, new ArmorerIdentity(firstGlobal + 1, owner), 0), 9);
        var phases = new[] { BatchPhase.Forging, BatchPhase.Ready, BatchPhase.Carrying };
        for (int i = 0; i < phases.Length; i++)
        {
            uint worker = firstGlobal + 200 + (uint)i;
            state.Batches.Add(worker, new MediumBatch
            {
                WorkerSlot = firstSlot + 20 + i, WorkerGlobal = worker,
                WorkshopSlot = firstSlot + 10 + i,
                Workshop = new ArmorerIdentity(firstGlobal + 100 + (uint)i, owner),
                Phase = phases[i], Yield = i + 1, Carried = phases[i] == BatchPhase.Carrying ? 7 : 0
            });
        }
        return state;
    }
    private static void WorldLoadReplacementChecks()
    {
        // These call the same boundary used by the registered archive callback,
        // rather than reproducing its clear/load policy in the fixture.
        var state = WorldState(1, 1000, 1);
        byte[] worldA = state.Save();
        byte[] worldB = WorldState(101, 2000, 2).Save();
        state.LoadReplacingWorld(worldB);
        Check(worldB.SequenceEqual(state.Save()) && state.Racks.Count == 2 && state.Batches.Count == 3 &&
            !state.Racks.ContainsKey(1) && !state.Racks.ContainsKey(2) &&
            !state.Batches.ContainsKey(1200) && !state.Batches.ContainsKey(1201) && !state.Batches.ContainsKey(1202),
            "Valid replacement preserves every world-B rack and batch phase without world-A identities.");

        state.Load(worldA);
        bool rejected = false;
        try { state.LoadReplacingWorld(worldB.Take(worldB.Length - 1).ToArray()); }
        catch (Exception ex) when (ex is IOException || ex is InvalidDataException) { rejected = true; }
        Check(rejected && state.Racks.Count == 0 && state.Batches.Count == 0,
            "Invalid world-B replacement clears prior-world racks and all batch phases before reporting failure.");

        state.Load(worldA);
        state.LoadReplacingWorld(worldB); // Incoming archive delivery at load Pre.
        Check(worldB.SequenceEqual(state.Save()), "Load Pre installs the complete incoming Medium record.");
        state.Clear(); // The existing registered unload callback.
        Check(state.Racks.Count == 0 && state.Batches.Count == 0, "Unload clears incoming and prior-world state.");
        state.LoadReplacingWorld(worldB); // Repeated incoming delivery at load Post.
        Check(worldB.SequenceEqual(state.Save()) && state.Racks.Count == 2 && state.Batches.Count == 3,
            "Load Post restores the complete world-B record exactly once after intervening unload.");

        foreach (byte[] absent in new[] { null, Array.Empty<byte>() })
        {
            state.Load(worldA); state.LoadReplacingWorld(absent);
            Check(state.Racks.Count == 0 && state.Batches.Count == 0,
                "Null or empty replacement retains the existing empty-world behavior.");
        }
    }

    // Controlled Dictionary comparer failure; no real OOM or native code.
    private sealed class FailingReadyComparer : IEqualityComparer<uint>
    {
        internal uint Target;
        internal int FailOnHash, TargetHashes;
        public bool Equals(uint x, uint y) => x == y;
        public int GetHashCode(uint value)
        {
            if (value == Target && ++TargetHashes == FailOnHash)
                throw new InvalidOperationException("Injected Ready batch-key insertion failure.");
            return value.GetHashCode();
        }
    }
    private static void ReadyAdoptionFailureChecks()
    {
        var comparer = new FailingReadyComparer { Target = 2000, FailOnHash = 2 };
        var state = new MediumState();
        // Only an owned managed fixture is changed. Production keeps its normal
        // uint comparer/readonly dictionary. Hash1 is ContainsKey; hash2 is Add.
        typeof(MediumState).GetField("Batches", BindingFlags.Instance | BindingFlags.NonPublic)
            .SetValue(state, new Dictionary<uint, MediumBatch>(comparer));
        var workshop = new ArmorerIdentity(501, 1);
        var batch = new MediumBatch { WorkerSlot = 10, WorkerGlobal = 1000, WorkshopSlot = 17,
            Workshop = workshop, Phase = BatchPhase.Ready, Yield = 2 };
        state.Batches.Add(1000, batch);
        byte[] before = state.Save(); bool rejected = false;
        try { state.AdoptReady(workshop, 20, 2000); }
        catch (InvalidOperationException ex) { rejected = ex.Message == "Injected Ready batch-key insertion failure."; }
        Check(rejected, "The controlled fault reached actual AdoptReady new-key insertion.");
        Check(before.SequenceEqual(state.Save()) && state.Batches.Count == 1 &&
            state.Batches.TryGetValue(1000, out var retained) && ReferenceEquals(retained, batch) &&
            batch.WorkerGlobal == 1000 && batch.WorkerSlot == 10,
            "Failed Ready adoption preserves the exact already-made batch, identity and saved state.");
        Check(state.AdoptReady(workshop, 20, 2000) == batch && state.Batches.Count == 1 &&
            !state.Batches.ContainsKey(1000) && ReferenceEquals(state.Batches[2000], batch) &&
            batch.WorkerGlobal == 2000 && batch.WorkerSlot == 20 && batch.Phase == BatchPhase.Ready,
            "A later replacement retries and adopts the same finished stock exactly once.");
    }

}
