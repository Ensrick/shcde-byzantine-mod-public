using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Text.Json;

/// <summary>
/// Team colour evidence taken from the shipped files themselves. The game tints a sprite by the
/// owner colour it puts in renderer.color (spriteLoader.GetGMMaterial returns gmColors[file][colour],
/// SpriteMapping.SetBodySprite assigns it), weighted by the red channel of the page's _TeamMask. Our
/// hook keeps that renderer.color and binds our own mask page, so a unit shows team colour exactly
/// where its mask pages have red. This decodes every mask page (8-bit RGBA or RGB PNG, no
/// interlace, as build_preview_assets.py writes them) and counts pixels with red above zero.
/// </summary>
internal static class TeamMaskChecks
{
    /// <summary>
    /// Red-pixel count of every mask page of an atlas folder, and what its manifest claims:
    /// teamColour, teamMaskStrength and teamMaskRedPixels (the last two may be absent).
    /// </summary>
    internal static (long Red, string Colour, double? Strength, long? Claimed) Measure(string atlasFolder)
    {
        using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.Combine(atlasFolder, "manifest.json")));
        JsonElement root = manifest.RootElement;
        long red = 0;
        foreach (JsonElement page in root.GetProperty("pages").EnumerateArray())
            red += CountRed(File.ReadAllBytes(Path.Combine(atlasFolder, page.GetProperty("mask").GetString())));
        string colour = root.TryGetProperty("teamColour", out JsonElement c) ? c.GetString() : null;
        double? strength = root.TryGetProperty("teamMaskStrength", out JsonElement s) ? s.GetDouble() : null;
        long? claimed = root.TryGetProperty("teamMaskRedPixels", out JsonElement r) ? r.GetInt64() : null;
        return (red, colour, strength, claimed);
    }

    /// <summary>True when the manifest says the packer kept the mask's red channel.</summary>
    internal static bool ClaimsTeamColour(string colour) =>
        colour != null && !colour.StartsWith("none", StringComparison.OrdinalIgnoreCase);

    /// <summary>
    /// Measure one atlas and report whether its mask pages agree with its manifest: a zeroed
    /// ("none ...") atlas must have no red at all, and a stated teamMaskRedPixels must equal the
    /// decoded count. Returns the text the dry run shows for the unit.
    /// </summary>
    internal static string Check(string atlasFolder, string unit, Action<bool, string> report)
    {
        (long red, string colour, double? strength, long? claimed) = Measure(atlasFolder);
        bool consistent = (claimed == null || claimed == red) && (ClaimsTeamColour(colour) || red == 0);
        report(consistent, $"{unit}: team mask red in {red} pixels across its mask pages; manifest '{colour ?? "not stated"}'" +
            (strength != null ? $", strength {strength}" : "") + (claimed != null ? $", teamMaskRedPixels {claimed}" : "") +
            (consistent ? "" : " (the mask pages and the manifest disagree)"));
        return $"team colour in {red} pixels";
    }

    /// <summary>Pixels whose red channel is above zero in one PNG.</summary>
    internal static long CountRed(byte[] png)
    {
        if (png.Length < 33 || png[0] != 0x89 || png[1] != (byte)'P' || png[2] != (byte)'N' || png[3] != (byte)'G')
            throw new InvalidDataException("not a PNG");
        int width = 0, height = 0, channels = 0;
        var idat = new MemoryStream();
        int at = 8;
        while (at + 8 <= png.Length)
        {
            int length = png[at] << 24 | png[at + 1] << 16 | png[at + 2] << 8 | png[at + 3];
            string type = Encoding.ASCII.GetString(png, at + 4, 4);
            int data = at + 8;
            if (length < 0 || data + length > png.Length) throw new InvalidDataException("truncated PNG chunk");
            if (type == "IHDR")
            {
                width = png[data] << 24 | png[data + 1] << 16 | png[data + 2] << 8 | png[data + 3];
                height = png[data + 4] << 24 | png[data + 5] << 16 | png[data + 6] << 8 | png[data + 7];
                byte depth = png[data + 8], colourType = png[data + 9], interlace = png[data + 12];
                if (depth != 8 || interlace != 0 || (colourType != 6 && colourType != 2))
                    throw new InvalidDataException($"unsupported mask PNG (depth {depth}, colour type {colourType}, interlace {interlace})");
                channels = colourType == 6 ? 4 : 3;
            }
            else if (type == "IDAT") idat.Write(png, data, length);
            else if (type == "IEND") break;
            at = data + length + 4; // skip the CRC
        }
        if (width <= 0 || height <= 0 || channels == 0) throw new InvalidDataException("PNG without IHDR");
        int stride = width * channels;
        var previous = new byte[stride];
        var current = new byte[stride];
        long red = 0;
        idat.Position = 0;
        using (var inflate = new ZLibStream(idat, CompressionMode.Decompress))
        {
            for (int y = 0; y < height; y++)
            {
                int filter = inflate.ReadByte();
                if (filter < 0) throw new InvalidDataException("truncated PNG image data");
                inflate.ReadExactly(current, 0, stride);
                Unfilter(filter, current, previous, channels);
                for (int x = 0; x < stride; x += channels)
                    if (current[x] != 0) red++;
                (previous, current) = (current, previous);
            }
        }
        return red;
    }

    private static void Unfilter(int filter, byte[] line, byte[] up, int bpp)
    {
        switch (filter)
        {
            case 0: return;
            case 1:
                for (int i = bpp; i < line.Length; i++) line[i] += line[i - bpp];
                return;
            case 2:
                for (int i = 0; i < line.Length; i++) line[i] += up[i];
                return;
            case 3:
                for (int i = 0; i < line.Length; i++)
                    line[i] += (byte)(((i >= bpp ? line[i - bpp] : 0) + up[i]) >> 1);
                return;
            case 4:
                for (int i = 0; i < line.Length; i++)
                {
                    int a = i >= bpp ? line[i - bpp] : 0, b = up[i], c = i >= bpp ? up[i - bpp] : 0;
                    int p = a + b - c, pa = Math.Abs(p - a), pb = Math.Abs(p - b), pc = Math.Abs(p - c);
                    line[i] += (byte)(pa <= pb && pa <= pc ? a : pb <= pc ? b : c);
                }
                return;
            default: throw new InvalidDataException("bad PNG filter " + filter);
        }
    }
}
