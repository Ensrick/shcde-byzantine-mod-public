using System;
using System.Collections.Generic;
using System.IO;

namespace StrongholdStaticPreview
{
    // Legacy V1 identity history is bounded by serialized bytes, not the number
    // of simultaneously live buildings. Older readers still reject >4000 rows.
    // This codec does not authorize native creation or protect an archive save.
    internal sealed class RuinsIdentityStore
    {
        private const int Magic = 0x425A5253;
        private const int Version = 1;
        private const int MaximumBytes = 8 * 1024 * 1024;
        private const int HeaderBytes = 12;
        private const int RowBytes = 8;
        private readonly object gate = new object();
        private Dictionary<int, int> variants = new Dictionary<int, int>();

        private static bool Valid(int globalId, int index) => globalId > 0 &&
            (uint)index < BuildingPreviewCatalog.Entries.Length;

        private static int RecordLength(long rows)
        {
            long bytes = checked(HeaderBytes + rows * RowBytes);
            if (rows < 0 || bytes > MaximumBytes)
                throw new InvalidOperationException("Byzantine ruins identity byte budget is exhausted.");
            return checked((int)bytes);
        }

        internal bool TryGet(int globalId, out int index)
        {
            lock (gate) return variants.TryGetValue(globalId, out index);
        }

        internal void Add(int globalId, int index)
        {
            if (!Valid(globalId, index)) throw new ArgumentOutOfRangeException(nameof(globalId));
            lock (gate)
            {
                if (variants.TryGetValue(globalId, out int previous))
                {
                    if (previous != index)
                        throw new InvalidOperationException("A Byzantine ruin already has a different identity.");
                    return;
                }
                // Refuse before mutating this store. The caller still needs a
                // qualified native pre-effect capacity reservation; Add is not one.
                RecordLength((long)variants.Count + 1);
                variants.Add(globalId, index);
            }
        }

        internal void Clear() { lock (gate) variants.Clear(); }

        internal byte[] Save()
        {
            lock (gate)
            {
                byte[] data = new byte[RecordLength(variants.Count)];
                using (var stream = new MemoryStream(data, true))
                using (var writer = new BinaryWriter(stream))
                {
                    writer.Write(Magic); writer.Write(Version); writer.Write(variants.Count);
                    foreach (var item in variants) { writer.Write(item.Key); writer.Write(item.Value); }
                    if (stream.Position != data.Length)
                        throw new InvalidOperationException("Byzantine ruins identity byte accounting disagrees.");
                }
                return data;
            }
        }

        internal void Load(byte[] data)
        {
            if (data == null) throw new ArgumentNullException(nameof(data));
            if (data.Length > MaximumBytes)
                throw new InvalidDataException("Byzantine ruins identity record exceeds its byte budget.");
            Dictionary<int, int> loaded;
            using (var stream = new MemoryStream(data, false))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != Magic || reader.ReadInt32() != Version)
                    throw new InvalidDataException("Unsupported Byzantine ruins identity data.");
                int count = reader.ReadInt32();
                // Long arithmetic and the exact remaining length reject malicious
                // counts/trailing bytes before allocating the decoded dictionary.
                if (count < 0 || stream.Length - stream.Position != (long)count * RowBytes)
                    throw new InvalidDataException("Invalid Byzantine ruins identity count.");
                loaded = new Dictionary<int, int>(count);
                for (int i = 0; i < count; i++)
                {
                    int globalId = reader.ReadInt32(), index = reader.ReadInt32();
                    if (!Valid(globalId, index) || loaded.ContainsKey(globalId))
                        throw new InvalidDataException("Invalid Byzantine ruins identity.");
                    loaded.Add(globalId, index);
                }
            }
            // Decode privately: malformed input never clears the previous state.
            // The existing native/world owner must serialize actual world replacement.
            lock (gate) variants = loaded;
        }
    }
}
