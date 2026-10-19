// Test doubles only for Unity/BepInEx hosting, identity storage and unit API access.
// The route under test is the production source; trampolines call the audited native DLL.
// The API's array-base/index contract was verified in the installed SHCDESE.dll.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

public static class EngineInterface
{
    private static readonly object threadLock = new object();
    public static object TestLock => threadLock;
}

namespace BepInEx
{
    public static class Paths { public static string GameRootPath; }
}
namespace BepInEx.Logging
{
    public sealed class ManualLogSource
    {
        public readonly List<string> Messages = new List<string>();
        public void LogInfo(object value) { Messages.Add(value.ToString()); Console.WriteLine(value); }
        public void LogWarning(object value) { Messages.Add(value.ToString()); Console.WriteLine(value); }
    }
}
namespace SHCDESE.Interop.Enums
{
    public enum AliveState : short { None = 0, IsAlive = 2 }
    public enum eChimps : short { CHIMP_TYPE_SPEARMAN = 24, CHIMP_TYPE_PIKEMAN = 25 }
}
namespace SHCDESE.Interop
{
    [StructLayout(LayoutKind.Explicit, Size = 0x490)]
    public struct GameUnit
    {
        [FieldOffset(0)] public uint r_AnimationFrame;
        [FieldOffset(4)] public uint r_SpriteAnimationGroup;
        [FieldOffset(0x2C)] public uint N000000FE;
        [FieldOffset(0x50)] public short r_Direction;
        [FieldOffset(0x88)] public Enums.AliveState r_AliveState;
        [FieldOffset(0x8A)] public Enums.eChimps r_UnitChimp;
        [FieldOffset(0x94)] public uint r_GlobalId;
        [FieldOffset(0xB6)] public ushort r_HeightElevation;
        [FieldOffset(0xDC)] public short targetX;
        [FieldOffset(0xDE)] public short targetY;
        [FieldOffset(0x290)] public ushort r_SelectedConnectionRecordId;
        [FieldOffset(0x294)] public uint r_SelectedConnectionRecordGlobalId;
        [FieldOffset(0x29A)] public ushort connectionClass;
        [FieldOffset(0x2BC)] public ushort r_AIState;
        [FieldOffset(0x358)] public short rungTick;
        [FieldOffset(0x35A)] public short descending;
        [FieldOffset(0x35C)] public ushort r_PathConnectionMode;
        [FieldOffset(0x360)] public short rung;
    }
    [StructLayout(LayoutKind.Explicit)]
    public struct GameUnitManager
    {
        public const int NativeUnitSlotCount = 10000;
        [FieldOffset(0x65C)] public GameUnit GameUnitArray;
    }
}
namespace SHCDESE.API
{
    public static class GameNetworkAPI { public static bool Multiplayer, ThrowRead; public static int Reads; public static bool IsMultiplayerGame() { Reads++; if (ThrowRead) throw new InvalidOperationException("controlled network query failure"); return Multiplayer; } }
    public sealed class GameTimeManagerAPI
    {
        public static readonly GameTimeManagerAPI Instance = new GameTimeManagerAPI();
        public event Action<int> OnTick;
        public void RaiseTick() => OnTick?.Invoke(1);
        public int SubscriberCount => OnTick?.GetInvocationList().Length ?? 0;
    }
    public sealed unsafe class GameUnitManagerAPI
    {
        public static readonly GameUnitManagerAPI Instance = new GameUnitManagerAPI();
        public IntPtr Manager;
        public int LookupReads, SpanReads;
        public Span<SHCDESE.Interop.GameUnit> GetUnitsAsSpan()
        { SpanReads++; return new Span<SHCDESE.Interop.GameUnit>((byte*)Manager + 0x65C + 0x490, 9999); }
        public bool TryGetUnitById(int unitId, out SHCDESE.Interop.GameUnit* unit)
        {
            LookupReads++;
            unit = null;
            if (unitId < 1 || unitId >= SHCDESE.Interop.GameUnitManager.NativeUnitSlotCount) return false;
            // Installed API constructor skips the reserved record 0; lookup then uses ID - 1.
            var firstLive = (SHCDESE.Interop.GameUnit*)((byte*)Manager + 0x65C) + 1;
            unit = firstLive + (unitId - 1);
            return true;
        }
    }
}
namespace ByzantinePreview
{
    internal sealed unsafe class HoplitePlacement
    {
        public readonly HashSet<int> Tags = new HashSet<int>();
        public int Reads;
        public bool ThrowRead;
        public void ReadIdentity(int unitId, out int global, out bool tagged)
        {
            Reads++; if (ThrowRead) throw new InvalidOperationException("controlled identity restore failure"); global = 0; tagged = false;
            if (!SHCDESE.API.GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out var unit)) return;
            global = (int)unit->r_GlobalId;
            tagged = unit->r_UnitChimp == SHCDESE.Interop.Enums.eChimps.CHIMP_TYPE_PIKEMAN && Tags.Contains(global);
        }
    }
}
