using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineArmorerUI
{
    internal enum BatchPhase : byte { Forging = 1, Ready = 2, Carrying = 3 }
    internal sealed class MediumBatch
    {
        internal int WorkerSlot, WorkshopSlot, Yield;
        internal uint WorkerGlobal;
        internal ArmorerIdentity Workshop;
        internal BatchPhase Phase;
        internal int Carried;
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

    // Where finished Medium suits are counted (SHARED_STORAGE_DUAL_PATH.md, stages B1/B2b). The private
    // store is the 0.2.5 rack dictionary saved in MED2; the shared store (MediumSharedStore) maps the
    // same calls to APIShared NativeStorage. Batches (actor progress) never move into a store.
    internal interface IMediumRackStore
    {
        int Count(RackSpace rack);
        // Pooled Armory space left for one more Medium suit in this exact rack.
        int Free(RackSpace rack);
        void Set(RackSpace rack, int amount);
        int Total(byte owner);
        // One rack, no gold: a production deposit (+1) or a recruitment debit (-1).
        bool TryChange(RackSpace rack, int delta);
        // A planned market lot over several racks of one player. The shared store applies goldDelta in the
        // same atomic call; the private store applies only the racks and the caller writes gold (0.2.5).
        bool TryExchange(byte owner, IList<KeyValuePair<RackSpace, int>> plan, int goldDelta, out string reason);
    }
    internal sealed class PrivateRackStore : IMediumRackStore
    {
        internal readonly Dictionary<int, MediumRack> Racks = new Dictionary<int, MediumRack>();
        public int Count(RackSpace rack) => Racks.TryGetValue(rack.Slot, out var row) && row.Identity.Equals(rack.Identity) ? row.Count : 0;
        public int Free(RackSpace rack) => Math.Max(0, 50 - rack.NativeCount - Count(rack));
        public int Total(byte owner) => Racks.Values.Where(r => r.Identity.Owner == owner).Sum(r => r.Count);
        public void Set(RackSpace rack, int amount)
        {
            if (!rack.Identity.Valid || rack.Slot <= 0 || amount < 0 || amount > 50) throw new InvalidDataException("Invalid Medium rack.");
            if (amount == 0) Racks.Remove(rack.Slot);
            else Racks[rack.Slot] = new MediumRack { Slot = rack.Slot, Identity = rack.Identity, Count = amount };
        }
        public bool TryChange(RackSpace rack, int delta) { Set(rack, Count(rack) + delta); return true; }
        public bool TryExchange(byte owner, IList<KeyValuePair<RackSpace, int>> plan, int goldDelta, out string reason)
        {
            foreach (var item in plan) Set(item.Key, Count(item.Key) + item.Value);
            reason = ""; return true;
        }
    }

    // All access, including save callbacks and UI trades, is serialized by EngineInterface.threadLock.
    // Slots are only lookup hints; global ID AND owner must still match before native access.
    internal sealed class MediumState
    {
        internal readonly Dictionary<uint, MediumBatch> Batches = new Dictionary<uint, MediumBatch>();
        internal readonly PrivateRackStore PrivateStore = new PrivateRackStore();
        // The private rack rows (MED2 schema 1 payload); every stock read and write goes through Store.
        internal Dictionary<int, MediumRack> Racks => PrivateStore.Racks;
        private IMediumRackStore store;
        internal IMediumRackStore Store => store ?? PrivateStore;
        // Shared mode only (fixed per process): stock reads and writes go to APIShared; Racks stays empty.
        internal void UseStore(IMediumRackStore shared) { store = shared; }
        internal void Clear() { Batches.Clear(); Racks.Clear(); }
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
        internal int Count(RackSpace rack) => Store.Count(rack);
        internal int Free(RackSpace rack) => Store.Free(rack);
        internal int Total(byte owner) => Store.Total(owner);
        internal void Set(RackSpace rack, int amount) => Store.Set(rack, amount);
        internal bool Deposit(MediumBatch batch, RackSpace rack)
        {
            if (batch.Phase != BatchPhase.Carrying || batch.Carried <= 0 || batch.Workshop.Owner != rack.Identity.Owner || Free(rack) < 1) return false;
            if (!Store.TryChange(rack, 1)) return false;
            batch.Carried--;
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
            if (!buy) for (int i = 0; i < plan.Count; i++) plan[i] = new KeyValuePair<RackSpace, int>(plan[i].Key, -plan[i].Value);
            if (!Store.TryExchange(owner, plan, (int)(buy ? -cost : cost), out string refused)) { message = refused; return false; }
            gold = (int)(buy ? gold - cost : gold + cost);
            message = (buy ? "Bought " : "Sold ") + quantity + " Medium armor.";
            return true;
        }
        internal bool Consume(byte owner, IList<RackSpace> racks)
        {
            if (owner < 1 || owner > 8) return false;
            foreach (var rack in racks.OrderBy(r => r.Slot))
                if (rack.Identity.Valid && rack.Identity.Owner == owner && Count(rack) > 0 && Store.TryChange(rack, -1))
                    return true;
            return false;
        }
        internal const int Magic = 0x3244454D, LegacySchema = 1, SharedSchema = 2;
        internal const byte SharedOwnerMarker = 1;
        internal byte[] Save() => Write(LegacySchema, Racks.Values);
        // Schema 2 (SHARED_STORAGE_DUAL_PATH.md): the world's rack stock lives in APIShared NativeStorage;
        // this record keeps the batches plus a shadow of those racks in the schema 1 layout, so a process
        // without the shared store can restore them exactly (LegacyFromShared).
        internal byte[] SaveShared(IEnumerable<MediumRack> shadowRacks) => Write(SharedSchema, shadowRacks);
        private byte[] Write(int schema, IEnumerable<MediumRack> racks)
        {
            var rows = racks.OrderBy(r => r.Slot).ToArray();
            using (var stream = new MemoryStream()) using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic); writer.Write(schema);
                if (schema == SharedSchema) writer.Write(SharedOwnerMarker);
                writer.Write(rows.Length);
                foreach (var r in rows)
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
        internal enum RecordKind { None, Legacy, Shared, Unknown }
        internal static RecordKind Peek(byte[] data)
        {
            if (data == null || data.Length == 0) return RecordKind.None;
            if (data.Length < 8 || BitConverter.ToInt32(data, 0) != Magic) return RecordKind.Unknown;
            int schema = BitConverter.ToInt32(data, 4);
            return schema == LegacySchema ? RecordKind.Legacy : schema == SharedSchema ? RecordKind.Shared : RecordKind.Unknown;
        }
        // The exact schema 1 record a private process restores from a schema 2 record: same racks, same
        // batches, same byte layout. Throws (no partial result) on any malformed input.
        internal static byte[] LegacyFromShared(byte[] shared)
        {
            var state = new MediumState();
            state.LoadAny(shared, out var shadow, out var kind);
            if (kind != RecordKind.Shared) throw new InvalidDataException("Not a shared Medium record.");
            return state.Write(LegacySchema, shadow);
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
            if (Peek(data) == RecordKind.Shared) throw new InvalidDataException("Shared Medium record needs the shared store or LegacyFromShared.");
            LoadAny(data, out _, out _);
        }
        // Parses schema 1 or 2. Schema 1 racks go into the private store; schema 2 racks are returned as
        // the shadow and the private store is left empty. Failure-atomic: nothing changes on a throw.
        internal void LoadAny(byte[] data, out List<MediumRack> shadow, out RecordKind kind)
        {
            var next = new MediumState();
            shadow = new List<MediumRack>();
            kind = Peek(data);
            if (kind == RecordKind.Unknown) throw new InvalidDataException("Unknown Medium economy save.");
            if (data != null && data.Length != 0)
            using (var stream = new MemoryStream(data, false)) using (var reader = new BinaryReader(stream))
            {
                reader.ReadInt32(); reader.ReadInt32();
                if (kind == RecordKind.Shared && reader.ReadByte() != SharedOwnerMarker) throw new InvalidDataException("Unknown Medium storage owner.");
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
            if (kind == RecordKind.Shared) { shadow.AddRange(next.Racks.Values.OrderBy(r => r.Slot)); next.Racks.Clear(); }
            Clear(); foreach (var p in next.Racks) Racks.Add(p.Key, p.Value); foreach (var p in next.Batches) Batches.Add(p.Key, p.Value);
        }
        private static int ReadCount(BinaryReader r) { int n = r.ReadInt32(); if (n < 0 || n > 10000) throw new InvalidDataException("Medium save count out of bounds."); return n; }
        private static void WriteId(BinaryWriter w, ArmorerIdentity id) { w.Write(id.Global); w.Write(id.Owner); }
        private static ArmorerIdentity ReadId(BinaryReader r) => new ArmorerIdentity(r.ReadUInt32(), r.ReadByte());
    }
}
