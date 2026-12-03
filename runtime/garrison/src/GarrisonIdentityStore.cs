using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Threading;

namespace StrongholdStaticPreview
{
    // Consumer-owned V1/V2 identity codec. The shared byte budget covers the next
    // V2 serialization, including its unit-count header when loading legacy V1.
    // Building quota and the reused exact-candidate unit admission share one storage budget.
    // Native identity qualification, terminal ownership, protected-pair lifetime and archive
    // veto remain external. Neither admission is a world-retirement or payment authority.
    internal sealed class GarrisonIdentityStore
    {
        private const int Magic = 0x4752524E;
        private const int Version = 2;
        private const int MaximumBytes = 8 * 1024 * 1024;
        private const int HeaderBytes = 16;
        private const int MaxKeyBytes = 64;
        private static readonly UTF8Encoding StrictUtf8 = new UTF8Encoding(false, true);
        private readonly object gate = new object();
        private HashSet<int> buildingGlobals = new HashSet<int>();
        private Dictionary<int, UnitIdentity> unitGlobals = new Dictionary<int, UnitIdentity>();
        private long serializedBytes = HeaderBytes;
        private const int BuildingRowBytes = sizeof(int);
        private readonly HashSet<BuildingAdmission> pendingBuildings = new HashSet<BuildingAdmission>();
        private long pendingBuildingBytes;
        private long generation = 1;
        private int buildingCapacity;
        private long pendingUnitBytes;
        private int unitCapacity;
        private readonly Dictionary<int, UnitAdmission> pendingUnits = new Dictionary<int, UnitAdmission>();

        // Same store/epoch/thread/token mechanics as the qualified Ruins
        // RowAdmission foundation. This variant reserves no future global ID.
        // A caller must independently qualify the eventual positive Int32 domain
        // and own a sticky native attempt before entering any irreversible work.
        internal bool TryReserveBuildingCapacity(out BuildingAdmission admission, out string reason)
        {
            admission = null;
            lock (gate)
            {
                if (checked(serializedBytes + pendingBuildingBytes + pendingUnitBytes + BuildingRowBytes) > MaximumBytes)
                { reason = "Imperial Garrison identity byte budget is exhausted."; return false; }
                PrepareBuildingCapacity(checked(buildingGlobals.Count + pendingBuildings.Count + 1));
                var candidate = new BuildingAdmission(this);
                pendingBuildings.Add(candidate);
                pendingBuildingBytes += BuildingRowBytes;
                admission = candidate; reason = string.Empty; return true;
            }
        }

        private void PrepareBuildingCapacity(int needed)
        {
            if (needed <= buildingCapacity) return;
            int maximum = (MaximumBytes - HeaderBytes) / BuildingRowBytes;
            int capacity = Math.Max(needed, Math.Min(maximum,
                buildingCapacity == 0 ? 4 : checked(buildingCapacity * 2)));
            var prepared = new HashSet<int>(capacity);
            foreach (int id in buildingGlobals) prepared.Add(id);
            buildingGlobals = prepared; buildingCapacity = capacity;
        }

        internal bool HasPendingBuildingAdmissions
        { get { lock (gate) return pendingBuildings.Count != 0; } }

        // No Dispose, finalizer or expiry infers that an uncertain native call
        // had no effect. The store retains the handle/charge until a valid terminal.
        internal sealed class BuildingAdmission
        {
            private readonly GarrisonIdentityStore owner;
            private readonly long epoch;
            private readonly Thread thread;
            private int terminal, committedGlobalId; // 0 pending, 1 committed, 2 proved no effect

            internal BuildingAdmission(GarrisonIdentityStore owner)
            {
                this.owner = owner ?? throw new ArgumentNullException(nameof(owner));
                lock (owner.gate) { epoch = owner.generation; thread = Thread.CurrentThread; }
            }

