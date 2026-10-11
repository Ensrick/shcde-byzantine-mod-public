using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace ByzantineTeamHeraldry
{
    // Post-assignment observation only: no native read/write, render capture,
    // image upload, clock change, or output override. Maximum64 session lines.
    public static class SentinelDeathDiagnostics
    {
        private static readonly HashSet<string> samples = new HashSet<string>();
        private const int Limit = 64;

        public static void Observe(SpriteRenderer renderer, int nativeImage, int chopFeet, int transparency)
        {
            if (samples.Count >= Limit || renderer == null) return;
            Sprite frame = SpriteArtwork.Normal(renderer.sprite);
            if (frame == null || frame.texture == null ||
                !frame.texture.name.StartsWith("ByzantineUnits_Sentinel_", StringComparison.Ordinal)) return;
            const string prefix = "ByzantineUnits_body_archer-";
            int slot;
            if (!frame.name.StartsWith(prefix, StringComparison.Ordinal) ||
                !int.TryParse(frame.name.Substring(prefix.Length), out slot)) return;
            int local = slot % 2048;
            if (local < 1176 || local > 1367) return;
            int phase = (local - 1176) / 8 + 1;
            if (phase != 1 && phase != 13 && phase != 24) return;
            string key = slot + ":" + chopFeet + ":" + (transparency > 0);
            if (!samples.Add(key)) return;
            Material material = renderer.sharedMaterial;
            string cutoff = material != null && material.HasProperty("_SpriteCutoff")
                ? material.GetFloat("_SpriteCutoff").ToString("R", CultureInfo.InvariantCulture) : "unknown";
            Console.WriteLine("sentinel-death-r4|native=" + (nativeImage - 1) + "|art=" + slot +
                "|phase=" + phase + "|facing=" + (local & 7) + "|bank=" + (slot / 2048) +
                "|chop=" + chopFeet + "|cutoff=" + cutoff + "|fade=" + transparency +
                "|alpha=" + renderer.color.a.ToString("R", CultureInfo.InvariantCulture) +
                "|rect=" + frame.rect.width + "x" + frame.rect.height +
                "|ppu=" + frame.pixelsPerUnit.ToString("R", CultureInfo.InvariantCulture) +
                "|assigned=true|pixels_observed=false");
        }
    }
}
