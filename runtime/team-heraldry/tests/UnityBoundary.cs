// Explicit simulated Unity boundary: public DDS ctor/Raw/Apply and object geometry only.
// Diagnostic transport below reuses RecordingBoundary's qualified model. Real source
// hash/header/upload wrappers compile in RuntimeChecks; no Unity/GPU/Mono verdict follows.
using System;
using System.Runtime.CompilerServices;
namespace UnityEngine
{
    public class Object
    {
        public string name;
        public HideFlags hideFlags;
        private bool destroyed;
        public static int DestroyCount;
        public static void Destroy(Object value) { if (!ReferenceEquals(value, null)) { value.destroyed = true; DestroyCount++; } }
        public static void DontDestroyOnLoad(Object value) { }
        public static bool operator ==(Object a, Object b)
        {
            bool an = ReferenceEquals(a, null) || a.destroyed, bn = ReferenceEquals(b, null) || b.destroyed;
            return an || bn ? an && bn : ReferenceEquals(a, b);
        }
        public static bool operator !=(Object a, Object b) => !(a == b);
        public override bool Equals(object value) => ReferenceEquals(this, value);
        public override int GetHashCode() => RuntimeHelpers.GetHashCode(this);
    }
    public enum HideFlags { HideAndDontSave }
    public enum TextureFormat { RGBA32=4, DXT1=10, DXT5=12, BC7=25 }
    public enum FilterMode { Point, Bilinear }
    public enum TextureWrapMode { Clamp, Repeat }
    public enum SpriteMeshType { FullRect }
    public struct Vector2 { public float x, y; public Vector2(float x, float y) { this.x = x; this.y = y; } }
    public struct Vector4 { public float x, y, z, w; public Vector4(float x, float y, float z, float w) { this.x=x; this.y=y; this.z=z; this.w=w; } }
    public struct Color { public float r,g,b,a; public Color(float r,float g,float b,float a=1) {this.r=r;this.g=g;this.b=b;this.a=a;} }
    public struct Rect { public float x,y,width,height; public Rect(float x,float y,float width,float height) {this.x=x;this.y=y;this.width=width;this.height=height;} }
    public static class SystemInfo
    {
        public static int maxTextureSize=16384;
        public static bool SupportsTextureFormat(TextureFormat format) =>
            format==TextureFormat.RGBA32 || format==TextureFormat.DXT1 || format==TextureFormat.DXT5 || format==TextureFormat.BC7;
    }
    public class Texture2D : Object
    {
        public int width, height;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public static int Uploads;
        public TextureFormat format;
        public int mipmapCount;
        public bool isReadable;
        public readonly bool Linear, MipChain;
        public Texture2D(int width,int height,TextureFormat format,bool mipmap):this(width,height,format,mipmap,false) {}
        public Texture2D(int width,int height,TextureFormat format,bool mipmap,bool linear)
        { this.width=width;this.height=height;this.format=format;mipmapCount=mipmap?2:1;isReadable=true;Linear=linear;MipChain=mipmap; }
        public void LoadRawTextureData(IntPtr payload,int length)
        {
            // Observe the synchronous public upload only. No private source-array witness
            // is available in SpriteArtwork.White; the stricter RecordingBoundary fixture
            // separately qualifies pin/source identity and failure injection.
            int block=format==TextureFormat.DXT1?8:format==TextureFormat.DXT5 || format==TextureFormat.BC7?16:0;
            if(block==0 || width<4 || height<4 || width%4!=0 || height%4!=0)throw new InvalidOperationException("Compressed texture dimensions/format");
            long expected=(long)(width/4)*(height/4)*block;
            if(payload==IntPtr.Zero || length<=0 || length!=expected)throw new InvalidOperationException("Raw compressed payload extent");
            var observed=new byte[length];System.Runtime.InteropServices.Marshal.Copy(payload,observed,0,length);
            Uploads++; // Existing RuntimeChecks counter now measures Raw calls, not PNG decode.
        }
        public void Apply(bool updateMipmaps,bool makeNoLongerReadable)
        {
            if(updateMipmaps || !makeNoLongerReadable)throw new InvalidOperationException("Expected Apply(false,true)");
            isReadable=false;
        }
        public bool LoadImage(byte[] png,bool nonReadable)
        {
            Uploads++;
            if (png.Length<24 || png[0]!=137) return false;
            width=png[19];height=png[23];return true;
        }
    }
    public class Sprite : Object
    {
        public Texture2D texture;
        public Rect rect;
        public Vector2 pivot;
        public Vector4 border;
        public float pixelsPerUnit;
        public static Sprite Create(Texture2D texture,Rect rect,Vector2 normalizedPivot,float pixelsPerUnit=100,uint extrude=0,SpriteMeshType meshType=SpriteMeshType.FullRect,Vector4 border=default)
            => new Sprite {texture=texture,rect=rect,pivot=new Vector2(normalizedPivot.x*rect.width,normalizedPivot.y*rect.height),pixelsPerUnit=pixelsPerUnit,border=border};
    }
    public class Material : Object
    {
        public float cutoff;
        public Texture2D Mask;
        public Material() {}
        public Material(Material source) { cutoff=source.cutoff;Mask=source.Mask; }
        public void SetTexture(string name, Texture2D texture) { if(name!="_TeamMask")throw new Exception("Unexpected material write");Mask=texture; }
        public bool HasProperty(string name) => name=="_SpriteCutoff";
        public float GetFloat(string name) => cutoff;
    }
    public class SpriteRenderer : Object
    {
        public Sprite sprite;
        public Material sharedMaterial;
        public Color color;
    }
}

// Same recording-only diagnostic API used by the existing DDS fixture.
namespace BepInEx { public class BaseUnityPlugin {} }
namespace ByzantineTroopDds
{
    public sealed class ArtEvidenceStatistics { public bool Bound=true; }
    public static class ArtEvidence
    {
        public static readonly System.Collections.Generic.List<string> Events=new System.Collections.Generic.List<string>();
        public static int ContextObservations;
        public static ArtOperation Begin(string stage,string asset){return new ArtOperation(stage,System.IO.Path.GetFileName(asset));}
        internal static void ObserveOriginalArtContext(){ContextObservations++;Events.Add("context");}
        public static ArtEvidenceStatistics GetStatistics(){return new ArtEvidenceStatistics();}
        public static void Summary(string s){} public static void Bootstrap(bool b){}
        public static void BootstrapOwner(BepInEx.BaseUnityPlugin p,bool b){}
    }
    public sealed class ArtOperation:IDisposable
    {
        private readonly string key;
        public ArtOperation(string s,string a){key=s+":"+a;ArtEvidence.Events.Add("begin:"+key);}
        public void Stop(){ArtEvidence.Events.Add("stop:"+key);}
        public void Complete(long bytes=0,long payloadBytes=0){ArtEvidence.Events.Add("complete:"+key+":"+bytes+":"+payloadBytes);}
        public void Fail(Exception e){ArtEvidence.Events.Add("fail:"+key+":"+e.GetType().Name);}
        public void Dispose(){ArtEvidence.Events.Add("dispose:"+key);}
    }
}
