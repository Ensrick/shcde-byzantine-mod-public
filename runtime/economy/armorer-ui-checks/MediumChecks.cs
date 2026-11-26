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
        PendingActorLossChecks();
        WorldLoadReplacementChecks();
        SharedActorProjectionChecks();
        SharedActorCodecChecks();
        SharedActorSessionSelectionChecks();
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
        Console.WriteLine($"Medium economy checks passed: {checks}. Native hooks and rendered UI still require in-game validation.");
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


    // These extend the actual pure MediumState codec/projection linked by this
    // maintained project. They do not emulate APIShared import, native workers,
    // capacity, versioned callbacks or the game's yield calculation.
    private static MediumState LegacyActorsAndRacks()
    {
        var state = WorldState(1, 1000, 1);
        state.Batches.Add(1100, new MediumBatch { WorkerSlot = 80, WorkerGlobal = 1100,
            WorkshopSlot = 81, Workshop = new ArmorerIdentity(801, 1),
            Phase = BatchPhase.Carrying, Yield = 2, Carried = 5 });
        state.Batches.Add(1300, new MediumBatch { WorkerSlot = 90, WorkerGlobal = 1300,
            WorkshopSlot = 91, Workshop = new ArmorerIdentity(901, 1),
            Phase = BatchPhase.Carrying, Yield = 2, Carried = 0 });
        return state;
    }

    private static void SharedActorProjectionChecks()
    {
        var legacy = LegacyActorsAndRacks();
        byte[] before = legacy.Save();
        MediumBatch forging = legacy.Batches[1200], ready = legacy.Batches[1201], carried = legacy.Batches[1202];
        var actors = legacy.PrepareLegacyActors();
        Check(before.SequenceEqual(legacy.Save()) && legacy.Racks.Count == 2 && legacy.Total(1) == 13 &&
            legacy.Batches.Count == 5 && ReferenceEquals(legacy.Batches[1201], ready),
            "Cold migration projection preserves every original legacy rack, actor and byte.");
        Check(!ReferenceEquals(actors, legacy) && actors.Racks.Count == 0 && actors.Total(1) == 0 && actors.Batches.Count == 4,
            "Actor replacement excludes physical stock and exhausted carrying without making unfinished cargo spendable.");
        Check(!ReferenceEquals(actors.Batches[1200], forging) && !ReferenceEquals(actors.Batches[1201], ready) &&
            !ReferenceEquals(actors.Batches[1202], carried),
            "Migration preallocates independent batch objects rather than reusing mutable legacy actors.");
        Check(actors.Batches[1200].Phase == BatchPhase.Forging && actors.Batches[1200].CargoSequence == 0 &&
            actors.Batches[1201].Phase == BatchPhase.Ready && actors.Batches[1201].Yield == 2 &&
            actors.Batches[1201].Carried == 0 && actors.Batches[1201].CargoSequence == 0,
            "Forging and Ready retain private progress/base yield and create no final cargo identity.");
        Check(actors.Batches[1100].CargoSequence == 1 && actors.Batches[1202].CargoSequence == 2 &&
            actors.LastCargoSequence == 2 && actors.Batches[1202].Carried == 7 && actors.Batches[1202].Yield == 3,
            "Only observed final Carrying quantities receive deterministic increasing identities by worker GlobalId.");
        var repeated = legacy.PrepareLegacyActors();
        Check(actors.SaveActors().SequenceEqual(repeated.SaveActors()),
            "Repeated cold projection of the unchanged original produces the same actor/cargo association bytes.");
        actors.Batches[1201].Yield = 9; actors.Batches[1202].Carried = 1;
        Check(before.SequenceEqual(legacy.Save()) && ready.Yield == 2 && carried.Carried == 7,
            "Changing the prepared replacement cannot mutate the retained original legacy authority.");

        actors = legacy.PrepareLegacyActors();
        var waiting = actors.Batches[1201];
        actors.RemoveWorker(waiting.WorkerSlot);
        Check(ReferenceEquals(waiting, actors.Batches[1201]),
            "Uncollected Ready actor survives worker deletion after migration projection.");
        Check(actors.AdoptReady(new ArmorerIdentity(waiting.Workshop.Global, 2), 88, 8800) == null,
            "Enemy worker cannot adopt projected Ready progress.");
        Check(actors.AdoptReady(waiting.Workshop, 88, 8800) == waiting && waiting.Yield == 2 &&
            waiting.CargoSequence == 0 && actors.LastCargoSequence == 2,
            "Replacement worker adopts the same base-yield Ready batch without allocating final cargo.");
        actors.RemoveWorker(actors.Batches[1202].WorkerSlot);
        Check(!actors.Batches.ContainsKey(1202) && actors.LastCargoSequence == 2 && actors.Total(1) == 0,
            "Removing a carrier removes its private association without reusing cargo identities or crediting physical stock.");
    }

    private static void PendingActorLossChecks()
    {
        // Executes the actual consumer state loss code. The only doubles are
        // protected native presence reads and APIShared's atomic cargo discard.
        // These checks do not execute MediumSharedStore/lifecycle or native buffers.
        var state = LegacyActorsAndRacks().PrepareLegacyActors();
        MediumBatch carrier = state.Batches[1202];
        byte[] original = state.SaveActors();
        long highWater = state.LastCargoSequence;
        int discards = 0;
        Func<MediumBatch, MediumActorPresence> present = batch => MediumActorPresence.Present;
        Check(state.ReconcileActors(present, batch => { discards++; return false; }) && discards == 0 &&
            original.SequenceEqual(state.SaveActors()),
            "A fully present mixed actor set preserves Ready base, final cargo, stock authority and high-watermark.");
        Check(!state.ReconcileActors(batch => MediumActorPresence.Unknown, batch => { discards++; return true; }) &&
            discards == 0 && original.SequenceEqual(state.SaveActors()),
            "Unavailable native observations never become loss or shared cargo discard.");
        Func<MediumBatch, MediumActorPresence> deadCarrier = batch => ReferenceEquals(batch, carrier)
            ? MediumActorPresence.Lost : MediumActorPresence.Present;
        Check(!state.ReconcileActors(deadCarrier, batch => { discards++; return false; }) && discards == 1 &&
            ReferenceEquals(state.Batches[1202], carrier) && carrier.Carried == 7 && carrier.CargoSequence == 2 &&
            original.SequenceEqual(state.SaveActors()),
            "A confirmed dead carrier waits with the same FINAL cargo association while shared discard refuses.");
        Check(!state.ReconcileActors(deadCarrier, batch => { discards++; return true; }) && discards == 2 &&
            ReferenceEquals(state.Batches[1202], carrier) && carrier.Carried == 7,
            "A nominal success without exhausted cargo cannot remove the carrier association.");
        Check(state.ReconcileActors(deadCarrier, batch => { discards++; batch.Carried = 0; return true; }) &&
            discards == 3 && !state.Batches.ContainsKey(1202) && state.LastCargoSequence == highWater && state.Total(1) == 0,
            "Verified shared discard retires exactly the dead carrier without physical credit or sequence reuse.");
        Check(state.ReconcileActors(present, batch => { discards++; return true; }) && discards == 3,
            "A later activation attempt does not discard the retired cargo twice.");
        MediumBatch ready = state.Batches[1201];
        Check(ready.Phase == BatchPhase.Ready && ready.Yield == 2 && ready.CargoSequence == 0 &&
            state.ReconcileActors(present, batch => { discards++; return false; }) && ReferenceEquals(state.Batches[1201], ready),
            "Live workshop Ready custody survives an absent worker without becoming final cargo.");
        Check(state.ReconcileActors(batch => ReferenceEquals(batch, ready) ? MediumActorPresence.Lost : MediumActorPresence.Present,
            batch => { discards++; return false; }) && !state.Batches.ContainsKey(1201) && discards == 3,
            "Confirmed lost Ready workshop retires local product without touching another carrier's final cargo.");
        MediumBatch forging = state.Batches[1200];
        Check(state.ReconcileActors(batch => ReferenceEquals(batch, forging) ? MediumActorPresence.Lost : MediumActorPresence.Present,
            batch => { discards++; return false; }) && !state.Batches.ContainsKey(1200) && discards == 3 &&
            state.Batches[1100].Carried == 5 && state.LastCargoSequence == highWater,
            "Confirmed lost Forging custody retires already-paid unfinished progress without refund or a cargo operation.");
        Check(ReadActors(state.SaveActors()).Batches.Count == 1,
            "The reconciled actor-only checkpoint keeps only the surviving shared final cargo association.");
    }

    private static MediumState ReadActors(byte[] bytes)
    {
        var state = new MediumState(); state.LoadActors(bytes); return state;
    }

    private static void RejectActorLoad(MediumState state, byte[] bad, byte[] before, string name)
    {
        bool rejected = false;
        try { state.LoadActors(bad); }
        catch (Exception error) when (error is IOException || error is InvalidDataException) { rejected = true; }
        Check(rejected && before.SequenceEqual(state.SaveActors()), name);
    }

    private static void RejectActorSave(MediumState state, string name)
    {
        bool rejected = false;
        try { state.SaveActors(); }
        catch (Exception error) when (error is IOException || error is InvalidDataException) { rejected = true; }
        Check(rejected, name);
    }

    private static void SharedActorCodecChecks()
    {
        var projected = LegacyActorsAndRacks().PrepareLegacyActors();
        byte[] bytes = projected.SaveActors();
        var restored = ReadActors(bytes);
        Check(bytes.SequenceEqual(restored.SaveActors()) && restored.Racks.Count == 0 && restored.Total(1) == 0 &&
            restored.LastCargoSequence == 2 && restored.Batches.Count == 4,
            "Actor-only codec canonically roundtrips progress and cargo associations without a second physical ledger.");
        Check(restored.Batches[1201].Yield == 2 && restored.Batches[1201].CargoSequence == 0 &&
            restored.Batches[1202].Carried == 7 && restored.Batches[1202].CargoSequence == 2,
            "Actor codec distinguishes base Ready yield from final carried quantity and shared cargo identity.");
        for (int length = 1; length < bytes.Length; length++)
            RejectActorLoad(restored, bytes.Take(length).ToArray(), bytes,
                "Every nonempty truncated actor record refuses without changing the existing actor replacement.");
        RejectActorLoad(restored, bytes.Concat(new byte[] { 1 }).ToArray(), bytes,
            "Actor codec refuses trailing bytes atomically.");
        var wrongSignature = (byte[])bytes.Clone(); wrongSignature[0] ^= 1;
        RejectActorLoad(restored, wrongSignature, bytes, "Actor codec refuses a foreign signature atomically.");
        // Signature/schema are the stable codec header; no row offsets or private layout are prescribed.
        var future = (byte[])bytes.Clone(); Array.Copy(BitConverter.GetBytes(3), 0, future, 4, 4);
        RejectActorLoad(restored, future, bytes, "Unknown future actor schema refuses atomically.");

        var invalid = ReadActors(bytes); invalid.Set(new RackSpace(99, new ArmorerIdentity(999, 1), 0), 1);
        RejectActorSave(invalid, "Actor checkpoint refuses a second private physical stock ledger.");
        invalid = ReadActors(bytes); invalid.LastCargoSequence = -1;
        RejectActorSave(invalid, "Negative actor cargo high-watermark cannot be captured.");
        invalid = ReadActors(bytes); invalid.LastCargoSequence = 1;
        RejectActorSave(invalid, "Actor high-watermark cannot fall below an active final cargo identity.");
        invalid = ReadActors(bytes); invalid.Batches[1202].CargoSequence = 0;
        RejectActorSave(invalid, "Positive Carrying quantity requires a positive final cargo identity.");
        invalid = ReadActors(bytes); invalid.Batches[1201].CargoSequence = 1;
        RejectActorSave(invalid, "Ready base yield cannot acquire a final cargo identity before pickup.");
        invalid = ReadActors(bytes); invalid.Batches[1202].CargoSequence = invalid.Batches[1100].CargoSequence;
        RejectActorSave(invalid, "Two live actors cannot claim the same shared final cargo identity.");

        var exhausted = ReadActors(bytes); exhausted.LastCargoSequence = long.MaxValue;
        var exhaustedLoaded = ReadActors(exhausted.SaveActors());
        Check(exhaustedLoaded.LastCargoSequence == long.MaxValue && exhaustedLoaded.Batches[1202].Carried == 7,
            "An exhausted creation stream remains loadable/saveable without wrapping or discarding existing cargo.");
        var delivered = ReadActors(bytes); delivered.Batches[1202].Carried = 0;
        var deliveredLoaded = ReadActors(delivered.SaveActors());
        Check(!deliveredLoaded.Batches.ContainsKey(1202) && deliveredLoaded.LastCargoSequence == 2 &&
            deliveredLoaded.Batches[1100].CargoSequence == 1,
            "Finished zero-Carrying association is omitted while its creation high-watermark remains reserved.");
    }


    // This tests managed actor-origin selection, never native-world authority.
    private static void SharedActorSessionSelectionChecks()
    {
        var retained = LegacyActorsAndRacks().PrepareLegacyActors();
        var replacement = LegacyActorsAndRacks().PrepareLegacyActors();
        replacement.Batches[1202].Carried = 4;
        Check(MediumState.SelectForSession(202, 201, retained, 0, null) == null &&
            retained.Batches.ContainsKey(1202),
            "A reused global ID in retained old actors cannot claim an unrelated current session.");
        Check(MediumState.SelectForSession(202, 201, retained, 203, replacement) == null,
            "Neither an old active state nor another prepared session can claim the current session.");
        Check(ReferenceEquals(MediumState.SelectForSession(202, 201, retained, 202, replacement), replacement),
            "A matching prepared session selects its replacement rather than retained old actors.");
        Check(ReferenceEquals(MediumState.SelectForSession(202, 202, retained, 202, replacement), retained),
            "An exact active session has precedence over a prepared candidate for the same session.");
        Check(ReferenceEquals(MediumState.SelectForSession(202, 202, retained, 203, replacement), retained),
            "The exact active actor origin remains selected when a different session is prepared.");
        foreach (long current in new[] { 0L, -1L })
            Check(MediumState.SelectForSession(current, current, retained, current, replacement) == null,
                "Zero or negative current sessions cannot authorize a managed actor origin.");
        Check(MediumState.SelectForSession(202, 202, null, 202, null) == null &&
            MediumState.SelectForSession(202, 201, retained, 202, null) == null,
            "Matching session numbers without an actor state do not manufacture an origin.");
        Check(ReferenceEquals(MediumState.SelectForSession(202, 202, null, 202, replacement), replacement),
            "A valid matching prepared actor origin remains usable when active actors are absent.");
        Check(retained.Batches[1202].Carried == 7 && replacement.Batches[1202].Carried == 4,
            "Managed actor-origin selection does not modify either source actor state.");
    }


}
