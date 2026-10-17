using System;
using System.IO;
using UnityEngine;

namespace ByzantineTroopDds
{
    internal sealed class DdsInfo
    {
        public readonly int Width, Height, HeaderBytes, BlockBytes;
        public readonly long PayloadBytes;
        public readonly TextureFormat Format;
        internal DdsInfo(int width, int height, int header, int block, TextureFormat format)
        {
            Width = width; Height = height; HeaderBytes = header; BlockBytes = block; Format = format;
            PayloadBytes = checked((long)(width / 4) * (height / 4) * block);
        }
    }

    // The package conversion gate binds straight-alpha, bottom-up pixels and logical
    // frame rectangles to these physical dimensions. DDS has no row-orientation flag;
    // header validation cannot establish the authored pixels' orientation or fidelity.
    internal static class DdsHeader
    {
        private const uint Dxt1 = 0x31545844, Dxt5 = 0x35545844, Dx10 = 0x30315844;
        private const uint RequiredFlags = 0x81007, AllowedFlags = RequiredFlags | 0x20000;

        public static byte[] ReadPrefix(string path)
        {
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                byte[] header = ReadPrefix(stream);
                Validate(header, stream.Length, path);
                return header;
            }
        }

        internal static byte[] ReadPrefix(Stream stream)
        {
            var header = new byte[128];
            ReadExact(stream, header, 0, header.Length);
            if (U32(header, 84) != Dx10) return header;
            var extended = new byte[148];
            Array.Copy(header, extended, header.Length);
            ReadExact(stream, extended, header.Length, 20);
            return extended;
        }

        internal static void ReadExact(Stream stream, byte[] bytes, int offset, int count)
        {
            while (count > 0)
            {
                int read = stream.Read(bytes, offset, count);
                if (read == 0) throw new InvalidDataException("Truncated DDS data.");
                offset += read; count -= read;
            }
        }

        public static ValueTuple<int, int> Size(byte[] prefix, string name)
        {
            DdsInfo info = Validate(prefix, -1, name);
            return new ValueTuple<int, int>(info.Width, info.Height);
        }

        public static long PayloadBytes(TextureFormat format, int width, int height)
        {
            if (width < 4 || height < 4 || width > 32768 || height > 32768 || (width & 3) != 0 || (height & 3) != 0)
                throw new InvalidDataException("Invalid compressed troop texture dimensions.");
            int blockBytes;
            if (format == TextureFormat.DXT1) blockBytes = 8;
            else if (format == TextureFormat.DXT5 || format == TextureFormat.BC7) blockBytes = 16;
            else throw new InvalidDataException("Unsupported compressed troop texture format.");
            return checked((long)(width / 4) * (height / 4) * blockBytes);
        }

        public static DdsInfo Validate(byte[] data, long fileLength, string name)
        {
            if (data == null || data.Length < 128) throw Invalid(name, "header is truncated");
            if (U32(data, 0) != 0x20534444 || U32(data, 4) != 124 || U32(data, 76) != 32)
                throw Invalid(name, "magic or header size is invalid");
            uint flags = U32(data, 8);
            if ((flags & RequiredFlags) != RequiredFlags || (flags & ~AllowedFlags) != 0)
                throw Invalid(name, "required compressed 2D flags are invalid");
            uint width = U32(data, 16), height = U32(data, 12);
            if (width < 4 || height < 4 || width > 32768 || height > 32768 || (width & 3) != 0 || (height & 3) != 0)
                throw Invalid(name, "physical dimensions must be positive multiples of four within bounds");
            uint mips = U32(data, 28);
            // dwDepth is unused for 2D DDS; the pinned DirectXTex encoder writes one.
            // The flags, caps and DX10 layout checks independently forbid 3D data.
            if (U32(data, 24) > 1 || mips > 1 || ((flags & 0x20000) != 0 && mips != 1))
                throw Invalid(name, "only one 2D mip level is allowed");
            for (int offset = 32; offset < 76; offset += 4)
                if (U32(data, offset) != 0) throw Invalid(name, "reserved header data is nonzero");
            uint pixelFlags = U32(data, 80);
            if ((pixelFlags & 4) == 0 || (pixelFlags & ~5u) != 0)
                throw Invalid(name, "pixel format must be block compressed");
            for (int offset = 88; offset <= 104; offset += 4)
                if (U32(data, offset) != 0) throw Invalid(name, "uncompressed pixel fields are nonzero");
            if (U32(data, 108) != 0x1000 || U32(data, 112) != 0 || U32(data, 116) != 0 ||
                U32(data, 120) != 0 || U32(data, 124) != 0)
                throw Invalid(name, "arrays, cube maps, volumes and mip chains are forbidden");

            uint fourCC = U32(data, 84);
            int headerBytes = 128, blockBytes;
            TextureFormat format;
            if (fourCC == Dxt1) { format = TextureFormat.DXT1; blockBytes = 8; }
            else if (fourCC == Dxt5) { format = TextureFormat.DXT5; blockBytes = 16; }
            else if (fourCC == Dx10)
            {
                if (data.Length < 148) throw Invalid(name, "DX10 header is truncated");
                headerBytes = 148;
                // Installed SE ignores DX10 transfer/alpha declarations when uploading.
                // Accept only the exact UNORM contracts emitted by this conversion.
                uint dxgi = U32(data, 128);
                if (dxgi == 71) { format = TextureFormat.DXT1; blockBytes = 8; }
                else if (dxgi == 77) { format = TextureFormat.DXT5; blockBytes = 16; }
                else if (dxgi == 98) { format = TextureFormat.BC7; blockBytes = 16; }
                else throw Invalid(name, "DXGI format is unsupported");
                uint alpha = U32(data, 144);
                if (U32(data, 132) != 3 || U32(data, 136) != 0 || U32(data, 140) != 1 ||
                    (alpha != 0 && alpha != 1 && alpha != 3))
                    throw Invalid(name, "DX10 layout or straight-alpha declaration is invalid");
            }
            else throw Invalid(name, "FourCC is unsupported by the installed compressed uploader");

            var info = new DdsInfo((int)width, (int)height, headerBytes, blockBytes, format);
            if (U32(data, 20) != info.PayloadBytes) throw Invalid(name, "base-level linear size is inconsistent");
            if (fileLength >= 0 && fileLength != info.HeaderBytes + info.PayloadBytes)
                throw Invalid(name, "payload is truncated or contains unexpected trailing data");
            return info;
        }

        private static uint U32(byte[] data, int offset)
        {
            return (uint)data[offset] | (uint)data[offset + 1] << 8 |
                (uint)data[offset + 2] << 16 | (uint)data[offset + 3] << 24;
        }
        private static InvalidDataException Invalid(string name, string reason)
        { return new InvalidDataException("Invalid troop DDS " + name + ": " + reason + "."); }
    }
}
