// Explicit offline boundaries: Unity, MonoMod dispatch and the native store.
// No class in this fixture is used by the shipped net481 plugin.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
namespace BepInEx
{
 [AttributeUsage(AttributeTargets.Class)]public sealed class BepInPlugin:Attribute{public BepInPlugin(string a,string b,string c){}}
 [AttributeUsage(AttributeTargets.Class,AllowMultiple=true)]public sealed class BepInDependency:Attribute{public BepInDependency(string a){}}
 public class BaseUnityPlugin:UnityEngine.MonoBehaviour{public BepInEx.Logging.ManualLogSource Logger=new BepInEx.Logging.ManualLogSource();}
}
namespace BepInEx.Logging
{
 public class ManualLogSource{public readonly List<string> Lines=new List<string>();public void LogInfo(object x)=>Lines.Add(x.ToString());public void LogError(object x)=>Lines.Add("ERROR "+x);}
}
namespace UnityEngine
{
 public enum HideFlags{HideAndDontSave}public enum TextureFormat{RGBA32}public enum FilterMode{Point}public enum TextureWrapMode{Clamp}public enum SpriteMeshType{FullRect}
 public class Object{public string name;public HideFlags hideFlags;public static void Destroy(Object o){}public static void DontDestroyOnLoad(Object o){}}
 public class MonoBehaviour:Object{}
 public class GameObject:Object{public GameObject(string n){name=n;}public T AddComponent<T>() where T:new()=>new T();}
 public struct Vector2{public float x,y;public Vector2(float a,float b){x=a;y=b;}}
 public struct Rect{public float x,y,width,height;public Rect(float a,float b,float c,float d){x=a;y=b;width=c;height=d;}}
 public struct Color{public float r,g,b,a;}
 public static class Time{public static float realtimeSinceStartup;}
 public class Camera:Object{public static event Action<Camera> onPreCull,onPostRender;public static void Before()=>onPreCull?.Invoke(new Camera());public static void Before(Camera camera)=>onPreCull?.Invoke(camera);public static void After()=>onPostRender?.Invoke(new Camera());public static void After(Camera camera)=>onPostRender?.Invoke(camera);}
 public class Shader:Object{public static bool Available=true;public static Shader Find(string n)=>Available?new Shader():null;}
 public class Texture2D:Object{public int width,height;public FilterMode filterMode;public TextureWrapMode wrapMode;public Texture2D(int w,int h,TextureFormat f,bool m){width=w;height=h;}public bool LoadImage(byte[] p,bool b){width=height=1;return p.Length>0;}}
 public class Material:Object{public Material(Shader s){}public void SetTexture(string n,Texture2D t){}public void SetFloat(string n,float v){}}
 public class Sprite:Object{public Texture2D texture;public static Sprite Create(Texture2D t,Rect r,Vector2 p,float u,uint e,SpriteMeshType m)=>new Sprite{texture=t};}
 public class SpriteRenderer:Object{private Sprite value;internal int SpriteWrites;internal Action<SpriteRenderer> BeforeSpriteGet;internal Action<SpriteRenderer,Sprite> AfterSpriteSet;public Sprite sprite{get{BeforeSpriteGet?.Invoke(this);return value;}set{this.value=value;SpriteWrites++;AfterSpriteSet?.Invoke(this,value);}}public Material sharedMaterial;public Color color;public bool isVisible=true;}
}
namespace MonoMod.RuntimeDetour
{
 public sealed class Hook:IDisposable
 {
  public static Delegate Active;private Delegate body;
  public Hook(System.Reflection.MethodInfo m,Delegate d){body=d;Active=d;}
  public T GenerateTrampoline<T>() where T:Delegate=>(T)Delegate.CreateDelegate(typeof(T),typeof(SpriteMapping).GetMethod("Original"));
  public void Dispose(){if(ReferenceEquals(Active,body))Active=null;}
 }
}
public sealed class Chimp{public int objectID,file1=44,file2,image1=385,image2,colour1=1,colour2,chopFeet,transparency;public bool altFrame1Set;public UnityEngine.SpriteRenderer sprRenderer,sprRenderer2;}
public static class EngineInterface{private static readonly object threadLock=new object();}
public static class Enums{public enum GM{Knight=44}}
public sealed class spriteLoader
{
 public static spriteLoader instance=new spriteLoader();public bool spritesLoaded=true;
 public void GetGMMaterial(Enums.GM f,int owner,int chop,out UnityEngine.Color color,int transparency){color=new UnityEngine.Color{r=owner,a=1-transparency/255f};}
}
public static class SpriteMapping
{
 public static int Calls;public static readonly int[] remapColours={0,1,2,3,4,5,6,7,8};
 public static void Original(UnityEngine.SpriteRenderer r,int f,int i,int color,bool a,int chop,int transparency)
 {Calls++;r.sprite=new UnityEngine.Sprite{name=ByzantineUnits.UnitSprites.Tagged(r)?"ByzantineUnits_body_knight-"+(i-1):"NATIVE_"+(i-1)};r.color=new UnityEngine.Color{r=color};}
 public static void SetBodySprite(UnityEngine.SpriteRenderer r,int f,int i,int color,bool a,int chop,int transparency)
 {if(MonoMod.RuntimeDetour.Hook.Active!=null)MonoMod.RuntimeDetour.Hook.Active.DynamicInvoke(r,f,i,color,a,chop,transparency);else Original(r,f,i,color,a,chop,transparency);}
}
namespace SHCDESE.API
{
 [StructLayout(LayoutKind.Sequential)]public struct GameUnit{public uint r_GlobalId;public int r_UnitChimp,r_ControllableForPlayerId,r_UnitSelected;}
 public unsafe sealed class GameUnitManagerAPI
 {
  public static readonly GameUnitManagerAPI Instance=new GameUnitManagerAPI();public readonly Dictionary<int,IntPtr> Units=new Dictionary<int,IntPtr>();
  public bool TryGetUnitById(int id,out GameUnit* unit){bool found=Units.TryGetValue(id,out IntPtr p);unit=found?(GameUnit*)p:null;return found;}
 }
 public sealed class GameTimeManagerAPI{public static readonly GameTimeManagerAPI Instance=new GameTimeManagerAPI();public int Ticks;public int GetElapsedMapTicks()=>Ticks;}
}
namespace ByzantineHorse{internal enum CataphractWeapon:byte{Mace,Lance,Native}internal struct CataphractAppearance{internal CataphractWeapon Weapon;}}
namespace ByzantineUnits
{
 public sealed class UnitVariant{public string Key{get;set;}}
 internal sealed class UnitPlacement
 {
  internal UnitVariant ArmedVariant{get;set;}internal readonly Dictionary<int,int> Globals=new Dictionary<int,int>();internal readonly Dictionary<int,ByzantineHorse.CataphractAppearance> Appearances=new Dictionary<int,ByzantineHorse.CataphractAppearance>();
  internal bool TryReadTag(int id,out int global,out UnitVariant variant,out int state,out int facing){state=facing=0;variant=null;bool ok=Globals.TryGetValue(id,out global);if(ok)variant=new UnitVariant{Key="byzantine:cataphract"};return ok;}
  internal ByzantineHorse.CataphractAppearance CataphractAppearanceFor(int global)=>Appearances[global];
 }
 internal static class UnitSprites
 {
  internal sealed class Binding{internal int UnitId;internal Chimp Chimp;}
  internal static UnitPlacement placement=new UnitPlacement();internal static readonly Dictionary<UnityEngine.SpriteRenderer,Binding> bindings=new Dictionary<UnityEngine.SpriteRenderer,Binding>();internal static bool cheerActive;
  internal static bool IsEditorCursor(UnityEngine.SpriteRenderer r)=>r.name=="cursor";
  internal static bool Tagged(UnityEngine.SpriteRenderer r)=>bindings.TryGetValue(r,out Binding b)&&placement.Globals.ContainsKey(b.UnitId)||r.name=="cursor"&&placement.ArmedVariant!=null;
 }
}
