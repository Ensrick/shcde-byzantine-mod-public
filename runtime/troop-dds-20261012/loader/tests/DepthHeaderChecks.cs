// Actual DdsHeader source compiled with a declared enum boundary only.
// No Unity, SE, Pfim, compressed payload decode or native game method executes.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using ByzantineTroopDds;

namespace UnityEngine
{
    public enum TextureFormat { DXT1 = 10, DXT5 = 12, BC7 = 25 }
}

internal static class DepthHeaderChecks
{
    private static int checks;
    private static readonly List<string> controls = new List<string>();
    private static void Check(bool condition, string label)
    { checks++; if (!condition) throw new InvalidOperationException("CHECK FAILED: " + label); }
    private static uint U32(byte[] bytes, int offset)
    { return BitConverter.ToUInt32(bytes, offset); }
    private static void Put(byte[] bytes, int offset, uint value)
    { Array.Copy(BitConverter.GetBytes(value), 0, bytes, offset, 4); }
    private static void Refuses(byte[] bytes, long length, string label)
    {
        bool refused = false;
        try { DdsHeader.Validate(bytes, length, label); }
        catch (InvalidDataException) { refused = true; }
        Check(refused, label); controls.Add(label);
    }
    private static byte[] Header(uint fourCC, uint dxgi, uint depth, int mipMode)
    {
        bool dx10 = fourCC == 0x30315844;
        int block = fourCC == 0x31545844 || dx10 && dxgi == 71 ? 8 : 16;
        var bytes = new byte[dx10 ? 148 : 128];
        Put(bytes, 0, 0x20534444); Put(bytes, 4, 124);
        Put(bytes, 8, mipMode == 2 ? 0xa1007u : 0x81007u);
        Put(bytes, 12, 12); Put(bytes, 16, 8); Put(bytes, 20, (uint)(6 * block));
        Put(bytes, 24, depth); Put(bytes, 28, mipMode == 0 ? 0u : 1u);
        Put(bytes, 76, 32); Put(bytes, 80, 4); Put(bytes, 84, fourCC); Put(bytes, 108, 0x1000);
        if (dx10) { Put(bytes, 128, dxgi); Put(bytes, 132, 3); Put(bytes, 140, 1); Put(bytes, 144, 1); }
        return bytes;
    }
    private static long Length(byte[] bytes) { return bytes.Length + U32(bytes, 20); }

