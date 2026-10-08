// Unity/BepInEx/owner fixtures. The actual reflection adapter and (after the red
// regression) plugin entry point are linked, never replaced by a fake adapter.
using System;
using System.Collections.Generic;
namespace UnityEngine {
 public class Object {
  public bool Destroyed;
  public HideFlags hideFlags;
  public static readonly List<Object> Assets=new List<Object>();
  public static void DontDestroyOnLoad(Object o){if(o is GameObject g)g.Persistent=true;else Assets.Add(o);}
  public static void Destroy(Object o){o.Destroyed=true;Assets.Remove(o);}
  public static bool operator ==(Object a, Object b) =>
   (ReferenceEquals(a,null) || a.Destroyed) && (ReferenceEquals(b,null) || b.Destroyed) || ReferenceEquals(a,b);
  public static bool operator !=(Object a,Object b) => !(a==b);
  public override bool Equals(object x)=>ReferenceEquals(this,x);
  public override int GetHashCode()=>System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(this);
 }
 public class Sprite : Object {
  public string name;public Texture2D texture;public Rect rect;public Vector2 pivot;public float pixelsPerUnit;
  public Sprite(string n){name=n;texture=new Texture2D(64,128,TextureFormat.RGBA32,false);rect=new Rect(0,0,64,128);pivot=new Vector2(32,0);pixelsPerUnit=100;}
  public static Sprite Create(Texture2D texture,Rect rect,Vector2 pivot,float ppu,uint extrude,SpriteMeshType type)=>new Sprite("loaded") {
   texture=texture,rect=rect,pivot=new Vector2(pivot.x*rect.width,pivot.y*rect.height),pixelsPerUnit=ppu };
 }
 public class Material : Object {
  public string name;public readonly Dictionary<string,Object> Textures=new Dictionary<string,Object>();
  public readonly Dictionary<string,float> Floats=new Dictionary<string,float>();
  public Material(string n){name=n;}public Material(Shader shader){name="loaded";}
  public void SetTexture(string key,Object value){Textures[key]=value;}public void SetFloat(string key,float value){Floats[key]=value;}
 }
 public class Shader : Object { public static bool Available=true;public static Shader Find(string name)=>Available?new Shader():null; }
 public class Texture2D : Object {
  public int width,height;public FilterMode filterMode;public TextureWrapMode wrapMode;
  public Texture2D(int w,int h,TextureFormat f,bool mip){width=w;height=h;}
  public bool LoadImage(byte[] bytes,bool nonReadable) {
   if(bytes.Length<24||bytes[0]!=0x89||bytes[1]!=0x50||bytes[2]!=0x4e||bytes[3]!=0x47)return false;
   width=bytes[16]<<24|bytes[17]<<16|bytes[18]<<8|bytes[19];height=bytes[20]<<24|bytes[21]<<16|bytes[22]<<8|bytes[23];return true;
  }
 }
 public enum TextureFormat { RGBA32 }public enum FilterMode {Point}public enum TextureWrapMode {Clamp}public enum SpriteMeshType {FullRect}
 public struct Rect { public float x,y,width,height;public Rect(float x,float y,float w,float h){this.x=x;this.y=y;width=w;height=h;} }
 public struct Vector2 { public float x,y;public Vector2(float x,float y){this.x=x;this.y=y;} }
 public static class SystemInfo { public static int maxTextureSize=8192; }
 public class SpriteRenderer : Object { public Sprite sprite; public Material sharedMaterial; }
 public class MonoBehaviour : Object {}
 public enum HideFlags { HideAndDontSave }
 public class GameObject : Object {
  public bool Persistent; public static readonly List<GameObject> Hosts=new List<GameObject>();
  public readonly List<MonoBehaviour> Components=new List<MonoBehaviour>();
  public GameObject(string name){Hosts.Add(this);}
  public T AddComponent<T>() where T:MonoBehaviour,new(){var c=new T();Components.Add(c);return c;}
 }
 public class Camera : Object {
  public static event Action<Camera> onPreCull;
  public static void Observe(){onPreCull?.Invoke(new Camera());} public static void Reset(){onPreCull=null;}
 }
 public static class Time { public static float realtimeSinceStartup=0; }
}
namespace BepInEx.Logging {
 public sealed class ManualLogSource {
  public readonly List<string> Messages=new List<string>();
  public void LogInfo(object value){Messages.Add(value.ToString());}
  public void LogWarning(object value){Messages.Add(value.ToString());}
  public void LogError(object value){Messages.Add(value.ToString());}
 }
}
namespace BepInEx.Configuration {
 public sealed class ConfigEntry<T> { public T Value; }
 public sealed class ConfigFile {
  public readonly Dictionary<string,object> Values=new Dictionary<string,object>();
  public ConfigEntry<T> Bind<T>(string section,string key,T value,string description)=>
   new ConfigEntry<T> {Value=Values.TryGetValue(section+"/"+key,out var v)?(T)v:value};
 }
}
namespace BepInEx {
 public class BaseUnityPlugin : UnityEngine.MonoBehaviour {
  public BepInEx.Logging.ManualLogSource Logger=new BepInEx.Logging.ManualLogSource();
  public BepInEx.Configuration.ConfigFile Config=new BepInEx.Configuration.ConfigFile();
 }
 public sealed class BepInPlugin : Attribute { public BepInPlugin(string id,string name,string version){} }
 [AttributeUsage(AttributeTargets.Class,AllowMultiple=true)] public sealed class BepInDependency : Attribute { public BepInDependency(string id){} }
}
namespace BepInEx.Bootstrap {
 public sealed class PluginInfo { public BepInEx.BaseUnityPlugin Instance; }
 public static class Chainloader { public static readonly Dictionary<string,PluginInfo> PluginInfos=new Dictionary<string,PluginInfo>(); }
}
namespace SHCDESE.API.LowLevel {
 public sealed class Context {
  public IntPtr ModuleHandle=(IntPtr)1234;
  public ReadOnlyMemory<byte> Memory=new byte[0x197000];
 }
 public sealed class CrusaderLibrary {
  public static CrusaderLibrary Instance=new CrusaderLibrary();
  private Action<Context> loaded;private Context context;
  // Replay is verified separately against the installed Script Extender IL.
  public event Action<Context> LibraryLoaded {
   add { loaded+=value;if(context!=null)value(context); } remove {loaded-=value;}
  }
  public void Raise(){context=new Context();loaded?.Invoke(context);}
 }
}
namespace SHCDESE.Interop {}
public enum eChimps { CHIMP_TYPE_XBOWMAN,CHIMP_TYPE_BEDOUIN_HEALER }
namespace SHCDESE.API {
 public static class GameNetworkAPI { public static bool Multiplayer=false;public static bool IsMultiplayerGame()=>Multiplayer; }
 public sealed class GameUnitManagerAPI {
  public static readonly GameUnitManagerAPI Instance=new GameUnitManagerAPI();public int Crossbow=2,Carrier=1;
  public int GetDefaultSpeed(eChimps type)=>type==eChimps.CHIMP_TYPE_XBOWMAN?Crossbow:Carrier;
 }
}
namespace ByzantineIconBearer {
 // Native hook is a double; ControllerChecks exercises the actual native route.
 // Startup/identity/paint AND the complete production attack loader are real.
 internal sealed class IconBearerController : IDisposable {
  internal const int HealerUpdate=0x174100,ImageLength=0x1969E3;
  internal static bool FailInstall=false;internal static int Installs=0,Disposals=0;
  internal static readonly Dictionary<int,Motion> Motions=new Dictionary<int,Motion>();
  private readonly IdentityAdapter identity;
  internal sealed class Motion { internal uint Global=0,Started=0,LastBeat=0;internal int State=0,Variant=0,Speed=0,Facing=0,Target=0,Delay=0;internal uint Counter=0; }
  internal IconBearerController(BepInEx.Logging.ManualLogSource log,IdentityAdapter adapter){identity=adapter;}
  internal void Install(IntPtr module,byte[] image){if(FailInstall)throw new InvalidOperationException("hook fixture failure");Installs++;}
  internal bool Snapshot(int id,int global,out Motion motion) {
   motion=null;return identity.Exact(id,out int tagged)&&tagged==global&&Motions.TryGetValue(global,out motion);
  }
  public void Dispose(){Disposals++;}
 }
}
namespace ByzantineUnits {
 public sealed class UnitVariant { public string Key {get;set;}="byzantine:icon_bearer"; }
 public sealed class Placement {
  public bool IsReady {get;set;}=true;
  public readonly Dictionary<int,Tuple<int,UnitVariant>> Tags=new Dictionary<int,Tuple<int,UnitVariant>>();
  public bool TryReadTag(int id,out int global,out UnitVariant variant,out int state,out int facing) {
   global=0;variant=null;state=facing=0;
   if(!Tags.TryGetValue(id,out var t))return false;global=t.Item1;variant=t.Item2;return true;
  }
 }
 public sealed class UnitsPlugin : BepInEx.BaseUnityPlugin { internal static Placement placement=new Placement(); }
 public sealed class FrameArt {
  public UnityEngine.Sprite Sprite {get;set;}
  public UnityEngine.Material[] ChopMaterials {get;set;}
 }
 public sealed class VariantArt {
  public UnitVariant Variant {get;set;}=new UnitVariant();
  public FrameArt[] Normal {get;set;}=new FrameArt[1600];
  public FrameArt[] Alternate {get;set;}=new FrameArt[1600];
 }
 public static class UnitSprites {
  internal static bool cheerActive=false;
  internal static float cheerStarted=0;
  internal sealed class Binding { public int UnitId=0,File=0,Image=0,ChopFeet=0; public bool Alternate=false,CheerDrawn=false; }
  internal static Dictionary<UnityEngine.SpriteRenderer,Binding> bindings=new Dictionary<UnityEngine.SpriteRenderer,Binding>();
  internal static VariantArt[] artByVariant;
  public static void Reset() {
   cheerActive=false;cheerStarted=0;
   bindings.Clear();var a=new VariantArt();
   for(int i=0;i<a.Normal.Length;i++)a.Normal[i]=new FrameArt {
    Sprite=new UnityEngine.Sprite("slot-"+i),ChopMaterials=new[]{new UnityEngine.Material("mat-"+i)} };
   artByVariant=new[]{a};
  }
 }
}
