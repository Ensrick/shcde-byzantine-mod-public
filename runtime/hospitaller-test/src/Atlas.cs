using System;
using System.Collections.Generic;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace HospitallerTest
{
    internal sealed class Atlas : IDisposable
    {
        internal readonly Dictionary<string, Clip> Clips = new Dictionary<string, Clip>(StringComparer.Ordinal);
        private readonly Dictionary<string, Sprite[]> sprites = new Dictionary<string, Sprite[]>();
        private readonly Material[,] materials;
        private readonly List<UnityEngine.Object> roots = new List<UnityEngine.Object>();
        internal static string Sha(string path)
        {
            using (var sha = SHA256.Create()) using (var stream = File.OpenRead(path))
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
        }
        internal Atlas(string path)
        {
            string directory = Path.GetDirectoryName(path);
            Manifest manifest = Manifest.Parse(File.ReadAllText(path));
            Shader shader = Shader.Find("Unlit/TeamColour") ?? throw new InvalidOperationException("Native unit shader missing");
            materials = new Material[manifest.pages.Length, 7];
            try
            {
                var pages = new Texture2D[manifest.pages.Length];
                for (int p = 0; p < pages.Length; p++)
                {
                    Page page = manifest.pages[p];
                    pages[p] = Texture(directory, page.image, page.imageSha);
                    Texture2D mask = Texture(directory, page.mask, page.maskSha);
                    for (int cut = 0; cut < 7; cut++)
                    {
                        var mat = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
                        mat.SetTexture("_TeamMask", mask);
                        mat.SetFloat("_SpriteCutoff", cut == 0 ? 0 : (cut + 4) / 20f);
                        materials[p, cut] = mat; Keep(mat);
                    }
                }
                foreach (Clip clip in manifest.clips)
                {
                    if (clip.count <= 0 || clip.cells.Length != clip.count * 8 || clip.seconds <= 0 || Clips.ContainsKey(clip.key))
                        throw new InvalidDataException("Incomplete clip " + clip.key);
                    Clips.Add(clip.key, clip);
                    var bank = new Sprite[clip.cells.Length];
                    for (int i = 0; i < bank.Length; i++)
                    {
                        Cell c = clip.cells[i];
                        if (c.page < 0 || c.page >= pages.Length || c.w <= 0 || c.h <= 0 || c.x < 0 || c.y < 0 ||
                            c.x + c.w > pages[c.page].width || c.y + c.h > pages[c.page].height)
                            throw new InvalidDataException("Invalid atlas cell");
                        bank[i] = Sprite.Create(pages[c.page], new Rect(c.x,c.y,c.w,c.h),
                            new Vector2(c.pivotX/c.w,c.pivotY/c.h), 64, 0, SpriteMeshType.FullRect);
                        Keep(bank[i]);
                    }
                    sprites.Add(clip.key, bank);
                }
                foreach (string key in Policy.Clips) if (!Clips.ContainsKey(key)) throw new InvalidDataException("Missing " + key);
            }
            catch { Dispose(); throw; }
        }
        private Texture2D Texture(string directory, string name, string sha)
        {
            if (Path.GetFileName(name) != name) throw new InvalidDataException("Unsafe atlas path");
            string path = Path.Combine(directory,name);
            byte[] encoded = File.ReadAllBytes(path);
            using (var digest = SHA256.Create())
                if (BitConverter.ToString(digest.ComputeHash(encoded)).Replace("-", "").ToLowerInvariant() != sha)
                    throw new InvalidDataException("Atlas hash mismatch: " + name);
            var tex = new Texture2D(2,2,TextureFormat.RGBA32,false);
            Keep(tex);
            if (!ImageConversion.LoadImage(tex,encoded,true)) throw new InvalidDataException(name);
            tex.filterMode=FilterMode.Point; tex.wrapMode=TextureWrapMode.Clamp;
            return tex;
        }
        private void Keep(UnityEngine.Object asset)
        {
            asset.hideFlags=HideFlags.HideAndDontSave;
            roots.Add(asset);
        }
        internal void Draw(SpriteRenderer renderer, string key, int frame, int facing, int chop)
        {
            Clip clip=Clips[key]; frame=Math.Max(0,Math.Min(clip.count-1,frame));
            int index=frame*8+(facing&7);
            renderer.sprite=sprites[key][index];
            renderer.sharedMaterial=materials[clip.cells[index].page, Math.Max(0,Math.Min(6,chop))];
        }
        public void Dispose()
        {
            for(int i=roots.Count-1;i>=0;i--) if(roots[i]!=null) UnityEngine.Object.Destroy(roots[i]);
            roots.Clear();
        }
    }
}
