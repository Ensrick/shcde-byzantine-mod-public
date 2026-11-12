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
        private static readonly HashSet<SampleKey> samples = new HashSet<SampleKey>();
        private const int Limit = 64;

        // Generated names are unsigned decimal slots. Keep the original current-culture
        // parser for signs, whitespace, overflow and unusual caller-supplied names.
        private static bool TryReadSlot(string name, int offset, out int slot)
        {
            NumberFormatInfo format = CultureInfo.CurrentCulture.NumberFormat;
            if (format.PositiveSign == "+" && format.NegativeSign == "-" && offset < name.Length)
            {
                int value = 0;
                for (int index = offset; index < name.Length; index++)
                {
                    int digit = name[index] - '0';
                    if ((uint)digit > 9 || value > (int.MaxValue - digit) / 10) goto Legacy;
                    value = value * 10 + digit;
                }
                slot = value; return true;
            }
        Legacy:
            return int.TryParse(name.Substring(offset), out slot);
        }

        // The old key was slot + ":" + chopFeet + ":" + (transparency > 0).
        // Positive decimal fields need no strings. Preserve ordinal equality even
        // if an unusual culture formats a negative chop value with a custom sign.
        private readonly struct SampleKey : IEquatable<SampleKey>
        {
            private readonly int slot, chop;
            private readonly bool faded;
            private readonly string legacyChop;
            private SampleKey(int slot, int chop, bool faded, string legacyChop)
            { this.slot = slot; this.chop = chop; this.faded = faded; this.legacyChop = legacyChop; }

            internal static SampleKey Create(int slot, int chop, bool faded)
            {
                if (chop >= 0 || CultureInfo.CurrentCulture.NumberFormat.NegativeSign == "-")
                    return new SampleKey(slot, chop, faded, null);
                string text = chop.ToString(CultureInfo.CurrentCulture);
                // A custom/empty sign can format a negative value exactly like an
                // ordinary positive key. Normalize only that exact textual match.
                if (int.TryParse(text, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out int canonical) &&
                    string.Equals(text, canonical.ToString(CultureInfo.InvariantCulture), StringComparison.Ordinal))
                    return new SampleKey(slot, canonical, faded, null);
                return new SampleKey(slot, 0, faded, text);
            }

            public bool Equals(SampleKey other) => slot == other.slot && faded == other.faded &&
                (legacyChop == null && other.legacyChop == null ? chop == other.chop :
                    legacyChop != null && other.legacyChop != null && string.Equals(legacyChop, other.legacyChop, StringComparison.Ordinal));
            public override bool Equals(object other) => other is SampleKey key && Equals(key);
            public override int GetHashCode()
            {
                unchecked
                {
                    int hash = slot * 397 ^ (legacyChop == null ? chop : StringComparer.Ordinal.GetHashCode(legacyChop));
                    return hash * 397 ^ (faded ? 1 : 0);
                }
            }
        }

        public static void Observe(SpriteRenderer renderer, int nativeImage, int chopFeet, int transparency)
        {
            if (samples.Count >= Limit || renderer == null) return;
            Sprite frame = SpriteArtwork.Normal(renderer.sprite);
            if (frame == null || frame.texture == null ||
                !frame.texture.name.StartsWith("ByzantineUnits_Sentinel_", StringComparison.Ordinal)) return;
            const string prefix = "ByzantineUnits_body_archer-";
            string name = frame.name;
            int slot;
            if (!name.StartsWith(prefix, StringComparison.Ordinal) ||
                !TryReadSlot(name, prefix.Length, out slot)) return;
            int local = slot % 2048;
            if (local < 1176 || local > 1367) return;
            int phase = (local - 1176) / 8 + 1;
            if (phase != 1 && phase != 13 && phase != 24) return;
            if (!samples.Add(SampleKey.Create(slot, chopFeet, transparency > 0))) return;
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
