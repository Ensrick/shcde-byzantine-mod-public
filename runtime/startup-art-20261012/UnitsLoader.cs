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
using ByzantineTroopDds;

namespace ByzantineStartupArt
{
    // Grafted only into the installed UnitArtLoader.Load entry point. The public
    // AtlasManifest.ReadVerified API remains unchanged for existing offline callers.
    internal static class DemandLoader
    {
        private static int metadataNotices;

        public static VariantArt Load(string directory, UnitVariant variant, Shader shader)
        {
            ArtOperation metadata = ArtScopeGuard.Begin("metadata", directory);
            try
            {
                var timer = Stopwatch.StartNew();
                string manifestPath = Path.Combine(directory, "manifest.json");
                if (!File.Exists(manifestPath))
                    throw new FileNotFoundException("No manifest.json.", manifestPath);
                AtlasManifest manifest = AtlasManifest.ParseDds(File.ReadAllText(manifestPath, Encoding.UTF8), variant);
                if (File.Exists(Path.Combine(directory, $"page{manifest.Pages.Count}.dds")))
                    throw new InvalidDataException($"page{manifest.Pages.Count}.dds exists but the manifest lists {manifest.Pages.Count} page(s).");

                var pages = new List<PageSpec>(manifest.Pages.Count);
                var sizes = new List<(int Width, int Height)>(manifest.Pages.Count);
                long pageFileBytes = 0;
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
                    pageFileBytes += colourBytes + maskBytes;
                }

                // Only the small frame table is retained as bytes. DDS validation above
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
                            Console.WriteLine($"STARTUP_ART schema=2 format=dds counter_semantics=dds_owner_invocation_return_v1 stage=metadata owner=units bank={variant.File.Name} " +
                                $"frames={frames.Count} pages={pages.Count} page_file_bytes={pageFileBytes} elapsed_ms={timer.ElapsedMilliseconds} resources=deferred");
                        }
                        catch { /* Diagnostics must not disable a verified art bank. */ }
                    }
                    ArtScopeGuard.Complete(metadata, 0, 0);
                    return art;
                }
                catch
                {
                    DeferredArt.ReleaseFrames(made);
                    throw;
                }
            }
            catch (Exception error) { ArtScopeGuard.Fail(metadata, error); throw; }
            finally { ArtScopeGuard.Dispose(metadata); }
        }

        private static void ReadPage(string path, string name, string expectedHash,
            out int width, out int height, out long length)
        {
            if (!File.Exists(path)) throw new FileNotFoundException("Missing " + name + ".", path);
            using (FileStream stream = File.OpenRead(path))
            {
                DdsInfo info;
                ArtOperation header = ArtScopeGuard.Begin("header-read", path);
                try
                {
                    byte[] prefix = DdsHeader.ReadPrefix(stream);
                    info = DdsHeader.Validate(prefix, stream.Length, path);
                    ArtScopeGuard.Complete(header, prefix.LongLength, 0);
                }
                catch (Exception error) { ArtScopeGuard.Fail(header, error); throw; }
                finally { ArtScopeGuard.Dispose(header); }
                width = info.Width; height = info.Height;
                length = stream.Length;
                stream.Position = 0;
                string actual = ArtScopeGuard.HashStream(stream, name, length);
                if (!string.Equals(actual, expectedHash, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException(name + " does not match its manifest hash.");
            }
        }
    }
}
#endif
