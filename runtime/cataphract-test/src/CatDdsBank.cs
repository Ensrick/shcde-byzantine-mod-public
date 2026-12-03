#if CAT_DDS
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using ByzantineStartupHash;
using ByzantineTroopDds;
using ByzantineStartupArt;
using UnityEngine;

namespace ByzantineCataphractTest
{
    // CATDDS1 is a closed conversion of the accepted first-test bank, not a new
    // animation or appearance catalog. The five DDS helpers are compile-linked
    // unchanged. No DDS payload is read or hashed until its page is requested.
    internal sealed class CatDdsBank
    {
        internal const string Marker = "dds-bank.tsv";
        internal const string SourceInventory = "f7f2654a554d0c5271d03263c65f318e4acccea310132a9d5117d57fcad9bee6";
        internal const string SourceRelease = "b9db92a4d286c05b88e83e28bcc960cf7d8879496c7fe9be45747a6a4dc12c0b";
        internal const string FrozenInputs = "c563a7e547003714180efe1d43d5a5da5cd7ea004f25a1e24d6563a64dc7a796";
        internal const string SourceCatalog = "69b5953639be245a2cfa8d3abd3c67091d0564287c9c76f97eea9eb06359865d";
        internal const string LogicalLayout = "c4182baf07e431aa930652e9faf16e439f7468c42fbd14544b3aa2643bb42027";
        internal const string GateSettings = "5e218c49d970e7aee298c7443ffbb0bbec5ebc7d56e5224353a72634db6843c3";
        internal const string MaskPolicySource = "161ba8f3f42b999c1faae6159e06b560911088724f626a3e75036a6b155f7a1a";
        internal const string ShaderProof = "96034e2b1995ef3e6e30e38db428faadf4750014c5513168b3eafa9d71fd9df9";
        internal const string Program = "0f57fdd37ba17c4f729fc3342ba8719e625e544a3728cf487b33b20c1994e78a";
        private const int MaxMetadata = 1024 * 1024;
        private static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        private readonly string root;
        private readonly int ownerThread = Thread.CurrentThread.ManagedThreadId;
        private readonly IPageIo pageIo;
        private readonly Dictionary<string, string> inventory = new Dictionary<string, string>(StringComparer.Ordinal);
        private readonly Dictionary<string, Track> tracks = new Dictionary<string, Track>(StringComparer.Ordinal);
        private readonly HashSet<string> validated = new HashSet<string>(StringComparer.Ordinal);
        private long metadataBytes, headerReads, loads, trims, trimmedBytes, budgetFallbacks;
        private int lastUploadFrame = int.MinValue;
        private bool complete;

        private sealed class Track
        {
            internal int Phases, PairCount;
            internal string FramesHash;
            internal long PendingBytes;
            internal readonly Dictionary<int, Page> Pages = new Dictionary<int, Page>();
        }
        private sealed class Page
        {
            internal int LogicalWidth, LogicalHeight, Width, Height;
            internal string Colour, Mask, ColourHash, MaskHash, ColourFull, MaskFull;
            internal Texture2D PendingColour;
            internal long PendingColourBytes;
            internal int FirstRequestFrame = -1, LastRequestFrame = int.MinValue;
        }
        internal sealed class Pair
        {
            internal readonly Texture2D Colour, Mask;
            internal readonly long Bytes;
            internal Pair(Texture2D colour, Texture2D mask, long bytes) { Colour = colour; Mask = mask; Bytes = bytes; }
        }

