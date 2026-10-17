using System;
using System.Collections.Generic;
using System.IO;

namespace ByzantineIconBearer
{
    // Managed-only manifest parsing: the Unity game's Mono profile does not ship
    // System.Runtime.Serialization. Use the repository's existing atlas parser.
    internal sealed class AttackManifest
    {
        internal sealed class Page
        {
            internal string Name, Mask, Hash, MaskHash;
            internal int Width, Height;
        }
        internal string Unit, FramesHash;
        internal Page[] Pages;
        internal static AttackManifest Parse(string text)
        {
            if (!(AtlasJson.Parse(text) is Dictionary<string, object> root))
                throw new InvalidDataException("Attack manifest is not an object.");
            if (!(root.TryGetValue("pages", out object value) && value is List<object> pages) || pages.Count == 0)
                throw new InvalidDataException("Attack manifest has no pages.");
            var manifest = new AttackManifest { Unit = Text(root, "unit"), FramesHash = Hash(root, "framesSha256"), Pages = new Page[pages.Count] };
            for (int i = 0; i < pages.Count; i++)
            {
                if (!(pages[i] is Dictionary<string, object> page)) throw new InvalidDataException("Invalid attack page.");
                manifest.Pages[i] = new Page {
                    Name = DdsName(page, "name"), Mask = DdsName(page, "mask"), Hash = Hash(page, "sha256"),
                    MaskHash = Hash(page, "maskSha256"), Width = Int(page, "width"), Height = Int(page, "height")
                };
            }
            return manifest;
        }
        private static string DdsName(Dictionary<string, object> obj, string key)
        {
            string name = Text(obj, key);
            // Names remain metadata-driven. Only a simple selected DDS basename is
            // accepted; unrelated protected PNG originals may remain beside it.
            if (Path.GetFileName(name) != name || Path.IsPathRooted(name) ||
                name.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0 ||
                !string.Equals(Path.GetExtension(name), ".dds", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Invalid attack DDS name: " + key);
            return name;
        }
        private static string Text(Dictionary<string, object> obj, string key)
        {
            if (!obj.TryGetValue(key, out object value) || !(value is string s) || string.IsNullOrEmpty(s))
                throw new InvalidDataException("Missing/invalid attack field: " + key);
            return s;
        }
        private static string Hash(Dictionary<string, object> obj, string key)
        {
            string s = Text(obj, key);
            if (s.Length != 64) throw new InvalidDataException("Invalid attack SHA-256: " + key);
            foreach (char c in s) if (!Uri.IsHexDigit(c)) throw new InvalidDataException("Invalid attack SHA-256: " + key);
            return s;
        }
        private static int Int(Dictionary<string, object> obj, string key)
        {
            if (!obj.TryGetValue(key, out object value) || !(value is double n) || double.IsNaN(n) || double.IsInfinity(n) ||
                n < 1 || n > int.MaxValue || n != Math.Truncate(n)) throw new InvalidDataException("Invalid attack integer: " + key);
            return (int)n;
        }
    }
}
