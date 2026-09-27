using ByzantinePreview;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

static class Program
{
    private static int checks;

    private static void Check(bool condition, string message)
    {
        if (!condition) throw new Exception(message);
        checks++;
    }

    private static void Reject(byte[] bytes, string message)
    {
        try { LordAppearanceData.Decode(bytes); }
        catch (InvalidDataException) { checks++; return; }
        throw new Exception("Accepted invalid data: " + message);
    }

    public static void Main()
    {
        var ordered = new Dictionary<uint, LordAppearanceTag>
        {
            [9] = new LordAppearanceTag(2, LordAppearanceKind.Isaac),
            [10] = new LordAppearanceTag(3, LordAppearanceKind.Logothete),
            [11] = new LordAppearanceTag(4, LordAppearanceKind.Strategos),
            [12] = new LordAppearanceTag(5, LordAppearanceKind.Alexios),
            [13] = new LordAppearanceTag(1, LordAppearanceKind.PlayerChoice),
        };
        var reverse = new Dictionary<uint, LordAppearanceTag>();
        foreach (var pair in ordered.Reverse()) reverse.Add(pair.Key, pair.Value);
        byte[] bytes = LordAppearanceData.Encode(ordered);
        Check(bytes.SequenceEqual(LordAppearanceData.Encode(reverse)), "save order depends on insertion");
        var loaded = LordAppearanceData.Decode(bytes);
        Check(loaded.Count == ordered.Count, "round-trip count");
        foreach (var pair in ordered)
            Check(loaded[pair.Key].Owner == pair.Value.Owner &&
                  loaded[pair.Key].Kind == pair.Value.Kind, "round-trip tag " + pair.Key);
        Reject(Array.Empty<byte>(), "empty");
        Reject(bytes.Take(bytes.Length - 1).ToArray(), "truncated");
        Reject(bytes.Concat(new byte[] { 0 }).ToArray(), "trailing");
        var bad = (byte[])bytes.Clone(); bad[0] ^= 1; Reject(bad, "magic");
        bad = (byte[])bytes.Clone(); bad[4] = 99; Reject(bad, "version");
        bad = (byte[])bytes.Clone(); bad[5] = 9; Reject(bad, "count");
        bad = (byte[])bytes.Clone(); bad[6] = bad[7] = bad[8] = bad[9] = 0; Reject(bad, "zero global");
        bad = (byte[])bytes.Clone(); bad[10] = 0; Reject(bad, "owner zero");
        bad = (byte[])bytes.Clone(); bad[10] = 9; Reject(bad, "owner nine");
        bad = (byte[])bytes.Clone(); bad[11] = 0; Reject(bad, "kind zero");
        bad = (byte[])bytes.Clone(); bad[11] = 6; Reject(bad, "kind six");
        bad = (byte[])bytes.Clone();
        Array.Copy(bad, 6, bad, 12, 4);
        Reject(bad, "duplicate global");

        var keys = new[]
        {
            (LordAppearanceData.IsaacKey, LordAppearanceKind.Isaac),
            (LordAppearanceData.LogotheteKey, LordAppearanceKind.Logothete),
            (LordAppearanceData.StrategosKey, LordAppearanceKind.Strategos),
            (LordAppearanceData.AlexiosKey, LordAppearanceKind.Alexios),
        };
        foreach (var (key, kind) in keys)
        {
            Check(LordAppearanceData.TryAIKey(key, out var actual) && actual == kind, "AI key " + key);
            Check(LordAppearanceData.TryAIKey(key.ToUpperInvariant(), out actual) && actual == kind,
                  "AI key case " + key);
            Check(!LordAppearanceData.TryAIKey("other_" + key, out _), "AI key prefix " + key);
            Check(!LordAppearanceData.TryAIKey(key + "_variant", out _), "AI key suffix " + key);
            Check(!LordAppearanceData.TryAIKey("123456789\\" + key, out _), "workshop key " + key);
        }
        Check(!LordAppearanceData.TryAIKey("Byzantine_Isaac", out _), "partial AI name");
        Check(!LordAppearanceData.TryAIKey(" " + LordAppearanceData.IsaacKey, out _), "AI key whitespace");
        for (int i = -1; i <= 8; i++)
            Check(LordAppearanceData.IsNativeLordType(i) == (i >= 0 && i <= 7), "native LordType " + i);
        foreach (int command in new[] { -18, -19, -199, -198, -197, -196, -195, -194 })
            Check(LordAppearanceData.IsNativeTileCommand(command), "stock tile " + command);
        foreach (int command in new[] { -18, -19, -199, -197, -196, -195, -194 })
            Check(LordAppearanceData.AppliesNativeLordChoice(command, false),
                  "unlocked native tile applies " + command);
        Check(!LordAppearanceData.AppliesNativeLordChoice(-198, false),
              "locked Scribe prompt does not clear Byzantine choice");
        Check(LordAppearanceData.AppliesNativeLordChoice(-198, true),
              "unlocked Scribe tile clears Byzantine choice");
        Check(!LordAppearanceData.AppliesNativeLordChoice(-17, true),
              "non-Lord click does not clear Byzantine choice");
        foreach (int command in new[] { -17, -193, -1900, 0, 8 })
            Check(!LordAppearanceData.IsNativeTileCommand(command), "non-Lord tile " + command);
        foreach (int gm in new[] { 100, 205, 226, 227, 228, 230, 231, 232 })
            Check(LordAppearanceData.IsLordGM(gm), "native GM " + gm);
        Check(LordAppearanceData.NativeGMContract.Select(row => row.Gm)
              .SequenceEqual(new[] { 100, 205, 226, 227, 228, 230, 231, 232 }) &&
              LordAppearanceData.NativeGMContract.All(row => row.EnumName.StartsWith("GM_BODY_")),
              "Lord GM startup contract covers the full exact renderer allowlist");
        foreach (int gm in new[] { 99, 101, 212, 225, 229, 233 })
            Check(!LordAppearanceData.IsLordGM(gm), "non-Lord GM " + gm);
        var atlas = Enumerable.Range(0, 1680).Select(i => (Slot: i, Alternate: false))
            .Concat(Enumerable.Range(0, 256).Select(i => (Slot: i, Alternate: true))).ToArray();
        Check(LordAppearanceData.IsCompleteAtlas(atlas), "complete Lord atlas");
        Check(!LordAppearanceData.IsCompleteAtlas(atlas.Take(1935)), "missing alternate frame");
        var duplicate = (ValueTuple<int, bool>[])atlas.Clone();
        duplicate[1935] = duplicate[1934];
        Check(!LordAppearanceData.IsCompleteAtlas(duplicate), "duplicate alternate frame");
        duplicate = (ValueTuple<int, bool>[])atlas.Clone();
        duplicate[0] = (1680, false);
        Check(!LordAppearanceData.IsCompleteAtlas(duplicate), "normal slot overflow");
        duplicate = (ValueTuple<int, bool>[])atlas.Clone();
        duplicate[1680] = (256, true);
        Check(!LordAppearanceData.IsCompleteAtlas(duplicate), "alternate slot overflow");

        // The private choice must not extend or write the engine's 0-7 setting.
        string source = File.ReadAllText(Path.Combine("runtime", "preview", "src", "LordOptionsSelector.cs")) +
                        File.ReadAllText(Path.Combine("runtime", "preview", "src", "LordAppearanceRoute.cs"));
        Check(!source.Contains("Settings_LordType =") &&
              !source.Contains("GameActionCommand.LordType"),
              "Byzantine choice writes native LordType");
        Console.WriteLine("LORD_ROUTE_CHECKS_OK " + checks);
    }
}
