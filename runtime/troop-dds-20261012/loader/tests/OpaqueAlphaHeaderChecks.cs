// Compile the actual DdsHeader with only its Unity TextureFormat enum boundary.
// Synthetic compressed bytes are not decoded; no Unity, SE, Pfim or game executes.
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

internal static class OpaqueAlphaHeaderChecks
{
    private static int checks;
    private static readonly List<string> controls = new List<string>();
    private static void Check(bool condition, string label)
    {
        checks++;
        if (!condition) throw new InvalidOperationException("CHECK FAILED: " + label);
        controls.Add(label);
    }
    private static void Put(byte[] data, int offset, uint value)
    {
        for (int i = 0; i < 4; i++) data[offset + i] = (byte)(value >> (8 * i));
    }
    private static byte[] Dds(uint dxgi, uint alpha)
    {
        int blockBytes = dxgi == 71 ? 8 : 16;
        byte[] data = new byte[148 + 6 * blockBytes];
        Put(data, 0, 0x20534444); Put(data, 4, 124); Put(data, 8, 0x81007);
        Put(data, 12, 12); Put(data, 16, 8); Put(data, 20, (uint)(6 * blockBytes));
        Put(data, 24, 1); Put(data, 28, 1); Put(data, 76, 32); Put(data, 80, 4);
        Put(data, 84, 0x30315844); Put(data, 108, 0x1000);
        Put(data, 128, dxgi); Put(data, 132, 3); Put(data, 140, 1); Put(data, 144, alpha);
        // Deliberately nonuniform structural bytes. They prove identity preservation,
        // not decoded opacity or colour/mask pixel fidelity.
        for (int i = 148; i < data.Length; i++) data[i] = (byte)(i * 37 + 19);
        return data;
    }
    private static void Reject(byte[] data, long length, string reason, string label)
    {
        byte[] before = data == null ? null : (byte[])data.Clone();
        InvalidDataException failure = null;
        try { DdsHeader.Validate(data, length, label); }
        catch (InvalidDataException error) { failure = error; }
        Check(failure != null && failure.Message.IndexOf(reason, StringComparison.Ordinal) >= 0, label);
        Check(data == null || data.SequenceEqual(before), label + " preserves bytes");
    }
    private static void Run(string reportPath)
    {
        foreach (uint dxgi in new uint[] { 71, 77, 98 })
        {
            foreach (uint alpha in new uint[] { 0, 1, 3 })
            {
                byte[] data = Dds(dxgi, alpha), before = (byte[])data.Clone();
                DdsInfo info = DdsHeader.Validate(data, data.Length, "accepted mode " + alpha);
                int blockBytes = dxgi == 71 ? 8 : 16;
                var expected = dxgi == 71 ? UnityEngine.TextureFormat.DXT1 :
                    dxgi == 77 ? UnityEngine.TextureFormat.DXT5 : UnityEngine.TextureFormat.BC7;
                Check(info.Width == 8 && info.Height == 12 && info.HeaderBytes == 148 &&
                    info.BlockBytes == blockBytes && info.PayloadBytes == 6 * blockBytes && info.Format == expected,
                    "DXGI " + dxgi + " alpha mode " + alpha + " retains exact format/dimensions/payload");
                byte[] prefix = data.Take(148).ToArray();
                var size = DdsHeader.Size(prefix, "mode prefix");
                Check(size.Item1 == 8 && size.Item2 == 12, "mode " + alpha + " Size prefix ABI " + dxgi);
                Check(DdsHeader.Validate(prefix, data.Length, "header with full length").PayloadBytes == info.PayloadBytes,
                    "mode " + alpha + " validates prefix plus exact full length " + dxgi);
                Check(data.SequenceEqual(before), "mode " + alpha + " validation preserves entire buffer " + dxgi);
            }
            foreach (uint alpha in new uint[] { 2, 4, 5, 6, 7, 8, 0x100, 0x80000003, uint.MaxValue })
            {
                byte[] data = Dds(dxgi, alpha);
                Reject(data, data.Length, "DX10 layout", "reject premultiplied/custom/reserved mode " + alpha + "/" + dxgi);
            }
            byte[] good = Dds(dxgi, 3);
            var mutations = new[] {
                Tuple.Create(8, 0x881007u, "required compressed 2D flags", "depth flag"),
                Tuple.Create(16, 7u, "physical dimensions", "unaligned width"),
                Tuple.Create(12, 0u, "physical dimensions", "zero height"),
                Tuple.Create(16, 32772u, "physical dimensions", "oversized width"),
                Tuple.Create(20, 1u, "base-level linear size", "wrong base linear size"),
                Tuple.Create(24, 2u, "only one 2D mip", "depth above one"),
                Tuple.Create(28, 2u, "only one 2D mip", "multiple mip levels"),
                Tuple.Create(32, 1u, "reserved header", "reserved data"),
                Tuple.Create(88, 1u, "uncompressed pixel fields", "uncompressed field"),
                Tuple.Create(108, 0x401008u, "arrays, cube maps", "mip caps"),
                Tuple.Create(112, 0x200u, "arrays, cube maps", "cube caps"),
                Tuple.Create(112, 0x200000u, "arrays, cube maps", "volume caps"),
                Tuple.Create(128, 99u, "DXGI format", "sRGB format"),
                Tuple.Create(132, 4u, "DX10 layout", "3D resource dimension"),
                Tuple.Create(136, 4u, "DX10 layout", "DX10 cube flag"),
                Tuple.Create(140, 2u, "DX10 layout", "texture array") };
            foreach (var mutation in mutations)
            {
                byte[] bad = (byte[])good.Clone(); Put(bad, mutation.Item1, mutation.Item2);
                Reject(bad, bad.Length, mutation.Item3, "opaque mode retains " + mutation.Item4 + "/" + dxgi);
            }
            Reject(good, good.Length - 1, "payload is truncated", "opaque truncated payload/" + dxgi);
            Reject(good, good.Length + 1, "unexpected trailing data", "opaque payload trailer/" + dxgi);
            Reject(good.Take(147).ToArray(), good.Length, "DX10 header is truncated", "opaque truncated DX10 header/" + dxgi);
            string path = Path.Combine(Path.GetDirectoryName(reportPath), "opaque-mode3-" + dxgi + ".dds");
            bool created = false;
            try
            {
                using (var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                {
                    created = true;
                    file.Write(good, 0, good.Length);
                }
                byte[] prefix = DdsHeader.ReadPrefix(path);
                Check(prefix.SequenceEqual(good.Take(148)), "opaque ReadPrefix retains exact header/" + dxgi);
                Check(File.ReadAllBytes(path).SequenceEqual(good), "opaque ReadPrefix leaves full file unchanged/" + dxgi);
            }
            finally { if (created && File.Exists(path)) File.Delete(path); }
        }
    }
    public static int Main(string[] args)
    {
        if (args.Length != 1) { Console.Error.WriteLine("Usage: OpaqueAlphaHeaderChecks <fresh-report.json>"); return 2; }
        string reportPath = Path.GetFullPath(args[0]);
        if (File.Exists(reportPath) || !Directory.Exists(Path.GetDirectoryName(reportPath)))
            throw new InvalidOperationException("Use a fresh report path inside an existing isolated test directory.");
        string error = null;
        try { Run(reportPath); }
        catch (Exception failure) { error = failure.ToString(); }
        var report = new { schema = "troop_dds_opaque_alpha_header_checks/1", passed = error == null, checks,
            accepted_alpha_modes = new uint[] { 0, 1, 3 }, controls, error,
            actual_header_source_compiled = true, original_encoded_payloads_read = false,
            texture_or_image_decoded = false, gpu_or_game_executed = false,
            compressed_opacity_or_pixel_fidelity_proven = false,
            boundary = "Actual DdsHeader; declared TextureFormat enum only; tiny synthetic structural DDS bytes" };
        using (var stream = new FileStream(reportPath, FileMode.CreateNew, FileAccess.Write, FileShare.Read))
        using (var writer = new StreamWriter(stream))
            writer.WriteLine(JsonSerializer.Serialize(report, new JsonSerializerOptions { WriteIndented = true }));
        Console.WriteLine("OPAQUE ALPHA HEADER " + (error == null ? "PASS" : "FAIL") + ": " + checks);
        if (error != null) Console.Error.WriteLine(error);
        return error == null ? 0 : 1;
    }
}
