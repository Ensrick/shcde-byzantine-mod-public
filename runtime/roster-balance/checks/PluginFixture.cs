// Controlled startup-component lifecycle; no Unity scene or game is launched.
using System;
using System.Collections.Generic;
using System.Reflection;
using BepInEx.Logging;
namespace BepInEx
{
    public static class Paths { public static string GameRootPath; }
    [AttributeUsage(AttributeTargets.Class)]
    public sealed class BepInPlugin : Attribute { public BepInPlugin(string guid,string name,string version) {} }
    [AttributeUsage(AttributeTargets.Class,AllowMultiple=true)]
    public sealed class BepInDependency : Attribute
    { public BepInDependency(string guid) {} public BepInDependency(string guid,string version) {} }
    public abstract class BaseUnityPlugin
    {
        private readonly ManualLogSource logger=new ManualLogSource();
        protected ManualLogSource Logger => Destroyed ? throw new ObjectDisposedException("Unity startup component") : logger;
        protected Configuration.ConfigFile Config {get;}=new Configuration.ConfigFile();
        public bool Destroyed {get;private set;}
        public void SimulateAwake()=>GetType().GetMethod("Awake",BindingFlags.Instance|BindingFlags.NonPublic).Invoke(this,null);
        public void SimulateDestroy()
        {
            Destroyed=true;
            GetType().GetMethod("OnDestroy",BindingFlags.Instance|BindingFlags.NonPublic)?.Invoke(this,null);
        }
        public ManualLogSource FixtureLog => logger;
    }
}
namespace BepInEx.Configuration
{
    public sealed class ConfigEntry<T> { public T Value {get;set;} }
    public sealed class ConfigFile
    { public ConfigEntry<T> Bind<T>(string section,string key,T value,string description)=>new ConfigEntry<T>{Value=value}; }
}
namespace BepInEx.Bootstrap
{
    public sealed class PluginInfo {public object Instance;}
    public static class Chainloader {public static readonly Dictionary<string,PluginInfo> PluginInfos=new();}
}
namespace SHCDESE.API.LowLevel
{
    public sealed class CrusaderLibrary
    {
        public static readonly CrusaderLibrary Instance=new CrusaderLibrary();
        public event Action<object> LibraryLoaded;
        public void Load()=>LibraryLoaded?.Invoke(null);
    }
}
