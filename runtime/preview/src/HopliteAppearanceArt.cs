using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using ByzantineStartupArt;
using ByzantineStartupHash;
using ByzantineTroopDds;
using UnityEngine;

namespace ByzantinePreview
{
    internal sealed class HopliteAppearanceTracks
    {
        internal FileArt Main, Alert, Rest, Dig, Run, Ladder, Attack, Combat;
    }

    /// <summary>All appearance tracks are checked before allocating variant art.</summary>
    internal sealed class HopliteAppearanceArt
    {
        private readonly HopliteAppearanceTracks[] tracks = new HopliteAppearanceTracks[HopliteAppearance.Count];
        internal HopliteAppearanceTracks ForGlobal(int global) => tracks[HopliteAppearance.ForGlobal(global)];
        internal HopliteAppearanceTracks Default => tracks[0];
        /// <summary>PERF-02 (0.1.18.2): every appearance, for indexing page directories once at install.</summary>
        internal IEnumerable<HopliteAppearanceTracks> All => tracks;
        internal static readonly CarrierFile RunFile = new CarrierFile("body_pikeman_run", "GM_BODY_PIKEMAN", 40, 127);
        internal static readonly CarrierFile AttackFile = new CarrierFile("body_pikeman_attack", "GM_BODY_PIKEMAN", 40, HopliteAttackSequence.TotalSlots - 1);
        internal static readonly CarrierFile CombatFile = new CarrierFile("body_pikeman_combat", "GM_BODY_PIKEMAN", 40, HopliteCombatSequence.TotalSlots - 1);
        private static readonly CarrierFile[] Files = { PreviewCatalog.Units[0].Files[0],
            PreviewCatalog.HopliteAlertFile, PreviewCatalog.HopliteRestFile,
            PreviewCatalog.HopliteDigFile, RunFile, PreviewCatalog.HopliteLadderFile };

        internal static HopliteAppearanceArt Load(string directory, PreviewUnit unit, Shader shader)
        {
            string marker = Path.Combine(directory, "appearances.txt");
            if (!File.Exists(marker)) return null;
            var expected = new List<string> { "hoplite_appearances/1" };
            for (int i = 0; i < HopliteAppearance.Count; i++) expected.Add(i + "\t" + HopliteAppearance.DirectoryName(i));
            string[] rows = File.ReadAllText(marker).Replace("\r\n", "\n").TrimEnd('\n').Split('\n');
            if (rows.Length != expected.Count) throw new InvalidDataException("Incomplete Hoplite appearance index.");
            for (int i = 0; i < rows.Length; i++) if (rows[i] != expected[i])
                throw new InvalidDataException("Hoplite appearance order does not match the stable identity selector.");
            VerifyHashes(directory);
            bool attacks = Directory.Exists(Path.Combine(directory, "variants", HopliteAppearance.DirectoryName(0), AttackFile.Name));
            bool combat = Directory.Exists(Path.Combine(directory, "variants", HopliteAppearance.DirectoryName(0), CombatFile.Name));
            for (int index = 0; index < HopliteAppearance.Count; index++)
            {
                string folder = Path.Combine(directory, "variants", HopliteAppearance.DirectoryName(index), AttackFile.Name);
                if (Directory.Exists(folder) != attacks) throw new InvalidDataException("Partial Hoplite attack appearance package.");
                folder = Path.Combine(directory, "variants", HopliteAppearance.DirectoryName(index), CombatFile.Name);
                if (Directory.Exists(folder) != combat) throw new InvalidDataException("Partial Hoplite combat appearance package.");
            }
            // Preparing the entire bundle first avoids registering any frame from a
            // rejected package. Release preserves tombstones for published frames.
            var files = new List<CarrierFile>(Files);
            if (attacks) files.Add(AttackFile);
            if (combat) files.Add(CombatFile);
            var prepared = new DemandLoader.PreparedAppearance[HopliteAppearance.Count][];
            for (int index = 0; index < prepared.Length; index++)
            {
                string folder = Path.Combine(directory, "variants", HopliteAppearance.DirectoryName(index));
                var bank = new DemandLoader.PreparedAppearance[files.Count];
                for (int track = 0; track < bank.Length; track++)
                {
                    CarrierFile file = files[track];
                    bank[track] = DemandLoader.PrepareAppearance(Path.Combine(folder, file.Name), unit, file, shader);
                }
                prepared[index] = bank;
            }

            var result = new HopliteAppearanceArt();
            var made = new List<FileArt>();
            try
            {
                for (int i = 0; i < HopliteAppearance.Count; i++)
                {
                    DemandLoader.PreparedAppearance[] bank = prepared[i];
                    var bundle = new HopliteAppearanceTracks();
                    bundle.Main = Publish(bank[0], made);
                    bundle.Alert = Publish(bank[1], made);
                    bundle.Rest = Publish(bank[2], made);
                    bundle.Dig = Publish(bank[3], made);
                    bundle.Run = Publish(bank[4], made);
                    bundle.Ladder = Publish(bank[5], made);
                    int next = Files.Length;
                    if (attacks) bundle.Attack = Publish(bank[next++], made);
                    if (combat) bundle.Combat = Publish(bank[next], made);
                    prepared[i] = null;
                    result.tracks[i] = bundle;
                }
                return result;
            }
            catch { Release(made); throw; }
        }

