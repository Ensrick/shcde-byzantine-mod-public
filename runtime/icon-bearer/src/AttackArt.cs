using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Security.Cryptography;
using UnityEngine;

namespace ByzantineIconBearer
{
    internal sealed class AttackArt : IDisposable
    {
        [DataContract] internal sealed class Manifest
        {
            [DataMember(Name = "unit")] public string Unit { get; set; }
            [DataMember(Name = "framesSha256")] public string FramesHash { get; set; }
            [DataMember(Name = "pages")] public Page[] Pages { get; set; }
        }
        [DataContract] internal sealed class Page
        {
            [DataMember(Name = "name")] public string Name { get; set; }
            [DataMember(Name = "mask")] public string Mask { get; set; }
            [DataMember(Name = "sha256")] public string Hash { get; set; }
            [DataMember(Name = "maskSha256")] public string MaskHash { get; set; }
            [DataMember(Name = "width")] public int Width { get; set; }
            [DataMember(Name = "height")] public int Height { get; set; }
        }
        private readonly Sprite[] sprites = new Sprite[1024];
        private readonly Material[][] mats = new Material[1024][];
        private readonly List<UnityEngine.Object> assets = new List<UnityEngine.Object>();
        internal AttackArt(string directory)
        {
            try
            {
                var serializer = new DataContractJsonSerializer(typeof(Manifest));
                Manifest manifest;
                using (var stream = File.OpenRead(Path.Combine(directory, "manifest.json"))) manifest = (Manifest)serializer.ReadObject(stream);
                if (manifest.Unit != "IconBearerAttacks" || manifest.Pages == null || manifest.Pages.Length == 0)
                    throw new InvalidDataException("Wrong Icon Bearer private attack manifest.");
                byte[] table = Verified(directory, "frames.tsv", manifest.FramesHash);
                var colours = new Texture2D[manifest.Pages.Length];
                var materials = new Material[manifest.Pages.Length][];
                Shader shader = Shader.Find("Unlit/TeamColour") ?? throw new InvalidOperationException("TeamColour shader missing.");
                for (int i = 0; i < manifest.Pages.Length; i++)
                {
                    Page page = manifest.Pages[i];
                    colours[i] = Texture(Verified(directory, page.Name, page.Hash), page);
                    var mask = Texture(Verified(directory, page.Mask, page.MaskHash), page);
                    materials[i] = new Material[7];
                    for (int c = 0; c < 7; c++)
                    {
                        var m = Keep(new Material(shader)); m.name = "IconBearerAttack_" + i + "_chop" + c;
                        m.SetTexture("_TeamMask", mask); m.SetFloat("_SpriteCutoff", c == 0 ? 0f : (c + 4f) / 20f);
                        materials[i][c] = m;
                    }
                }
                string[] lines = System.Text.Encoding.UTF8.GetString(table).Trim().Split('\n');
                if (lines[0].Trim() != "slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu") throw new InvalidDataException("Unknown frame table.");
                for (int n = 1; n < lines.Length; n++)
                {
                    string[] f = lines[n].Trim().Split('\t');
                    if (f.Length != 10) throw new InvalidDataException("Malformed attack frame.");
                    int slot = I(f[0]), alt = I(f[1]), page = I(f[2]), x = I(f[3]), y = I(f[4]), w = I(f[5]), h = I(f[6]);
                    if ((uint)slot >= 1024 || alt != 0 || (uint)page >= colours.Length || sprites[slot] != null ||
                        x < 0 || y < 0 || w <= 0 || h <= 0 || x + w > colours[page].width || y + h > colours[page].height ||
                        F(f[7]) < 0 || F(f[7]) > 1 || F(f[8]) < 0 || F(f[8]) > 1 || F(f[9]) != 64)
                        throw new InvalidDataException("Attack frame outside its page or contract.");
                    Sprite s = Keep(Sprite.Create(colours[page], new Rect(x, y, w, h), new Vector2(F(f[7]), F(f[8])), 64, 0, SpriteMeshType.FullRect));
                    s.name = "IconBearerAttack_" + slot; sprites[slot] = s; mats[slot] = materials[page];
                }
                foreach (Sprite s in sprites) if (s == null) throw new InvalidDataException("Incomplete eight-facing attack banks.");
            }
            catch { Dispose(); throw; }
        }
        private static int I(string s) => int.Parse(s, CultureInfo.InvariantCulture);
        private static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
        private static byte[] Verified(string directory, string name, string expected)
        {
            if (Path.GetFileName(name) != name || string.IsNullOrEmpty(expected)) throw new InvalidDataException("Invalid atlas path/hash.");
            byte[] bytes = File.ReadAllBytes(Path.Combine(directory, name));
            using (var sha = SHA256.Create())
                if (!string.Equals(BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", ""), expected, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("Attack atlas checksum mismatch: " + name);
            return bytes;
        }
        private Texture2D Texture(byte[] bytes, Page page)
        {
            if (page.Width < 1 || page.Height < 1 || page.Width > SystemInfo.maxTextureSize || page.Height > SystemInfo.maxTextureSize)
                throw new InvalidDataException("Attack texture exceeds device limits.");
            var t = Keep(new Texture2D(2, 2, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp });
            if (!t.LoadImage(bytes, true) || t.width != page.Width || t.height != page.Height) throw new InvalidDataException("Attack image dimensions mismatch.");
            return t;
        }
        private T Keep<T>(T o) where T : UnityEngine.Object
        { o.hideFlags = HideFlags.HideAndDontSave; UnityEngine.Object.DontDestroyOnLoad(o); assets.Add(o); return o; }
        internal void Frame(int phase, int facing, bool thrust, out Sprite sprite, out Material[] material)
        { int slot = (thrust ? 0 : 512) + phase * 8 + facing; sprite = sprites[slot]; material = mats[slot]; }
        public void Dispose() { foreach (var a in assets) UnityEngine.Object.Destroy(a); assets.Clear(); }
    }
}
