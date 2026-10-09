using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using ByzantineUnits;

internal static class VanguardVoiceChecks
{
    internal static void Check(string game, string units, string artRoot, string layout, Action<bool, string> report)
    {
        string troops = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "StreamingAssets", "EnglishSpeech", "Troops");
        if (Directory.Exists(troops))
        {
            string[] native = Directory.GetFiles(troops, "Bedouin_*.wav").Select(Path.GetFileName).ToArray();
            report(native.Length == 23 && native.OrderBy(n => n, StringComparer.Ordinal).SequenceEqual(
                VanguardVoiceNames.Native.OrderBy(n => n, StringComparer.Ordinal)),
                "Vanguard voice table covers all 23 installed Bedouin files, preserving spelling");
            bool maps = native.All(n => new[] { n, @"fx\speech\" + n.ToLowerInvariant(), "fx/speech/" + n.ToUpperInvariant() }
                .All(path => VanguardVoiceNames.TryMapNative(path, out string clip) &&
                    clip == "Vanguard_" + n.Substring("Bedouin_".Length)));
            report(maps, "Every Bedouin speech path maps to its matching Vanguard recording in either case and slash style");
        }
        report(new[] { "Sword_s1.wav", "Pike_S1.wav", "Bedouin_S7.wav", "Bedouin_S1.wav.bak",
                      "Vanguard_Recruit1.wav", "Vanguard_s1.wav", "", null }
            .All(n => !VanguardVoiceNames.TryMapNative(n, out _)),
            "Unknown Bedouin entries, stock other-unit families and recruitment never enter the Vanguard native mapping");

        string dat = layout == "installed" ? Path.Combine(artRoot, "..", "VanguardVoices.dat")
            : Path.Combine(artRoot, "audio", "VanguardVoices.dat");
        if (!File.Exists(dat)) { Console.WriteLine("INFO Vanguard voice pack not built/installed; Bedouin speech remains."); return; }
        byte[] raw = File.ReadAllBytes(dat);
        VanguardVoicePack pack;
        try { pack = VanguardVoicePack.Parse(raw); }
        catch (Exception ex) { report(false, "Vanguard voice pack rejected: " + ex.Message); return; }
        report(VanguardVoiceNames.Required.All(pack.Contains) && pack.Count == 23 + (pack.Contains(VanguardVoiceNames.Recruit) ? 1 : 0),
            "Vanguard pack loads with the production parser and contains every required clip");
        byte[] badMagic = (byte[])raw.Clone();
        Encoding.ASCII.GetBytes("VRNGVOX1").CopyTo(badMagic, 0);
        byte[] badCount = (byte[])raw.Clone();
        BitConverter.GetBytes(22).CopyTo(badCount, 8);
        report(Rejects(raw.Take(raw.Length - 1).ToArray()) && Rejects(raw.Concat(new byte[] { 0 }).ToArray()) &&
            Rejects(badMagic) && Rejects(badCount),
            "Vanguard production parser rejects truncated data, trailing bytes, wrong-unit packs and missing clips");
        if (layout == "source")
        {
            using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.ChangeExtension(dat, ".json")));
            report(manifest.RootElement.GetProperty("containerSHA256").GetString() ==
                Convert.ToHexString(SHA256.HashData(raw)).ToLowerInvariant() &&
                manifest.RootElement.GetProperty("clips").GetInt32() == pack.Count,
                "Vanguard manifest records the actual pack checksum and clip count");
        }
        string masters = Path.GetFullPath(Path.Combine(units, "..", "..", "art", "vanguard", "audio"));
        if (!Directory.Exists(masters) || Directory.GetFiles(masters, "Vanguard_*.wav").Length == 0)
        {
            Console.WriteLine("INFO Vanguard WAV masters absent beside this build source.");
            return;
        }
        bool identical = Directory.GetFiles(masters, "Vanguard_*.wav").Length == pack.Count;
        foreach (string name in pack.Names)
        {
            string path = Path.Combine(masters, name);
            if (!File.Exists(path)) { identical = false; continue; }
            var wav = VoiceChecks.ReadWav(path);
            VanguardVoicePack.Entry entry = pack.Get(name);
            identical &= wav.Rate == entry.Rate && wav.Channels == entry.Channels && wav.Bits == 16 &&
                entry.Samples == wav.Pcm.Length / 2 && pack.DecodePcm(name).AsSpan().SequenceEqual(wav.Pcm);
        }
        report(identical, "Vanguard runtime decoder reproduces all WAV masters byte for byte, including recruitment");
    }

    private static bool Rejects(byte[] raw)
    {
        try { VanguardVoicePack.Parse(raw); return false; }
        catch (InvalidDataException) { return true; }
    }
}

