using System;
using System.IO;
using System.Text;

namespace ByzantineSelfTest
{
    // Pure descriptor classification. No pointer reads, OS calls or lifetime authority.
    internal static class S3PlacementStoragePolicy
    {
        internal const uint ReceiverExtent = 0x204e750;
        internal const int MaximumHeaderBytes = 8192;
        internal static readonly uint[] Offsets = { 0x204e724, 0x204e728, 0x204e730, 0x204e738, 0x204e740, 0x204e748, 0x204e74c };

        internal readonly struct Section
        {
            internal readonly string Name;
            internal readonly uint Rva, VirtualSize, RawSize, Characteristics;
            internal Section(string name, uint rva, uint size, uint raw, uint flags)
            { Name = name; Rva = rva; VirtualSize = size; RawSize = raw; Characteristics = flags; }
        }

        internal sealed class Layout
        {
            internal readonly uint SizeOfImage;
            internal readonly Section[] Sections;
            internal Layout(uint image, Section[] sections) { SizeOfImage = image; Sections = sections; }
            internal Section? Find(ulong rva, uint length)
            {
                if (length == 0 || rva > ulong.MaxValue - length) return null;
                Section? found = null;
                foreach (var section in Sections)
                    if (section.VirtualSize != 0 && rva < (ulong)section.Rva + section.VirtualSize && section.Rva < rva + length)
                    {
                        // Even a section intersecting only one requested byte makes classification ambiguous.
                        if (!Contains(section.Rva, section.VirtualSize, rva, length) || found.HasValue) return null;
                        found = section;
                    }
                return found;
            }
        }

        internal static bool Contains(ulong start, ulong length, ulong address, uint count)
            => count != 0 && length != 0 && start <= ulong.MaxValue - length && address >= start &&
                address <= ulong.MaxValue - count && address + count <= start + length;

        internal static bool ReceiverRva(ulong module, uint imageSize, ulong receiver, out ulong rva)
        {
            rva = 0;
            if (module == 0 || receiver == 0 || !Contains(module, imageSize, receiver, ReceiverExtent)) return false;
            rva = receiver - module; return true;
        }

        internal static bool ModuleReadable(ulong module, ulong address, uint count,
            ulong region, ulong length, ulong allocationBase, uint state, uint protect, uint type)
        {
            uint access = protect & 0xff;
            return module != 0 && allocationBase == module && state == 0x1000 && type == 0x1000000 &&
                (protect & 0x100) == 0 &&
                (access == 2 || access == 4 || access == 8 || access == 0x20 || access == 0x40 || access == 0x80) &&
                Contains(region, length, address, count);
        }

        internal static Layout Parse(byte[] header, long fileLength)
        {
            if (header == null || header.Length < 64 || header.Length > MaximumHeaderBytes || fileLength < header.Length || U16(header, 0) != 0x5a4d)
                throw new InvalidDataException("Bounded PE DOS header required.");
            int pe = I32(header, 0x3c);
            if (pe < 64 || pe > 4096 || pe > header.Length - 24 || U32(header, pe) != 0x4550 || U16(header, pe + 4) != 0x8664)
                throw new InvalidDataException("PE x64 header differs.");
            int count = U16(header, pe + 6), optional = U16(header, pe + 20), table = pe + 24 + optional;
            if (count < 1 || count > 64 || optional < 112 || optional > 1024 || table > header.Length - count * 40 || U16(header, pe + 24) != 0x20b)
                throw new InvalidDataException("PE32+ section table differs.");
            uint image = U32(header, pe + 24 + 56);
            if (image == 0) throw new InvalidDataException("PE image size is zero.");
            var sections = new Section[count];
            for (int i = 0; i < count; i++)
            {
                int at = table + i * 40;
                uint size = U32(header, at + 8), rva = U32(header, at + 12), raw = U32(header, at + 16);
                if (size != 0 && !Contains(0, image, rva, size)) throw new InvalidDataException("Section virtual extent exceeds image.");
                string name = Encoding.ASCII.GetString(header, at, 8).TrimEnd('\0');
                sections[i] = new Section(name, rva, size, raw, U32(header, at + 36));
            }
            return new Layout(image, sections);
        }

        private static ushort U16(byte[] bytes, int at) => BitConverter.ToUInt16(bytes, at);
        private static uint U32(byte[] bytes, int at) => BitConverter.ToUInt32(bytes, at);
        private static int I32(byte[] bytes, int at) => BitConverter.ToInt32(bytes, at);
    }
}
