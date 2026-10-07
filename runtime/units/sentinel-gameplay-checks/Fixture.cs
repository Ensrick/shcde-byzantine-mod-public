using System.Runtime.InteropServices;
using System.Security.Cryptography;
namespace BepInEx.Logging { public sealed class ManualLogSource { public readonly List<string> Entries=new(); public void LogInfo(object s)=>Entries.Add(s.ToString()); public void LogWarning(object s)=>Entries.Add(s.ToString()); } }
namespace SHCDESE.Interop.Enums { public enum AliveState:short { IsAlive,Dead } public enum Dircs:short { RightBack,Right,RightFront,Front,LeftFront,Left,LeftBack,Back } }
namespace SHCDESE.Interop
{
    public enum eChimps:ushort {CHIMP_TYPE_ARCHER=22,CHIMP_TYPE_XBOWMAN=26}
    [StructLayout(LayoutKind.Explicit,Size=0x490)] public struct GameUnit
    {
        [FieldOffset(0)] public int Image;
        [FieldOffset(0)] public uint r_AnimationFrame;
        [FieldOffset(0x50)] public Enums.Dircs r_Direction;
        [FieldOffset(0x8A)] public eChimps r_UnitChimp;
        [FieldOffset(0xC0)] public ushort r_CurrentTilePositionX;
        [FieldOffset(0xC2)] public ushort r_CurrentTilePositionY;
        [FieldOffset(0x2AC)] public uint r_AnimationTimer;
        [FieldOffset(0x2BC)] public ushort r_AIState;
        [FieldOffset(0x348)] public ushort r_CurrentSpeed;
        [FieldOffset(0x346)] public ushort r_CurrentSpeed2;
        [FieldOffset(0x94)] public uint r_GlobalId;
        [FieldOffset(0x33A)] public ushort r_AttackingUnitId;
        [FieldOffset(0x37C)] public ushort r_TicksSinceRestPulse;
        [FieldOffset(0x408)] public uint N000000D4;
        [FieldOffset(0x3C4)] public uint r_CurrentHealth;
        [FieldOffset(0x88)] public Enums.AliveState r_AliveState;
    }
}
namespace SHCDESE.API
{
    using SHCDESE.Interop;
    public static class GameNetworkAPI { public static bool Multiplayer; public static bool IsMultiplayerGame()=>Multiplayer; }
    public sealed unsafe class GameUnitManagerAPI
    {
        public static readonly GameUnitManagerAPI Instance=new(); public GameUnit* Units;
        public int CrossbowSpeed=2;
        public bool TryGetUnitById(int id,out GameUnit* unit){unit=id>0&&id<4?Units+id:null;return unit!=null;}
        public int GetDefaultSpeed(eChimps c)=>c==eChimps.CHIMP_TYPE_XBOWMAN?CrossbowSpeed:1;
    }
}
namespace SHCDESE.EventAPI { public enum EventHookPhase {Pre,Post} }
namespace SHCDESE.EventAPI.Units
{
    public sealed class UnitTakeDamageByMeleeEventArgs { public EventHookPhase Phase; public int AttackingUnitId,DamagedUnitId; public bool SkipOriginalFunction; }
    public sealed class Observable<T>
    {
        private readonly List<Action<T>> handlers=new();
        public IDisposable Add(Action<T> action){handlers.Add(action);return new Remove(()=>handlers.Remove(action));}
        public void Emit(T item){foreach(var h in handlers.ToArray())h(item);}
        private sealed class Remove(Action remove):IDisposable {public void Dispose()=>remove();}
    }
    public sealed class EventStream<T> { public readonly Observable<T> Observable=new(); }
    public static class UnitR3EventHooks {public static readonly EventStream<UnitTakeDamageByMeleeEventArgs> OnUnitTakeMeleeDamage=new();}
}
namespace R3 { public static class Extensions { public static IDisposable Subscribe<T>(this SHCDESE.EventAPI.Units.Observable<T> obs,Action<T> action)=>obs.Add(action); } }
namespace PolyHook2.Managed
{
    public static class FixtureHook { public static Action Native; public static Delegate Callback; }
    public sealed class X64ManagedFunctionDetour<T>:IDisposable where T:Delegate
    {
        public T Trampoline {get;}
        public X64ManagedFunctionDetour(ulong address,T callback,bool apply){FixtureHook.Callback=callback;Trampoline=(T)Delegate.CreateDelegate(typeof(T),FixtureHook.Native.Target,FixtureHook.Native.Method);}
        public bool IsHooked()=>true; public void Dispose(){}
    }
}
namespace ByzantineUnits
{
    public sealed class UnitVariant {public string Key;}
    public sealed unsafe class UnitPlacement
    {
        public bool IsReady=true; public readonly Dictionary<int,(int Global,string Key)> Tags=new();
        public bool TryReadTag(int id,out int global,out UnitVariant variant,out int state,out int facing)
        {
            global=0;variant=null;state=facing=0;
            if(!Tags.TryGetValue(id,out var t)||!SHCDESE.API.GameUnitManagerAPI.Instance.TryGetUnitById(id,out var u)||u->r_GlobalId!=(uint)t.Global||u->r_UnitChimp!=SHCDESE.Interop.eChimps.CHIMP_TYPE_ARCHER)return false;
            global=t.Global;variant=new UnitVariant{Key=t.Key};state=u->r_AIState;facing=(int)u->r_Direction;return true;
        }
    }
    public static class NativeGuard
    {
        public static string Binary;
        public static void RequirePinnedDll(IntPtr module){if(Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(Binary)))!="FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2")throw new Exception("native build changed");}
        public static void RequireImageBytes(ReadOnlySpan<byte> image,int at,int count,string expected,string name){if(Convert.ToHexString(SHA256.HashData(image.Slice(at,count))).ToLowerInvariant()!=expected)throw new Exception("native fingerprint: "+name);}
    }
}
