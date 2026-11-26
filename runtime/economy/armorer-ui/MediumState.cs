using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineArmorerUI
{
    internal enum BatchPhase : byte { Forging = 1, Ready = 2, Carrying = 3 }
    // Unknown is not loss: unavailable managers, pointers and unclassified native
    // states must preserve custody until a later protected observation succeeds.
    internal enum MediumActorPresence : byte { Unknown, Present, Lost }
    internal sealed class MediumBatch
    {
        internal int WorkerSlot, WorkshopSlot, Yield;
        internal uint WorkerGlobal;
        internal ArmorerIdentity Workshop;
        internal BatchPhase Phase;
        internal int Carried;
        // Stable shared-cargo identity after pickup; zero for unproduced/finished local work.
        internal long CargoSequence;
    }
    internal sealed class MediumRack
    {
        internal int Slot, Count;
        internal ArmorerIdentity Identity;
    }
    internal readonly struct RackSpace
    {
        internal readonly int Slot, NativeCount;
        internal readonly ArmorerIdentity Identity;
        internal RackSpace(int slot, ArmorerIdentity id, int nativeCount)
        { Slot = slot; Identity = id; NativeCount = nativeCount; }
    }

    // All access, including save callbacks and UI trades, is serialized by EngineInterface.threadLock.
    // Slots are only lookup hints; global ID AND owner must still match before native access.
    internal sealed class MediumState
    {
        internal readonly Dictionary<uint, MediumBatch> Batches = new Dictionary<uint, MediumBatch>();
        internal readonly Dictionary<int, MediumRack> Racks = new Dictionary<int, MediumRack>();
        internal long LastCargoSequence;
        // Selects managed actor provenance only. A matching positive session does not
        // establish native-world readiness, identity, mutation authority or load success.
        internal static MediumState SelectForSession(long currentSession, long activeSession, MediumState active,
            long preparedSession, MediumState prepared)
        {
            if (currentSession <= 0) return null;
            if (active != null && activeSession == currentSession) return active;
            return preparedSession == currentSession ? prepared : null;
        }
        internal void Clear() { Batches.Clear(); Racks.Clear(); LastCargoSequence = 0; }
        internal void RemoveWorker(int slot)
        {
            foreach (uint id in Batches.Where(p => p.Value.WorkerSlot == slot && p.Value.Phase != BatchPhase.Ready).Select(p => p.Key).ToArray()) Batches.Remove(id);
        }
        internal MediumBatch AdoptReady(ArmorerIdentity workshop, int slot, uint global)
        {
            if (!workshop.Valid || slot <= 0 || global == 0 || Batches.ContainsKey(global)) return null;
            var batch = Batches.Values.FirstOrDefault(b => b.Phase == BatchPhase.Ready && b.Workshop.Equals(workshop));
            if (batch == null) return null;
            // Register first: an insertion failure must leave the already-made
            // stock at its original key and identity for a later replacement worker.
            uint priorGlobal = batch.WorkerGlobal;
            Batches.Add(global, batch);
            Batches.Remove(priorGlobal); batch.WorkerGlobal = global; batch.WorkerSlot = slot;
            return batch;
        }
        internal int Count(RackSpace rack) => Racks.TryGetValue(rack.Slot, out var row) && row.Identity.Equals(rack.Identity) ? row.Count : 0;
        internal int Free(RackSpace rack) => Math.Max(0, 50 - rack.NativeCount - Count(rack));
        internal int Total(byte owner) => Racks.Values.Where(r => r.Identity.Owner == owner).Sum(r => r.Count);
        internal void Set(RackSpace rack, int amount)
        {
            if (!rack.Identity.Valid || rack.Slot <= 0 || amount < 0 || amount > 50) throw new InvalidDataException("Invalid Medium rack.");
            if (amount == 0) Racks.Remove(rack.Slot);
            else Racks[rack.Slot] = new MediumRack { Slot = rack.Slot, Identity = rack.Identity, Count = amount };
        }
        internal bool Deposit(MediumBatch batch, RackSpace rack)
        {
            if (batch.Phase != BatchPhase.Carrying || batch.Carried <= 0 || batch.Workshop.Owner != rack.Identity.Owner || Free(rack) < 1) return false;
            Set(rack, Count(rack) + 1); batch.Carried--;
            return true;
        }
        internal bool Trade(byte owner, bool buy, int quantity, int price, ref int gold, IList<RackSpace> racks, out string message)
        {
            message = "";
            if (owner < 1 || owner > 8 || quantity < 1 || quantity > 100 || price < 1 || price > 10000 || gold < 0)
            { message = "Invalid trade."; return false; }
            long cost = (long)quantity * price;
            if (buy && gold < cost) { message = "Not enough gold."; return false; }
            if (!buy && (long)gold + cost > int.MaxValue) { message = "Gold limit reached."; return false; }
            var plan = new List<KeyValuePair<RackSpace, int>>();
            var seen = new HashSet<int>();
            int remaining = quantity;
            foreach (var rack in racks.OrderBy(r => r.Slot))
            {
                if (!rack.Identity.Valid || rack.Identity.Owner != owner || !seen.Add(rack.Slot)) continue;
                int available = buy ? Free(rack) : Count(rack);
                int amount = Math.Min(remaining, available);
                if (amount > 0) plan.Add(new KeyValuePair<RackSpace, int>(rack, amount));
                remaining -= amount; if (remaining == 0) break;
            }
            if (remaining != 0) { message = buy ? "Not enough Armory space." : "Not enough Medium armor."; return false; }
            foreach (var item in plan) Set(item.Key, Count(item.Key) + (buy ? item.Value : -item.Value));
            gold = (int)(buy ? gold - cost : gold + cost);
            message = (buy ? "Bought " : "Sold ") + quantity + " Medium armor.";
            return true;
        }
        internal bool Consume(byte owner, IList<RackSpace> racks)
        {
            if (owner < 1 || owner > 8) return false;
            foreach (var rack in racks.OrderBy(r => r.Slot))
                if (rack.Identity.Valid && rack.Identity.Owner == owner && Count(rack) > 0)
                { Set(rack, Count(rack) - 1); return true; }
            return false;
        }
        internal byte[] Save()
        {
            using (var stream = new MemoryStream()) using (var writer = new BinaryWriter(stream))
            {
                writer.Write(0x3244454D); writer.Write(1); writer.Write(Racks.Count);
                foreach (var r in Racks.Values.OrderBy(r => r.Slot))
                { writer.Write(r.Slot); WriteId(writer, r.Identity); writer.Write(r.Count); }
                writer.Write(Batches.Count);
                foreach (var b in Batches.Values.OrderBy(b => b.WorkerGlobal))
                {
                    writer.Write(b.WorkerSlot); writer.Write(b.WorkerGlobal); writer.Write(b.WorkshopSlot); WriteId(writer, b.Workshop);
                    writer.Write((byte)b.Phase); writer.Write(b.Yield); writer.Write(b.Carried);
                }
                return stream.ToArray();
            }
        }
        // Archive replacement clears the preceding world's stock even if the new
        // record is invalid. Callers hold the engine lock across both operations.
        // Load itself remains the failure-atomic parser for independent candidates.
        internal void LoadReplacingWorld(byte[] data)
        {
            Clear();
            Load(data);
        }
        internal void Load(byte[] data)
        {
            var next = new MediumState();
            if (data != null && data.Length != 0)
            using (var stream = new MemoryStream(data, false)) using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != 0x3244454D || reader.ReadInt32() != 1) throw new InvalidDataException("Unknown Medium economy save.");
                int count = ReadCount(reader);
                for (int i = 0; i < count; i++)
                {
                    int slot = reader.ReadInt32(); var id = ReadId(reader); int quantity = reader.ReadInt32();
                    if (slot < 1 || slot > 100000 || !id.Valid || quantity < 1 || quantity > 50 || next.Racks.ContainsKey(slot)) throw new InvalidDataException("Invalid saved Medium rack.");
                    next.Set(new RackSpace(slot, id, 0), quantity);
                }
                count = ReadCount(reader);
                for (int i = 0; i < count; i++)
                {
                    var b = new MediumBatch { WorkerSlot = reader.ReadInt32(), WorkerGlobal = reader.ReadUInt32(), WorkshopSlot = reader.ReadInt32(),
                        Workshop = ReadId(reader), Phase = (BatchPhase)reader.ReadByte(), Yield = reader.ReadInt32(), Carried = reader.ReadInt32() };
                    if (b.WorkerSlot < 1 || b.WorkerSlot > 100000 || b.WorkerGlobal == 0 || b.WorkshopSlot < 1 || b.WorkshopSlot > 100000 ||
                        !b.Workshop.Valid || b.Phase < BatchPhase.Forging || b.Phase > BatchPhase.Carrying || b.Yield < 1 || b.Yield > 10 ||
                        b.Carried < 0 || b.Carried > 100 || (b.Phase != BatchPhase.Carrying && b.Carried != 0) || next.Batches.ContainsKey(b.WorkerGlobal))
                        throw new InvalidDataException("Invalid saved Medium batch.");
                    next.Batches.Add(b.WorkerGlobal, b);
                }
                if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Medium save data.");
            }
            Clear(); foreach (var p in next.Racks) Racks.Add(p.Key, p.Value); foreach (var p in next.Batches) Batches.Add(p.Key, p.Value);
        }
        // Legacy MED2 is decoded into an independent object first. Racks remain in that
        // cold legacy object for the shared import plan; this new object owns actors only.
        // Ready.Yield is native bonus INPUT and must not become final cargo here.
        internal MediumState PrepareLegacyActors()
        {
            if (LastCargoSequence != 0 || Batches.Values.Any(b => b.CargoSequence != 0))
                throw new InvalidDataException("Only an untouched legacy actor state may be projected.");
            var result = new MediumState();
            foreach (MediumBatch batch in Batches.Values.OrderBy(b => b.WorkerGlobal))
            {
                if (batch.Phase == BatchPhase.Carrying && batch.Carried == 0) continue;
                var copy = CopyActor(batch);
                if (copy.Phase == BatchPhase.Carrying) copy.CargoSequence = ++result.LastCargoSequence;
                result.Batches.Add(copy.WorkerGlobal, copy);
            }
            return result;
        }

        // Called by the real economy under the engine monitor after the entire shared
        // storage cohort is ready. The owned probe supplies phase-specific custody;
        // the owned discard uses the exact shared cargo snapshot, never private stock.
        // A confirmed loss can make progress while another row remains unknown. Saves
        // and consumer activation remain blocked until every remaining row is present.
        internal bool ReconcileActors(Func<MediumBatch, MediumActorPresence> observe,
            Func<MediumBatch, bool> discard)
        {
            bool complete = true;
            foreach (MediumBatch batch in Batches.Values.ToArray())
            {
                MediumActorPresence presence = observe(batch);
                if (presence == MediumActorPresence.Present) continue;
                if (presence != MediumActorPresence.Lost) { complete = false; continue; }
                // A dead carrier's FINAL cargo is still framework-owned. Retain the
                // association on refusal; a later tick retries the same cargo identity.
                if (batch.Phase == BatchPhase.Carrying && (!discard(batch) || batch.Carried != 0))
                { complete = false; continue; }
                Batches.Remove(batch.WorkerGlobal);
            }
            return complete;
        }

        internal MediumState CloneActors()
        {
            var result = new MediumState { LastCargoSequence = LastCargoSequence };
            foreach (MediumBatch batch in Batches.Values)
                result.Batches.Add(batch.WorkerGlobal, CopyActor(batch));
            return result;
        }

        private static MediumBatch CopyActor(MediumBatch batch) => new MediumBatch {
            WorkerSlot = batch.WorkerSlot, WorkerGlobal = batch.WorkerGlobal,
            WorkshopSlot = batch.WorkshopSlot, Workshop = batch.Workshop,
            Phase = batch.Phase, Yield = batch.Yield, Carried = batch.Carried,
            CargoSequence = batch.CargoSequence
        };

        // Schema 2 is solely the consumer actor checkpoint. Shared physical allocations,
        // final cargo quantities and replay streams are saved by APIShared in its paired
        // protected record. MED2/schema1 Save/Load above remain the legacy decoder only.
        internal byte[] SaveActors()
        {
            if (Racks.Count != 0 || LastCargoSequence < 0 || Batches.Count > 10000)
                throw new InvalidDataException("Actor checkpoints must not contain a private stock ledger.");
            MediumBatch[] actors = Batches.Values
                .Where(b => b.Phase != BatchPhase.Carrying || b.Carried != 0)
                .OrderBy(b => b.WorkerGlobal).ToArray();
            var sequences = new HashSet<long>();
            foreach (MediumBatch batch in actors) ValidateActor(batch, LastCargoSequence, sequences);
            using (var stream = new MemoryStream()) using (var writer = new BinaryWriter(stream))
            {
                writer.Write(0x3244454D); writer.Write(2); writer.Write(LastCargoSequence); writer.Write(actors.Length);
                foreach (MediumBatch batch in actors)
                {
                    writer.Write(batch.WorkerSlot); writer.Write(batch.WorkerGlobal); writer.Write(batch.WorkshopSlot);
                    WriteId(writer, batch.Workshop); writer.Write((byte)batch.Phase);
                    writer.Write(batch.Yield); writer.Write(batch.Carried); writer.Write(batch.CargoSequence);
                }
                return stream.ToArray();
            }
        }

        // Failure-atomic cold decoder. No native world is inspected and no preceding
        // actor state is cleared on malformed/future/truncated input.
        internal void LoadActors(byte[] data)
        {
            if (data == null) throw new InvalidDataException("The actor checkpoint is missing.");
            var next = new MediumState();
            using (var stream = new MemoryStream(data, false)) using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != 0x3244454D || reader.ReadInt32() != 2)
                    throw new InvalidDataException("Unknown Medium actor checkpoint.");
                next.LastCargoSequence = reader.ReadInt64();
                if (next.LastCargoSequence < 0) throw new InvalidDataException("Invalid cargo creation high-watermark.");
                int count = ReadCount(reader);
                var sequences = new HashSet<long>();
                for (int i = 0; i < count; i++)
                {
                    var batch = new MediumBatch { WorkerSlot = reader.ReadInt32(), WorkerGlobal = reader.ReadUInt32(),
                        WorkshopSlot = reader.ReadInt32(), Workshop = ReadId(reader), Phase = (BatchPhase)reader.ReadByte(),
                        Yield = reader.ReadInt32(), Carried = reader.ReadInt32(), CargoSequence = reader.ReadInt64() };
                    ValidateActor(batch, next.LastCargoSequence, sequences);
                    if (next.Batches.ContainsKey(batch.WorkerGlobal)) throw new InvalidDataException("Duplicate Medium worker.");
                    next.Batches.Add(batch.WorkerGlobal, batch);
                }
                if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Medium actor bytes.");
            }
            Clear(); LastCargoSequence = next.LastCargoSequence;
            foreach (var row in next.Batches) Batches.Add(row.Key, row.Value);
        }

        private static void ValidateActor(MediumBatch batch, long last, HashSet<long> sequences)
        {
            if (batch == null || batch.WorkerSlot < 1 || batch.WorkerSlot > 100000 || batch.WorkerGlobal == 0 ||
                batch.WorkshopSlot < 1 || batch.WorkshopSlot > 100000 || !batch.Workshop.Valid ||
                batch.Phase < BatchPhase.Forging || batch.Phase > BatchPhase.Carrying || batch.Yield < 1 || batch.Yield > 10 ||
                (batch.Phase == BatchPhase.Carrying
                    ? batch.Carried < 1 || batch.Carried > 100 || batch.CargoSequence <= 0 || batch.CargoSequence > last || !sequences.Add(batch.CargoSequence)
                    : batch.Carried != 0 || batch.CargoSequence != 0))
                throw new InvalidDataException("Invalid Medium actor/cargo association.");
        }

        private static int ReadCount(BinaryReader r) { int n = r.ReadInt32(); if (n < 0 || n > 10000) throw new InvalidDataException("Medium save count out of bounds."); return n; }
        private static void WriteId(BinaryWriter w, ArmorerIdentity id) { w.Write(id.Global); w.Write(id.Owner); }
        private static ArmorerIdentity ReadId(BinaryReader r) => new ArmorerIdentity(r.ReadUInt32(), r.ReadByte());
    }
}
