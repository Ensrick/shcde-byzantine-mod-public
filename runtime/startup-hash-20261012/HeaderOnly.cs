using System;
using System.IO;

namespace ByzantineStartupHash
{
    // Only HopliteAppearanceArt.Preflight's existing Size validator consumes this
    // buffer. Hash inventories still read and verify every byte independently.
    public static class HeaderOnly
    {
        public static byte[] Read(string path)
        {
            var bytes = new byte[24];
            int count = 0;
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                while (count < bytes.Length)
                {
                    int read = stream.Read(bytes, count, bytes.Length - count);
                    if (read == 0) break;
                    count += read;
                }
            }
            if (count == bytes.Length) return bytes;
            var truncated = new byte[count];
            Array.Copy(bytes, truncated, count);
            return truncated;
        }
    }
}
