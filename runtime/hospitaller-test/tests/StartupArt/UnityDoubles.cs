// Test boundary only. Records the Unity calls the production Atlas makes; never renders or uploads.
// LoadImage is emulated with GDI+ (System.Drawing), an independent PNG decoder, converted to Unity's
// bottom-up row order. That is a stand-in for Unity's native decoder, not Unity itself.
using System;
using System.Collections.Generic;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace UnityEngine.Experimental.Rendering
{
    public enum GraphicsFormat { None = 0, R8G8B8A8_SRGB = 4, B8G8R8A8_SRGB = 12, R8G8B8A8_UNorm = 8 }
}

namespace UnityEngine
{
    using UnityEngine.Experimental.Rendering;

    public enum HideFlags { None = 0, HideAndDontSave = 61 }
    public enum TextureFormat { RGBA32 = 4, ARGB32 = 5, RGB24 = 3 }
    public enum FilterMode { Bilinear = 1, Point = 0 }
    public enum TextureWrapMode { Repeat = 0, Clamp = 1 }
    public enum SpriteMeshType { FullRect = 0, Tight = 1 }

    public class Object
    {
        public static readonly List<Object> Created = new List<Object>();
        public static readonly List<Object> DestroyedList = new List<Object>();
        public readonly int Id;
        public HideFlags hideFlags { get; set; }
        public Object() { lock (Created) { Id = Created.Count; Created.Add(this); } }
        public static void Destroy(Object asset) { DestroyedList.Add(asset); }
        public static void Reset() { lock (Created) Created.Clear(); DestroyedList.Clear(); }
    }

    public sealed class Shader
    {
        public static bool Missing;
        public static Shader Find(string name) => Missing ? null : new Shader { Name = name };
        public string Name;
    }

    public sealed class Texture2D : Object
    {
        public static bool KeepData = true;
        public static int MainThread;
        public int width, height;
        public TextureFormat format { get; internal set; }
        public GraphicsFormat graphicsFormat { get; internal set; }
        public int mipmapCount => 1;
        public FilterMode filterMode { get; set; } = FilterMode.Bilinear;
        public TextureWrapMode wrapMode { get; set; } = TextureWrapMode.Repeat;
        public readonly bool MipChain;
        public byte[] Data;          // raw bytes as uploaded (KeepData) ...
        public string DataSha;       // ... and always their SHA-256
        public string Route;         // "raw" or "loadimage"
        public bool Applied, NonReadable;
        public Texture2D(int w, int h, TextureFormat f, bool mipChain)
        {
            RequireMainThread();
            width = w; height = h; format = f; MipChain = mipChain;
            graphicsFormat = f == TextureFormat.ARGB32 ? GraphicsFormat.B8G8R8A8_SRGB : GraphicsFormat.R8G8B8A8_SRGB;
        }
        internal static void RequireMainThread()
        {
            if (MainThread != 0 && System.Threading.Thread.CurrentThread.ManagedThreadId != MainThread)
                throw new InvalidOperationException("Unity API called off the main thread");
        }
        public void LoadRawTextureData(byte[] data)
        {
            RequireMainThread();
            if (data.Length != width * height * 4) throw new ArgumentException("raw size");
            Store(data); Route = "raw";
        }
        public void Apply(bool updateMipmaps, bool makeNoLongerReadable)
        {
            RequireMainThread();
            if (updateMipmaps) throw new InvalidOperationException("mipmaps not expected");
            Applied = true; NonReadable = makeNoLongerReadable;
        }
        public byte[] GetRawTextureData() => (byte[])Data.Clone();
        internal void Store(byte[] data)
        {
            using (var sha = SHA256.Create()) DataSha = BitConverter.ToString(sha.ComputeHash(data)).Replace("-", "").ToLowerInvariant();
            Data = KeepData ? (byte[])data.Clone() : null;
        }
    }

    public static class ImageConversion
    {
        public sealed class Call { public Texture2D Texture; public byte[] Bytes; public bool MarkNonReadable; }
        public static readonly List<Call> Calls = new List<Call>();
        public static bool Fail;
        public static TextureFormat ResultFormat = TextureFormat.RGBA32;
        public static Func<byte[], byte[]> Corrupt; // optional tamper hook for self-check tests

