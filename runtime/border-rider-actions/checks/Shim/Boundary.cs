// Named test boundaries: Unity textures/shader/scene loop, MonoMod dispatch,
// native API's unit store. Production art, bridge, selector and driver are linked unchanged.
using System.Reflection;
using System.Runtime.InteropServices;
namespace UnityEngine {
 public class Object{public bool Destroyed;public string name;public HideFlags hideFlags;public static readonly List<Object> DestroyedObjects=new(),PersistentObjects=new();public static void Destroy(Object o){o.Destroyed=true;DestroyedObjects.Add(o);}public static void DontDestroyOnLoad(Object o){PersistentObjects.Add(o);} }
 public class MonoBehaviour:Object{}
 public class GameObject:Object{public static readonly List<object> Components=new();public GameObject(string n){name=n;}public T AddComponent<T>() where T:new(){var c=new T();Components.Add(c);return c;}}
 public enum HideFlags{HideAndDontSave} public enum TextureFormat{RGBA32}public enum FilterMode{Point}public enum TextureWrapMode{Clamp}public enum SpriteMeshType{FullRect}
 public struct Vector2 {public float x,y;public Vector2(float x,float y){this.x=x;this.y=y;}public static Vector2 zero=>new(0,0);public static Vector2 operator -(Vector2 a,Vector2 b)=>new(a.x-b.x,a.y-b.y);}
 public struct Color{public float r,g,b,a;public Color(float r,float g,float b,float a){this.r=r;this.g=g;this.b=b;this.a=a;}}
 public struct Rect{public float x,y,width,height;public Rect(float x,float y,float w,float h){this.x=x;this.y=y;width=w;height=h;}}
 public static class Time{public static float realtimeSinceStartup;}
 public static class SystemInfo{public static int maxTextureSize=16384;}
 public class Shader:Object{public static bool Ready=true;public static Shader Find(string n)=>Ready?new Shader():null;}
 public class Texture2D:Object{public int width,height;public static bool FailNext;public FilterMode filterMode;public TextureWrapMode wrapMode;public Texture2D(int w,int h,TextureFormat f,bool mip){width=w;height=h;}public bool LoadImage(byte[] p,bool free){if(FailNext){FailNext=false;return false;}width=p[16]<<24|p[17]<<16|p[18]<<8|p[19];height=p[20]<<24|p[21]<<16|p[22]<<8|p[23];return true;}}
 public class Material:Object{public Texture2D Mask;public float Cutoff;public Material(Shader s){}public void SetTexture(string n,Texture2D t){Mask=t;}public void SetFloat(string n,float v){Cutoff=v;}}
 public class Sprite:Object{public Texture2D texture;public Rect rect;public Vector2 pivot;public static Sprite Create(Texture2D t,Rect r,Vector2 p,float ppu,uint extrude,SpriteMeshType type)=>new Sprite{texture=t,rect=r,pivot=p};}
 public class SpriteRenderer:Object{public Sprite sprite;public Material sharedMaterial;public Color color;public bool isVisible=true;}
 public class Camera:Object{public delegate void CameraCallback(Camera c);public static event CameraCallback onPreCull,onPostRender;public static void Cull()=>onPreCull?.Invoke(new Camera());public static void Rendered()=>onPostRender?.Invoke(new Camera());}
}
namespace BepInEx.Logging{public class ManualLogSource{public readonly List<string> Messages=new();public void LogInfo(object o)=>Messages.Add(o.ToString());public void LogError(object o)=>Messages.Add(o.ToString());}}
namespace BepInEx{[AttributeUsage(AttributeTargets.Class)]public class BepInPlugin:Attribute{public BepInPlugin(string a,string b,string c){}}[AttributeUsage(AttributeTargets.Class,AllowMultiple=true)]public class BepInDependency:Attribute{public enum DependencyFlags{SoftDependency}public BepInDependency(string a){}public BepInDependency(string a,DependencyFlags b){}}public class BaseUnityPlugin:UnityEngine.MonoBehaviour{public BepInEx.Logging.ManualLogSource Logger=new();}}
namespace MonoMod.RuntimeDetour{public class Hook:IDisposable{public static Delegate Current;public Hook(MethodInfo m,Delegate callback){Current=callback;}public T GenerateTrampoline<T>() where T:Delegate=>(T)Delegate.CreateDelegate(typeof(T),typeof(SpriteMapping).GetMethod("Stock"));public void Dispose(){Current=null;}}}
namespace SHCDESE.Interop{public enum eChimps{HorseArcher=74}public struct GameUnit{public uint r_GlobalId;public eChimps r_UnitChimp;public ushort r_ControllableForPlayerId,r_UnitSelected,r_AttackingUnitId,r_HeightElevation;}}
namespace SHCDESE.API{public unsafe class GameUnitManagerAPI{public static GameUnitManagerAPI Instance=new();public bool FailDiscovery;public int Scans;private readonly Dictionary<int,IntPtr> records=new();public bool TryGetUnitById(int id,out SHCDESE.Interop.GameUnit* u){u=records.TryGetValue(id,out var p)?(SHCDESE.Interop.GameUnit*)p:null;return u!=null;}public void Set(int id,SHCDESE.Interop.GameUnit value){if(!records.TryGetValue(id,out var p)){p=Marshal.AllocHGlobal(sizeof(SHCDESE.Interop.GameUnit));records[id]=p;}*(SHCDESE.Interop.GameUnit*)p=value;}public void GetAllUnits(List<int> results,SHCDESE.Interop.eChimps? unitType=null){Scans++;if(FailDiscovery)throw new IOException("fixture native discovery unavailable");results.Clear();foreach(int id in records.Keys)if(TryGetUnitById(id,out var u)&&(!unitType.HasValue||u->r_UnitChimp==unitType.Value))results.Add(id);}}}
// Save callbacks/native enumeration are explicit fixture boundaries. The real
// API signatures are compiled against installed SHCDESE and separately audited.
namespace SHCDESE.API{public sealed class ModSaveDataAPI{
 public static readonly ModSaveDataAPI Instance=new();private readonly Dictionary<string,(Func<object,byte[]> Save,Action<byte[],object> Load,Action Clear)> handlers=new();
 public bool RegisterModDataHandler(string key,Func<object,byte[]> save,Action<byte[],object> load,Action onUnloadCallback=null){if(handlers.ContainsKey(key))return false;handlers.Add(key,(save,load,onUnloadCallback));return true;}
 public bool UnregisterModDataHandler(string key)=>handlers.Remove(key);
 public byte[] Capture(string key)=>handlers[key].Save(null);public void Restore(string key,byte[] data)=>handlers[key].Load(data,null);
 public void Unload(){foreach(var h in handlers.Values.ToArray())h.Clear?.Invoke();}public bool Contains(string key)=>handlers.ContainsKey(key);
}}
namespace SHCDESE.API{public sealed class GameTimeManagerAPI{public static readonly GameTimeManagerAPI Instance=new();public static Func<int> Ticks=()=> (int)Math.Round(UnityEngine.Time.realtimeSinceStartup*40);public int GetElapsedMapTicks()=>Ticks();}}
public class Chimp{public int objectID,file1=199,file2=194,image1=1204,image2=1204,colour1,colour2=1,chopFeet,transparency;public bool altFrame1Set;public UnityEngine.SpriteRenderer sprRenderer=new(),sprRenderer2=new();}
public static class EngineInterface{private static readonly object threadLock=new();}
public static class Enums{public enum GM{Horse=199,Rider=194}}
public class spriteLoader{public static spriteLoader instance;public bool spritesLoaded;public UnityEngine.Material GetGMMaterial(Enums.GM gm,int owner,int chop,out UnityEngine.Color tint,int transparency){tint=new UnityEngine.Color(owner/10f,.2f,.3f,(32-transparency)/32f);return new(UnityEngine.Shader.Find("Unlit/TeamColour"));}}
public static class SpriteMapping{
 public static int[] remapColours=Enumerable.Range(0,9).ToArray();public static int StockCalls;public static Action<UnityEngine.SpriteRenderer,int,int> PostStock;public static readonly Dictionary<UnityEngine.SpriteRenderer,(int File,int Image)> LastRequest=new();
 public static void Stock(UnityEngine.SpriteRenderer r,int file,int image,int colour,bool alt,int chop,int transparency){StockCalls++;LastRequest[r]=(file,image);r.sprite=new UnityEngine.Sprite{name="Stock"};r.sharedMaterial=new(UnityEngine.Shader.Find("Unlit/TeamColour"));r.color=new(.1f,.2f,.3f,1);PostStock?.Invoke(r,file,image);}
 public static void SetBodySprite(UnityEngine.SpriteRenderer r,int file,int image,int colour,bool alt,int chop,int transparency){if(MonoMod.RuntimeDetour.Hook.Current is {} h)h.DynamicInvoke(r,file,image,colour,alt,chop,transparency);else Stock(r,file,image,colour,alt,chop,transparency);}
}
