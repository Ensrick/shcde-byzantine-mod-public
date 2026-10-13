// Named managed test doubles for captured public BepInEx/SE APIs. No game APIs
// are executed by this fixture. The separate helper build links captured DLLs.
using System;
using System.Collections.Generic;
namespace BepInEx
{
    public class BaseUnityPlugin { public Configuration.ConfigFile Config=new Configuration.ConfigFile();public PluginInfo Info; }
    public sealed class BepInPlugin { public string GUID,Name; }
    public sealed class PluginInfo { public BaseUnityPlugin Instance;public BepInPlugin Metadata;public string Location; }
}
namespace BepInEx.Bootstrap
{
    public static class Chainloader { public static readonly Dictionary<string,BepInEx.PluginInfo> PluginInfos=new Dictionary<string,BepInEx.PluginInfo>(); }
}
namespace BepInEx.Configuration
{
    public sealed class ConfigDefinition
    {
        public readonly string Section,Key;
        public ConfigDefinition(string section,string key){Section=section;Key=key;}
        public override bool Equals(object value){var other=value as ConfigDefinition;return other!=null&&Section==other.Section&&Key==other.Key;}
        public override int GetHashCode(){return Section.GetHashCode()^Key.GetHashCode();}
    }
    public class ConfigEntryBase { public Type SettingType {get;protected set;} }
    public sealed class ConfigEntry<T>:ConfigEntryBase { public T Value;public ConfigEntry(T value){Value=value;SettingType=typeof(T);} }
    public sealed class ConfigFile:Dictionary<ConfigDefinition,ConfigEntryBase>
    {
        public int BindCalls;
        public ConfigEntry<T> Bind<T>(string section,string key,T value,string description)
        {BindCalls++;var definition=new ConfigDefinition(section,key);ConfigEntryBase existing;if(TryGetValue(definition,out existing))return (ConfigEntry<T>)existing;var entry=new ConfigEntry<T>(value);Add(definition,entry);return entry;}
    }
}
namespace BepInEx.Logging
{
    public interface ILogSource { string SourceName {get;} }
    public sealed class ManualLogSource:ILogSource
    {
        public string SourceName {get;private set;}
        public Action<string,bool> Observe;
        public ManualLogSource(string name){SourceName=name;}
        public void LogInfo(object value){if(Observe!=null)Observe(value.ToString(),false);}
        public void LogWarning(object value){if(Observe!=null)Observe(value.ToString(),true);}
    }
    public static class Logger
    {
        public static readonly ICollection<ILogSource> Sources=new List<ILogSource>();
        public static int Created;
        public static Action<ManualLogSource> ObserveCreated;
        public static ManualLogSource CreateLogSource(string name){Created++;var source=new ManualLogSource(name);Sources.Add(source);if(ObserveCreated!=null)ObserveCreated(source);return source;}
    }
}
namespace SHCDESE.API.LowLevel
{
    public sealed class CrusaderLibrary
    {
        public static readonly CrusaderLibrary Instance=new CrusaderLibrary();
        public bool Loaded;
        public bool IsLibraryLoaded(){return Loaded;}
    }
}
namespace SHCDESE.API
{
    public struct GameTimeStamp {public int CapturedGameTick {get;set;} }
    public sealed class GameTimeManagerAPI
    {
        private static Lazy<GameTimeManagerAPI> lazy=new Lazy<GameTimeManagerAPI>(()=>new GameTimeManagerAPI());
        public static int InstanceReads,TickReads,Constructors,Tick=123;
        public int Attempt=1;
        public static bool Throw;
        private GameTimeManagerAPI(){Constructors++;}
        public static GameTimeManagerAPI Instance {get{InstanceReads++;return lazy.Value;}}
        public static GameTimeManagerAPI PeekExisting(){return lazy.IsValueCreated?lazy.Value:null;}
        public static void PrepareExisting(){var value=lazy.Value;value.Attempt=1;}
        public static void ResetCold(){lazy=new Lazy<GameTimeManagerAPI>(()=>new GameTimeManagerAPI());InstanceReads=TickReads=Constructors=0;Throw=false;}
        public GameTimeStamp CaptureTimeStamp(){TickReads++;if(Throw)throw new InvalidOperationException("tick boundary unavailable");return new GameTimeStamp{CapturedGameTick=Tick};}
    }
}
