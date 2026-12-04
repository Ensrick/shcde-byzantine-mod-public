// Explicit managed test boundaries. These types are not linked into the plugin.
// They do not run Unity, BepInEx callbacks, native SE code or a graphics driver.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace BepInEx
{
    public class BaseUnityPlugin
    {
        public Configuration.ConfigFile Config = new Configuration.ConfigFile();
        public PluginInfo Info;
        public BepInEx.Logging.ManualLogSource Logger = new BepInEx.Logging.ManualLogSource();
    }
    [AttributeUsage(AttributeTargets.Class)] public sealed class BepInPlugin:Attribute { public string GUID, Name; public BepInPlugin(string guid,string name,string version){GUID=guid;Name=name;} }
    [AttributeUsage(AttributeTargets.Class,AllowMultiple=true)] public sealed class BepInDependency:Attribute { public BepInDependency(string guid){} }
    public sealed class PluginInfo { public BaseUnityPlugin Instance; public BepInPlugin Metadata; public string Location; }
}
namespace BepInEx.Bootstrap
{
    public static class Chainloader { public static readonly Dictionary<string, BepInEx.PluginInfo> PluginInfos = new Dictionary<string, BepInEx.PluginInfo>(); }
}
namespace BepInEx.Configuration
{
    public sealed class ConfigDefinition
    {
        public readonly string Section, Key;
        public ConfigDefinition(string section, string key) { Section = section; Key = key; }
        public override bool Equals(object value) { var other = value as ConfigDefinition; return other != null && Section == other.Section && Key == other.Key; }
        public override int GetHashCode() { return Section.GetHashCode() ^ Key.GetHashCode(); }
    }
    public class ConfigEntryBase { public Type SettingType { get; protected set; } }
    public sealed class ConfigEntry<T> : ConfigEntryBase
    {
        public T Value;
        public ConfigEntry(T value) { Value = value; SettingType = typeof(T); }
    }
    public sealed class ConfigFile : Dictionary<ConfigDefinition, ConfigEntryBase>
    {
        public ConfigEntry<T> Bind<T>(string section, string key, T value, string description)
        {
            var definition = new ConfigDefinition(section, key);
            if (TryGetValue(definition, out ConfigEntryBase found)) return (ConfigEntry<T>)found;
            var entry = new ConfigEntry<T>(value); Add(definition, entry); return entry;
        }
    }
}
namespace BepInEx.Logging
{
    public interface ILogSource { string SourceName { get; } }
    public sealed class ManualLogSource : ILogSource
    {
        public string SourceName { get; private set; }
        public readonly List<string> Lines = new List<string>();
        public ManualLogSource(string name="Runtime fixture") { SourceName = name; }
        public void LogInfo(object value) { Lines.Add(value.ToString()); }
        public void LogWarning(object value) { Lines.Add(value.ToString()); }
        public void LogError(object value) { Lines.Add("ERROR " + value); }
    }
    public static class Logger
    {
        public static readonly ICollection<ILogSource> Sources = new List<ILogSource>();
        public static ManualLogSource CreateLogSource(string name) { var source = new ManualLogSource(name); Sources.Add(source); return source; }
    }
}
namespace SHCDESE.API.Components.Timer
{
    public struct GameTimeStamp { public int CapturedGameTick { get; set; } }
    public sealed class StrongholdFrameProvider
    {
        public int CurrentGameTick { get { return 0; } }
        public long GetCurrentGameTime() { return 0; }
    }
}
namespace SHCDESE.API
{
    public sealed class GameTimeManagerAPI
    {
        public static readonly GameTimeManagerAPI Instance=new GameTimeManagerAPI(); public int Ticks; public int GetElapsedMapTicks()=>Ticks;
        public Components.Timer.GameTimeStamp CaptureTimeStamp() { return new Components.Timer.GameTimeStamp(); }
    }
}
namespace UnityEngine
{
    public enum HideFlags { HideAndDontSave }
    public enum TextureFormat { RGBA32, DXT1, DXT5, BC7 }
    public enum FilterMode { Point }
    public enum TextureWrapMode { Clamp }
    public enum SpriteMeshType { FullRect }
    public class Object
    {
        public string name;
        public HideFlags hideFlags;
        public bool Destroyed;
        public static readonly List<Object> DestroyedObjects = new List<Object>();
        public static void Destroy(Object value) { if (value == null) return; value.Destroyed = true; DestroyedObjects.Add(value); }
        public static void DontDestroyOnLoad(Object value) { }
    }
    public struct Vector2 { public float x, y; public Vector2(float a, float b) { x = a; y = b; } }
    public struct Rect { public float x, y, width, height; public Rect(float a, float b, float c, float d) { x = a; y = b; width = c; height = d; } }
    public static class Time { public static float realtimeSinceStartup; public static int frameCount; }
    public static class SystemInfo
    {
        public static int maxTextureSize { get { return 16384; } }
        public static bool SupportsTextureFormat(TextureFormat format) { return true; }
    }
    public sealed class Shader : Object
    {
        public static Shader Find(string name) { return new Shader { name = name }; }
    }
    public sealed class Texture2D : Object
    {
        public readonly int width, height;
        public readonly TextureFormat format;
        public int mipmapCount = 1;
        public bool isReadable = true;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public static int RawUploads, PngLoads, FailApplyAt;
        public byte[] Uploaded;
        public Texture2D(int w, int h, TextureFormat f, bool mips) : this(w, h, f, mips, false) { }
        public Texture2D(int w, int h, TextureFormat f, bool mips, bool linear) { width = w; height = h; format = f; mipmapCount = mips ? 2 : 1; }
        public void LoadRawTextureData(IntPtr pointer, int length)
        {
            RawUploads++; Uploaded = new byte[length]; Marshal.Copy(pointer, Uploaded, 0, length);
        }
        public void Apply(bool updateMipmaps, bool makeNoLongerReadable)
        {
            if (FailApplyAt != 0 && RawUploads == FailApplyAt) throw new InvalidOperationException("Controlled Unity Apply failure");
            isReadable = !makeNoLongerReadable;
        }
        public bool LoadImage(byte[] bytes, bool makeNoLongerReadable) { PngLoads++; isReadable = !makeNoLongerReadable; return bytes.Length > 0; }
    }
    public sealed class Material : Object
    {
        public static int SetCalls, FailSetAt;
        public static readonly List<Material> Created = new List<Material>();
        public readonly Dictionary<string, Texture2D> Textures = new Dictionary<string, Texture2D>();
        public readonly Dictionary<string, float> Floats = new Dictionary<string, float>();
        public Material(Shader shader) { Created.Add(this); }
        public void SetTexture(string key, Texture2D value)
        {
            SetCalls++;
            if (FailSetAt != 0 && SetCalls == FailSetAt) throw new InvalidOperationException("Controlled material setter failure");
            Textures[key] = value;
        }
        public void SetFloat(string key, float value) { Floats[key] = value; }
    }
    public sealed class Sprite : Object
    {
        public Texture2D texture;
        public Rect rectangle;
        public Vector2 pivot;
        public float pixelsPerUnit;
        public static Sprite Create(Texture2D texture, Rect rectangle, Vector2 pivot, float ppu, uint extrude, SpriteMeshType mesh)
        { return new Sprite { texture = texture, rectangle = rectangle, pivot = pivot, pixelsPerUnit = ppu }; }
    }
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

namespace UnityEngine
{
 public class MonoBehaviour:Object{}
 public class GameObject:Object{public GameObject(string n){name=n;}public T AddComponent<T>() where T:new()=>new T();}
 public struct Color{public float r,g,b,a;}
 public class Camera:Object{public static event Action<Camera> onPreCull,onPostRender;public static void Before()=>onPreCull?.Invoke(new Camera());public static void After()=>onPostRender?.Invoke(new Camera());}
 public class SpriteRenderer:Object{public Sprite sprite;public Material sharedMaterial;public Color color;public bool isVisible=true;}
}
