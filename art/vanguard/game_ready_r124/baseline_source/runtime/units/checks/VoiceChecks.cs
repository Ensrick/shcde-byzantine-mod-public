using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using ByzantineUnits;

namespace UnityEngine
{
    /// <summary>Stand-in so ByzantineVoiceApi.cs compiles offline; the checks never build a real clip.</summary>
    public sealed class AudioClip
    {
        public AudioClip(string name) { Name = name; }
        public string Name { get; }
    }
}

/// <summary>
/// The Varangian voice route, offline: the ByzantineVoiceApi registry; the closed Sword_ to Varangian_
/// table against the installed game's speech files, its native speech table and the WAV masters; and
/// VarangianVoices.dat, decoded by the plugin's own parser and compared with the masters byte for byte.
/// The masters are read only when these checks run from the repo (art\ beside runtime\units), never
/// from install.ps1's export, which reads nothing outside its export and the art root. A source that
/// is not there (the release build's staging game, an export) is reported as INFO and skipped, as the
/// pack itself is optional.
/// </summary>
internal static class VoiceChecks
{
    private const string Marker = "byzvoice:"; // ByzantinePreview's queued prefix (HopliteAudioRuntime.SharedMarker)

    internal static void Check(string game, string units, string artRoot, string layout, Action<bool, string> report)
    {
        CheckApi(report);
        string masters = FindMasters(units);
        Console.WriteLine("INFO Varangian WAV masters: " + (masters ?? "not found (no art\\varangian\\audio beside this source)"));
        CheckNames(game, masters, report);
        CheckPack(artRoot, layout, masters, report);
        CheckSource(units, report);
    }

