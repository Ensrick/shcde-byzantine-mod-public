using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using ByzantineTeamHeraldry;
using ByzantineTroopDds;
using UnityEngine;

namespace ByzantineIconBearer
{
    internal sealed class AttackArt : IDisposable
    {
        private readonly Sprite[] sprites;
        private readonly Material[][] mats;
        private readonly List<UnityEngine.Object> assets = new List<UnityEngine.Object>();
        internal AttackArt(string directory, string expectedUnit = "IconBearerAttacks", int frameCount = 1024)
        {
            if (!((expectedUnit == "IconBearerAttacks" && frameCount == 1024) ||
                  (expectedUnit == "IconBearerVictory" && frameCount == VictorySequence.Frames * 8)))
                throw new ArgumentException("Unknown private bank contract.");
            sprites = new Sprite[frameCount]; mats = new Material[frameCount][];
            string prefix = expectedUnit == "IconBearerVictory" ? "IconBearerVictory" : "IconBearerAttack";
            ArtOperation bank = ArtScopeGuard.BeginOriginalContext("bank-realization", directory);
            try
            {
                AttackManifest manifest = AttackManifest.Parse(File.ReadAllText(Path.Combine(directory, "manifest.json")));
                if (manifest.Unit != expectedUnit || manifest.Pages == null || manifest.Pages.Length == 0)
                    throw new InvalidDataException("Wrong Icon Bearer private attack manifest.");
                byte[] table = Verified(directory, "frames.tsv", manifest.FramesHash);
                var colours = new Texture2D[manifest.Pages.Length];
                var materials = new Material[manifest.Pages.Length][];
                Shader shader = Shader.Find("Unlit/TeamColour") ?? throw new InvalidOperationException("TeamColour shader missing.");
                for (int i = 0; i < manifest.Pages.Length; i++)
                {
                    AttackManifest.Page page = manifest.Pages[i];
                    colours[i] = Texture(DdsTexture.ReadVerified(Path.Combine(directory, page.Name), page.Hash, page.Width, page.Height), page, page.Name);
                    var mask = Texture(DdsTexture.ReadVerified(Path.Combine(directory, page.Mask), page.MaskHash, page.Width, page.Height), page, page.Mask);
                    materials[i] = new Material[7];
                    for (int c = 0; c < 7; c++)
                    {
                        ArtOperation material = ArtScopeGuard.BeginOriginalContext("material-create", directory);
                        try
                        {
                            var m = Keep(new Material(shader)); m.name = prefix + "_" + i + "_chop" + c;
                            m.SetTexture("_TeamMask", mask); m.SetFloat("_SpriteCutoff", c == 0 ? 0f : (c + 4f) / 20f);
                            materials[i][c] = m;
                            ArtScopeGuard.Complete(material, 0, 0);
                        }
                        catch (Exception error) { ArtScopeGuard.Fail(material, error); throw; }
                        finally { ArtScopeGuard.Dispose(material); }
                    }
                }
                string[] lines = System.Text.Encoding.UTF8.GetString(table).Trim().Split('\n');
                if (lines[0].Trim() != "slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu") throw new InvalidDataException("Unknown frame table.");
                for (int n = 1; n < lines.Length; n++)
                {
                    string[] f = lines[n].Trim().Split('\t');
                    if (f.Length != 10) throw new InvalidDataException("Malformed attack frame.");
                    int slot = I(f[0]), alt = I(f[1]), page = I(f[2]), x = I(f[3]), y = I(f[4]), w = I(f[5]), h = I(f[6]);
                    if ((uint)slot >= frameCount || alt != 0 || (uint)page >= colours.Length || sprites[slot] != null ||
                        x < 0 || y < 0 || w <= 0 || h <= 0 || x + w > colours[page].width || y + h > colours[page].height ||
                        F(f[7]) < 0 || F(f[7]) > 1 || F(f[8]) < 0 || F(f[8]) > 1 || F(f[9]) != 64)
                        throw new InvalidDataException("Attack frame outside its page or contract.");
                    ArtOperation sprite = ArtScopeGuard.BeginOriginalContext("sprite-create", directory);
                    try
                    {
                        Sprite s = Keep(Sprite.Create(colours[page], new Rect(x, y, w, h), new Vector2(F(f[7]), F(f[8])), 64, 0, SpriteMeshType.FullRect));
                        s.name = prefix + "_" + slot; sprites[slot] = s; mats[slot] = materials[page];
                        ArtScopeGuard.Complete(sprite, 0, 0);
                    }
                    catch (Exception error) { ArtScopeGuard.Fail(sprite, error); throw; }
                    finally { ArtScopeGuard.Dispose(sprite); }
                }
                foreach (Sprite s in sprites) if (s == null) throw new InvalidDataException("Incomplete eight-facing attack banks.");
                ArtScopeGuard.Complete(bank, 0, 0);
            }
            catch (Exception error) { ArtScopeGuard.Fail(bank, error); Dispose(); throw; }
            finally { ArtScopeGuard.Dispose(bank); }
        }
        private static int I(string s) => int.Parse(s, CultureInfo.InvariantCulture);
        private static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
        private static byte[] Verified(string directory, string name, string expected)
        {
            if (Path.GetFileName(name) != name || string.IsNullOrEmpty(expected)) throw new InvalidDataException("Invalid atlas path/hash.");
            byte[] bytes = ArtScopeGuard.ReadAll(Path.Combine(directory, name));
            ArtOperation hash = ArtScopeGuard.Begin("hash", name);
            try
            {
                using (var sha = SHA256.Create())
                    if (!string.Equals(BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-", ""), expected, StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("Attack atlas checksum mismatch: " + name);
                ArtScopeGuard.Complete(hash, bytes.LongLength, 0);
                return bytes;
            }
            catch (Exception error) { ArtScopeGuard.Fail(hash, error); throw; }
            finally { ArtScopeGuard.Dispose(hash); }
        }
        private Texture2D Texture(byte[] bytes, AttackManifest.Page page, string name)
        {
            if (page.Width < 1 || page.Height < 1 || page.Width > SystemInfo.maxTextureSize || page.Height > SystemInfo.maxTextureSize)
                throw new InvalidDataException("Attack texture exceeds device limits.");
            Texture2D t = DdsTexture.Upload(bytes, page.Width, page.Height, name);
            // Upload owns failures before return. Adopt a validated return into the
            // existing bank lifetime before CaptureBytes or any later creation.
            try { Keep(t); }
            catch { UnityEngine.Object.Destroy(t); throw; }
            return SpriteArtwork.CaptureBytes(t, bytes);
        }
        private T Keep<T>(T o) where T : UnityEngine.Object
        {
            ArtOperation keep = ArtScopeGuard.Begin("keep", typeof(T).Name);
            try
            {
                o.hideFlags = HideFlags.HideAndDontSave; UnityEngine.Object.DontDestroyOnLoad(o); assets.Add(o);
                ArtScopeGuard.Complete(keep, 0, 0); return o;
            }
            catch (Exception error) { ArtScopeGuard.Fail(keep, error); throw; }
            finally { ArtScopeGuard.Dispose(keep); }
        }
        internal void Frame(int phase, int facing, bool thrust, out Sprite sprite, out Material[] material)
        { int slot = (thrust ? 0 : 512) + phase * 8 + facing; sprite = sprites[slot]; material = mats[slot]; }
        internal void FrameAt(int slot, out Sprite sprite, out Material[] material)
        { sprite = sprites[slot]; material = mats[slot]; }
        public void Dispose() { foreach (var a in assets) UnityEngine.Object.Destroy(a); assets.Clear(); SpriteArtwork.Prune(); }
    }
}
