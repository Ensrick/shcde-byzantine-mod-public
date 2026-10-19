using System;
using System.Collections.Generic;
using System.IO;

namespace StrongholdStaticPreview
{
    internal sealed class RuinsIdentityStore
    {
        private const int Magic = 0x425A5253;
        private const int Version = 1;
        private const int MaxBuildings = 4000;
        private readonly object gate = new object();
        private readonly Dictionary<int, int> variants = new Dictionary<int, int>();

        internal bool TryGet(int globalId, out int index)
        {
            lock (gate) return variants.TryGetValue(globalId, out index);
        }

        internal void Add(int globalId, int index)
        {
            if (globalId <= 0 || (uint)index >= BuildingPreviewCatalog.Entries.Length)
                throw new ArgumentOutOfRangeException(nameof(globalId));
            lock (gate)
            {
                if (variants.TryGetValue(globalId, out int previous) && previous != index)
                    throw new InvalidOperationException("A Byzantine ruin already has a different identity.");
                variants[globalId] = index;
            }
        }

        internal void Clear() { lock (gate) variants.Clear(); }

        internal byte[] Save()
        {
            lock (gate)
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write(variants.Count);
                foreach (var item in variants)
                {
                    writer.Write(item.Key);
                    writer.Write(item.Value);
                }
                return stream.ToArray();
            }
        }

        internal void Load(byte[] data)
        {
            if (data == null) throw new ArgumentNullException(nameof(data));
            var loaded = new Dictionary<int, int>();
            using (var stream = new MemoryStream(data, false))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                    throw new InvalidDataException("Unsupported Byzantine ruins identity data.");
                int count = reader.ReadInt32();
                if (count < 0 || count > MaxBuildings || stream.Length - stream.Position != count * 8L)
                    throw new InvalidDataException("Invalid Byzantine ruins identity count.");
                for (int i = 0; i < count; i++)
                {
                    int globalId = reader.ReadInt32(), index = reader.ReadInt32();
                    if (globalId <= 0 || (uint)index >= BuildingPreviewCatalog.Entries.Length ||
                        loaded.ContainsKey(globalId))
                        throw new InvalidDataException("Invalid Byzantine ruins identity.");
                    loaded.Add(globalId, index);
                }
            }
            lock (gate)
            {
                variants.Clear();
                foreach (var item in loaded) variants.Add(item.Key, item.Value);
            }
        }
    }
}
