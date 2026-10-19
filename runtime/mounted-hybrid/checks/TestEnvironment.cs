// Hosting/API doubles. Production controller, native navigation queries and identity adapter
// are linked unchanged. Native movement planning is stubbed at its real entry in Program.cs.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class EngineInterface { private static readonly object threadLock = new object(); public static object Gate => threadLock; }
namespace BepInEx.Logging {
 public sealed class ManualLogSource {
  public ManualLogSource(string name=""){}
  public readonly List<string> Messages = new List<string>();
  public void LogInfo(object x) { Messages.Add(x.ToString()); Console.WriteLine(x); }
  public void LogError(object x) { Messages.Add(x.ToString()); Console.Error.WriteLine(x); }
 }
}
namespace BepInEx.Bootstrap {
 public static class Chainloader { public static readonly Dictionary<string,Info> PluginInfos=new Dictionary<string,Info>(); }
 public sealed class Info { public object Instance; }
}
namespace SHCDESE.Interop.Enums {
 public enum AliveState : short { None=0, IsAlive=2 }
 public enum eChimps : short { HorseArcher=74 }
 public enum TribeStance : ushort { Hold=0,Defensive=1,Aggressive=2 }
}
namespace SHCDESE.Interop {
 public struct GameUnitManager {}
 [StructLayout(LayoutKind.Explicit, Size=0x490)] public struct GameUnit {
  [FieldOffset(0x3C)] public uint r_TicksAlive2;
  [FieldOffset(0x88)] public Enums.AliveState r_AliveState;
  [FieldOffset(0x8A)] public Enums.eChimps r_UnitChimp;
  [FieldOffset(0x92)] public byte r_ControllableForPlayerId;
  [FieldOffset(0x94)] public uint r_GlobalId;
  [FieldOffset(0xB2)] public ushort r_CurrentWorldPositionX;
  [FieldOffset(0xB4)] public ushort r_CurrentWorldPositionY;
  [FieldOffset(0xB6)] public ushort r_HeightElevation;
  [FieldOffset(0xB8)] public short N0000006A;
  [FieldOffset(0xC0)] public ushort r_CurrentTilePositionX;
  [FieldOffset(0xC2)] public ushort r_CurrentTilePositionY;
  [FieldOffset(0xD0)] public uint r_CurrentPositionTileId;
  [FieldOffset(0xE8)] public ushort r_TargetTilePositionX2;
  [FieldOffset(0xEA)] public ushort r_TargetTilePositionY2;
  [FieldOffset(0xF2)] public ushort r_PathPlanStateBitFlags;
  [FieldOffset(0xF8)] public ushort r_PathPlanLength;
  [FieldOffset(0x29C)] public ushort r_IsKilledByProjectile;
  [FieldOffset(0x2AC)] public uint r_AnimationTimer;
  [FieldOffset(0x2BC)] public ushort r_AIState;
  [FieldOffset(0x2BE)] public ushort r_ResumeAIState;
  [FieldOffset(0x2D4)] public ushort r_TribeId;
  [FieldOffset(0x332)] public ushort N000000B9_2;
  [FieldOffset(0x33A)] public ushort r_AttackingUnitId;
  [FieldOffset(0x33C)] public uint r_AttackingUnitGlobalId;
  [FieldOffset(0x340)] public ushort r_RangedAttackTargetUnitId;
  [FieldOffset(0x35C)] public ushort r_PathConnectionMode;
  [FieldOffset(0x398)] public ushort r_AI_LastIssuedTribeCommand;
  [FieldOffset(0x39A)] public ushort r_AI_ContextTargetUnitId;
  [FieldOffset(0x39C)] public uint r_AI_ContextTargetUnitGlobalId;
  [FieldOffset(0x3A4)] public uint r_AI_ContextTargetBuildingTileId;
  [FieldOffset(0x420)] public uint N000000D7;
 }
 public struct GameTribe { public Enums.TribeStance r_TribeStance; }
}
namespace SHCDESE.API {
 public sealed class ModSaveDataAPI {
  public static readonly ModSaveDataAPI Instance=new ModSaveDataAPI();
  public Func<object,byte[]> Save; public Action<byte[],object> Load;public Action Reset;
  public bool Registered;
  public bool RegisterModDataHandler(string key,Func<object,byte[]> save,Action<byte[],object> load,Action reset) {if(Registered)return false;Registered=true;Save=save;Load=load;Reset=reset;return true;}
  public void UnregisterModDataHandler(string key) {Registered=false;}
 }
 public static class GameNetworkAPI { public static bool Multiplayer; public static bool IsMultiplayerGame()=>Multiplayer; }
 public sealed unsafe class GameUnitManagerAPI {
  public static readonly GameUnitManagerAPI Instance=new GameUnitManagerAPI(); public IntPtr Manager;
  public unsafe RedBird.Core.Memory.NativePointer<SHCDESE.Interop.GameUnitManager> GetUnitManager()=>new RedBird.Core.Memory.NativePointer<SHCDESE.Interop.GameUnitManager>((SHCDESE.Interop.GameUnitManager*)Manager);
  public bool TryGetUnitById(int id,out SHCDESE.Interop.GameUnit* u) {
   u=null;if(id<1||id>=10000)return false;u=(SHCDESE.Interop.GameUnit*)((byte*)Manager+0x65C)+id;return true;
  }
 }
 public sealed unsafe class GameTribeManagerAPI {
  public static readonly GameTribeManagerAPI Instance=new GameTribeManagerAPI();
  private static SHCDESE.Interop.GameTribe* Tribe=(SHCDESE.Interop.GameTribe*)Marshal.AllocHGlobal(16);
  public bool TryGetTribeById(int id,out SHCDESE.Interop.GameTribe* t) { t=Tribe;return id==1; }
  public void Stance(SHCDESE.Interop.Enums.TribeStance value) { Tribe->r_TribeStance=value; }
 }
}
namespace SHCDESE.EventAPI {public enum EventHookPhase {Pre,Post}}
namespace SHCDESE.EventAPI.Units {
 public sealed class UnitMoveHereEventArgs {
  public SHCDESE.EventAPI.EventHookPhase Phase;
  public int UnitId,TileX,TileY,Unknown;public bool SkipOriginalFunction;public long ReturnValue;
 }
 public sealed class EventChannel {
  private readonly R3.Subject<UnitMoveHereEventArgs> stream=new R3.Subject<UnitMoveHereEventArgs>();
  public R3.Observable<UnitMoveHereEventArgs> Observable=>stream;
  public void Raise(UnitMoveHereEventArgs args)=>stream.OnNext(args);
 }
 public static class UnitR3EventHooks {public static readonly EventChannel OnUnitMoveHere=new EventChannel();}
}
namespace SHCDESE.Detours {
 public sealed class FixtureMoveHook {public bool IsInstalled=true;}
 public static unsafe class BulkUnitDetours {
  public static readonly FixtureMoveHook c_game_unit_issueorder_movehere_hook=new FixtureMoveHook();
  // Same public shape as SE v2.14.1 BulkUnitDetours.cs:1322; the harness fills it with
  // handles of real RedBird inline hooks installed at SE's three Horse Archer sites.
  public static Dictionary<SHCDESE.Interop.Enums.eChimps,List<RedBird.Abstractions.Hooks.Transaction.HookHandle<RedBird.X64.Hooks.X64InlineHook>>> UnitEngageRangedHooks {get;}=new();
  public static IntPtr Module;
  public static long c_game_unit_issueorder_movehere_hook_impl(RedBird.Core.Memory.NativePointer<SHCDESE.Interop.GameUnitManager> manager,int id,int x,int y,int flags) {
   var pre=new SHCDESE.EventAPI.Units.UnitMoveHereEventArgs {Phase=SHCDESE.EventAPI.EventHookPhase.Pre,UnitId=id,TileX=x,TileY=y,Unknown=flags};
   SHCDESE.EventAPI.Units.UnitR3EventHooks.OnUnitMoveHere.Raise(pre);
   long result=pre.SkipOriginalFunction?pre.ReturnValue:Marshal.GetDelegateForFunctionPointer<ByzantineMountedHybrid.NativeWorld.MoveFn>(Module+0x196280)(new IntPtr(manager.Pointer),pre.UnitId,pre.TileX,pre.TileY,pre.Unknown);
   SHCDESE.EventAPI.Units.UnitR3EventHooks.OnUnitMoveHere.Raise(new SHCDESE.EventAPI.Units.UnitMoveHereEventArgs {Phase=SHCDESE.EventAPI.EventHookPhase.Post,UnitId=pre.UnitId,TileX=pre.TileX,TileY=pre.TileY,Unknown=pre.Unknown,ReturnValue=result});
   return result;
  }
 }
}
namespace SHCDESE.API.LowLevel {
 public sealed class CrusaderLibrary {
  public static readonly CrusaderLibrary Instance=new CrusaderLibrary();
  public event Action<Context> LibraryLoaded;
  public void Raise(IntPtr module,byte[] image)=>LibraryLoaded?.Invoke(new Context { ModuleHandle=module,Bytes=image });
  public sealed class Context {public IntPtr ModuleHandle;public byte[] Bytes;public ReadOnlySpan<byte> Memory=>Bytes;}
 }
}
namespace BepInEx {
 [AttributeUsage(AttributeTargets.Class)] public sealed class BepInPlugin:Attribute {public BepInPlugin(string a,string b,string c){} }
 [AttributeUsage(AttributeTargets.Class,AllowMultiple=true)] public sealed class BepInDependency:Attribute {public enum DependencyFlags {SoftDependency};public BepInDependency(string a){}public BepInDependency(string a,string minimumVersion){}public BepInDependency(string a,DependencyFlags b){} }
 public sealed class Entry<T> {public T Value;}
 public sealed class Settings {
  public static bool Enable;public Entry<bool> Bind(string section,string key,bool fallback,string description)=>new Entry<bool>{Value=Enable};
 }
 public class BaseUnityPlugin:UnityEngine.MonoBehaviour {
  public readonly Logging.ManualLogSource Logger=new Logging.ManualLogSource();public readonly Settings Config=new Settings();
 }
}
namespace UnityEngine {
 public enum HideFlags {HideAndDontSave};
 public class MonoBehaviour {protected static void DontDestroyOnLoad(object obj){} }
 public sealed class GameObject {
  public static object LastDriver;public HideFlags hideFlags;public GameObject(string name){}
  public T AddComponent<T>() where T:new() {var driver=new T();LastDriver=driver;return driver;}
 }
}
namespace ByzantinePreview {
 public sealed class OwnerShell { public static bool operator ==(OwnerShell a,object b)=>true;public static bool operator !=(OwnerShell a,object b)=>false;public override bool Equals(object b)=>ReferenceEquals(this,b);public override int GetHashCode()=>1; }
 internal sealed class BorderRiderPlacement {
  internal static BorderRiderPlacement Active {get;set;}
  internal readonly Dictionary<int,int> Tags=new Dictionary<int,int>();
  internal void ReadIdentity(int id,out int global,out bool tagged) { tagged=Tags.TryGetValue(id,out global); }
 }
}
