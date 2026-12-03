using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using System.Text;

namespace ByzantineArmorerUI
{
    // The bytes the Script Extender holds under "ByzantineMediumEconomy" (SHARED_STORAGE_DUAL_PATH.md):
    // a raw MED2 schema 1 record (private worlds, 0.2.5 and later) or, in a shared world, an APIShared
    // versioned record whose "med2" entry is MED2 schema 2 (batches plus the shadow racks). A private
    // process reads that envelope here with no APIShared type, so it runs on any APIShared or none.
    // Layout: APIShared d2c9e9f src/Savegames/VersionedSaveRecordCodec.cs:7-21 (envelope version 1).
    internal static class MediumArchive
    {
        internal const string OwnerGuid = "ByzantineArmorerUI"; // Plugin.Guid
        internal const string RecordId = "ByzantineMediumEconomy", SharedEntry = "med2", LegacyEntry = "legacy-med2";
        internal const string Marker = "shared-storage-v2";
        internal const int RecordVersion = 2;
        private const int HeaderSize = 32, CrcOffset = 28, EnvelopeVersion = 1, MaximumRecordBytes = 8 * 1024 * 1024;
        private static readonly UTF8Encoding StrictUtf8 = new UTF8Encoding(false, true);
        private static readonly uint[] CrcTable = CreateCrcTable();

        internal static bool HasEnvelope(byte[] data) =>
            data != null && data.Length >= 4 && data[0] == 'A' && data[1] == 'P' && data[2] == 'S' && data[3] == 'V';

        // Legacy = raw MED2 schema 1; Shared = an envelope with a valid MED2 schema 2 "med2" entry (or a raw
        // schema 2 payload); None = no record; Unknown = anything else (kept as 0.2.5 kept it: a parse error).
        internal static MediumState.RecordKind Peek(byte[] data) => Peek(data, out _);
        internal static MediumState.RecordKind Peek(byte[] data, out int requiredReader)
        {
            requiredReader = 0;
            if (!HasEnvelope(data)) return MediumState.Peek(data);
            return TryReadEntries(data, RecordVersion, out var entries, out _, out requiredReader) && entries.TryGetValue(SharedEntry, out byte[] payload) &&
                MediumState.Peek(payload) == MediumState.RecordKind.Shared ? MediumState.RecordKind.Shared : MediumState.RecordKind.Unknown;
        }

        // The MED2 schema 2 payload of a shared record (envelope or raw). Throws on anything else.
        internal static byte[] SharedPayload(byte[] data)
        {
            if (!HasEnvelope(data))
            {
                if (MediumState.Peek(data) != MediumState.RecordKind.Shared) throw new InvalidDataException("Not a shared Medium record.");
                return data;
            }
            if (!TryReadEntries(data, out var entries, out string detail)) throw new InvalidDataException("Medium shared record envelope: " + detail);
            if (!entries.TryGetValue(SharedEntry, out byte[] payload) || MediumState.Peek(payload) != MediumState.RecordKind.Shared)
                throw new InvalidDataException("Medium shared record has no MED2 schema 2 entry.");
            return payload;
        }

        // Validates every field the APIShared reader validates (signature, envelope reader floor, header,
        // length, CRC-32, entry names and bounds, no trailing bytes). Never throws.
        internal static bool TryReadEntries(byte[] data, out Dictionary<string, byte[]> entries, out string detail) =>
            TryReadEntries(data, RecordVersion, out entries, out detail, out _);
        // Another owner's versioned record at that record's own reader floor (the drained-save verifier reads
        // APIShared's NativeStorage companion, version 3 / reader 3). Same validation, different floor.
        internal static bool TryReadEntries(byte[] data, int readerVersion, out Dictionary<string, byte[]> entries, out string detail) =>
            TryReadEntries(data, readerVersion, out entries, out detail, out _);
        private static bool TryReadEntries(byte[] data, int readerVersion, out Dictionary<string, byte[]> entries, out string detail, out int requiredReader)
        {
            entries = null; requiredReader = 0;
            if (!HasEnvelope(data) || data.Length < HeaderSize) { detail = "truncated or unsigned"; return false; }
            if (U16(data, 6) > EnvelopeVersion) { detail = "envelope reader " + U16(data, 6) + " required"; return false; }
            if (data.Length > MaximumRecordBytes) { detail = "too large"; return false; }
            int header = U16(data, 8);
            if (header < HeaderSize || header > data.Length) { detail = "bad header size"; return false; }
            int version = I32(data, 12), minimum = I32(data, 16), count = I32(data, 20), payload = I32(data, 24);
            if (payload != data.Length - header) { detail = "length mismatch"; return false; }
            if ((uint)I32(data, CrcOffset) != Checksum(data)) { detail = "checksum mismatch"; return false; }
            if (version < 1 || minimum < 1 || minimum > version || count < 0 || count > 16384) { detail = "bad version or count"; return false; }
            // Match the versioned codec: a newer writer is allowed, but its minimum
            // reader must not exceed ours. Preserve a too-new record without decoding
            // its entries; its payload cannot grant private shadow-stock authority.
            if (minimum > readerVersion)
            { requiredReader = minimum; detail = "record reader " + minimum + " required; this reader is " + readerVersion; return false; }
            var result = new Dictionary<string, byte[]>(StringComparer.Ordinal);
            int offset = header;
            for (int i = 0; i < count; i++)
            {
                if (data.Length - offset < 2) { detail = "entry truncated"; return false; }
                int nameBytes = U16(data, offset); offset += 2;
                if (nameBytes == 0 || data.Length - offset < nameBytes) { detail = "entry name truncated"; return false; }
                string name;
                try { name = StrictUtf8.GetString(data, offset, nameBytes); }
                catch (DecoderFallbackException) { detail = "entry name not UTF-8"; return false; }
                offset += nameBytes;
                if (name.Length > 256 || result.ContainsKey(name) || data.Length - offset < 4) { detail = "bad entry"; return false; }
                int length = I32(data, offset); offset += 4;
                if (length < 0 || length > 1024 * 1024 || data.Length - offset < length) { detail = "bad entry length"; return false; }
                var value = new byte[length]; Buffer.BlockCopy(data, offset, value, 0, length); offset += length;
                result.Add(name, value);
            }
            if (offset != data.Length) { detail = "trailing bytes"; return false; }
            entries = result; detail = ""; return true;
        }