        // The managed fixture substitutes only external file/Unity boundaries.
        // Shipping construction always uses these unchanged qualified helpers.
        internal interface IPageIo
        {
            void Inspect(string path, int width, int height, bool colour);
            Texture2D Load(string path, string digest, int width, int height, string name);
        }
        internal interface IPrefetchPageIo : IPageIo
        {
            void Prefetch(string path, string digest, int width, int height);
            int State(string path, string digest, int width, int height);
            bool TryLoad(string path, string digest, int width, int height, string name, out Texture2D texture);
        }
        private sealed class QualifiedPageIo : IPrefetchPageIo
        {
            public void Inspect(string path, int width, int height, bool colour)
            {
                byte[] prefix = DdsHeader.ReadPrefix(path);
                DdsInfo info = DdsHeader.Validate(prefix, new FileInfo(path).Length, path);
                Need(info.Width == width && info.Height == height, "DDS header differs from physical page metadata");
                Need(info.Format == TextureFormat.BC7,
                    "DDS page format differs from qualified first-test policy");
            }
            public Texture2D Load(string path, string digest, int width, int height, string name)
            {
                // Upload returns the issued array only after Unity has copied it.
                byte[] data = DdsTexture.ReadVerified(path, digest, width, height);
                return DdsTexture.Upload(data, width, height, name);
            }
            public void Prefetch(string path, string digest, int width, int height)
            { DdsTexture.Prefetch(path, digest, width, height, true); }
            public int State(string path, string digest, int width, int height)
            { return DdsTexture.PrefetchState(path, digest, width, height); }
            public bool TryLoad(string path, string digest, int width, int height, string name, out Texture2D texture)
            {
                texture = null;
                if (!DdsTexture.TryTakePrefetched(path, digest, width, height, out byte[] data)) return false;
                texture = DdsTexture.Upload(data, width, height, name); return true;
            }
        }

        internal CatDdsBank(string directory) : this(directory, new QualifiedPageIo()) { }
        internal CatDdsBank(string directory, IPageIo io)
        {
            Need(io != null, "Explicit Cataphract DDS page boundary required");
            pageIo = io;
            root = Path.GetFullPath(directory).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
            ReadInventory();
            string[] lines = ReadMetadata(Marker);
            Need(lines.Length >= 3 && lines[0] == "CATDDS1", "Unknown Cataphract DDS schema");
            var s = Fields(lines[1], 5, "S");
            Need(s[1] == SourceInventory && s[2] == SourceRelease && s[3] == FrozenInputs && s[4] == SourceCatalog,
                "Cataphract DDS source bank binding differs");
            var q = Fields(lines[2], 5, "Q");
            Need(q[1] == GateSettings && q[2] == MaskPolicySource && q[3] == ShaderProof && q[4] == Program,
                "Cataphract DDS quality policy binding differs");
            var original = new SortedDictionary<string, string>(StringComparer.Ordinal) { { "catalog.tsv", s[4] } };
            foreach (string line in lines.Skip(3))
            {
                string[] p = line.Split('\t');
                if (p[0] == "A")
                {
                    p = Fields(line, 5, "A");
                    Need(Name(p[1]) && !tracks.ContainsKey(p[1]), "Duplicate or invalid Cataphract DDS track");
                    var track = new Track { Phases = Number(p[2], 1, 128), FramesHash = Digest(p[3]), PairCount = Number(p[4], 1, 106) };
                    tracks.Add(p[1], track);
                    original.Add(p[1] + "/frames.tsv", track.FramesHash);
                }
                else
                {
                    p = Fields(line, 13, "P");
                    Track track;
                    Need(tracks.TryGetValue(p[1], out track), "DDS page precedes its track");
                    int page = Number(p[2], 0, 105);
                    Need(!track.Pages.ContainsKey(page), "Duplicate Cataphract DDS page");
                    var entry = new Page { LogicalWidth = Number(p[3], 1, 2048), LogicalHeight = Number(p[4], 1, 2048),
                        Width = Number(p[5], 4, 2048), Height = Number(p[6], 4, 2048),
                        Colour = p[1] + "/" + p[7], ColourHash = Digest(p[8]), Mask = p[1] + "/" + p[9], MaskHash = Digest(p[10]) };
                    Need(p[7] == "page" + page.ToString(CultureInfo.InvariantCulture) + ".dds" && p[9] == "page" + page.ToString(CultureInfo.InvariantCulture) + "_m.dds",
                        "Unexpected Cataphract DDS page filename");
                    Need(entry.Width == (entry.LogicalWidth + 3) / 4 * 4 && entry.Height == (entry.LogicalHeight + 3) / 4 * 4,
                        "Cataphract DDS padding differs from logical page");
                    Expect(entry.Colour, entry.ColourHash); Expect(entry.Mask, entry.MaskHash);
                    entry.ColourFull = Full(entry.Colour); entry.MaskFull = Full(entry.Mask);
                    original.Add(p[1] + "/page" + page.ToString(CultureInfo.InvariantCulture) + ".png", Digest(p[11]));
                    original.Add(p[1] + "/page" + page.ToString(CultureInfo.InvariantCulture) + "_m.png", Digest(p[12]));
                    track.Pages.Add(page, entry);
                }
            }
            Need(tracks.Count == 17 && tracks.Values.Sum(t => t.PairCount) == 106, "Complete17-track/106-pair DDS bank required");
            foreach (var item in tracks)
            {
                Track track = item.Value;
                Need(track.Pages.Count == track.PairCount && Enumerable.Range(0, track.PairCount).All(track.Pages.ContainsKey), "Incomplete Cataphract DDS page sequence");
                Expect(item.Key + "/frames.tsv", track.FramesHash);
                ReadMetadata(item.Key + "/frames.tsv");
            }
            string layout = string.Concat(tracks.OrderBy(t => t.Key, StringComparer.Ordinal).SelectMany(t => t.Value.Pages.OrderBy(p => p.Key)
                .Select(p => t.Key + "\t" + p.Key.ToString(CultureInfo.InvariantCulture) + "\t" + p.Value.LogicalWidth.ToString(CultureInfo.InvariantCulture) +
                    "\t" + p.Value.LogicalHeight.ToString(CultureInfo.InvariantCulture) + "\n")));
            Need(Hash(Utf8.GetBytes(layout)) == LogicalLayout, "Cataphract DDS logical page layout differs from accepted artwork");
            Expect("catalog.tsv", SourceCatalog); ReadMetadata("catalog.tsv");
            ReadMetadata("units.sha256");
            original.Add("units.sha256", inventory["units.sha256"]);
            byte[] reconstructed = Utf8.GetBytes(string.Concat(original.Select(p => p.Value + "\t" + p.Key + "\r\n")));
            Need(Hash(reconstructed) == SourceInventory, "Original Cataphract frame/page inventory differs");
            var expected = new HashSet<string>(original.Keys.Where(p => !p.EndsWith(".png", StringComparison.Ordinal)), StringComparer.Ordinal) { Marker };
            foreach (var track in tracks.Values) foreach (var page in track.Pages.Values) { expected.Add(page.Colour); expected.Add(page.Mask); }
            Need(expected.SetEquals(inventory.Keys), "Unexpected or missing DDS-bank inventory entry");
            ValidateDiskInventory();
            foreach (var track in tracks.Values) foreach (var page in track.Pages.Values) { Header(page, true); Header(page, false); }
        }

