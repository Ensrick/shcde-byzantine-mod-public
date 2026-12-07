using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;

namespace HospitallerTest
{
    // 0.1.3.3: decodes the atlas page format (8-bit RGBA, non-interlaced, no colour/gamma chunks) off the
    // Unity thread into the bytes Unity's own LoadImage produces for it: rows bottom-up, RGBA32 or ARGB32
    // channel order. Anything outside that format returns false so the caller keeps Unity's decoder.
    // Integrity is not this class's job: callers decode only bytes whose SHA-256 already matched.
    internal static class PngDecoder
    {
        private static readonly byte[] Signature = { 137, 80, 78, 71, 13, 10, 26, 10 };

        internal static bool TryDecode(byte[] png, bool argb, Func<int, byte[]> rent,
            out byte[] pixels, out int width, out int height, out string reason)
        {
            pixels = null; width = height = 0;
            try { return Decode(png, argb, rent, out pixels, out width, out height, out reason); }
            catch (Exception ex) // any surprise falls back to Unity's decoder on the same verified bytes
            {
                pixels = null; reason = "unreadable: " + ex.Message; return false;
            }
        }

        private static bool Decode(byte[] png, bool argb, Func<int, byte[]> rent,
            out byte[] pixels, out int width, out int height, out string reason)
        {
            pixels = null; width = height = 0;
            if (png == null || png.Length < 8 + 25 + 12) { reason = "too short"; return false; }
            for (int i = 0; i < Signature.Length; i++)
                if (png[i] != Signature[i]) { reason = "not a PNG"; return false; }
            int pos = 8, bitDepth = -1, colourType = -1, compression = -1, filter = -1, interlace = -1;
            bool header = false, end = false;
            var idat = new List<KeyValuePair<int, int>>();
            long idatBytes = 0;
            while (!end)
            {
                if (pos + 12 > png.Length) { reason = "truncated chunk"; return false; }
                uint length = BigEndian(png, pos);
                if (length > int.MaxValue || pos + 12L + length > png.Length) { reason = "chunk length"; return false; }
                string type = new string(new[] { (char)png[pos + 4], (char)png[pos + 5], (char)png[pos + 6], (char)png[pos + 7] });
                int data = pos + 8;
                if (!header && type != "IHDR") { reason = "IHDR not first"; return false; }
                switch (type)
                {
                    case "IHDR":
                        if (header || length != 13) { reason = "IHDR"; return false; }
                        uint w = BigEndian(png, data), h = BigEndian(png, data + 4);
                        if (w == 0 || h == 0 || w > 16384 || h > 16384) { reason = "size"; return false; }
                        width = (int)w; height = (int)h;
                        bitDepth = png[data + 8]; colourType = png[data + 9]; compression = png[data + 10];
                        filter = png[data + 11]; interlace = png[data + 12]; header = true;
                        break;
                    case "IDAT": idat.Add(new KeyValuePair<int, int>(data, (int)length)); idatBytes += length; break;
                    case "IEND": end = true; break;
                    // Ancillary chunks without any effect on decoded samples.
                    case "tEXt": case "zTXt": case "iTXt": case "tIME": case "pHYs": break;
                    // PLTE, tRNS, gAMA, cHRM, sRGB, iCCP, sBIT and anything unknown: keep Unity's decoder.
                    default: reason = "chunk " + type; return false;
                }
                pos = data + (int)length + 4;
            }
            if (bitDepth != 8 || colourType != 6 || compression != 0 || filter != 0 || interlace != 0)
            { reason = $"format depth={bitDepth} colour={colourType} interlace={interlace}"; return false; }
            if (idat.Count == 0 || idatBytes < 2 || idatBytes > int.MaxValue) { reason = "IDAT"; return false; }
            var z = new byte[idatBytes];
            int at = 0;
            foreach (var part in idat) { Buffer.BlockCopy(png, part.Key, z, at, part.Value); at += part.Value; }
            if ((z[0] & 0x0F) != 8 || (z[0] >> 4) > 7 || (z[1] & 0x20) != 0 || ((z[0] << 8) | z[1]) % 31 != 0)
            { reason = "zlib header"; return false; }
            int stride = checked(width * 4);
            byte[] output = rent(checked(stride * height));
            if (output == null || output.Length != stride * height) { reason = "buffer"; return false; }
            var previous = new byte[stride];
            var current = new byte[stride];
            using (var compressed = new MemoryStream(z, 2, z.Length - 2, false))
            using (var inflate = new DeflateStream(compressed, CompressionMode.Decompress))
            {
                for (int y = 0; y < height; y++)
                {
                    int type = inflate.ReadByte();
                    if (type < 0 || !ReadExactly(inflate, current, stride)) { reason = "truncated image data"; return false; }
                    if (!Unfilter(type, current, previous)) { reason = "filter " + type; return false; }
                    int row = (height - 1 - y) * stride; // Unity textures start at the bottom row
                    if (!argb) Buffer.BlockCopy(current, 0, output, row, stride);
                    else ToArgb(current, output, row, width);
                    byte[] swap = previous; previous = current; current = swap;
                }
                if (inflate.ReadByte() >= 0) { reason = "extra image data"; return false; }
            }
            pixels = output; reason = null;
            return true;
        }

