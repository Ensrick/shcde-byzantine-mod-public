using System;
using System.IO;
using System.Linq;
using System.Text;
using ICSharpCode.SharpZipLib.Checksum;
using ICSharpCode.SharpZipLib.Zip;

namespace ByzantineArmorerUI
{
    public static class MediumDrainSaveChecks
    {
        private static int checks;
        private static void Check(bool value, string name)
        {
            if (!value) throw new InvalidOperationException(name);
            checks++;
        }

        private sealed class DiagnosticSink : Serilog.Core.ILogEventSink
        {
            public void Emit(Serilog.Events.LogEvent evt)
            {
                if (evt.Level >= Serilog.Events.LogEventLevel.Error)
                    Console.Error.WriteLine(evt.RenderMessage() + " " + evt.Exception);
            }
        }

        public static int Run(string filePath)
        {
            var original = Serilog.Log.Logger;
            using (var logger = new Serilog.LoggerConfiguration().WriteTo.Sink(new DiagnosticSink()).CreateLogger())
            {
                Serilog.Log.Logger = logger;
                try { return RunCore(filePath); }
                finally { Serilog.Log.Logger = original; }
            }
        }

        private static int RunCore(string filePath)
        {
            var state = new MediumState();
            var who = new ArmorerIdentity(100, 1);
            state.Set(new RackSpace(7, new ArmorerIdentity(101, 1), 0), 3);
            var selections = new ArmorerSelection();
            selections.Select(who, who, 1, true, ArmorChoice.Medium);
            byte[] selection = selections.Save();
            byte[] medium = state.Save();
            Write(filePath, medium, selection);
            var checkpoint = MediumDrainSaveProbe.Inspect(filePath);
            Check(checkpoint.HasDrainedBatches && checkpoint.StockOwner == "private", "The private save has drained.");
            Check(checkpoint.MediumSha256 == MediumArchive.Sha256(medium) &&
                checkpoint.SelectionSha256 == MediumArchive.Sha256(selection) &&
                checkpoint.SaveSha256 == MediumArchive.Sha256(File.ReadAllBytes(filePath)), "Hashes cover the actual reopened bytes.");
            Check(new FileInfo(filePath).Length > 1024, "Inspection preserves the physical archive.");

            foreach (BatchPhase phase in new[] { BatchPhase.Forging, BatchPhase.Ready, BatchPhase.Carrying })
            {
                state.Batches.Add(200, new MediumBatch { WorkerSlot = 10, WorkerGlobal = 200, WorkshopSlot = 2,
                    Workshop = who, Yield = 2, Phase = phase, Carried = phase == BatchPhase.Carrying ? 2 : 0 });
                Write(filePath, state.Save(), selection);
                checkpoint = MediumDrainSaveProbe.Inspect(filePath);
                Check(!checkpoint.HasDrainedBatches &&
                    checkpoint.Forging == (phase == BatchPhase.Forging ? 1 : 0) &&
                    checkpoint.Ready == (phase == BatchPhase.Ready ? 1 : 0) &&
                    checkpoint.Carrying == (phase == BatchPhase.Carrying ? 1 : 0), phase + " continues to block restart cutover.");
                state.Batches.Clear();
            }

            Write(filePath, medium, null);
            Refuses(filePath, "A missing selection is unproven.");
            Write(filePath, medium, selection.Take(4).ToArray());
            Refuses(filePath, "A corrupt selection cannot be discarded.");
            Write(filePath, medium.Take(8).ToArray(), selection);
            Refuses(filePath, "A truncated Medium member cannot qualify.");
            Write(filePath, medium, selection, duplicateMedium: true);
            Refuses(filePath, "Case-equivalent duplicate members are ambiguous.");

            byte[] marker = CohortMarker();
            byte[] shared = Envelope(2, (MediumArchive.SharedEntry, state.SaveShared(state.Racks.Values)),
                (MediumArchive.Marker, marker));
            byte[] storage = Envelope(3, (MediumDrainSaveProbe.StorageMarker, marker),
                ("ledger", new byte[] { 17 }), ("stores", new byte[] { 28 }));
            Write(filePath, shared, selection, storage);
            checkpoint = MediumDrainSaveProbe.Inspect(filePath);
            Check(checkpoint.HasDrainedBatches && checkpoint.StockOwner == "shared" &&
                checkpoint.StorageSha256 == MediumArchive.Sha256(storage), "The shared save has both physical members and passes the batch preflight.");
            Write(filePath, shared, selection);
            Refuses(filePath, "A shared Medium member alone cannot qualify.");
            byte[] foreignMarker = (byte[])marker.Clone();
            foreignMarker[foreignMarker.Length - 1] ^= 1;
            Write(filePath, shared, selection, Envelope(3, (MediumDrainSaveProbe.StorageMarker, foreignMarker),
                ("ledger", new byte[] { 17 }), ("stores", new byte[] { 28 })));
            Refuses(filePath, "A mismatched cohort cannot qualify.");
            Write(filePath, Envelope(3, (MediumArchive.SharedEntry, state.SaveShared(state.Racks.Values)),
                (MediumArchive.Marker, marker)), selection, storage);
            Refuses(filePath, "The newer Medium reader floor must remain opaque.");

            return checks;
        }

