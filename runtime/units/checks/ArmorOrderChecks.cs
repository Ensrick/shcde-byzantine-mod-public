using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using ByzantineUnits;

/// <summary>Offline order-cue record, pack and installed-native-build verification.</summary>
internal static class ArmorOrderChecks
{
    internal static void Check(string game, string artRoot, string layout, Action<bool, string> report)
    {
        CheckRecords(report);
        string native = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
        if (File.Exists(native)) CheckNative(File.ReadAllBytes(native), report);
        else Console.WriteLine("INFO no CrusaderDE.dll; armor order native fingerprints not checked.");
        string packPath = layout == "source" ? Path.Combine(artRoot, "audio", ArmorOrderPack.FileName)
            : Path.Combine(artRoot, "..", ArmorOrderPack.FileName);
        if (File.Exists(packPath)) CheckPack(packPath, layout, report);
        else Console.WriteLine("INFO no ArmorOrders.dat; armor order accents remain off.");
    }

    private static void CheckRecords(Action<bool, string> report)
    {
        bool groups = ArmorOrderRecord.GroupCount(173) == 1 && ArmorOrderRecord.GroupCount(174) == 2 &&
            ArmorOrderRecord.GroupCount(175) == 3 && ArmorOrderRecord.GroupCount(172) == 0 &&
            ArmorOrderRecord.GroupCount(176) == 0 && ArmorOrderRecord.ClipIndex(1, 0) == 0 &&
            ArmorOrderRecord.ClipIndex(1, 1) == 1 && ArmorOrderRecord.ClipIndex(1, 2) == 2 &&
            ArmorOrderRecord.ClipIndex(2, 0) == 3 && ArmorOrderRecord.ClipIndex(8, 0) == 4 &&
            ArmorOrderRecord.Volume(1) < ArmorOrderRecord.Volume(2) &&
            ArmorOrderRecord.Volume(2) < ArmorOrderRecord.Volume(3);
        report(groups, "Armor order: native one/two/many cues preserve group intensity and select five clips");

        byte[] valid = Record(16, 173, 10, 20, -1, -1, 1);
        byte[] original = (byte[])valid.Clone();
        int cue = ArmorOrderRecord.TrySilence(valid, 10, 20);
        original[6] = original[7] = 0;
        report(cue == 173 && valid.SequenceEqual(original),
            "Armor order: matching positional Swordsman walk record changes only the FX ID to FX_NULL");

        bool exclusions = true;
        foreach (byte[] different in new[] {
            Record(15, 173, 10, 20, -1, -1, 1), // speech/another command
            Record(16, 175, 11, 20, -1, -1, 1), // different tile
            Record(16, 174, 10, 21, -1, -1, 1),
            Record(16, 65, 10, 20, -1, -1, 1),  // combat SFX
            Record(16, 173, 10, 20, 0, -1, 1), // different volume/pan/mode
            Record(16, 173, 10, 20, -1, 0, 1),
            Record(16, 173, 10, 20, -1, -1, 0), // flag-0 wrapper is a different sound route
        })
        {
            byte[] before = (byte[])different.Clone();
            exclusions &= ArmorOrderRecord.TrySilence(different, 10, 20) == 0 && different.SequenceEqual(before);
        }
        report(exclusions, "Armor order: speech, combat, other tiles and non-positional records remain byte-for-byte native");

        byte[] speech = Record(15, 173, 10, 20, -1, -1, 1);
        byte[] one = Record(16, 173, 10, 20, -1, -1, 1);
        byte[] two = Record(16, 174, 10, 20, -1, -1, 1);
        byte[] many = Record(16, 175, 10, 20, -1, -1, 1);
        byte[] other = Record(16, 65, 10, 20, -1, -1, 1);
        byte[] appended = speech.Concat(other).Concat(two).ToArray();
        bool route = ArmorOrderRecord.FindSingle(appended, 10, 20, 2, out int index, out int found) ==
                ArmorOrderRecord.CueSearchResult.Match &&
            index == 2 && found == 174 &&
            ArmorOrderRecord.FindSingle(one, 10, 20, 1, out index, out found) ==
                ArmorOrderRecord.CueSearchResult.Match && index == 0 && found == 173 &&
            ArmorOrderRecord.FindSingle(many, 10, 20, 8, out index, out found) ==
                ArmorOrderRecord.CueSearchResult.Match && index == 0 && found == 175 &&
            ArmorOrderRecord.FindSingle(two, 10, 20, 1, out _, out _) ==
                ArmorOrderRecord.CueSearchResult.WrongCount &&
            ArmorOrderRecord.FindSingle(one.Concat(one).ToArray(), 10, 20, 1, out _, out _) ==
                ArmorOrderRecord.CueSearchResult.Ambiguous &&
            ArmorOrderRecord.FindSingle(speech.Concat(other).ToArray(), 10, 20, 1, out _, out _) ==
                ArmorOrderRecord.CueSearchResult.NoCue &&
            appended.SequenceEqual(speech.Concat(other).Concat(two));
        report(route, "Armor order: appended queue selects exactly one count-matched cue without changing speech or other SFX");
    }