        internal void AssertOwner()
        { Need(Thread.CurrentThread.ManagedThreadId == ownerThread, "Cataphract DDS Unity resources belong to their constructing thread"); }

        internal void ValidateTrack(string action, int phases, ArtBank.Row[] rows)
        {
            AssertOwner(); Track track;
            Need(tracks.TryGetValue(action, out track) && track.Phases == phases && rows.Length == phases * 8 && validated.Add(action), "Cataphract DDS track metadata differs");
            var used = new HashSet<int>();
            foreach (var row in rows)
            {
                Page page = null;
                Need(row != null && track.Pages.TryGetValue(row.Page, out page), "Frame selects an absent DDS page");
                Need(row.X >= 0 && row.Y >= 0 && row.W > 0 && row.H > 0 && row.X <= page.LogicalWidth - row.W && row.Y <= page.LogicalHeight - row.H,
                    "Frame exceeds original logical DDS page");
                used.Add(row.Page);
            }
            Need(used.SetEquals(track.Pages.Keys), "Unreferenced Cataphract DDS page");
        }

        internal void ValidateComplete()
        { AssertOwner(); if(complete)return;Need(validated.Count == 17 && validated.SetEquals(tracks.Keys), "Complete validated Cataphract DDS catalog required");complete=true; }

        private Page Lookup(string action, int pageIndex, out Track track)
        {
            AssertOwner(); ValidateComplete(); Page page = null;
            Need(tracks.TryGetValue(action, out track) && track.Pages.TryGetValue(pageIndex, out page), "Unknown Cataphract DDS page request");
            return page;
        }

