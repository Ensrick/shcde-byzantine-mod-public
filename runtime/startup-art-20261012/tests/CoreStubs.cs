// DECLARED TEST BOUNDARY: controlled managed substitutes for Unity and TeamHeraldry.
// These stubs verify descriptors, allocation/cleanup order and capture inputs. They do
// not emulate native graphics memory, Unity destruction timing, pixel output or gameplay.
using System;
using System.Collections.Generic;

namespace UnityEngine
{
    public enum TextureFormat { RGBA32 }
    public enum FilterMode { Point }
    public enum TextureWrapMode { Clamp }
    public enum HideFlags { HideAndDontSave = 61 }
    public enum SpriteMeshType { FullRect }
    public struct Rect { public float x, y, width, height; public Rect(float a, float b, float c, float d) { x=a; y=b; width=c; height=d; } }
    public struct Vector2 { public float x, y; public Vector2(float a,float b) { x=a;y=b; } }
    public static class SystemInfo { public static int maxTextureSize = 16384; }
    public class Object
    {
        public static readonly List<Object> Allocated = new List<Object>();
        public static int NativeCalls, DestroyCalls;
        public bool Destroyed, Kept;
        public string name;
        public HideFlags hideFlags;
        protected Object() { Allocated.Add(this); NativeCalls++; }
        public static void Destroy(Object o) { NativeCalls++; DestroyCalls++; if(!ReferenceEquals(o,null))o.Destroyed=true; }
        public static void DontDestroyOnLoad(Object o) { NativeCalls++; o.Kept=true; if (Faults.KeepName==o.name) throw new InvalidOperationException("injected Keep failure"); }
        public static bool operator ==(Object a,Object b) { NativeCalls++; return Dead(a)==Dead(b) && (Dead(a) || ReferenceEquals(a,b)); }
        public static bool operator !=(Object a,Object b) { return !(a==b); }
        private static bool Dead(Object o) { return ReferenceEquals(o,null)||o.Destroyed; }
        public override bool Equals(object o) { return ReferenceEquals(this,o); }
        public override int GetHashCode() { return System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(this); }
    }
    public static class Faults
    {
        public static int MaterialFailLevel = -1;
        public static bool SpriteFail;
        public static string CaptureFailName, KeepName;
        public static void Clear() { MaterialFailLevel=-1;SpriteFail=false;CaptureFailName=null;KeepName=null; }
    }
    public sealed class Shader : Object { }
    public sealed class Texture2D : Object
    {
        public int width,height;
        public readonly TextureFormat Format;
        public readonly bool Mips;
        public bool NonReadable;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public Texture2D(int w,int h,TextureFormat f,bool m) { width=w;height=h;Format=f;Mips=m; }
        public bool LoadImage(byte[] png,bool markNonReadable)
        {
            NativeCalls++;NonReadable=markNonReadable;
            if(png.Length<8||png.Length>8&&png[8]==200)return false;
            width=BitConverter.ToInt32(png,0);height=BitConverter.ToInt32(png,4);return true;
        }
    }
    public sealed class Material : Object
    {
        public readonly Shader shader;
        private readonly Dictionary<string,Object> textures=new Dictionary<string,Object>();
        private readonly Dictionary<string,float> floats=new Dictionary<string,float>();
        public Material(Shader s) { shader=s; }
        public void SetTexture(string key,Texture2D value) { NativeCalls++;textures[key]=value; }
        public Object GetTexture(string key) { return textures[key]; }
        public void SetFloat(string key,float value)
        { NativeCalls++;if(Faults.MaterialFailLevel>=0&&name.EndsWith("_chop"+Faults.MaterialFailLevel,StringComparison.Ordinal))throw new InvalidOperationException("injected material failure");floats[key]=value; }
        public float GetFloat(string key) { return floats[key]; }
    }
    public sealed class Sprite : Object
    {
        public Texture2D texture;
        public Rect rect;
        public Vector2 pivot;
        public float pixelsPerUnit;
        public uint extrude;
        public SpriteMeshType mesh;
        public static Sprite Create(Texture2D texture,Rect rect,Vector2 pivot,float ppu,uint extrude,SpriteMeshType mesh)
        {
            NativeCalls++;if(Faults.SpriteFail)throw new InvalidOperationException("injected sprite failure");
            return new Sprite {texture=texture,rect=rect,pivot=pivot,pixelsPerUnit=ppu,extrude=extrude,mesh=mesh};
        }
    }
}
namespace ByzantineUnits
{
    public sealed class FrameArt
    {
        public FrameArt(UnityEngine.Sprite sprite,UnityEngine.Material[] materials) { Sprite=sprite;ChopMaterials=materials; }
        public UnityEngine.Sprite Sprite {get;}
        public UnityEngine.Material[] ChopMaterials {get;}
    }
}
namespace ByzantinePreview
{
    public sealed class FrameArt
    {
        public FrameArt(UnityEngine.Sprite sprite,UnityEngine.Material[] materials) { Sprite=sprite;ChopMaterials=materials; }
        public UnityEngine.Sprite Sprite {get;}
        public UnityEngine.Material[] ChopMaterials {get;}
    }
}
namespace ByzantineTeamHeraldry
{
    public static class StandingPreview
    {
        [ThreadStatic] public static string Context;
        public static void SetContext(string directory) { Context=directory;Calls.Add("context:"+directory); }
        public static readonly List<string> Calls=new List<string>();
    }
    public static class SpriteArtwork
    {
        public static TextureCapture Last;
        public sealed class TextureCapture { public UnityEngine.Texture2D Texture;public string Context; }
        public static UnityEngine.Texture2D CaptureBytes(UnityEngine.Texture2D texture,byte[] bytes)
        {
            StandingPreview.Calls.Add("capture:"+texture.name);
            Last=new TextureCapture {Texture=texture,Context=StandingPreview.Context};
            if(UnityEngine.Faults.CaptureFailName==texture.name)throw new InvalidOperationException("injected capture failure");
            return texture;
        }
    }
}
