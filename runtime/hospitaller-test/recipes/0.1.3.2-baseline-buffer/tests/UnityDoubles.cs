// Test boundary only: records Unity API arguments; never decodes or uploads images.
using System;
using System.Collections.Generic;

namespace UnityEngine
{
    public static class Boundary
    {
        public static readonly List<string> Events=new List<string>();
        public static void Record(Object asset,string kind) { Events.Add(asset.Id+"|"+kind); }
    }
    public enum HideFlags { HideAndDontSave=61 }
    public enum TextureFormat { RGBA32=4 }
    public enum FilterMode { Point=0 }
    public enum TextureWrapMode { Clamp=1 }
    public enum SpriteMeshType { FullRect=0 }
    public class Object
    {
        public static readonly List<Object> Created=new List<Object>();
        private HideFlags flags;
        public readonly int Id;
        public HideFlags hideFlags { get=>flags; set { flags=value; Boundary.Record(this,"hide"); } }
        public bool Destroyed;
        public Object() { Id=Created.Count; Created.Add(this); Boundary.Record(this,"construct"); }
        public static void Destroy(Object asset) { asset.Destroyed=true; }
    }
    public sealed class Shader
    {
        public static readonly List<string> Queries=new List<string>();
        public static Shader Find(string name) { Queries.Add(name); return new Shader(); }
    }
    public sealed class Texture2D : Object
    {
        public static Action<Texture2D> Constructed;
        public int width,height;
        public readonly int InitialWidth,InitialHeight;
        public readonly TextureFormat Format;
        public readonly bool MipChain;
        private FilterMode filter;
        private TextureWrapMode wrap;
        public bool FilterAssigned,WrapAssigned;
        public FilterMode filterMode { get=>filter; set { filter=value; FilterAssigned=true; Boundary.Record(this,"filter"); } }
        public TextureWrapMode wrapMode { get=>wrap; set { wrap=value; WrapAssigned=true; Boundary.Record(this,"wrap"); } }
        public Texture2D(int w,int h,TextureFormat format,bool mipChain)
        {
            width=InitialWidth=w; height=InitialHeight=h; Format=format; MipChain=mipChain;
            Constructed?.Invoke(this);
        }
    }
    public static class ImageConversion
    {
        public sealed class Call
        {
            public Texture2D Texture;
            public byte[] Bytes;
            public bool MarkNonReadable;
        }
        public static readonly List<Call> Calls=new List<Call>();
        public static int FailCall;
        public static bool LoadImage(Texture2D texture,byte[] bytes,bool markNonReadable)
        {
            Calls.Add(new Call { Texture=texture,Bytes=(byte[])bytes.Clone(),MarkNonReadable=markNonReadable });
            Boundary.Record(texture,Calls.Count!=FailCall?"decode-ok":"decode-fail");
            texture.width=texture.height=1;
            return Calls.Count!=FailCall;
        }
    }
    public sealed class Material : Object
    {
        public readonly Shader Shader;
        public readonly Dictionary<string,Texture2D> Textures=new Dictionary<string,Texture2D>();
        public readonly Dictionary<string,float> Floats=new Dictionary<string,float>();
        public Material(Shader shader) { Shader=shader; }
        public void SetTexture(string key,Texture2D texture) { Textures.Add(key,texture); }
        public void SetFloat(string key,float value) { Floats.Add(key,value); }
    }
    public struct Rect
    {
        public float x,y,width,height;
        public Rect(float x,float y,float w,float h) { this.x=x;this.y=y;width=w;height=h; }
    }
    public struct Vector2
    {
        public float x,y;
        public Vector2(float x,float y) { this.x=x;this.y=y; }
    }
    public sealed class Sprite : Object
    {
        public Texture2D Texture;
        public Rect Rect;
        public Vector2 Pivot;
        public float PixelsPerUnit;
        public uint Extrude;
        public SpriteMeshType MeshType;
        public static Sprite Create(Texture2D texture,Rect rect,Vector2 pivot,float pixels,uint extrude,SpriteMeshType mesh)
            => new Sprite { Texture=texture,Rect=rect,Pivot=pivot,PixelsPerUnit=pixels,Extrude=extrude,MeshType=mesh };
    }
    public sealed class SpriteRenderer
    {
        public Sprite sprite;
        public Material sharedMaterial;
    }
}