            internal bool TryCommit(int observedGlobalId, out string reason)
            {
                lock (owner.gate)
                {
                    if (epoch != owner.generation || !ReferenceEquals(thread, Thread.CurrentThread))
                    { reason = "The building admission belongs to another epoch or thread."; return false; }
                    if (observedGlobalId <= 0)
                    { reason = "A separately qualified positive Int32 building identity is required."; return false; }
                    if (terminal == 1)
                    {
                        bool same = observedGlobalId == committedGlobalId;
                        reason = same ? string.Empty : "A different identity cannot reuse a completed admission.";
                        return same;
                    }
                    if (terminal != 0 || !owner.pendingBuildings.Contains(this))
                    { reason = "The building admission is no longer pending."; return false; }
                    // An opaque quota is not an exclusive claim on any future ID.
                    // Another writer's existing identity must not consume this lease.
                    if (owner.buildingGlobals.Contains(observedGlobalId))
                    { reason = "The observed identity is already committed; the native owner must resolve this attempt."; return false; }
                    // All legacy inserts respect pending bytes/slots. The fixed
                    // positive Int32 key and prepared HashSet need no commit growth.
                    owner.buildingGlobals.Add(observedGlobalId);
                    owner.serializedBytes += BuildingRowBytes;
                    owner.pendingBuildingBytes -= BuildingRowBytes;
                    owner.pendingBuildings.Remove(this);
                    committedGlobalId = observedGlobalId; terminal = 1;
                    reason = string.Empty; return true;
                }
            }

            // Legal only after the actual native owner positively proves no effect.
            // A false return, exception, timeout or disappearance is not that proof.
            internal bool CancelKnownNoEffect()
            {
                lock (owner.gate)
                {
                    if (epoch != owner.generation || !ReferenceEquals(thread, Thread.CurrentThread)) return false;
                    if (terminal == 2) return true;
                    if (terminal != 0 || !owner.pendingBuildings.Contains(this)) return false;
                    owner.pendingBuildings.Remove(this); owner.pendingBuildingBytes -= BuildingRowBytes;
                    terminal = 2; return true;
                }
            }
        }

        private static UnitIdentity PrepareUnit(string key, int origin)
        {
            if (origin <= 0 || key == null || key.Length == 0 || key.Length > MaxKeyBytes || string.IsNullOrWhiteSpace(key))
                throw new ArgumentException("Invalid Imperial Garrison unit identity.");
            // Strict encoding rejects malformed UTF-16 before purchase, rather than
            // discovering a replacement character or encoding failure at Save.
            int length = StrictUtf8.GetByteCount(key);
            if (length == 0 || length > MaxKeyBytes)
                throw new ArgumentException("Imperial Garrison unit key is too long.");
            byte[] bytes = StrictUtf8.GetBytes(key);
            return new UnitIdentity(key, origin, bytes);
        }

        private static long UnitBytes(UnitIdentity identity) => 12L + identity.KeyBytes.Length;
        // The native owner must qualify the exact positive Int32 candidate BEFORE
        // purchase. The current query-only native return is not such an identity.
        // This pure store never discovers/chooses a peasant or authorizes payment.
        internal bool TryReserveUnit(int expectedGlobalId, string key, int buildingGlobalId,
            out UnitAdmission admission, out string reason)
        {
            admission = null;
            if (expectedGlobalId <= 0) { reason = "A qualified positive Int32 candidate identity is required."; return false; }
            UnitIdentity identity;
            try { identity = PrepareUnit(key, buildingGlobalId); }
            catch (ArgumentException error) { reason = error.Message; return false; }
            lock (gate)
            {
                if (!buildingGlobals.Contains(buildingGlobalId))
                { reason = "Recruitment origin is not an Imperial Garrison."; return false; }
                if (unitGlobals.ContainsKey(expectedGlobalId) || pendingUnits.ContainsKey(expectedGlobalId))
                { reason = "The candidate identity is already committed or reserved."; return false; }
                long charge = UnitBytes(identity);
                if (checked(serializedBytes + pendingBuildingBytes + pendingUnitBytes + charge) > MaximumBytes)
                { reason = "Imperial Garrison identity byte budget is exhausted."; return false; }
                // Record, strict bytes, collection capacity and lease exist before
                // irreversible work. Nested admissions are counted by this same store.
                PrepareUnitCapacity(checked(unitGlobals.Count + pendingUnits.Count + 1));
                var candidate = new UnitAdmission(this, generation, expectedGlobalId, identity, charge);
                pendingUnits.Add(expectedGlobalId, candidate);
                pendingUnitBytes += charge;
                admission = candidate; reason = string.Empty; return true;
            }
        }

