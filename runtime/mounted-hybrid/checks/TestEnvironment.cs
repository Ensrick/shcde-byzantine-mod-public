// Hosting/API doubles. Production controller, native navigation queries and identity adapter
// are linked unchanged. Native movement planning is stubbed at its real entry in Program.cs.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class EngineInterface { private static readonly object threadLock = new object(); public static object Gate => threadLock; }
namespace BepInEx.Logging {
 public sealed class ManualLogSource {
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
 [StructLayout(LayoutKind.Explicit, Size=0x490)] public struct GameUnit {
  [FieldOffset(0x88)] public Enums.AliveState r_AliveState;
  [FieldOffset(0x8A)] public Enums.eChimps r_UnitChimp;
  [FieldOffset(0x94)] public uint r_GlobalId;
  [FieldOffset(0x2AC)] public uint r_AnimationTimer;
  [FieldOffset(0x2BC)] public ushort r_AIState;
  [FieldOffset(0x2BE)] public ushort r_ResumeAIState;
  [FieldOffset(0x39A)] public ushort r_AI_ContextTargetUnitId;
  [FieldOffset(0x39C)] public uint r_AI_ContextTargetUnitGlobalId;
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
 [AttributeUsage(AttributeTargets.Class,AllowMultiple=true)] public sealed class BepInDependency:Attribute {public enum DependencyFlags {SoftDependency};public BepInDependency(string a){}public BepInDependency(string a,DependencyFlags b){} }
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
