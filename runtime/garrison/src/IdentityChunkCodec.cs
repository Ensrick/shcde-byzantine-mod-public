using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace StrongholdStaticPreview
{
    internal enum IdentityRecordKind { Garrison = 1, Ruins = 2 }

    internal sealed class IdentityDecodedRecord
    {
        internal readonly byte[] Raw, PairHash;
        internal IdentityDecodedRecord(byte[] raw, byte[] pairHash) { Raw = raw; PairHash = pairHash; }
    }

    // Consumer-owned format 3. This changes neither the legacy IDs nor the inner
    // Save/Load contracts. Int32 identities/origins and exact UTF-8 key bytes survive
    // conversion; a byte stores only a previously checked key length or ruin variant.
    // The 31-bit building stream represents positive Int32 values without remapping.
    internal static class IdentityChunkCodec
    {
        internal const int MaximumRawBytes = 8 * 1024 * 1024;
        internal const int MaximumEntryBytes = 1024 * 1024;
        internal const int MaximumGarrisonCompactBytes = 8126465;
        internal const int MaximumRuinsRows = 1048574;
        internal const int MaximumRuinsCompactBytes = 12 + 5 * MaximumRuinsRows;
        private const int ManifestMagic = 0x33444942;
        private const int GarrisonMagic = 0x4752524E, RuinsMagic = 0x425A5253;
        private static readonly UTF8Encoding StrictUtf8 = new UTF8Encoding(false, true);

        internal static byte[] ComputePairHash(byte[] garrison, byte[] ruins)
        {
            if (garrison == null || ruins == null) throw new ArgumentNullException();
            using (var sha = SHA256.Create())
            using (var bytes = new MemoryStream())
            using (var writer = new BinaryWriter(bytes))
            {
                // Domain and extents prevent a concatenation boundary alias.
                writer.Write(0x33524950); writer.Write(garrison.Length); writer.Write(garrison);
                writer.Write(ruins.Length); writer.Write(ruins); writer.Flush();
                return sha.ComputeHash(bytes.ToArray());
            }
        }

        internal static IReadOnlyDictionary<string, byte[]> Encode(IdentityRecordKind kind, byte[] raw, byte[] pairHash = null)
        {
            if (raw == null || raw.Length > MaximumRawBytes) throw new InvalidDataException("Identity source exceeds its inner byte budget.");
            if (pairHash != null && pairHash.Length != 32) throw new InvalidDataException("Invalid paired identity digest.");
            byte[] compact = Transform(kind, raw, false);
            // V1 Garrison is normalized to V2. The manifest authenticates the exact
            // reconstructed bytes, including the added zero unit-count field.
            byte[] normalized = Transform(kind, compact, true);
            int count = checked((compact.Length + MaximumEntryBytes - 1) / MaximumEntryBytes);
            var entries = new Dictionary<string, byte[]>(StringComparer.Ordinal);
            using (var manifest = new MemoryStream())
            using (var writer = new BinaryWriter(manifest))
            {
                writer.Write(ManifestMagic); writer.Write(1); writer.Write((int)kind);
                writer.Write(compact.Length); writer.Write(normalized.Length); writer.Write(count);
                writer.Write(Hash(compact)); writer.Write(pairHash ?? new byte[32]);
                for (int i = 0; i < count; i++)
                {
                    int length = Math.Min(MaximumEntryBytes, compact.Length - i * MaximumEntryBytes);
                    var chunk = new byte[length]; Buffer.BlockCopy(compact, i * MaximumEntryBytes, chunk, 0, length);
                    entries.Add(ChunkName(i), chunk); writer.Write(length); writer.Write(Hash(chunk));
                }
                writer.Flush(); entries.Add("manifest", manifest.ToArray());
            }
            return entries;
        }

        internal static IdentityDecodedRecord Decode(IdentityRecordKind kind, IReadOnlyDictionary<string, byte[]> entries)
        {
            if (entries == null || !entries.TryGetValue("manifest", out byte[] data) || data == null || data.Length > 1024)
                throw new InvalidDataException("The identity manifest is missing or oversized.");
            using (var stream = new MemoryStream(data, false))
            using (var reader = new BinaryReader(stream))
            {
                if (reader.ReadInt32() != ManifestMagic || reader.ReadInt32() != 1 || reader.ReadInt32() != (int)kind)
                    throw new InvalidDataException("Unsupported identity manifest.");
                int length = reader.ReadInt32(), rawLength = reader.ReadInt32(), count = reader.ReadInt32();
                int maximum = CompactMaximum(kind);
                if (length <= 0 || length > maximum || rawLength < 12 || rawLength > MaximumRawBytes ||
                    count != (length + MaximumEntryBytes - 1) / MaximumEntryBytes ||
                    data.Length != 88 + 36 * count)
                    throw new InvalidDataException("Invalid identity manifest extents.");
                byte[] digest = Exact(reader, 32), pair = Exact(reader, 32);
                var compact = new byte[length];
                for (int i = 0; i < count; i++)
                {
                    int expected = Math.Min(MaximumEntryBytes, length - i * MaximumEntryBytes);
                    if (reader.ReadInt32() != expected || !entries.TryGetValue(ChunkName(i), out byte[] chunk) ||
                        chunk == null || chunk.Length != expected || !Same(Exact(reader, 32), Hash(chunk)))
                        throw new InvalidDataException("An identity chunk is missing or differs from its manifest.");
                    Buffer.BlockCopy(chunk, 0, compact, i * MaximumEntryBytes, expected);
                }
                foreach (string name in entries.Keys)
                    if (name.StartsWith("chunks/", StringComparison.Ordinal))
                    {
                        bool expected = false;
                        for (int i = 0; i < count; i++) if (name == ChunkName(i)) { expected = true; break; }
                        if (!expected) throw new InvalidDataException("Unexpected owned identity chunk.");
                    }
                if (stream.Position != stream.Length || !Same(Hash(compact), digest))
                    throw new InvalidDataException("Identity manifest digest or framing differs.");
                byte[] raw = Transform(kind, compact, true);
                if (raw.Length != rawLength) throw new InvalidDataException("The reconstructed identity extent differs.");
                return new IdentityDecodedRecord(raw, pair);
            }
        }

        internal static bool Same(byte[] a, byte[] b)
        {
            if (a == null || b == null || a.Length != b.Length) return false;
            int difference = 0; for (int i = 0; i < a.Length; i++) difference |= a[i] ^ b[i];
            return difference == 0;
        }
        internal static bool IsLegacyPairHash(byte[] hash)
        {
            if (hash == null || hash.Length != 32) return false;
            foreach (byte value in hash) if (value != 0) return false;
            return true;
        }
        private static string ChunkName(int i) => "chunks/" + i.ToString("D6", System.Globalization.CultureInfo.InvariantCulture);
        private static byte[] Hash(byte[] data) { using (var sha = SHA256.Create()) return sha.ComputeHash(data); }
        private static byte[] Exact(BinaryReader reader, int length)
        { byte[] data = reader.ReadBytes(length); if (data.Length != length) throw new EndOfStreamException(); return data; }
        private static int CompactMaximum(IdentityRecordKind kind)
        {
            if (kind == IdentityRecordKind.Garrison) return MaximumGarrisonCompactBytes;
            if (kind == IdentityRecordKind.Ruins) return MaximumRuinsCompactBytes;
            throw new InvalidDataException("Unknown identity kind.");
        }

        private static byte[] Transform(IdentityRecordKind kind, byte[] input, bool expand)
        {
            if (input == null || input.Length > (expand ? CompactMaximum(kind) : MaximumRawBytes))
                throw new InvalidDataException("Identity transform exceeds its byte budget.");
            using (var source = new MemoryStream(input, false))
            using (var reader = new BinaryReader(source))
            using (var output = new MemoryStream())
            using (var writer = new BinaryWriter(output))
            {
                int magic = reader.ReadInt32(), version = reader.ReadInt32(), count = reader.ReadInt32();
                if (kind == IdentityRecordKind.Ruins)
                {
                    if (magic != RuinsMagic || version != 1 || count < 0 || count > MaximumRuinsRows ||
                        source.Length - source.Position != (long)count * (expand ? 5 : 8))
                        throw new InvalidDataException("Invalid ruins identity framing.");
                    writer.Write(magic); writer.Write(1); writer.Write(count);
                    var ids = new HashSet<int>();
                    for (int i = 0; i < count; i++)
                    {
                        int id = reader.ReadInt32(), variant = expand ? reader.ReadByte() : reader.ReadInt32();
                        if (id <= 0 || !ids.Add(id) || (uint)variant > 4) throw new InvalidDataException("Invalid ruins identity.");
                        writer.Write(id); if (expand) writer.Write(variant); else writer.Write((byte)variant);
                    }
                }
                else if (kind == IdentityRecordKind.Garrison)
                {
                    if (magic != GarrisonMagic || (version != 1 && version != 2) || (expand && version != 2) || count < 0 ||
                        (long)count * (expand ? 31 : 32) > (source.Length - source.Position) * 8)
                        throw new InvalidDataException("Invalid garrison identity framing.");
                    writer.Write(magic); writer.Write(2); writer.Write(count);
                    var buildings = new HashSet<int>();
                    ulong bits = 0; int available = 0;
                    for (int i = 0; i < count; i++)
                    {
                        int id;
                        if (expand)
                        {
                            while (available < 31) { bits |= (ulong)reader.ReadByte() << available; available += 8; }
                            id = (int)(bits & 0x7fffffff); bits >>= 31; available -= 31;
                            writer.Write(id);
                        }
                        else
                        {
                            id = reader.ReadInt32(); bits |= (ulong)(uint)id << available; available += 31;
                            while (available >= 8) { writer.Write((byte)bits); bits >>= 8; available -= 8; }
                        }
                        if (id <= 0 || !buildings.Add(id)) throw new InvalidDataException("Invalid garrison building identity.");
                    }
                    if (expand && bits != 0) throw new InvalidDataException("Nonzero garrison padding bits.");
                    if (!expand && available != 0) writer.Write((byte)bits);
                    int units = version == 2 ? reader.ReadInt32() : 0;
                    if (units < 0 || units > (source.Length - source.Position) / (expand ? 10L : 13L))
                        throw new InvalidDataException("Invalid garrison unit extent.");
                    writer.Write(units); var unitIds = new HashSet<int>();
                    long rawBytes = 16L + (long)count * 4;
                    for (int i = 0; i < units; i++)
                    {
                        int id = reader.ReadInt32(), origin = reader.ReadInt32();
                        int length = expand ? reader.ReadByte() : reader.ReadInt32();
                        if (id <= 0 || !unitIds.Add(id) || !buildings.Contains(origin) || length < 1 || length > 64)
                            throw new InvalidDataException("Invalid garrison unit identity.");
                        byte[] key = Exact(reader, length);
                        if (string.IsNullOrWhiteSpace(StrictUtf8.GetString(key))) throw new InvalidDataException("Empty garrison unit key.");
                        rawBytes = checked(rawBytes + 12L + length);
                        if (rawBytes > MaximumRawBytes) throw new InvalidDataException("Garrison reconstruction exceeds its inner byte budget.");
                        writer.Write(id); writer.Write(origin);
                        if (expand) writer.Write(length); else writer.Write((byte)length);
                        writer.Write(key);
                    }
                    if (rawBytes > MaximumRawBytes) throw new InvalidDataException("Garrison V1 promotion exceeds its byte budget.");
                }
                else throw new InvalidDataException("Unknown identity kind.");
                if (source.Position != source.Length) throw new InvalidDataException("Trailing identity data.");
                writer.Flush();
                if (output.Length > (expand ? MaximumRawBytes : CompactMaximum(kind)))
                    throw new InvalidDataException("Identity output exceeds its byte budget.");
                return output.ToArray();
            }
        }
    }
}
