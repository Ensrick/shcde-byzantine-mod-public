using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using ByzantinePreview;

// Offline, source-only equivalent of PreviewArtLoader.PreflightCompleteBorderRider:
// it compiles and calls the *same* FrameTable and BorderRiderSlots sources.
internal static class Program
{
    private static int Main(string[] args)
    {
        if (args.Length != 1) throw new ArgumentException("Pass the private_atlas directory.");
        string root = Path.GetFullPath(args[0]);
        string horse = Directory.Exists(Path.Combine(root, "horse")) ? "horse" : "body_horse_archer";
        string rider = Directory.Exists(Path.Combine(root, "rider")) ? "rider" : "body_horse_archer_top";
        Check(Path.Combine(root, horse), "body_horse_archer", true, 1296, 256);
        Check(Path.Combine(root, rider), "body_horse_archer_top", false, 1168, 128);
        Console.WriteLine("PASS: both Border Rider private layers match runtime frame-table and sparse-slot preflight");
        return 0;
    }

    private static void Check(string directory, string file, bool horse, int normal, int alternate)
    {
        using JsonDocument document = JsonDocument.Parse(File.ReadAllText(Path.Combine(directory, "manifest.json")));
        JsonElement manifest = document.RootElement;
        Require(manifest.GetProperty("schema").GetString() == "byzantine_preview_assets/1", "manifest schema");
        Require(manifest.GetProperty("unit").GetString() == "BorderRider", "manifest unit");
        Require(manifest.GetProperty("file").GetString() == file, "manifest file");
        Require(manifest.GetProperty("frames").GetInt32() == normal + alternate &&
                manifest.GetProperty("normal").GetInt32() == normal &&
                manifest.GetProperty("alternate").GetInt32() == alternate, "manifest counts");
        string table = Path.Combine(directory, "frames.tsv");
        Require(Sha(table) == manifest.GetProperty("framesSha256").GetString(), "frame table hash");
        var sizes = new List<(int Width, int Height)>();
        int pageNumber = 0;
        foreach (JsonElement page in manifest.GetProperty("pages").EnumerateArray())
        {
            string name = $"page{pageNumber}.png", mask = $"page{pageNumber}_m.png";
            Require(page.GetProperty("name").GetString() == name &&
                    page.GetProperty("mask").GetString() == mask, "contiguous page names");
            string colourPath = Path.Combine(directory, name), maskPath = Path.Combine(directory, mask);
            (int width, int height) = PngSize(colourPath);
            Require(PngSize(maskPath) == (width, height) && width <= 4096 && height <= 4096,
                    "page and mask dimensions");
            Require(page.GetProperty("width").GetInt32() == width &&
                    page.GetProperty("height").GetInt32() == height, "manifest page dimensions");
            Require(Sha(colourPath) == page.GetProperty("sha256").GetString() &&
                    Sha(maskPath) == page.GetProperty("maskSha256").GetString(), "page hashes");
            sizes.Add((width, height));
            pageNumber++;
        }
        Require(pageNumber > 0 && !File.Exists(Path.Combine(directory, $"page{pageNumber}.png")),
                "manifest covers all pages");
        List<FrameEntry> frames = FrameTable.Parse(File.ReadAllText(table), sizes, BorderRiderSlots.MaxSlot);
        Require(frames.Count(f => !f.Alternate) == normal && frames.Count(f => f.Alternate) == alternate,
                "frame-table counts");
        Require(horse ? BorderRiderSlots.IsCompleteHorseAtlas(frames)
                      : BorderRiderSlots.IsCompleteRiderAtlas(frames), "exact sparse carrier slots");
        Console.WriteLine($"PASS: {file}: {normal} normal + {alternate} alternate, {pageNumber} page(s), hashes and slots");
    }

    private static (int Width, int Height) PngSize(string path)
    {
        byte[] data = new byte[24];
        using FileStream file = File.OpenRead(path);
        Require(file.Read(data, 0, data.Length) == data.Length &&
                data.AsSpan(0, 8).SequenceEqual(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 }), "PNG header");
        int width = data[16] << 24 | data[17] << 16 | data[18] << 8 | data[19];
        int height = data[20] << 24 | data[21] << 16 | data[22] << 8 | data[23];
        return (width, height);
    }

    private static string Sha(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
    private static void Require(bool good, string claim)
    {
        if (!good) throw new InvalidDataException($"{claim} failed");
    }
}
