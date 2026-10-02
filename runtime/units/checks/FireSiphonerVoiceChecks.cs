using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using ByzantineUnits;

internal static class FireSiphonerVoiceChecks
{
    internal static void Check(string game, string units, string artRoot, string layout, Action<bool, string> report)
    {
        string voices = File.ReadAllText(Path.Combine(units, "src", "FireSiphonerVoices.cs"));
        string plugin = File.ReadAllText(Path.Combine(units, "src", "UnitsPlugin.cs"));
        string placement = File.ReadAllText(Path.Combine(units, "src", "UnitPlacement.cs"));
        report(voices.Contains("if (GameNetworkAPI.IsMultiplayerGame() ||") &&
               voices.Contains("UnitVariant variant = placement.LiveLocalVariant(unitId);") &&
               voices.Contains("return variant != null && variant.Key == FireSiphonerKey ? clip : null;") &&
               plugin.Contains("if (!Application.isBatchMode && loaded.Exists(art => art.Variant.Key == \"byzantine:fire_siphoner\"))") &&
               plugin.Contains("FireSiphonerVoices.TryRegister(logSource, placement, Path.GetDirectoryName(unitsDirectory));"),
            "Fire Siphoner speech uses exact live local identity in single player and registers only with its live atlas");
        report(voices.Contains("!route.placement.IsLocalVoiceRecruitmentIdentity(item.Unit, item.Global, FireSiphonerKey, item.Paid)") &&
               voices.Contains("route.pending.Clear();") && voices.Contains("TotalSeconds < 1.25") &&
               plugin.Contains("FireSiphonerVoices.Tick();") &&
               placement.Contains("FireSiphonerVoices.QueueRecruitment(unitId, globalId, variant, true);") &&
               placement.Contains("FireSiphonerVoices.QueueRecruitment(id, global, variant, false);") &&
               placement.Contains("FireSiphonerVoices.ClearPendingRecruitment();"),
            "Fire Siphoner recruitment uses verified paid/editor identity, main-thread recheck, cooldown and unload cleanup");
        string troops = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "StreamingAssets", "EnglishSpeech", "Troops");
        if (Directory.Exists(troops))
        {
            string[] native = Directory.GetFiles(troops, "Agrenadier_*.wav").Select(Path.GetFileName).ToArray();
            report(native.Length == 18 && native.OrderBy(n => n, StringComparer.Ordinal).SequenceEqual(
                FireSiphonerVoiceNames.Native.OrderBy(n => n, StringComparer.Ordinal)),
                "FireSiphoner voice table covers all 18 installed Agrenadier files, preserving spelling");
            bool maps = native.All(n => new[] { n, @"fx\speech\" + n.ToLowerInvariant(), "fx/speech/" + n.ToUpperInvariant() }
                .All(path => FireSiphonerVoiceNames.TryMapNative(path, out string clip) &&
                    clip == "FireSiphoner_" + n.Substring("Agrenadier_".Length)));
            report(maps, "Every Agrenadier speech path maps to its matching FireSiphoner recording in either case and slash style");
        }
        report(new[] { "Sword_s1.wav", "Pike_S1.wav", "Agrenadier_S7.wav", "Agrenadier_S1.wav.bak",
                      "FireSiphoner_Recruit1.wav", "FireSiphoner_s1.wav", "", null }
            .All(n => !FireSiphonerVoiceNames.TryMapNative(n, out _)),
            "Unknown Agrenadier entries, stock other-unit families and recruitment never enter the FireSiphoner native mapping");

        string dat = layout == "installed" ? Path.Combine(artRoot, "..", "FireSiphonerVoices.dat")
            : Path.Combine(artRoot, "audio", "FireSiphonerVoices.dat");
        if (!File.Exists(dat)) { Console.WriteLine("INFO FireSiphoner voice pack not built/installed; Agrenadier speech remains."); return; }
        byte[] raw = File.ReadAllBytes(dat);
        FireSiphonerVoicePack pack;
        try { pack = FireSiphonerVoicePack.Parse(raw); }
        catch (Exception ex) { report(false, "FireSiphoner voice pack rejected: " + ex.Message); return; }
        report(FireSiphonerVoiceNames.Required.All(pack.Contains) && pack.Count == 18 + (pack.Contains(FireSiphonerVoiceNames.Recruit) ? 1 : 0),
            "FireSiphoner pack loads with the production parser and contains every required clip");
        byte[] badMagic = (byte[])raw.Clone();
        Encoding.ASCII.GetBytes("VRNGVOX1").CopyTo(badMagic, 0);
        byte[] badCount = (byte[])raw.Clone();
        BitConverter.GetBytes(17).CopyTo(badCount, 8);
        report(Rejects(raw.Take(raw.Length - 1).ToArray()) && Rejects(raw.Concat(new byte[] { 0 }).ToArray()) &&
            Rejects(badMagic) && Rejects(badCount),
            "FireSiphoner production parser rejects truncated data, trailing bytes, wrong-unit packs and missing clips");
        if (layout == "source")
        {
            using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.ChangeExtension(dat, ".json")));
            report(manifest.RootElement.GetProperty("containerSHA256").GetString() ==
                Convert.ToHexString(SHA256.HashData(raw)).ToLowerInvariant() &&
                manifest.RootElement.GetProperty("clips").GetInt32() == pack.Count,
                "FireSiphoner manifest records the actual pack checksum and clip count");
        }
        string masters = Path.GetFullPath(Path.Combine(units, "..", "..", "art", "fire_siphoner", "audio"));
        if (!Directory.Exists(masters) || Directory.GetFiles(masters, "FireSiphoner_*.wav").Length == 0)
        {
            Console.WriteLine("INFO FireSiphoner WAV masters absent beside this build source.");
            return;
        }
        bool identical = Directory.GetFiles(masters, "FireSiphoner_*.wav").Length == pack.Count;
        foreach (string name in pack.Names)
        {
            string path = Path.Combine(masters, name);
            if (!File.Exists(path)) { identical = false; continue; }
            var wav = VoiceChecks.ReadWav(path);
            FireSiphonerVoicePack.Entry entry = pack.Get(name);
            identical &= wav.Rate == entry.Rate && wav.Channels == entry.Channels && wav.Bits == 16 &&
                entry.Samples == wav.Pcm.Length / 2 && pack.DecodePcm(name).AsSpan().SequenceEqual(wav.Pcm);
        }
        report(identical, "FireSiphoner runtime decoder reproduces all WAV masters byte for byte, including recruitment");
    }

    private static bool Rejects(byte[] raw)
    {
        try { FireSiphonerVoicePack.Parse(raw); return false; }
        catch (InvalidDataException) { return true; }
    }
}



