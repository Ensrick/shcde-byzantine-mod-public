using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using ICSharpCode.SharpZipLib.Checksum;
using ICSharpCode.SharpZipLib.Zip;
using SHCDESE.API.Components.Archive;
using SHCDESE.IO;

namespace ByzantineArmorerUI
{
    // Read-only restart preflight. Publication authority stays with the active load provider.
    public static class MediumDrainSaveProbe
    {
        internal const string StorageRecord = "APIShared.NativeStorage.v1", StorageMarker = "critical-cohort";
        private const int MaxAppendedArchiveBytes = 32 * 1024 * 1024;
        private const int MaxVersionedRecordBytes = 8 * 1024 * 1024;
        private const int MaxSelectionBytes = 60012;

        public sealed class Checkpoint
        {
            public string Path { get; internal set; }
            public string SaveSha256 { get; internal set; }
            public string MediumSha256 { get; internal set; }
            public string SelectionSha256 { get; internal set; }
            public string StorageSha256 { get; internal set; }
            public string StockOwner { get; internal set; }
            public int Forging { get; internal set; }
            public int Ready { get; internal set; }
            public int Carrying { get; internal set; }
            public bool HasDrainedBatches => Forging == 0 && Ready == 0 && Carrying == 0;
        }

        public static Checkpoint Inspect(string path)
        {
            string fullPath = System.IO.Path.GetFullPath(path);
            if (!string.Equals(System.IO.Path.GetExtension(fullPath), ".sav", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Select the completed .sav file.");
            // Hold the destination against replacement or writes while the Extender opens its
            // own read stream, then hash those same physical file bytes under the same handle.
            using (var file = new FileStream(fullPath, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                long zipOffset = ZipUtil.FindFirstZipHeaderIndex(fullPath);
                if (zipOffset <= 0 || file.Length - zipOffset > MaxAppendedArchiveBytes)
                    throw new InvalidDataException("A bounded appended Script Extender archive is required.");
                if (!MapArchive.TryLoad(fullPath, out MapArchive archive))
                    throw new InvalidDataException("The Script Extender could not reopen the completed save archive.");
                using (archive)
                {
                    byte[] medium = ReadMember(archive, MediumArchive.RecordId, MaxVersionedRecordBytes);
                    byte[] selection = ReadMember(archive, MediumArchive.OwnerGuid, MaxSelectionBytes);
                    var savedChoices = new ArmorerSelection();
                    savedChoices.Load(selection); // Decode the full existing record without applying any choices.
                    var state = new MediumState();
                    byte[] storage = null;
                    bool shared = MediumArchive.HasEnvelope(medium);
                    if (shared)
                    {
                        storage = ReadMember(archive, StorageRecord, MaxVersionedRecordBytes);
                        var mediumEntries = ReadVersioned(medium, 2);
                        var storageEntries = ReadVersioned(storage, 3);
                        if (!mediumEntries.TryGetValue(MediumArchive.SharedEntry, out byte[] payload) ||
                            mediumEntries.ContainsKey(MediumArchive.LegacyEntry) ||
                            !mediumEntries.TryGetValue(MediumArchive.Marker, out byte[] mediumMarker) ||
                            !storageEntries.TryGetValue(StorageMarker, out byte[] storageMarker) ||
                            mediumMarker.Length < 8 || BitConverter.ToUInt32(mediumMarker, 0) != 0x31484343 ||
                            !mediumMarker.SequenceEqual(storageMarker) ||
                            !storageEntries.TryGetValue("ledger", out byte[] ledger) || ledger.Length == 0 ||
                            !storageEntries.TryGetValue("stores", out byte[] stores) || stores.Length == 0)
                            throw new InvalidDataException("The Medium and NativeStorage checkpoint members do not match.");
                        state.LoadAny(payload, out _, out var kind);
                        if (kind != MediumState.RecordKind.Shared)
                            throw new InvalidDataException("The Medium member must contain the shared MED2 schema.");
                    }
                    else
                    {
                        if (MediumState.Peek(medium) != MediumState.RecordKind.Legacy)
                            throw new InvalidDataException("The Medium member must contain the legacy MED2 schema.");
                        state.Load(medium);
                    }

                    var result = new Checkpoint { Path = fullPath, StockOwner = shared ? "shared" : "private",
                        MediumSha256 = MediumArchive.Sha256(medium), SelectionSha256 = MediumArchive.Sha256(selection),
                        StorageSha256 = storage == null ? null : MediumArchive.Sha256(storage) };
                    foreach (var batch in state.Batches.Values)
                        switch (batch.Phase)
                        {
                            case BatchPhase.Forging: result.Forging++; break;
                            case BatchPhase.Ready: result.Ready++; break;
                            case BatchPhase.Carrying: result.Carrying++; break;
                        }

                    using (var sha = SHA256.Create())
                        result.SaveSha256 = BitConverter.ToString(sha.ComputeHash(file)).Replace("-", string.Empty);
                    return result;
                }
            }
        }

        private static System.Collections.Generic.Dictionary<string, byte[]> ReadVersioned(byte[] record, int version)
        {
            // Each member at its own floor: Medium 2, APIShared NativeStorage 3 (0.2.7's floor rejects 3 for Medium only).
            if (!MediumArchive.TryReadEntries(record, version, out var entries, out string detail))
                throw new InvalidDataException("Invalid checkpoint envelope: " + detail);
            if (BitConverter.ToInt32(record, 12) != version || BitConverter.ToInt32(record, 16) != version)
                throw new InvalidDataException("Unsupported checkpoint version or reader floor.");
            return entries;
        }

        private static byte[] ReadMember(MapArchive archive, string identifier, int maximum)
        {
            string name = "_SE_ModData_" + identifier + ".msgpack";
            ZipEntry exact = null;
            foreach (ZipEntry entry in archive.Archive)
            {
                if (!string.Equals(entry.Name, name, StringComparison.OrdinalIgnoreCase)) continue;
                if (exact != null) throw new InvalidDataException("Ambiguous saved member: " + identifier);
                exact = entry;
            }
            if (exact == null || !exact.IsFile || exact.Size < 1 || exact.Size > maximum)
                throw new InvalidDataException("Missing or invalid saved member: " + identifier);
            var data = new byte[(int)exact.Size];
            using (Stream input = archive.Archive.GetInputStream(exact))
            {
                int offset = 0;
                while (offset < data.Length)
                {
                    int read = input.Read(data, offset, data.Length - offset);
                    if (read == 0) throw new InvalidDataException("Truncated saved member: " + identifier);
                    offset += read;
                }
                if (input.ReadByte() != -1)
                    throw new InvalidDataException("Excess bytes in saved member: " + identifier);
            }
            var crc = new Crc32();
            crc.Update(data);
            if (crc.Value != exact.Crc)
                throw new InvalidDataException("Checksum mismatch in saved member: " + identifier);
            return data;
        }
    }
}