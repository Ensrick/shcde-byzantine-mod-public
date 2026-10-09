using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineOrdnance
{
    public enum SupplyKind : byte { Javelins = 1, Fuel = 2 }
    public readonly struct Soldier
    {
        public readonly uint Global;
        public readonly int Owner;
        public readonly SupplyKind Kind;
        public readonly bool Verified;
        public Soldier(uint global, int owner, SupplyKind kind, bool verified)
        { Global = global; Owner = owner; Kind = kind; Verified = verified; }
        public bool Trusted => Verified && Global > 0 && Owner >= 1 && Owner <= 8 &&
            (Kind == SupplyKind.Javelins || Kind == SupplyKind.Fuel);
    }
    public readonly struct Arsenal
    {
        public readonly uint Global;
        public readonly int Owner;
        public readonly bool Verified, Arrived;
        public Arsenal(uint global, int owner, bool verified, bool arrived)
        { Global = global; Owner = owner; Verified = verified; Arrived = arrived; }
    }
    public readonly struct StockView
    {
        public readonly int Count, Capacity;
        public readonly bool Hold;
        public bool MayRelease => Count > 0 && !Hold;
        public StockView(int count, int capacity, bool hold) { Count = count; Capacity = capacity; Hold = hold; }
    }
    /// <summary>Exact global identities, finite supplies, paid refill transactions and persistence.
    /// Engine adapters must prove identity/arrival; this core never infers them from a slot or distance alone.</summary>
    public sealed class SupplyLedger
    {
        private sealed class State
        {
            internal int Owner, Count;
            internal SupplyKind Kind;
            internal bool Hold;
            internal long LastFuelRelease = -1;
        }
        private readonly Dictionary<uint, State> units = new Dictionary<uint, State>();
        private readonly HashSet<uint> depots = new HashSet<uint>();
        private readonly Dictionary<uint, uint> projectiles = new Dictionary<uint, uint>();
        private readonly HashSet<uint> paying = new HashSet<uint>();
        public bool Reconciling { get; private set; }
        public int FuelCapacity { get; }
        public const int MaxEntries = 100000;
        public SupplyLedger(int fuelCapacity = 6)
        {
            if (fuelCapacity < 1 || fuelCapacity > 32) throw new ArgumentOutOfRangeException(nameof(fuelCapacity));
            FuelCapacity = fuelCapacity;
        }
        public int Capacity(SupplyKind kind) => kind == SupplyKind.Javelins ? 3 : FuelCapacity;
        public bool TagDepot(uint global) => global > 0 && depots.Count < MaxEntries && depots.Add(global);
        public bool IsDepot(uint global) => !Reconciling && global > 0 && depots.Contains(global);
        public IEnumerable<uint> DepotGlobals => depots.ToArray();
        public bool Observe(Soldier soldier)
        {
            if (Reconciling || !soldier.Trusted) return false;
            if (units.TryGetValue(soldier.Global, out State state))
            {
                // Ownership or kind changes discard inventory; no captured/recycled identity inherits ammo.
                if (state.Owner == soldier.Owner && state.Kind == soldier.Kind) return true;
                units.Remove(soldier.Global);
            }
            if (units.Count >= MaxEntries) return false;
            units.Add(soldier.Global, new State { Owner = soldier.Owner, Kind = soldier.Kind });
            return true;
        }
        private bool StateFor(Soldier soldier, out State state)
        {
            state = null;
            return !Reconciling && soldier.Trusted && units.TryGetValue(soldier.Global, out state) &&
                state.Owner == soldier.Owner && state.Kind == soldier.Kind;
        }
        public bool Read(Soldier soldier, out StockView view)
        {
            view = default;
            if (!StateFor(soldier, out State state)) return false;
            view = new StockView(state.Count, Capacity(state.Kind), state.Hold); return true;
        }
        public bool Hold(Soldier soldier, bool hold)
        { if (!StateFor(soldier, out State state)) return false; state.Hold = hold; return true; }
        public bool Refill(Soldier soldier, Arsenal depot, Func<bool> payFuel)
        {
            if (!StateFor(soldier, out State state) || !depot.Verified || !depot.Arrived ||
                !IsDepot(depot.Global) || depot.Owner != soldier.Owner || paying.Contains(soldier.Global)) return false;
            if (state.Count == Capacity(state.Kind)) return true;
            paying.Add(soldier.Global);
            try
            {
                if (state.Kind == SupplyKind.Fuel && (payFuel == null || !payFuel())) return false;
                // Reentrant save/reset/capture during payment must never grant supplies to another state.
                if (!StateFor(soldier, out State now) || !ReferenceEquals(now, state) || !IsDepot(depot.Global)) return false;
                state.Count = Capacity(state.Kind); return true;
            }
            finally { paying.Remove(soldier.Global); }
        }
        public bool CommitJavelin(Soldier soldier, uint capturedSourceGlobal, uint projectileGlobal, bool verifiedSpawn)
        {
            if (soldier.Kind != SupplyKind.Javelins || capturedSourceGlobal != soldier.Global ||
                projectileGlobal == 0 || !verifiedSpawn || !StateFor(soldier, out State state)) return false;
            if (projectiles.TryGetValue(projectileGlobal, out uint shooter)) return shooter == soldier.Global;
            if (state.Count == 0 || state.Hold || projectiles.Count >= MaxEntries) return false;
            projectiles.Add(projectileGlobal, soldier.Global); state.Count--; return true;
        }
        public void DeleteProjectile(uint global) { projectiles.Remove(global); }
        /// <summary>Called by the stream backend at an accepted release, NOT by the cancelled grenade event.</summary>
        public bool CommitFuel(Soldier soldier, long sequence)
        {
            if (soldier.Kind != SupplyKind.Fuel || sequence < 0 || !StateFor(soldier, out State state)) return false;
            if (sequence == state.LastFuelRelease) return true;
            if (sequence < state.LastFuelRelease || state.Count == 0 || state.Hold) return false;
            state.Count--; state.LastFuelRelease = sequence; return true;
        }
        public void RefundRejectedFuel(Soldier soldier, long sequence)
        {
            if (StateFor(soldier, out State state) && state.Kind == SupplyKind.Fuel && state.LastFuelRelease == sequence)
            { state.Count = Math.Min(FuelCapacity, state.Count + 1); state.LastFuelRelease = sequence - 1; }
        }
        public void Reconcile(IEnumerable<Soldier> live, IEnumerable<uint> liveDepots, IEnumerable<uint> liveProjectiles)
        {
            bool loaded = Reconciling;
            var verified = live.Where(s => s.Trusted).ToDictionary(s => s.Global);
            foreach (uint global in units.Keys.ToArray())
                if (!verified.TryGetValue(global, out Soldier s) || units[global].Owner != s.Owner || units[global].Kind != s.Kind) units.Remove(global);
            depots.IntersectWith(liveDepots.Where(g => g > 0));
            var flying = new HashSet<uint>(liveProjectiles);
            foreach (uint global in projectiles.Keys.ToArray()) if (!flying.Contains(global)) projectiles.Remove(global);
            Reconciling = false;
            // A load ends interrupted flame bursts without refund/replay. The new adapter release clock starts afresh.
            if (loaded) foreach (State state in units.Values) state.LastFuelRelease = -1;
            foreach (Soldier s in verified.Values) Observe(s);
        }
        public void Clear() { units.Clear(); depots.Clear(); projectiles.Clear(); paying.Clear(); Reconciling = false; }
        public byte[] Save()
        {
            using (var stream = new MemoryStream()) using (var w = new BinaryWriter(stream))
            {
                w.Write(0x41535A42); w.Write(1); w.Write(FuelCapacity);
                w.Write(depots.Count); foreach (uint g in depots.OrderBy(g => g)) w.Write(g);
                w.Write(units.Count);
                foreach (var entry in units.OrderBy(e => e.Key))
                { w.Write(entry.Key); w.Write(entry.Value.Owner); w.Write((byte)entry.Value.Kind); w.Write(entry.Value.Count); w.Write(entry.Value.Hold); w.Write(entry.Value.LastFuelRelease); }
                w.Write(projectiles.Count); foreach (var e in projectiles.OrderBy(e => e.Key)) { w.Write(e.Key); w.Write(e.Value); }
                w.Flush(); return stream.ToArray();
            }
        }
        public void Load(byte[] payload)
        {
            var loaded = new SupplyLedger(FuelCapacity);
            try
            {
                using (var stream = new MemoryStream(payload, false)) using (var r = new BinaryReader(stream))
                {
                    if (r.ReadInt32() != 0x41535A42 || r.ReadInt32() != 1 || r.ReadInt32() != FuelCapacity) throw new InvalidDataException("Arsenal save header mismatch.");
                    int Count() { int n = r.ReadInt32(); if (n < 0 || n > MaxEntries) throw new InvalidDataException("Arsenal save count out of range."); return n; }
                    int count = Count(); for (int i = 0; i < count; i++) { uint g = r.ReadUInt32(); if (g == 0 || !loaded.depots.Add(g)) throw new InvalidDataException("Duplicate/zero Arsenal identity."); }
                    count = Count(); for (int i = 0; i < count; i++)
                    {
                        uint g = r.ReadUInt32(); int owner = r.ReadInt32(); SupplyKind kind = (SupplyKind)r.ReadByte(); int stock = r.ReadInt32(); bool hold = r.ReadBoolean(); long sequence = r.ReadInt64();
                        if (!new Soldier(g, owner, kind, true).Trusted || stock < 0 || stock > Capacity(kind) || sequence < -1 || loaded.units.ContainsKey(g)) throw new InvalidDataException("Invalid Arsenal unit entry.");
                        loaded.units.Add(g, new State { Owner = owner, Kind = kind, Count = stock, Hold = hold, LastFuelRelease = sequence });
                    }
                    count = Count(); for (int i = 0; i < count; i++)
                    { uint g = r.ReadUInt32(), source = r.ReadUInt32(); if (g == 0 || source == 0 || loaded.projectiles.ContainsKey(g)) throw new InvalidDataException("Invalid projectile receipt."); loaded.projectiles.Add(g, source); }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing Arsenal save data.");
                }
            }
            catch (EndOfStreamException e) { throw new InvalidDataException("Truncated Arsenal save.", e); }
            units.Clear(); foreach (var e in loaded.units) units.Add(e.Key, e.Value);
            depots.Clear(); foreach (uint g in loaded.depots) depots.Add(g);
            projectiles.Clear(); foreach (var e in loaded.projectiles) projectiles.Add(e.Key, e.Value);
            paying.Clear(); Reconciling = true;
        }
    }
}