        private static FileArt Publish(DemandLoader.PreparedAppearance prepared, List<FileArt> made)
        {
            FileArt art = DemandLoader.PublishAppearance(prepared);
            made.Add(art);
            return art;
        }

        // Validate the exact parsed table before the loader registers its frame objects.
        // The bundle becomes visible only after every appearance track has succeeded.
        internal static bool IsCompleteTrack(CarrierFile file, List<FrameEntry> frames)
        {
            switch (file.Name)
            {
                case "body_pikeman": return CompleteMain(frames);
                case "body_pikeman_alert": return HopliteAlertSequence.IsCompleteAtlas(frames);
                case "body_pikeman_rest": return HopliteRestSequence.IsCompleteAtlas(frames);
                case "body_pikeman_dig": return HopliteDigSequence.IsCompleteAtlas(frames);
                case "body_pikeman_run": return HopliteRunSequence.IsCompleteAtlas(frames);
                case "body_pikeman_ladder": return HopliteLadderSequence.IsCompleteAtlas(frames);
                case "body_pikeman_attack": return HopliteAttackSequence.IsCompleteAtlas(frames);
                case "body_pikeman_combat": return HopliteCombatSequence.IsCompleteAtlas(frames);
                default: return false;
            }
        }

        private static bool CompleteMain(List<FrameEntry> frames)
        {
            if (frames.Count != 1270) return false;
            var seen = new HashSet<(int, bool)>();
            foreach (FrameEntry f in frames)
            {
                bool valid = f.Alternate ? f.Slot >= 0 && f.Slot <= 127
                    : f.Slot >= 0 && (f.Slot <= 253 || (f.Slot >= 290 && f.Slot <= 1177));
                if (!valid || !seen.Add((f.Slot, f.Alternate))) return false;
            }
            return true;
        }

        private static void VerifyHashes(string root)
        {
            string resolved = Path.GetFullPath(root) + Path.DirectorySeparatorChar;
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string line in File.ReadAllLines(Path.Combine(root, "assets.sha256")))
            {
                string[] parts = line.Split('\t');
                if (parts.Length != 2 || parts[0].Length != 64 || !seen.Add(parts[1]))
                    throw new InvalidDataException("Invalid appearance asset hash inventory.");
                string path = Path.GetFullPath(Path.Combine(root, parts[1]));
                if (!path.StartsWith(resolved, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Appearance hash path escapes its unit folder.");
                if (string.Equals(Path.GetExtension(path), ".dds", StringComparison.OrdinalIgnoreCase))
                {
                    // The release-bound index owns the identity; the editable inventory cannot relearn bytes.
                    TrustedPageIndex.PageIdentity page = TrustedPageIndex.Resolve(path);
                    if (!string.Equals(page.Hash, parts[0], StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Appearance page declaration differs from its frozen identity: " + parts[1]);
                    ArtOperation header = ArtScopeGuard.Begin("header-read", path);
                    try
                    {
                        using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                        {
                            byte[] prefix = DdsHeader.ReadPrefix(stream);
                            DdsInfo info = DdsHeader.Validate(prefix, stream.Length, path);
                            TrustedPageIndex.Dimensions(page, info.Width, info.Height);
                            ArtScopeGuard.Complete(header, prefix.LongLength, 0);
                        }
                    }
                    catch (Exception error) { ArtScopeGuard.Fail(header, error); throw; }
                    finally { ArtScopeGuard.Dispose(header); }
                    // Full ReadVerified still checks the frozen hash before any first-use upload/publication.
                    continue;
                }
                using (SHA256 sha = FastHash.Create())
                using (FileStream stream = File.OpenRead(path))
                    if (!string.Equals(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", ""),
                        parts[0], StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Appearance asset hash mismatch: " + parts[1]);
            }
            foreach (string file in Directory.GetFiles(Path.Combine(root, "variants"), "*", SearchOption.AllDirectories))
                if (!seen.Contains(file.Substring(resolved.Length)))
                    throw new InvalidDataException("Unrecorded appearance asset: " + file);
        }

        internal void Dispose() { var made = new List<FileArt>(); foreach (var b in tracks)
            if (b != null) { made.AddRange(new[] { b.Main, b.Alert, b.Rest, b.Dig, b.Run, b.Ladder }); if (b.Attack != null) made.Add(b.Attack); if (b.Combat != null) made.Add(b.Combat); } Release(made); }
        private static void Release(List<FileArt> files)
        {
            // Deferred art (0fcff847): the demand loader owns what it allocated.
            DemandLoader.Release(files);
        }
    }
}
