#if !UNIT_LOADER
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Threading;
using ByzantinePreview;
using UnityEngine;

namespace ByzantineStartupArt
{
    // The signature matches the installed PreviewArtLoader.Load entry point.
    // Its earlier complete-atlas/appearance package gates remain in their callers.
    internal static class DemandLoader
    {
        private static int metadataNotices;

        public static FileArt Load(string directory, PreviewUnit unit, CarrierFile file, Shader shader,
            bool requireCompleteAlert = false, bool requireCompleteRest = false,
            bool requireCompleteDig = false, bool requireCompleteLadder = false,
            bool requireCompleteLord = false, bool requireCompleteBorderHorse = false,
            bool requireCompleteBorderRider = false)
        {
            var timer = Stopwatch.StartNew();
            var pages = new List<PageSpec>();
            var sizes = new List<(int Width, int Height)>();
            long pngBytes = 0;
            for (int page = 0; File.Exists(Path.Combine(directory, $"page{page}.png")); page++)
            {
                string colourPath = Path.Combine(directory, $"page{page}.png");
                string maskPath = Path.Combine(directory, $"page{page}_m.png");
                if (!File.Exists(maskPath)) throw new FileNotFoundException("Missing mask page.", maskPath);
                ReadPage(colourPath, out int width, out int height, out string colourHash, out long colourBytes);
                ReadPage(maskPath, out int maskWidth, out int maskHeight, out string maskHash, out long maskBytes);
                if (width != maskWidth || height != maskHeight)
                    throw new InvalidDataException($"page{page} and its mask differ in size.");
                if (width <= 0 || height <= 0)
                    throw new InvalidDataException($"page{page} has invalid dimensions {width}x{height}.");
                if (width > SystemInfo.maxTextureSize || height > SystemInfo.maxTextureSize)
                    throw new InvalidDataException($"page{page} is {width}x{height}; this graphics card allows {SystemInfo.maxTextureSize}.");
                pages.Add(new PageSpec
                {
                    ColourPath = colourPath,
                    MaskPath = maskPath,
                    ColourHash = colourHash,
                    MaskHash = maskHash,
                    Width = width,
                    Height = height,
                    Shader = shader,
                    Label = $"ByzantinePreview_{unit.Name}_{file.Name}_page{page}",
                    Context = directory,
                });
                sizes.Add((width, height));
                pngBytes += colourBytes + maskBytes;
            }
            if (pages.Count == 0) throw new FileNotFoundException("No page0.png.", Path.Combine(directory, "page0.png"));

            List<FrameEntry> frames = FrameTable.Parse(File.ReadAllText(Path.Combine(directory, "frames.tsv")), sizes, file.MaxSlot);
            if (requireCompleteAlert && !HopliteAlertSequence.IsCompleteAtlas(frames))
                throw new InvalidDataException("Private alert atlas changed after preflight and is incomplete.");
            if (requireCompleteRest && !HopliteRestSequence.IsCompleteAtlas(frames))
                throw new InvalidDataException("Private rest atlas changed after preflight and is incomplete.");
            if (requireCompleteDig && !HopliteDigSequence.IsCompleteAtlas(frames))
                throw new InvalidDataException("Private dig atlas changed after preflight and is incomplete.");
            if (requireCompleteLadder && !HopliteLadderSequence.IsCompleteAtlas(frames))
                throw new InvalidDataException("Private ladder atlas changed after preflight and is incomplete.");
            if (requireCompleteLord && !IsCompleteLordAtlas(frames))
                throw new InvalidDataException("Private Lord atlas changed after preflight and is incomplete.");
            if (requireCompleteBorderHorse && !BorderRiderSlots.IsCompleteHorseAtlas(frames))
                throw new InvalidDataException("Border Rider horse atlas changed after preflight and is incomplete.");
            if (requireCompleteBorderRider && !BorderRiderSlots.IsCompleteRiderAtlas(frames))
                throw new InvalidDataException("Border Rider rider atlas changed after preflight and is incomplete.");

            var normal = new FrameArt[file.MaxSlot + 1];
            var alternate = new FrameArt[file.MaxSlot + 1];
            var made = new List<FrameArt>(frames.Count);
            try
            {
                foreach (FrameEntry entry in frames)
                {
                    FrameArt frame = DeferredArt.Create(pages[entry.Page], new FrameSpec
                    {
                        Name = $"ByzantinePreview_{file.Name}-{entry.Slot}{(entry.Alternate ? "x" : "")}",
                        X = entry.X,
                        Y = entry.Y,
                        Width = entry.Width,
                        Height = entry.Height,
                        PivotX = entry.PivotX,
                        PivotY = entry.PivotY,
                        PixelsPerUnit = entry.PixelsPerUnit,
                    });
                    made.Add(frame);
                    (entry.Alternate ? alternate : normal)[entry.Slot] = frame;
                }
                var art = new FileArt(unit, file, normal, alternate);
                if (Interlocked.Increment(ref metadataNotices) <= 16)
                {
                    try
                    {
                        Console.WriteLine($"STARTUP_ART schema=1 stage=metadata owner=preview bank={file.Name} " +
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

        // Grafted into HopliteAppearanceArt.Release. Inspect the wrapper registry
        // before any getter: cleanup must never decode unused appearance pages.
        public static void Release(List<FileArt> files)
        {
            var deferred = new HashSet<FrameArt>();
            var legacy = new HashSet<UnityEngine.Object>();
            foreach (FileArt file in files)
                foreach (FrameArt[] list in new[] { file.Normal, file.Alternate })
                    foreach (FrameArt frame in list)
                    {
                        if (frame == null) continue;
                        if (DeferredArt.IsDeferred(frame))
                        {
                            deferred.Add(frame);
                            continue;
                        }
                        // Preserve original cleanup for genuinely eager/legacy
                        // objects. Deferred getter access is excluded above.
                        legacy.Add(frame.Sprite.texture);
                        legacy.Add(frame.Sprite);
                        foreach (Material material in frame.ChopMaterials)
                        {
                            legacy.Add(material.GetTexture("_TeamMask"));
                            legacy.Add(material);
                        }
                    }
            DeferredArt.ReleaseFrames(deferred);
            foreach (UnityEngine.Object asset in legacy)
                if (asset != null) UnityEngine.Object.Destroy(asset);
        }

        private static bool IsCompleteLordAtlas(IReadOnlyList<FrameEntry> frames)
        {
            var keys = new List<(int Slot, bool Alternate)>(frames.Count);
            foreach (FrameEntry frame in frames) keys.Add((frame.Slot, frame.Alternate));
            return LordAppearanceData.IsCompleteAtlas(keys);
        }

        private static void ReadPage(string path, out int width, out int height, out string hash, out long length)
        {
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
                if (read != header.Length || header[0] != 137 || header[1] != 80 ||
                    header[12] != 73 || header[13] != 72 || header[14] != 68 || header[15] != 82)
                    throw new InvalidDataException("Not a PNG file: " + path);
                width = header[16] << 24 | header[17] << 16 | header[18] << 8 | header[19];
                height = header[20] << 24 | header[21] << 16 | header[22] << 8 | header[23];
                length = stream.Length;
                stream.Position = 0;
                using (SHA256 sha = ByzantineStartupHash.FastHash.Create())
                    hash = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
            }
        }
    }
}
#endif
