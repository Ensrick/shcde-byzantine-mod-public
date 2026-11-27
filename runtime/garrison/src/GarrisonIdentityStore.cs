using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace StrongholdStaticPreview
{
    // Consumer-owned V1/V2 identity codec. The shared byte budget covers the next
    // V2 serialization, including its unit-count header when loading legacy V1.
    // This in-memory bound does not reserve native placement or veto an archive.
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

        private sealed class UnitIdentity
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
                RequireFits(next);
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
                if (unitGlobals.TryGetValue(globalId, out UnitIdentity existing))
                {
                    if (existing.Key != key || existing.BuildingGlobalId != buildingGlobalId)
                        throw new InvalidOperationException("A native unit already has a different Byzantine identity.");
                    return;
                }
                long next = checked(serializedBytes + 12L + keyBytes.Length);
                RequireFits(next);
                unitGlobals.Add(globalId, new UnitIdentity(key, buildingGlobalId, keyBytes));
                serializedBytes = next;
            }
        }

        internal void Clear()
        {
            lock (gate)
            {
                buildingGlobals.Clear();
                unitGlobals.Clear();
                serializedBytes = HeaderBytes;
            }
        }

        internal byte[] Save()
        {
            lock (gate)
            {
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
                buildingGlobals = loaded;
                unitGlobals = loadedUnits;
                serializedBytes = loadedBytes;
            }
        }
    }
}
