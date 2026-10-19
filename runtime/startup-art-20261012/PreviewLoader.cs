#if !UNIT_LOADER
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using ByzantinePreview;
using UnityEngine;
using ByzantineTroopDds;

namespace ByzantineStartupArt
{
    // The signature matches the installed PreviewArtLoader.Load entry point.
    // Its earlier complete-atlas/appearance package gates remain in their callers.
    internal static class DemandLoader
    {

        public static FileArt Load(string directory, PreviewUnit unit, CarrierFile file, Shader shader,
            bool requireCompleteAlert = false, bool requireCompleteRest = false,
            bool requireCompleteDig = false, bool requireCompleteLadder = false,
            bool requireCompleteLord = false, bool requireCompleteBorderHorse = false,
            bool requireCompleteBorderRider = false)
        {
            ArtOperation metadata = ArtScopeGuard.Begin("metadata", directory);
            try
            {
                var timer = Stopwatch.StartNew();
                var pages = new List<PageSpec>();
                var sizes = new List<(int Width, int Height)>();
                long pageFileBytes = 0;
                for (int page = 0; File.Exists(Path.Combine(directory, $"page{page}.dds")); page++)
                {
                    string colourPath = Path.Combine(directory, $"page{page}.dds");
                    string maskPath = Path.Combine(directory, $"page{page}_m.dds");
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
                    pageFileBytes += colourBytes + maskBytes;
                }
                if (pages.Count == 0) throw new FileNotFoundException("No page0.dds.", Path.Combine(directory, "page0.dds"));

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
                    ArtScopeGuard.Complete(metadata, 0, 0);
                    ArtScopeGuard.Dispose(metadata);
                    metadata = null;
                    ArtScopeGuard.Summary("metadata-published");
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

        // Grafted into HopliteAppearanceArt.Release. Inspect the wrapper registry
        // before any getter: cleanup must never realize unused appearance pages.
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
            TrustedPageIndex.PageIdentity page=TrustedPageIndex.Resolve(path);
            ArtOperation operation=ArtScopeGuard.Begin("header-read",path);
            try
            {
                using(var stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read))
                {
                    byte[] prefix=DdsHeader.ReadPrefix(stream);
                    DdsInfo info=DdsHeader.Validate(prefix,stream.Length,path);
                    TrustedPageIndex.Dimensions(page,info.Width,info.Height);
                    width=info.Width;height=info.Height;length=stream.Length;hash=page.Hash;
                    ArtScopeGuard.Complete(operation,prefix.LongLength,0);
                }
            }
            catch(Exception error){ArtScopeGuard.Fail(operation,error);throw;}
            finally{ArtScopeGuard.Dispose(operation);}
        }
    }
}
#endif
