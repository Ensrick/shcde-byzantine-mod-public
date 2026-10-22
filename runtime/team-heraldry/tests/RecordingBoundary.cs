// DECLARED BOUNDARIES: managed Unity shells, SE upload and recording diagnostic
// transport only. Actual StandingPreview, SpriteArtwork, DDS validation/upload
// wrapper, hash and ArtScopeGuard sources compile unchanged into this fixture.
// No Pfim/GPU, native destruction timing, production logger/readiness or live
// Mono performance claim follows. No fake Ready/CaptureBytes is defined here.
using System;
using System.Collections.Generic;
using System.IO;
using ByzantineTroopDds;

namespace BepInEx { public class BaseUnityPlugin {} }
namespace UnityEngine
{
    public enum TextureFormat { RGBA32=4, DXT1=10, DXT5=12, BC7=25 }
    public enum FilterMode { Point, Bilinear }
    public enum TextureWrapMode { Clamp, Repeat }
    public enum HideFlags { HideAndDontSave=61 }
    public enum SpriteMeshType { FullRect }
    public struct Rect { public float x,y,width,height; public Rect(float a,float b,float c,float d){x=a;y=b;width=c;height=d;} }
    public struct Vector2 { public float x,y; public Vector2(float a,float b){x=a;y=b;} }
    public struct Vector4 { public float x,y,z,w; }
    public struct Color { public float r,g,b,a; public Color(float x,float y,float z,float w=1){r=x;g=y;b=z;a=w;} }
    public static class SystemInfo
    { public static int maxTextureSize=16384; public static bool SupportsTextureFormat(TextureFormat f){return true;} }
    public class Object
    {
        public static readonly List<Object> Allocated=new List<Object>();
        public string name; public HideFlags hideFlags; public bool Destroyed,Kept; public int DestroyCount;
        protected Object(){Allocated.Add(this);}
        public static void Destroy(Object o){if(!ReferenceEquals(o,null)){o.Destroyed=true;o.DestroyCount++;}}
        public static void DontDestroyOnLoad(Object o){o.Kept=true;}
        private static bool Dead(Object o){return ReferenceEquals(o,null)||o.Destroyed;}
        public static bool operator ==(Object a,Object b){return Dead(a)||Dead(b)?Dead(a)&&Dead(b):ReferenceEquals(a,b);}
        public static bool operator !=(Object a,Object b){return !(a==b);}
        public override bool Equals(object o){return ReferenceEquals(this,o);}
        public override int GetHashCode(){return System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(this);}
    }
    public sealed class Texture2D:Object
    {
        public int width,height,mipmapCount=1; public TextureFormat format; public bool isReadable;
        public FilterMode filterMode; public TextureWrapMode wrapMode;
        public Texture2D(int w,int h,TextureFormat f,bool m){width=w;height=h;format=f;mipmapCount=m?2:1;}
    }
    public sealed class Sprite:Object
    {
        public Texture2D texture; public Rect rect; public Vector2 pivot; public Vector4 border; public float pixelsPerUnit;
        public static Sprite Create(Texture2D t,Rect r,Vector2 p,float ppu=100,uint e=0,SpriteMeshType m=SpriteMeshType.FullRect,Vector4 b=default)
        {return new Sprite{texture=t,rect=r,pivot=new Vector2(p.x*r.width,p.y*r.height),pixelsPerUnit=ppu,border=b};}
    }
    public sealed class Material:Object
    {
        public float cutoff; public Texture2D Mask;
        public Material(){} public Material(Material p){cutoff=p.cutoff;Mask=p.Mask;}
        public void SetTexture(string key,Texture2D t){if(key!="_TeamMask")throw new InvalidOperationException(key);Mask=t;}
        public bool HasProperty(string key){return key=="_SpriteCutoff";}
        public float GetFloat(string key){return cutoff;}
    }
    public sealed class SpriteRenderer:Object { public Sprite sprite;public Material sharedMaterial;public Color color; }
}
namespace SHCDESE.Extensions
{
    public static class TextureExtensions
    {
        public static int Calls,FailCall,InvalidContractCall; public static bool KeepInput; public static byte[] LastInput;
        public static Action<int> AfterUpload;
        public static readonly List<WeakReference> Inputs=new List<WeakReference>();
        public static readonly List<string> UploadHashes=new List<string>();
        public static UnityEngine.Texture2D LoadDds(byte[] data)
        {
            int n=++Calls; Inputs.Add(new WeakReference(data)); UploadHashes.Add(Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(data)).ToLowerInvariant()); if(KeepInput)LastInput=data;
            if(n==FailCall)throw new InvalidOperationException("injected-second-upload");
            DdsInfo d=DdsHeader.Validate(data,data.Length,"SE-boundary");
            var t=new UnityEngine.Texture2D(n==InvalidContractCall?d.Width+4:d.Width,d.Height,d.Format,false);
            Action<int> action=AfterUpload; if(action!=null)action(n);
            return t;
        }
        public static void ClearReferences(){LastInput=null;AfterUpload=null;KeepInput=false;}
    }
}
namespace ByzantineTroopDds
{
    public sealed class ArtEvidenceStatistics { public bool Bound=true; }
    public static class ArtEvidence
    {
        public static readonly List<string> Events=new List<string>();
        public static int ContextObservations;
        public static ArtOperation Begin(string stage,string asset){return new ArtOperation(stage,Path.GetFileName(asset));}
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