        public static bool LoadImage(Texture2D texture, byte[] bytes, bool markNonReadable)
        {
            Texture2D.RequireMainThread();
            Calls.Add(new Call { Texture = texture, Bytes = (byte[])bytes.Clone(), MarkNonReadable = markNonReadable });
            if (Fail) return false;
            byte[] rgba = GdiDecode(bytes, out int w, out int h);
            if (rgba == null) return false;
            byte[] raw = rgba;
            if (ResultFormat == TextureFormat.ARGB32)
            {
                raw = new byte[rgba.Length];
                for (int i = 0; i < rgba.Length; i += 4) { raw[i] = rgba[i + 3]; raw[i + 1] = rgba[i]; raw[i + 2] = rgba[i + 1]; raw[i + 3] = rgba[i + 2]; }
            }
            if (Corrupt != null) raw = Corrupt(raw);
            texture.width = w; texture.height = h; texture.format = ResultFormat;
            texture.graphicsFormat = ResultFormat == TextureFormat.ARGB32 ? GraphicsFormat.B8G8R8A8_SRGB : GraphicsFormat.R8G8B8A8_SRGB;
            texture.Store(raw); texture.Route = "loadimage"; texture.Applied = true; texture.NonReadable = markNonReadable;
            return true;
        }

        // Independent reference: GDI+ decode to non-premultiplied BGRA, returned as RGBA rows bottom-up.
        public static byte[] GdiDecode(byte[] png, out int w, out int h)
        {
            w = h = 0;
            try
            {
                using (var ms = new MemoryStream(png))
                using (var bmp = new System.Drawing.Bitmap(ms))
                {
                    w = bmp.Width; h = bmp.Height;
                    var data = bmp.LockBits(new System.Drawing.Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
                    try
                    {
                        var row = new byte[w * 4];
                        var outp = new byte[w * h * 4];
                        for (int y = 0; y < h; y++)
                        {
                            Marshal.Copy(IntPtr.Add(data.Scan0, y * data.Stride), row, 0, row.Length);
                            int o = (h - 1 - y) * w * 4;
                            for (int x = 0; x < w * 4; x += 4)
                            { outp[o + x] = row[x + 2]; outp[o + x + 1] = row[x + 1]; outp[o + x + 2] = row[x]; outp[o + x + 3] = row[x + 3]; }
                        }
                        return outp;
                    }
                    finally { bmp.UnlockBits(data); }
                }
            }
            catch (ArgumentException) { return null; }
        }
    }

    public sealed class Material : Object
    {
        public readonly Shader Shader;
        public readonly Dictionary<string, Texture2D> Textures = new Dictionary<string, Texture2D>();
        public readonly Dictionary<string, float> Floats = new Dictionary<string, float>();
        public Material(Shader shader) { Texture2D.RequireMainThread(); Shader = shader; }
        public void SetTexture(string key, Texture2D texture) { Textures.Add(key, texture); }
        public void SetFloat(string key, float value) { Floats.Add(key, value); }
    }

    public struct Rect
    {
        public float x, y, width, height;
        public Rect(float x, float y, float w, float h) { this.x = x; this.y = y; width = w; height = h; }
    }

    public struct Vector2
    {
        public float x, y;
        public Vector2(float x, float y) { this.x = x; this.y = y; }
    }

    public sealed class Sprite : Object
    {
        public Texture2D Texture; public Rect Rect; public Vector2 Pivot; public float PixelsPerUnit; public uint Extrude; public SpriteMeshType MeshType;
        public static Sprite Create(Texture2D texture, Rect rect, Vector2 pivot, float pixelsPerUnit, uint extrude, SpriteMeshType meshType)
        {
            Texture2D.RequireMainThread();
            return new Sprite { Texture = texture, Rect = rect, Pivot = pivot, PixelsPerUnit = pixelsPerUnit, Extrude = extrude, MeshType = meshType };
        }
    }

    public sealed class SpriteRenderer
    {
        public Sprite sprite;
        public Material sharedMaterial;
    }
}