    private static void LayoutControls(bool original)
    {
        var formats = new[] { Tuple.Create(0x31545844u, 0u), Tuple.Create(0x35545844u, 0u),
            Tuple.Create(0x30315844u, 71u), Tuple.Create(0x30315844u, 77u), Tuple.Create(0x30315844u, 98u) };
        foreach (var format in formats)
        foreach (uint depth in original ? new uint[] { 0 } : new uint[] { 0, 1 })
        for (int mipMode = 0; mipMode < 3; mipMode++)
        {
            byte[] bytes = Header(format.Item1, format.Item2, depth, mipMode), copy = (byte[])bytes.Clone();
            DdsInfo info = DdsHeader.Validate(bytes, Length(bytes), "valid 2D");
            Check(info.Width == 8 && info.Height == 12 && bytes.SequenceEqual(copy),
                "accept unused 2D depth without changing bytes: " + format.Item1 + "/" + format.Item2 + "/" + depth + "/" + mipMode);
        }
        // Use depth zero for every negative under both readers, so a depth-one
        // refusal cannot conceal a broken volume/array/mip guard in the RED control.
        foreach (var format in formats)
        {
            byte[] valid = Header(format.Item1, format.Item2, 0, 2);
            foreach (uint depth in new uint[] { 2, uint.MaxValue })
            { byte[] bad = (byte[])valid.Clone(); Put(bad, 24, depth); Refuses(bad, Length(bad), "depth above one: " + format.Item1 + "/" + depth); }
            var forbidden = new[] { Tuple.Create(8, 0x8a1007u, "DDSD_DEPTH"),
                Tuple.Create(112, 0x200000u, "volume caps"), Tuple.Create(112, 0x200u, "cube caps"),
                Tuple.Create(112, 0xfc00u, "cube faces"), Tuple.Create(108, 0x401008u, "mip caps"),
                Tuple.Create(28, 2u, "multiple mips"), Tuple.Create(28, 0u, "mip flag with zero count") };
            foreach (var change in forbidden)
            { byte[] bad = (byte[])valid.Clone(); Put(bad, change.Item1, change.Item2); Refuses(bad, Length(bad), change.Item3 + ": " + format.Item1 + "/" + format.Item2); }
            Refuses(valid, Length(valid) - 1, "truncated payload: " + format.Item1 + "/" + format.Item2);
            Refuses(valid, Length(valid) + 1, "trailing payload: " + format.Item1 + "/" + format.Item2);
            if (format.Item1 == 0x30315844)
            foreach (var change in new[] { Tuple.Create(132, 2u, "1D dimension"), Tuple.Create(132, 4u, "3D dimension"),
                Tuple.Create(136, 4u, "DX10 cube"), Tuple.Create(140, 0u, "zero array"),
                Tuple.Create(140, 2u, "multiple array"), Tuple.Create(144, 2u, "premultiplied alpha") })
            { byte[] bad = (byte[])valid.Clone(); Put(bad, change.Item1, change.Item2); Refuses(bad, Length(bad), change.Item3 + ": " + format.Item2); }
        }
        if (!original)
        foreach (uint depth in new uint[] { 0, 1 })
        {
            byte[] bytes = Header(0x30315844, 98, depth, 2);
            foreach (var change in new[] { Tuple.Create(8, 0x8a1007u), Tuple.Create(112, 0x200000u),
                Tuple.Create(112, 0x200u), Tuple.Create(132, 4u), Tuple.Create(140, 2u), Tuple.Create(28, 2u) })
            { byte[] bad = (byte[])bytes.Clone(); Put(bad, change.Item1, change.Item2); Refuses(bad, Length(bad), "unused depth retains layout guard: " + depth + "/" + change.Item1); }
        }
        byte[] good = Header(0x30315844, 98, original ? 0u : 1u, 2);
        string path = Path.Combine(Path.GetDirectoryName(reportPath), "tiny-2d.dds");
        var full = new byte[Length(good)]; Array.Copy(good, full, good.Length); File.WriteAllBytes(path, full);
        Check(DdsHeader.ReadPrefix(path).SequenceEqual(good), "ReadPrefix preserves synthetic header bytes");
        Put(full, 24, 2); File.WriteAllBytes(path, full);
        bool refused = false; try { DdsHeader.ReadPrefix(path); } catch (InvalidDataException) { refused = true; }
        Check(refused, "ReadPrefix rejects depth above one"); File.Delete(path);
    }
    private static string reportPath;
    public static int Main(string[] args)
    {
        reportPath = args[1]; bool original = args[2] == "original-red";
        int accepted = 0, rejected = 0, depthErrors = 0; var errors = new List<string>();
        using (JsonDocument inventory = JsonDocument.Parse(File.ReadAllText(args[0])))
        {
            foreach (JsonElement item in inventory.RootElement.GetProperty("headers").EnumerateArray())
            {
                string path = item.GetProperty("path").GetString();
                byte[] prefix = Convert.FromBase64String(item.GetProperty("prefix_base64").GetString());
                byte[] copy = (byte[])prefix.Clone(); long length = item.GetProperty("file_length").GetInt64();
                try
                {
                    DdsInfo info = DdsHeader.Validate(prefix, length, path);
                    Check(info.Width == item.GetProperty("width").GetInt32() && info.Height == item.GetProperty("height").GetInt32(), "captured dimensions: " + path);
                    Check(info.HeaderBytes == prefix.Length && info.HeaderBytes + info.PayloadBytes == length, "captured payload length: " + path);
                    var size = DdsHeader.Size(prefix, path); Check(size.Item1 == info.Width && size.Item2 == info.Height, "captured Size ABI: " + path);
                    Check(DdsHeader.ReadPrefix(item.GetProperty("full_path").GetString()).SequenceEqual(copy), "captured ReadPrefix byte identity: " + path);
                    accepted++;
                }
                catch (InvalidDataException error)
                {
                    rejected++; if (error.Message.EndsWith("only one 2D mip level is allowed.", StringComparison.Ordinal)) depthErrors++;
                    if (errors.Count < 8) errors.Add(path + ": " + error.Message);
                }
                Check(prefix.SequenceEqual(copy), "validation preserves captured header: " + path);
            }
            int count = inventory.RootElement.GetProperty("headers").GetArrayLength();
            Check(count == 983, "all 983 captured encoder headers exercised");
            if (original) Check(accepted == 0 && rejected == count && depthErrors == count, "original reader refuses every actual depth-one 2D header");
            else Check(accepted == count && rejected == 0, "corrected reader accepts every actual 2D header");
        }
        LayoutControls(original);
        var report = new { schema = "troop_dds_depth_header_run/1", passed = !original, expected_red = original,
            accepted, rejected, depth_errors = depthErrors, checks, negative_controls = controls, errors,
            actual_header_source_compiled = true, payload_bytes_read = 0,
            boundary = "declared TextureFormat enum only; no Unity, SE, Pfim, game or compressed pixel execution" };
        File.WriteAllText(reportPath, JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }) + "\n");
        Console.WriteLine("DEPTH HEADER CHECKS: accepted=" + accepted + "; rejected=" + rejected + "; checks=" + checks);
        return original ? 1 : 0;
    }
}
