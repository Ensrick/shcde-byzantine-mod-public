#nullable disable
// External managed boundaries only. No native reducer, debit, purchase, event or billing algorithm is modeled.
using System;
using System.Collections.Generic;
using SHCDESE.Interop;

internal static class PitchBoundaryState
{
    internal static bool Enabled;
    internal static int Gold, NativeCalls, SeenGold, SeenQueryOnly;
    internal static UnitGoodCosts SeenGoods;
    internal static readonly Dictionary<eGoods, int> Stock = new();
    internal static readonly List<eGoods> ReadKeys = new();
    internal static readonly int[] NativeGold = new int[30];
    internal static readonly UnitGoodCosts[] NativeGoods = new UnitGoodCosts[7];
    internal static int ReadGood(int player, eGoods good)
    {
        if (player != 1) throw new InvalidOperationException("Unexpected stock owner.");
        ReadKeys.Add(good); return Stock.TryGetValue(good, out int amount) ? amount : 0;
    }
    // Controlled return only: records the actual scratch row; performs no affordability or debit calculation.
    internal static int Purchase(IntPtr manager, int carrier, int building, int player, int queryOnly)
    {
        if (manager != new IntPtr(1) || carrier != 22 || building != 1 || player != 1 || queryOnly != 1)
            throw new InvalidOperationException("Unexpected native boundary arguments.");
        NativeCalls++; SeenGold = NativeGold[carrier]; SeenGoods = NativeGoods[carrier - 22]; SeenQueryOnly = queryOnly;
        return 1;
    }
}

namespace SHCDESE.Interop
{
    // Only values independently recorded in the selected SE577 Constant-table audit are used here.
    public enum eChimps { CHIMP_TYPE_NULL=0, CHIMP_TYPE_ARCHER=22, CHIMP_TYPE_PIKEMAN=25,
        CHIMP_TYPE_SWORDSMAN=27, CHIMP_TYPE_KNIGHT=28, CHIMP_TYPE_ARAB_HORSEMAN=74,
        CHIMP_TYPE_ARAB_GRENADIER=76, CHIMP_TYPE_BEDOUIN_HEALER=79, CHIMP_TYPE_BEDOUIN_SKIRMISHER=82 }
    public enum eGoods32 { _SE_REQUIRE_HORSE=-1, STORED_NULL=0, STORED_PITCH_RAW=7, STORED_PITCH_REFINED=8,
        STORED_BOWS=17, STORED_SPEARS=19, STORED_MACES=21, STORED_SWORDS=22, STORED_LEATHER_ARMOUR=23 }
    // Host value records, NOT native layout/ABI declarations.
    public struct UnitGoodCosts
    {
        public eGoods32 cost1, cost2, cost3, cost4;
        public UnitGoodCosts(eGoods32 a, eGoods32 b, eGoods32 c, eGoods32 d) { cost1=a; cost2=b; cost3=c; cost4=d; }
    }
    public struct GameUnit
    {
        public SHCDESE.Interop.Enums.AliveState r_AliveState;
        public uint r_GlobalId, r_LinkedStableGlobalId;
        public int r_ControllableForPlayerId, r_LinkedStableBuildingId;
        public eChimps r_TransformIntoUnitOfType;
    }
}
namespace SHCDESE.Interop.Enums { public enum AliveState { IsAlive } }
namespace SHCDESE.EventAPI.Units
{
    public enum UnitTransitionSource { EuropeanBarracks }
    public sealed class UnitTransitionEventArgs : SHCDESE.EventAPI.EventHookBase
    {
        public int PlayerOwnerId, UnitId;
        public UnitTransitionSource Source;
        public eChimps NextUnitType;
    }
}
namespace SHCDESE.EventAPI
{
    public static class UnitR3EventHooks
    { public static readonly R3EventHook<Units.UnitTransitionEventArgs> OnUnitTransition = new(); }
}
namespace SHCDESE.Detours
{
    public static class BulkUnitDetours
    {
        public static class c_game_unit_transition_hook2_c_game_player_buy_eu_mercenary
        { public static bool IsInstalled => false; }
    }
}
namespace SHCDESE.API
{
    public sealed unsafe partial class GameBuildingManagerAPI
    {
        public void PutRecruitmentOrigin()
        {
            Reset(); Put(1, 101, 0, 0, 1);
            records[0].r_PlayerIdOwner=1; records[0].r_AliveState=SHCDESE.Interop.Enums.AliveState.IsAlive;
        }
    }
    public sealed unsafe class GameUnitManagerAPI
    {
        public static GameUnitManagerAPI Instance { get; } = new();
        public readonly struct HostManager { public void* Pointer => (void*)1; }
        public HostManager GetUnitManager() => new();
        public bool TryGetUnitById(int id, out GameUnit* unit)
        { unit=null; throw new NotSupportedException("No native unit reservation/debit is modeled."); }
    }
    public sealed class GameTimeManagerAPI
    {
        public static GameTimeManagerAPI Instance { get; } = new();
        public event Action<int> OnTick
        { add => throw new NotSupportedException("Native API initialization is forbidden."); remove { } }
    }
}
namespace ByzantineSdk
{
    public static class GameSimulationAPI { public static readonly object SyncRoot = new(); }
    internal static unsafe class SeCompat
    {
        // The real NativeRecruitmentCosts implementation owns scratch mutation/restoration.
        internal static int WithNativeRecruitmentCosts(eChimps carrier, int gold, UnitGoodCosts goods, Func<int> action)
        {
            fixed (int* g=PitchBoundaryState.NativeGold)
            fixed (UnitGoodCosts* c=PitchBoundaryState.NativeGoods)
                return NativeRecruitmentCosts.Run(g,c,carrier,gold,goods,action);
        }
    }
    public static class LogHelper
    {
        public static void Error(Exception error, string message) => throw new NotSupportedException(message,error);
        public static void Information(string message) => throw new NotSupportedException(message);
    }
}
namespace SHCDESE.Logging
{
    public static class LogHelper
    {
        internal static Action<Exception, string> FixtureErrorSink;
        public static void Error(Exception error, string message)
        {
            var sink = FixtureErrorSink;
            if (sink != null) { sink(error, message); return; }
            throw new NotSupportedException(message, error);
        }
    }
}
namespace StrongholdStaticPreview
{
    internal sealed class GarrisonIdentityStore
    { internal void AddUnit(int id,string key,int building) => throw new NotSupportedException("Reservation publication is outside this query test."); }
    internal static class GarrisonRecruitmentProviderApi
    { internal static bool IsReady(string key,int carrier) => throw new NotSupportedException("Production readiness is outside this query boundary."); }
    internal static class MediumArmorBridge
    {
        internal static int Stock(int player) => throw new NotSupportedException("No Medium/native debit is modeled.");
        internal static bool Consume(int player,string key,uint global) => throw new NotSupportedException("No Medium/native debit is modeled.");
    }
}
