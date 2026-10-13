// Named managed diagnostic API doubles. This file is compiled only into the
// NONDEPLOYABLE fixture executable, never a provider/template/helper assembly.
using System.Collections.Generic;

namespace BepInEx
{
    public class BaseUnityPlugin : UnityEngine.MonoBehaviour
    {
        public Configuration.ConfigFile Config { get; set; } = new();
        public PluginInfo Info { get; set; }
    }
    [AttributeUsage(AttributeTargets.Class)]
    public sealed class BepInPlugin : Attribute
    {
        public string GUID { get; }
        public string Name { get; }
        public Version Version { get; }
        public BepInPlugin(string guid,string name,string version) { GUID=guid;Name=name;Version=new(version); }
    }
    public sealed class PluginInfo
    {
        public BaseUnityPlugin Instance { get; set; }
        public BepInPlugin Metadata { get; set; }
        public string Location { get; set; }
    }
}
namespace BepInEx.Bootstrap
{
    public static class Chainloader
    {
        public static Dictionary<string,BepInEx.PluginInfo> PluginInfos { get; } = new(StringComparer.Ordinal);
    }
}
namespace BepInEx.Configuration
{
    public sealed class ConfigDefinition
    {
        public string Section { get; }
        public string Key { get; }
        public ConfigDefinition(string section,string key) { Section=section;Key=key; }
        public override bool Equals(object value)=>value is ConfigDefinition other&&other.Section==Section&&other.Key==Key;
        public override int GetHashCode()=>HashCode.Combine(Section,Key);
    }
    public class ConfigEntryBase { public Type SettingType { get; protected set; } }
    public sealed class ConfigEntry<T>:ConfigEntryBase
    {
        public T Value { get; set; }
        public ConfigEntry(T value) { Value=value;SettingType=typeof(T); }
    }
    public sealed class ConfigDescription { }
    public sealed class ConfigFile:Dictionary<ConfigDefinition,ConfigEntryBase>
    {
        public ConfigEntry<T> Bind<T>(string section,string key,T value,string description)=>BindEntry(section,key,value);
        public ConfigEntry<T> Bind<T>(ConfigDefinition definition,T value,ConfigDescription description)=>BindEntry(definition.Section,definition.Key,value);
        private ConfigEntry<T> BindEntry<T>(string section,string key,T value)
        {
            var keyValue=new ConfigDefinition(section,key);
            if(TryGetValue(keyValue,out ConfigEntryBase entry))return (ConfigEntry<T>)entry;
            var result=new ConfigEntry<T>(value);Add(keyValue,result);return result;
        }
    }
}
namespace BepInEx.Logging
{
    public interface ILogSource { string SourceName { get; } }
    public sealed class ManualLogSource:ILogSource
    {
        public string SourceName { get; }
        public Action<string,bool> Observe;
        public ManualLogSource(string name) { SourceName=name; }
        public void LogInfo(object value)=>Observe?.Invoke(value.ToString(),false);
        public void LogWarning(object value)=>Observe?.Invoke(value.ToString(),true);
    }
    public static class Logger
    {
        public static ICollection<ILogSource> Sources { get; } = new List<ILogSource>();
        public static Action<ManualLogSource> ObserveCreated;
        public static int Created;
        public static ManualLogSource CreateLogSource(string name)
        { Created++;var source=new ManualLogSource(name);Sources.Add(source);ObserveCreated?.Invoke(source);return source; }
    }
}
namespace SHCDESE.API.LowLevel
{
    public sealed class CrusaderLibrary
    {
        public static CrusaderLibrary Instance { get; } = new();
        public bool Loaded;
        public bool IsLibraryLoaded()=>Loaded;
    }
}
namespace SHCDESE.API.Components.Timer
{
    public struct GameTimeStamp { public int CapturedGameTick { get; set; } }
    public sealed class StrongholdFrameProvider
    {
        public long GetCurrentGameTime()=>0;
        public int CurrentGameTick=>0;
    }
}
namespace SHCDESE.API
{
    public sealed class GameTimeManagerAPI
    {
        private static readonly Lazy<GameTimeManagerAPI> manager=new(()=>new());
        public static int InstanceReads,Constructions,Captures;
        public static GameTimeManagerAPI Instance { get { InstanceReads++;return manager.Value; } }
        public GameTimeManagerAPI() { Constructions++; }
        public Components.Timer.GameTimeStamp CaptureTimeStamp()
        { Captures++;return new Components.Timer.GameTimeStamp { CapturedGameTick=123 }; }
    }
}

// A single injected type in the copied provider delegates its three IArtClock
// getters here. Provider methods and the merged diagnostic helper remain intact.
public static class FixtureArtClock
{
    public static long Now,UploadAdvance;
    public static bool Throw;
    public static long Timestamp { get { if(Throw)throw new IOException("controlled diagnostic clock failure");return ++Now; } }
    public static long Frequency=>1000000;
    public static DateTime Utc { get { if(Throw)throw new IOException("controlled diagnostic UTC failure");return new DateTime(2026,10,12,0,0,0,DateTimeKind.Utc).AddTicks(Now*10); } }
    internal static void AdvanceUpload() { Now+=UploadAdvance; }
    internal static void Reset() { Now=UploadAdvance=0;Throw=false; }
}

// Declared fault boundary for an ACTUAL ArtScopeGuard measurement call. This
// throws only a managed diagnostic property read; it does not model OOM/cctor.
internal sealed class ThrowingDiagnosticStream:Stream
{
    private readonly bool throwLength;
    internal ThrowingDiagnosticStream(bool length) { throwLength=length; }
    public override bool CanRead=>false;
    public override bool CanSeek=>false;
    public override bool CanWrite=>false;
    public override long Length=>throwLength?throw new IOException("controlled diagnostic stream Length failure"):64;
    public override long Position { get=>throw new IOException("controlled diagnostic stream Position failure");set=>throw new NotSupportedException(); }
    public override void Flush()=>throw new NotSupportedException();
    public override int Read(byte[] buffer,int offset,int count)=>throw new NotSupportedException();
    public override long Seek(long offset,SeekOrigin origin)=>throw new NotSupportedException();
    public override void SetLength(long value)=>throw new NotSupportedException();
    public override void Write(byte[] buffer,int offset,int count)=>throw new NotSupportedException();
}
