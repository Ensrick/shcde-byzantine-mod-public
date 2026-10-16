using System;
using System.Collections.Generic;
using System.IO;
using ByzantineStartupArt;
using ByzantineTeamHeraldry;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>One frame ready to draw: its sprite and the seven foot-clipping materials of its page.</summary>
    internal sealed class FrameArt
    {
        internal FrameArt(Sprite sprite, Material[] chopMaterials)
        {
            Sprite = sprite; ChopMaterials = chopMaterials;
        }

        // Deferred art (0fcff847): a page is decoded on its first draw, not at startup.
        internal Sprite Sprite { get => DeferredArt.GetSprite(this, field); }
        internal Material[] ChopMaterials { get => DeferredArt.GetMaterials(this, field); }
    }

    /// <summary>The art of one variant, indexed by carrier slot. A null entry keeps the native frame.</summary>
    internal sealed class VariantArt
    {
        internal VariantArt(UnitVariant variant, FrameArt[] normal, FrameArt[] alternate, string teamColour)
        {
            Variant = variant; Normal = normal; Alternate = alternate; TeamColour = teamColour;
            HasFrameAt = slot => (uint)slot < (uint)Normal.Length && Normal[slot] != null;
            IdleClipLengths = RelaxedIdle.Measure(variant.IdleClips, HasFrameAt);
        }

        internal UnitVariant Variant { get; }
        internal FrameArt[] Normal { get; }
        internal FrameArt[] Alternate { get; }
        internal string TeamColour { get; }
        /// <summary>Whether our atlas has a frame at a slot; built once so the sprite hook allocates nothing.</summary>
        internal Func<int, bool> HasFrameAt { get; }
        /// <summary>Playable length of each of the variant's relaxed-idle clips (0 = off); null when it has none.</summary>
        internal int[] IdleClipLengths { get; }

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
    /// Loads one variant's atlas (pageN.png, pageN_m.png, frames.tsv, manifest.json) after
    /// AtlasManifest has verified every byte against the manifest. Materials are built the way
    /// ByzantinePreview's committed PreviewArt.cs builds them, which follows the game's own
    /// spriteLoader (Unlit/TeamColour, _TeamMask, _SpriteCutoff). Unity thread only.
    /// </summary>
    internal static class UnitArtLoader
    {
        internal static VariantArt Load(string directory, UnitVariant variant, Shader shader)
        {
            // Deferred art (0fcff847): verified metadata now, pages on first use (DemandLoader).
            return DemandLoader.Load(directory, variant, shader);
        }

        /// <summary>
        /// Seven materials per page, as the game builds its unit materials: Unlit/TeamColour, the
        /// page's mask as _TeamMask, and _SpriteCutoff 0 for level 0, (level + 4) / 20 above it.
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

        private static Texture2D LoadTexture(byte[] png, string name, ManifestPage info)
        {
            var texture = new Texture2D(2, 2, TextureFormat.RGBA32, false)
            {
                name = name,
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
            };
            // markNonReadable frees the CPU copy once the page is on the graphics card.
            if (!texture.LoadImage(png, true))
            {
                UnityEngine.Object.Destroy(texture);
                throw new InvalidDataException("Unity could not decode " + name);
            }
            if (texture.width != info.Width || texture.height != info.Height)
            {
                UnityEngine.Object.Destroy(texture);
                throw new InvalidDataException($"{name} decoded as {texture.width}x{texture.height}, not {info.Width}x{info.Height}.");
            }
            return SpriteArtwork.CaptureBytes(Keep(texture), png);
        }

        private static T Keep<T>(T asset) where T : UnityEngine.Object
        {
            asset.hideFlags = HideFlags.HideAndDontSave;
            UnityEngine.Object.DontDestroyOnLoad(asset);
            return asset;
        }
    }
}