    private static byte[] Record(int command, int cue, int x, int y, int volume, int pan, int mode)
    {
        var record = new byte[ArmorOrderRecord.Size];
        // Populate the whole native 42-byte shape: matching must preserve unknown payload too.
        for (int i = 0; i < record.Length; i++) record[i] = (byte)(i * 37 + 11);
        Word(record, 0, command); Word(record, 2, x); Word(record, 4, y); Word(record, 6, cue);
        Word(record, 0x16, volume); Word(record, 0x18, pan); Word(record, 0x1A, mode);
        return record;
    }

    private static void Word(byte[] record, int offset, int value)
    { record[offset] = (byte)value; record[offset + 1] = (byte)(value >> 8); }

    private static void CheckPack(string path, string layout, Action<bool, string> report)
    {
        byte[] raw = File.ReadAllBytes(path);
        ArmorOrderPack pack;
        try { pack = ArmorOrderPack.Parse(raw); }
        catch (Exception ex) { report(false, "ArmorOrders.dat parser: " + ex.Message); return; }
        report(pack.Entries.Length == 5 && pack.Entries.Take(3).All(e => e.Frames == 96000) &&
               pack.Entries.Skip(3).All(e => e.Frames == 153600) &&
               pack.Entries.All(e => e.Rate == 48000 && e.Channels == 2 && e.Pcm.Length == e.Frames * 2),
            "ArmorOrders.dat: five exact 48 kHz stereo clips with expected durations");
        byte[] fewer = (byte[])raw.Clone(); fewer[8] = 4;
        byte[] wrong = (byte[])raw.Clone(); wrong[0] = (byte)'X';
        report(Rejects(raw.Take(raw.Length - 1).ToArray()) && Rejects(raw.Concat(new byte[] { 0 }).ToArray()) &&
               Rejects(fewer) && Rejects(wrong), "ArmorOrders.dat: truncation, trailing bytes and invalid header rejected");
        if (layout != "source") return;
        string json = Path.ChangeExtension(path, ".json");
        bool manifest = false;
        if (File.Exists(json))
        {
            using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(json));
            JsonElement root = doc.RootElement;
            manifest = root.GetProperty("schema").GetString() == "byzantine-armor-orders/1" &&
                root.GetProperty("clips").GetInt32() == 5 &&
                root.GetProperty("entries").GetArrayLength() == 5 &&
                root.GetProperty("containerSHA256").GetString() == Sha(raw);
        }
        report(manifest, "ArmorOrders.json records the exact pack SHA-256 and five sources");
    }

    private static bool Rejects(byte[] raw)
    { try { ArmorOrderPack.Parse(raw); return false; } catch (InvalidDataException) { return true; } }

    private static void CheckNative(byte[] raw, Action<bool, string> report)
    {
        // This installed PE maps .text RVA 0x1000 to raw offset 0x400. The guards at runtime
        // hash the same bytes in the mapped image before installing either detour.
        report(raw.AsSpan(0x2997 - 0xC00, 8).SequenceEqual(new byte[]
            { 0xC7, 0x44, 0x24, 0x20, 0x01, 0x00, 0x00, 0x00 }),
            "Native Swordsman cue wrapper passes mode 1 into the 42-byte sound record");
        bool match = Sha(raw.AsSpan(0x195E30 - 0xC00, 256).ToArray()) ==
                "293da8c67ba16182fdbd41a25f5ca0aea396aa7824b63924baa95f2905297fb9" &&
            Sha(raw.AsSpan(0x11CC30 - 0xC00, 256).ToArray()) ==
                "f47fafc7a78f8eb887a90d6302bbfe2fa34d95c91afccc2c503c50da42b47fc7" &&
            Sha(raw.AsSpan(0x11C3F0 - 0xC00, 256).ToArray()) ==
                "e51b3f0c7a2d3ca2554cdca6a157b662d200d85ab86997cf434f2caec58d0780" &&
            Sha(raw.AsSpan(0x11C490 - 0xC00, 256).ToArray()) ==
                "a35e1ddeb99178bcbd44288c09e6f5364c8fc110c8cfa90a973493a6933cb750" &&
            Sha(raw.AsSpan(0x11C650 - 0xC00, 256).ToArray()) ==
                "7b84f3f84e6cb88d7134e3d329bfc1cf6595c7c3f5536c6e64887dcfc8b70a12" &&
            Sha(raw.AsSpan(0x2990 - 0xC00, 64).ToArray()) ==
                "544fcfab86603d445910e1157b266188081945294e2f1631308654268c227c14" &&
            Sha(raw.AsSpan(0x18D460 - 0xC00, 256).ToArray()) ==
                "f587b4cd734d322a05198da91ac5d6eec405b816d6609fafe291187d73aa1083" &&
            Sha(raw.AsSpan(0x1A41E0 - 0xC00, 128).ToArray()) ==
                "2df29c3f7f7c0a197b22757f3c2619db6efeb68e90b2060e65dc6d22bbcc2a82";
        report(match, "Native move, target, building and wall callers, representative selector, mode-1 wrapper and queue match the guarded build");
    }

    private static string Sha(byte[] bytes) => Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
}