        // R,G,B,A bytes to A,R,G,B: on little-endian x86/x64 one 32-bit rotate per pixel (0.1.3.4; was a byte loop).
        private static unsafe void ToArgb(byte[] rgba, byte[] output, int offset, int pixels)
        {
            fixed (byte* source = rgba, target = output)
            {
                uint* from = (uint*)source, to = (uint*)(target + offset);
                for (int i = 0; i < pixels; i++) { uint v = from[i]; to[i] = (v << 8) | (v >> 24); }
            }
        }

        private static bool ReadExactly(Stream stream, byte[] buffer, int count)
        {
            int read = 0;
            while (read < count)
            {
                int n = stream.Read(buffer, read, count - read);
                if (n <= 0) return false;
                read += n;
            }
            return true;
        }

        // PNG filter reconstruction for 4 bytes per pixel (PNG specification section 9). Pointer loops: this runs
        // over every decoded byte, and Mono does not remove array bounds checks the way the desktop CLR does.
        private static unsafe bool Unfilter(int type, byte[] row, byte[] up)
        {
            int n = row.Length;
            if (type < 0 || type > 4) return false;
            if (type == 0) return true;
            fixed (byte* r = row, u = up)
            {
                switch (type)
                {
                    case 1: for (int i = 4; i < n; i++) r[i] = (byte)(r[i] + r[i - 4]); break;
                    case 2: for (int i = 0; i < n; i++) r[i] = (byte)(r[i] + u[i]); break;
                    case 3:
                        for (int i = 0; i < 4; i++) r[i] = (byte)(r[i] + (u[i] >> 1));
                        for (int i = 4; i < n; i++) r[i] = (byte)(r[i] + ((r[i - 4] + u[i]) >> 1));
                        break;
                    default:
                        for (int i = 0; i < 4; i++) r[i] = (byte)(r[i] + u[i]); // Paeth with a = c = 0 predicts b
                        for (int i = 4; i < n; i++)
                        {
                            int a = r[i - 4], b = u[i], c = u[i - 4];
                            int pa = b - c, pb = a - c, pc = pa + pb; // |p-a|, |p-b|, |p-c| before the sign fix
                            if (pa < 0) pa = -pa;
                            if (pb < 0) pb = -pb;
                            if (pc < 0) pc = -pc;
                            r[i] = (byte)(r[i] + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c));
                        }
                        break;
                }
            }
            return true;
        }

        private static uint BigEndian(byte[] b, int i) =>
            (uint)(b[i] << 24 | b[i + 1] << 16 | b[i + 2] << 8 | b[i + 3]);
    }
}
