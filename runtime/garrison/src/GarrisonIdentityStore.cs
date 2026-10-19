using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace StrongholdStaticPreview
{
    internal sealed class GarrisonIdentityStore
    {
        private const int Magic = 0x4752524E;
        private const int Version = 2;
        private const int MaxBuildings = 4000;
        private const int MaxUnits = 100000;
        private const int MaxKeyBytes = 64;
        private readonly object gate = new object();
        private readonly HashSet<int> buildingGlobals = new HashSet<int>();
        private readonly Dictionary<int, UnitIdentity> unitGlobals = new Dictionary<int, UnitIdentity>();

        private sealed class UnitIdentity
        {
            internal readonly string Key;
            internal readonly int BuildingGlobalId;
            internal UnitIdentity(string key, int buildingGlobalId)
            {
                Key = key;
                BuildingGlobalId = buildingGlobalId;
            }
        }

        internal bool IsBuilding(int globalId)
        {
            lock (gate) return globalId > 0 && buildingGlobals.Contains(globalId);
        }
        internal void AddBuilding(int globalId)
        {
            if (globalId <= 0) throw new ArgumentOutOfRangeException(nameof(globalId));
            lock (gate) buildingGlobals.Add(globalId);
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
            lock (gate)
            {
                if (!buildingGlobals.Contains(buildingGlobalId))
                    throw new InvalidOperationException("Recruitment origin is not an Imperial Garrison.");
                if (unitGlobals.TryGetValue(globalId, out UnitIdentity existing) &&
                    (existing.Key != key || existing.BuildingGlobalId != buildingGlobalId))
                    throw new InvalidOperationException("A native unit already has a different Byzantine identity.");
                unitGlobals[globalId] = new UnitIdentity(key, buildingGlobalId);
            }
        }

        internal void Clear() { lock (gate) { buildingGlobals.Clear(); unitGlobals.Clear(); } }

        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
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
                    byte[] key = Encoding.UTF8.GetBytes(entry.Value.Key);
                    writer.Write(key.Length);
                    writer.Write(key);
                }
                return stream.ToArray();
            }
        }

        internal void Load(byte[] data)
        {
            if (data == null) throw new ArgumentNullException(nameof(data));
            var loaded = new HashSet<int>();
            var loadedUnits = new Dictionary<int, UnitIdentity>();
            using (var stream = new MemoryStream(data, false))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != Magic) 
                    throw new InvalidDataException("Unsupported Imperial Garrison identity data.");
                int version = reader.ReadInt32();
                if (version != 1 && version != Version)
                    throw new InvalidDataException("Unsupported Imperial Garrison identity version.");
                int count = reader.ReadInt32();
                if (count < 0 || count > MaxBuildings || stream.Length - stream.Position < count * sizeof(int))
                    throw new InvalidDataException("Invalid Imperial Garrison identity count.");
                for (int i = 0; i < count; i++)
                {
                    int id = reader.ReadInt32();
                    if (id <= 0 || !loaded.Add(id))
                        throw new InvalidDataException("Invalid Imperial Garrison identity.");
                }
                if (version == 2)
                {
                    int unitCount = reader.ReadInt32();
                    if (unitCount < 0 || unitCount > MaxUnits)
                        throw new InvalidDataException("Invalid Byzantine unit identity count.");
                    for (int i = 0; i < unitCount; i++)
                    {
                        int globalId = reader.ReadInt32(), origin = reader.ReadInt32();
                        int length = reader.ReadInt32();
                        if (globalId <= 0 || !loaded.Contains(origin) || length <= 0 || length > MaxKeyBytes)
                            throw new InvalidDataException("Invalid Byzantine unit identity.");
                        byte[] bytes = reader.ReadBytes(length);
                        if (bytes.Length != length) throw new EndOfStreamException();
                        string key = new UTF8Encoding(false, true).GetString(bytes);
                        if (string.IsNullOrWhiteSpace(key) || loadedUnits.ContainsKey(globalId))
                            throw new InvalidDataException("Duplicate or empty Byzantine unit identity.");
                        loadedUnits.Add(globalId, new UnitIdentity(key, origin));
                    }
                }
                if (stream.Position != stream.Length)
                    throw new InvalidDataException("Trailing Imperial Garrison identity data.");
            }
            lock (gate)
            {
                buildingGlobals.Clear();
                foreach (int id in loaded) buildingGlobals.Add(id);
                unitGlobals.Clear();
                foreach (var entry in loadedUnits) unitGlobals.Add(entry.Key, entry.Value);
            }
        }
    }
}