        private static void Refuses(string path, string reason)
        {
            bool refused = false;
            try { MediumDrainSaveProbe.Inspect(path); }
            catch (Exception error) when (error is InvalidDataException || error is EndOfStreamException) { refused = true; }
            Check(refused, reason);
        }

        private static void Write(string path, byte[] med, byte[] selection, byte[] storage = null, bool duplicateMedium = false)
        {
            using (var file = File.Create(path))
            {
                file.Write(new byte[1024], 0, 1024);
                using (var zip = new ZipOutputStream(file) { IsStreamOwner = false })
                {
                    Member(zip, MediumArchive.RecordId, med);
                    if (selection != null) Member(zip, MediumArchive.OwnerGuid, selection);
                    if (storage != null) Member(zip, MediumDrainSaveProbe.StorageRecord, storage);
                    if (duplicateMedium) Member(zip, MediumArchive.RecordId.ToLowerInvariant(), med);
                    zip.Finish();
                }
            }
        }

        private static void Member(ZipOutputStream zip, string name, byte[] bytes)
        {
            zip.PutNextEntry(new ZipEntry("_SE_ModData_" + name + ".msgpack"));
            zip.Write(bytes, 0, bytes.Length);
            zip.CloseEntry();
        }

        private static byte[] CohortMarker()
        {
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(0x31484343);
                writer.Write(2);
                WriteCohortRow(writer, "APIShared_Serp", MediumDrainSaveProbe.StorageRecord, MediumDrainSaveProbe.StorageMarker, 3);
                WriteCohortRow(writer, MediumArchive.OwnerGuid, MediumArchive.RecordId, MediumArchive.Marker, 2);
                return stream.ToArray();
            }
        }

        private static void WriteCohortRow(BinaryWriter writer, string owner, string record, string marker, int floor)
        {
            foreach (string value in new[] { owner, record, marker })
            {
                writer.Write(value.Length);
                foreach (char codeUnit in value) writer.Write((ushort)codeUnit);
            }
            writer.Write(floor);
        }

        private static byte[] Envelope(int version, params (string Name, byte[] Data)[] entries)
        {
            using (var stream = new MemoryStream())
            using (var writer = new BinaryWriter(stream))
            {
                writer.Write(0x56535041); // APSV
                writer.Write((ushort)1);
                writer.Write((ushort)1);
                writer.Write((ushort)32);
                writer.Write((ushort)0);
                writer.Write(version);
                writer.Write(version);
                writer.Write(entries.Length);
                writer.Write(0); // payload length
                writer.Write(0); // CRC
                foreach (var entry in entries.OrderBy(e => e.Name, StringComparer.Ordinal))
                {
                    byte[] name = Encoding.UTF8.GetBytes(entry.Name);
                    writer.Write((ushort)name.Length);
                    writer.Write(name);
                    writer.Write(entry.Data.Length);
                    writer.Write(entry.Data);
                }
                stream.Position = 24;
                writer.Write(checked((int)stream.Length - 32));
                byte[] bytes = stream.ToArray();
                var crc = new Crc32();
                crc.Update(new ArraySegment<byte>(bytes, 0, 28));
                crc.Update(new ArraySegment<byte>(bytes, 32, bytes.Length - 32));
                stream.Position = 28;
                writer.Write((uint)crc.Value);
                return stream.ToArray();
            }
        }
    }
}