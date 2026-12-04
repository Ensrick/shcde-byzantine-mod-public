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
    }
    public sealed class BepInPlugin { public string GUID, Name; }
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
        public ManualLogSource(string name) { SourceName = name; }
        public void LogInfo(object value) { Lines.Add(value.ToString()); }
        public void LogWarning(object value) { Lines.Add(value.ToString()); }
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
        public static int FailDestroyAt;
        public static Exception DestroyFailure;
        public static void Destroy(Object value)
        {
            if (value == null) return; value.Destroyed = true; DestroyedObjects.Add(value);
            if (FailDestroyAt != 0 && DestroyedObjects.Count == FailDestroyAt) throw DestroyFailure ?? new InvalidOperationException("Controlled Unity Destroy failure");
        }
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
        public static int RawUploads, PngLoads, FailApplyAt, ThrowPngAt;
        public static Exception PngFailure;
        public static readonly List<Texture2D> Created = new List<Texture2D>();
        public byte[] Uploaded;
        public Texture2D(int w, int h, TextureFormat f, bool mips) : this(w, h, f, mips, false) { }
        public Texture2D(int w, int h, TextureFormat f, bool mips, bool linear) { width = w; height = h; format = f; mipmapCount = mips ? 2 : 1; Created.Add(this); }
        public void LoadRawTextureData(IntPtr pointer, int length)
        {
            RawUploads++; Uploaded = new byte[length]; Marshal.Copy(pointer, Uploaded, 0, length);
        }
        public void Apply(bool updateMipmaps, bool makeNoLongerReadable)
        {
            if (FailApplyAt != 0 && RawUploads == FailApplyAt) throw new InvalidOperationException("Controlled Unity Apply failure");
            isReadable = !makeNoLongerReadable;
        }
        public bool LoadImage(byte[] bytes, bool makeNoLongerReadable)
        {
            PngLoads++;
            if (ThrowPngAt != 0 && PngLoads == ThrowPngAt) throw PngFailure ?? new InvalidOperationException("Controlled PNG decode failure");
            isReadable = !makeNoLongerReadable; return bytes.Length > 0;
        }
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
