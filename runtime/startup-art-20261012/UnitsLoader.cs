#if UNIT_LOADER
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using ByzantineUnits;
using UnityEngine;

namespace ByzantineStartupArt
{
    // Grafted only into the installed UnitArtLoader.Load entry point. The public
    // AtlasManifest.ReadVerified API remains unchanged for existing offline callers.
    internal static class DemandLoader
    {
        private static int metadataNotices;

        public static VariantArt Load(string directory, UnitVariant variant, Shader shader)
        {
            var timer = Stopwatch.StartNew();
            string manifestPath = Path.Combine(directory, "manifest.json");
            if (!File.Exists(manifestPath))
                throw new FileNotFoundException("No manifest.json.", manifestPath);
            AtlasManifest manifest = AtlasManifest.Parse(File.ReadAllText(manifestPath, Encoding.UTF8), variant);
            if (File.Exists(Path.Combine(directory, $"page{manifest.Pages.Count}.png")))
                throw new InvalidDataException($"page{manifest.Pages.Count}.png exists but the manifest lists {manifest.Pages.Count} page(s).");

            var pages = new List<PageSpec>(manifest.Pages.Count);
            var sizes = new List<(int Width, int Height)>(manifest.Pages.Count);
            long pngBytes = 0;
            for (int page = 0; page < manifest.Pages.Count; page++)
            {
                ManifestPage info = manifest.Pages[page];
                string colourPath = Path.Combine(directory, info.Name);
                string maskPath = Path.Combine(directory, info.Mask);
                ReadPage(colourPath, info.Name, info.Sha256, out int width, out int height, out long colourBytes);
                ReadPage(maskPath, info.Mask, info.MaskSha256, out int maskWidth, out int maskHeight, out long maskBytes);
                if (width != maskWidth || height != maskHeight)
                    throw new InvalidDataException($"{info.Name} and {info.Mask} differ in size.");
                if (width != info.Width || height != info.Height)
                    throw new InvalidDataException($"{info.Name} is {width}x{height}; the manifest says {info.Width}x{info.Height}.");
                if (width <= 0 || height <= 0 || width > 4096 || height > 4096)
                    throw new InvalidDataException($"{info.Name} is {width}x{height}, outside the atlas limits.");
                if (width > SystemInfo.maxTextureSize || height > SystemInfo.maxTextureSize)
                    throw new InvalidDataException($"page{page} is {width}x{height}; this graphics card allows {SystemInfo.maxTextureSize}.");
                pages.Add(new PageSpec
                {
                    ColourPath = colourPath,
                    MaskPath = maskPath,
                    ColourHash = info.Sha256,
                    MaskHash = info.MaskSha256,
                    Width = width,
                    Height = height,
                    Shader = shader,
                    Label = $"ByzantineUnits_{variant.Unit}_{variant.Loadout ?? variant.File.Name}_page{page}",
                    Context = directory,
                });
                sizes.Add((width, height));
                pngBytes += colourBytes + maskBytes;
            }

            // Only the small frame table is retained as bytes. PNG validation above
            // streams one file at a time, rather than retaining an entire atlas bank.
            string tablePath = Path.Combine(directory, "frames.tsv");
            if (!File.Exists(tablePath)) throw new FileNotFoundException("Missing frames.tsv.", tablePath);
            byte[] table = File.ReadAllBytes(tablePath);
            if (!string.Equals(AtlasManifest.Sha256(table), manifest.FramesSha256, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("frames.tsv does not match its manifest hash.");
            List<FrameEntry> frames = FrameTable.Parse(Encoding.UTF8.GetString(table), sizes, variant.MaxArtSlot);
            int normalCount = 0;
            foreach (FrameEntry frame in frames) if (!frame.Alternate) normalCount++;
            if (normalCount != manifest.Normal || frames.Count - normalCount != manifest.Alternate)
                throw new InvalidDataException($"frames.tsv has {normalCount} frames + {frames.Count - normalCount} in-betweens; " +
                    $"the manifest says {manifest.Normal} + {manifest.Alternate}.");

            var normal = new FrameArt[variant.MaxArtSlot + 1];
            var alternate = new FrameArt[variant.MaxArtSlot + 1];
            var made = new List<FrameArt>(frames.Count);
            try
            {
                foreach (FrameEntry entry in frames)
                {
                    FrameArt frame = DeferredArt.Create(pages[entry.Page], new FrameSpec
                    {
                        Name = $"ByzantineUnits_{variant.File.Name}-{entry.Slot}{(entry.Alternate ? "x" : "")}",
                        X = entry.X,
                        Y = entry.Y,
                        Width = entry.Width,
                        Height = entry.Height,
                        PivotX = entry.PivotX,
                        PivotY = entry.PivotY,
                        // This is the installed 0.1.69 visual scale, not the stale
                        // shared-source loader's Fire Siphoner scale.
                        PixelsPerUnit = entry.PixelsPerUnit / (variant.Key == "byzantine:fire_siphoner" ? 0.9f : 1f),
                    });
                    made.Add(frame);
                    (entry.Alternate ? alternate : normal)[entry.Slot] = frame;
                }
                // Preserve the constructor-time idle snapshot before the installed
                // Vanguard startup code fills its missing slots with base aliases.
                var art = new VariantArt(variant, normal, alternate, manifest.TeamColour);
                if (Interlocked.Increment(ref metadataNotices) <= 16)
                {
                    try
                    {
                        Console.WriteLine($"STARTUP_ART schema=1 stage=metadata owner=units bank={variant.File.Name} " +
                            $"frames={frames.Count} pages={pages.Count} png_bytes={pngBytes} elapsed_ms={timer.ElapsedMilliseconds} resources=deferred");
                    }
                    catch { /* Diagnostics must not disable a verified art bank. */ }
                }
                return art;
            }
            catch
            {
                DeferredArt.ReleaseFrames(made);
                throw;
            }
        }

        private static void ReadPage(string path, string name, string expectedHash,
            out int width, out int height, out long length)
        {
            if (!File.Exists(path)) throw new FileNotFoundException("Missing " + name + ".", path);
            using (FileStream stream = File.OpenRead(path))
            {
                var header = new byte[24];
                int read = 0;
                while (read < header.Length)
                {
                    int count = stream.Read(header, read, header.Length - read);
                    if (count == 0) break;
                    read += count;
                }
                if (read != header.Length)
                    throw new InvalidDataException("Not a PNG file: " + name);
                (width, height) = AtlasManifest.PngSize(header, name);
                length = stream.Length;
                stream.Position = 0;
                using (SHA256 sha = ByzantineStartupHash.FastHash.Create())
                    if (!string.Equals(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", ""),
                        expectedHash, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException(name + " does not match its manifest hash.");
            }
        }
    }
}
#endif
