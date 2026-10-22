// Explicit managed fixture boundaries. Startup/native owner installation MUST NEVER execute.
using System;
using System.Collections.Generic;
using BepInEx.Logging;
namespace IntentFixture
{
    internal static class Never
    {
        internal static int Calls;
        internal static Exception Entered() { Calls++; return new InvalidOperationException("Unexpected startup/native installer boundary"); }
    }
    internal sealed class Variant { public string Key { get; set; } = "byzantine:vanguard"; public string Loadout { get; set; } }
    internal sealed class Placement
    {
        internal bool Ready = true, ThrowRead;
        internal Action OnRead;
        internal int Global = 41;
        internal Variant Variant = new Variant();
        public bool IsReady => Ready;
        public bool TryReadTag(int slot, out int global, out Variant variant, out int state, out int facing)
        { if(ThrowRead) throw new InvalidOperationException("identity fixture"); OnRead?.Invoke(); global=Global;variant=Variant;state=101;facing=2;return slot==1; }
    }
    internal sealed class PreviewIdentity { public void ReadIdentity(int slot,out int global,out bool exact){global=0;exact=false;} }
    internal static class PreviewOwner { private static object hoplites=new PreviewIdentity(),borderRiders=new PreviewIdentity(); internal static object Hold()=>hoplites??borderRiders; }
    internal static class UnitsOwner { private static object placement; internal static void Set(Placement value)=>placement=value; internal static object Hold()=>placement; }
}
namespace BepInEx
{
    [AttributeUsage(AttributeTargets.Class)] public sealed class BepInPlugin:Attribute { public BepInPlugin(string a,string b,string c){} }
    [AttributeUsage(AttributeTargets.Class,AllowMultiple=true)] public sealed class BepInDependency:Attribute { public BepInDependency(string a){} public BepInDependency(string a,string b){} }
    public class BaseUnityPlugin { protected ManualLogSource Logger=>throw IntentFixture.Never.Entered(); protected Configuration.ConfigFile Config=>throw IntentFixture.Never.Entered(); }
    public static class Paths { public static string GameRootPath=>throw IntentFixture.Never.Entered(); }
    public sealed class PluginInfo { public object Instance; }
}
namespace BepInEx.Configuration
{
    public sealed class ConfigEntry<T> { public T Value; public ConfigEntry(T value){Value=value;} }
    public sealed class ConfigFile { public ConfigEntry<T> Bind<T>(string a,string b,T c,string d)=>throw IntentFixture.Never.Entered(); }
}
namespace BepInEx.Bootstrap { public static class Chainloader { public static readonly Dictionary<string,BepInEx.PluginInfo> PluginInfos=new(); } }
namespace SHCDESE.API.LowLevel
{
    public sealed class CrusaderLibrary
    {
        public sealed class Context { public IntPtr ModuleHandle=>throw IntentFixture.Never.Entered(); public ReadOnlySpan<byte> Memory=>throw IntentFixture.Never.Entered(); }
        public static CrusaderLibrary Instance=>throw IntentFixture.Never.Entered();
        public event Action<Context> LibraryLoaded { add{throw IntentFixture.Never.Entered();} remove{throw IntentFixture.Never.Entered();} }
    }
}
namespace ByzantineStats
{
    internal sealed class ExactAttackerProjectileRuntime:IDisposable
    {
        internal ExactAttackerProjectileRuntime(ManualLogSource log,Func<int,uint,string> resolve,Func<bool> ready,bool requireVanguardAmmoReceipt){throw IntentFixture.Never.Entered();}
        internal long AdjustedHits=>throw IntentFixture.Never.Entered();
        internal void Install(){throw IntentFixture.Never.Entered();} public void Dispose(){throw IntentFixture.Never.Entered();}
    }
    internal sealed class VanguardMovementRuntime:IDisposable
    {
        internal VanguardMovementRuntime(ManualLogSource log,Func<int,string> resolve,Func<bool> ready){throw IntentFixture.Never.Entered();}
        internal void Install(IntPtr module,ReadOnlySpan<byte> image,string path){throw IntentFixture.Never.Entered();}
        public void Dispose(){throw IntentFixture.Never.Entered();}
    }
}