        private void PrepareUnitCapacity(int needed)
        {
            if (needed <= unitCapacity) return;
            int maximum = (MaximumBytes - HeaderBytes) / 13;
            int capacity = Math.Max(needed, Math.Min(maximum, unitCapacity == 0 ? 4 : checked(unitCapacity * 2)));
            var prepared = new Dictionary<int, UnitIdentity>(capacity);
            foreach (var pair in unitGlobals) prepared.Add(pair.Key, pair.Value);
            unitGlobals = prepared; unitCapacity = capacity;
        }

        // One exact store/epoch/candidate lease. No IDisposable/finalizer: a throw,
        // timeout or missing native terminal is NOT proof of no effect. Keep that
        // lease and its charge unresolved until the owner can reconcile it.
        internal sealed class UnitAdmission
        {
            private readonly GarrisonIdentityStore owner;
            private readonly long epoch;
            private readonly UnitIdentity identity;
            private readonly long charge;
            private readonly int threadId;
            private int terminal; // 0 pending, 1 committed, 2 known-no-effect cancelled.
            internal int ExpectedGlobalId { get; }
            internal int BuildingGlobalId => identity.BuildingGlobalId;
            internal string UnitKey => identity.Key;
            internal UnitAdmission(GarrisonIdentityStore owner, long epoch, int expectedGlobalId,
                UnitIdentity identity, long charge)
            {
                this.owner = owner; this.epoch = epoch; ExpectedGlobalId = expectedGlobalId;
                this.identity = identity; this.charge = charge;
                threadId = Thread.CurrentThread.ManagedThreadId;
            }
            internal bool TryCommit(int observedGlobalId) => TryCommit(observedGlobalId, out _);
            internal bool TryCommit(int observedGlobalId, out string reason)
            {
                lock (owner.gate)
                {
                    if (epoch != owner.generation || threadId != Thread.CurrentThread.ManagedThreadId)
                    { reason = "The identity admission belongs to another epoch or thread."; return false; }
                    if (observedGlobalId != ExpectedGlobalId || observedGlobalId <= 0)
                    { reason = "The observed native identity does not match the qualified candidate."; return false; }
                    if (terminal == 1) { reason = string.Empty; return true; }
                    if (terminal != 0 || !owner.pendingUnits.TryGetValue(ExpectedGlobalId, out UnitAdmission current) ||
                        !ReferenceEquals(current, this))
                    { reason = "The identity admission is no longer pending."; return false; }
                    // Add cannot grow: all live reservations had capacity prepared;
                    // legacy writers also preserve their reserved slots and budget.
                    owner.unitGlobals.Add(ExpectedGlobalId, identity);
                    owner.serializedBytes += charge;
                    owner.pendingUnitBytes -= charge;
                    owner.pendingUnits.Remove(ExpectedGlobalId);
                    terminal = 1; reason = string.Empty; return true;
                }
            }
            // Call ONLY after the native owner establishes that this attempt had no
            // effect. Unknown outcomes intentionally remain pending and block Save.
            internal bool CancelKnownNoEffect()
            {
                lock (owner.gate)
                {
                    if (epoch != owner.generation || threadId != Thread.CurrentThread.ManagedThreadId) return false;
                    if (terminal == 2) return true;
                    if (terminal != 0 || !owner.pendingUnits.TryGetValue(ExpectedGlobalId, out UnitAdmission current) ||
                        !ReferenceEquals(current, this)) return false;
                    owner.pendingUnits.Remove(ExpectedGlobalId); owner.pendingUnitBytes -= charge; terminal = 2; return true;
                }
            }
        }

        // Either unresolved native domain holds the same serialization/replacement boundary.
        // This does not retire a world or infer that an uncertain purchase had no effect.
        private void RequireNoPendingBuildingAdmissions()
        {
            if (pendingBuildings.Count != 0 || pendingUnits.Count != 0)
                throw new InvalidOperationException("An identity admission is pending or unresolved; the native owner must settle it first.");
        }