        // Owner thread only: background workers do only the existing verified read/hash.
        // A page publishes neither texture until both exist; every normal first-use
        // upload participates in the same AppDomain budget as Units and Preview.
        internal bool TryLoadPair(string action, int pageIndex, int frame, out Pair pair)
        {
            pair = null; Track track; Page page = Lookup(action, pageIndex, out track);
            var asyncIo = pageIo as IPrefetchPageIo;
            if (asyncIo == null) { pair = LoadPair(action, pageIndex); return true; }
            // Many renderers can need this same page; only one request/poll per
            // page/frame and no optional path/key work after our upload is spent.
            if(lastUploadFrame == frame || page.LastRequestFrame == frame) return false;
            page.LastRequestFrame = frame;
            if(page.PendingColour == null) asyncIo.Prefetch(page.ColourFull, page.ColourHash, page.Width, page.Height);
            asyncIo.Prefetch(page.MaskFull, page.MaskHash, page.Width, page.Height);
            if(page.FirstRequestFrame < 0) page.FirstRequestFrame = frame;
            bool colour = page.PendingColour == null;
            int state = asyncIo.State(colour ? page.ColourFull : page.MaskFull, colour ? page.ColourHash : page.MaskHash, page.Width, page.Height);
            if (state == FirstUseBudget.Absent || state == FirstUseBudget.Pending) return false;
            if (!FirstUseBudget.TryConsume(frame))
            {
                if (frame - page.FirstRequestFrame <= FirstUseBudget.MaxWaitFrames) return false;
                // Match Units' bounded starvation escape, but still upload at most
                // one Cat texture in this frame and never read/hash synchronously.
                FirstUseBudget.Consume(frame); budgetFallbacks++;
            }
            lastUploadFrame = frame;
            Texture2D mask = null;
            try
            {
                if (colour)
                {
                    if(!asyncIo.TryLoad(page.ColourFull, page.ColourHash, page.Width, page.Height, "CAT_DDS_" + action + "_" + pageIndex + "_colour", out page.PendingColour)) return false;
                    page.PendingColourBytes = DdsTexture.PayloadBytes(page.PendingColour);
                    track.PendingBytes += page.PendingColourBytes;
                    return false;
                }
                if(!asyncIo.TryLoad(page.MaskFull, page.MaskHash, page.Width, page.Height, "CAT_DDS_" + action + "_" + pageIndex + "_mask", out mask)) return false;
                Texture2D completedColour = page.PendingColour;
                long bytes = DdsTexture.PayloadBytes(completedColour) + DdsTexture.PayloadBytes(mask);
                // All fallible construction precedes transfer from the half-pair owner.
                pair = new Pair(completedColour, mask, bytes);
                track.PendingBytes -= page.PendingColourBytes; page.PendingColourBytes = 0;
                page.PendingColour = null; page.FirstRequestFrame = -1; loads++; return true;
            }
            catch { if(mask != null) UnityEngine.Object.Destroy(mask); DropPending(action); throw; }
        }

        internal Pair LoadPair(string action, int pageIndex)
        {
            Track track; Page page = Lookup(action, pageIndex, out track);
            Texture2D colour = page.PendingColour, mask = null;
            if (colour != null) { track.PendingBytes -= page.PendingColourBytes; page.PendingColourBytes = 0; page.PendingColour = null; }
            try
            {
                if (colour == null) colour = pageIo.Load(page.ColourFull, page.ColourHash, page.Width, page.Height, "CAT_DDS_" + action + "_" + pageIndex + "_colour");
                mask = pageIo.Load(page.MaskFull, page.MaskHash, page.Width, page.Height, "CAT_DDS_" + action + "_" + pageIndex + "_mask");
                long bytes = DdsTexture.PayloadBytes(colour) + DdsTexture.PayloadBytes(mask);
                var pair = new Pair(colour, mask, bytes); loads++; return pair;
            }
            catch
            {
                if (mask != null) UnityEngine.Object.Destroy(mask);
                if (colour != null) UnityEngine.Object.Destroy(colour);
                throw;
            }
        }

