using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineVanguard
{
    /// <summary>
    /// A snapshot taken under the engine lock. The adapter must set ExactTag only after
    /// checking the saved Byzantine Vanguard tag, live global ID and Skirmisher carrier.
    /// A reusable unit-array slot is never sufficient evidence of identity.
    /// </summary>
    internal readonly struct UnitWitness
    {
        internal readonly int Slot;
        internal readonly uint Global;
        internal readonly int Owner;
        internal readonly bool ExactTag;
        internal readonly bool Alive;

        internal UnitWitness(int slot, uint global, int owner, bool exactTag, bool alive)
        {
            Slot = slot; Global = global; Owner = owner; ExactTag = exactTag; Alive = alive;
        }

        internal bool Trusted => Slot > 0 && Global > 0 && Owner >= 1 && Owner <= 8 && ExactTag && Alive;
    }

    /// <summary>The adapter must verify both the Depot's exact saved identity and arrival.</summary>
    internal readonly struct DepotWitness
    {
        internal readonly int Slot;
        internal readonly uint Global;
        internal readonly int Owner;
        internal readonly bool ExactTag;
        internal readonly bool Arrived;

        internal DepotWitness(int slot, uint global, int owner, bool exactTag, bool arrived)
        {
            Slot = slot; Global = global; Owner = owner; ExactTag = exactTag; Arrived = arrived;
        }

        internal bool Trusted => Slot > 0 && Global > 0 && Owner >= 1 && Owner <= 8 && ExactTag && Arrived;
    }

    /// <summary>
    /// Observed *live* projectile, not just OnProjectileSpawn.ReturnValue. The adapter must
    /// confirm a successful Post spawn, its global ID, source slot/owner and javelin type.
    /// </summary>
    internal readonly struct ProjectileWitness
    {
        internal readonly int Slot;
        internal readonly uint Global;
        internal readonly int SourceSlot;
        internal readonly int SourceOwner;
        internal readonly bool VerifiedJavelin;
        internal readonly bool SpawnConfirmed;

        internal ProjectileWitness(int slot, uint global, int sourceSlot, int sourceOwner,
            bool verifiedJavelin, bool spawnConfirmed)
        {
            Slot = slot; Global = global; SourceSlot = sourceSlot; SourceOwner = sourceOwner;
            VerifiedJavelin = verifiedJavelin; SpawnConfirmed = spawnConfirmed;
        }

        internal bool Trusted => Slot >= 0 && Global > 0 && SourceSlot > 0 &&
            SourceOwner >= 1 && SourceOwner <= 8 && VerifiedJavelin && SpawnConfirmed;
    }

    internal readonly struct AmmoView
    {
        internal readonly byte Count;
        internal readonly bool HoldFire;
        internal bool MayThrow => Count > 0 && !HoldFire;
        internal AmmoView(byte count, bool holdFire) { Count = count; HoldFire = holdFire; }
    }

    internal readonly struct ProjectileAttribution
    {
        internal readonly uint SourceGlobal;
        internal readonly int SourceOwner;
        internal ProjectileAttribution(uint sourceGlobal, int sourceOwner)
        {
            SourceGlobal = sourceGlobal; SourceOwner = sourceOwner;
        }
    }

    internal enum AccountResult
    {
        Accepted,
        Duplicate,
        UntrustedSource,
        UntrustedProjectile,
        SourceMismatch,
        MissingUnit,
        HoldFire,
        Empty,
        AwaitingReconciliation,
        ReceiptLimit
    }

    /// <summary>
    /// Pure, source-only ammunition state. No game pointers, native mutations, cooldown writes,
    /// AI orders, artwork or depot proximity logic are inside this class. Callers must hold the
    /// same engine lock across their live witness read and each method call.
    /// </summary>
    internal sealed class VanguardAmmoLedger
    {
        internal const byte Capacity = 3;
        private const int Magic = 0x4D415A42; // BZAM
        private const int Version = 1;
        private const int MaxUnits = 100000;
        private const int MaxReceipts = 100000;

        private Dictionary<uint, UnitState> units = new Dictionary<uint, UnitState>();
        private Dictionary<int, uint> slotToGlobal = new Dictionary<int, uint>();
        private Dictionary<uint, ProjectileReceipt> receipts = new Dictionary<uint, ProjectileReceipt>();
        private bool awaitingUnitReconciliation;
        private bool awaitingProjectileReconciliation;

        internal int UnitCount => units.Count;
        internal int ReceiptCount => receipts.Count;
        internal bool AwaitingReconciliation =>
            awaitingUnitReconciliation || awaitingProjectileReconciliation;

        /// <summary>Only a newly tagged exact Vanguard can start at zero; duplicates never refill.</summary>
        internal bool RegisterSpawn(UnitWitness unit)
        {
            if (AwaitingReconciliation || !unit.Trusted || units.ContainsKey(unit.Global) ||
                units.Count >= MaxUnits) return false;
            if (slotToGlobal.TryGetValue(unit.Slot, out uint oldGlobal))
                units.Remove(oldGlobal); // a dead unit's slot was recycled
            units.Add(unit.Global, new UnitState(unit.Slot, unit.Global, unit.Owner, 0, false));
            slotToGlobal[unit.Slot] = unit.Global;
            return true;
        }

        internal bool TryRead(UnitWitness live, out AmmoView view)
        {
            view = default(AmmoView);
            if (!TryState(live, out UnitState state)) return false;
            view = new AmmoView(state.Ammo, state.HoldFire);
            return true;
        }

        internal bool TrySetHoldFire(UnitWitness live, bool hold)
        {
            if (!TryState(live, out UnitState state)) return false;
            state.HoldFire = hold;
            return true;
        }

        /// <summary>Refill is idempotent and can occur only at a verified, arrived, owned Depot.</summary>
        internal bool TryRefill(UnitWitness live, DepotWitness depot)
        {
            if (!depot.Trusted || !TryState(live, out UnitState state) ||
                depot.Owner != state.Owner) return false;
            state.Ammo = Capacity;
            return true;
        }

        /// <summary>
        /// Call only after a successful projectile spawn. The source global captured immediately
        /// before native spawn must still match the live source: a recycled source slot cannot
        /// spend or credit another Vanguard's ammunition. A miss still consumes one round.
        /// </summary>
        internal AccountResult AccountPostSpawn(UnitWitness liveSource, uint preSpawnSourceGlobal,
            ProjectileWitness projectile)
        {
            if (AwaitingReconciliation) return AccountResult.AwaitingReconciliation;
            if (!liveSource.Trusted) return AccountResult.UntrustedSource;
            if (!projectile.Trusted) return AccountResult.UntrustedProjectile;
            if (preSpawnSourceGlobal != liveSource.Global ||
                projectile.SourceSlot != liveSource.Slot || projectile.SourceOwner != liveSource.Owner)
                return AccountResult.SourceMismatch;
            if (receipts.ContainsKey(projectile.Global)) return AccountResult.Duplicate;
            if (!TryState(liveSource, out UnitState state)) return AccountResult.MissingUnit;
            if (state.HoldFire) return AccountResult.HoldFire;
            if (state.Ammo == 0) return AccountResult.Empty;
            if (receipts.Count >= MaxReceipts) return AccountResult.ReceiptLimit;
            receipts.Add(projectile.Global, new ProjectileReceipt(projectile, liveSource.Global));
            state.Ammo--;
            return AccountResult.Accepted;
        }

        /// <summary>
        /// Attribute an in-flight projectile even after its shooter dies or its unit slot is
        /// reused. A projectile-array slot by itself is not trusted either.
        /// </summary>
        internal bool TryResolveProjectile(ProjectileWitness projectile, out ProjectileAttribution attribution)
        {
            attribution = default(ProjectileAttribution);
            if (AwaitingReconciliation || !projectile.Trusted ||
                !receipts.TryGetValue(projectile.Global, out ProjectileReceipt receipt) ||
                receipt.ProjectileSlot != projectile.Slot ||
                receipt.SourceSlot != projectile.SourceSlot ||
                receipt.SourceOwner != projectile.SourceOwner) return false;
            attribution = new ProjectileAttribution(receipt.SourceGlobal, receipt.SourceOwner);
            return true;
        }

        /// <summary>
        /// Prune a spent projectile only after OnProjectileDelete(Post) confirms the native
        /// deletion. The adapter must capture this witness from the live projectile in Pre;
        /// Post supplies only a slot ID, which may already be empty or recycled. A reused
        /// projectile slot, wrong global ID or changed source cannot remove another receipt.
        /// </summary>
        internal bool RemoveProjectile(ProjectileWitness verifiedBeforeDelete, bool deletionCompleted)
        {
            if (AwaitingReconciliation || !deletionCompleted || !verifiedBeforeDelete.Trusted ||
                !receipts.TryGetValue(verifiedBeforeDelete.Global, out ProjectileReceipt receipt) ||
                receipt.ProjectileSlot != verifiedBeforeDelete.Slot ||
                receipt.SourceSlot != verifiedBeforeDelete.SourceSlot ||
                receipt.SourceOwner != verifiedBeforeDelete.SourceOwner) return false;
            receipts.Remove(verifiedBeforeDelete.Global);
            return true;
        }

        internal bool Remove(UnitWitness live)
        {
            // The native death notification may already report IsAlive=false.
            if (!MatchesState(live, requireAlive: false, out _)) return false;
            units.Remove(live.Global);
            slotToGlobal.Remove(live.Slot);
            // In-flight receipts remain so a landed hit keeps its original exact source.
            return true;
        }

        internal void Clear()
        {
            units.Clear(); slotToGlobal.Clear(); receipts.Clear();
            awaitingUnitReconciliation = false; awaitingProjectileReconciliation = false;
        }

        private bool TryState(UnitWitness live, out UnitState state)
            => MatchesState(live, requireAlive: true, out state);

        private bool MatchesState(UnitWitness live, bool requireAlive, out UnitState state)
        {
            state = null;
            return !AwaitingReconciliation && live.Slot > 0 && live.Global > 0 &&
                live.Owner >= 1 && live.Owner <= 8 && live.ExactTag &&
                (!requireAlive || live.Alive) &&
                units.TryGetValue(live.Global, out state) && state.Slot == live.Slot &&
                state.Owner == live.Owner && slotToGlobal.TryGetValue(live.Slot, out uint global) &&
                global == live.Global;
        }

        /// <summary>Deterministic, bounded save payload; can never save unreconciled state.</summary>
        internal byte[] Save()
        {
            if (AwaitingReconciliation)
                throw new InvalidOperationException("Reconcile live units and projectiles before saving ammo.");
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic); writer.Write(Version); writer.Write(units.Count);
                foreach (UnitState state in units.Values.OrderBy(s => s.Global))
                {
                    writer.Write(state.Global); writer.Write(state.Slot); writer.Write(state.Owner);
                    writer.Write(state.Ammo); writer.Write(state.HoldFire);
                }
                writer.Write(receipts.Count);
                foreach (ProjectileReceipt receipt in receipts.Values.OrderBy(r => r.ProjectileGlobal))
                {
                    writer.Write(receipt.ProjectileGlobal); writer.Write(receipt.ProjectileSlot);
                    writer.Write(receipt.SourceSlot); writer.Write(receipt.SourceOwner);
                    writer.Write(receipt.SourceGlobal);
                }
                writer.Flush();
                return stream.ToArray();
            }
        }

        /// <summary>
        /// Parse fully before replacing state. Until both unit and projectile reconciliation
        /// complete, all gameplay operations fail closed; load order may not yet have restored
        /// exact tags or the projectile table.
        /// </summary>
        internal void Load(byte[] bytes)
        {
            if (bytes == null) throw new ArgumentNullException(nameof(bytes));
            var loadedUnits = new Dictionary<uint, UnitState>();
            var loadedSlots = new Dictionary<int, uint>();
            var loadedReceipts = new Dictionary<uint, ProjectileReceipt>();
            using (var stream = new MemoryStream(bytes, false))
            using (var reader = new BinaryReader(stream))
            {
                try
                {
                    if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                        throw new InvalidDataException("Unsupported Vanguard ammo save format.");
                    int count = reader.ReadInt32();
                    if (count < 0 || count > MaxUnits) throw new InvalidDataException("Invalid ammo unit count.");
                    for (int i = 0; i < count; i++)
                    {
                        uint global = reader.ReadUInt32(); int slot = reader.ReadInt32();
                        int owner = reader.ReadInt32(); byte ammo = reader.ReadByte(); byte holdByte = reader.ReadByte();
                        bool hold = holdByte == 1;
                        if (global == 0 || slot <= 0 || owner < 1 || owner > 8 || ammo > Capacity ||
                            holdByte > 1 ||
                            loadedUnits.ContainsKey(global) || loadedSlots.ContainsKey(slot))
                            throw new InvalidDataException("Invalid or duplicate saved Vanguard ammo unit.");
                        loadedUnits.Add(global, new UnitState(slot, global, owner, ammo, hold));
                        loadedSlots.Add(slot, global);
                    }
                    int receiptCount = reader.ReadInt32();
                    if (receiptCount < 0 || receiptCount > MaxReceipts)
                        throw new InvalidDataException("Invalid projectile receipt count.");
                    for (int i = 0; i < receiptCount; i++)
                    {
                        uint global = reader.ReadUInt32(); int slot = reader.ReadInt32();
                        int sourceSlot = reader.ReadInt32(); int owner = reader.ReadInt32();
                        uint sourceGlobal = reader.ReadUInt32();
                        if (global == 0 || slot < 0 || sourceSlot <= 0 || owner < 1 || owner > 8 ||
                            sourceGlobal == 0 || loadedReceipts.ContainsKey(global))
                            throw new InvalidDataException("Invalid or duplicate projectile receipt.");
                        loadedReceipts.Add(global, new ProjectileReceipt(global, slot, sourceSlot, owner, sourceGlobal));
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing ammo save data.");
                }
                catch (EndOfStreamException error)
                {
                    throw new InvalidDataException("Truncated Vanguard ammo save data.", error);
                }
            }
            units = loadedUnits; slotToGlobal = loadedSlots; receipts = loadedReceipts;
            awaitingUnitReconciliation = true;
            awaitingProjectileReconciliation = true;
        }

        /// <summary>
        /// After the plugin restores exact tags, rebind each surviving saved global identity to
        /// its current live slot. Omitted/dead units are pruned. Newly tagged exact Vanguards
        /// not present in the save start with zero ammunition; they cannot inherit another
        /// unit's slot state. Invalid or duplicate witnesses reject the whole reconciliation.
        /// </summary>
        internal bool ReconcileLoaded(IEnumerable<UnitWitness> exactLiveUnits)
        {
            if (!awaitingUnitReconciliation || exactLiveUnits == null) return false;
            var rebound = new Dictionary<uint, UnitState>();
            var slots = new Dictionary<int, uint>();
            foreach (UnitWitness live in exactLiveUnits)
            {
                if (!live.Trusted || rebound.Count >= MaxUnits ||
                    rebound.ContainsKey(live.Global) || slots.ContainsKey(live.Slot))
                    return false;
                byte ammo = 0;
                bool holdFire = false;
                if (units.TryGetValue(live.Global, out UnitState saved))
                {
                    if (saved.Owner != live.Owner) return false;
                    ammo = saved.Ammo;
                    holdFire = saved.HoldFire;
                }
                rebound.Add(live.Global, new UnitState(live.Slot, live.Global, live.Owner, ammo, holdFire));
                slots.Add(live.Slot, live.Global);
            }
            units = rebound; slotToGlobal = slots; awaitingUnitReconciliation = false;
            return true;
        }

        /// <summary>
        /// After the projectile table is restored, keep a saved in-flight receipt only if a
        /// verified live projectile still has the same global ID, array slot, source slot and
        /// source owner. Missing projectiles and reused slots are pruned. This second gate must
        /// finish after ReconcileLoaded before any ammo or attribution operation is enabled.
        /// </summary>
        internal bool ReconcileLoadedProjectiles(IEnumerable<ProjectileWitness> verifiedLiveProjectiles)
        {
            if (awaitingUnitReconciliation || !awaitingProjectileReconciliation ||
                verifiedLiveProjectiles == null) return false;
            var surviving = new Dictionary<uint, ProjectileReceipt>();
            var seenGlobals = new HashSet<uint>();
            var seenSlots = new HashSet<int>();
            foreach (ProjectileWitness live in verifiedLiveProjectiles)
            {
                if (!live.Trusted || !seenGlobals.Add(live.Global) || !seenSlots.Add(live.Slot))
                    return false;
                if (!receipts.TryGetValue(live.Global, out ProjectileReceipt saved) ||
                    saved.ProjectileSlot != live.Slot || saved.SourceSlot != live.SourceSlot ||
                    saved.SourceOwner != live.SourceOwner) continue;
                surviving.Add(live.Global, saved);
            }
            receipts = surviving;
            awaitingProjectileReconciliation = false;
            return true;
        }

        private sealed class UnitState
        {
            internal readonly int Slot, Owner;
            internal readonly uint Global;
            internal byte Ammo;
            internal bool HoldFire;
            internal UnitState(int slot, uint global, int owner, byte ammo, bool holdFire)
            { Slot = slot; Global = global; Owner = owner; Ammo = ammo; HoldFire = holdFire; }
        }

        private sealed class ProjectileReceipt
        {
            internal readonly uint ProjectileGlobal, SourceGlobal;
            internal readonly int ProjectileSlot, SourceSlot, SourceOwner;
            internal ProjectileReceipt(ProjectileWitness projectile, uint sourceGlobal)
                : this(projectile.Global, projectile.Slot, projectile.SourceSlot, projectile.SourceOwner, sourceGlobal) { }
            internal ProjectileReceipt(uint projectileGlobal, int projectileSlot, int sourceSlot,
                int sourceOwner, uint sourceGlobal)
            {
                ProjectileGlobal = projectileGlobal; ProjectileSlot = projectileSlot;
                SourceSlot = sourceSlot; SourceOwner = sourceOwner; SourceGlobal = sourceGlobal;
            }
        }
    }
}