        internal sealed class UnitIdentity
        {
            internal readonly string Key;
            internal readonly int BuildingGlobalId;
            internal readonly byte[] KeyBytes;
            internal UnitIdentity(string key, int buildingGlobalId, byte[] keyBytes)
            {
                Key = key;
                BuildingGlobalId = buildingGlobalId;
                KeyBytes = keyBytes;
            }
        }

        private static void RequireFits(long bytes)
        {
            if (bytes < HeaderBytes || bytes > MaximumBytes)
                throw new InvalidOperationException("Imperial Garrison identity byte budget is exhausted.");
        }

        internal bool IsBuilding(int globalId)
        {
            lock (gate) return globalId > 0 && buildingGlobals.Contains(globalId);
        }
        internal void AddBuilding(int globalId)
        {
            if (globalId <= 0) throw new ArgumentOutOfRangeException(nameof(globalId));
            lock (gate)
            {
                if (buildingGlobals.Contains(globalId)) return;
                long next = checked(serializedBytes + sizeof(int));
                RequireFits(checked(next + pendingBuildingBytes + pendingUnitBytes));
                PrepareBuildingCapacity(checked(buildingGlobals.Count + pendingBuildings.Count + 1));
                buildingGlobals.Add(globalId);
                serializedBytes = next;
            }
        }

        internal bool TryGetUnit(int globalId, out string key, out int buildingGlobalId)
        {
            lock (gate)
            {
                if (unitGlobals.TryGetValue(globalId, out UnitIdentity identity))
                {
                    key = identity.Key;
                    buildingGlobalId = identity.BuildingGlobalId;
                    return true;
                }
            }
            key = null;
            buildingGlobalId = 0;
            return false;
        }

        internal void AddUnit(int globalId, string key, int buildingGlobalId)
        {
            if (globalId <= 0 || buildingGlobalId <= 0 || string.IsNullOrWhiteSpace(key))
                throw new ArgumentException("Invalid Imperial Garrison unit identity.");
            if (Encoding.UTF8.GetByteCount(key) > MaxKeyBytes)
                throw new ArgumentException("Imperial Garrison unit key is too long.");
            // Preserve the existing writer's UTF-8 replacement fallback and the
            // original in-memory key. Decoded wire keys remain strict UTF-8.
            byte[] keyBytes = Encoding.UTF8.GetBytes(key);
            lock (gate)
            {
                if (!buildingGlobals.Contains(buildingGlobalId))
                    throw new InvalidOperationException("Recruitment origin is not an Imperial Garrison.");
                if (pendingUnits.ContainsKey(globalId))
                    throw new InvalidOperationException("The identity belongs to a pending native admission.");
                if (unitGlobals.TryGetValue(globalId, out UnitIdentity existing))
                {
                    if (existing.Key != key || existing.BuildingGlobalId != buildingGlobalId)
                        throw new InvalidOperationException("A native unit already has a different Byzantine identity.");
                    return;
                }
                long next = checked(serializedBytes + 12L + keyBytes.Length);
                RequireFits(checked(next + pendingBuildingBytes + pendingUnitBytes));
                PrepareUnitCapacity(checked(unitGlobals.Count + pendingUnits.Count + 1));
                unitGlobals.Add(globalId, new UnitIdentity(key, buildingGlobalId, keyBytes));
                serializedBytes = next;
            }
        }

        internal void Clear()
        {
            lock (gate)
            {
                RequireNoPendingBuildingAdmissions();
                long nextGeneration = checked(generation + 1);
                buildingGlobals.Clear();
                unitGlobals.Clear(); unitCapacity = 0;
                serializedBytes = HeaderBytes;
                buildingCapacity = 0; generation = nextGeneration;
            }
        }

        internal byte[] Save()
        {
            lock (gate)
            {
                RequireNoPendingBuildingAdmissions();
                RequireFits(serializedBytes);
                byte[] data = new byte[checked((int)serializedBytes)];
                using (var stream = new MemoryStream(data, true))
                using (var writer = new BinaryWriter(stream))
                {
                    writer.Write(Magic);
                    writer.Write(Version);
                    writer.Write(buildingGlobals.Count);
                    foreach (int id in buildingGlobals) writer.Write(id);
                    writer.Write(unitGlobals.Count);
                    foreach (var entry in unitGlobals)
                    {
                        writer.Write(entry.Key);
                        writer.Write(entry.Value.BuildingGlobalId);
                        writer.Write(entry.Value.KeyBytes.Length);
                        writer.Write(entry.Value.KeyBytes);
                    }
                    writer.Flush();
                    if (stream.Position != data.Length)
                        throw new InvalidOperationException("Imperial Garrison identity byte accounting disagrees.");
                }
                return data;
            }
        }