        internal long PendingBytes(string action)
        {
            AssertOwner();
            if (action != null) return tracks[action].PendingBytes;
            long sum = 0; // 0.1.1.11: a plain checked loop (the same total as Sum, without the boxed enumerator)
            checked { foreach (Track track in tracks.Values) sum += track.PendingBytes; }
            return sum;
        }

        internal void DropPending(string action)
        {
            AssertOwner();
            foreach (var item in tracks)
            {
                if (action != null && item.Key != action) continue;
                foreach (var page in item.Value.Pages.Values)
                {
                    Texture2D pending = page.PendingColour; page.PendingColour = null; page.FirstRequestFrame = -1; page.LastRequestFrame = int.MinValue;
                    item.Value.PendingBytes -= page.PendingColourBytes; page.PendingColourBytes = 0;
                    if (pending != null) UnityEngine.Object.Destroy(pending);
                }
            }
        }

        internal void RecordTrim(long bytes)
        {
            AssertOwner();
            using (ArtOperation operation = ArtEvidence.Begin("cat-dds-trim", "inactive-track"))
            { trims++; trimmedBytes += bytes; operation.Complete(payloadBytes: bytes); }
        }
        internal string Counters()
        {
            AssertOwner(); var dds = DdsTexture.GetStatistics();
            return "format=CATDDS1 metadataBytes=" + metadataBytes + " headerReads=" + headerReads + " pagePairsLoaded=" + loads +
                " pendingColourBytes=" + PendingBytes(null) + " poolRented=" + DdsBufferPool.Rented + " poolReused=" + DdsBufferPool.Reused + " poolFree=" + DdsBufferPool.Free + " firstUseBudgetFallbacks=" + budgetFallbacks + " trimmedTracks=" + trims + " trimmedPayloadBytes=" + trimmedBytes + " reads=" + dds.FileReads + " readBytes=" + dds.FileBytes +
                " hashes=" + dds.HashAttempts + " uploads=" + dds.UploadAttempts + " compressedPayloadBytes=" + dds.UploadedCompressedBytes + " failures=" + dds.Failures;
        }