        internal static string Sha256(byte[] data)
        {
            using (var sha = SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(data ?? new byte[0])).Replace("-", "");
        }

        internal static string Describe(MediumState state) =>
            "racks=" + state.Racks.Count + " suits=" + Sum(state) + " batches=" + state.Batches.Count;
        private static int Sum(MediumState state) { int n = 0; foreach (var r in state.Racks.Values) n += r.Count; return n; }

        private static uint Checksum(byte[] data)
        {
            uint crc = 0xFFFFFFFFu;
            for (int i = 0; i < CrcOffset; i++) crc = CrcTable[(crc ^ data[i]) & 0xFF] ^ (crc >> 8);
            for (int i = CrcOffset + 4; i < data.Length; i++) crc = CrcTable[(crc ^ data[i]) & 0xFF] ^ (crc >> 8);
            return ~crc;
        }
        private static uint[] CreateCrcTable()
        {
            var table = new uint[256];
            for (uint i = 0; i < 256; i++)
            {
                uint value = i;
                for (int bit = 0; bit < 8; bit++) value = (value & 1) != 0 ? 0xEDB88320u ^ (value >> 1) : value >> 1;
                table[i] = value;
            }
            return table;
        }
        private static int U16(byte[] d, int o) => d[o] | (d[o + 1] << 8);
        private static int I32(byte[] d, int o) => d[o] | (d[o + 1] << 8) | (d[o + 2] << 16) | (d[o + 3] << 24);
    }

    // The private process's load of the Medium record (raw ModSaveDataAPI handler, unchanged for MED2
    // schema 1). A shared record follows MediumOwnerPolicy: restore the shadow when no capable APIShared
    // can hold the stock, otherwise stay passive and keep the record's bytes for every later save.
    internal static class MediumPrivateLoad
    {
        internal sealed class Result
        {
            internal MediumOwnerDecision Decision;
            internal MediumState.RecordKind Record;
            internal byte[] KeptRecord;     // non-null: passive; save these bytes back unchanged
            internal int RequiredReader;   // positive only for a header/CRC-valid too-new envelope
            internal string Source = "";    // shadow source: payload SHA-256
        }

        // flag/capable/ready: [SharedStorage] Enabled, APIShared has the storage contract, and its
        // publication was Ready (only meaningful in a shared process; a private process passes ready=false).
        internal static MediumOwnerDecision Decide(bool flag, bool capable, bool ready, MediumState.RecordKind record)
        {
            if (flag && capable && !ready)
            {
                // Capable but not published: APIShared may still hold a shared world's stock. Same outcome
                // as flag-off, with the true reason.
                var d = MediumOwnerPolicy.Decide(false, true, record);
                return new MediumOwnerDecision(d.Owner, d.Action, d.Reason.Replace("flag-off", "apishared-not-ready"), d.Warn);
            }
            return MediumOwnerPolicy.Decide(flag, capable, record);
        }

        // Caller holds the engine lock. Legacy, empty and unknown records keep the exact 0.2.5 behaviour
        // (an unknown record still throws from Load after clearing the world).
        internal static Result Load(MediumState state, byte[] bytes, bool flag, bool capable, bool ready)
        {
            var record = MediumArchive.Peek(bytes, out int requiredReader);
            var result = new Result { Record = record, RequiredReader = requiredReader };
            if (requiredReader > 0)
            {
                // Replacing a world must not carry the preceding world's stock into
                // an unreadable one. Keep the incoming bytes and let the existing
                // kept-record readiness/save path stay passive, independent of APIShared.
                state.Clear();
                result.Decision = new MediumOwnerDecision(MediumStockOwner.Passive, MediumLoadAction.None,
                    "medium-record-reader-" + requiredReader + "-required", true);
                result.KeptRecord = (byte[])bytes.Clone();
                return result;
            }
            if (result.Record != MediumState.RecordKind.Shared)
            {
                result.Decision = Decide(flag, capable, ready, result.Record);
                state.LoadReplacingWorld(bytes); // throws for Unknown, as in 0.2.5
                return result;
            }
            result.Decision = Decide(flag, capable, ready, result.Record);
            state.Clear();
            if (result.Decision.Action == MediumLoadAction.RestoreShadow)
            {
                byte[] payload = MediumArchive.SharedPayload(bytes);
                state.Load(MediumState.LegacyFromShared(payload));
                result.Source = MediumArchive.Sha256(payload);
            }
            else result.KeptRecord = (byte[])bytes.Clone();
            return result;
        }
    }
}