        internal void Load(byte[] data)
        {
            if (data == null) throw new ArgumentNullException(nameof(data));
            lock (gate) RequireNoPendingBuildingAdmissions();
            if (data.Length > MaximumBytes)
                throw new InvalidDataException("Imperial Garrison identity record exceeds its byte budget.");
            var loaded = new HashSet<int>();
            var loadedUnits = new Dictionary<int, UnitIdentity>();
            long loadedBytes;
            using (var stream = new MemoryStream(data, false))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != Magic)
                    throw new InvalidDataException("Unsupported Imperial Garrison identity data.");
                int version = reader.ReadInt32();
                if (version != 1 && version != Version)
                    throw new InvalidDataException("Unsupported Imperial Garrison identity version.");
                int count = reader.ReadInt32();
                long remaining = stream.Length - stream.Position;
                long tail = version == Version ? sizeof(int) : 0L;
                if (count < 0 || remaining < tail || count > (remaining - tail) / sizeof(int))
                    throw new InvalidDataException("Invalid Imperial Garrison identity count.");
                loadedBytes = checked(HeaderBytes + (long)count * sizeof(int));
                // V1 has a 12-byte header but the next V2 Save needs 16 bytes.
                // Refuse promotion debt before creating the declared population.
                if (loadedBytes > MaximumBytes)
                    throw new InvalidDataException("Imperial Garrison V2 promotion exceeds the byte budget.");
                for (int i = 0; i < count; i++)
                {
                    int id = reader.ReadInt32();
                    if (id <= 0 || !loaded.Add(id))
                        throw new InvalidDataException("Invalid Imperial Garrison identity.");
                }
                if (version == Version)
                {
                    int unitCount = reader.ReadInt32();
                    if (unitCount < 0 || unitCount > (stream.Length - stream.Position) / 13L)
                        throw new InvalidDataException("Invalid Byzantine unit identity count.");
                    for (int i = 0; i < unitCount; i++)
                    {
                        if (stream.Length - stream.Position < 12L)
                            throw new InvalidDataException("Truncated Byzantine unit identity.");
                        int globalId = reader.ReadInt32(), origin = reader.ReadInt32();
                        int length = reader.ReadInt32();
                        if (globalId <= 0 || !loaded.Contains(origin) || loadedUnits.ContainsKey(globalId) ||
                            length <= 0 || length > MaxKeyBytes || length > stream.Length - stream.Position)
                            throw new InvalidDataException("Invalid Byzantine unit identity.");
                        byte[] bytes = reader.ReadBytes(length);
                        string key = StrictUtf8.GetString(bytes);
                        if (string.IsNullOrWhiteSpace(key))
                            throw new InvalidDataException("Duplicate or empty Byzantine unit identity.");
                        loadedBytes = checked(loadedBytes + 12L + length);
                        if (loadedBytes > MaximumBytes)
                            throw new InvalidDataException("Imperial Garrison identity state exceeds its byte budget.");
                        loadedUnits.Add(globalId, new UnitIdentity(key, origin, bytes));
                    }
                }
                if (stream.Position != stream.Length)
                    throw new InvalidDataException("Trailing Imperial Garrison identity data.");
            }
            // No live collection is cleared or copied while decoding. Publishing
            // both private collections under the existing gate cannot expose a prefix.
            lock (gate)
            {
                RequireNoPendingBuildingAdmissions();
                long nextGeneration = checked(generation + 1);
                buildingGlobals = loaded;
                unitGlobals = loadedUnits; unitCapacity = loadedUnits.Count;
                serializedBytes = loadedBytes;
                buildingCapacity = loaded.Count; generation = nextGeneration;
            }
        }
    }
}