        private void ReadInventory()
        {
            foreach (string line in ReadLines("sha256.tsv"))
            {
                string[] p = line.Split('\t');
                Need(p.Length == 2 && SafeRelative(p[1]) && p[1] != "sha256.tsv" && !inventory.ContainsKey(p[1]) && inventory.Count < 256,
                    "Invalid Cataphract DDS inventory");
                inventory.Add(p[1], Digest(p[0]));
            }
            Need(inventory.ContainsKey(Marker), "DDS marker is absent from its inventory");
        }
        private string[] ReadMetadata(string relative)
        {
            Need(inventory.ContainsKey(relative), "Unlisted Cataphract DDS metadata");
            byte[] bytes = SmallBytes(relative);
            Need(Hash(bytes) == inventory[relative], "Changed Cataphract DDS metadata " + relative);
            metadataBytes += bytes.Length;
            return Lines(bytes);
        }
        private string[] ReadLines(string relative) { return Lines(SmallBytes(relative)); }
        private byte[] SmallBytes(string relative)
        {
            using (var stream = new FileStream(Full(relative), FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                Need(stream.Length > 0 && stream.Length <= MaxMetadata, "Cataphract DDS metadata extent exceeds its bound");
                byte[] bytes = new byte[(int)stream.Length]; int offset = 0;
                while (offset < bytes.Length) { int count = stream.Read(bytes, offset, bytes.Length - offset); Need(count > 0, "Truncated DDS metadata"); offset += count; }
                Need(stream.ReadByte() == -1, "DDS metadata grew during its read"); return bytes;
            }
        }
        private static string[] Lines(byte[] bytes)
        {
            Need(!(bytes.Length >= 3 && bytes[0] == 239 && bytes[1] == 187 && bytes[2] == 191), "Unexpected DDS metadata byte order marker");
            string text = Utf8.GetString(bytes);
            Need(text.EndsWith("\n", StringComparison.Ordinal) && !text.Contains("\0"), "DDS metadata must have complete text records");
            string[] lines = text.Replace("\r\n", "\n").Split('\n');
            Need(lines.Length <= 12034 && lines[lines.Length - 1] == "" && lines.Take(lines.Length - 1).All(l => l.Length > 0 && l.Length <= 1024 && !l.Contains("\r")), "Invalid bounded DDS metadata records");
            return lines.Take(lines.Length - 1).ToArray();
        }
        private void Header(Page page, bool colour)
        {
            string relative = colour ? page.Colour : page.Mask;
            using (ArtOperation operation = ArtEvidence.Begin("cat-dds-header", relative))
            {
                try
                {
                    pageIo.Inspect(Full(relative), page.Width, page.Height, colour);
                    headerReads++; operation.Complete();
                }
                catch (Exception error) { operation.Fail(error); throw; }
            }
        }
        private void ValidateDiskInventory()
        {
            Need(Directory.GetDirectories(root).Select(Path.GetFileName).OrderBy(p => p, StringComparer.Ordinal).SequenceEqual(tracks.Keys.OrderBy(p => p, StringComparer.Ordinal)), "Unexpected DDS-bank directory");
            var actual = new HashSet<string>(StringComparer.Ordinal);
            foreach (string directory in new[] { root }.Concat(tracks.Keys.Select(t => Path.Combine(root, t))))
            {
                Need((File.GetAttributes(directory) & FileAttributes.ReparsePoint) == 0, "DDS bank contains a redirected directory");
                foreach (string path in Directory.GetFiles(directory))
                {
                    Need((File.GetAttributes(path) & FileAttributes.ReparsePoint) == 0, "DDS bank contains a redirected file");
                    string relative = path.Substring(root.Length + 1).Replace('\\', '/');
                    Need(relative == "sha256.tsv" || inventory.ContainsKey(relative), "Unlisted file in Cataphract DDS bank");
                    actual.Add(relative);
                }
                if (directory != root) Need(Directory.GetDirectories(directory).Length == 0, "Nested DDS bank directory");
            }
            Need(actual.SetEquals(inventory.Keys.Concat(new[] { "sha256.tsv" })), "Missing file in Cataphract DDS bank");
        }
        private void Expect(string relative, string digest)
        { string actual; Need(inventory.TryGetValue(relative, out actual) && actual == digest, "DDS inventory differs from its page/source binding " + relative); }
        private string Full(string relative) { Need(SafeRelative(relative), "Invalid DDS bank relative path"); return Path.Combine(root, relative.Replace('/', Path.DirectorySeparatorChar)); }
        private static bool SafeRelative(string value)
        { return value == Marker || (!string.IsNullOrEmpty(value) && value.Length <= 160 && !Path.IsPathRooted(value) && value.Split('/').All(p => p.Length > 0 && p != "." && p != ".." && p.All(c => c >= 'a' && c <= 'z' || c >= '0' && c <= '9' || c == '_' || c == '.'))); }
        private static bool Name(string value) { return value.Length > 0 && value.Length <= 40 && value.All(c => c >= 'a' && c <= 'z' || c == '_'); }
        private static int Number(string value, int minimum, int maximum)
        { int result; Need(int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out result) && result >= minimum && result <= maximum && value == result.ToString(CultureInfo.InvariantCulture), "Invalid DDS metadata integer"); return result; }
        private static string Digest(string value)
        { Need(value.Length == 64 && value.Any(c => c != '0') && value.All(c => c >= '0' && c <= '9' || c >= 'a' && c <= 'f'), "Invalid DDS metadata digest"); return value; }
        private static string[] Fields(string line, int count, string tag)
        { string[] fields = line.Split('\t'); Need(fields.Length == count && fields[0] == tag, "Unexpected DDS metadata record shape"); return fields; }
        private static string Hash(byte[] bytes)
        { using (var sha = FastHash.Create()) return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", "").ToLowerInvariant(); }
        private static void Need(bool value, string message) { if (!value) throw new InvalidDataException(message + "."); }
    }
}
#endif
