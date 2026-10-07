// Hosting/API doubles only. Production controller, rule and native guard are linked unchanged.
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
namespace SHCDESE.Interop.Enums {
 public enum AliveState : short { None=0, IsAlive=2 }
 public enum eChimps : short { CHIMP_TYPE_BEDOUIN_HEALER=79, CHIMP_TYPE_XBOWMAN=23 }
}
namespace SHCDESE.Interop {
 [StructLayout(LayoutKind.Explicit, Size=0x490)] public struct GameUnit {
  [FieldOffset(0)] public uint r_AnimationFrame;
  [FieldOffset(0x50)] public short r_Direction;
  [FieldOffset(0x88)] public Enums.AliveState r_AliveState;
  [FieldOffset(0x8A)] public Enums.eChimps r_UnitChimp;
  [FieldOffset(0x94)] public uint r_GlobalId;
  [FieldOffset(0x2AC)] public uint r_AnimationTimer;
  [FieldOffset(0x2BC)] public ushort r_AIState;
  [FieldOffset(0x346)] public ushort r_CurrentSpeed2;
  [FieldOffset(0x348)] public ushort r_CurrentSpeed;
 }
}
namespace SHCDESE.API {
 public static class GameNetworkAPI { public static bool Multiplayer; public static bool IsMultiplayerGame()=>Multiplayer; }
 public sealed unsafe class GameUnitManagerAPI {
  public static readonly GameUnitManagerAPI Instance=new GameUnitManagerAPI();
  public IntPtr Manager; public int HealerSpeed=1,CrossbowSpeed=2;
  public int GetDefaultSpeed(SHCDESE.Interop.Enums.eChimps type)=>type==SHCDESE.Interop.Enums.eChimps.CHIMP_TYPE_XBOWMAN?CrossbowSpeed:HealerSpeed;
  public bool TryGetUnitById(int id,out SHCDESE.Interop.GameUnit* u) {
   u=null; if(id<1||id>=10000)return false;
   u=(SHCDESE.Interop.GameUnit*)((byte*)Manager+0x65C)+id;return true;
  }
 }
}
namespace ByzantineIconBearer {
 internal sealed class IdentityAdapter {
  internal bool Ready=true; internal readonly Dictionary<int,int> Tags=new Dictionary<int,int>();
  internal bool Exact(int id,out int global) { global=0;return Ready&&Tags.TryGetValue(id,out global); }
 }
}
