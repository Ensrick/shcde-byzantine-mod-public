// DECLARED BOUNDARIES: Unity objects, graphics capability/upload, and Heraldry.
// SE LoadDds below records the exact compressed input and models its documented
// return contract. It does not parse/decompress with Pfim or create GPU resources.
using System;
using System.Collections.Generic;
using ByzantineTroopDds;

namespace UnityEngine
{
    public enum TextureFormat { RGBA32=4, DXT1=10, DXT5=12, BC7=25 }
    public enum FilterMode { Point }
    public enum TextureWrapMode { Clamp }
    public enum HideFlags { HideAndDontSave=61 }
    public enum SpriteMeshType { FullRect }
    public struct Rect { public float x,y,width,height; public Rect(float a,float b,float c,float d) { x=a;y=b;width=c;height=d; } }
    public struct Vector2 { public float x,y; public Vector2(float a,float b) { x=a;y=b; } }
    public static class SystemInfo
    {
        public static int maxTextureSize=16384;
        public static bool Supported=true;
        public static bool SupportsTextureFormat(TextureFormat format) { Object.NativeCalls++; return Supported; }
    }
    public class Object
    {
        public static readonly List<Object> Allocated=new List<Object>();
        public static int NativeCalls,DestroyCalls;
        public bool Destroyed,Kept;
        public string name;
        public HideFlags hideFlags;
        protected Object() { Allocated.Add(this);NativeCalls++; }
        public static void Destroy(Object value) { NativeCalls++;DestroyCalls++;if(!ReferenceEquals(value,null))value.Destroyed=true; }
        public static void DontDestroyOnLoad(Object value) { NativeCalls++;value.Kept=true;if(Faults.KeepName==value.name)throw new InvalidOperationException("injected Keep failure"); }
        public static bool operator ==(Object a,Object b) { NativeCalls++;return Dead(a)==Dead(b)&&(Dead(a)||ReferenceEquals(a,b)); }
        public static bool operator !=(Object a,Object b) { return !(a==b); }
        private static bool Dead(Object value) { return ReferenceEquals(value,null)||value.Destroyed; }
        public override bool Equals(object value) { return ReferenceEquals(this,value); }
        public override int GetHashCode() { return System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(this); }
    }
    public static class Faults
    {
        public static int MaterialLevel=-1;
        public static bool Sprite;
        public static string CaptureName,KeepName;
        public static void Clear() { MaterialLevel=-1;Sprite=false;CaptureName=null;KeepName=null; }
    }
    public sealed class Shader : Object { }
    public sealed class Texture2D : Object
    {
        public int width,height,mipmapCount=1;
        public TextureFormat format;
        public bool isReadable;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public Texture2D(int w,int h,TextureFormat f,bool m) { width=w;height=h;format=f;mipmapCount=m?2:1; }
        // Declared managed raw-upload boundary only; no Unity, codec or GPU.
        public static int RawCalls;
        public static byte[] LastRawInput; public static bool LastLinear, LastMipmaps, LastApplyMipmaps, LastUnreadable;
        public Texture2D(int w,int h,TextureFormat f,bool m,bool linear):this(w,h,f,m) { isReadable=true;LastLinear=linear;LastMipmaps=m; }
        public void LoadRawTextureData(IntPtr pointer,int size)
        { RawCalls++;LastRawInput=new byte[size];System.Runtime.InteropServices.Marshal.Copy(pointer,LastRawInput,0,size); }
        public void Apply(bool updateMipmaps,bool makeNoLongerReadable) { LastApplyMipmaps=updateMipmaps;LastUnreadable=makeNoLongerReadable;if(makeNoLongerReadable)isReadable=false; }
        public bool LoadImage(byte[] bytes,bool unreadable) { throw new InvalidOperationException("PNG decode forbidden in DDS fixture"); }
    }
    public sealed class Material : Object
    {
        public readonly Shader shader;
        private readonly Dictionary<string,Object> textures=new Dictionary<string,Object>();
        private readonly Dictionary<string,float> floats=new Dictionary<string,float>();
        public Material(Shader value) { shader=value; }
        public void SetTexture(string key,Texture2D value) { NativeCalls++;textures[key]=value; }
        public Object GetTexture(string key) { return textures[key]; }
        public void SetFloat(string key,float value)
        { NativeCalls++;if(Faults.MaterialLevel>=0&&name.EndsWith("_chop"+Faults.MaterialLevel,StringComparison.Ordinal))throw new InvalidOperationException("injected material failure");floats[key]=value; }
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
            NativeCalls++;if(Faults.Sprite)throw new InvalidOperationException("injected sprite failure");
            return new Sprite {texture=texture,rect=rect,pivot=pivot,pixelsPerUnit=ppu,extrude=extrude,mesh=mesh};
        }
    }
}
namespace SHCDESE.Extensions
{
    public static class TextureExtensions
    {
        public static int Calls;
        public static string Mode;
        public static byte[] LastInput;
        public static UnityEngine.Texture2D LoadDds(byte[] data)
        {
            Calls++;LastInput=data;
            if(Mode=="null")return null;
            if(Mode=="throw")throw new InvalidOperationException("injected SE upload failure");
            DdsInfo info=DdsHeader.Validate(data,data.Length,"stub boundary");
            return new UnityEngine.Texture2D(Mode=="dimensions"?info.Width+4:info.Width,info.Height,
                Mode=="format"?UnityEngine.TextureFormat.RGBA32:info.Format,false)
                {mipmapCount=Mode=="mips"?2:1,isReadable=Mode=="readable"};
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
        public static readonly List<string> Calls=new List<string>();
        public static void SetContext(string directory) { Context=directory;Calls.Add("context:"+directory); }
    }
    public static class SpriteArtwork
    {
        public static readonly List<string> Digests=new List<string>();
        public static UnityEngine.Texture2D CaptureBytes(UnityEngine.Texture2D texture,byte[] bytes)
        {
            StandingPreview.Calls.Add("capture:"+texture.name);
            using(var sha=System.Security.Cryptography.SHA256.Create())
                Digests.Add(BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-",""));
            if(UnityEngine.Faults.CaptureName==texture.name)throw new InvalidOperationException("injected capture failure");
            return texture;
        }
    }
}

#if !ART_EVIDENCE_CHECKS
// DECLARED DIAGNOSTIC BOUNDARY: this adapter tests DDS transport and artwork
// ownership. Real ArtEvidence/ArtTimeCapability logging, identity, clocks and
// readiness have separate controls; this fixture supplies only DdsTexture's
// complete diagnostic call surface and makes no instrumentation claim.
namespace ByzantineTroopDds
{
    public sealed class ArtOperation : IDisposable
    {
        public void Stop() { }
        public void Complete(long bytes = 0, long payloadBytes = 0) { }
        public void Fail(Exception error) { }
        public void Dispose() { }
    }

    public static class ArtEvidence
    {
        public static ArtOperation Begin(string stage, string asset)
        {
            return new ArtOperation();
        }

        internal static void ObserveOriginalArtContext() { }
    }

    // Current DeferredArt diagnostics only. These no-op scopes deliberately do
    // not establish logging, identity, time, readiness or instrumentation behavior.
    internal static class ArtScopeGuard
    {
        public static ArtOperation Begin(string stage, string asset) { return new ArtOperation(); }
        public static ArtOperation BeginOriginalContext(string stage, string asset) { return new ArtOperation(); }
        public static void Complete(ArtOperation operation, long bytes, long payloadBytes) { }
        public static void Fail(ArtOperation operation, Exception error) { }
        public static void Dispose(ArtOperation operation) { }
    }
}

#endif