    private static void CheckApi(Action<bool, string> report)
    {
        var asked = new List<(int Unit, string File)>();
        Func<int, string, string> resolve = (unit, file) => { asked.Add((unit, file)); return unit == 7 ? "Test_clip1.wav" : null; };
        Func<string, UnityEngine.AudioClip> load = name => new UnityEngine.AudioClip(name);
        report(!ByzantineVoiceApi.RegisterFamily("Te st_", "Checks", resolve, load) &&
               !ByzantineVoiceApi.RegisterFamily("", "Checks", resolve, load) &&
               !ByzantineVoiceApi.RegisterFamily("Test_", " ", resolve, load) &&
               !ByzantineVoiceApi.RegisterFamily("Test_", "Checks", null, load) &&
               !ByzantineVoiceApi.RegisterFamily("Test_", "Checks", resolve, null),
            "Voice API: a malformed prefix, owner or callback is refused");
        report(ByzantineVoiceApi.RegisterFamily("Test_", "Checks", resolve, load) &&
               ByzantineVoiceApi.RegisterFamily("Test_", "Checks", resolve, load) &&
               !ByzantineVoiceApi.RegisterFamily("test_", "OtherMod", (unit, file) => "Hijack.wav", load) &&
               !ByzantineVoiceApi.RegisterFamily("Test_x", "Checks", resolve, load) &&
               !ByzantineVoiceApi.RegisterFamily("Tes", "Checks", resolve, load),
            "Voice API: the owner may register its family again; another owner and overlapping prefixes are refused");
        report(ByzantineVoiceApi.Handles(@"fx\speech\test_s1.wav") && ByzantineVoiceApi.Handles("TEST_m2.wav") &&
               !ByzantineVoiceApi.Handles(@"fx\speech\pike_s1.wav") && !ByzantineVoiceApi.Handles("hoplite:Hoplite_S1.wav") &&
               !ByzantineVoiceApi.Handles(@"fx\speech\") && !ByzantineVoiceApi.Handles(null),
            "Voice API: a family handles only native files starting with its prefix, in any case and folder");

        string token = ByzantineVoiceApi.Resolve(7, @"fx\speech\test_s1.wav");
        bool kept = ByzantineVoiceApi.Resolve(8, @"fx\speech\test_s1.wav") == null &&
                    ByzantineVoiceApi.Resolve(0, @"fx\speech\test_s1.wav") == null &&
                    ByzantineVoiceApi.Resolve(7, @"fx\speech\pike_s1.wav") == null;
        report(token == "Test_|Test_clip1.wav" && kept && asked.Count == 2 &&
               asked[0] == (7, @"fx\speech\test_s1.wav") && asked[1].Unit == 8,
            "Voice API: the resolver sees the speaking unit and the queued file; a null answer, no speaker or an " +
            "unhandled file keeps the native clip");
        UnityEngine.AudioClip clip = ByzantineVoiceApi.LoadClip(token);
        report(clip != null && clip.Name == "Test_clip1.wav" && ByzantineVoiceApi.LoadClip("Other_|Test_clip1.wav") == null &&
               ByzantineVoiceApi.LoadClip("Test_clip1.wav") == null && ByzantineVoiceApi.LoadClip("Test_|..\\x.wav") == null &&
               ByzantineVoiceApi.LoadClip(null) == null,
            "Voice API: a token loads only from its own family's pack");

        ByzantineVoiceApi.RegisterFamily("Test_", "Checks", (unit, file) => "bad name.wav", load);
        bool badName = ByzantineVoiceApi.Resolve(7, "Test_s1.wav") == null;
        ByzantineVoiceApi.RegisterFamily("Test_", "Checks", (unit, file) => new string('a', 39) + ".wav", load);
        bool tooLong = ByzantineVoiceApi.Resolve(7, "Test_s1.wav") == null;
        ByzantineVoiceApi.RegisterFamily("Test_", "Checks", (unit, file) => new string('a', 38) + ".wav", load);
        string longest = ByzantineVoiceApi.Resolve(7, "Test_s1.wav");
        report(badName && tooLong && longest != null && longest.Length == ByzantineVoiceApi.MaxTokenLength &&
               Marker.Length + ByzantineVoiceApi.MaxTokenLength < 64,
            $"Voice API: tokens are plain ASCII names of at most {ByzantineVoiceApi.MaxTokenLength} characters, so the " +
            $"queued \"{Marker}\" marker ({Marker.Length + ByzantineVoiceApi.MaxTokenLength} at most) fits the native 64-byte speech buffer");
    }

    private static string FindMasters(string units)
    {
        string masters = Path.GetFullPath(Path.Combine(units, "..", "..", "art", "varangian", "audio"));
        return Directory.Exists(masters) && Directory.GetFiles(masters, "Varangian_*.wav").Length > 0 ? masters : null;
    }

    private static void CheckNames(string game, string masters, Action<bool, string> report)
    {
        string[] required = VarangianVoiceNames.Required;
        report(VarangianVoiceNames.Native.Length == 19 && required.Length == 19 &&
               required.Distinct(StringComparer.OrdinalIgnoreCase).Count() == 19 &&
               required.All(c => c.StartsWith(VarangianVoiceNames.ClipPrefix, StringComparison.Ordinal)) &&
               !required.Contains(VarangianVoiceNames.Recruit, StringComparer.OrdinalIgnoreCase) &&
               VarangianVoiceNames.IsExpected(VarangianVoiceNames.Recruit),
            "Varangian voice table: 19 native Sword lines, each to its own recording; Recruit1 is optional and no native line maps to it");
        report(!Maps(@"fx\speech\pike_s1.wav") && !Maps("Null.wav") && !Maps("hoplite:Hoplite_S1.wav") &&
               !Maps(@"fx\speech\sword_atks1.wav") && !Maps("Sword_s7.wav") && !Maps("Sword_s1.wav.bak") &&
               !Maps("Varangian_s1.wav") && !Maps("") && !Maps(null),
            "Varangian voice table: other units' files, sword_atks, unknown numbers and marker strings keep the native clip");

        // The masters folder when it is here, else the table itself, says which recordings exist.
        var recorded = new HashSet<string>(masters != null
            ? Directory.GetFiles(masters, "Varangian_*.wav").Select(Path.GetFileName)
            : required, StringComparer.Ordinal);
        if (masters != null)
            report(recorded.Where(m => !string.Equals(m, VarangianVoiceNames.Recruit, StringComparison.OrdinalIgnoreCase))
                       .ToHashSet(StringComparer.Ordinal).SetEquals(required),
                $"The {recorded.Count} Varangian_ masters are exactly the table's 19 recordings" +
                (recorded.Contains(VarangianVoiceNames.Recruit) ? " plus Recruit1" : " (Recruit1 not recorded yet)"));

        string data = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data");
        string troops = Path.Combine(data, "StreamingAssets", "EnglishSpeech", "Troops");
        if (!Directory.Exists(troops)) Console.WriteLine("INFO no game speech folder at " + troops + "; installed Sword_ files not checked.");
        else
        {
            string[] swords = Directory.GetFiles(troops, "Sword_*.wav").Select(Path.GetFileName).OrderBy(n => n, StringComparer.Ordinal).ToArray();
            int withMaster = 0;
            var wrong = new List<string>();
            foreach (string sword in swords)
            {
                string master = recorded.FirstOrDefault(m => string.Equals(m,
                    VarangianVoiceNames.ClipPrefix + sword.Substring(VarangianVoiceNames.NativePrefix.Length), StringComparison.OrdinalIgnoreCase));
                if (master == null)
                {
                    if (Maps(sword)) wrong.Add(sword + " maps without a master");
                    continue;
                }
                withMaster++;
                // As the folder spells it, and as the native generator queues it (fx\speech\, lower case).
                foreach (string queued in new[] { sword, @"fx\speech\" + sword.ToLowerInvariant(), "fx/speech/" + sword.ToUpperInvariant() })
                    if (!VarangianVoiceNames.TryMapNative(queued, out string clip) || clip != master)
                        wrong.Add(queued + " -> " + (clip ?? "native") + ", expected " + master);
            }
            report(wrong.Count == 0 && withMaster == 19,
                $"Every installed Sword_*.wav with a Varangian_ master maps to that master ({withMaster} of {swords.Length}), " +
                @"also as the native queue spells it (fx\speech\, lower case)" + (wrong.Count == 0 ? "" : ": " + string.Join("; ", wrong)));
            report(VarangianVoiceNames.Native.All(n => swords.Contains(n, StringComparer.OrdinalIgnoreCase)),
                "Every Sword line in the Varangian table is an installed game speech file");
        }

        string dll = Path.Combine(data, "Plugins", "x86_64", "CrusaderDE.dll");
        if (!File.Exists(dll)) Console.WriteLine("INFO no " + dll + "; the native speech table's names are not checked.");
        else
        {
            string image = Encoding.Latin1.GetString(File.ReadAllBytes(dll));
            string[] native = Regex.Matches(image, @"(?i)\bsword_[a-z0-9]+\.wav").Select(m => m.Value)
                .Distinct(StringComparer.OrdinalIgnoreCase).OrderBy(n => n, StringComparer.Ordinal).ToArray();
            var mapped = new List<string>();
            var kept = new List<string>();
            bool agree = native.Length > 0;
            foreach (string name in native)
            {
                bool has = recorded.Contains(VarangianVoiceNames.ClipPrefix + name.Substring(VarangianVoiceNames.NativePrefix.Length),
                    StringComparer.OrdinalIgnoreCase);
                bool maps = VarangianVoiceNames.TryMapNative(@"fx\speech\" + name, out string clip);
                agree &= has == maps && (!maps || recorded.Contains(clip));
                (maps ? mapped : kept).Add(name);
            }
            report(agree && mapped.Count == 19,
                $"Native speech table (CrusaderDE.dll): {mapped.Count} of {native.Length} sword_*.wav names map, each to its master; " +
                $"kept native: {string.Join(", ", kept)}");
        }
    }

    private static bool Maps(string name) => VarangianVoiceNames.TryMapNative(name, out _);

    private static void CheckPack(string artRoot, string layout, string masters, Action<bool, string> report)
    {
        string dat = Path.GetFullPath(layout == "source"
            ? Path.Combine(artRoot, "audio", VarangianVoicesPackFile)
            : Path.Combine(artRoot, "..", VarangianVoicesPackFile));
        if (!File.Exists(dat))
        {
            Console.WriteLine($"INFO no {dat}; the plugin keeps the Swordsman voice for Varangians.");
            return;
        }
        byte[] raw = File.ReadAllBytes(dat);
        VarangianVoicePack pack;
        try { pack = VarangianVoicePack.Parse(raw); }
        catch (Exception ex)
        {
            report(false, $"{VarangianVoicesPackFile} does not load: {ex.Message}");
            return;
        }
        bool recruit = pack.Contains(VarangianVoiceNames.Recruit);
        report(VarangianVoiceNames.Required.All(pack.Contains) && pack.Count == 19 + (recruit ? 1 : 0),
            $"{VarangianVoicesPackFile} loads with the plugin's parser: {pack.Count} recordings, all 19 required" +
            (recruit ? " and Recruit1" : ", no Recruit1 yet"));
        byte[] hopliteMagic = (byte[])raw.Clone();
        Encoding.ASCII.GetBytes("HPLTVOX1").CopyTo(hopliteMagic, 0);
        byte[] fewer = (byte[])raw.Clone();
        BitConverter.GetBytes(18).CopyTo(fewer, 8);
        report(Rejects(raw.Take(raw.Length - 1).ToArray()) && Rejects(raw.Concat(new byte[] { 0 }).ToArray()) &&
               Rejects(raw.Take(12).ToArray()) && Rejects(hopliteMagic) && Rejects(fewer),
            $"{VarangianVoicesPackFile}: truncation, a trailing byte, a missing recording and the Hoplite pack's magic are rejected");

        if (layout == "source")
        {
            string json = Path.ChangeExtension(dat, ".json");
            string sha = Convert.ToHexString(SHA256.HashData(raw)).ToLowerInvariant();
            bool recorded = false;
            if (File.Exists(json))
            {
                using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(json));
                recorded = manifest.RootElement.GetProperty("containerSHA256").GetString() == sha &&
                           manifest.RootElement.GetProperty("clips").GetInt32() == pack.Count;
            }
            report(recorded, $"{Path.GetFileName(json)} records this pack's SHA-256 {sha[..12]} and clip count (install.ps1 checks the copy against it)");
        }

        if (masters == null)
        {
            Console.WriteLine($"INFO {VarangianVoicesPackFile} not compared with its WAV masters: none beside this source.");
            return;
        }
        bool same = true;
        long bytes = 0;
        var differ = new List<string>();
        foreach (string name in pack.Names)
        {
            string path = Path.Combine(masters, name);
            if (!File.Exists(path)) { differ.Add(name + " has no master"); same = false; continue; }
            (int rate, int channels, int bits, byte[] pcm) = ReadWav(path);
            VarangianVoicePack.Entry entry = pack.Get(name);
            byte[] decoded = pack.DecodePcm(name);
            bool match = bits == 16 && entry.Rate == rate && entry.Channels == channels &&
                         entry.Samples == pcm.Length / 2 && decoded.AsSpan().SequenceEqual(pcm);
            if (!match) differ.Add(name);
            same &= match;
            bytes += pcm.Length;
        }
        report(same && pack.Count == Directory.GetFiles(masters, "Varangian_*.wav").Length,
            $"{VarangianVoicesPackFile} decodes to every WAV master byte for byte ({pack.Count} clips, {bytes:N0} PCM bytes)" +
            (differ.Count == 0 ? "" : ": differs " + string.Join(", ", differ)));
        byte[] rebuilt = Build(masters, pack.Names);
        report(rebuilt.AsSpan().SequenceEqual(raw),
            $"Rebuilding {VarangianVoicesPackFile} from the masters reproduces it byte for byte ({raw.Length:N0} bytes)");
    }

    private const string VarangianVoicesPackFile = "VarangianVoices.dat";

    private static bool Rejects(byte[] data)
    {
        try { VarangianVoicePack.Parse(data); return false; }
        catch (InvalidDataException) { return true; }
    }

    /// <summary>art/varangian/audio/build_voice_pack.py's container, written independently of it.</summary>
    private static byte[] Build(string masters, IReadOnlyList<string> names)
    {
        byte[] key = SHA256.HashData(Encoding.UTF8.GetBytes("ByzantineMod/VarangianVoices/v1"));
        using var output = new MemoryStream();
        using var writer = new BinaryWriter(output);
        writer.Write(Encoding.ASCII.GetBytes("VRNGVOX1"));
        writer.Write(names.Count);
        foreach (string name in names)
        {
            (int rate, int channels, _, byte[] pcm) = ReadWav(Path.Combine(masters, name));
            byte[] label = Encoding.ASCII.GetBytes(name);
            byte[] nonce = SHA256.HashData(label.Concat(pcm).ToArray())[..16];
            byte[] encoded = (byte[])pcm.Clone();
            for (int offset = 0; offset < encoded.Length; offset += 32)
            {
                byte[] block = SHA256.HashData(key.Concat(nonce).Concat(BitConverter.GetBytes(offset / 32)).ToArray());
                for (int i = 0; i < Math.Min(32, encoded.Length - offset); i++) encoded[offset + i] ^= block[i];
            }
            writer.Write((ushort)label.Length);
            writer.Write(label);
            writer.Write(rate);
            writer.Write((ushort)channels);
            writer.Write(pcm.Length / 2 / channels);
            writer.Write(nonce);
            writer.Write(encoded.Length);
            writer.Write(encoded);
        }
        writer.Flush();
        return output.ToArray();
    }

    /// <summary>A RIFF WAVE file's format and data chunk.</summary>
    internal static (int Rate, int Channels, int Bits, byte[] Pcm) ReadWav(string path)
    {
        byte[] b = File.ReadAllBytes(path);
        if (b.Length < 12 || Encoding.ASCII.GetString(b, 0, 4) != "RIFF" || Encoding.ASCII.GetString(b, 8, 4) != "WAVE")
            throw new InvalidDataException("Not a RIFF WAVE file: " + path);
        int rate = 0, channels = 0, bits = 0, format = 0;
        byte[] pcm = null;
        for (int position = 12; position + 8 <= b.Length;)
        {
            string id = Encoding.ASCII.GetString(b, position, 4);
            int size = BitConverter.ToInt32(b, position + 4), body = position + 8;
            if (size < 0 || body + size > b.Length) throw new InvalidDataException("Truncated WAV chunk " + id + ": " + path);
            if (id == "fmt ")
            {
                format = BitConverter.ToUInt16(b, body);
                channels = BitConverter.ToUInt16(b, body + 2);
                rate = BitConverter.ToInt32(b, body + 4);
                bits = BitConverter.ToUInt16(b, body + 14);
            }
            else if (id == "data") pcm = b[body..(body + size)];
            position = body + size + (size & 1);
        }
        if (format != 1 || pcm == null) throw new InvalidDataException("Not a PCM WAV: " + path);
        return (rate, channels, bits, pcm);
    }

    /// <summary>The Unity-bound route cannot run offline; assert the lines that carry its safety rules.</summary>
    private static void CheckSource(string units, Action<bool, string> report)
    {
        string voices = File.ReadAllText(Path.Combine(units, "src", "VarangianVoices.cs"));
        string plugin = File.ReadAllText(Path.Combine(units, "src", "UnitsPlugin.cs"));
        string placement = File.ReadAllText(Path.Combine(units, "src", "UnitPlacement.cs"));
        report(voices.Contains("if (GameNetworkAPI.IsMultiplayerGame() ||") &&
               voices.Contains("UnitVariant variant = placement.LiveLocalVariant(unitId);") &&
               voices.Contains("return variant != null && variant.Key == VarangianKey ? clip : null;") &&
               Regex.IsMatch(placement, @"LiveLocalVariant\(int unitId\)[\s\S]*?r_AliveState != AliveState\.IsAlive[\s\S]*?GetLocalPlayerId\(\)[\s\S]*?" +
                   @"identities\.TryGet\(\(int\)unit->r_GlobalId, out UnitVariant variant\) \|\| \(int\)unit->r_UnitChimp != variant\.Chimp"),
            "Varangian voice answers only for a live, local-owned carrier with an exact Varangian tag, in single player");
        report(plugin.Contains("if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == \"byzantine:varangian\"))") &&
               plugin.Contains("VarangianVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));"),
            "Varangian voice registers only outside batch mode, only while a Varangian atlas is live, from the plugin folder");
        report(voices.Contains("!route.placement.IsLocalVoiceRecruitmentIdentity(item.Unit, item.Global, VarangianKey, item.Paid)") &&
               voices.Contains("route.pending.Clear();") && voices.Contains("TotalSeconds < 1.25") &&
               plugin.Contains("VarangianVoices.Tick();") &&
               placement.Contains("VarangianVoices.QueueRecruitment(unitId, globalId, variant, true);") &&
               placement.Contains("VarangianVoices.QueueRecruitment(id, global, variant, false);") &&
               placement.Contains("VarangianVoices.ClearPendingRecruitment();"),
            "Varangian recruitment uses verified paid/editor identity, main-thread recheck, cooldown, burst coalescing and unload cleanup");
    }
}
