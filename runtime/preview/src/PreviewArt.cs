using System;
using System.Collections.Generic;
using System.IO;
using ByzantineTeamHeraldry;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>One preview frame ready to draw: its sprite and the seven foot-clipping materials of its page.</summary>
    internal sealed class FrameArt
    {
        internal FrameArt(Sprite sprite, Material[] chopMaterials)
        {
            Sprite = sprite; ChopMaterials = chopMaterials;
        }

        internal Sprite Sprite { get; }
        internal Material[] ChopMaterials { get; }
    }

    /// <summary>The preview art for one stock sprite file, indexed by carrier slot.</summary>
    internal sealed class FileArt
    {
        internal FileArt(PreviewUnit unit, CarrierFile file, FrameArt[] normal, FrameArt[] alternate)
        {
            Unit = unit; File = file; Normal = normal; Alternate = alternate;
        }

        internal PreviewUnit Unit { get; }
        internal CarrierFile File { get; }
        internal FrameArt[] Normal { get; }
        internal FrameArt[] Alternate { get; }

        internal int NormalCount => Count(Normal);
        internal int AlternateCount => Count(Alternate);

        private static int Count(FrameArt[] frames)
        {
            int n = 0;
            foreach (FrameArt frame in frames) if (frame != null) n++;
            return n;
        }
    }

    /// <summary>
    /// Loads one unit file's pages (pageN.png with pageN_m.png) and frames.tsv from
    /// units/&lt;Unit&gt;/&lt;file&gt;/ into sprites and materials the game's TeamColour shader can draw.
    /// Must run on the Unity thread.
    /// </summary>
    internal static class PreviewArtLoader
    {
        /// <summary>
        /// Validate an entire private table before any Unity textures/materials/sprites
        /// are allocated. Load repeats the check after reading the assets, so a changed table
        /// cannot turn a partial atlas into a live visual track.
        /// </summary>
        internal static void PreflightCompleteAlert(string directory, int maxSlot)
        {
            PreflightCompletePrivateAtlas(directory, maxSlot, HopliteAlertSequence.IsCompleteAtlas,
                "Private alert atlas requires slots 0–239, each once, normal only.");
        }

        internal static void PreflightCompleteRest(string directory, int maxSlot)
        {
            PreflightCompletePrivateAtlas(directory, maxSlot, HopliteRestSequence.IsCompleteAtlas,
                "Private rest atlas requires slots 0–255, each once, normal only.");
        }

        internal static void PreflightCompleteDig(string directory, int maxSlot)
        {
            PreflightCompletePrivateAtlas(directory, maxSlot, HopliteDigSequence.IsCompleteAtlas,
                "Private dig atlas requires slots 0–119, each once, normal only.");
        }

        internal static void PreflightCompleteLadder(string directory, int maxSlot)
        {
            PreflightCompletePrivateAtlas(directory, maxSlot, HopliteLadderSequence.IsCompleteAtlas,
                "Private ladder atlas requires slots 0–95, each once, normal only.");
        }

        internal static void PreflightCompleteLord(string directory, int maxSlot)
        {
            PreflightCompletePrivateAtlas(directory, maxSlot, IsCompleteLordAtlas,
                "Private Lord atlas requires all 1,680 normal and 256 alternate slots, each once.");
        }

        internal static void PreflightCompleteBorderRider(string directory, int maxSlot, bool horse)
        {
            PreflightCompletePrivateAtlas(directory, maxSlot,
                horse ? BorderRiderSlots.IsCompleteHorseAtlas : BorderRiderSlots.IsCompleteRiderAtlas,
                horse ? "Border Rider horse atlas requires 1,296 normal and 256 alternate sparse slots."
                      : "Border Rider rider atlas requires 1,168 normal and 128 alternate sparse slots.");
        }

        private static bool IsCompleteLordAtlas(IReadOnlyList<FrameEntry> entries)
        {
            var keys = new List<(int Slot, bool Alternate)>(entries.Count);
            foreach (FrameEntry entry in entries) keys.Add((entry.Slot, entry.Alternate));
            return LordAppearanceData.IsCompleteAtlas(keys);
        }

        private static void PreflightCompletePrivateAtlas(string directory, int maxSlot,
            Func<IReadOnlyList<FrameEntry>, bool> isComplete, string incompleteMessage)
        {
            var sizes = new List<(int Width, int Height)>();
            for (int page = 0; File.Exists(Path.Combine(directory, $"page{page}.png")); page++)
            {
                string colourPath = Path.Combine(directory, $"page{page}.png");
                string maskPath = Path.Combine(directory, $"page{page}_m.png");
                if (!File.Exists(maskPath)) throw new FileNotFoundException("Missing mask page.", maskPath);
                (int width, int height) = PngSize(colourPath);
                if (PngSize(maskPath) != (width, height))
                    throw new InvalidDataException($"page{page} and its mask differ in size.");
                sizes.Add((width, height));
            }
            if (sizes.Count == 0) throw new FileNotFoundException("No page0.png.", Path.Combine(directory, "page0.png"));
            List<FrameEntry> entries = FrameTable.Parse(
                File.ReadAllText(Path.Combine(directory, "frames.tsv")), sizes, maxSlot);
            if (!isComplete(entries)) throw new InvalidDataException(incompleteMessage);
        }

        internal static FileArt Load(string directory, PreviewUnit unit, CarrierFile file, Shader shader,
            bool requireCompleteAlert = false, bool requireCompleteRest = false,
            bool requireCompleteDig = false, bool requireCompleteLadder = false,
            bool requireCompleteLord = false, bool requireCompleteBorderHorse = false,
            bool requireCompleteBorderRider = false)
        {
            var pages = new List<(Texture2D Colour, Material[] Chop)>();
            var sizes = new List<(int Width, int Height)>();
            try
            {
                for (int page = 0; File.Exists(Path.Combine(directory, $"page{page}.png")); page++)
                {
                    string colourPath = Path.Combine(directory, $"page{page}.png");
                    string maskPath = Path.Combine(directory, $"page{page}_m.png");
                    if (!File.Exists(maskPath)) throw new FileNotFoundException("Missing mask page.", maskPath);
                    (int width, int height) = PngSize(colourPath);
                    if (PngSize(maskPath) != (width, height))
                        throw new InvalidDataException($"page{page} and its mask differ in size.");
                    if (width > SystemInfo.maxTextureSize || height > SystemInfo.maxTextureSize)
                        throw new InvalidDataException($"page{page} is {width}x{height}; this graphics card allows {SystemInfo.maxTextureSize}.");
                    string label = $"ByzantinePreview_{unit.Name}_{file.Name}_page{page}";
                    Texture2D colour = LoadTexture(colourPath, label);
                    Texture2D mask = LoadTexture(maskPath, label + "_m");
                    pages.Add((colour, ChopMaterials(shader, mask, label)));
                    sizes.Add((width, height));
                }
                if (pages.Count == 0) throw new FileNotFoundException("No page0.png.", Path.Combine(directory, "page0.png"));

                string table = File.ReadAllText(Path.Combine(directory, "frames.tsv"));
                var normal = new FrameArt[file.MaxSlot + 1];
                var alternate = new FrameArt[file.MaxSlot + 1];
                List<FrameEntry> entries = FrameTable.Parse(table, sizes, file.MaxSlot);
                if (requireCompleteAlert && !HopliteAlertSequence.IsCompleteAtlas(entries))
                    throw new InvalidDataException("Private alert atlas changed after preflight and is incomplete.");
                if (requireCompleteRest && !HopliteRestSequence.IsCompleteAtlas(entries))
                    throw new InvalidDataException("Private rest atlas changed after preflight and is incomplete.");
                if (requireCompleteDig && !HopliteDigSequence.IsCompleteAtlas(entries))
                    throw new InvalidDataException("Private dig atlas changed after preflight and is incomplete.");
                if (requireCompleteLadder && !HopliteLadderSequence.IsCompleteAtlas(entries))
                    throw new InvalidDataException("Private ladder atlas changed after preflight and is incomplete.");
                if (requireCompleteLord && !IsCompleteLordAtlas(entries))
                    throw new InvalidDataException("Private Lord atlas changed after preflight and is incomplete.");
                if (requireCompleteBorderHorse && !BorderRiderSlots.IsCompleteHorseAtlas(entries))
                    throw new InvalidDataException("Border Rider horse atlas changed after preflight and is incomplete.");
                if (requireCompleteBorderRider && !BorderRiderSlots.IsCompleteRiderAtlas(entries))
                    throw new InvalidDataException("Border Rider rider atlas changed after preflight and is incomplete.");
                foreach (FrameEntry entry in entries)
                {
                    (Texture2D colour, Material[] chop) = pages[entry.Page];
                    Sprite sprite = Sprite.Create(colour, new Rect(entry.X, entry.Y, entry.Width, entry.Height),
                        new Vector2(entry.PivotX, entry.PivotY), entry.PixelsPerUnit, 0, SpriteMeshType.FullRect);
                    sprite.name = $"ByzantinePreview_{file.Name}-{entry.Slot}{(entry.Alternate ? "x" : "")}";
                    Keep(sprite);
                    (entry.Alternate ? alternate : normal)[entry.Slot] = new FrameArt(sprite, chop);
                }
                return new FileArt(unit, file, normal, alternate);
            }
            catch
            {
                foreach ((Texture2D colour, Material[] chop) in pages)
                {
                    UnityEngine.Object.Destroy(colour);
                    foreach (Material material in chop) UnityEngine.Object.Destroy(material);
                }
                throw;
            }
        }

        /// <summary>
        /// Seven materials per page, built exactly as the game builds its own unit materials
        /// (spriteLoader.cs 486-501): Unlit/TeamColour, the page's mask as _TeamMask, and
        /// _SpriteCutoff 0 for level 0, (level + 4) / 20 above it.
        /// </summary>
        private static Material[] ChopMaterials(Shader shader, Texture2D mask, string label)
        {
            var materials = new Material[7];
            for (int level = 0; level < materials.Length; level++)
            {
                var material = new Material(shader) { name = $"{label}_chop{level}" };
                material.SetTexture("_TeamMask", mask);
                material.SetFloat("_SpriteCutoff", level == 0 ? 0f : (level + 4f) / 20f);
                materials[level] = Keep(material);
            }
            return materials;
        }

        private static Texture2D LoadTexture(string path, string name)
        {
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false)
            {
                name = name,
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
            };
            // markNonReadable frees the CPU copy once the page is on the graphics card.
            if (!texture.LoadImage(File.ReadAllBytes(path), true))
            {
                UnityEngine.Object.Destroy(texture);
                throw new InvalidDataException("Unity could not decode " + path);
            }
            // Team heraldry (b2764241 Graft.cs): the standing preview keeps this page's pixels.
            return SpriteArtwork.CaptureFile(Keep(texture), path);
        }

        private static T Keep<T>(T asset) where T : UnityEngine.Object
        {
            asset.hideFlags = HideFlags.HideAndDontSave;
            UnityEngine.Object.DontDestroyOnLoad(asset);
            return asset;
        }

        /// <summary>Width and height from a PNG's IHDR chunk, read before decoding the image.</summary>
        private static (int Width, int Height) PngSize(string path)
        {
            var header = new byte[24];
            using (FileStream stream = File.OpenRead(path))
            {
                if (stream.Read(header, 0, header.Length) != header.Length || header[0] != 0x89 || header[1] != (byte)'P' ||
                    header[12] != (byte)'I' || header[13] != (byte)'H' || header[14] != (byte)'D' || header[15] != (byte)'R')
                    throw new InvalidDataException("Not a PNG file: " + path);
            }
            int width = header[16] << 24 | header[17] << 16 | header[18] << 8 | header[19];
            int height = header[20] << 24 | header[21] << 16 | header[22] << 8 | header[23];
            return (width, height);
        }
    }
}
